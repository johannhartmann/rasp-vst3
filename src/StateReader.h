#pragma once
#include "Controls.h"
#include <cstdlib>
#include <string>

#ifdef START_NAMESPACE_DISTRHO
START_NAMESPACE_DISTRHO
const whisky_and_cigars::Meters* readMeters(void*);
END_NAMESPACE_DISTRHO
#endif

namespace whisky_and_cigars {
// Validate the entire DPF record before changing any parameter. An unversioned
// state must have precisely the layout written by Rasp 0.2.
struct StateReader {
    std::array<float,HostCount> values{};
    bool legacy = false;
    bool parse(const std::string& data) {
        size_t pos = 0;
        auto token = [&]() -> std::string {
            auto end = data.find('\0',pos);
            if (end == std::string::npos) return {};
            auto result = data.substr(pos,end-pos);
            pos=end+1;
            return result;
        };
        auto first=token();
        const bool old=first=="__dpf_parameters_begin__";
        if (!old) {
            if (first!="__dpf_state_begin__" || token()!="engine") return false;
            auto mode=token();
            if (mode!="independent-1" && mode!="legacy-02") return false;
            legacy=mode=="legacy-02";
            if (token()!="__dpf_state_end__" || token()!="__dpf_parameters_begin__") return false;
        } else legacy=true;
        const unsigned total=old ? 1u : Count;
        for (unsigned i=0; i<total; ++i) {
            if (token()!=parameters[i].key) return false;
            auto number=token();
            char* end=nullptr;
            float v=std::strtof(number.c_str(),&end);
            if (number.empty() || *end || !std::isfinite(v) || limit(i,v)!=v) return false;
            values[i]=v;
        }
        auto last=token();
        if (!old && last=="dpf_bypass") {
            auto bypass=token();
            if (bypass!="0" && bypass!="1") return false;
            values[Bypass]=float(bypass=="1");
            last=token();
        }
        return last=="__dpf_parameters_end__" && pos+2==data.size()
            && data[pos]=='\xfe' && data[pos+1]=='\0';
    }
};
}
