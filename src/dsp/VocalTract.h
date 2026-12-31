#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>

namespace throat_riot {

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
        open=targetOpen=front=targetFront=.5f;
        lower.tune(tau*dt*1700);
        upper.tune(tau*dt*3000);
        clear();
    }
    void clear() noexcept { lower.u=lower.v=upper.u=upper.v=0; }

    void analyse(const std::array<double,15>& a) noexcept {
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
        targetOpen=std::clamp((f1-365)/370,0.f,1.f);
        targetFront=std::clamp((f2-1250)/865,0.f,1.f);
        lower.tune(tau*dt*f2);
        upper.tune(tau*dt*f3);
    }
    void advance() noexcept {
        open+=dt*68*(targetOpen-open);
        front+=dt*68*(targetFront-front);
    }
    float rebound(float strike,float release) noexcept {
        return (1.55f-front)*lower.run(strike)+(.8f+front)*upper.run(release);
    }
};

}
