#pragma once
#include "Controls.h"
#include "VocalTract.h"
#include "Source.h"
#include <cstdint>

namespace whisky_and_cigars {
// A contact can start only once per detected edge. Allow the singer to
// settle before rearming, even if a sustained bend keeps the detector high.
struct CreakAccent {
    float elapsed=.25f, recovery=0;
    bool armed=true;
    float span=.112f;
    static float smooth(float x) noexcept {
        x=std::clamp(x,0.f,1.f);
        return x*x*(3-2*x);
    }
    float next(float dt,float edge,bool voiced,float duration=.112f) noexcept {
        elapsed=std::min(.25f,elapsed+dt);
        if (!voiced || edge<.12f) recovery=std::min(.1f,recovery+dt);
        else recovery=0;
        if (recovery>.033f) armed=true;
        if (armed && voiced && edge>.34f && elapsed>=.195f) {
            elapsed=0;
            span=duration;
            armed=false;
        }
        if (elapsed>=span) return 0;
        return smooth(elapsed/.009f)*smooth((span-elapsed)/(.064f+std::max(0.f,span-.112f)*.5f));
    }
};

// Causal version of vocal_motion, phrase_motion and rattle_motion.
// All oscillators modulate the input or its LPC residual. None feed audio directly.
template<int Order>
class MotionModel {
    static constexpr float tau = 6.28318530718f;
    static float s(float x) noexcept {
        x = std::clamp(x, 0.f, 1.f);
        return x*x*(3-2*x);
    }
    static float follow(float& memory, float x, float speed) noexcept {
        return memory += speed*(x-memory);
    }
    struct Noise {
        float phase = 1, a = 0, b = 0;
        static float draw(uint32_t& seed) noexcept {
            seed ^= seed << 13;
            seed ^= seed >> 17;
            seed ^= seed << 5;
            return (seed >> 8)*(2.f/16777216.f)-1;
        }
        float next(float step, uint32_t& seed) noexcept {
            if (phase >= 1) {
                phase -= 1;
                a = b;
                b = draw(seed);
            }
            float value = a + phase*(b-a);
            phase += step;
            return value;
        }
    };
    // Choose the next closure halfway through the open part of the cycle.
    // Rasp and Creak share the dry clock and a separate noise stream.
    struct Pulses {
        uint32_t seed=0x75b9ac17;
        float depth=0, gain=0, shift=0, power=0;
        int length=0, index=0;
        bool secondHalf=false;
        void advance(float cycle, float hz) noexcept {
            if (cycle<.5f) { secondHalf=false; return; }
            if (secondHalf) return;
            secondHalf=true;
            depth=.14f+.86f*s(.5f+Noise::draw(seed));
            if (index==length) {
                float r=Noise::draw(seed);
                length=r<-.74f ? 1 : r<-.22f ? 2 : r<.24f ? 3 : r<.58f ? 4 : 5;
                power=.87f+.22f*Noise::draw(seed);
                index=0;
            }
            // A recovery pulse, or a strong/weak group with a late second
            // closure. Absolute offsets return to zero at every boundary.
            static constexpr float pattern[5][5]{
                {.15f}, {.9f,-1}, {1,-.92f,-.21f},
                {.96f,-.3f,-1,.34f}, {.8f,-1,.62f,-.69f,.06f}
            };
            gain=pattern[length-1][index]*power;
            shift=std::min(.4f,55.f/hz)*power*(index==1 ? 1.f : index==2 ? -.29f : 0.f);
            ++index;
        }
    };
    struct History {
        CreakAccent contact;
        Pulses pulses;
        Noise wide, fast, breath, grit, fleck, grain, drift, flutter;
        uint32_t seed = 0x7c11dd29;
        Source source;
        uint32_t turbulence=0xcfe8e295u;
        float lastCycle=0;
        float raspBody=0;
        float growlLow=0, creakLow=0, constriction=0, pressure=0, contactLoad=0, engagement=0, recovery=0;
        bool engaged=false;
        float pulse = 0, age = 0, gap = 1;
        float f0 = 0, peak = 0, edge = 0, bend = 0, energy = 0;
        float bass = 0, presence = 0, sat = 0, rattleLow = 0;
        float bassP = 0, presenceP = 0;
        float growlMid=0, growlBass=0, growlTone=0;
        float intensity=0, effort=0, interval=1;
        float closure=0, growlPower=0, raspPower=0, creakPower=0, rattlePower=0;
        bool hadRasp=false, hadGrowl=false, hadCreak=false, hadRattle=false;
        Synthesis<Order> rasp, growl, growlGrain, creak, rattle;
    } h;
    float dt{}, slew{}, cut{}, low{}, mid{}, bright{}, energySpeed{};
    Values knob{};
public:
    Model model;
    VocalTract tract;
#ifdef WHISKY_AND_CIGARS_TRACE
    const auto& history() const noexcept { return h; }
#endif
    float activeRasp = 0, activeGrowl = 0;
    void prepare(float rate) noexcept {
        tract.prepare(rate);
        dt = 1/rate;
        auto pole = [&](float hz){return 1-std::exp(-tau*dt*hz);};
        slew = pole(25);
        cut = pole(640);
        low = pole(260);
        mid = pole(990);
        bright = pole(820);
        energySpeed = pole(10);
        reset();
    }
    void reset() noexcept { tract.reset(); h = {}; h.source.prepare(dt); knob = {}; activeRasp = activeGrowl = 0; }

