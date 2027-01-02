#include "WhiskyAndCigarsDSP.h"

#include <cmath>
#include <cstdio>
#include <vector>

namespace {
constexpr double tau = 6.2831853071795864769;

constexpr int pitch = 150; // Integer period at all three sample rates in this test.

struct CyclePower {
    double periodic = 0;
    double repeating = 0;
    double irregular = 0;
};

// Fold 90 steady cycles by phase. A perfect alternation changes the even and
// odd averages but leaves no within-group variation. Three groups isolate
// the deliberate period tripling at the top of the control.
CyclePower measureCycles(const std::vector<float>& audio, int rate, int groups) {
    constexpr int cycles = 90;
    const int period = rate / pitch;
    const int offset = 30 * period;
    CyclePower power;
    for (int phase = 0; phase < period; ++phase) {
        double groupMeans[3] = {};
        for (int cycle = 0; cycle < cycles; ++cycle)
            groupMeans[cycle % groups] += static_cast<double>(audio[offset + cycle * period + phase]) / (cycles / groups);
        double cycleMean = 0;
        for (int group = 0; group < groups; ++group) cycleMean += groupMeans[group] / groups;
        power.periodic += cycleMean * cycleMean;
        for (int cycle = 0; cycle < cycles; ++cycle) {
            const double repeated = groupMeans[cycle % groups] - cycleMean;
            const double irregular = audio[offset + cycle * period + phase] - groupMeans[cycle % groups];
            power.repeating += repeated * repeated / cycles;
            power.irregular += irregular * irregular / cycles;
        }
    }
    return power;
}

bool checkRate(int rate) {
    WhiskyAndCigarsDSP processor;
    processor.prepare(rate);
    const int latency = processor.latencySamples();
    if (latency < 0 || latency > rate / 20) return false;

    std::vector<float> input(2 * rate), firstPass(2 * rate);
    for (int i = 0; i < rate; ++i) {
        const double phase = tau * pitch * i / rate;
        input[i] = static_cast<float>(0.16 * (std::cos(phase) + 0.6 * std::cos(phase * 2)
                    + 0.4 * std::cos(phase * 3) + 0.2 * std::cos(phase * 5)));
    }
    for (int i = 0; i < 2 * rate; ++i) {
        const float aligned = i < latency ? 0.0f : input[i - latency];
        if (processor.process(input[i], 0.0f) != aligned) return false;
    }

    for (float amount : {0.35f, 0.50f}) {
        processor.reset();
        for (int i = 0; i < rate; ++i) firstPass[i] = processor.process(input[i], amount);
        const auto power = measureCycles(firstPass, rate, 2);
        // Clear some irregular detail, with a coherent even/odd difference
        // carrying at most a fifth of all the cycle-to-cycle variation.
        if (!(power.irregular > 0.001 * power.periodic && power.repeating < 0.25 * power.irregular)) {
            std::fprintf(stderr, "Middle-setting cycle check: %d Hz, %.0f%%, repeated=%g irregular=%g periodic=%g\n",
                         rate, 100 * amount, power.repeating, power.irregular, power.periodic);
            return false;
        }
    }

    processor.reset();
    double changed = 0.0, dryEnergy = 0.0;
    for (int i = 0; i < 2 * rate; ++i) {
        const float output = processor.process(input[i], 1.0f);
        if (!std::isfinite(output)) return false;
        firstPass[i] = output;
        if (i > rate / 4 && i < rate) {
            const double dry = input[i - latency];
            changed += (output - dry) * (output - dry);
            dryEnergy += dry * dry;
        }
        if (i > rate + rate / 2 && std::abs(output) > 1e-7f) return false;
    }
    if (changed <= dryEnergy * 1e-4) return false;
    const auto growl = measureCycles(firstPass, rate, 3);
    if (!(growl.repeating > 0.001 * growl.periodic)) return false;
    processor.reset();
    for (int i = 0; i < 2 * rate; ++i)
        if (processor.process(input[i], 1.0f) != firstPass[i]) return false;
    std::printf("%d Hz, %d latency samples, wet/dry difference %.1f dB\n",
                rate, latency, 10.0 * std::log10(changed / dryEnergy));
    return true;
}
}

int main() {
    for (int rate : {44100, 48000, 96000}) {
        if (!checkRate(rate)) {
            std::fprintf(stderr, "DSP signal check failed at %d Hz\n", rate);
            return 1;
        }
    }
}
