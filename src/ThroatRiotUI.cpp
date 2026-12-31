#include "DistrhoUI.hpp"
#include "Presets.h"
#include "DistrhoPluginUtils.hpp"

#include <chrono>
#include <cstdio>
#include <cstring>

START_NAMESPACE_DISTRHO
using namespace throat_riot;
const Meters* readMeters(void* plugin);

class ThroatRiotUI final : public UI {
    static constexpr int ink=0xf4eee2, dim=0xa9b2b0, panel=0x202727, track=0x394340,
                         dark=0x121818, amber=0xffb665, sea=0x65dec5;
    enum Action { Prev=Count, Next, Save, Change, Back, Confirm };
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
        {729,681,211,178,3.940f,917,164},
        {1990,681,211,178,2.117f,917,164},
        {973,1184,140,112,2.135f,1350,124},
        {1747,1184,140,112,2.135f,1350,124},
        {},
        {1360,859,169,138,4.712f,1054,140}};

    void loadPlate() {
        attempted=true;
        const auto* path=getBinaryFilename();
        if (!path) return;
        try {
            auto dir=std::filesystem::u8path(path).parent_path().parent_path()/"Resources";
            auto file=dir/"throat-riot.jpeg";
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
    void light(float x,float y,float r,int c,bool on) {
        beginPath(); circle(x,y,r+2); color(0x1b1512); fill();
        beginPath(); circle(x,y,r); color(on?c:0x443626); fill();
        if (on) {
            beginPath(); circle(x-2,y-2,r*.46f); color(0xffe6a3); fill();
        }
    }
    void channel(int i) {
        auto d=hardware[i];
        float ratio=v[i]*.01f;
        const float start=i<=Growl?2.31f:2.30f;
        const float sweep=3*3.141593f-2*start;
        // Redraw the actual photographed cap with its index at the host value.
        rotatePart(d.x,d.y,d.cap,start+sweep*ratio-d.initial);
        lineCap(ROUND);
        auto arcAt=[&](float r,float w,float amount,int c) {
            if (amount<=0) return;
            beginPath(); strokeWidth(w); strokeColor(c>>16,c>>8&255,c&255);
            arc(d.x,d.y,r,start,start+sweep*amount,CW); stroke();
        };
        // The illustration already shows a lit section on Rasp. Restore
        // the unlit left rail from its opposite side before drawing the LEDs.
        if (i==Rasp) {
            save();
            translate(2*d.x,0); scale(-1,1);
            beginPath(); strokeWidth(39);
            strokePaint(imagePattern(0,0,2720,1530,0,plate,1));
            arc(d.x,d.y,d.r,4.712389f,start+sweep,CW); stroke();
            restore();
        }
        float width=i<=Growl?23.f:17.f;
        arcAt(d.r,width,ratio,i==Auto?0xd89e2c:0xed3823);
        arcAt(d.r,width*.53f,ratio,i==Auto?0xffe073:0xff7857);
        if (i<=Growl) arcAt(d.r,width*.28f,active[i],0xffe9ad);
        if (keyboard && selected==i) arcAt(d.r+20,5,1,0x472517);
        lineCap(BUTT);
        const float w=d.displayWidth;
        box(d.x-w/2,d.displayY-24,w,48,7,0x221916);
        char value[24];
        std::snprintf(value,sizeof(value),std::abs(v[i]-std::round(v[i]))<.01f?"%.0f %%":"%.1f %%",v[i]);
        bool typing=selected==i && !entry.empty();
        const auto* text=typing?entry.c_str():value;
        label(d.x,d.displayY,text,std::min(i<=Growl?49.f:44.f,w*1.65f/std::strlen(text)),typing?amber:0xf5dfbd);
    }
    void drawPlate() {
        save(); scale(getWidth()/2720.f,getHeight()/1530.f);
        beginPath(); rect(0,0,2720,1530); imageFill();
        // Complete the English "AUTOMATIC" label on the original green tape.
        beginPath(); rect(1471,576,38,56); imageFill(-39,0);
        save(); translate(1490,603); rotate(-.04f);
        beginPath(); moveTo(11,-9);
        bezierTo(11,-26,-11,-26,-11,-9);
        lineTo(-11,9); bezierTo(-11,26,11,26,11,9);
        strokeColor(17,17,14); strokeWidth(8); stroke(); restore();
        char version[20];
        std::snprintf(version,sizeof(version),"v%d.%d.%d",THROAT_RIOT_MAJOR,THROAT_RIOT_MINOR,THROAT_RIOT_PATCH);
        label(1214,1490,version,26,0x312c24);
        bool same=true;
        for (unsigned i=0;i<Count;++i) same&=std::abs(v[i]-presets[preset].values[i])<.001f;
        if (!same || preset!=0 || failed) {
            box(1094,211,532,74,6,0x261a16);
            label(1360,247,failed?"SAVE FAILED":same?presets[preset].name.c_str():"CUSTOM",50,0xf7e4c2);
        }
        box(2267,197,80,162,9,0x2a1e19);
        for (int j=0;j<6;++j) {
            int c=j==5?0xff3f18:j>=3?0xffa51b:0xecce5a;
            float threshold=led[j];
            light(2287,342-25.4f*j,10,c,input>threshold);
            light(2327,342-25.4f*j,10,c,input>threshold*1.12f);
        }
        for (int i : {Rasp,Growl,Auto,Creaking,Rattle}) channel(i);
        if (!v[Character]) rotatePart(2282,1211,71,3.141593f);
        // Fill from the bare enamel between the printed switch positions.
        for (int j=0;j<2;++j) {
            const float y=1174+76*j;
            beginPath(); rect(2351,y-20,168,40);
            fillPaint(imagePattern(0,y-1212*1.5f,2720,1530*1.5f,0,plate,1)); fill();
            save(); translate(2435,y); scale(.73f,1);
            const int c=(v[Character]==j)?0x9d261e:dark;
            const auto* name=j?"[ STRIKING ]":"[ MELODIC ]";
            label(-1,0,name,40,c);
            label(1,0,name,40,c);
            restore();
        }
        if (keyboard) {
            if (selected==Character) box(2350,1278,170,6,3,dark);
            if (selected==Prev) box(931,299,90,6,3,dark);
            if (selected==Next) box(1700,299,90,6,3,dark);
            if (selected==Save) box(1833,299,200,6,3,dark);
            if (selected==Change) box(2400,370,184,6,3,dark);
        }
        if (confirm) {
            box(715,510,1290,475,32,0x191510);
            label(1360,600,"THROAT RIOT   /   LEGACY PROJECTS",45,amber);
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
        if (y>130 && y<373 && x>=2380 && x<2600) return Change;
        if (y>=193 && y<=300) {
            if (x>=920 && x<=1030) return Prev;
            if (x>=1690 && x<=1800) return Next;
            if (x>=1825 && x<=2040) return Save;
        }
        if (x>=2210 && x<=2540 && y>=1138 && y<=1286) return Character;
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
            return px>=2440 && py>=1240 && px+py>=3880;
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
        label(78,34,"THROAT RIOT",18,amber);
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
            bool same=true;
            for (unsigned i=0;i<Count;++i) same&=std::abs(v[i]-presets[preset].values[i])<.001f;
            label(260,34,failed?"Save failed":same?presets[preset].name.c_str():"Custom",14);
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
        repaint();
    }
    void stateChanged(const char* key,const char* value) override {
        if (std::string(key)=="engine") mode(std::string(value)=="legacy-02");
    }
    void mode(bool value) {
        if (legacy==value) return;
        legacy=value; confirm=false; selected=0; entry.clear(); repaint();
    }
    static constexpr float led[]={.003981072f,.012589254f,.039810717f,.12589254f,.39810717f,.79432823f};
    int inputLights(float peak) const {
        if (!usePlate())
            return int(std::ceil(16*std::clamp(1+std::log10(std::max(peak,.0001f))/3,0.f,1.f)));
        int lit=0;
        for (auto threshold:led) lit+=(peak>threshold)+(peak>threshold*1.12f);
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
                std::filesystem::create_hard_link(temp/"data",dir/(name+".throat-riot"),ec);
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
        if (id==Prev || id==Next) {
            int n=int(presets.size());
            preset=(preset+n+(id==Prev?-1:1))%n;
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
        entry.clear(); keyboard=false; selected=id; repaint();
        if (id>=Count) {action(id);return true;}
        auto now=std::chrono::steady_clock::now();
        if (id==lastClick && now-stamp<std::chrono::milliseconds(330)) {
            set(id,parameters[id].initial); lastClick=-1; return true;
        }
        lastClick=id; stamp=now;
        if (id==Character) {
            if (usePlate() && px<2349) action(id);
            else set(id,usePlate()?float(py>=1210):float(x>=519));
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
    ThroatRiotUI() : UI(1088,612) {
        loadSharedResources();

        setGeometryConstraints(800,450,true);
        const double scale=std::max(1.,getScaleFactor());
        setSize(uint(1088*scale),uint(612*scale));
        for (bool previous : {false,true}) try {
            auto dir=presetDirectory(previous);
            if (dir.empty() || !std::filesystem::is_directory(dir)) continue;
            std::vector<std::filesystem::path> paths;
            for (const auto& file:std::filesystem::directory_iterator(dir)) {
                if (file.path().extension()==(previous ? ".rasp" : ".throat-riot") &&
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
                if (previous || name.rfind("User ",0)!=0) name="Imported "+std::to_string(presets.size()+1);
                if (readPreset(in,data)) presets.push_back({name,data});
            }
        } catch (const std::filesystem::filesystem_error&) {}
    }
};
UI* createUI() { return new ThroatRiotUI(); }
END_NAMESPACE_DISTRHO
