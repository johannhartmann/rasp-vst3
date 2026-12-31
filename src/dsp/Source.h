#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace throat_riot {

// Fixed for a rendering pass. No host parameters or audio-thread reconfiguration.
struct Model {
    bool align=false, obstruct=false, memory=false, cubic=false;
    bool effort=false, polarity=false, tilt=false, yin=false;
    enum Clock { Original, LowerFloor, Free, Coupled, Sustained } clock=Original;
    enum Air { Off, Stationary, Pulsed } air=Off;
    bool filterOnly=false, connected=false;
    float damping=0;
    float freeHz=55, direct=1, modulation=1, randomness=1, shift=0;
    static Model candidate() noexcept {
        Model m;
        m.align=m.obstruct=m.memory=m.cubic=m.effort=m.polarity=true;
        m.clock=Coupled;
        m.connected=true;
        m.air=Pulsed;
        m.direct=.25f;
        m.modulation=.16f;
        m.randomness=.25f;
        return m;
    }
};

// The same time-varying lattice can reconstruct the clean reference or
// synthesize the difference introduced by a change in glottal excitation.
template<int Order>
struct Synthesis {
    std::array<float, Order+1> memory{};
    float de=0, lp=0;
    float run(float delta, const std::array<float,Order>& k, float cut, float weight,
              float tilt=.78f) noexcept {
        for (int i=Order-1; i>=0; --i) {
            delta -= k[i]*memory[i];
            memory[i+1] = memory[i]+k[i]*delta;
        }
        memory[0]=delta;
        de=delta+tilt*de;
        lp+=cut*(de-lp);
        return de-weight*lp;
    }
};

struct Source {
    static float ease(float x) noexcept {
        x=std::clamp(x,0.f,1.f);
        return x*x*(3-2*x);
    }
    // A soft phase pull keeps the roll continuous through changes in ratio.
    struct Clock {
        float phase=0, divisor=3, hz=0, ratio=0, fatigue=0;
        void tick(const Model& m,float dt,float step,float f,float cycle,float smoothed,float stability,
                  float pressure,float fast,float wide,float breath) noexcept {
            if (m.clock==Model::Original || m.clock==Model::LowerFloor) {
                phase+=step/divisor;
                if (phase>=1) {
                    phase-=1;
                    float target=41+12*pressure+10*wide+8*breath+10*ease((smoothed-200)/160);
                    float q=f/target;
                    divisor=std::clamp(.65f*q+.35f*std::round(q)+.42f*fast,
                                       m.clock==Model::Original ? 3.08f : 2.f,14.f);
                }
                hz=step/(divisor*dt);
                return;
            }
            hz=m.freeHz;
            if (m.clock==Model::Coupled || m.clock==Model::Sustained) {
                // Allow short locks, then relax the pull on steady vowels.
                // Long exact 2:1 and 3:1 locks can sound like an extra note.
                float paired=ease(1-std::abs(smoothed/m.freeHz-2)/.67f);
                if (m.clock==Model::Coupled) fatigue+=dt*8*(stability-fatigue);
                float free=m.freeHz+5*(pressure-.55f)+7*wide+6*breath-10*paired*fatigue;
                float q=f/free;
                if (std::abs(q-ratio)>.62f) ratio=std::clamp(std::round(q),2.f,12.f);
                float lock=stability*(1-.83f*fatigue)*ease(1-std::abs(q-ratio)/.55f);
                float error=cycle-ratio*phase;
                error-=std::round(error);
                hz=std::clamp(free+lock*(f/ratio-free+12*error/ratio),38.f,105.f);
            }
            divisor=f/hz;
            phase+=dt*hz;
            if (phase>=1) phase-=1;
        }
    } clock;

    // A deep closure leaves less excursion on the following cycle.
    // Group length and recovery use the existing independent pulse draws.
    float recovery=0, depth=0, shift=0, lastPhase=0;
    void pulse(float cycle,float raw,float group,float confidence) noexcept {
        if (cycle>=.5f && lastPhase<.5f) {
            depth=std::clamp(.24f+.73f*raw+.11f*group-.17f*recovery,.05f,1.f);
            recovery=.45f*recovery+.55f*depth;
            shift=.019f*confidence*std::clamp(recovery-group,-1.f,1.f);
        }
        lastPhase=cycle;
    }

    float carry=0, strain=0, linePower=0, accent=0, cooldown=0;
    void followEffort(float dt,float power,float drive,float attack,float release,
                      float bend,float gate,float age) noexcept {
        linePower+=dt*3*(power-linePower);
        float push=ease((power/(linePower+1.e-10f)-1.12f)/1.3f);
        float target=(.76f*drive+.24f*push)*(1-.62f*release)*(1-.34f*bend);
        strain+=dt*(gate>.42f ? 31.f : 9.f)*(gate*target-strain);
        // Carry effort through a pitch change, but let sustained releases
        // relax it. The audio still follows the separate fast voicing gate.
        float support=gate*(.65f*strain+.35f*drive);
        carry+=dt*(support>carry ? 54.f : 11.f+25.f*release)*(support-carry);
        cooldown=std::max(0.f,cooldown-dt);
        if (gate>.65f && age>.42f && attack*push>.42f && bend<.33f && cooldown==0) {
            accent=1;
            cooldown=.4f;
        }
        accent*=1-dt*7;
    }

    struct Jet {
        float prev=1, mean=0, low=0, high=0;
        float change(float aperture,float warped,float e,float flow,float dt,
                     float friction,float random,float lo,float hi,float edge) noexcept {
            float rise=aperture-prev;
            prev=aperture;
            // Keep the compensation slower than the individual closures.
            mean+=dt*18*(1-aperture-mean);
            low+=lo*(random-low);
            high+=hi*(random-high);
            return aperture*warped-e+edge*flow*rise+.72f*mean*e
                  +friction*(high-low);
        }
    } rasp, growl;

    float flow=0, power=0, fastPower=0, leak=0;
    float lowR=0, highR=0, lowG=0, highG=0, guard=0;
    void prepare(float dt) noexcept {
        auto pole=[dt](float hz){return 1-std::exp(-6.28318530718f*dt*hz);};
        leak=1-pole(65);
        guard=pole(170);
        lowR=pole(1600);
        highR=pole(std::min(.41f/dt,8500.f));
        lowG=pole(450);
        highG=pole(3200);
    }
    void excite(float dt,float e) noexcept {
        flow=leak*flow+e;
        power+=dt*120*(e*e-power);
        fastPower+=dt*740*(e*e-fastPower);
    }
    float friction(Model::Air air,float aperture,float gate) const noexcept {
        if (air==Model::Off) return 0;
        if (air==Model::Stationary) return .28f*std::sqrt(power)*gate;
        // Jet energy vanishes when fully open or closed and peaks near 1/3.
        float squeeze=1-aperture;
        return gate*std::sqrt(fastPower)*6.75f*aperture*squeeze*squeeze;
    }
};
}
