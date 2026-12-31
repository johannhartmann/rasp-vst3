#pragma once
#include "Controls.h"
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <locale>
#include <sstream>
#include <string>
#include <vector>

namespace throat_riot {
struct Preset { std::string name; Values values; };
inline std::vector<Preset> factory() {
    return {{"40-A-DAY SMOKER",{35}}, {"Fine Grain",{24,0,0,0,0,32}},
            {"Melodic Roll",{12,48,0,0,0,54}}, {"Short Creak",{8,0,71}},
            {"Rattle · Melodic",{0,0,0,81}}, {"Rattle · Striking",{0,0,0,78,1}}};
}
inline void writePreset(std::ostream& out,const Values& v) {
    out.imbue(std::locale::classic());
    out << "Throat Riot 1\n" << std::setprecision(9);
    for (unsigned i=0;i<Count;++i)
        out << parameters[i].key << ' ' << limit(i,v[i])/parameters[i].maximum << '\n';
}
inline bool readPreset(std::istream& in,Values& v) {
    std::string line,key;
    if (!std::getline(in,line)) return false;
    if (!line.empty() && line.back()=='\r') line.pop_back();
    if (line!="Throat Riot 1" && line!="Rasp 1") return false;
    Values next{};
    unsigned mask=0;
    while (std::getline(in,line)) {
        if (line.size()>256) return false;
        std::istringstream row(line);
        row.imbue(std::locale::classic());
        if (!(row>>key)) continue;
        for (unsigned i=0;i<Count;++i) if (key==parameters[i].key) {
            float value;
            if (!(row>>value) || !(row>>std::ws).eof() || !std::isfinite(value) || (mask & (1u<<i))) return false;
            next[i]=limit(i,std::clamp(value,0.f,1.f)*parameters[i].maximum);
            mask|=1u<<i;
        }
    }
    if (in.bad() || mask!=(1u<<Count)-1) return false;
    v=next;
    return true;
}
inline std::filesystem::path presetDirectory(bool previous=false) {
#ifdef _WIN32
    if (const auto* home=_wgetenv(L"APPDATA"))
        return std::filesystem::path(home)/(previous ? L"Rasp" : L"throat-riot")/L"Presets";
#else
    if (const auto* home=std::getenv("HOME"))
        return std::filesystem::path(home)/"Library/Application Support"/(previous ? "Rasp" : "throat-riot")/"Presets";
#endif
    return {};
}
}
