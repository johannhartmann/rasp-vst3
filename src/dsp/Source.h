#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>

namespace whisky_and_cigars {

// Fixed for a rendering pass. No host parameters or audio-thread reconfiguration.
struct Model {
    bool align=false, obstruct=false, memory=false, cubic=false;
    bool effort=false, polarity=false, tilt=false, yin=false;
    enum Clock { Original, LowerFloor, Free, Coupled, Sustained } clock=Original;
    enum Air { Off, Stationary, Pulsed, Modulated } air=Off;
    bool filterOnly=false, connected=false;
    float damping=0;
    float freeHz=55, direct=1, modulation=1, randomness=1, shift=0;
    bool phrasing=false, excitationOnly=false, resonance=false;
    float sharpness=0;
    enum { Grain=1, Roll=2, Catch=4, Chatter=8, Surge=16, Warm=32, Balance=64 };
    unsigned contacts=0;
    enum { Feedback=1, Cluster=2, Split=4, Doublet=8, Landing=16, AlignRattle=32, Static=64,
           PulseBody=128, FollowRoll=256, PairedCatch=512, ValveRattle=1024, EaseHold=2048,
           Rebound=4096 };
    unsigned physics=0;
    float protect=0;
    static Model previous() noexcept {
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
    static Model third() noexcept {
        Model m=previous();
        m.excitationOnly=m.phrasing=m.resonance=true;
        m.sharpness=1.18f;
        return m;
    }
    static Model candidate() noexcept {
        Model m=third();
        m.contacts=Grain|Roll|Catch|Chatter;
        m.protect=.82f;
        return m;
    }
    static Model phonation() noexcept {
        Model m=candidate();
        m.contacts|=Balance;
        m.physics=Feedback|Cluster|Split|Doublet|Landing|AlignRattle;
        return m;
    }
    static Model pulseBody() noexcept {
        Model m=phonation();
        m.physics=(m.physics & ~Feedback) | PulseBody;
        return m;
    }
    static Model articulation() noexcept {
        Model m=pulseBody();
        m.physics|=FollowRoll|PairedCatch|ValveRattle|EaseHold;
        return m;
    }
    // The four individual choices in the first articulation listening trial.
    static Model preferred() noexcept {
        Model m=pulseBody();
        m.physics|=FollowRoll|ValveRattle;
        return m;
    }
    static Model rebound() noexcept {
        Model m=preferred();
        m.physics|=Rebound;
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
        float motion=0;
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
                // Allow a faster roll in the middle register. Avoid pulling
                // the low voice towards a sustained octave underneath it.
                if (m.physics & Model::FollowRoll)
                    free+=(19+8*pressure)*ease((smoothed-174)/93)*ease((396-smoothed)/105)
                         *ease((.8f-fatigue)/.55f);
                float q=f/free;
                if (std::abs(q-ratio)>.62f) ratio=std::clamp(std::round(q),2.f,12.f);
                float lock=stability*(1-.83f*fatigue)*ease(1-std::abs(q-ratio)/.55f);
                if (m.physics & Model::Landing) {
                    // Release during a bend. Pull briefly towards the nearest
                    // ratio once the melody settles, without a phase reset.
                    motion+=dt*(stability<1-motion ? 36.f : 8.f)*(1-stability-motion);
                    if (ratio>2) lock+=motion*stability*ease(1-std::abs(q-ratio)/.45f)*(1-lock);
                    else lock*=.25f;
                }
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

    // A hard contact consumes the available excursion. Sample the
    // envelope once per vocal cycle, halfway between successive closures.
    // The rebound competes with the next contact for a few cycles.
    struct Contact {
        float excursion=.5f, rebound=0, depth=0, offset=0;
        bool ready=true;
        void advance(float cycle,float force,float perturbation,float hz) noexcept {
            if (cycle<.5f) { ready=true; return; }
            if (!ready) return;
            ready=false;
            float recovery=std::clamp(170.f/hz,.42f,1.f);
            float next=ease(.69f+.38f*force-(.41f+.43f*force)*excursion
                            +.045f*rebound+.42f*perturbation);
            rebound=excursion-next;
            excursion=.28f+.47f*next+.25f*excursion;
            depth=next-.52f;
            offset=std::clamp(-.115f*depth+.072f*rebound,-.16f,.16f)*recovery;
        }
    } contact;

    // Sample back pressure across a closure. The next pulse encounters
    // less flow, then recovers as the constriction opens. No audio recirculates.
    struct BackPressure {
        float load=0, peak=0, last=0;
        float update(float cycle,float closure,float flow,float rms,float confidence) noexcept {
            if (cycle>=.5f && last<.5f) {
                load+=.71f*(peak-load);
                peak=0;
            }
            last=cycle;
            float velocity=std::abs(flow)/(std::abs(flow)+3*rms);
            peak=std::max(peak,closure*velocity*confidence);
            return load;
        }
    } resistance;

    // Let pressure build across several openings. A short catch weakens
    // one cycle, then the vowel recovers before the next catch.
    struct Openings {
        float last=0, before=0, after=0, charge=.58f;
        float next(float cycle,float f,float drive,float gate,bool paired=false) noexcept {
            if (cycle>=.5f && last<.5f) {
                before=after;
                charge+=gate*(paired ? std::clamp((61+24*drive)/f,.22f,.385f)
                                     : std::min(.34f,(44+22*drive)/f));
                if (charge>=1) {
                    charge-=1;
                    after=1;
                } else after=before*(paired ? .08f : std::clamp(f*.0016f,.2f,.65f));
            }
            last=cycle;
            float phase=cycle<.5f ? cycle+.5f : cycle-.5f;
            return before+(after-before)*ease(phase);
        }
    } openings;

    // Energy accumulates between contacts. Once the fold starts making
    // contact it loses energy faster and must recover before a new group.
    struct RattleGroup {
        float charge=0, activity=0;
        // The slow follower retains pressure after contact relaxes. Its
        // excess over the fast follower drives an input-dependent rebound.
        float compression=0, recovery=0;
        float release(float dt,float contact) noexcept {
            compression+=dt*310*(contact-compression);
            recovery+=dt*81*(compression-recovery);
            return std::max(0.f,recovery-compression);
        }
        float slip=0, velocity=0;
        float split(float dt,float bend,float ratio,float drift) noexcept {
            // A second contact pulls away from the first during a glide.
            // Damped return prevents a step on re-entry.
            float target=bend*(.35f+.12f*drift)+.10f*(ratio-std::round(ratio));
            velocity+=dt*(2200*(target-slip)-68*velocity);
            slip+=dt*velocity;
            return slip;
        }
        // A fast rise against a slower reference makes a changing vowel
        // accelerate the strikes briefly, even before a breath.
        float effort=0, sustained=0;
        float surge(float dt,float supply) noexcept {
            effort+=dt*(supply>effort ? 3.7f : 16.f)*(supply-effort);
            sustained+=dt*2.35f*(effort-sustained);
            return ease((effort-.83f*sustained-.11f)/.32f);
        }
        bool striking=false;
        float advance(float dt,float supply,float drift,float closure) noexcept {
            if (striking) {
                charge-=dt*(3.6f+12*closure+2*(1-supply));
                if (charge<.14f || supply<.08f) striking=false;
            } else {
                charge+=dt*(9*supply-5*charge);
                if (charge>.61f+.17f*drift) striking=true;
            }
            charge=std::clamp(charge,0.f,1.f);
            activity+=dt*(striking ? 87.f : 51.f)*((striking ? 1.f : 0.f)-activity);
            return activity;
        }
    } group;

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

    // A gain-independent measure of how concentrated the residual is
    // around each closure. Do not follow individual samples into the mix.
    float pulsePeak=0, pulsePower=0, pulseSpan=0, focus=.5f, lastCycle=0;
    float expression=1;
    void phrase(float dt,float e,float cycle,float gate,float bend,float release) noexcept {
        if (cycle<lastCycle) {
            float crest=pulsePeak*pulseSpan/(pulsePower+1.e-14f);
            float confidence=gate*(1-bend);
            float shape=.5f+confidence*(ease((crest-2)/9)-.5f);
            focus+=std::min(.6f,dt*pulseSpan*31)*(shape-focus);
            pulsePeak=pulsePower=pulseSpan=0;
        }
        lastCycle=cycle;
        pulsePeak=std::max(pulsePeak,e*e);
        pulsePower+=e*e;
        pulseSpan+=1;
        float target=(.72f+.24f*carry+.17f*focus+.16f*accent)*(1-.32f*release);
        expression+=dt*42*(target-expression);
    }

    // Shape the excitation before the LPC lattice. Compare a centred
    // residual with a short symmetric average so the emphasis is in phase.
    static float sharpen(float e,float neighbours,float norm,float press,float slope) noexcept {
        float contrast=e-neighbours;
        float scaled=contrast/norm;
        return slope*(.32f+2.35f*press)*contrast/std::sqrt(1+.12f*scaled*scaled);
    }

    // A broad tracking notch on the difference signal alone. Use a
    // damped state-variable filter so the vowel can move continuously.
    struct Carrier {
        float low=0, band=0;
        float remove(float x,float step,float amount) noexcept {
            float g=3.14159265f*step;
            float v=(band+g*(x-low))/(1+g*(1.3f+g));
            low+=2*g*v;
            band=2*v-band;
            return x-1.3f*amount*v;
        }
    } protectG, protectR;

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
        if (air==Model::Modulated) return .28f*std::sqrt(fastPower)*gate;
        // Jet energy vanishes when fully open or closed and peaks near 1/3.
        float squeeze=1-aperture;
        return gate*std::sqrt(fastPower)*6.75f*aperture*squeeze*squeeze;
    }
};
}
