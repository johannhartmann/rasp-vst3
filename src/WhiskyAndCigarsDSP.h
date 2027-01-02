#pragma once

#include "dsp/Motion.h"
#include "dsp/Correlation.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <vector>

// Single-channel causal processor. Call prepare() off the audio thread.
// The delayed original stays intact. Only a formant-filtered excitation
// difference is added, so zero amount returns the latency-aligned input.
template<bool Wide>
class VoiceProcessor {
    template <std::size_t N> struct Ring {
        static_assert((N & (N - 1)) == 0, "power-of-two ring size required");
        std::array<float, N> data{};
        std::size_t position = 0;
        void push(float sample) noexcept {
            position = (position + 1) & (N - 1);
            data[position] = sample;
        }
        float at(int age) const noexcept {
            return data[(position - static_cast<std::size_t>(age)) & (N - 1)];
        }
        float cubic(float age) const noexcept {
            const int i=static_cast<int>(age);
            const float t=age-i;
            const float a=at(i-1), b=at(i), c=at(i+1), d=at(i+2);
            return b+.5f*t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)));
        }
        float interpolate(float age) const noexcept {
            const int i = static_cast<int>(age);
            const float fraction = age - i;
            return at(i) + fraction * (at(i + 1) - at(i));
        }
    };

    static constexpr int halfFilter = 8;
    static constexpr int order = Wide ? 22 : 14;
    static constexpr int pitchStride = 3;
    static constexpr float pi = 3.14159265358979323846f;

    Ring<2048> fullInput;
    Ring<1024> speech, emphasis, excitation;
    Ring<1024> pitchAudio;
    int pitchStep=1, pitchPhase=0;
    float positive=0, negative=0, polarity=0;
    // At most 25 internal samples of look-ahead at 35.999 kHz.
    std::array<std::array<float,order>,32> coefficients{};
    unsigned head=0;
    Ring<32> difference;
    int wetHistory=0;
    std::array<float, order> targetK{}, k{}, analysisMemory{};
    std::array<float, order + 1> synthesisMemory{};
    std::array<float, 384> pitchScore{};
    // Scratch for the lag-parallel pitch search. Every used element is
    // overwritten per analysis hop. No wraparound or allocation in the scan.
    std::array<float, 1024> pitchSnapshot{};
    std::array<float, 384> pitchCross{}, pitchEnergy{};
    std::array<float, Wide ? 896 : 480> lpcFrame{}, window{};
    std::vector<float> downFilter;
    std::vector<std::array<float, 2 * halfFilter + 1>> upFilter;
    int stride = 4, phaseInStride = 0, hopClock = 0;
    int hop = 72, frameLength = 288, compareLength = 100;
    int minLag = 6, maxLag = 72, baseDelay = 8, delay = 96;
    int filled = 0, cycleInThree = 0, zeroCount = 0, sleepAfter = 12000;
    int quietFrames = 0;
    float rate = 12000.f, control = 0, controlSlew = 0, kSlew = 0;
    float periodicSlew = 0, gateAttack = 0, gateRelease = 0;
    float pitchLP = 0, pitchLP2 = 0, pitchPole = 0, previousInput = 0;
    float period = 70.f, targetPeriod = 70.f, tracking = 0, periodSlew = 0;
    float shortError = 0, shortPower = 0, fastPower = 0, slowPower = 0;
    float slowSlew = 0, gate = 0, deEmph = 0;
    float cycle = 0, peak = 0, peakPosition = 0, steering = 0;
    bool odd = false, evaluatedPeak = false;
    float oldVariation = 0, variation = 0, lastVariation = 0, wear = 0;
    struct Closure {
        float timing = 0, level = 0, pressure = 0;
    };
    Closure previousClosure{}, nextClosure{};
    float burst = 0;
    float residualPower = 0, residualSlew = 0;
    std::uint32_t randomState = 0x6a09e667u, grainState = 0xadf8543bu;

    static float clamp01(float x) noexcept { return std::clamp(x, 0.f, 1.f); }
    static float smooth(float x) noexcept {
        x = clamp01(x);
        return x * x * (3.f - 2.f * x);
    }
    static float onePole(float seconds, float sampleRate) noexcept {
        return -std::expm1(-1.f / (seconds * sampleRate));
    }
    static float filterKernel(float t) noexcept {
        if (std::abs(t) >= halfFilter) return 0.f;
        const float windowValue = 0.42f + 0.50f * std::cos(pi * t / halfFilter)
                                   + 0.08f * std::cos(2.f * pi * t / halfFilter);
        constexpr float bandwidth = 0.84f;
        const float sinc = std::abs(t) < 1.e-6f ? bandwidth
                         : std::sin(pi * bandwidth * t) / (pi * t);
        return sinc * windowValue;
    }
    static float signedVariation(std::uint32_t& state) noexcept {
        state ^= state << 13;
        state ^= state >> 17;
        state ^= state << 5;
        return static_cast<float>(state >> 8) * (2.f / 16777216.f) - 1.f;
    }

    void chooseClosure() noexcept {
        previousClosure = nextClosure;
        // A random onset can reinforce a decaying group of closures. Both its
        // probability and decay use seconds, so the grain does not settle on
        // every second or third pulse as pitch changes.
        const float seconds = period / rate;
        burst *= std::exp(-seconds / 0.021f);
        const float onsetProbability = -std::expm1(-seconds / 0.036f);
        if (0.5f * (signedVariation(grainState) + 1.f) < onsetProbability)
            burst += (1.f - burst) * (0.76f + 0.24f * signedVariation(grainState));
        const float scatter = 0.40f + 1.05f * burst;
        const float irregular = signedVariation(grainState);
        nextClosure.timing = 0.22f * previousClosure.timing + 0.78f * scatter * irregular;
        nextClosure.level = scatter * (0.56f * signedVariation(grainState) - 0.34f * irregular);
        nextClosure.pressure = 0.13f + burst * (0.73f + 0.23f * signedVariation(grainState));
    }
    void analysePitch(bool modern) noexcept {
        // Normalized correlation uses equal-length windows at all lags.
        float energy = 0;
        for (int j = 0; j < compareLength; ++j) {
            const float x = pitchAudio.at(j * pitchStride);
            energy += x * x;
        }
        if (energy < compareLength * 1.e-9f) { tracking = 0; return; }
        if (modern) {
            const int last=(compareLength-1)*pitchStride+maxLag+1;
            for (int i=0;i<=last;++i) pitchSnapshot[i]=pitchAudio.at(i);
            whisky_and_cigars::pitchSums(pitchSnapshot.data(),compareLength,pitchStride,motion.model.yin ? 1 : minLag-1,maxLag+1,
                            pitchCross.data(),pitchEnergy.data());
        }
        float strongest = 0, running=0;
        for (int lag = motion.model.yin ? 1 : minLag - 1; lag <= maxLag + 1; ++lag) {
            float cross = 0, referenceEnergy = 0;
            if (modern) {
                cross=pitchCross[lag];
                referenceEnergy=pitchEnergy[lag];
            } else for (int j = 0; j < compareLength; ++j) {
                const float y = pitchAudio.at(j * pitchStride + lag);
                cross += pitchAudio.at(j * pitchStride) * y;
                referenceEnergy += y * y;
            }
            float score=cross/std::sqrt(1.e-18f+energy*referenceEnergy);
            if (motion.model.yin) {
                float diff=std::max(0.f,energy+referenceEnergy-2*cross);
                running+=diff;
                score=running>1.e-18f ? 1-diff*lag/running : 0;
            }
            pitchScore[lag] = score;
            if (lag >= minLag && lag <= maxLag) strongest = std::max(strongest, score);
        }
        int best = 0;
        const float threshold = std::max(0.58f, strongest - 0.065f);
        for (int lag = minLag; lag <= maxLag; ++lag) {
            const float q = pitchScore[lag];
            if (q >= threshold && q > pitchScore[lag - 1] && q >= pitchScore[lag + 1]) {
                best = lag;
                break;
            }
        }
        if (best == 0) { tracking = 0; return; }
        const float l = pitchScore[best - 1], m = pitchScore[best], r = pitchScore[best + 1];
        const float denominator = l - 2.f * m + r;
        const float offset = denominator < -1.e-6f
                           ? std::clamp(0.5f * (l - r) / denominator, -0.5f, 0.5f) : 0;
        const float estimate = (best + offset)*pitchStep;
        if (tracking < 0.05f || std::abs(std::log(estimate / period)) > 0.22f) {
            period = estimate;
            gate *= 0.5f;
            steering = 0;
        }
        targetPeriod = estimate;
        tracking = smooth((m - 0.58f) / 0.30f);
    }

    void analyseEnvelope(bool modern) noexcept {
        // Mild diagonal loading keeps a nearly sinusoidal vowel from producing
        // very narrow, high-gain synthesis resonances.
        std::array<double, order + 1> autocorrelation{}, a{}, next{};
        for (int i = 0; i < frameLength; ++i)
            lpcFrame[i] = emphasis.at(i) * window[i];
        // At high F0, LPC can fit an individual harmonic as if it were a
        // narrow formant. Smooth the envelope in frequency by tapering lags.
        const double smoothing = 2.0 * pi * std::max(40.f / rate, 0.32f / targetPeriod);
        // Accumulate adjacent lags together. Independent sums allow SIMD
        // without changing the order of the samples in any individual lag.
        if constexpr (Wide) {
            for (int i=0; i<order; ++i)
                for (int j=0; j<=i; ++j)
                    autocorrelation[j]+=double(lpcFrame[i])*lpcFrame[i-j];
            for (int i=order; i<frameLength; ++i)
                for (int j=0; j<=order; ++j)
                    autocorrelation[j]+=double(lpcFrame[i])*lpcFrame[i-j];
        } else {
            for (int lag=0; lag<=order; ++lag) {
                double sum=0;
                for (int i=lag; i<frameLength; ++i)
                    sum+=double(lpcFrame[i])*lpcFrame[i-lag];
                autocorrelation[lag]=sum;
            }
        }
        for (int lag=0; lag<=order; ++lag) {
            const double width=lag*smoothing;
            autocorrelation[lag]*=std::exp(-0.5*width*width);
        }
        if (autocorrelation[0] < 1.e-11) { targetK.fill(0); return; }
        double error = autocorrelation[0] * 1.004 + 1.e-12;
        a[0] = 1;
        for (int n = 1; n <= order; ++n) {
            double cross = autocorrelation[n];
            for (int i = 1; i < n; ++i) cross += a[i] * autocorrelation[n - i];
            const double reflection = std::clamp(-cross / error, -0.976, 0.976);
            targetK[n - 1] = static_cast<float>(reflection);
            next[0] = 1;
            for (int i = 1; i < n; ++i) next[i] = a[i] + reflection * a[n - i];
            next[n] = reflection;
            a = next;
            error = std::max(1.e-12, error * (1.0 - reflection * reflection));
        }
        if (modern) motion.tract.analyse(a);
    }

    void advanceCycle(float source, bool legacy) noexcept {
        // Nudge the oscillator toward a strong local residual peak once per
        // cycle. An octave error or ambiguous closure can still unlock it.
        if (motion.model.polarity && !legacy) {
            float decay=1-6.f/rate;
            positive=std::max(source,positive*decay);
            negative=std::max(-source,negative*decay);
            if (positive>negative*1.14f) polarity=1;
            if (negative>positive*1.14f) polarity=-1;
        }
        if (cycle > 0.75f || (cycle < 0.25f && !evaluatedPeak)) {
            const float level = polarity==0 ? std::abs(source) : polarity*source;
            if (level > peak) {
                peak = level;
                peakPosition = cycle > 0.75f ? cycle - 1.f : cycle;
            }
        } else if (cycle >= 0.25f && !evaluatedPeak) {
            steering = tracking * 0.32f * peakPosition;
            peak = peakPosition = 0;
            evaluatedPeak = true;
        }
        cycle += (1.f - steering) / period;
        if (cycle >= 1.f) {
            cycle -= 1.f;
            odd = !odd;
            evaluatedPeak = false;
            if (!legacy) return;
            cycleInThree = (cycleInThree + 1) % 3;
            lastVariation = oldVariation;
            oldVariation = variation;
            variation = signedVariation(randomState);
            wear = 0.72f * wear + 0.28f * signedVariation(randomState);
            chooseClosure();
        }
    }

    float raspDifference(float source) const noexcept {
        // Hold one set of parameters throughout each closure and transition
        // smoothly to the next set in the open part of the estimated cycle.
        const float cross = smooth((cycle - 0.19f) / 0.57f);
        const float timing = previousClosure.timing + cross * (nextClosure.timing - previousClosure.timing);
        const float level = previousClosure.level + cross * (nextClosure.level - previousClosure.level);
        const float pressure = previousClosure.pressure + cross * (nextClosure.pressure - previousClosure.pressure);
        const float relativePhase = cycle < 0.5f ? cycle : cycle - 1.f;
        const float closure = smooth(1.f - std::abs(relativePhase) / 0.27f);
        const float accent = 0.85f + 0.25f * smooth((fastPower / (slowPower + 1.e-10f) - 0.60f) / 1.3f);
        const float strength = pressure * accent;

        // Displace a real pulse a little and squeeze the flanks near closure.
        // Pulling the two flanks in opposite directions changes pulse width.
        const float maxShift = std::min(0.048f * period, 0.64f * (baseDelay - 1.f));
        const float squeeze = std::min(0.036f * period, 0.30f * (baseDelay - 1.f));
        const float age = std::clamp(baseDelay + maxShift * timing
                                   - squeeze * strength * (relativePhase / 0.14f) * closure,
                                     1.f, 2.f * baseDelay);
        const float warped = excitation.interpolate(age);
        // Short, source-derived delayed return changes the slope and spectral
        // balance of selected closures. Its delay and strength follow the
        // same event, so the resulting grain follows articulation.
        const float returnDelay = rate * (0.00024f + 0.00055f * strength);
        const float edge = warped - excitation.interpolate(age + returnDelay);
        const float colour = (0.20f + 1.35f * strength) * (0.17f + 0.83f * closure);
        return (1.f + 0.75f * level) * warped - source + colour * edge;
    }

    float growlDifference(float source) const noexcept {
        // This branch retains the pronounced low oscillator at the top end.
        const float timeVariation = lastVariation + (oldVariation - lastVariation) * smooth(cycle);
        const float warp = std::min(0.032f * period, baseDelay - 1.f)
                         * (0.32f + 0.68f * control) * timeVariation;
        const float warped = excitation.interpolate(baseDelay + warp);
        const float alternating = (0.42f + 0.23f * control) * (1.f + 0.40f * wear);
        const float halfRate = (odd ? -1.f : 1.f) * std::cos(pi * cycle);
        const float thirdPhase = (cycleInThree + cycle) / 3.f;
        const float thirdRate = std::cos(2.f * pi * thirdPhase);
        const float amplitude = 0.96f + 0.22f * alternating * halfRate
                              + 0.62f * thirdRate + 0.105f * timeVariation;
        auto pulse = [](float phase, float centre, float radius) noexcept {
            const float distance = std::abs(phase - centre);
            return smooth(1.f - std::min(distance, 1.f - distance) / radius);
        };
        const float secondary = pulse(thirdPhase, 0.07f, 0.105f)
                              - 0.35f * pulse(thirdPhase, 0.85f, 0.30f);
        const float drive = (1.f + 0.24f * wear) * std::sqrt(residualPower);
        return amplitude * warped - source + 1.15f * drive * secondary;
    }

    whisky_and_cigars::MotionModel<order> motion;
