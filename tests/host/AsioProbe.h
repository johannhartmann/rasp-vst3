#pragma once
#include <portaudio.h>
#include <pa_asio.h>
#include <atomic>

// Test only. The optional PortAudio DLL is loaded by absolute path in this
// process. Neither the DLL nor an ASIO client is linked to the VST3.
namespace probe {
using Clock = std::chrono::steady_clock;
struct PortAudio {
    HMODULE library{};
    PaStream* stream{};
    bool initialized=false;
    template<class P> P symbol(const char* name) {
        auto proc=GetProcAddress(library,name);
        check(proc!=nullptr,name);
        return reinterpret_cast<P>(proc);
    }
    #define PA_PROC(fn) decltype(&fn) fn{}
    PA_PROC(Pa_Initialize);
    PA_PROC(Pa_Terminate);
    PA_PROC(Pa_GetErrorText);
    PA_PROC(Pa_GetDeviceCount);
    PA_PROC(Pa_GetDeviceInfo);
    PA_PROC(Pa_GetHostApiInfo);
    PA_PROC(Pa_OpenStream);
    PA_PROC(Pa_GetStreamInfo);
    PA_PROC(Pa_StartStream);
    PA_PROC(Pa_IsStreamActive);
    PA_PROC(Pa_StopStream);
    PA_PROC(Pa_CloseStream);
    PA_PROC(PaAsio_GetAvailableBufferSizes);
    #undef PA_PROC
    void verify(PaError result) {
        if (result<0) throw std::runtime_error(Pa_GetErrorText(result));
    }
    void initialize() {
        const auto* path=_wgetenv(L"WHISKY_AND_CIGARS_PA_DLL");
        check(path && fs::path(path).is_absolute(),"WHISKY_AND_CIGARS_PA_DLL must be an absolute path");
        library=LoadLibraryExW(path,nullptr,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);
        check(library,"load PortAudio");
        #define PA_LOAD(fn) fn=symbol<decltype(fn)>(#fn)
        PA_LOAD(Pa_Initialize);
        PA_LOAD(Pa_Terminate);
        PA_LOAD(Pa_GetErrorText);
        PA_LOAD(Pa_GetDeviceCount);
        PA_LOAD(Pa_GetDeviceInfo);
        PA_LOAD(Pa_GetHostApiInfo);
        PA_LOAD(Pa_OpenStream);
        PA_LOAD(Pa_GetStreamInfo);
        PA_LOAD(Pa_StartStream);
        PA_LOAD(Pa_IsStreamActive);
        PA_LOAD(Pa_StopStream);
        PA_LOAD(Pa_CloseStream);
        PA_LOAD(PaAsio_GetAvailableBufferSizes);
        #undef PA_LOAD
        verify(Pa_Initialize());
        initialized=true;
    }
    ~PortAudio() {
        if (stream) Pa_CloseStream(stream);
        if (initialized) Pa_Terminate();
        if (library) FreeLibrary(library);
    }
};

struct Run {
    struct Record {
        double interval, process, callback;
        unsigned long flags;
        ULONG64 cycles;
        DWORD cpuBefore,cpuAfter;
    };
    IAudioProcessor* const plugin;
    const std::vector<float>& input;
    std::vector<Record> observations;
    std::vector<float> x,y;
    float *a,*b;
    ParameterChanges changes{8}, returned{8};
    AudioBusBuffers in{},out{};
    ProcessData data;
    size_t cursor=0, pos=0;
    Clock::time_point previous{};
    std::atomic<int> result{0};
    float peak=0;
    Run(IAudioProcessor* audio,const std::vector<float>& samples,int frames,int seconds)
      : plugin(audio),input(samples),observations((48000LL*seconds+frames-1)/frames),
        x(frames),y(frames),a(x.data()),b(y.data()) {
        in.channelBuffers32=&a;
        out.channelBuffers32=&b;
        in.numChannels=out.numChannels=1;
        data.inputs=&in;
        data.outputs=&out;
        data.numInputs=data.numOutputs=1;
        data.numSamples=frames;
        data.processMode=kRealtime;
        data.symbolicSampleSize=kSample32;
        data.inputParameterChanges=&changes;
        data.outputParameterChanges=&returned;
        check(automate(),"init queues");
    }
    bool automate() { return automationRide(changes,returned,pos); }
    int finish(int code) {
        result.store(code,std::memory_order_release);
        return code>0 ? paComplete : paAbort;
    }
    // Negative control. Exercise a comparable time window on the same ASIO
    // thread with a fixed amount of arithmetic, no clock polling or plug-in.
    // Use the same input and build the same VST parameter queues in both runs.
    void control() noexcept {
        float state=.25f;
        for (size_t i=0;i<x.size();++i) {
            const float step=.0001f*x[i];
            for (int k=0;k<192;++k) state=.9999f*state+step;
            y[i]=state;
        }
    }
    static int process(const void*,void* output,unsigned long frames,
                       const PaStreamCallbackTimeInfo*,PaStreamCallbackFlags flags,void* context) noexcept {
        const auto start=Clock::now();
        auto& self=*static_cast<Run*>(context);
        // No input stream. Never send vocal samples or test signals to the speakers.
        std::fill_n(static_cast<float*>(output),2*frames,0.f);
        if (frames!=self.x.size()) return self.finish(-int(frames));
        if (self.pos>=self.observations.size()) return paComplete;
        for (auto& sample:self.x) {
            sample=self.input[self.cursor++];
            if (self.cursor==self.input.size()) self.cursor=0;
        }
        self.in.silenceFlags=self.out.silenceFlags=0;
        if (!self.automate()) return self.finish(-100001);
        // Keep the process timer strictly inside both thread-cycle queries.
        // The ASIO driver owns this thread, not the thread opening the stream.
        const auto thread=GetCurrentThread();
        const auto cpuBefore=GetCurrentProcessorNumber();
        ULONG64 before{},after{};
        if (!QueryThreadCycleTime(thread,&before)) return self.finish(-100004);
        const auto t=Clock::now();
        if (self.plugin) {
            if (self.plugin->process(self.data)!=kResultOk) return self.finish(-100002);
        } else self.control();
        const auto end=Clock::now();
        if (!QueryThreadCycleTime(thread,&after) || after<before) return self.finish(-100005);
        const auto cpuAfter=GetCurrentProcessorNumber();
        for (float sample:self.y) {
            if (!std::isfinite(sample)) return self.finish(-100003);
            self.peak=std::max(self.peak,std::abs(sample));
        }
        using Micros=std::chrono::duration<double,std::micro>;
        auto& r=self.observations[self.pos];
        r.interval=self.pos ? Micros(start-self.previous).count() : 0.;
        self.previous=start;
        r.process=Micros(end-t).count();
        r.flags=flags;
        r.cycles=after-before;
        r.cpuBefore=cpuBefore;
        r.cpuAfter=cpuAfter;
        r.callback=Micros(Clock::now()-start).count();
        return ++self.pos==self.observations.size() ? self.finish(1) : paContinue;
    }
    void report(const std::string& path) {
        std::ofstream csv(path+".csv");
        csv << "block,interval_us," << (plugin?"process_us":"control_us")
            << ",callback_us,status,thread_cycles,cpu_before,cpu_after\n"
            << std::fixed << std::setprecision(3);
        std::vector<double> times;
        double duration=0, maxInterval=0;
        int xruns=0, over=0, callbackOver=0, longGaps=0;
        double deadline=1.e6*x.size()/48000;
        for (const auto& r:observations) {
            csv << times.size() << ',' << r.interval << ',' << r.process << ',' << r.callback << ','
                << r.flags << ',' << r.cycles << ',' << r.cpuBefore << ',' << r.cpuAfter << '\n';
            xruns+=bool(r.flags&(paOutputUnderflow|paOutputOverflow));
            over+=r.process>deadline;
            callbackOver+=r.callback>deadline;
            longGaps+=r.interval>2*deadline;
            duration+=r.interval;
            maxInterval=std::max(maxInterval,r.interval);
            times.push_back(r.process);
        }
        check(csv.flush().good(),"write ASIO CSV");
        std::sort(times.begin(),times.end());
        auto n=times.size();
        std::cout << "work=" << (plugin?"vst3":"control") << " blocks=" << n
                  << " elapsed_s=" << duration/1.e6 << " frames=" << x.size()
                  << " p50_us=" << times[n/2] << " p99_us=" << times[n*99/100]
                  << " p999_us=" << times[n*999/1000] << " max_us=" << times.back()
                  << " peak=" << peak << (plugin?" process_overruns=":" control_overruns=")
                  << over << " callback_overruns=" << callbackOver
                  << " xruns_reported=" << xruns << " max_gap_us=" << maxInterval
                  << " gaps_over_2_blocks=" << longGaps << std::endl;
        check(peak>0 && std::abs(duration-(n-1)*deadline)<n*deadline*.02,"check signal and driver timing");
        check(!xruns && !over && !callbackOver,"ASIO deadline or xrun");
    }
};
}

