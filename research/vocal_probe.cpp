// Offline only. Mono float32, 48 kHz. No file I/O in the DSP.
#define THROAT_RIOT_TRACE
#include "ThroatRiotDSP.h"
#include "dsp/ScopedFlush.h"
#include <fstream>
#include <iostream>
#include <string>

using throat_riot::Model;
using throat_riot::Values;

template<bool Wide>
int render(const Model& model, Values v, char** argv) {
    VoiceProcessor<Wide> dsp;
    dsp.prepare(48000,model);
    std::ifstream in(argv[1],std::ios::binary);
    std::ofstream out(argv[2],std::ios::binary), trace(argv[3],std::ios::binary);
    if (!in || !out || !trace) return 2;
    int delay=dsp.latencySamples();
    int n=0;
    auto process=[&](float x) {
        float y=dsp.process(x,v);
        // Trace the full-rate output sample's matching internal time before
        // the upsampler. In this harness strides are exactly 2 or 4.
        constexpr int stride=Wide ? 2 : 4;
        if (n>=delay) out.write(reinterpret_cast<const char*>(&y),sizeof(y));
        if (n>=delay-8*stride && n%stride==0) {
            auto row=dsp.trace();
            trace.write(reinterpret_cast<const char*>(row.data()),sizeof(row));
        }
        ++n;
    };
    float x;
    while (in.read(reinterpret_cast<char*>(&x),sizeof(x))) process(x);
    for (int i=0;i<delay;++i) process(0);
    return in.bad() || !out || !trace ? 3 : 0;
}

int main(int argc,char** argv) {
    if (argc<10) return 1;
    const throat_riot::ScopedFlush flush(true);
    bool wide=false;
    Model m;
    Values v{};
    for (int i=0;i<6;++i) v[i]=std::stof(argv[i+4])*.01f;
    for (int i=10;i<argc;++i) {
        std::string flag(argv[i]);
        if (flag=="wide") wide=true;
        else if (flag=="model") m=Model::candidate();
        else if (flag.find("protect=")==0) m.protect=std::stof(flag.substr(8));
        else if (flag=="balance") m.contacts|=Model::Balance;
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
        else if (flag=="quiet") m.air=Model::Off;
        else if (flag.find("hz=")==0) m.freeHz=std::stof(flag.substr(3));
        else if (flag.find("direct=")==0) m.direct=std::stof(flag.substr(7));
        else if (flag.find("mod=")==0) m.modulation=std::stof(flag.substr(4));
        else if (flag.find("random=")==0) m.randomness=std::stof(flag.substr(7));
        else if (flag.find("damp=")==0) m.damping=std::stof(flag.substr(5));
        else if (flag.find("shift=")==0) m.shift=std::stof(flag.substr(6));
        else { std::cerr << "Unknown option " << flag; return 1; }
    }
    return wide ? render<true>(m,v,argv) : render<false>(m,v,argv);
}