#ifdef WHISKY_AND_CIGARS_TRACE
    whisky_and_cigars::Synthesis<order> referenceFilter;
    float reconstructionError=0;
    float probeDelta=0;
    bool probeReplay=false;
#endif
    float transform(float sample, const whisky_and_cigars::Values* controls) noexcept {
        speech.push(sample);
        const float pre = sample - (motion.model.tilt ? .92f : .78f) * previousInput;
        previousInput = sample;
        emphasis.push(pre);
        pitchLP += pitchPole * (sample - pitchLP);
        pitchLP2 += pitchPole * (pitchLP - pitchLP2);
        if (++pitchPhase>=pitchStep) {
            pitchPhase=0;
            pitchAudio.push(motion.model.yin ? excitation.at(0) : pitchLP2);
        }
        if (filled < 2048) ++filled;
        if (++hopClock >= hop) {
            hopClock = 0;
            if (filled >= (maxLag + compareLength * pitchStride + 2)*pitchStep) analysePitch(controls!=nullptr);
            analyseEnvelope(controls!=nullptr);
        }
        period += periodSlew * (targetPeriod - period);
        float forward = pre, backward = pre;
        for (int i = 0; i < order; ++i) {
            k[i] += kSlew * (targetK[i] - k[i]);
            const float previous = analysisMemory[i];
            analysisMemory[i] = backward;
            backward = previous + k[i] * forward;
            forward += k[i] * previous;
        }
        excitation.push(forward);
        const float source = excitation.at(baseDelay);
        advanceCycle(source,controls==nullptr);

        const float original = speech.at(baseDelay);
        const float reference = speech.interpolate(baseDelay + period);
        const float mismatch = original - reference;
        shortError += periodicSlew * (mismatch * mismatch - shortError);
        shortPower += periodicSlew * (original * original + reference * reference - shortPower);
        fastPower += periodicSlew * (original * original - fastPower);
        slowPower += slowSlew * (original * original - slowPower);
        const float localConfidence = smooth((0.89f - shortError / (shortPower + 1.e-10f)) / 0.64f);
        const float onset = smooth((6.f - fastPower / (slowPower + 1.e-10f)) / 3.f);
        const float level = smooth((slowPower - 1.e-9f) / 2.e-8f);
        const float wanted = tracking * localConfidence * onset * level;
        gate += (wanted < gate ? gateRelease : gateAttack) * (wanted - gate);

        if (controls) {
            // The residual in the delay line belongs to an earlier analysis
            // frame. Pair it with the reflection coefficients from that instant.
            if (motion.model.align) coefficients[head]=k;
            const auto& synced=motion.model.align ? coefficients[(head-baseDelay)&31u] : k;
            head=(head+1)&31u;
#ifdef WHISKY_AND_CIGARS_TRACE
            reconstructionError=referenceFilter.run(source+probeDelta,synced,0,0,motion.model.tilt ? .92f : .78f)-original;
            // Offline only. Full band = reconstructed carrier + the dry
            // complement outside the analysis band. Keep dry pitch tracking.
            if (probeReplay) return reconstructionError;
#endif
            float live=localConfidence;
            if (motion.model.physics & whisky_and_cigars::Model::Doublet) {
                // Use the existing lookahead to close before a cut to silence
                // or room tone. Ignore brief zero crossings and let isolated
                // noise samples reopen the gate by at most one step.
                const float ahead=fullInput.at(0);
                bool quiet=ahead*ahead<=.0025f*fastPower+1.e-10f;
                quietFrames=std::clamp(quietFrames+(quiet ? 1 : -1),0,baseDelay);
                live*=smooth(1.5f*(1.f-float(quietFrames)/baseDelay));
            }
            return motion.run(*controls,gate,period,cycle,fastPower,slowPower,reference,live,
                              speech,excitation,baseDelay,synced);
        }
        residualPower += residualSlew * (source * source - residualPower);
        // Full-band dry and the confidence gate are shared, but the two
        // excitation models have independent control and random sequences.
        const float growl = smooth((control - 0.65f) / 0.33f);
        const float rasp = growl < 1.f ? raspDifference(source) : 0.f;
        const float growlDelta = growl > 0.f ? growlDifference(source) : 0.f;
        float delta = gate * ((1.f - growl) * rasp + growl * growlDelta);
        // Running only the difference through the inverse lattice preserves the
        // full-band dry voice, including the unprocessed upper frequencies.
        for (int i = order - 1; i >= 0; --i) {
            delta -= k[i] * synthesisMemory[i];
            synthesisMemory[i + 1] = synthesisMemory[i] + k[i] * delta;
        }
        synthesisMemory[0] = delta;
        deEmph = delta + 0.78f * deEmph;
        const float ceiling = 2.4f * std::sqrt(slowPower + 1.e-12f);
        return std::clamp(deEmph, -ceiling, ceiling);
    }

