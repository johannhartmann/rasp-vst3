#include "Variant.h"
#include <chrono>
#include <fstream>
#include <iostream>
#include <string>

// Input and output are 48 kHz mono float. At fixed target settings a
// lookahead gate can anticipate a stop by reading future voicing confidence.
template<int Hz> void measure(std::vector<float> x,const std::string& prefix) {
    Variant<Hz> dsp;
    dsp.prepare(48000);
    whisky_and_cigars::Values v{.55f,.58f,0,0,0,0};
    const int delay=dsp.latencySamples();
    const auto frames=x.size();
    x.resize(frames+delay+480);
    std::vector<float> wet(x.size()), confidence(x.size());
    const auto start=std::chrono::steady_clock::now();
    for (size_t i=0;i<x.size();++i) {
        wet[i]=dsp.process(x[i],v);
        confidence[i]=dsp.meters().activeRasp/v[0];
    }
    const auto duration=std::chrono::duration<double>(std::chrono::steady_clock::now()-start);
    std::cout << Hz << " analysis, " << delay << " samples, CPU wall % "
              << 100*duration.count()*48000/frames << '\n';
    for (int extra : {0,240,480}) {
        std::ofstream out(prefix+std::to_string(Hz)+"-"+std::to_string(extra)+".f32",std::ios::binary);
        for (size_t i=0;i<frames;++i) {
            const size_t j=i+delay;
            const float taper=std::min(1.f,(confidence[j+extra]+.01f)/(confidence[j]+.01f));
            float y=x[i]+taper*(wet[j]-x[i]);
            out.write(reinterpret_cast<char*>(&y),sizeof(y));
        }
    }
}
int main(int argc,char** argv) {
    if (argc!=3) return 1;
    std::ifstream in(argv[1],std::ios::binary|std::ios::ate);
    if (!in || in.tellg()<=0) return 1;
    std::vector<float> x(size_t(in.tellg())/sizeof(float));
    in.seekg(0);
    in.read(reinterpret_cast<char*>(x.data()),x.size()*sizeof(float));
    measure<12000>(x,argv[2]);
    measure<24000>(x,argv[2]);
}
