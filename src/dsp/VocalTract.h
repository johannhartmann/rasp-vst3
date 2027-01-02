#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>

namespace whisky_and_cigars {

// Read broad formant regions from the LPC polynomial already computed by
// the processor. A centroid over a region moves more gently than its peak bin.
class VocalTract {
    static constexpr float tau=6.28318530718f;
    static constexpr std::array<float,12> hz{
        300,450,650,850, 1100,1400,1700,2000,2300, 2600,3000,3500};
    std::array<double,hz.size()> cosine{};
    float dt{};
    struct Mode {
        float c=0, s=0, radius=0, u=0, v=0;
        void tune(float phase) noexcept {
            c=radius*std::cos(phase);
            s=radius*std::sin(phase);
        }
        // A damped rotation stays bounded even as its centre moves.
        float run(float x) noexcept {
            float next=c*u-s*v+(1-radius)*x;
            v=s*u+c*v;
            return u=next;
        }
    } lower, upper;
    // Matched dry and moved resonances. Changing the rotation while
    // retaining a radius below one keeps rapid vowel changes bounded.
    struct Pair {
        Mode dry, moved;
        float hz=0, target=0;
        void init(float f,float radius) noexcept {
            hz=target=f;
            dry=moved={};
            dry.radius=moved.radius=radius;
        }
        float run(float x,float dt,float shift,float damping) noexcept {
            hz+=dt*35*(target-hz);
            dry.tune(tau*dt*hz);
            moved.radius=dry.radius-(1-dry.radius)*damping;
            moved.tune(tau*dt*hz*(1-shift));
            return moved.run(x)-dry.run(x);
        }
    } body, mouth;
    Mode f1Dry, f1Moved, f2Dry, f2Moved;
    Mode chest, crown, first;
    float f3Target=3000, clusterAmount=0, alignment=0;
    int clusterRefresh=0, firstRefresh=0;
    float f1Hz=550, f2Hz=1500, support=0, reliability=0;
    int refresh=0;
    float amount=0;
#ifdef WHISKY_AND_CIGARS_TRACE
public:
    float movement=0, applied1=0, applied2=0;
    std::array<float,4> resonances() const noexcept {
        if (refresh>0) return {body.target,mouth.target,applied1,applied2};
        return {body.target,mouth.target,body.hz*(1-movement),mouth.hz*(1-movement)};
    }
private:
#endif
    float targetOpen=.5f, targetFront=.5f;
public:
    float open=.5f, front=.5f;
    void prepare(float rate) noexcept {
        dt=1/rate;
        for (std::size_t i=0;i<hz.size();++i)
            cosine[i]=std::cos(tau*dt*hz[i]);
        lower.radius=std::exp(-tau*dt*185);
        upper.radius=std::exp(-tau*dt*270);
        reset();
    }
    void reset() noexcept {
        clearColour();
        clearBody();
        open=targetOpen=front=targetFront=.5f;
        f3Target=3000;
        lower.tune(tau*dt*1700);
        upper.tune(tau*dt*3000);
        clear();
    }
    void clearBody() noexcept {
        chest=crown={};
        clusterRefresh=0;
        clusterAmount=0;
        f1Dry=f1Moved=f2Dry=f2Moved={};
        f1Dry.radius=f1Moved.radius=body.dry.radius;
        f2Dry.radius=f2Moved.radius=mouth.dry.radius;
        f1Hz=body.target;
        f2Hz=mouth.target;
        support=reliability=0;
        refresh=0;
    }
    float growlBody(float x,float depth,float effort,float confidence,float pitch) noexcept {
        f1Hz+=dt*42*(body.target-f1Hz);
        f2Hz+=dt*42*(mouth.target-f2Hz);
        float change=std::abs(f1Hz-body.target)+std::abs(f2Hz-mouth.target);
        float trust=std::clamp((445-pitch)/210,0.f,1.f)*std::clamp(1-change/420,0.f,1.f);
        reliability+=dt*80*(confidence*trust-reliability);
        support+=dt*19*(effort*reliability-support);
        if (--refresh<=0) {
            refresh=12;
            float shift1=1-depth*support;
            float shift2=1-.65f*depth*support;
            f1Dry.tune(tau*dt*f1Hz);
            f1Moved.tune(tau*dt*f1Hz*shift1);
            f2Dry.tune(tau*dt*f2Hz);
            f2Moved.tune(tau*dt*f2Hz*shift2);
#ifdef WHISKY_AND_CIGARS_TRACE
            applied1=f1Hz*shift1;
            applied2=f2Hz*shift2;
#endif
        }
        return reliability*((f1Moved.run(x)-f1Dry.run(x))+.65f*(f2Moved.run(x)-f2Dry.run(x)));
    }
    void clearColour() noexcept {
#ifdef WHISKY_AND_CIGARS_TRACE
        movement=0;
#endif
        body.init(550,std::exp(-tau*dt*105));
        mouth.init(1500,std::exp(-tau*dt*165));
        amount=0;
    }
    float cluster(float x,float effort,bool fixed) noexcept {
        clusterAmount+=dt*31*(effort*reliability-clusterAmount);
        float amount=fixed ? .5f : clusterAmount;
        if (--clusterRefresh<=0) {
            clusterRefresh=12;
            float centre=fixed ? 2900 : 2800+.42f*(f3Target-2800)+180*(front-.5f);
            float spread=685-290*amount;
            chest.radius=upper.radius+amount*(lower.radius-upper.radius);
            crown.radius=chest.radius;
            chest.tune(tau*dt*(centre-spread));
            crown.tune(tau*dt*(centre+spread));
        }
        return amount*(chest.run(x)+crown.run(x));
    }
    float align(float x,float pitch,float confidence) noexcept {
        if (--firstRefresh<=0) {
            firstRefresh=12;
            first.radius=body.dry.radius;
            first.tune(tau*dt*body.target);
        }
        float proximity=std::max(0.f,1-std::abs(2*pitch-body.target)/135);
        alignment+=dt*38*(proximity*confidence-alignment);
        return alignment*first.run(x);
    }
    void clear() noexcept {
        firstRefresh=0;
        lower.u=lower.v=upper.u=upper.v=first.u=first.v=alignment=0;
    }