static void asioProbe(IAudioProcessor* audio,const std::vector<float>& input,
                      const std::string& report,int seconds,int frames) {
    check(seconds>0 && seconds<=3600 && frames>=32 && !input.empty(),"probe limits");
    const char* name=std::getenv("WHISKY_AND_CIGARS_ASIO_DRIVER");
    check(name,"set WHISKY_AND_CIGARS_ASIO_DRIVER to an exact output device name");
    // Diagnostic for a single-group Windows machine. Only this short-lived
    // test host changes its mask, before the driver creates its threads.
    const auto process=GetCurrentProcess();
    DWORD_PTR mask{},systemMask{};
    check(GetProcessAffinityMask(process,&mask,&systemMask) && mask,"read ASIO host affinity");
    const auto original=mask;
    if (const char* skip=std::getenv("WHISKY_AND_CIGARS_TEST_EXCLUDE_CPU0")) {
        check(std::string(skip)=="1","WHISKY_AND_CIGARS_TEST_EXCLUDE_CPU0 must be 1 or unset");
        const auto restricted=mask & ~DWORD_PTR(1);
        check(restricted && restricted!=mask,"requires CPU 0 and another available processor");
        check(SetProcessAffinityMask(process,restricted) &&
              GetProcessAffinityMask(process,&mask,&systemMask) && mask==restricted,
              "apply ASIO host affinity");
    }
    std::cout << "host_affinity_before=0x" << std::hex << original
              << " host_affinity_test=0x" << mask << std::dec << std::endl;
    probe::Run run(audio,input,frames,seconds);
    probe::PortAudio pa;
    pa.initialize();
    PaDeviceIndex device=paNoDevice;
    const int count=pa.Pa_GetDeviceCount();
    pa.verify(count);
    for (int i=0;i<count;++i) {
        auto info=pa.Pa_GetDeviceInfo(i);
        if (info && info->maxOutputChannels>=2 && pa.Pa_GetHostApiInfo(info->hostApi)->type==paASIO
                && std::string(info->name)==name) device=i;
    }
    check(device!=paNoDevice,"ASIO stereo device unavailable");
    long lo,hi,preferred,granularity;
    pa.verify(pa.PaAsio_GetAvailableBufferSizes(device,&lo,&hi,&preferred,&granularity));
    std::cout << name << " minimum=" << lo << " maximum=" << hi << " preferred=" << preferred
              << " granularity=" << granularity << std::endl;
    check(frames>=lo && frames<=hi,"unsupported driver block size");
    PaStreamParameters output{device,2,paFloat32,frames/48000.,nullptr};
    // Unspecified callback size prevents PortAudio from chopping a large driver
    // buffer into smaller chunks. Reject a mismatch on the very first callback.
    pa.verify(pa.Pa_OpenStream(&pa.stream,nullptr,&output,48000,paFramesPerBufferUnspecified,
                              paClipOff|paDitherOff,probe::Run::process,&run));
    auto info=pa.Pa_GetStreamInfo(pa.stream);
    check(info && info->sampleRate==48000,"ASIO rate");
    std::cout << "rate=" << info->sampleRate << " output_latency_ms=" << info->outputLatency*1000 << std::endl;
    if (audio) audio->setProcessing(true);
    pa.verify(pa.Pa_StartStream(pa.stream));
    auto limit=probe::Clock::now()+std::chrono::seconds(seconds+20);
    while (!run.result.load(std::memory_order_acquire) && probe::Clock::now()<limit
            && pa.Pa_IsStreamActive(pa.stream)>0) Sleep(50);
    auto stopped=pa.Pa_StopStream(pa.stream);
    if (audio) audio->setProcessing(false);
    const auto status=run.result.load(std::memory_order_acquire);
    if (status<0 && status>-100000) std::cerr << "actual callback frames=" << -status << std::endl;
    check(status==1,"ASIO callback stopped early");
    if (stopped!=paStreamIsStopped) pa.verify(stopped);
    run.report(report);
}

