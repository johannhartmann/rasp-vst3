#pragma once
#include "Controls.h"
#include <cstdint>

namespace throat_riot {
// A contact can start only once per detected edge. Allow the singer to
// settle before rearming, even if a sustained bend keeps the detector high.
struct CreakAccent {
    float elapsed=.25f, recovery=0;
    bool armed=true;
    static float smooth(float x) noexcept {
        x=std::clamp(x,0.f,1.f);
        return x*x*(3-2*x);
    }
    float next(float dt,float edge,bool voiced) noexcept {
        elapsed=std::min(.25f,elapsed+dt);
        if (!voiced || edge<.12f) recovery=std::min(.1f,recovery+dt);
        else recovery=0;
        if (recovery>.033f) armed=true;
        if (armed && voiced && edge>.34f && elapsed>=.195f) {
            elapsed=0;
            armed=false;
        }
        if (elapsed>=.112f) return 0;
        return smooth(elapsed/.009f)*smooth((.112f-elapsed)/.064f);
    }
};

// Causal version of vocal_motion, phrase_motion and rattle_motion.
// All oscillators modulate the input or its LPC residual. None feed audio directly.
class Motion {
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
    // Rasp and Creak share the dry clock, but never consume Growl's random stream.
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
    struct Band {
        float u = 0, v = 0, power = 0;
        // A rotating one-pole resonator. The pole radius stays below one
        // even while its frequency moves.
        float run(float x, float angle, float radius, float level, float speed) noexcept {
            float c = std::cos(angle), sn = std::sin(angle);
            float next = radius*(u*c-v*sn) + (1-radius)*x;
            v = radius*(u*sn+v*c);
            u = next;
            follow(power,u*u,speed);
            return u*level/(std::sqrt(power)+.035f*level);
        }
    };
    struct Synthesis {
        std::array<float, 15> memory{};
        float de = 0, lp = 0;
        float run(float delta, const std::array<float,14>& k, float cut, float weight) noexcept {
            for (int i=13; i>=0; --i) {
                delta -= k[i]*memory[i];
                memory[i+1] = memory[i]+k[i]*delta;
            }
            memory[0] = delta;
            de = delta + .78f*de;
            return de - weight*follow(lp,de,cut);
        }
    };
    struct History {
        CreakAccent contact;
        Pulses pulses;
        Noise wide, fast, breath, grit, fleck, grain, drift, flutter;
        uint32_t seed = 0x7c11dd29;
        float roll = 0, beat = 0, pulse = 0, age = 0, gap = 1;
        float f0 = 0, peak = 0, edge = 0, bend = 0, energy = 0;
        float bass = 0, lower = 0, upper = 0, presence = 0, sat = 0;
        float bassP = 0, midP = 0, highP = 0, presenceP = 0;
        float intensity = 0, exciteLP = 0;
        float other=0, closure=0, raspPower=0, creakPower=0, rattlePower=0;
        bool hadRasp=false, hadGrowl=false, hadCreak=false, hadRattle=false;
        Band mid, high;
        Synthesis rasp, growl, growlGrain, creak;
    } h;
    float dt{}, slew{}, cut{}, low{}, mid{}, hi{}, bright{}, energySpeed{}, midRadius{}, highRadius{};
    Values knob{};
    float advance(float& phase, float hz) const noexcept {
        phase += tau*dt*hz;
        if (phase >= tau) phase -= tau;
        return phase;
    }
public:
    float activeRasp = 0, activeGrowl = 0;
    void prepare(float rate) noexcept {
        dt = 1/rate;
        auto pole = [&](float hz){return 1-std::exp(-tau*dt*hz);};
        slew = pole(25);
        cut = pole(640);
        low = pole(260);
        mid = pole(990);
        hi = pole(2200);
        bright = pole(820);
        energySpeed = pole(10);
        midRadius = 1-pole(245);
        highRadius = 1-pole(354);
        reset();
    }
    void reset() noexcept { h = {}; knob = {}; activeRasp = activeGrowl = 0; }