    template<std::size_t N>
    void analyse(const std::array<double,N>& a) noexcept {
        std::array<double,3> weight{}, moment{};
        for (std::size_t i=0;i<hz.size();++i) {
            // Goertzel recurrence for 1 / |A(exp(jw))|^2.
            double q=0,r=0;
            for (double coefficient:a) {
                double next=coefficient+2*cosine[i]*q-r;
                r=q;
                q=next;
            }
            double power=1/(.0001+std::max(0.,q*q+r*r-2*cosine[i]*q*r));
            int region=i<4 ? 0 : i<9 ? 1 : 2;
            weight[region]+=power;
            moment[region]+=power*hz[i];
        }
        float f1=float(moment[0]/weight[0]);
        float f2=float(moment[1]/weight[1]);
        float f3=float(moment[2]/weight[2]);
        f3Target=f3;
        body.target=f1;
        mouth.target=f2;
        targetOpen=std::clamp((f1-365)/370,0.f,1.f);
        targetFront=std::clamp((f2-1250)/865,0.f,1.f);
        lower.tune(tau*dt*f2);
        upper.tune(tau*dt*f3);
    }
    void advance() noexcept {
        open+=dt*68*(targetOpen-open);
        front+=dt*68*(targetFront-front);
    }
    float colour(float x,float shift,float damping,float growl,float rasp,float pressure,
                 float confidence,float f0) noexcept {
        float reliable=confidence*std::clamp((410.f-f0)/190.f,0.f,1.f);
        float change=std::abs(body.target-body.hz)+std::abs(mouth.target-mouth.hz);
        reliable*=std::clamp(1-change/490.f,0.f,1.f);
        amount+=dt*18*(pressure*reliable-amount);
        const float displacement=shift*amount*(growl-.23f*rasp);
#ifdef WHISKY_AND_CIGARS_TRACE
        movement=displacement;
#endif
        float width=damping*amount*rasp;
        float diff=body.run(x,dt,displacement,width)+mouth.run(x,dt,displacement,width);
        return .92f*reliable*std::min(1.f,growl+rasp)*diff;
    }
    float rebound(float strike,float release) noexcept {
        return (1.55f-front)*lower.run(strike)+(.8f+front)*upper.run(release);
    }
};

}
