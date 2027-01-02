#include "DistrhoUI.hpp"
#include "Presets.h"
#include "DistrhoPluginUtils.hpp"

#include <chrono>
#include <cstdio>
#include <cstring>

START_NAMESPACE_DISTRHO
using namespace whisky_and_cigars;
const Meters* readMeters(void* plugin);

class WhiskyAndCigarsUI final : public UI {
    static constexpr int ink=0xf4eee2, dim=0xa9b2b0, panel=0x202727, track=0x394340,
                         dark=0x121818, amber=0xffb665, sea=0x65dec5;
    enum Action { Prev=Count, Next, Save, Change, Back, Confirm, ResetPreset };
    struct Dial { float x,y,r; int color; };
    static constexpr Dial knobs[Count]{
        {191,191,78,amber},{509,191,78,sea},{100,446,42,amber},
        {281,446,42,sea},{0,0,0,0},{350,324,32,ink}};
    Values v{35};
    const Meters* meters = nullptr;
    float input=0, active[2]{}, lastY=0;
    int selected=0, drag=-1, lastClick=-1, preset=0;
    std::chrono::steady_clock::time_point stamp;
    bool legacy=false, confirm=false, failed=false, keyboard=false;
    bool resizing=false, overGrip=false;
    double grabX=0, grabY=0;
    uint grabWidth=0;
    std::string entry;
    std::vector<Preset> presets=factory();


    float zoom() const { return std::min(getWidth()/700.f,getHeight()/550.f); }
    Dial dial(int id) const { return legacy ? Dial{350,213,94,amber} : knobs[id]; }
    void color(int c) { fillColor(c>>16,c>>8&255,c&255); }
    void box(float x,float y,float w,float h,float r,int c) {
        beginPath(); roundedRect(x,y,w,h,r); color(c); fill();
    }
    void label(float x,float y,const char* str,float size,int c=ink) {
        fontSize(size); textAlign(ALIGN_CENTER|ALIGN_MIDDLE); color(c); text(x,y,str);
    }
    bool matches(const Preset& candidate) const {
        for (unsigned i=0;i<Count;++i)
            if (std::abs(v[i]-candidate.values[i])>=.001f) return false;
        return true;
    }
    void presetLabel(float x,float y,float width,float size,int c) {
        const char* name=failed?"SAVE FAILED":matches(presets[preset])?presets[preset].name.c_str():"CUSTOM";
        DGL_NAMESPACE::Rectangle<float> bounds;
        fontSize(size);
        float advance=textBounds(0,0,name,nullptr,bounds);
        label(x,y,name,advance>width?size*width/advance:size,c);
    }
    void button(int id,float x,float y,float w,const char* str,int c=track) {
        if (keyboard && selected==id) box(x-2,y-2,w+4,36,8,ink);
        box(x,y,w,32,6,c);
        label(x+w/2,y+16,str,14,c==sea ? dark:ink);
    }
    void ring(const Dial& d,float radius,float width,float value,int c) {
        if (value<=0) return;
        beginPath(); strokeWidth(width); strokeColor(c>>16,c>>8&255,c&255);
        arc(d.x,d.y,radius,2.29f,2.29f+4.845f*value,CW); stroke();
    }
    void drawDial(int id) {
        const auto d=dial(id);
        const float amount=v[id]/100;
        int c=amount>0?d.color:dim;
        bool big=d.r>50;
        if (id!=Auto) label(d.x,d.y-d.r-26,parameters[id].name,big?23:17,c);
        if (selected==id && keyboard) ring(d,d.r+10,1,1,ink);
        ring(d,d.r,5,1,track);
        ring(d,d.r,5,amount,c);
        if (big && !legacy) ring(d,d.r-9,3,active[id],c);
        float a=2.29f+4.845f*amount;
        const float r=d.r-(big?16:6);
        beginPath(); circle(d.x,d.y,r); color(dark); fill();
        beginPath(); circle(d.x+d.r*std::cos(a),d.y+d.r*std::sin(a),big?6:4);
        color(c); fill();
        char s[32];
        std::snprintf(s,sizeof(s),std::abs(v[id]-std::round(v[id]))<.01f?"%.0f":"%.1f",v[id]);
        bool typing=selected==id && !entry.empty();
        label(d.x,d.y-(big?5:3),typing?entry.c_str():s,typing?16:big?34:18,typing?sea:ink);
        label(d.x,d.y+(big?22:14),"%",big?14:11,dim);
    }
    DGL_NAMESPACE::NanoImage plate;
    bool attempted=false;
    // Knob center, light track, cap and readout in the 2720 x 1530 artwork.
    // The photographed index angles differ even at the same knob value.
    struct Hardware { float x,y,r,cap,initial,displayY,displayWidth; };
    static constexpr Hardware hardware[Count]{
        {637,767,157,133,4.118f,972,149},
        {2081,767,157,133,2.176f,972,149},
        {982,1144,94,75,2.192f,1273,109},
        {1737,1144,94,75,2.192f,1273,109},
        {},
        {1360,920,119,99,2.181f,1092,146}};