public:
    void prepare(double sampleRate, whisky_and_cigars::Model model={}) {
        motion.model=model;
        const float fs = static_cast<float>(std::clamp(sampleRate, 8000.0, 384000.0));
        stride = std::max(1, static_cast<int>(std::round(fs / (Wide ? 24000.f : 12000.f))));
        rate = fs / stride;
        motion.prepare(rate);
        pitchStep=Wide && rate>=18000.f ? 2 : 1;
        const float pitchRate=rate/pitchStep;
        hop = static_cast<int>(std::round(0.006f * rate));
        frameLength = std::clamp(static_cast<int>(std::round(0.024f * rate)), 80, static_cast<int>(window.size()));
        compareLength = static_cast<int>(std::round(0.024f * pitchRate / pitchStride));
        minLag = std::max(2, static_cast<int>(std::floor(pitchRate / 720.f)));
        maxLag = std::min(381, static_cast<int>(std::ceil(pitchRate / 58.f)));
        baseDelay = std::max(2, static_cast<int>(std::round(0.0007f * rate)));
        delay = (2 * halfFilter + baseDelay) * stride;
        sleepAfter = static_cast<int>(0.18f * fs);
        residualSlew = onePole(0.008f, rate);
        controlSlew = onePole(0.006f, fs);
        kSlew = onePole(0.004f, rate);
        periodSlew = onePole(0.0025f, rate);
        periodicSlew = onePole(0.0025f, rate);
        gateAttack = onePole(0.009f, rate);
        gateRelease = onePole(0.0016f, rate);
        slowSlew = onePole(0.023f, rate);
        pitchPole = 1.f - std::exp(-2.f * pi * 1150.f / rate);
        for (int i = 0; i < frameLength; ++i)
            window[i] = 0.5f - 0.5f * std::cos(2.f * pi * i / (frameLength - 1));
        downFilter.resize(2 * halfFilter * stride + 1);
        float total = 0;
        for (int j = 0; j < static_cast<int>(downFilter.size()); ++j) {
            downFilter[j] = filterKernel(static_cast<float>(j) / stride - halfFilter);
            total += downFilter[j];
        }
        for (auto& coefficient : downFilter) coefficient /= total;
        upFilter.resize(stride);
        for (int p = 0; p < stride; ++p) {
            total = 0;
            for (int j = 0; j <= 2 * halfFilter; ++j) {
                upFilter[p][j] = filterKernel(j + static_cast<float>(p) / stride - halfFilter);
                total += upFilter[p][j];
            }
            for (auto& coefficient : upFilter[p]) coefficient /= total;
        }
        reset();
    }

    void reset() noexcept {
        motion.reset();
        head=pitchPhase=0;
        coefficients={};
        positive=negative=polarity=0;
#ifdef WHISKY_AND_CIGARS_TRACE
        referenceFilter={};
        reconstructionError=0;
#endif
        wetHistory=0;
        fullInput = {}; speech = {}; emphasis = {}; excitation = {};
        pitchAudio = {}; difference = {};
        targetK.fill(0); k.fill(0); analysisMemory.fill(0); synthesisMemory.fill(0);
        phaseInStride = hopClock = filled = 0;
        control = pitchLP = pitchLP2 = previousInput = tracking = 0;
        shortError = shortPower = fastPower = slowPower = gate = deEmph = 0;
        cycle = peak = peakPosition = steering = 0;
        oldVariation = variation = lastVariation = wear = 0;
        cycleInThree = zeroCount = quietFrames = 0;
        residualPower = burst = 0;
        previousClosure = nextClosure = {};
        grainState = 0xadf8543bu;
        odd = evaluatedPeak = false;
        period = targetPeriod = rate / 160.f;
        randomState = 0x6a09e667u;
    }

    int latencySamples() const noexcept { return delay; }

    float drySample() const noexcept { return fullInput.at(delay); }
