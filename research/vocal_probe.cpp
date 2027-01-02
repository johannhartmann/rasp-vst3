// Offline only. Mono float32, 48 kHz. No file I/O in the DSP.
#define WHISKY_AND_CIGARS_TRACE
#include "WhiskyAndCigarsDSP.h"
#include "dsp/ScopedFlush.h"
#include <fstream>
#include <iostream>
#include <string>

using whisky_and_cigars::Model;
using whisky_and_cigars::Values;

template<bool Wide>
int render(const Model& model, Values v, char** argv, const std::string& replay, bool pulses, bool beforeKnee) {
    VoiceProcessor<Wide> dsp;
    dsp.prepare(48000,model);
    dsp.probeBeforeKnee=beforeKnee;
    std::ifstream in(argv[1],std::ios::binary);
    std::ofstream out(argv[2],std::ios::binary), trace(argv[3],std::ios::binary);
    if (!in || !out || !trace) return 2;
    std::ifstream changes;
    if (!replay.empty()) {
        changes.open(replay,std::ios::binary);
        if (!changes) return 2;
    }
    int delay=dsp.latencySamples();
    int n=0, frames=0;
    auto process=[&](float x) {
        // Trace the full-rate output sample's matching internal time before
        // the upsampler. In this harness strides are exactly 2 or 4.
        constexpr int stride=Wide ? 2 : 4;
        const int time=n-(delay-8*stride);
        if (changes.is_open() && n%stride==0) {
            float delta=0;
            if (time>=0 && time<frames) changes.read(reinterpret_cast<char*>(&delta),sizeof(delta));
            dsp.replayExcitation(delta);
        }
        float y=dsp.process(x,v);
        if (n>=delay) out.write(reinterpret_cast<const char*>(&y),sizeof(y));
        if (n>=delay-8*stride && n%stride==0) {
            auto row=dsp.trace();
            trace.write(reinterpret_cast<const char*>(row.data()),sizeof(row));
            if (pulses) {
                float e=dsp.probeSource();
                trace.write(reinterpret_cast<const char*>(&e),sizeof(e));
            }
        }
        ++n;
    };
    float x;
    while (in.read(reinterpret_cast<char*>(&x),sizeof(x))) {
        ++frames;
        process(x);
    }
    for (int i=0;i<delay;++i) process(0);
    if (changes.is_open() && changes.rdbuf()->sgetc()!=EOF) return 3;
    return in.bad() || !out || !trace || changes.fail() ? 3 : 0;
}

int main(int argc,char** argv) {
    if (argc<10) return 1;
    const whisky_and_cigars::ScopedFlush flush(true);
    bool wide=false;
    bool pulses=false;
    bool beforeKnee=false;
    std::string replay;
    Model m;
    Values v{};
    for (int i=0;i<6;++i) v[i]=std::stof(argv[i+4])*.01f;
    for (int i=10;i<argc;++i) {
        std::string flag(argv[i]);
        if (flag=="wide") wide=true;
        else if (flag=="pulses") pulses=true;
        else if (flag=="before-knee") beforeKnee=true;
        else if (flag.find("replay=")==0) replay=flag.substr(7);
        else if (flag=="model") m=Model::candidate();
        else if (flag=="phonation") m=Model::phonation();
        else if (flag=="pulse-body") m=Model::pulseBody();
        else if (flag=="articulation") m=Model::articulation();
        else if (flag=="preferred") m=Model::preferred();
        else if (flag=="rebound") m=Model::rebound();
        else if (flag=="follow-roll") m.physics|=Model::FollowRoll;
        else if (flag=="paired-catch") m.physics|=Model::PairedCatch;
        else if (flag=="valve-rattle") m.physics|=Model::ValveRattle;
        else if (flag=="ease-hold") m.physics|=Model::EaseHold;
        else if (flag.find("protect=")==0) m.protect=std::stof(flag.substr(8));
        else if (flag=="balance") m.contacts|=Model::Balance;
        else if (flag=="feedback") m.physics|=Model::Feedback;
        else if (flag=="cluster") m.physics|=Model::Cluster;
        else if (flag=="fixed") m.physics|=Model::Static;
        else if (flag=="split") m.physics|=Model::Split;
        else if (flag=="doublet") m.physics|=Model::Doublet;
        else if (flag=="landing") m.physics|=Model::Landing;
        else if (flag=="alignment") m.physics|=Model::AlignRattle;
        else if (flag=="warm") m.contacts|=Model::Warm;
        else if (flag=="surge") m.contacts|=Model::Surge;
        else if (flag=="v3") m=Model::third();
        else if (flag.find("contacts=")==0) m.contacts=std::stoul(flag.substr(9));
        else if (flag=="v2") m=Model::previous();
        else if (flag=="excite") m.excitationOnly=true;
        else if (flag=="phrase") m.phrasing=true;
        else if (flag=="body") m.resonance=true;
        else if (flag.find("sharp=")==0) m.sharpness=std::stof(flag.substr(6));
        else if (flag=="previous-rasp") m.connected=false;
        else if (flag=="align") m.align=true;
        else if (flag=="obstruct") m.obstruct=true;
        else if (flag=="memory") m.memory=true;
        else if (flag=="cubic") m.cubic=true;
        else if (flag=="effort") m.effort=true;
        else if (flag=="polarity") m.polarity=true;
        else if (flag=="tilt") m.tilt=true;
        else if (flag=="yin") m.yin=true;
        else if (flag=="floor") m.clock=Model::LowerFloor;
        else if (flag=="coupled") m.clock=Model::Coupled;
        else if (flag=="sustain") m.clock=Model::Sustained;
        else if (flag=="filter-only") m.filterOnly=true;
        else if (flag=="original") m.clock=Model::Original;
        else if (flag=="free") m.clock=Model::Free;
        else if (flag=="air") m.air=Model::Pulsed;
        else if (flag=="stationary") m.air=Model::Stationary;
        else if (flag=="am-air") m.air=Model::Modulated;
        else if (flag=="quiet") m.air=Model::Off;
        else if (flag.find("hz=")==0) m.freeHz=std::stof(flag.substr(3));
        else if (flag.find("direct=")==0) m.direct=std::stof(flag.substr(7));
        else if (flag.find("mod=")==0) m.modulation=std::stof(flag.substr(4));
        else if (flag.find("random=")==0) m.randomness=std::stof(flag.substr(7));
        else if (flag.find("damp=")==0) m.damping=std::stof(flag.substr(5));
        else if (flag.find("shift=")==0) m.shift=std::stof(flag.substr(6));
        else { std::cerr << "Unknown option " << flag; return 1; }
    }
    return wide ? render<true>(m,v,argv,replay,pulses,beforeKnee)
                : render<false>(m,v,argv,replay,pulses,beforeKnee);
}