    void loadPlate() {
        attempted=true;
        const auto* path=getBinaryFilename();
        if (!path) return;
        try {
            auto dir=std::filesystem::u8path(path).parent_path().parent_path()/"Resources";
            auto file=dir/"whisky-and-cigars.jpeg";
            if (!std::filesystem::is_regular_file(file)) return;
            const auto size=std::filesystem::file_size(file);
            if (!size || size>16000000) return;
            std::ifstream in(file,std::ios::binary);
            std::vector<unsigned char> data(static_cast<size_t>(size));
            if (in.read(reinterpret_cast<char*>(data.data()),size))
                plate=createImageFromMemory(data.data(),uint(data.size()),IMAGE_GENERATE_MIPMAPS);
        } catch (const std::filesystem::filesystem_error&) {}
    }
    void imageFill(float x=0,float y=0) {
        fillPaint(imagePattern(x,y,2720,1530,0,plate,1)); fill();
    }
    void rotatePart(float x,float y,float radius,float angle) {
        save(); translate(x,y); rotate(angle);
        beginPath(); circle(0,0,radius); imageFill(-x,-y);
        restore();
    }
    void channel(int i) {
        auto d=hardware[i];
        float ratio=v[i]*.01f;
        const float start=2.255f;
        const float sweep=3*3.141593f-2*start;
        // Redraw the actual photographed cap with its index at the host value.
        rotatePart(d.x,d.y,d.cap,start+sweep*ratio-d.initial);
        lineCap(ROUND);
        auto arcAt=[&](float r,float w,float amount,int c) {
            if (amount<=0) return;
            beginPath(); strokeWidth(w); strokeColor(c>>16,c>>8&255,c&255);
            arc(d.x,d.y,r,start,start+sweep*amount,CW); stroke();
        };
        // Restore the dark rail behind the photographed lights at the left.
        if (i==Rasp || i==Creaking || i==Auto) {
            save();
            translate(2*d.x,0); scale(-1,1);
            beginPath(); strokeWidth(i<=Growl?32.f:19.f);
            strokePaint(imagePattern(0,0,2720,1530,0,plate,1));
            arc(d.x,d.y,d.r,4.712389f,start+sweep+.035f,CW); stroke();
            restore();
        }
        float width=i<=Growl?16.f:i==Auto?12.f:9.f;
        arcAt(d.r,width,ratio,0xb05b20);
        arcAt(d.r,width*.72f,ratio,0xffac48);
        arcAt(d.r,width*.36f,ratio,0xffe5a1);
        if (i<=Growl) arcAt(d.r+33,7,active[i],0xffca71);
        if (keyboard && selected==i) arcAt(d.r+width,5,1,0xffebc3);
        lineCap(BUTT);
        const float w=d.displayWidth;
        float height=i==Creaking || i==Rattle?42.f:48.f;
        box(d.x-w/2,d.displayY-height/2,w,height,7,0x211710);
        char value[24];
        std::snprintf(value,sizeof(value),std::abs(v[i]-std::round(v[i]))<.01f?"%.0f %%":"%.1f %%",v[i]);
        bool typing=selected==i && !entry.empty();
        const auto* text=typing?entry.c_str():value;
        label(d.x,d.displayY,text,std::min(height*.95f,w*1.62f/std::strlen(text)),typing?amber:0xf5dfbd);
    }
    void drawPlate() {
        save(); scale(getWidth()/2720.f,getHeight()/1530.f);
        beginPath(); rect(0,0,2720,1530); imageFill();
        // Use the unprinted brass below the title to finish "AUTOMATIC".
        beginPath(); rect(1468,700,34,53);
        fillPaint(imagePattern(0,726-759*6.f,2720,1530*6.f,0,plate,1)); fill();
        save(); translate(1484,726);
        beginPath(); moveTo(11,-9);
        bezierTo(11,-26,-11,-26,-11,-9);
        lineTo(-11,9); bezierTo(-11,26,11,26,11,9);
        strokeColor(47,25,11); strokeWidth(8); stroke(); restore();
        char version[20];
        std::snprintf(version,sizeof(version),"v%d.%d.%d",WHISKY_AND_CIGARS_MAJOR,WHISKY_AND_CIGARS_MINOR,WHISKY_AND_CIGARS_PATCH);
        label(1359,1371,version,28,0xdac29b);
        if (preset!=0 || failed || !matches(presets.front())) {
            box(1163,279,394,56,6,0x201710);
            save(); translate(1360,307); scale(.8f,1);
            presetLabel(0,0,476,46,0xf7e4c2);
            restore();
        }
        box(2207,229,82,190,7,0x211710);
        for (int j=0;j<10;++j) {
            const float y=405-18.1f*j;
            box(2244,y-1,8,2,1,0xcbab70);
            const int c=j==9?0xff6234:j>=7?0xff9827:0xffc15d;
            for (float x:{2218.f,2259.f}) {
                bool on=input>led[j];
                box(x,y-5,19,10,4,on?c:0x463323);
                if (on) box(x+3,y-2,13,4,2,0xffe9ae);
            }
        }
        for (int i : {Rasp,Growl,Auto,Creaking,Rattle}) channel(i);
        if (!v[Character]) rotatePart(2086,1274,51,3.141593f);
        // Cover the printed highlight with unmarked wood beside the switch.
        beginPath(); rect(2134,1208,153,132); imageFill(-162,0);
        for (int j=0;j<2;++j) {
            const float y=1240+69*j;
            save(); translate(2206,y); scale(.74f,1);
            const int c=(v[Character]==j)?0xffdd94:0xbba685;
            const auto* name=j?"[ STRIKING ]":"[ MELODIC ]";
            label(0,0,name,31,c);
            if (v[Character]==j) label(1.5f,0,name,31,c);
            restore();
        }
        if (keyboard) {
            if (selected==Character) box(2140,1331,134,6,3,amber);
            if (selected==Prev) box(1040,347,65,6,3,dark);
            if (selected==Next) box(1615,347,65,6,3,dark);
            if (selected==Save) box(1740,347,130,6,3,dark);
            if (selected==Change) box(2348,410,174,6,3,amber);
        }
        if (confirm) {
            box(715,510,1290,475,32,0x191510);
            label(1360,600,"WHISKY AND CIGARS   /   LEGACY PROJECTS",45,amber);
            label(1360,703,"Legacy mode blends Rasp into Growl above 65%.",39);
            label(1360,765,"Stop playback and save a copy before switching.",34);
            box(900,842,390,90,10,selected==Back?amber:ink);
            box(1430,842,390,90,10,selected==Confirm?amber:ink);
            label(1095,887,"Cancel",39,dark);
            label(1625,887,"Load legacy",39,dark);
        }
        restore();
    }
    int plateHit(float x,float y) const {
        if (confirm) {
            if (y>842 && y<932 && x>900 && x<1290) return Back;
            if (y>842 && y<932 && x>1430 && x<1820) return Confirm;
            return -1;
        }
        if (y>205 && y<410 && x>=2335 && x<2530) return Change;
        if (y>=260 && y<=355) {
            if (x>=1025 && x<=1120) return Prev;
            if (x>=1125 && x<=1595) return ResetPreset;
            if (x>=1600 && x<=1695) return Next;
            if (x>=1725 && x<=1885) return Save;
        }
        if (x>=2036 && x<=2280 && y>=1215 && y<=1335) return Character;
        for (int i : {Rasp,Growl,Auto,Creaking,Rattle}) {
            auto d=hardware[i];
            if (std::hypot(d.x-x,d.y-y)<d.r+20 ||
                (std::abs(x-d.x)<d.displayWidth/2+8 && std::abs(y-d.displayY)<33)) return i;
        }
        return -1;
    }
    bool usePlate() const { return plate.isValid() && !legacy; }
    float padding() const { return (getWidth()-700*zoom())*.5f; }
    void drawGrip() {
        const float side=gripSize();
        const float x=float(getWidth())-4, y=float(getHeight())-4;
        const int c=overGrip||resizing?amber:ink;
        beginPath();
        for (int i=1;i<=3;++i) {
            const float length=i*side*.2f;
            moveTo(x-length,y); lineTo(x,y-length);
        }
        strokeColor(c>>16,c>>8&255,c&255);
        strokeWidth(std::max(1.5f,side/16)); stroke();
    }
    float gripSize() const { return std::max(24.f,float(getWidth())*.034f); }
    bool inGrip(double x,double y) const {
        if (usePlate()) {
            const double px=x*2720/getWidth(), py=y*1530/getHeight();
            return px>=2420 && py>=1230 && px+py>=3760;
        }
        return x>=getWidth()-gripSize() && y>=getHeight()-gripSize();
    }
    void onNanoDisplay() override {
        if (!attempted) loadPlate();
        if (usePlate()) {drawPlate();return;}
        save();
        box(0,0,float(getWidth()),float(getHeight()),0,dark);
        translate(padding(),0);
        scale(zoom(),zoom());
        box(0,0,700,550,0,dark);
        label(61,34,"Whisky and Cigars",12,amber);
        label(562,34,"IN",12,dim);
        float p=std::clamp(1+std::log10(std::max(input,.0001f))/3,0.f,1.f);
        for (int i=0;i<16;++i) box(582+6*i,26,4,16,1,p*16>i?(i==15?amber:sea):track);
        if (legacy) {
            label(350,34,"0.2   /   Compatibility mode",16);
            drawDial(Rasp);
            label(350,342,"Rasp blends into Growl above 65%",17);
            if (confirm) {
                label(350,391,"Switching changes the sound and how automation responds.",15,amber);
                label(350,415,"Stop playback and save a project copy first.",14);
                button(Back,185,448,154,"Cancel");
                button(Confirm,361,448,154,"Switch",sea);
            } else button(Change,220,421,260,"Switch to new controls");
        } else {
            button(Prev,122,18,34,"‹");
            button(Next,363,18,34,"›");
            button(Save,410,18,104,"Save");
            presetLabel(260,34,194,14,ink);
            box(20,66,660,216,16,panel);
            box(349,100,2,146,1,track);
            drawDial(Rasp); drawDial(Growl);
            label(228,325,"Auto",16);
            drawDial(Auto);
            char live[64];
            std::snprintf(live,sizeof(live),"Rasp %.0f %%   /   Growl %.0f %%",100*active[0],100*active[1]);
            label(514,326,live,14,dim);
            box(20,368,660,141,16,panel);
            drawDial(Creaking); drawDial(Rattle);
            label(519,408,"Rattle Character",15,dim);
            if (selected==Character && keyboard) box(389,427,260,42,10,ink);
            box(391,429,256,38,8,dark);
            box(v[Character]?519:394,432,125,32,6,sea);
            label(456,448,"Melodic",15,v[Character]?dim:dark);
            label(581,448,"Striking",15,v[Character]?dark:dim);
        }
        label(350,528,"Shift for fine control    ·    Number + Enter    ·    Double-click to reset",13,dim);
        restore();
        drawGrip();
    }
    void parameterChanged(uint32_t i,float value) override {
        if (i>=Count || v[i]==limit(i,value)) return;
        v[i]=limit(i,value);
        // The host restores parameter values, not the editor's preset index.
        if (!matches(presets[preset])) {
            for (size_t j=0;j<presets.size();++j)
                if (matches(presets[j])) {preset=int(j);break;}
        }
        repaint();
    }
    void stateChanged(const char* key,const char* value) override {
        if (std::string(key)=="engine") mode(std::string(value)=="legacy-02");
    }
    void mode(bool value) {
        if (legacy==value) return;
        legacy=value; confirm=false; selected=0; entry.clear(); repaint();
    }
    // Mono peak in dBFS: -54, -48, -42, -36, -30, -24, -18, -12, -6, -2.
    static constexpr float led[]={.001995f,.003981f,.007943f,.015849f,.031623f,
                                  .063096f,.125893f,.251189f,.501187f,.794328f};
    int inputLights(float peak) const {
        if (!usePlate())
            return int(std::ceil(16*std::clamp(1+std::log10(std::max(peak,.0001f))/3,0.f,1.f)));
        int lit=0;
        for (auto threshold:led) lit+=peak>threshold;
        return lit;
    }
    void uiIdle() override {
        if (!meters) meters=readMeters(getPluginInstancePointer());
        if (!meters) return;
        mode(meters->legacy.load());
        float p=meters->input.load(), a=meters->rasp.load(), g=meters->growl.load();
        // Repaint only when a visible meter changes.
        const float steps=usePlate()?std::max(100.f,getWidth()*.42f):100.f;
        auto changed=[steps](float x,float y){return std::round(x*steps)!=std::round(y*steps);};
        if (inputLights(input)!=inputLights(p) || (!legacy && (changed(a,active[0]) || changed(g,active[1])))) {
            input=p; active[0]=a; active[1]=g; repaint();
        }
    }
    void set(int id,float value,bool gesture=true) {
        value=limit(id,value);
        if (v[id]==value) return;
        if (gesture) editParameter(id,true);
        v[id]=value; setParameterValue(id,v[id]);
        if (gesture) editParameter(id,false);
        repaint();
    }
    void saveUser() {
        failed=true;
        try {
            auto dir=presetDirectory();
            if (dir.empty()) return;
            std::filesystem::create_directories(dir);
            // Write privately, then publish the complete file without replacing
            // an existing preset, even when two editors save concurrently.
            const auto temp=dir/("save-"+std::to_string(std::chrono::steady_clock::now().time_since_epoch().count()));
            if (!std::filesystem::create_directory(temp)) return;
            struct Cleanup {
                std::filesystem::path folder;
                ~Cleanup() {
                    std::error_code ec;
                    std::filesystem::remove(folder/"data",ec);
                    std::filesystem::remove(folder,ec);
                }
            } cleanup{temp};
            std::ofstream out(temp/"data",std::ios::binary);
            writePreset(out,v);
            out.close();
            if (!out) return;
            for (int i=1;i<=128;++i) {
                auto name="User "+std::to_string(i);
                std::error_code ec;
                std::filesystem::create_hard_link(temp/"data",dir/(name+presetLocations[0].extension),ec);
                if (ec==std::errc::file_exists) continue;
                if (ec) return;
                presets.push_back({name,v});
                preset=int(presets.size())-1; failed=false;
                return;
            }
        } catch (const std::filesystem::filesystem_error&) {}
    }
    void action(int id) {
        failed=false;
        if (id==Character) set(id,1-v[id]);
        if (id==Change) {confirm=true;selected=Back;}
        if (id==Back) {confirm=false;selected=Change;}
        if (id==Confirm) {
            bool old=legacy;
            setState("engine",old?"independent-1":"legacy-02");
            mode(!old);
            for (unsigned i=1;i<Count;++i) set(i,0);
        }
        if (id==Save) saveUser();
        if (id==Prev || id==Next || id==ResetPreset) {
            int n=int(presets.size());
            preset=id==ResetPreset?0:(preset+n+(id==Prev?-1:1))%n;
            for (unsigned i=0;i<Count;++i) set(i,presets[preset].values[i]);
        }
        repaint();
    }
    int hit(float x,float y) const {
        auto inside=[&](float a,float b,float w,float h){return x>=a && x<=a+w && y>=b && y<=b+h;};
        if (legacy) {
            if (!confirm && inside(220,421,260,32)) return Change;
            if (confirm && inside(185,448,154,32)) return Back;
            if (confirm && inside(361,448,154,32)) return Confirm;
        } else {
            if (inside(122,18,34,32)) return Prev;
            if (inside(363,18,34,32)) return Next;
            if (inside(410,18,104,32)) return Save;
            if (inside(391,429,256,38)) return Character;
        }
        for (int i=0;i<(legacy?1:Count);++i) if (i!=Character) {
            auto d=dial(i);
            if (std::hypot(d.x-x,d.y-y)<d.r+9) return i;
        }
        return -1;
    }
    bool onMouse(const MouseEvent& e) override {
        if (e.button!=1) return false;
        if (!e.press) {
            resizing=false;
            if (drag>=0) editParameter(drag,false);
            drag=-1; return true;
        }
        if (inGrip(e.pos.getX(),e.pos.getY())) {
            resizing=true;
            grabWidth=getWidth();
            grabX=e.pos.getX(); grabY=e.pos.getY();
            lastClick=-1;
            return true;
        }
        float x=(float(e.pos.getX())-padding())/zoom(),y=float(e.pos.getY())/zoom();
        float px=float(e.pos.getX())*2720/getWidth(),py=float(e.pos.getY())*1530/getHeight();
        int id=usePlate()?plateHit(px,py):hit(x,y);
        if (id<0) return false;
        entry.clear(); keyboard=false; selected=id==ResetPreset?Rasp:id; repaint();
        if (id>=Count && id!=ResetPreset) {lastClick=-1;action(id);return true;}
        auto now=std::chrono::steady_clock::now();
        if (id==lastClick && now-stamp<std::chrono::milliseconds(330)) {
            if (id==ResetPreset) action(id);
            else set(id,parameters[id].initial);
            lastClick=-1; return true;
        }
        lastClick=id; stamp=now;
        if (id==ResetPreset) return true;
        if (id==Character) {
            if (usePlate() && px<2138) action(id);
            else set(id,usePlate()?float(py>=1274):float(x>=519));
        }
        else {drag=id; lastY=y; editParameter(id,true);}
        return true;
    }
    bool onMotion(const MotionEvent& e) override {
        if (resizing) {
            // Project the pointer movement onto the 16:9 diagonal. Use the
            // start of the gesture, since a host may defer resize callbacks.
            const double dx=e.pos.getX()-grabX, dy=e.pos.getY()-grabY;
            const double units=grabWidth/16.0+(16*dx+9*dy)/(16*16+9*9);
            const uint step=uint(std::round(std::clamp(units,50.,512.)));
            if (getWidth()!=16*step) setSize(16*step,9*step);
            return true;
        }
        const bool hot=inGrip(e.pos.getX(),e.pos.getY());
        if (hot!=overGrip) {
            overGrip=hot;
            setCursor(hot?DGL_NAMESPACE::kMouseCursorUpLeftDownRight:DGL_NAMESPACE::kMouseCursorArrow);
            repaint();
        }
        if (drag<0) return false;
        float y=float(e.pos.getY())/zoom();
        if (lastY!=y) lastClick=-1;
        set(drag,v[drag]+(lastY-y)*((e.mod&kModifierShift)?.05f:.5f),false);
        lastY=y;
        return true;
    }
    bool onKeyboard(const KeyboardEvent& e) override {
        if (!e.press || drag>=0) return false;
        keyboard=true;
        auto k=e.key;
        bool fine=e.mod&kModifierShift;
        if (k==kKeyTab) {
            if (legacy || confirm) selected=confirm?(selected==Back?Confirm:Back):(selected==Rasp?Change:Rasp);
            else { int total=usePlate()?Change+1:Save+1; selected=(selected+(fine?total-1:1))%total; }
            entry.clear();
        } else if (k==kKeyEscape) {entry.clear(); if (confirm) action(Back);}
        else if (k==kKeyEnter || k==kKeyPadEnter || k==kKeySpace) {
            if (selected>=Count || selected==Character) action(selected);
            else if (!entry.empty()) {
                std::istringstream inputText(entry);
                inputText.imbue(std::locale::classic());
                float value;
                if (inputText>>value) set(selected,value);
                entry.clear();
            }
        } else if (selected>=Count) return false;
        else if (k==kKeyLeft || k==kKeyDown || k==kKeyRight || k==kKeyUp) {
            float amount=selected==Character?1:fine?.1f:1;
            set(selected,v[selected]+((k==kKeyUp || k==kKeyRight)?amount:-amount));
        } else if (k==kKeyBackspace && !entry.empty()) entry.pop_back();
        else if (selected!=Character && entry.size()<5 && k>='0' && k<='9') entry+=char(k);
        else if (selected!=Character && (k=='.' || k==',') && entry.find('.')==std::string::npos) entry+='.';
        else return false;
        repaint(); return true;
    }
public:
    WhiskyAndCigarsUI() : UI(1088,612) {
        loadSharedResources();

        setGeometryConstraints(800,450,true);
        const double scale=std::max(1.,getScaleFactor());
        setSize(uint(1088*scale),uint(612*scale));
        for (const auto& location:presetLocations) try {
            auto dir=presetDirectory(location);
            if (dir.empty() || !std::filesystem::is_directory(dir)) continue;
            std::vector<std::filesystem::path> paths;
            for (const auto& file:std::filesystem::directory_iterator(dir)) {
                if (file.path().extension()==location.extension &&
                    file.is_regular_file() && file.file_size()<=4096)
                    paths.push_back(file.path());
            }
            // Older versions used localized file names. Keep these readable
            // without depending on the language or renaming user files.
            std::sort(paths.begin(),paths.end(),[](const auto& a,const auto& b) {
                const auto x=a.filename().native(), y=b.filename().native();
                return x.size()==y.size()?x<y:x.size()<y.size();
            });
            for (const auto& path:paths) {
                std::ifstream in(path,std::ios::binary);
                Values data;
                auto name=path.stem().u8string();
                if (&location!=presetLocations || name.rfind("User ",0)!=0) name="Imported "+std::to_string(presets.size()+1);
                if (readPreset(in,data)) presets.push_back({name,data});
            }
        } catch (const std::filesystem::filesystem_error&) {}
    }
};
UI* createUI() { return new WhiskyAndCigarsUI(); }
END_NAMESPACE_DISTRHO