// Reproduce any suspicious callback with the same input history and controller
// sequence from block zero. Do not initialize a device or simulate its timing.
static void replayProbe(IAudioProcessor& audio,const std::vector<float>& input,
                        const std::string& report,int seconds,int frames) {
    check(seconds>0 && seconds<=3600 && frames>=32 && !input.empty(),"replay limits");
    probe::Run run(&audio,input,frames,seconds);
    std::vector<float> silence(2*frames);
    std::vector<ULONG64> cycles(run.observations.size());
    const auto thread=GetCurrentThread();
    audio.setProcessing(true);
    for (auto& sample:cycles) {
        ULONG64 before{},after{};
        check(QueryThreadCycleTime(thread,&before)!=0,"cycles before");
        auto code=probe::Run::process(nullptr,silence.data(),frames,nullptr,0,&run);
        check(QueryThreadCycleTime(thread,&after)!=0,"cycles after");
        check(code!=paAbort,"replay aborted");
        sample=after-before;
    }
    audio.setProcessing(false);
    check(run.result.load()==1 && run.peak>0,"invalid replay");
    std::ofstream out(report+".csv");
    out << "block,process_us,callback_us,callback_cycles,thread_cycles,cpu_before,cpu_after\n";
    for (size_t j=0;j<cycles.size();++j) {
        const auto& r=run.observations[j];
        out << j << ',' << r.process << ',' << r.callback << ',' << cycles[j] << ','
            << r.cycles << ',' << r.cpuBefore << ',' << r.cpuAfter << '\n';
    }
    check(out.flush().good(),"write replay");
    std::cout << "replayed blocks=" << run.pos << " peak=" << run.peak << std::endl;
}
