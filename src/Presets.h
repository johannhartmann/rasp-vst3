#pragma once
#include "Controls.h"
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <locale>
#include <sstream>
#include <string>
#include <vector>

namespace whisky_and_cigars {
struct Preset { std::string name; Values values; };
inline std::vector<Preset> factory() {
    // Rasp, Growl, Creaking, Rattle, Striking (0/1), Auto.
    return {
        {"40-A-DAY SMOKER",   {35,  0,  0,  0, 0,  0}},
        {"Fine Grain",        {24,  0,  0,  0, 0, 32}},
        {"Melodic Roll",      {12, 48,  0,  0, 0, 54}},
        {"Short Creak",       { 8,  0, 71,  0, 0,  0}},
        {"Rattle · Melodic",  { 0,  0,  0, 81, 0,  0}},
        {"Rattle · Striking", { 0,  0,  0, 78, 1,  0}},

        // Close vocals and quiet verses
        {"Angel's Share",     {17,  0, 14,  0, 0, 68}},
        {"Velvet Booth",      { 9, 24,  0,  0, 0, 28}},
        {"Paper Matches",     { 0,  0, 48, 12, 0,  0}},
        {"Blue Hour",         {21,  0,  0, 38, 0, 52}},
        {"Last Call",         {34, 12, 26, 15, 0, 38}},

        // Rasp and hard consonant-to-vowel transitions
        {"Dry County",        {48,  0,  0,  0, 0,  0}},
        {"Flint & Steel",     {26,  0, 82,  0, 0, 45}},
        {"Ash on Satin",      {64,  0, 18,  0, 0, 92}},
        {"Red Eye Radio",     {53, 14,  0, 22, 1, 18}},
        {"Barrel Proof",      {72, 22, 36,  0, 0, 12}},

        // Low rolls and moving blends
        {"Cellar Door",       { 0, 42,  0,  0, 0,  0}},
        {"Black Coffee",      { 0, 60, 53,  0, 0, 44}},
        {"Oak & Ember",       {46, 32, 28, 18, 0, 45}},
        {"Midnight Freight",  {54, 74,  0,  0, 0, 86}},
        {"Gravel Road",       {28, 68, 12, 27, 0, 16}},

        // Held vowels and percussive accents
        {"Neon Halo",         {14,  0,  0, 58, 0, 35}},
        {"Smoke Rings",       { 0, 29,  0, 74, 0, 62}},
        {"Loose Change",      { 0,  0, 42, 49, 1,  0}},
        {"Snakebite",         {38,  0, 12, 66, 1, 42}},
        {"Closing Time",      {35, 65, 57, 48, 1, 33}},
    };
}
inline void writePreset(std::ostream& out,const Values& v) {
    out.imbue(std::locale::classic());
    out << "Whisky and Cigars 1\n" << std::setprecision(9);
    for (unsigned i=0;i<Count;++i)
        out << parameters[i].key << ' ' << limit(i,v[i])/parameters[i].maximum << '\n';
}
inline bool readPreset(std::istream& in,Values& v) {
    std::string line,key;
    if (!std::getline(in,line)) return false;
    if (!line.empty() && line.back()=='\r') line.pop_back();
    if (line!="Whisky and Cigars 1" && line!="Throat Riot 1" && line!="Rasp 1") return false;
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
struct PresetLocation { const char* folder; const char* extension; };
inline constexpr PresetLocation presetLocations[]={
    {"whisky-and-cigars",".whisky-and-cigars"}, {"throat-riot",".throat-riot"}, {"Rasp",".rasp"}};
inline std::filesystem::path presetDirectory(const PresetLocation& location=presetLocations[0]) {
#ifdef _WIN32
    if (const auto* home=_wgetenv(L"APPDATA"))
        return std::filesystem::path(home)/location.folder/L"Presets";
#else
    if (const auto* home=std::getenv("HOME"))
        return std::filesystem::path(home)/"Library/Application Support"/location.folder/"Presets";
#endif
    return {};
}
}