#ifdef WHISKY_AND_CIGARS_TRACE
    // Offline probe only. Capture the full-rate sum before peak protection.
    bool probeBeforeKnee=false;
    float probeSource() const noexcept { return excitation.at(baseDelay); }
    void replayExcitation(float delta) noexcept {
        probeReplay=true;
        probeDelta=delta;
    }
    static float testHalfSample(float a,float b,float c,float d) noexcept {
        Ring<8> ring;
        for (auto v : {d,c,b,a}) ring.push(v);
        return ring.cubic(1.5f);
    }
    std::array<float,26> trace() const noexcept {
        auto& h=motion.history();
        auto formants=motion.tract.resonances();
        return {rate/period,gate,cycle,h.source.clock.phase,h.source.clock.divisor,
                h.source.clock.hz,h.pulses.depth,h.source.depth,h.engagement,h.pressure,
                reconstructionError,speech.at(baseDelay),polarity,h.bend,
                h.source.rasp.prev,h.source.growl.prev,h.source.strain,h.source.accent,
                formants[0],formants[1],formants[2],formants[3],
                h.source.focus,h.source.expression,motion.activeRasp,motion.activeGrowl};
    }
#endif
    const auto& meters() const noexcept { return motion; }

    float process(float input, const whisky_and_cigars::Values& controls) noexcept {
        return process(std::isfinite(input) ? std::clamp(input,-64.f,64.f) : 0.f, 1, &controls);
    }
    float process(float input, float amount, const whisky_and_cigars::Values* controls = nullptr) noexcept {
        amount = clamp01(amount);
        if (input != 0.f) zeroCount = 0;
        else if (zeroCount >= sleepAfter) {
            if (!controls) control += controlSlew * (amount - control);
            if (amount == 0.f && control < 1.e-7f) control = 0.f;
            return 0.f;
        } else if (++zeroCount == sleepAfter) {
            // Clear tails when digital silence persists, avoiding denormal
            // arithmetic during a DAW's idle transport.
            const float retainedControl = control;
            reset();
            control = retainedControl;
            zeroCount = sleepAfter;
        }
        fullInput.push(input);
        if (!controls) control += controlSlew * (amount - control);
        if (amount == 0 && control < 1.e-7f) control = 0;
        if (phaseInStride == 0) {
            float low = 0;
            for (int j = 0; j < static_cast<int>(downFilter.size()); ++j)
                low += downFilter[j] * fullInput.at(j);
            const float delta=transform(low,controls);
            difference.push(delta);
            if (delta!=0) wetHistory=2*halfFilter+1;
            else if (wetHistory) --wetHistory;
        }
        float wet = 0;
        if (wetHistory && (controls || control > 0)) {
            const auto& taps = upFilter[phaseInStride];
            for (int j = 0; j <= 2 * halfFilter; ++j) wet += taps[j] * difference.at(j);
        }
        if (++phaseInStride == stride) phaseInStride = 0;
        // Avoid arithmetic on the dry sample when the new effect is off.
        // This also preserves tiny floats with flush-to-zero active.
        const float dry=fullInput.at(delay);
        if (!controls) return dry + control*wet;
        if (wet==0.f) return dry;

        // Only bend peaks added by the effect, after full-rate reconstruction.
        // Leave the dry path alone even for floating-point inputs above unity.
        const float sum=dry+wet;
#ifdef WHISKY_AND_CIGARS_TRACE
        if (probeBeforeKnee) return sum;
#endif
        const float knee=std::max(.72f,std::abs(dry));
        const float excess=std::abs(sum)-knee;
        if (excess<=0) return sum;
        const float room=std::max(0.f,(motion.model.obstruct ? .89f : .95f)-knee);
        return std::copysign(knee + room*excess/std::sqrt(room*room+excess*excess),sum);
    }
};

