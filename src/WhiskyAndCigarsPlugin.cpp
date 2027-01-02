#include "DistrhoPlugin.hpp"
#include "WhiskyAndCigarsDSP.h"
#include "dsp/ScopedFlush.h"
#include <cstring>

START_NAMESPACE_DISTRHO

class WhiskyAndCigarsPlugin final : public Plugin {
public:
    WhiskyAndCigarsPlugin() : Plugin(whisky_and_cigars::HostCount, 0, 1) {
        for (unsigned i=0; i<whisky_and_cigars::Count; ++i) values[i] = whisky_and_cigars::parameters[i].initial;
        sampleRateChanged(getSampleRate());
    }
    whisky_and_cigars::Meters meters;

protected:
    uint32_t getVersion() const override { return d_version(WHISKY_AND_CIGARS_MAJOR, WHISKY_AND_CIGARS_MINOR, WHISKY_AND_CIGARS_PATCH); }

    void initAudioPort(bool input, uint32_t index, AudioPort& port) override {
        Plugin::initAudioPort(input, index, port);
        port.groupId = kPortGroupMono;
    }

    void initParameter(uint32_t i, Parameter& p) override {
        if (i==whisky_and_cigars::Bypass) { p.initDesignation(kParameterDesignationBypass); return; }
        const auto& spec = whisky_and_cigars::parameters[i];
        p.name = spec.name;
        p.symbol = spec.key;
        p.ranges.min = 0;
        p.ranges.max = spec.maximum;
        p.ranges.def = spec.initial;
        p.hints = kParameterIsAutomatable;
        if (i != whisky_and_cigars::Character) { p.unit = "%"; return; }
        p.hints |= kParameterIsInteger;
        p.enumValues.count = 2;
        p.enumValues.restrictedMode = true;
        auto* choices = new ParameterEnumerationValue[2];
        choices[0].value = 0;
        choices[0].label = "Melodic";
        choices[1].value = 1;
        choices[1].label = "Striking";
        p.enumValues.values = choices;
    }
    void initState(uint32_t, State& state) override {
        state.key = "engine";
        state.defaultValue = "independent-1";
        state.label = "Engine";
    }
    String getState(const char*) const override {
        return meters.legacy.load() ? "legacy-02" : "independent-1";
    }
    void setState(const char* key, const char* value) override {
        if (std::strcmp(key,"engine")==0)
            meters.legacy.store(std::strcmp(value,"legacy-02")==0);
    }
    float getParameterValue(uint32_t i) const override {
        if (i==whisky_and_cigars::Bypass) return bypass.load()?1.f:0.f;
        return values[i].load(std::memory_order_relaxed);
    }
    void setParameterValue(uint32_t i, float value) override {
        if (i==whisky_and_cigars::Bypass) bypass.store(value>=.5f);
        if (i < whisky_and_cigars::Count && std::isfinite(value))
            values[i].store(whisky_and_cigars::limit(i,value),std::memory_order_relaxed);
    }
    void sampleRateChanged(double rate) override {
        dsp.prepare(rate);
        fadeStep = float(1/(rate*.004));
        decay = float(std::exp(-1/(.24*rate)));
        setLatency(static_cast<uint32_t>(dsp.latencySamples()));
    }
    void activate() override { dsp.reset(); peak = 0; fade = -1; oldMode = meters.legacy.load(); }

    void run(const float** inputs, float** outputs, uint32_t frames) override {
        const bool legacy = meters.legacy.load();
        const whisky_and_cigars::ScopedFlush flush(!legacy);
        if (oldMode != legacy) { dsp.reset(); oldMode = legacy; }
        const bool dry=bypass.load();
        if (fade<0 && frames>0) fade=float(dry);
        whisky_and_cigars::Values v;
        for (unsigned i=0; i<whisky_and_cigars::Count; ++i)
            v[i] = getParameterValue(i) * (i==whisky_and_cigars::Character ? 1.f : .01f);
        for (uint32_t frame = 0; frame < frames; ++frame) {
            float x = inputs[0][frame];
            if (!std::isfinite(x)) x = 0;
            peak = std::max(std::abs(x), peak*decay);
            const float processed = legacy ? dsp.process(x,v[0]) : dsp.process(x,v);
            fade = std::clamp(fade+(dry?fadeStep:-fadeStep),0.f,1.f);
            outputs[0][frame] = fade==0 ? processed : fade==1 ? dsp.drySample()
                : processed+fade*(dsp.drySample()-processed);
        }
        meters.input.store(peak, std::memory_order_relaxed);
        meters.rasp.store((1-fade)*dsp.meters().activeRasp, std::memory_order_relaxed);
        meters.growl.store((1-fade)*dsp.meters().activeGrowl, std::memory_order_relaxed);
    }

private:
    std::atomic<float> values[whisky_and_cigars::Count]{};
    std::atomic<bool> bypass{false};
    float fade=-1, fadeStep=0;
    bool oldMode = false;
    float peak = 0, decay = 0;
    WhiskyAndCigarsDSP dsp;
};

const whisky_and_cigars::Meters* readMeters(void* plugin) {
    return plugin ? &static_cast<WhiskyAndCigarsPlugin*>(static_cast<Plugin*>(plugin))->meters : nullptr;
}
Plugin* createPlugin() { return new WhiskyAndCigarsPlugin(); }

END_NAMESPACE_DISTRHO
