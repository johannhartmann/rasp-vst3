#include "DistrhoPlugin.hpp"
#include "RaspDSP.h"

#include <algorithm>
#include <atomic>
#include <cmath>

START_NAMESPACE_DISTRHO

class RaspPlugin final : public Plugin {
public:
    RaspPlugin() : Plugin(1, 0, 0) {
        sampleRateChanged(getSampleRate());
    }

protected:
    uint32_t getVersion() const override { return d_version(0, 1, 0); }

    void initAudioPort(bool input, uint32_t index, AudioPort& port) override {
        Plugin::initAudioPort(input, index, port);
        port.groupId = kPortGroupMono;
    }

    void initParameter(uint32_t, Parameter& parameter) override {
        parameter.name = "Rasp";
        parameter.symbol = "rasp";
        parameter.unit = "%";
        parameter.ranges.min = 0.0f;
        parameter.ranges.max = 100.0f;
        parameter.ranges.def = defaultPercent;
        parameter.hints = kParameterIsAutomatable;
    }

    float getParameterValue(uint32_t) const override {
        return raspPercent.load(std::memory_order_relaxed);
    }

    void setParameterValue(uint32_t, float value) override {
        if (std::isfinite(value))
            raspPercent.store(std::clamp(value, 0.0f, 100.0f), std::memory_order_relaxed);
    }

    void sampleRateChanged(double rate) override {
        dsp.prepare(rate);
        setLatency(static_cast<uint32_t>(dsp.latencySamples()));
    }

    void activate() override { dsp.reset(); }

    void run(const float** inputs, float** outputs, uint32_t frames) override {
        const float amount = getParameterValue(0) * 0.01f;
        for (uint32_t frame = 0; frame < frames; ++frame)
            outputs[0][frame] = dsp.process(inputs[0][frame], amount);
    }

private:
    static constexpr float defaultPercent = 35.0f;
    static_assert(std::atomic<float>::is_always_lock_free, "Audio parameter needs lock-free access");
    std::atomic<float> raspPercent{defaultPercent};
    RaspDSP dsp;
};

Plugin* createPlugin() { return new RaspPlugin(); }

END_NAMESPACE_DISTRHO