// Legacy and wide engines have separate prepared state. Padding only the
// shorter modern path preserves the original project's host latency.
#ifdef WHISKY_AND_CIGARS_VOCAL_MODEL
class WhiskyAndCigarsDSP {
    VoiceProcessor<false> legacy;
    VoiceProcessor<true> modern;
    std::array<float,1024> wet{}, dry{};
    unsigned head=0, pad=0;
    float lastDry=0;
public:
    void prepare(double rate) {
        legacy.prepare(rate);
#ifdef WHISKY_AND_CIGARS_REBOUND
        modern.prepare(rate,whisky_and_cigars::Model::rebound());
#elif defined(WHISKY_AND_CIGARS_ARTICULATION)
        modern.prepare(rate,whisky_and_cigars::Model::articulation());
#elif defined(WHISKY_AND_CIGARS_PULSE_BODY)
        modern.prepare(rate,whisky_and_cigars::Model::pulseBody());
#elif defined(WHISKY_AND_CIGARS_PHONATION)
        modern.prepare(rate,whisky_and_cigars::Model::phonation());
#else
        modern.prepare(rate,whisky_and_cigars::Model::candidate());
#endif
        pad=legacy.latencySamples()-modern.latencySamples();
        reset();
    }
    void reset() noexcept {
        legacy.reset();
        modern.reset();
        wet={}; dry={}; head=0; lastDry=0;
    }
    int latencySamples() const noexcept { return legacy.latencySamples(); }
    float drySample() const noexcept { return lastDry; }
    const auto& meters() const noexcept { return modern.meters(); }
    float process(float input,float amount) noexcept {
        float y=legacy.process(input,amount);
        lastDry=legacy.drySample();
        return y;
    }
    float process(float input,const whisky_and_cigars::Values& values) noexcept {
        wet[head]=modern.process(input,values);
        dry[head]=modern.drySample();
        unsigned index=(head-pad)&1023u;
        head=(head+1)&1023u;
        lastDry=dry[index];
        return wet[index];
    }
};
#else
using WhiskyAndCigarsDSP=VoiceProcessor<false>;
#endif
