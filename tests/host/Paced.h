#pragma once
#include <avrt.h>
#include <chrono>
#include <cmath>
#include <array>
#pragma comment(lib, "avrt.lib")

// Include in the Windows SDK host after the VST declarations. No device I/O.
// Only audio->process is timed. Record missed wakeups separately and keep the
// raw intervals, including stalls, so scheduler noise cannot hide a slow block.
struct ProAudioThread {
    DWORD task = 0;
    HANDLE timer = CreateWaitableTimerExW(nullptr, nullptr,
        CREATE_WAITABLE_TIMER_HIGH_RESOLUTION, TIMER_ALL_ACCESS);
    HANDLE mmcss = AvSetMmThreadCharacteristicsW(L"Pro Audio", &task);
    ~ProAudioThread() {
        if (mmcss) AvRevertMmThreadCharacteristics(mmcss);
        if (timer) CloseHandle(timer);
    }
};
static void paced(IAudioProcessor& audio, const std::vector<float>& input,
                  const std::string& report, int seconds) {
    using namespace std::chrono;
    using Clock = steady_clock;
    constexpr int frames = 64, hz = 750;
    constexpr double deadline = 1.e6 / hz;
    check(seconds >= 1 && seconds <= 3600 && input.size() >= frames, "duration or input");
    struct Record { double startUs, elapsed; ULONG64 cycles; };
    std::vector<Record> observations(seconds * hz);
    std::vector<double> times(observations.size());
    std::vector<ULONG64> cycles(observations.size());
    std::array<float,frames> x{}, y{};
    auto a = x.data(), b = y.data();
    AudioBusBuffers in{}, out{};
    in.channelBuffers32 = &a;
    out.channelBuffers32 = &b;
    in.numChannels = out.numChannels = 1;
    ProcessData data;
    data.inputs = &in;
    data.outputs = &out;
    data.numInputs = data.numOutputs = 1;
    data.numSamples = frames;
    data.processMode = kRealtime;
    data.symbolicSampleSize = kSample32;
    ParameterChanges changes(8), returned(8);
    data.inputParameterChanges = &changes;
    data.outputParameterChanges = &returned;
    auto automate = [&](size_t j) {
        check(automationRide(changes,returned,j),"queue");
    };
    automate(0);
    float peak = 0;
    size_t cursor = 0;
    audio.setProcessing(true);
    {
        ProAudioThread rt;
        check(rt.timer && rt.mmcss, "high resolution timer or MMCSS unavailable");
        auto thread = GetCurrentThread();
        ULONG64 before{}, after{};
        check(QueryThreadCycleTime(thread, &before) != 0, "thread cycle counter");
        const auto start = Clock::now();
        for (size_t j = 0; j < observations.size(); ++j) {
            const auto nominal = start + nanoseconds(j * 1000000000LL / hz);
            const auto remaining = nominal - Clock::now();
            if (remaining > Clock::duration::zero()) {
                LARGE_INTEGER delta;
                delta.QuadPart = -std::max<long long>(1,duration_cast<nanoseconds>(remaining).count()/100);
                check(SetWaitableTimer(rt.timer,&delta,0,nullptr,nullptr,FALSE) &&
                      WaitForSingleObject(rt.timer,INFINITE)==WAIT_OBJECT_0,"wait");
            }
            for (float& sample : x) {
                sample = input[cursor++];
                if (cursor == input.size()) cursor = 0;
            }
            automate(j);
            in.silenceFlags = out.silenceFlags = 0;
            check(QueryThreadCycleTime(thread,&before) != 0,"cycles before");
            auto t = Clock::now();
            auto result = audio.process(data);
            auto end = Clock::now();
            check(QueryThreadCycleTime(thread,&after) != 0,"cycles after");
            check(result == kResultOk,"process");
            observations[j] = {duration<double,std::micro>(t-nominal).count(),
                               duration<double,std::micro>(end-t).count(),after-before};
            for (float value : y) {
                check(std::isfinite(value),"nonfinite audio");
                peak = std::max(peak,std::abs(value));
            }
        }
    }
    audio.setProcessing(false);
    check(peak>0, "silent output");
    std::ofstream csv(report + ".csv");
    csv << "block,start_offset_us,process_us,thread_cycles\n" << std::fixed << std::setprecision(3);
    int late=0, overruns=0, delayedStart=0;
    for (size_t j=0; j<observations.size(); ++j) {
        const auto& r = observations[j];
        times[j]=r.elapsed;
        cycles[j]=r.cycles;
        csv << j << ',' << r.startUs << ',' << r.elapsed << ',' << r.cycles << '\n';
        overruns += r.elapsed > deadline;
        delayedStart += r.startUs > deadline;
        late += r.startUs+r.elapsed > deadline;
    }
    check(csv.flush().good(),"CSV");
    std::sort(times.begin(),times.end());
    std::sort(cycles.begin(),cycles.end());
    const auto n=times.size();
    std::cout << "blocks=" << n << " peak=" << peak << " process_us p50=" << times[n/2]
              << " p99=" << times[n*99/100] << " p999=" << times[n*999/1000]
              << " max=" << times.back() << " cycles_p99=" << cycles[n*99/100]
              << " process_overruns=" << overruns << " start_late=" << delayedStart
              << " finish_late=" << late << std::endl;
    check(overruns==0, "process deadline missed");
    check(late==0, "callback schedule missed");
}
