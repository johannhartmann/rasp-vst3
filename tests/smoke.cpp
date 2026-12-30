#include "RaspDSP.h"

#include <cmath>
#include <cstdio>
#include <vector>

namespace {
constexpr double tau = 6.2831853071795864769;

bool checkRate(int rate) {
    RaspDSP processor;
    processor.prepare(rate);
    const int latency = processor.latencySamples();
    if (latency < 0 || latency > rate / 20) return false;

    std::vector<float> input(2 * rate), firstPass(2 * rate);
    for (int i = 0; i < rate; ++i) {
        const double phase = tau * 180.0 * i / rate;
        input[i] = static_cast<float>(0.16 * (std::cos(phase) + 0.6 * std::cos(phase * 2)
                    + 0.4 * std::cos(phase * 3) + 0.2 * std::cos(phase * 5)));
    }
    for (int i = 0; i < 2 * rate; ++i) {
        const float aligned = i < latency ? 0.0f : input[i - latency];
        if (processor.process(input[i], 0.0f) != aligned) return false;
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
