#pragma once
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>

namespace whisky_and_cigars {
enum Param : unsigned { Rasp, Growl, Creaking, Rattle, Character, Auto, Count };
inline constexpr unsigned Bypass=Count, HostCount=Count+1;
struct Parameter { const char *name, *key; float maximum, initial; };
inline constexpr Parameter parameters[Count]{
    {"Rasp", "rasp", 100, 35}, {"Growl", "growl", 100, 0},
    {"Creaking", "creaking", 100, 0}, {"Rattle", "rattle", 100, 0},
    {"Rattle Character", "rattle_character", 1, 0}, {"Auto", "auto", 100, 0}
};
using Values = std::array<float, Count>;
inline float limit(unsigned id, float v) {
    if (!std::isfinite(v)) return parameters[id].initial;
    return id == Character ? float(v >= .5f) : std::clamp(v, 0.f, parameters[id].maximum);
}
static_assert(std::atomic<float>::is_always_lock_free && std::atomic<bool>::is_always_lock_free);
struct Meters {
    std::atomic<float> input{0}, rasp{0}, growl{0};
    std::atomic<bool> legacy{false};
};
}