    template<class Ring>
    float run(const Values& target, float gate, float period, float cycle,
              float fastPower, float slowPower, float previousCycle, float live,
              const Ring& speech, const Ring& residual,
              int delay, const std::array<float,Order>& k) noexcept {
        for (unsigned i=0; i<Count; ++i) {
            follow(knob[i],target[i],slew);
            if (target[i]==0 && knob[i]<1.e-7f) knob[i]=0;
        }
        const float x = speech.at(delay), e = residual.at(delay);
        const float f = 1/(dt*period);
        if (gate>.21f && fastPower>1.e-9f) {
            if (h.gap>.055f) { h.age=0; h.f0=f; }
            h.gap=0;
        } else h.gap=std::min(1.f,h.gap+dt);
        h.age = h.gap>.055f ? 0 : std::min(h.age+dt, 8.f);
        follow(h.f0, f, dt*17);
        follow(h.bend, s((std::abs(f-h.f0)/std::max(f,60.f)-.035f)*12),dt*42);
        follow(h.energy, slowPower, dt*11);
        h.peak = std::max(slowPower,h.peak*(1-dt*1.6f));
        float level = std::sqrt(slowPower+1.e-12f)+.035f*std::sqrt(h.peak);
        float drive = s((std::sqrt(fastPower/(h.energy+.02f*h.peak+1.e-10f))-.25f)/.79f);
        float rise = s((h.age-.05f)/.55f);
        float body = s((h.age-.04f)/.29f);
        // Compare smoothed powers before applying the thresholds. At low
        // pitches individual pulses otherwise look like successive endings
        // and prevent the contact detector from rearming.
        float ratioPower=slowPower/(h.energy+1.e-10f);
        float attack=s((ratioPower-1.34f)/1.12f);
        float release=s((.94f-ratioPower)/.37f);
        float border=std::max({1-s(std::abs(h.age-.045f)/.071f),attack,release,.6f*h.bend});
        follow(h.edge,border,dt*70);
        const bool catchVoice=model.contacts & Model::Catch;
        float duration=catchVoice ? .104f+.046f*release+.023f*(1-drive)+.011f*h.bend : .112f;
        if (model.physics & Model::Doublet) duration=.086f+.036f*release+.014f*(1-drive);
        if (model.physics & Model::PairedCatch)
            duration=.094f+.043f*release+.016f*(1-drive)+.036f*s((h.f0-220)/140);
        // Ordinary vibrato can repeatedly cross the old edge threshold
        // without a new syllable. Prefer a new attack or a deep release.
        float evidence=catchVoice ? std::max({1-s(h.age/.16f),attack,
                             s((.83f-ratioPower)/.37f),h.bend*.56f}) : 1;
        // A pitch estimate can outlast the vowel. Require current periodic
        // energy relative to the phrase, including during an active catch.
        float voiced=1;
        if (model.physics & Model::Doublet) {
            float relative=fastPower/(h.energy+1.e-9f);
            voiced=live*s((gate-.28f)/.4f)*s((relative-.055f)/.12f);
        }
        // Keep the slower rearm timer independent of the fast mute. A
        // decaying vowel must not retrigger as the phrase level catches up.
        const float accentGate=voiced*h.contact.next(dt,h.edge*(.26f+.74f*evidence),
                                                     gate>.18f && h.age>0,duration);

        auto noise = [&](Noise& n,float hz){return n.next(dt*hz,h.seed);};
        float w=noise(h.wide,24), b=noise(h.breath,5), fast=noise(h.fast,125);
        float grit=noise(h.grit,420), fleck=noise(h.fleck,1150);
        float a = (.23f+.77f*drive)*(.9f+.16f*b)*(.63f+.55f*body);
        auto& source=h.source;
        if (model.effort) {
            source.followEffort(dt,slowPower,drive,attack,release,h.bend,gate,h.age);
            a=(.19f+.91f*source.strain)*(1-.41f*release);
        }
        if (model.phrasing) source.phrase(dt,e,cycle,gate,h.bend,release);
        float autom = knob[Auto];
        float late = s((h.age-.065f)/.37f);
        float early = s(h.age/.14f)*(1-.55f*s((h.age-.35f)/.65f));
        if (model.effort) {
            early=std::max(early,source.accent);
            late*=.62f+.38f*source.strain;
        }
        activeRasp = knob[Rasp]*gate*(1-autom + autom*(.40f+.35f*late)*drive);
        activeGrowl = knob[Growl]*gate*(1-autom + autom*(.23f+.56f*early)*drive);
        if (model.phrasing) {
            activeRasp*=std::min(1.f,source.expression);
            activeGrowl*=std::min(1.f,source.expression);
        }
        // Shared pressure replenishes on loud vowels and falls after contacts.
        // Hysteresis allows a sustained note to alternate between rough and
        // almost clear passages without opening and closing a hard audio gate.
        tract.advance();
        float open=tract.open, front=tract.front;
        float supply=gate*(.22f+.78f*drive)*(.78f+.30f*open+.12f*attack);
        follow(h.pressure,supply-.39f*h.contactLoad,dt*36);
        float push=h.pressure+.23f*w+.38f*b-.17f*release+.12f*attack;
        if (model.effort && (knob[Rasp]>0 || knob[Growl]>0))
            push=.47f*h.pressure+.53f*source.strain+model.randomness*(.23f*w+.38f*b)
                -.17f*release+.12f*attack;
        if (push>.64f) h.engaged=true;
        if (push<.48f || h.gap>.035f) h.engaged=false;
        follow(h.engagement,h.engaged ? 1.f : 0.f,dt*(h.engaged ? 79 : 43));
        float tension=.43f+.64f*h.engagement+.17f*open;

        // Group measured glottal cycles into a slower fold motion. Choose
        // the next group length at a wrap, keeping phase continuous on bends.
        float step=cycle-h.lastCycle;
        h.lastCycle=cycle;
        source.clock.tick(model,dt,step<0 ? step+1 : step,f,cycle,h.f0,
                          gate*(1-h.bend),h.pressure,fast,w,b);
        float ph=tau*source.clock.phase+.14f*fast+.29f*w;
        // Keep shared phase and noise clocks running. Only the synthesis
        // filters sleep once the smoothed controls reach exact zero.
        const bool growl=knob[Growl]>0;
        if (growl && (model.physics & Model::FollowRoll))
            ph+=.32f*(1-std::cos(ph));
        const bool rasp=knob[Rasp]>0;
        const bool creak=knob[Creaking]>0;
        bool moveTract=model.shift>0 || model.damping>0;
        if (moveTract && !rasp && !growl && (h.hadRasp || h.hadGrowl)) tract.clearColour();
        if (!rasp && h.hadRasp) { h.rasp={}; source.rasp={}; source.resistance={}; h.raspPower=h.raspBody=0; }
        if (!growl && h.hadGrowl) h.growlMid=h.growlBass=h.growlTone=0;
        if (!growl && h.hadGrowl && model.resonance) tract.clearBody();
        if (!growl && h.hadGrowl) { h.growl={}; source.growl={}; source.protectG={}; h.growlGrain={}; h.growlPower=h.growlLow=0; }
        if (!creak && h.hadCreak) { h.creak={}; source.openings={}; h.creakPower=h.creakLow=h.recovery=0; }
        h.hadRasp=rasp;
        h.hadGrowl=growl;
        h.hadCreak=creak;
        if (model.obstruct) source.excite(dt,e);
        float turbulence=model.air==Model::Off ? 0.f : Noise::draw(h.turbulence);
        float pushFold=growl ? std::cos(ph) : 0;
        float roll=growl ? pushFold+.39f*(pushFold*pushFold-.5f) : 0;
        float closing=s((pushFold+.16f)/1.13f);
        if (model.obstruct) roll=1-2*closing;
        grit*=model.modulation;
        fleck*=model.modulation;
        float rag=(.59f*fast+.96f*grit)*(1+.31f*roll);
        auto warp = [&](float ms, float gain) {
            float age = std::clamp(delay+.001f*ms/dt,1.f,2.f*delay);
            return (model.cubic ? residual.cubic(age) : residual.interpolate(age))*gain-e;
        };
        // Growl keeps its own grain filter independent of Rasp.
        float rd=0, gd=0;
        // For dark vowels, form a sharper pulse from the *input* residual.
        // Symmetric subtraction rejects the slowly varying flow. Reuse
        // this excitation in each tract at the instant of contact.
        float ridge=0;
        const bool paired=creak && (model.physics & Model::Doublet);
        const bool reboundOnly=model.physics & Model::Rebound;
        if (model.contacts && (rasp || growl || (creak && !paired) || (knob[Rattle]>0 && !reboundOnly))) {
            float norm=std::sqrt(source.power+1.e-14f);
            auto pulse=[norm](float v) {
                float u=1.84f*v/norm;
                return norm*u/std::sqrt(1+u*u);
            };
            int span=std::min(delay,4);
            ridge=pulse(e)-.5f*(pulse(residual.at(delay-span))+pulse(residual.at(delay+span)));
        }
        if (growl && model.obstruct) {
            float aperture=1-(.52f+.36f*h.engagement+.08f*open)*closing;
            float friction=source.friction(model.air,aperture,gate);
            float lift=std::max(0.f,(aperture-source.growl.prev)/(dt*840));
            if (model.air==Model::Pulsed)
                friction*=1+.62f*lift;
            float curl=.105f*closing;
            if (model.contacts & Model::Roll) {
                // Recovery opens a short jet. Let the recovered excitation
                // arrive slightly earlier than the obstructed part.
                curl+=.036f*closing-.078f*lift;
                friction*=1+.44f*lift;
            }
            float jet=source.growl.change(aperture,e+warp(curl,1),e,source.flow,dt,
                1.12f*friction,turbulence,source.lowG,source.highG,.84f);
            if (model.contacts & Model::Roll)
                jet+=ridge*(.15f+.78f*lift-.47f*closing)*(.56f+.66f*source.strain);
            gd=h.growl.run(jet,k,source.guard,.72f,model.tilt ? .91f : .78f);
        } else if (growl) {
            rd=h.growlGrain.run(warp(.095f*rag+.071f*fleck,1+.69f*rag+.52f*fleck),k,cut,.68f);
            gd=h.growl.run(warp(.113f*std::sin(ph)+.042f*fleck,1+.76f*roll+.31f*grit+.24f*fleck),k,cut,.69f);
        }
        float core=x-follow(h.presence,x,bright);
        float sat=(std::tanh(1.7f*x/level+.27f)-.263625f)*level;
        float present=std::sqrt(follow(h.presenceP,core*core,energySpeed));
        float bite=core*(.55f*std::min(3.f,level/(present+.13f*level)))+1.45f*(sat-follow(h.sat,sat,mid));

        // Compress vowel peaks more than their flanks. Removing the slow
        // component leaves the upper harmonics of a narrower glottal pulse.
        float compression=(2.2f+1.6f*open)*x/level+.58f;
        float pressed=level*compression/std::sqrt(1+compression*compression);
        float twang=pressed-follow(h.constriction,pressed,mid);
        float edgeDrive=1.28f-.58f*s((present/level-.19f)/.3f);

        // Limit the added signal before applying the knob. This leaves the
        // dry fundamental untouched and preserves a useful depth range.
        auto limitChange = [&](float change, float& power, float cap) {
            float rms=std::sqrt(follow(power,change*change,dt*140)+1.e-12f);
            return change*std::min(1.f,cap*level/rms);
        };
        h.pulses.advance(cycle,f);
        float pos=cycle<.5f ? cycle : cycle-1;
        float flank=s((.48f-std::abs(pos))/.29f);
        float clarity=s((present/level-.20f)/.34f);
        float dark=1-s((present/level-.15f)/.48f);
        float linear=core*(.55f*std::min(3.f,level/(present+.13f*level)));
        float edgeBite=model.direct==1 ? bite : linear+model.direct*(bite-linear);
        float edgeTwang=model.direct*twang;
        if (model.contacts) {
            source.contact.advance(cycle,.63f*source.strain+.37f*h.engagement,
                                   .57f*h.pulses.gain+.73f*(h.pulses.depth-.57f)+.23f*w,f);
        }
        if (model.memory) source.pulse(cycle,h.pulses.depth,h.pulses.gain,gate);
        float raspChange=0,creakChange=0,catchChange=0;
        if (rasp) {
            // Irregular clusters close more sharply under pressure. Width
            // and gain follow the same event, without a half-rate clock.
            float cluster=.18f+.82f*s(.38f+.62f*w+.41f*b+.19f*drive+.18f*attack);
            float pulseDepth=model.memory ? source.depth : h.pulses.depth;
            // The latch can disengage between legato syllables even with a
            // strong carrier. Blend to continuous support in that register.
            float high=model.connected ? s((h.f0-175)/120) : 0;
            float support=s((source.carry-.17f)/.56f);
            float contact=h.engagement+high*(support-h.engagement);
            float raspTension=high>0 ? .43f+.64f*contact+.17f*open : tension;
            float strength=a+high*(.21f+.93f*source.carry-a);
            cluster+=high*(.32f+.30f*support-.62f*cluster);
            // Short high cycles share part of the preceding closure. This
            // prevents the individual contact depths from chattering at F0/2.
            pulseDepth+=.38f*high*(source.recovery-pulseDepth);
            float depth=pulseDepth*cluster*raspTension;
            float close=depth*s(1-std::abs(pos)/(.22f+.24f*depth));
            float press=(.34f+.66f*drive)*close;
            float offset=model.memory ? source.shift*1000/f*flank : 0;
            float delta;
            if (model.obstruct) {
                float aperture=1-.91f*std::min(1.f,close);
                float skew=offset-.67f*press*pos;
                float pressure=0;
                if (model.physics & Model::Feedback) {
                    pressure=source.resistance.update(cycle,1-aperture,source.flow,
                                                       std::sqrt(source.power+1.e-14f),gate);
                    skew+=pressure*flank*(.41f-.16f*high);
                }
                float pinch=0;
                if (model.contacts & Model::Grain) {
                    const auto& c=source.contact;
                    float burst=.34f+.52f*cluster+.36f*attack;
                    float hit=burst*flank*(1-.28f*high);
                    skew+=.16f*hit*c.offset;
                    pinch=hit*(.86f*c.depth+.35f*c.rebound);
                }
                float displaced=e+warp(skew*(1-.4f*high),1);
                float norm=std::sqrt(source.power+1.e-14f);
                float u=displaced/norm;
                float pressedPulse=displaced+press*(.48f*displaced+.31f*norm*u*u/(1+u*u));
                if (model.physics & Model::Feedback) {
                    // Vary the opening flank more than the closure. A slow
                    // pressure rise spreads the edge over adjacent cycles.
                    float recovery=pressure*flank;
                    pressedPulse+=recovery*(1.46f*ridge-1.08f*pressedPulse);
                    pinch+=recovery*(.81f-2.6f*press);
                }
                delta=source.rasp.change(aperture,pressedPulse,e,source.flow,dt,
                    (2.44f-.94f*high)*source.friction(model.air,aperture,gate),turbulence,
                    source.lowR,source.highR,.92f-.32f*high);
                if (model.excitationOnly) {
                    // Tilt follows the attack of the closure. Its time
                    // scale stays in milliseconds as the sung note moves.
                    float nearby=.5f*(residual.at(delay-2)+residual.at(delay+2));
                    float slope=model.sharpness*(.74f+.46f*source.strain+.22f*attack)
                               *(1+.74f*(1-clarity));
                    if (model.contacts & Model::Grain)
                        delta+=ridge*(.24f+.91f*press+.85f*pinch)*(.59f+1.12f*dark);
                    delta+=Source::sharpen(e,nearby,norm,press,slope*std::max(.1f,1+1.6f*pinch));
                }
            } else {
                float grainDepth=(.09f+.45f*cluster)*(.81f+.45f*open);
                float gain=1+grainDepth*(grit+.38f*fleck)-1.32f*close+.51f*press*s(1-std::abs(pos)/.11f);
                delta=warp(.036f*fleck-1.24f*press*pos+offset,gain);
            }
            if (model.physics & Model::PulseBody) {
                // Change the pulse itself before resynthesis. Give grouped
                // closures more room on soft and low notes. Near full effort
                // back off so alternating pulses cannot dominate a long vowel.
                const float grouped=source.depth+(.38f+.46f*high)*(source.recovery-source.depth);
                const float window=s(1-2*std::abs(pos));
                const float bass=s((196-h.f0)/78)*dark;
                const float share=(.24f+.34f*bass+.28f*(1-source.strain))*(1-.38f*high);
                const float pulse=(.56f-grouped)*window*(2.9f*e+(.94f+1.6f*bass)*ridge);
                delta+=share*(pulse-.77f*delta);
            }
            float grain=h.rasp.run(delta,k,model.obstruct ? source.guard : cut,
                                   model.obstruct ? .78f : .94f,model.tilt ? .92f-.06f*press : .78f);
            float boost=model.obstruct ? 0 : 1.89f*close;
            float contrast=model.obstruct ? 1-.40f*source.clock.fatigue*(1-.5f*cluster) : 1;
            // Add back some vowel presence in the high register.
            // Keep the correction local to Rasp, including when both knobs are on.
            float biteR=edgeBite+high*.24f*(bite-linear);
            float twangR=edgeTwang+high*.24f*twang;
            float texture=(1.5f-.36f*front)*grain;
            if (model.excitationOnly) texture*=1+.32f*(1-clarity);
            else texture=texture+(.14f+boost+.32f*grit+(.41f-.29f*high)*fast)*core
                                  +(.18f+.15f*front+.60f*press+.14f*grit)*biteR
                                  +edgeDrive*(.27f+.56f*close+.45f*grit)*twangR;
            float punch=1;
            if (model.contacts & Model::Grain) {
                float bodyTone=follow(h.raspBody,texture,mid);
                float edge=texture-bodyTone;
                float bass=s((185-h.f0)/90)*(.44f+.56f*dark);
                float support=bass*(1-.83f*release)*(.4f+.6f*source.carry);
                texture+=support*(2.5f*edge-.31f*bodyTone);
                punch=1.f+.49f*support+.2f*attack+.32f*dark;
            }
            float cap=.28f+.16f*contact+.04f*attack;
            if (model.physics & Model::Feedback) {
                // Concentrate the grain on the pressure front of each vowel.
                float grain=flank*(h.pulses.depth-source.recovery);
                texture=.86f*texture+(.42f+1.1f*grain)*twang+grain*(1.24f*core+.33f*x);
                cap+=.032f*attack;
            }
            raspChange=limitChange(punch*contrast*strength*raspTension*texture,h.raspPower,
                                  punch*contrast*cap);
            if (model.physics & Model::EaseHold)
                raspChange*=1-.19f*body*s((activeRasp-.68f)/.32f)*(1-attack);
        }
        if (paired) {
            // Average corresponding points in successive pitch periods. This
            // reinforces the sung partials and attenuates uncorrelated breath.
            float vowel=.5f*(x+previousCycle);
            bool catches=model.physics & Model::PairedCatch;
            float opening=source.openings.next(cycle,f,drive,gate,catches);
            // High-pass the vowel at 260 Hz before the catch. Attenuate
            // only the upper part, with no waveshaping or filter tail.
            float upper=vowel-follow(h.creakLow,vowel,low);
            catchChange=-(catches ? .82f : .90f)*accentGate*opening*upper;
        } else if (creak) {
            float pulse=(.38f*h.pulses.gain+1.12f*(h.pulses.depth-.57f))*flank;
            // The pulse briefly changes the spectral tilt. It relaxes more
            // slowly than the closure itself, within the accent window.
            float squeeze=follow(h.recovery,std::max(0.f,-pulse),dt*210);
            // Late closures lengthen into a release, then return to the
            // original vowel timing before the accent is over.
            float lag=accentGate*(.08f+.19f*release+.18f*squeeze)*std::min(1.f,245/f);
            float shift=h.pulses.shift*flank*(.71f+.43f*open)-.23f*pulse*pos*1000/f+lag;
            if (catchVoice) {
                // Emphasize the first contact in a group and let the next
                // one miss part of the opening. Keep the centre of the
                // vowel in place across successive groups.
                float pair=.32f*h.pulses.gain+.54f*source.contact.depth;
                pulse=.56f*pulse+.44f*flank*pair;
                shift=.74f*shift+flank*(.66f*source.contact.offset+.075f*release);
            }
            float delta=warp(shift,1+.92f*pulse-.32f*squeeze);
            if (catchVoice)
                delta+=ridge*(.24f+.96f*pulse-.67f*squeeze)*(.56f+1.16f*dark);
            float cd=h.creak.run(delta,k,cut,catchVoice ? 1.f : .88f);
            float change=(.62f+.25f*h.edge+.10f*release+.23f*s(h.pressure))*((1.05f+.3f*open)*cd+pulse*(.09f*x+.92f*core)
                        +(.23f+.74f*std::max(0.f,pulse)-1.36f*squeeze)*bite
                        -(.58f+.54f*front)*squeeze*core
                        +(.42f+1.15f*pulse)*twang);
            if (catchVoice) change=.48f*change+(.58f+.4f*release)*cd+.42f*pulse*core;
            float grip=catchVoice ? 1.f+.12f*release+.23f*dark+.24f*(1-source.carry)
                                 -.32f*source.carry*s((h.age-.105f)/.22f)*(1-attack) : 1;
            float cap=.295f+.17f*clarity+.04f*release;
            creakChange=grip*accentGate*limitChange(change,h.creakPower,cap);
        }

        // Rattle has its own connected-vowel envelope and two time scales.
        float grain=noise(h.grain,109), drift=noise(h.drift,10), flutter=noise(h.flutter,940);
        follow(h.effort,drive*(.43f+.57f*clarity),dt*16);
        float rate=std::clamp(26+.045f*h.f0+8*drive+11*h.pressure+7*front
                              +20*drift+9*grain+7*fast-6*activeGrowl*roll,23.f,98.f);
        // A slow voice can reach one contact every other cycle. Keep the
        // main contact rate below that lock and vary the opening per hit.
        // Update the interval while the tract is open, away from the
        // contact at phase zero. A deep hit allows more time for recovery.
        const bool chatter=(model.contacts & Model::Chatter) && knob[Rattle]>0;
        float character=knob[Character];
        float group=0, surge=0;
        const bool valve=model.physics & Model::ValveRattle;
        const float striking=(valve || (model.contacts & Model::Surge)) ? character : 0;
        float ceiling=.30f+.04f*drift+.02f*w;
        if (chatter) {
            if (!h.hadRattle) source.group={};
            float supply=gate*(.4f*source.strain+.36f*h.effort+.24f*drive);
            float pace=1;
            if (reboundOnly) {
                pace=.94f+.12f*character+.36f*(source.strain-.6f)+.39f*drift+.28f*attack;
                supply*=1+.28f*(source.focus-.55f)-.36f*release;
            }
            group=source.group.advance(dt*pace,supply,drift,h.closure);
            // Fast opening at the beginning of a burst, slowing as the
            // stored energy is depleted. Keep clear of the half-rate lock.
            rate+=6.f+character*(19*source.group.charge-12*group+7*attack);
            ceiling+=.036f+character*(.051f*source.group.charge-.039f*group);
            if (model.physics & Model::Split) {
                float high=s((h.f0-260)/120);
                float target=65+14*source.group.charge-8*group+9*drift;
                rate+=high*(target-rate);
                ceiling+=high*(.26f-ceiling);
            }
            if (valve || (model.contacts & Model::Surge)) {
                float push=gate*drive*(1-.59f*h.bend)*(1-.68f*release);
                surge=source.group.surge(dt,push);
                float support=surge*(.56f+.44f*source.strain);
                float descent=std::min(1.f,1.47f*source.group.sustained);
                // Approach the faster rate only on an accent. Limit the
                // nominal rate below one third of the tracked lead there.
                rate+=striking*support*(88.f-26.f*descent+15*drift+6*w-rate);
                ceiling+=striking*surge*(.268f+.022f*drift-ceiling);
            }
        }
        float speed=std::min(rate,ceiling*h.f0);
        if (reboundOnly && chatter) {
            // Let the rapid onset separate into slower contacts on
            // sustained notes. Renew the attack when pressure rises.
            float relaxed=s((h.age-.105f)/.46f)*(1-.68f*attack);
            float falling=1-s((source.group.charge-.19f)/.48f);
            float landing=14+4*character+7*drift+4*w;
            speed-=relaxed*(.36f+.64f*falling)*std::max(0.f,speed-landing);
            // A glottal pulse gives the obstruction a small push. Limit
            // its influence to avoid a fixed subharmonic on long notes.
            speed*=1+.16f*source.focus*std::cos(tau*cycle);
        }
        h.pulse+=dt*speed/h.interval;
        if (h.pulse>=.5f) {
            h.pulse-=1;
            h.interval=1+.22f*grain+.13f*fast+.17f*(h.intensity-.5f);
        }
        float p=tau*h.pulse;
        // Avoid sustained rattling during runs of short notes or quiet breath.
        float stable=1-.55f*h.bend;
        float force=(.68f+.32f*clarity)*s((h.age-.036f)/.117f)*stable;
        follow(h.intensity,force*drive,dt*38);
        float mix=(.21f+.79f*rise)*(.35f+.65f*s((h.age-.2f)/.61f));
        float rattle=0;
        if (reboundOnly && knob[Rattle]>0) {
            // Keep the dry consonants. Use the same symmetric five taps
            // for the original vowel and its fractionally delayed copy.
            if (!h.hadRattle) {
                tract.clear();
                h.rattlePower=h.bassP=0;
                source.protectR={};
            }
            auto pair=[&](int i) {return .5f*(speech.at(delay-i)+speech.at(delay+i));};
            float voice=.25f*(x+2*pair(1)+pair(2));
            int span=std::max(2,delay/5);
            auto band=[&](int i) {return .25f*(pair(i-1)+2*pair(i)+pair(i+1));};
            float upper=voice-band(span);
            float nearBand=band(delay/2);
            float middle=voice-.5f*(nearBand+band(delay*2/3));
            // A short closure followed by a brighter release. Strongest
            // near the edge of a group, with space between groups.
            float width=.36f-.41f*character;
            float contact=s((std::cos(p)+width)/(1+width));
            float burst=s((group-.12f)/.77f);
            h.closure=contact*burst;
            float moving=group*(1-burst);
            float impact=.05f+1.85f*moving+.79f*burst;
            float emphasis=.92f+.32f*drift+.34f*(source.strain-.6f)+.24f*surge+.24f*w;
            float touch=impact*(1.27f+.21f*character)*emphasis;
            float releaseStroke=source.group.release(dt,touch*contact);
            // At moderate Melodic settings let the slower pressure change
            // lead the attack. Preserve sharper contacts in Striking.
            float gentle=(1-character)*(1-knob[Rattle]);
            float closure=touch*contact;
            closure+=gentle*(source.group.compression-closure);
            float opening=releaseStroke*(1.59f+.40f*character);
            // Move the vowel slightly over the slower pressure cycle.
            // Even at 8 kHz the cubic taps fit inside the dry delay.
            float arc=(.89f-.23f*character)*burst-.48f*source.group.charge-.13f;
            // Slow bass cycles already carry audible pitch motion. Keep
            // the colour change there without adding a second wobble.
            float bass=s((158-h.f0)/54);
            float flex=(.59f+.24f*character)*(.87f+.42f*drift)*(1-.83f*bass);
            float age=delay+flex*arc*.000112f/dt;
            float across=.25f*speech.cubic(age)+.25f*(speech.cubic(age-1)+speech.cubic(age+1))
                         +.125f*(speech.cubic(age-2)+speech.cubic(age+2));
            float depth=.46f*(1-clarity)+.37f*dark;
            float support=1+.82f*depth*s((h.f0-128)/100);
            // Recover motion in vowels with little upper energy.
            float bandPower=follow(h.rattlePower,middle*middle+.5f*upper*upper,energySpeed);
            float strength=std::sqrt(bandPower)/(level+.0001f);
            float shadow=1-s((strength-.14f)/.66f);
            support*=1+shadow*(.81f+1.35f*bass);
            // Reinforce the opening less when the vowel is already bright.
            opening*=1-.50f*s((strength-.71f)/.61f);
            float tap=opening-.50f*closure;
            float shading=(.18f+.13f*character+.29f*depth)*arc+(.13f+.27f*depth)*tap;
            shading*=1-.32f*bass;
            // Colour the pressure recovery with the singer's current and
            // preceding period. Keep transients out of the resonators.
            float linked=.70f*voice+.30f*previousCycle-.51f*nearBand;
            float tone=tract.rebound(linked*(.53f*arc+.70f*tap),linked*(1.17f*opening-.52f*closure));
            support*=1+(.82f-.11f*character)*(1-knob[Rattle]);
            float edge=((.79f+.23f*character)*tap+.33f*bass*arc)*upper*(1-.46f*gentle);
            // Keep the slow movement off the lead on rounded vowels.
            // A half-period sum keeps even harmonics on sparse vowels.
            // Back off during bends where the phase estimate can lag.
            float even=.5f*(x+speech.cubic(delay+.5f*period));
            float spare=shadow*shadow*(1-h.bend);
            float vowel=even*(.49f*arc+.62f*tap);
            float change=(1-.48f*spare)*(.67f*(across-voice)+shading*middle)
                        +edge+1.04f*tone+.51f*spare*vowel;
            float coloured=source.protectR.remove(change,1/period,.89f*(.36f+.64f*shadow));
            // Follow whole groups over several cycles. Increase
            // quiet contacts on connected vowels, preserving the accents.
            float power=follow(h.bassP,coloured*coloured,dt*17);
            float light=1-s((std::sqrt(power)/(level+.0001f)-.10f)/.22f);
            float lift=1+.25f*light*(1-.5f*character)*s(h.age/.16f);
            rattle=live*h.intensity*support*lift*coloured;
        } else if (knob[Rattle]>0) {
            if (!h.hadRattle) {
                tract.clear();
                h.rattle={};
                h.bass=h.bassP=h.rattlePower=h.rattleLow=0;
            }
            // Contact groups follow the vowel's pressure and brightness.
            // Drift can break a group even when the singer holds a level note.
            float beat=s(.39f*h.effort+.15f*drive+.28f*h.pressure+.41f*drift+.21f*w-.19f*release+.12f);
            // Weak contacts can miss the opening entirely. A deeper hit
            // holds for longer and the rebound excites a different band.
            float gap=.65f-.41f*beat-.15f*drive+.21f*w+.29f*grain;
            float contact=s((std::cos(p+.17f*grain)+.085f*fast-gap)/1.14f);
            if (model.physics & Model::Split) {
                float slip=source.group.split(dt,h.bend,h.f0/std::max(speed,1.f),drift);
                float second=s((std::cos(p-tau*slip)+.085f*fast-gap)/1.14f);
                contact+=.47f*(second-contact);
            }
            if (chatter) {
                contact*=(.56f+.42f*beat+.15f*attack)*(1+character*(.83f*group-.43f));
                contact=std::min(1.f,contact);
            }
            float slope=h.hadRattle ? (contact-h.closure)/(dt*1200) : 0;
            h.closure=contact;
            float hit=std::max(0.f,slope), lift=std::max(0.f,-slope);
            // A partial obstruction changes the timing and amplitude of the
            // excitation. The rebound goes through the same vowel as the lead.
            float catchDepth=contact*(.89f+.35f*character+.24f*beat);
            float timing=.10f*catchDepth+.09f*hit-.15f*lift+.023f*flutter;
            float gain=1-.78f*catchDepth+.78f*lift+.14f*grain+.17f*flutter;
            if (valve) {
                timing=.072f*catchDepth+.05f*hit-.11f*lift;
                gain=1-.84f*catchDepth+1.16f*lift;
            }
            float excitation=warp(timing,gain);
            if (model.contacts & Model::Chatter)
                excitation+=ridge*(1.68f*lift+.37f*contact-.6f*hit)*(.34f+1.55f*dark);
            float voice=h.rattle.run(excitation,k,cut,.97f);
            if (model.physics & Model::AlignRattle)
                voice+=1.24f*tract.align(x*(lift-.43f*contact),h.f0,gate*(1-h.bend));
            float bass=follow(h.bass,x,low);
            float bassRatio=std::sqrt(follow(h.bassP,bass*bass,energySpeed))/level;
            float protect=1-.29f*s((bassRatio-.12f)/.24f);
            // Use the existing residual delay for a symmetric emphasis near
            // 3 kHz. Both neighbours are in the ring. Unlike a causal
            // high-pass, this stays in phase with the dry upper partials.
            float air=.5f*x-.25f*(speech.at(delay-2)+speech.at(delay+2));
            // Reopening accentuates existing upper partials. Avoid phase
            // reversal during closure, which would mask the amplitude ripple.
            float opening=contact*(1-contact)+(1.16f+.33f*drift)*lift;
            // Each contact loads the lower resonance. Reopening releases
            // a brighter, short-lived response shaped by the same vowel.
            float ring=tract.rebound(core*(.65f*contact+hit),air*(opening+1.45f*lift));
            float edge=core*(.1f*grain-.34f*catchDepth+.78f*lift-.25f*hit)
                      +air*(2.36f*opening-.8f*contact-.53f*hit);
            // Resonant low vowels otherwise turn the rebounds into a second
            // low note. Let the attack ride the upper partials instead.
            // Sparse upper notes need less movement in the carrier.
            // Transfer the contact to the high part of the same vowel.
            float sparse=chatter ? s((h.f0-185)/145)*(1-.42f*clarity) : 0;
            float brush=voice-(.69f+.31f*sparse)*follow(h.rattleLow,voice,mid);
            // Rattle and Growl can reinforce one low beat. Crossfade the
            // low part of the rebound out when Growl already supplies it.
            float overlap=activeGrowl*knob[Rattle];
            float movement;
            float rebound=lift+.22f*opening-.38f*hit;
            if (valve && chatter) {
                // Reopen into the vowel's own partials. The second
                // character has a shorter, more prominent rebound.
                movement=(.83f+.29f*mix)*(1-.68f*overlap)*brush
                         +(.72f+.45f*character)*edge
                         +(2.4f+1.9f*character)*ring
                         +rebound*((3.8f+3.f*character)*air+.46f*core);
            } else movement=(.62f+.34f*mix)*(1-.68f*overlap)*brush+(.76f+.57f*character)*edge
                          +(.32f+.46f*character)*(opening-.22f*contact)*bite
                          +(1.65f+1.72f*character)*ring
                          +edgeDrive*(.72f+.94f*character)*(opening+.14f*grain-.37f*contact)*twang;
            float pressure=(.26f+.62f*beat+.18f*drive+.31f*tension)*(1.43f-.49f*clarity);
            float emphasis=1;
            if (model.contacts & Model::Chatter) {
                // A short high-band rebound follows the catch. It is
                // strongest when the singer leans into the vowel.
                float grouped=1+character*(.75f*group-.45f);
                if (!valve) movement+=rebound*((2.6f+1.8f*character)*air+1.54f*ring)
                                +(.25f+.2f*character)*contact*flutter*core;
                float relief=1-.14f*sparse*s((knob[Rattle]-.48f)/.52f);
                // Match the broad level range of the original control.
                // Keep the modulation contrast between the two characters.
                emphasis=(.64f+.31f*beat+.13f*dark+.08f*character)
                         *grouped*(1-.32f*h.bend)*relief;
                if (model.physics & Model::Split) {
                    // Continuous narrow-band flutter can imply an octave
                    // below the melody. Reserve stronger strikes for changes.
                    float accent=std::max({attack,h.bend,1-rise});
                    movement+=accent*((lift-.55f*contact)*1.4f*core
                                      +(.54f*opening+lift-.23f*contact)*bite-.31f*movement);
                    emphasis*=.79f+(.4f-.25f*character)*group+.26f*accent;
                }
                if (striking>0) {
                    float reboundGain=striking*surge*(1-.55f*h.bend);
                    movement+=reboundGain*(lift-.79f*contact)*(.88f*core+.09f*x+1.36f*air);
                    emphasis*=1+striking*(-.21f+(.51f-.19f*dark-.16f*knob[Rattle]*sparse)*surge);
                    if (valve) {
                        // Keep the rebound distinct without sustaining a
                        // second pitch as the opening approaches one in three.
                        float risk=s((speed/std::max(h.f0,1.f)-.22f)/.08f)*s((knob[Rattle]-.55f)/.45f);
                        emphasis*=1+striking*(.08f+.25f*beat-.24f*group-.24f*risk);
                    }
                }
            }
            rattle=emphasis*limitChange(2.08f*h.intensity*movement*protect*pressure,h.rattlePower,
                               (.15f+.268f*beat)*(.77f+.22f*character));
        }
        h.hadRattle=knob[Rattle]>0;
        float load=activeRasp*h.pulses.depth+activeGrowl*(model.obstruct ? closing : std::max(0.f,roll))
                  +knob[Creaking]*accentGate+knob[Rattle]*h.intensity*h.closure;
        follow(h.contactLoad,load,dt*92);
        if (!rasp && !growl && !creak && !h.hadRattle) return 0;
        float weight=.77f+.23f*clarity;
        // The same low pulse can dominate a high, sparse vowel. Transfer
        // some of that energy to irregular grain as the register rises.
        float growlChange=0;
        if (growl) {
            float highNote=s((h.f0-155)/195);
            float rolling=(.73f-.32f*highNote)*(.72f+.42f*open+.21f*w);
            // Colour the rebound with the sung vowel and keep most of the
            // low fundamental out of its amplitude modulation.
            float throat=model.obstruct ? 1.62f*gd : gd-.91f*follow(h.growlLow,gd,cut);
            float edge=(model.physics & Model::FollowRoll) ? .26f : 1.f;
            float change=rolling*(throat+.26f*roll*core)+(.23f+.18f*highNote)*rd
                          +edge*(.14f+.16f*front+.25f*roll)*edgeBite
                          +edge*edgeDrive*(.33f+.74f*roll+.13f*grit)*edgeTwang;
            // The input and obstruction excite the same shifted formants.
            // Confidence falls with sparse harmonics or unstable estimates.
            if (model.resonance) {
                float depth=.025f+.028f*open;
                float support=.45f*h.engagement+.55f*source.carry;
                change+=2.6f*tract.growlBody(x+rolling*throat,depth,support,
                                           gate*(1-h.bend),h.f0);
            }
            // On a stable vowel, relax the heaviest closures after the attack.
            float relief=model.obstruct ? 1-.17f*source.clock.fatigue*s((activeGrowl-.65f)/.5f) : 1;
            if (model.contacts & Model::Roll) {
                change+=.42f*roll*core*source.strain;
                relief*=1.f+.29f*source.accent+.19f*attack+.27f*dark
                            -.105f*source.clock.fatigue*activeGrowl;
            }
            // Reinforce the midrange of the vowel while rolling off the
            // top of the obstruction. The lead bypasses both filters.
            if (model.contacts & Model::Warm) {
                float vowel=follow(h.growlMid,x,mid);
                float bodyTone=vowel-follow(h.growlBass,vowel,low);
                float round=follow(h.growlTone,change,mid);
                float shade=.74f*bodyTone-.57f*(x-vowel);
                change=(.32f+.68f*source.strain)*shade+(1.33f-.53f*dark)*round+.22f*change;
            }
            if (model.protect>0) {
                float amount=model.protect*(.45f+.55f*highNote);
                float bodyTone=source.protectG.remove(change,dt*h.f0,amount);
                change=bodyTone*(1+.42f*amount*(1-clarity));
            }
            // On higher notes let the vowel share the pulse with the upper
            // harmonics. Leave the low register alone near the third-period lock.
            if (model.contacts & Model::Balance) {
                float blend=s((h.f0/model.freeHz-3.f)/1.15f);
                float bodyPulse=roll*(.44f+.19f*source.strain)*(.79f*h.presence+.21f*x);
                change+=blend*(bodyPulse-.47f*change);
            }
            float cap=(.21f+.169f*h.engagement)*(1-.2f*highNote);
            if (model.physics & (Model::Cluster|Model::Static)) {
                // Transfer part of the obstruction to the lower vowel. Leave
                // the high-frequency edge for Rasp and the opening for Rattle.
                float margin=s((h.f0/model.freeHz-2.85f)/1.2f);
                float pulse=margin*roll*h.presence*(.17f+.12f*source.strain+.14f*w);
                change+=pulse+2.1f*tract.cluster(x+rolling*throat,source.strain,model.physics & Model::Static);
            }
            growlChange=relief*limitChange(a*tension*change,h.growlPower,cap);
            if (model.physics & Model::FollowRoll) {
                float third=s(1-std::abs(h.f0-3*source.clock.hz)/std::max(1.f,.18f*h.f0));
                growlChange*=1-.20f*third*s((activeGrowl-.56f)/.44f);
            }
        }
        // Two obstructions draw on the same excitation. Budget contacts
        // before adding Creaking and Rattle so they retain their accents.
        if (model.obstruct)
            weight/=1+1.12f*std::min(activeRasp,activeGrowl);
        float wet = weight*activeRasp*raspChange
                  + weight*activeGrowl*growlChange
                  + gate*(knob[Creaking]*creakChange
                         +knob[Rattle]*(reboundOnly ? 0.f : rattle));
        if (model.filterOnly) wet=0;
        if (moveTract && (rasp || growl))
            wet+=tract.colour(x,model.shift,model.damping,activeGrowl,activeRasp,h.engagement,gate*(1-h.bend),h.f0);
        // Reserve room for the lead when layers are stacked at full depth.
        float layers=knob[Rasp]+knob[Growl]+knob[Rattle]+knob[Creaking]*accentGate;
        float headroom=1-.43f*s((layers-1.26f)/1.93f);
        wet*=headroom;
        float budget = 2.8f*std::min(level,std::sqrt(fastPower+1.e-12f));
        float limited=budget*std::tanh(wet/budget);
        // A catch already reduces the vowel. Keep it out of the saturator
        // while sharing the mix headroom and the full-rate peak protection.
        if (paired && !model.filterOnly)
            limited+=headroom*gate*knob[Creaking]*catchChange;
        if (reboundOnly && !model.filterOnly)
            limited+=headroom*gate*knob[Rattle]*rattle;
        return limited;
    }
};
using Motion=MotionModel<14>;
}
