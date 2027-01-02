#ifdef _WIN32
#define NOMINMAX
#include <windows.h>
#include <avrt.h>
#pragma comment(lib,"avrt.lib")
#endif
#include "WhiskyAndCigarsDSP.h"
#include "dsp/ScopedFlush.h"
#include <cstring>
#include <limits>
#include "Presets.h"
#include "StateReader.h"
#include <iostream>
#include <chrono>
#include <cstdlib>
#include <new>
#include <thread>

static size_t allocations = 0;
void* operator new(std::size_t n) {
    ++allocations;
    if (void* p=std::malloc(n?n:1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p,std::size_t) noexcept { std::free(p); }
void* operator new[](std::size_t n) { return ::operator new(n); }
void operator delete[](void* p) noexcept { ::operator delete(p); }
void operator delete[](void* p,std::size_t) noexcept { ::operator delete(p); }

static void require(bool test) { if (!test) throw std::runtime_error("DSP regression"); }
using namespace whisky_and_cigars;
static void checkTract() {
    // Two known vowel envelopes at the internal rate. Move the first
    // two poles in opposite directions and keep the upper one fixed.
    for (float rate : {8000.f,11025.f,12000.f,16000.f}) {
        VocalTract tract;
        tract.prepare(rate);
        auto vowel = [&](float f1,float f2) {
            std::array<double,15> a{1};
            for (float f : {f1,f2,3000.f}) {
                double c=1.92*std::cos(6.28318530718*f/rate);
                for (int i=14;i>0;--i)
                    a[i]+=(i>1 ? .96*.96*a[i-2] : 0)-c*a[i-1];
            }
            tract.analyse(a);
            for (int i=0;i<rate/8;++i) tract.advance();
        };
        vowel(300,2300);
        float open=tract.open,front=tract.front;
        vowel(750,1250);
        require(tract.open>open+.3f && tract.front<front-.3f);
        require(tract.rebound(1,1)>0);
        float tail=0;
        for (int i=0;i<rate/40;++i) tail=tract.rebound(0,0);
        require(std::abs(tail)<1.e-6f);
        tract.rebound(1,1);
        tract.reset();
        require(tract.open==.5f && tract.front==.5f && tract.rebound(0,0)==0);
    }
}

static void checkFlush() {
#if defined(_M_X64) && !defined(_M_ARM64EC)
    WhiskyAndCigarsDSP dsp;
    dsp.prepare(48000);
    const unsigned initial=_mm_getcsr();
    const unsigned clean=(initial | _MM_MASK_UNDERFLOW) & ~(_MM_FLUSH_ZERO_ON | 0x40u);
    const float tiny=std::numeric_limits<float>::denorm_min();
    for (unsigned flags : {clean,clean | unsigned(_MM_FLUSH_ZERO_ON)}) {
        _mm_setcsr(flags);
        { ScopedFlush legacy(false); require(_mm_getcsr()==flags); }
        {
            ScopedFlush active(true);
            require(_mm_getcsr()==(flags | _MM_FLUSH_ZERO_ON));
            { ScopedFlush nested(true); require(_mm_getcsr()==(flags | _MM_FLUSH_ZERO_ON)); }
        }
        require(_mm_getcsr()==flags);
    }
    _mm_setcsr(clean);
    float result=0;
    {
        ScopedFlush active(true);
        for (int i=0;i<=dsp.latencySamples();++i)
            result=dsp.process(i==0?tiny:0.f,Values{});
    }
    require(_mm_getcsr()==clean && std::memcmp(&tiny,&result,sizeof(float))==0);
    _mm_setcsr(initial);
#endif
}
static void checkPitchSums() {
    // Include short ranges, unaligned rows and every possible SIMD tail.
    constexpr int rows=96, stride=3, low=15;
    std::array<float,1024> history{};
    std::array<float,384> cross{},energy{};
    for (size_t j=0;j<history.size();++j)
        history[j]=.53f*std::sin(.051f*j)+.2f*std::cos(.713f*j);
    for (int width=1;width<=368;++width) {
        const int high=low+width-1;
        cross.fill(-1.f); energy.fill(-1.f);
        pitchSums(history.data(),rows,stride,low,high,cross.data(),energy.data());
        require(cross[low-1]==-1 && energy[low-1]==-1 && cross[high+1]==-1 && energy[high+1]==-1);
        for (int lag=low;lag<=high;++lag) {
            float xy=0,yy=0;
            for (int j=0;j<rows;++j) {
                const float y=history[j*stride+lag];
                xy+=history[j*stride]*y;
                yy+=y*y;
            }
#if defined(_M_X64) && !defined(_M_ARM64EC)
            require(cross[lag]==xy && energy[lag]==yy);
#else
            // Some compilers fuse multiply-add in only one of these loops.
            require(std::abs(cross[lag]-xy)<.00002f && std::abs(energy[lag]-yy)<.00002f);
#endif
        }
    }
}
static int benchmark(bool realtime) {
    using Clock=std::chrono::steady_clock;
    const int blocks=(realtime?600:10)*750;
    std::vector<double> times(blocks);
    float input[4800], peak=0;
    for (int i=0;i<4800;++i)
        input[i]=.15f*std::sin(.001308997f*19*i)+.1f*std::sin(.001308997f*95*i);
    WhiskyAndCigarsDSP dsp;
    dsp.prepare(48000);
#ifdef _WIN32
    // Thread cycles exclude time spent off CPU. Compare long callbacks
    // with the normal distribution, never convert cycles to wall time.
    std::vector<ULONG64> cycles(blocks);
    HANDLE thread=GetCurrentThread();
    DWORD task=0;
    HANDLE mmcss=realtime?AvSetMmThreadCharacteristicsW(L"Pro Audio",&task):nullptr;
    HANDLE timer=realtime?CreateWaitableTimerExW(nullptr,nullptr,2,TIMER_ALL_ACCESS):nullptr;
#endif
    auto start=Clock::now();
    unsigned overruns=0,late=0;
    for (int j=0;j<blocks;++j) {
        auto due=start+std::chrono::nanoseconds((j+1LL)*1000000000/750);
        const float amount=float(j%100)/100;
        Values v{amount,1-amount,amount,.9f,float((j/41)%2),.75f};
        const auto before=allocations;
#ifdef _WIN32
        ULONG64 first=0, last=0;
        if (realtime) require(QueryThreadCycleTime(thread,&first)!=0);
#endif
        auto t=Clock::now();
        for (int i=0;i<64;++i) {
            float y=dsp.process(input[(j*64+i)%4800],v);
            require(std::isfinite(y));
            peak=std::max(peak,std::abs(y));
        }
        auto end=Clock::now();
#ifdef _WIN32
        if (realtime) {
            require(QueryThreadCycleTime(thread,&last)!=0);
            cycles[j]=last-first;
        }
#endif
        require(before==allocations);
        times[j]=std::chrono::duration<double,std::micro>(end-t).count();
        overruns+=times[j]>1.e6/750;
        late+=end>due;
        if (realtime && due>end) {
#ifdef _WIN32
            if (timer) {
                LARGE_INTEGER delta;
                delta.QuadPart=-std::max<long long>(1,
                    std::chrono::duration_cast<std::chrono::nanoseconds>(due-end).count()/100);
                if (SetWaitableTimer(timer,&delta,0,nullptr,nullptr,FALSE))
                    WaitForSingleObject(timer,20);
            } else
#endif
                std::this_thread::sleep_until(due);
        }
    }
#ifdef _WIN32
    if (mmcss) AvRevertMmThreadCharacteristics(mmcss);
    if (timer) CloseHandle(timer);
    if (realtime) {
        auto sorted=cycles;
        std::sort(sorted.begin(),sorted.end());
        auto tail=sorted[blocks*999/1000];
        unsigned typical=0;
        for (int i=0;i<blocks;++i)
            if (times[i]>1.e6/750 && cycles[i]<=tail) ++typical;
        std::cout << "cycles_p50=" << sorted[blocks/2] << " cycles_p999=" << tail
                  << " overrun_cycles_le_p999=" << typical << " ";
    }
    std::cout << "mmcss=" << (mmcss!=nullptr) << " high_res=" << (timer!=nullptr) << " ";
#endif
    std::sort(times.begin(),times.end());
    std::cout << "blocks=" << blocks << " allocations=0 peak=" << peak
              << " us p50=" << times[blocks/2] << " p99=" << times[blocks*99/100]
              << " p999=" << times[blocks*999/1000] << " max=" << times.back()
              << " DSP_overruns=" << overruns << " schedule_late=" << late << '\n';
    return realtime && overruns ? 1 : 0;
}
int main(int argc,char** argv) {
    if (argc>1) return benchmark(std::string(argv[1])=="--paced");
    checkPitchSums();
    checkTract();
    checkFlush();
    const auto bank=factory();
    require(bank.size()==26);
    for (unsigned i=0;i<Count;++i) require(bank.front().values[i]==parameters[i].initial);
    for (const auto& p:bank) {
        require(!p.name.empty());
        for (const auto& other:bank)
            if (&other!=&p) require(p.name!=other.name && p.values!=other.values);
        for (unsigned i=0;i<Count;++i) require(limit(i,p.values[i])==p.values[i]);
        require(p.values[Rattle]>0 || p.values[Character]==0);
        require(p.values[Rasp]>0 || p.values[Growl]>0 || p.values[Auto]==0);
        std::stringstream s;
        writePreset(s,p.values);
        require(s.str().find("Whisky and Cigars 1\n")==0);
        for (auto header:{"Rasp 1\r\n","Throat Riot 1\r\n"}) {
            std::istringstream previous(header+s.str().substr(s.str().find('\n')+1));
            Values recalled{};
            require(readPreset(previous,recalled));
            for (unsigned i=0;i<Count;++i) require(std::abs(recalled[i]-p.values[i])<.0001f);
        }
        s<<"unknown 400\n";
        Values w;
        require(readPreset(s,w));
        for (int i=0;i<Count;++i) require(std::abs(w[i]-p.values[i])<.0001f);
    }
    std::ostringstream preset;
    writePreset(preset,Values{25,44});
    std::string windows;
    for (char c:preset.str()) {
        if (c=='\n') windows+='\r';
        windows+=c;
    }
    std::istringstream input(windows+"\r\n");
    Values loaded{};
    require(readPreset(input,loaded) && loaded[0]==25 && loaded[1]==44);
    windows.insert(windows.find("0.25")+4,"junk");
    std::istringstream invalid(windows);
    require(!readPreset(invalid,loaded) && loaded[0]==25);
    for (int rate : {44100,48000,96000}) {
        CreakAccent contact;
        const float dt=1.f/rate;
        for (int i=0;i<rate;++i) {
            float t=i*dt;
            float accent=contact.next(dt,t>.55f && t<.61f ? 0.f : 1.f,true);
            require(accent>=0 && accent<=1);
            if ((t>.015f && t<.040f) || (t>.63f && t<.65f)) require(accent>.99f);
            if ((t>.114f && t<.61f) || t>.725f) require(accent==0);
        }
        WhiskyAndCigarsDSP dsp;
        dsp.prepare(rate);
        Values off{0,0,0,0,1,1}, all{1,1,1,1,1,1};
        for (int i=0;i<rate/2;++i)
            require(dsp.process(i==0?.5f:0.f,off)==(i==dsp.latencySamples()?.5f:0.f));
        std::vector<float> output(rate);
        const auto count=allocations;
        for (int r=0;r<2;++r) {
            dsp.reset();
            for (int i=0;i<rate;++i) {
                float x=.25f*std::sin(1131.f*i/rate);
                float y=dsp.process(x,i<rate/2?all:off);
                require(std::isfinite(y));
                if (r) require(output[i]==y);
                output[i]=y;
                if (i>rate*3/4) require(y==.25f*std::sin(1131.f*(i-dsp.latencySamples())/rate));
            }
        }
        require(count==allocations);
        dsp.reset();
        for (int i=0;i<rate;++i) require(dsp.process(i==1?NAN:i==2?INFINITY:0.f,all)==0);
    }
    return benchmark(false);
}
