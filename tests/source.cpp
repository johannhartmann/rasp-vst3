// Exercise the experimental path in normal CI builds too.
#include "WhiskyAndCigarsDSP.h"
#include <cstdlib>
#include <iostream>

using namespace whisky_and_cigars;
static void check(bool ok,int line) {
    if (!ok) {
        std::cerr << "source check failed at " << line << '\n';
        std::exit(1);
    }
}
#define REQUIRE(test) check((test),__LINE__)

int main() {
    // At 6 kHz in a 24 kHz residual the midpoint of a unit cosine
    // should stay closer to unity than with linear interpolation.
    const float mid=std::sqrt(.5f);
    float cubic=VoiceProcessor<true>::testHalfSample(-mid,mid,mid,-mid);
    REQUIRE(cubic>.88f && cubic<1 && cubic>mid);
    // A faster mid-register growl should be transient. A steady 3:1
    // lock caused long changes in tracked melody on the 241 Hz take.
    for (float f : {156.f,241.f,267.f,414.f}) {
        Source::Clock onset;
        const auto model=Model::articulation();
        const float step=f/24000;
        float cycle=0;
        for (int i=0;i<24000;++i) {
            cycle+=step;
            if (cycle>=1) cycle-=1;
            onset.tick(model,1.f/24000,step,f,cycle,f,1,.55f,0,0,0);
            if (i==1200 && f>200 && f<300) REQUIRE(onset.hz>69);
            if (i>12000 || f==156 || f==414) REQUIRE(onset.hz<60);
        }
    }
    Source::Clock clock;
    Model lock;
    lock.clock=Model::Sustained;
    lock.freeHz=77;
    float cycle=0;
    for (int i=0;i<36000;++i) {
        float glide=std::clamp((i-12000)/12000.f,0.f,1.f);
        float pitch=156+77*glide;
        float step=pitch/12000;
        float before=clock.phase;
        clock.tick(lock,1.f/12000,step,pitch,cycle,pitch,
                   i<12000 || i>=24000 ? 1.f : .1f,.55f,0,0,0);
        cycle+=step;
        if (cycle>=1) cycle-=1;
        float advance=clock.phase-before;
        if (advance<0) advance+=1;
        REQUIRE(advance>0 && advance<.01f);
        if (i==11999) REQUIRE(std::abs(clock.divisor-2)<.01f);
        if (i==35999) REQUIRE(std::abs(clock.divisor-3)<.01f);
    }
    VocalTract tract;
    tract.prepare(24000);
    // Two independently updated resonators can round differently with
    // fused multiply-add. The bypass and dry output checks stay exact.
    float cancellation=0;
    for (int i=0;i<5000;++i) {
        float delta=tract.colour(.3f,0,0,1,1,1,1,156);
        REQUIRE(std::isfinite(delta));
        cancellation=std::max(cancellation,std::abs(delta));
    }
    std::cout << "Unshifted resonance residual: " << cancellation << '\n';
    REQUIRE(cancellation<1.e-6f);
    for (int i=0;i<5000;++i)
        REQUIRE(std::abs(tract.colour(.3f,.06f,.22f,1,1,1,1,156))<1);
    tract.clearColour();
    REQUIRE(tract.colour(0,.06f,.22f,1,1,1,1,156)==0);
    for (int i=0;i<8000;++i) {
        float x=.2f*std::cos(.14f*i);
        REQUIRE(tract.growlBody(x,.05f,1,1,520)==0);
    }
    for (int i=0;i<8000;++i) {
        float x=.2f*std::cos(.14f*i);
        REQUIRE(std::abs(tract.growlBody(x,.05f,1,1,155))<1);
    }
    auto moved=tract.resonances();
    REQUIRE(moved[2]<moved[0] && moved[3]<moved[1]);
    tract.clearBody();
    REQUIRE(tract.growlBody(0,.05f,1,1,155)==0);
    Source strong, soft;
    for (int i=0;i<12000;++i) {
        float e=i%120==0 ? .9f : .03f;
        strong.phrase(1.f/24000,e,(i%120)/120.f,1,0,0);
        soft.phrase(1.f/24000,e*.05f,(i%120)/120.f,1,0,0);
    }
    REQUIRE(strong.focus>.95f && std::abs(strong.focus-soft.focus)<1.e-5f);
    float held=strong.expression;
    for (int i=0;i<2400;++i) strong.phrase(1.f/24000,0,(i%120)/120.f,0,0,1);
    REQUIRE(strong.expression<held && strong.expression>0);
    REQUIRE(Source::sharpen(.1f,.1f,.2f,1,1)==0);
    REQUIRE(Source::sharpen(.1f,-.2f,.2f,1,1)==-Source::sharpen(-.1f,.2f,.2f,1,1));

    WhiskyAndCigarsDSP dsp;
    Values off{}, full{1,1,1,1,1,1};
    for (int rate : {8000,17999,18000,32000,35999,44100,48000,96000,192000,384000}) {
        dsp.prepare(rate);
        VoiceProcessor<false> reference;
        reference.prepare(rate);
        REQUIRE(dsp.latencySamples()==reference.latencySamples());
        for (int i=0;i<rate/8;++i) {
            float x=i==0 ? .4f : 0;
            REQUIRE(dsp.process(x,off)==(i==dsp.latencySamples() ? .4f : 0));
        }
        dsp.reset();
        for (int i=0;i<rate/6;++i) {
            float x=.23f*std::sin(1200.f*i/rate);
            REQUIRE(dsp.process(x,.7f)==reference.process(x,.7f));
        }
        dsp.reset();
        for (int i=0;i<rate/6;++i)
            REQUIRE(std::abs(dsp.process(.3f*std::sin(1200.f*i/rate),full))<=.95f);
    }

    // The legato state changes high Rasp only. Keep the other solo
    // textures identical even across fast changes of register.
    VoiceProcessor<true> positive, negative;
    auto first=Model::candidate();
    first.connected=false;
    for (auto v : {Values{0,1},Values{0,0,1},Values{0,0,0,1},Values{1}}) {
        positive.prepare(48000,Model::candidate());
        negative.prepare(48000,first);
        float phase=0;
        double difference=0;
        for (int i=0;i<48000;++i) {
            float t=i/48000.f;
            phase+=6.2831853f*(300+48*std::sin(12*t))/48000;
            float x=.19f*std::cos(phase)+.12f*std::cos(2*phase)+.05f*std::cos(4*phase);
            float a=positive.process(x,v), b=negative.process(x,v);
            difference+=std::abs(a-b);
        }
        REQUIRE(v[Rasp]>0 ? difference>1 : difference==0);
    }
    // Each contact model must work independently. Rasp has no direct
    // post-filter path. Neither Rattle character depends on another knob.
    for (auto v : {Values{1},Values{0,1},Values{0,0,1},Values{0,0,0,1},Values{0,0,0,1,1}}) {
        auto compare=Model::third();
        compare.contacts=v[Rasp] ? Model::Grain : v[Growl] ? Model::Roll :
                         v[Creaking] ? Model::Catch : Model::Chatter;
        if (v[Rasp]) compare.direct=0;
        if (v[Growl]) compare.protect=Model::candidate().protect;
        positive.prepare(48000,Model::candidate());
        negative.prepare(48000,compare);
        for (int i=0;i<24000;++i) {
            float x=.19f*std::cos(.021f*i)+.11f*std::cos(.042f*i);
            REQUIRE(positive.process(x,v)==negative.process(x,v));
        }
    }
    // At the carrier the tracking filter removes most of the added
    // signal, but keeps much more of a high partial.
    for (float f : {105.f, 235.f, 375.f}) {
        for (int partial : {1, 5}) {
            Source::Carrier filter;
            double power=0, input=0;
            for (int i=0;i<12000;++i) {
                float x=std::sin(6.2831853f*f*partial*i/24000);
                float y=filter.remove(x,f/24000,.82f);
                if (i>=2400) {
                    power+=y*y;
                    input+=x*x;
                }
            }
            REQUIRE(partial==1 ? power<.05*input : power>.85*input);
        }
    }
    Source::Contact contact;
    for (int i=0;i<1000;++i) {
        contact.advance(.1f,0,0,180);
        contact.advance(.51f,(i%100)*.01f,std::sin(.13f*i),80.f+i%480);
        auto firstDepth=contact.depth;
        REQUIRE(std::abs(firstDepth)<=.521f && std::abs(contact.offset)<=.161f);
        contact.advance(.9f,1,1,190);
        REQUIRE(contact.depth==firstDepth);
    }
    // A held vowel must allow new groups with quiet gaps in between.
    // The energy reservoir and activity must decay without more input.
    for (int rate : {12000,22050,24000,32000}) {
        Source::RattleGroup group;
        int starts=0, gaps=0;
        for (int i=0;i<2*rate;++i) {
            bool prev=group.striking;
            float activity=group.advance(1.f/rate,i<rate ? .8f : 0.f,0,.2f);
            REQUIRE(activity>=0 && activity<=1 && group.charge>=0 && group.charge<=1);
            if (!prev && group.striking) ++starts;
            if (i<rate && activity<.1f) ++gaps;
        }
        REQUIRE(starts>=3 && starts<=10 && gaps>rate/10);
        REQUIRE(group.activity<.0001f && group.charge<.01f);
    }
    // A held vowel gives one rate surge, then settles until the next push.
    for (int rate : {12000,22050,24000,32000}) {
        Source::RattleGroup group;
        float peak=0;
        for (int i=0;i<3*rate;++i) {
            float amount=group.surge(1.f/rate,i<2*rate ? 1.f : 0.f);
            REQUIRE(amount>=0 && amount<=1);
            peak=std::max(peak,amount);
            if (i>rate*19/10) REQUIRE(amount<.18f);
        }
        REQUIRE(peak>.9f && group.effort<.001f);
    }
    auto checkVariant=[&](unsigned flag,Values v,bool changed,unsigned physics=0,
                          Model base=Model::candidate()) {
        auto trial=base;
        trial.contacts|=flag;
        trial.physics|=physics;
        positive.prepare(48000,base);
        negative.prepare(48000,trial);
        double difference=0;
        for (int i=0;i<48000;++i) {
            float x=.19f*std::cos(.031f*i)+.11f*std::cos(.062f*i);
            difference+=std::abs(positive.process(x,v)-negative.process(x,v));
        }
        REQUIRE(changed ? difference>1 : difference==0);
    };
    checkVariant(Model::Surge,{0,0,0,1},false);
    checkVariant(Model::Surge,{0,0,0,1,1},true);
    checkVariant(Model::Surge,{.3f,.4f,.5f},false);
    checkVariant(Model::Warm,{0,1},true);
    checkVariant(Model::Warm,{.3f,0,.4f,.5f,1},false);
    checkVariant(Model::Balance,{0,1},true);
    checkVariant(Model::Balance,{.3f,0,.4f,.5f,1},false);
    checkVariant(0,{1},true,Model::Feedback);
    checkVariant(0,{1},true,Model::PulseBody);
    checkVariant(0,{0,1,.6f,.7f},false,Model::PulseBody);
    checkVariant(0,{0,1,.6f,.7f},false,Model::Feedback);
    checkVariant(0,{0,1},true,Model::Cluster);
    checkVariant(0,{1,0,.6f,.7f},false,Model::Cluster|Model::Static);
    checkVariant(0,{0,0,1},true,Model::Doublet);
    checkVariant(0,{1,1,0,.7f},false,Model::Doublet);
    checkVariant(0,{0,0,0,1},true,Model::Split|Model::AlignRattle);
    checkVariant(0,{1,1,1},false,Model::Split|Model::AlignRattle);
    checkVariant(0,{0,1},true,Model::FollowRoll,Model::pulseBody());
    checkVariant(0,{1,0,1,1},false,Model::FollowRoll,Model::pulseBody());
    checkVariant(0,{0,0,1},true,Model::PairedCatch,Model::pulseBody());
    checkVariant(0,{1,1,0,1},false,Model::PairedCatch,Model::pulseBody());
    checkVariant(0,{0,0,0,1},true,Model::ValveRattle,Model::pulseBody());
    checkVariant(0,{0,0,0,1,1},true,Model::ValveRattle,Model::pulseBody());
    checkVariant(0,{1,1,1},false,Model::ValveRattle,Model::pulseBody());
    checkVariant(0,{1},true,Model::EaseHold,Model::pulseBody());
    checkVariant(0,{.5f,1,1,1},false,Model::EaseHold,Model::pulseBody());
    checkVariant(0,{0,0,0,1},true,Model::Rebound,Model::preferred());
    checkVariant(0,{0,0,0,1,1},true,Model::Rebound,Model::preferred());
    checkVariant(0,{1,1,1},false,Model::Rebound,Model::preferred());
    // Pressure must build before the rebound. A shorter obstruction
    // stores less energy and both paths must settle in silence.
    for (int rate : {8000,22050,24000,36000}) {
        Source::RattleGroup shortHit, longHit;
        float shortMax=0, longMax=0;
        for (int i=0;i<rate/4;++i) {
            float a=shortHit.release(1.f/rate,i<rate/250 ? 1.f : 0.f);
            float b=longHit.release(1.f/rate,i<rate/50 ? 1.f : 0.f);
            if (i<rate/50) REQUIRE(b==0);
            shortMax=std::max(shortMax,a);
            longMax=std::max(longMax,b);
            if (i>rate/5) REQUIRE(a<1.e-5f && b<1.e-5f);
        }
        REQUIRE(shortMax>.05f && longMax>2*shortMax && longMax<1);
    }
    // On a stable vowel the first flutter separates into slower contacts.
    // Count wraps independently of the dry pitch and compare equal spans.
    for (int rate : {44100,48000,96000}) {
        for (float character : {0.f,1.f}) {
            positive.prepare(rate,Model::rebound());
            Values v{0,0,0,1,character};
            int early=0, late=0;
            float previous=0;
            for (int i=0;i<rate*2;++i) {
                float phase=6.2831853f*235*i/rate;
                float x=.22f*std::cos(phase)+.13f*std::cos(3*phase)+.07f*std::cos(9*phase);
                positive.process(x,v);
                float pulse=positive.meters().history().pulse;
                if (pulse<previous-.5f) {
                    if (i>=rate/10 && i<rate/2) ++early;
                    if (i>=rate && i<rate+rate*2/5) ++late;
                }
                previous=pulse;
            }
            REQUIRE(late>=4 && late<early);
            for (int i=0;i<rate/8;++i) {
                float y=positive.process(0,v);
                if (i>rate/40) REQUIRE(std::abs(y)<1.e-6f);
            }
        }
    }
    // The three solo choices from the listening test must remain exact.
    for (auto v : {Values{1},Values{0,1},Values{0,0,1}}) {
        positive.prepare(48000,Model::rebound());
        negative.prepare(48000,v[Growl] ? Model::articulation() : Model::pulseBody());
        for (int i=0;i<48000;++i) {
            float x=.19f*std::cos(.031f*i)+.11f*std::cos(.062f*i);
            REQUIRE(positive.process(x,v)==negative.process(x,v));
        }
    }
    // On a single pitched input, the Creaking difference should contain
    // the same carrier. Measure only its short onset, before the dry hold.
    double bassEnergy=0;
    for (int pitch : {120,240,420}) {
        positive.prepare(48000,Model::phonation());
        double re=0, im=0, energy=0, roughness=0, last=0;
        constexpr int count=7200;
        for (int i=0;i<count;++i) {
            double phase=6.283185307179586*pitch*i/48000;
            float wet=positive.process(.24f*float(std::cos(phase)),Values{0,0,1});
            double delta=wet-positive.drySample();
            re+=delta*std::cos(phase);
            im+=delta*std::sin(phase);
            energy+=delta*delta;
            roughness+=(delta-last)*(delta-last);
            last=delta;
        }
        REQUIRE(energy>.01);
        REQUIRE(2*(re*re+im*im)>.12*count*energy);
        REQUIRE(roughness<.02*energy);
        // The wet high-pass should cut at least 3 dB more at 120 than
        // at 420 Hz for the same input level and contact duration.
        if (pitch==120) bassEnergy=energy;
        if (pitch==420) REQUIRE(energy>2*bassEnergy);
    }
    // Cut through an active onset. Neither silence nor a quiet noise floor
    // should replay the preceding cycle while the pitch tracker releases.
    for (int rate : {44100,48000,96000}) {
        for (auto model : {Model::phonation(),Model::articulation()})
        for (float floor : {0.f, .0002f}) {
            positive.prepare(rate,model);
            const int stop=rate*78/1000;
            unsigned seed=42;
            float peak=0;
            for (int i=0;i<stop+rate/20;++i) {
                seed=1664525u*seed+1013904223u;
                float x=i<stop ? .24f*std::cos(6.2831853f*240*i/rate)
                               : floor*(float(seed>>8)/8388608.f-1);
                float wet=positive.process(x,Values{0,0,1});
                float added=std::abs(wet-positive.drySample());
                if (i<stop+positive.latencySamples()) peak=std::max(peak,added);
                else REQUIRE(added==0);
            }
            REQUIRE(peak>.01f);
        }
    }
    // At most one deep catch in a group of openings. Count strong dips
    // over a second at fixed effort, then check recovery without voicing.
    for (int pitch : {120,240,420}) {
        Source::Openings openings;
        int catches=0;
        float depth=0;
        for (int i=0;i<2*pitch*32;++i) {
            float phase=(i%32)/32.f;
            depth=openings.next(phase,float(pitch),.7f,i<pitch*32 ? 1.f : 0.f);
            REQUIRE(depth>=0 && depth<=1);
            if (i%32==16 && depth>.9f) ++catches;
        }
        REQUIRE(catches>=39 && catches<=61);
        REQUIRE(depth<1.e-6f);
    }
    Source::BackPressure resistance;
    REQUIRE(resistance.update(.1f,1,3,1,1)==0);
    float load=resistance.update(.5f,0,0,1,1);
    REQUIRE(load>.35f && load<.36f);
    REQUIRE(resistance.update(.9f,0,0,1,1)==load);
    resistance.update(.1f,1,3,1,0);
    REQUIRE(resistance.update(.5f,0,0,1,0)<load*.3f);
    for (int rate : {12000,24000,48000}) {
        Source::RattleGroup g;
        float excursion=0;
        for (int i=0;i<rate;++i) {
            float slip=g.split(1.f/rate,i<rate/3 ? 1.f : 0.f,5.f,0.f);
            excursion=std::max(excursion,slip);
            REQUIRE(std::abs(slip)<.5f);
        }
        REQUIRE(excursion>.34f && std::abs(g.slip)<.001f);
    }
    Model model=Model::candidate();
    model.shift=.06f;
    model.tilt=true;
    positive.prepare(48000,model);
    negative.prepare(48000,model);
    double error=0, signal=0;
    int voiced=0;
    for (int i=0;i<48000;++i) {
        float t=i/48000.f;
        float phase=6.2831853f*t*(141+62*t);
        float x=.2f*std::cos(phase)+.1f*std::cos(2*phase)+.05f*std::cos(3*phase);
        auto v=i<30000 ? full : off;
        float wet=positive.process(x,v);
        REQUIRE(std::isfinite(wet) && std::isfinite(negative.process(-x,v)));
        auto a=positive.trace(), b=negative.trace();
        REQUIRE(a[2]==b[2] && a[12]==-b[12]);
        if (a[1]>.8f && a[12]!=0) ++voiced;
        error+=a[10]*a[10];
        signal+=a[11]*a[11];
        if (i>42000) REQUIRE(wet==positive.drySample());
    }
    REQUIRE(voiced>20000);
    REQUIRE(error<signal*1.e-6);
    for (int gap : {54,56,179,181}) {
        dsp.prepare(48000);
        for (int i=0;i<9600;++i) dsp.process(.3f*std::sin(.023f*i),full);
        for (int i=0;i<48*gap;++i) {
            float wet=dsp.process(0,full);
            // The gate and synthesis filters decay until the 180 ms reset.
            if (i>2400) REQUIRE(std::abs(wet)<1.e-12f);
            if (i>=8640) REQUIRE(wet==0);
        }
        WhiskyAndCigarsDSP fresh;
        fresh.prepare(48000);
        for (int i=0;i<9600;++i) {
            float x=.3f*std::sin(.023f*i);
            float wet=dsp.process(x,full);
            REQUIRE(std::isfinite(wet));
            if (gap>180) REQUIRE(wet==fresh.process(x,full));
        }
    }
}