    template<class Ring>
    float run(const Values& target, float gate, float period, float cycle, bool odd,
              float fastPower, float slowPower, const Ring& speech, const Ring& residual,
              int delay, const std::array<float,14>& k) noexcept {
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
        float falling = s((.87f-fastPower/(h.energy+1.e-10f))/.58f);
        float border = std::max({1-s(std::abs(h.age-.065f)/.085f),falling,.76f*h.bend});
        follow(h.edge,border,dt*70);
        const float accentGate=h.contact.next(dt,h.edge,gate>.18f && h.age>0);

        auto noise = [&](Noise& n,float hz){return n.next(dt*hz,h.seed);};
        float w=noise(h.wide,24), b=noise(h.breath,5), fast=noise(h.fast,125);
        float grit=noise(h.grit,420), fleck=noise(h.fleck,1150);
        float a = (.23f+.77f*drive)*(.9f+.16f*b)*(.63f+.55f*body);
        float autom = knob[Auto];
        float late = s((h.age-.065f)/.37f);
        float early = s(h.age/.14f)*(1-.55f*s((h.age-.35f)/.65f));
        activeRasp = knob[Rasp]*gate*(1-autom + autom*(.40f+.35f*late)*drive);
        activeGrowl = knob[Growl]*gate*(1-autom + autom*(.23f+.56f*early)*drive);
        float ph = advance(h.roll,std::clamp(.07f*h.f0+44,48.f,85.f)*(1+.25f*w+.18f*b));
        // Keep shared phase and noise clocks running. Only the synthesis
        // filters sleep once the smoothed controls reach exact zero.
        const bool growl=knob[Growl]>0;
        const bool rasp=knob[Rasp]>0;
        const bool creak=knob[Creaking]>0;
        if (!rasp && h.hadRasp) { h.rasp={}; h.raspPower=0; }
        if (!growl && h.hadGrowl) { h.growl={}; h.growlGrain={}; }
        if (!creak && h.hadCreak) { h.creak={}; h.creakPower=0; }
        h.hadRasp=rasp;
        h.hadGrowl=growl;
        h.hadCreak=creak;
        float roll = growl ? std::cos(ph)+.47f*std::cos(2*ph+.7f)+.18f*std::cos(3*ph+.5f) : 0;
        float half = .5f*tau*(cycle+float(odd));
        float rag = growl ? .5f*std::cos(half+1.65f*w+.55f*fast)+.53f*fast+.94f*grit : 0;
        auto warp = [&](float ms, float gain) {
            float age = std::clamp(delay+.001f*ms/dt,1.f,2.f*delay);
            return residual.interpolate(age)*gain-e;
        };
        // Preserve the original grain mixed into Growl, including when both
        // controls are active. Rasp now shapes a different excitation.
        float rd=growl ? h.growlGrain.run(warp(.095f*rag+.071f*fleck,1+.69f*rag+.52f*fleck),k,cut,.68f) : 0;
        float gd=growl ? h.growl.run(warp(.13f*std::sin(ph)+.06f*fleck,1+.8f*roll+.29f*grit+.29f*fleck),k,cut,.27f) : 0;
        float core=x-follow(h.presence,x,bright);
        float sat=(std::tanh(1.7f*x/level+.27f)-.263625f)*level;
        float present=std::sqrt(follow(h.presenceP,core*core,energySpeed));
        float bite=core*(.55f*std::min(3.f,level/(present+.13f*level)))+1.45f*(sat-follow(h.sat,sat,mid));

        // Limit the added signal before applying the knob. This leaves the
        // dry fundamental untouched and preserves a useful depth range.
        auto limitChange = [&](float change, float& power, float cap) {
            float rms=std::sqrt(follow(power,change*change,dt*140)+1.e-12f);
            return change*std::min(1.f,cap*level/rms);
        };
        h.pulses.advance(cycle,f);
        float pos=cycle<.5f ? cycle : cycle-1;
        float flank=s((.48f-std::abs(pos))/.29f);
        float raspChange=0,creakChange=0;
        if (rasp) {
            // Irregular clusters close more sharply under pressure. Width
            // and gain follow the same event, without a half-rate clock.
            float cluster=.37f+.63f*s(.52f+.72f*w+.22f*b);
            float depth=h.pulses.depth*cluster;
            float close=depth*s(1-std::abs(pos)/(.22f+.24f*depth));
            float press=(.34f+.66f*drive)*close;
            float gain=1+.40f*grit+.26f*fleck-1.10f*close+.46f*press*s(1-std::abs(pos)/.11f);
            float delta=warp(.064f*fleck-.98f*press*pos,gain);
            float grain=h.rasp.run(delta,k,cut,.94f);
            raspChange=limitChange(a*(1.18f*grain+(.26f+1.5f*close+.49f*grit+1.06f*fast)*bite),h.raspPower,.40f);
        }
        if (creak) {
            float pulse=h.pulses.gain*flank;
            float shift=h.pulses.shift*flank-.19f*pulse*pos*1000/f;
            float delta=warp(shift,1+.67f*pulse);
            float cd=h.creak.run(delta,k,cut,.88f);
            float change=(.38f+.62f*h.edge)*(1.05f*cd+.74f*pulse*core+.19f*bite);
            creakChange=accentGate*limitChange(change,h.creakPower,.30f);
        }

        // Rattle has its own connected-vowel envelope and two time scales.
        float grain=noise(h.grain,109), drift=noise(h.drift,10), flutter=noise(h.flutter,940);
        float group=advance(h.beat,(9.3f-4.1f*rise)*(1+.24f*b+.08f*w));
        float rate=std::clamp(47+.04f*f+6*drive+9*drift+8*grain+5*fast,38.f,97.f);
        float p=advance(h.pulse,rate);
        float other=advance(h.other,std::clamp(1.34f*rate+11*w+7*fast,54.f,127.f));
        float clarity=s((present/level-.20f)/.34f);
        // Avoid sustained rattling during runs of short notes or quiet breath.
        float stable=1-.55f*h.bend;
        float force=(.38f+.62f*clarity)*s((h.age-.065f)/.17f)*stable;
        follow(h.intensity,force*drive,dt*38);
        float mix=(.21f+.79f*rise)*(.35f+.65f*s((h.age-.2f)/.61f));
        float rattle=0;
        if (knob[Rattle]>0) {
            if (!h.hadRattle) {
                h.mid={}; h.high={};
                h.bass=h.upper=h.lower=h.bassP=h.midP=h.highP=h.exciteLP=h.rattlePower=0;
            }
            float beat=s((std::cos(group)+.39f*std::sin(2*group)+.42f)/1.28f);
            // Detuned motion can miss the opening entirely. A deeper hit
            // holds for longer and the rebound excites a different band.
            float gap=.70f-.56f*beat-.10f*drive+.13f*w+.062f*grain;
            float contact=s((.80f*std::cos(p)+.43f*std::cos(other+.43f)-gap)/1.08f);
            float slope=h.hadRattle ? (contact-h.closure)/(dt*1200) : 0;
            h.closure=contact;
            float hit=std::max(0.f,slope), lift=std::max(0.f,-slope);
            float rough=speech.interpolate(delay+(1.7f*flutter+2.6f*grain+3*contact)/(48000*dt));
            float excite=level*std::tanh((2.3f*rough+.7f*x)/level)*(.42f+1.5f*contact+2.7f*lift+.15f*flutter);
            float bass=follow(h.bass,x,low), upper=follow(h.upper,x,hi), lower=follow(h.lower,x,mid);
            auto ratio=[&](float& memory,float y){return std::sqrt(follow(memory,y*y,energySpeed))/level;};
            float protect=1-.44f*s((ratio(h.bassP,bass)-.08f)/.25f);
            float m=h.mid.run(excite,tau*dt*(960+353*rise+116*beat+45*grain),midRadius,level,energySpeed);
            float t=h.high.run(excite,tau*dt*(2470+632*rise+168*beat+93*grain),highRadius,level,energySpeed);
            m*=.12f+.88f*s((ratio(h.midP,upper-lower)-.04f)/.32f);
            t*=.09f+.91f*s((ratio(h.highP,x-upper)-.025f)/.23f);
            float edge=excite-follow(h.exciteLP,excite,mid);
            float accent=(beat-.43f)*(.88f+.23f*w);
            float scratch=core*(.24f*grain+2.8f*lift-2.5f*hit-1.7f*contact)+.14f*edge;
            float brush=(upper-lower)*(.5f*beat+1.25f*lift)+core*(.67f*accent+.21f*beat)
                       +(x-upper)*(.18f-2.f*contact+2.1f*lift);
            float strike=(contact+.7f*hit)*(.44f+.56f*beat);
            float melodic=(.19f+.32f*accent)*m+(.096f+.85f*strike+.75f*lift)*t+brush;
            float strong=(.29f+.54f*accent)*m+(.15f+1.36f*strike+.94f*lift)*t+1.23f*brush;
            float character=knob[Character];
            float movement=(1-character)*protect*(mix*melodic+scratch)
                          +character*std::sqrt(protect)*(mix*strong+1.25f*scratch);
            rattle=limitChange(2.1f*h.intensity*movement,h.rattlePower,.28f+.087f*character);
        }
        h.hadRattle=knob[Rattle]>0;
        if (!rasp && !growl && !creak && !h.hadRattle) return 0;
        float weight=.59f+.41f*clarity;
        float growlTrim=(.54f+.18f*s((f-115)/95))*(1-.18f*s((f-310)/140));
        float wet = weight*activeRasp*raspChange
                  + weight*growlTrim*activeGrowl*a*(1.07f*gd+(.14f+.33f*roll)*bite+.12f*rd)
                  + gate*(knob[Creaking]*creakChange
                         +knob[Rattle]*rattle);
        float budget = 2.8f*std::min(level,std::sqrt(fastPower+1.e-12f));
        return budget*std::tanh(wet/budget);
    }
};
}
