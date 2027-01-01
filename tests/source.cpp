// Exercise the experimental path in normal CI builds too.
#include "ThroatRiotDSP.h"
#include <cstdlib>
#include <iostream>

using namespace throat_riot;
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

    ThroatRiotDSP dsp;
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
    auto checkVariant=[&](unsigned flag,Values v,bool changed) {
        auto trial=Model::candidate();
        trial.contacts|=flag;
        positive.prepare(48000,Model::candidate());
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
        ThroatRiotDSP fresh;
        fresh.prepare(48000);
        for (int i=0;i<9600;++i) {
            float x=.3f*std::sin(.023f*i);
            float wet=dsp.process(x,full);
            REQUIRE(std::isfinite(wet));
            if (gap>180) REQUIRE(wet==fresh.process(x,full));
        }
    }
}
