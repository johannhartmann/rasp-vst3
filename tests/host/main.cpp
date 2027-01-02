#define NOMINMAX
#include "public.sdk/source/vst/hosting/hostclasses.h"
#include "public.sdk/source/vst/hosting/plugprovider.h"
#include "public.sdk/source/vst/hosting/parameterchanges.h"
#include "public.sdk/source/common/memorystream.h"
#include "pluginterfaces/vst/ivstaudioprocessor.h"
#include "pluginterfaces/vst/ivsteditcontroller.h"
#include <algorithm>
#include <array>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <stdexcept>
#ifdef _WIN32
#include <windows.h>
#include <psapi.h>
#pragma comment(lib,"psapi.lib")
#include "pluginterfaces/gui/iplugview.h"
#elif defined(__APPLE__)
#include <dlfcn.h>
#endif
#if defined(EXPECT_EC) && !defined(_M_ARM64EC)
#error Expected ARM64EC
#endif

using namespace Steinberg;
using namespace Steinberg::Vst;
namespace fs = std::filesystem;
static void check(bool valid, const char* message) {
    if (!valid) throw std::runtime_error(message);
}
static fs::path loaded(IComponent* instance) {
    const auto address = (*reinterpret_cast<void***>(instance))[0];
#ifdef _WIN32
    HMODULE handle{};
    wchar_t file[32768]{};
    check(GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS |
        GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, reinterpret_cast<LPCWSTR>(address), &handle)
        && GetModuleFileNameW(handle, file, 32768), "module path");
    return file;
#else
    Dl_info info{};
    check(dladdr(address, &info) != 0, "module path");
    return info.dli_fname;
#endif
}
static std::string ascii(const TChar* s) {
    std::string result;
    for (; *s; ++s) result += *s < 128 ? char(*s) : '?';
    return result;
}
struct Event { int frame; ParamID id; double normalized; };

#ifdef _WIN32
// Use the same six-parameter ride in timed and device callbacks.
static bool automationRide(ParameterChanges& changes, ParameterChanges& returned, size_t block) {
    changes.clearQueue();
    returned.clearQueue();
    const double v=double(block%101)/100;
    const double values[]{v,1-v,v,.9,double((block/41)%2),.75};
    for (ParamID id=1; id<=6; ++id) {
        int32 index{};
        auto q=changes.addParameterData(id,index);
        if (!q || q->addPoint(0,values[id-1],index)!=kResultOk) return false;
    }
    return true;
}
#include "Paced.h"
#ifdef WHISKY_AND_CIGARS_ASIO_PROBE
#include "AsioProbe.h"
#endif
#endif

using ModulePtr = VST3::Hosting::Module::Ptr;
static ModulePtr loadBundle(const char* path) {
    std::string error;
    auto module = VST3::Hosting::Module::create(fs::absolute(path).u8string(), error);
    if (!module) throw std::runtime_error(error);
    return module;
}

static void render(char** args, int seconds=0, ModulePtr module={}, bool retain=true) {
    if (!module) module = loadBundle(args[1]);
    const auto& factory = module->getFactory();
    auto classes = factory.classInfos();
    auto info = std::find_if(classes.begin(), classes.end(), [](const auto& c) {
        // Historical comparison builds use the previous display name.
        // Local comparison fixtures include both previous product names.
        return (c.name() == "Whisky and Cigars" || c.name() == "Throat Riot" ||
                c.name() == "Rasp") && c.category() == kVstAudioEffectClass;
    });
    check(info != classes.end(), "Whisky and Cigars missing");
    // When retained, this reference outlives the SDK provider's controller.
    // Keep SDK component-first release available in the lifetime test.
    IPtr<IComponent> retained;
    PlugProvider provider(factory, *info);
    check(provider.initialize(), "initialize");
    auto component = provider.getComponentPtr();
    if (retain) retained = component;
    auto ctrl = provider.getControllerPtr();
    FUnknownPtr<IAudioProcessor> audio(component);
    check(component && ctrl && audio, "interfaces");
    std::ofstream json(std::string(args[3]) + ".json");
    TUID cid{};
    bool separate = component->getControllerClassId(cid) == kResultOk;
    json << "{\"path\":" << std::quoted(loaded(component).generic_u8string())
         << ",\"version\":" << std::quoted(info->version())
         << ",\"class\":" << std::quoted(info->ID().toString())
         << ",\"controller\":" << std::quoted(separate ? VST3::UID(cid).toString() : "integrated")
         << ",\"parameters\":[";
    for (int i = 0; i < ctrl->getParameterCount(); ++i) {
        ParameterInfo p{};
        check(ctrl->getParameterInfo(i, p) == kResultOk, "parameter");
        json << (i ? "," : "") << "{\"id\":" << p.id << ",\"name\":" << std::quoted(ascii(p.title))
             << ",\"unit\":" << std::quoted(ascii(p.units)) << ",\"steps\":" << p.stepCount
             << ",\"default\":" << p.defaultNormalizedValue
             << ",\"min\":" << ctrl->normalizedParamToPlain(p.id, 0)
             << ",\"max\":" << ctrl->normalizedParamToPlain(p.id, 1) << "}";
    }
    // Negative block size requests real multi-point queues, without splitting
    // the process call or pre-setting the controller to its future value.
    const int rate = std::stoi(args[4]), requested = std::stoi(args[5]);
    const bool queued = requested < 0;
    check(requested>=-8192 && requested<=8192,"invalid block");
    const int block = std::abs(requested);
    check(block > 0 && block <= 8192 && rate >= 8000, "invalid setup");
    for (auto direction : {kInput, kOutput}) {
        BusInfo bus{};
        check(component->getBusCount(kAudio, direction) == 1 &&
              component->getBusInfo(kAudio, direction, 0, bus) == kResultOk &&
              bus.channelCount == 1, "mono layout");
        check(component->activateBus(kAudio, direction, 0, true) == kResultOk, "bus");
    }
    const bool offline=!seconds && std::getenv("WHISKY_AND_CIGARS_OFFLINE")!=nullptr;
    const bool mixed=!seconds && std::getenv("WHISKY_AND_CIGARS_MIXED_BLOCKS")!=nullptr;
    ProcessSetup setup{offline ? kOffline : kRealtime, kSample32, block, double(rate)};
    check(audio->setupProcessing(setup) == kResultOk, "setup");
    if (!seconds && std::string(args[7]) != "-") {
        std::ifstream file(args[7], std::ios::binary);
        std::vector<char> bytes{std::istreambuf_iterator<char>(file), {}};
        check(!bytes.empty(), "missing state");
        MemoryStream stream(bytes.data(), bytes.size());
        check(component->setState(&stream) == kResultOk, "invalid state");
        if (separate) {
            stream.seek(0, IBStream::kIBSeekSet, nullptr);
            ctrl->setComponentState(&stream);
        }
    }
#ifdef _WIN32
    if (std::getenv("WHISKY_AND_CIGARS_EDITOR_TEST")) {
        for (int width : {1088,800,1440}) {
            auto view=owned(ctrl->createView(ViewType::kEditor));
            check(view && view->canResize()==kResultTrue, "no resizable editor");
            ViewRect initial{};
            check(view->getSize(&initial)==kResultOk && initial.getWidth()>=800 &&
                  initial.getHeight()>=450, "editor initial size");
            ViewRect size{0,0,width,width*9/16};
            auto parent=CreateWindowExW(0,L"STATIC",L"Whisky and Cigars host",WS_POPUP,0,0,1200,900,
                                         nullptr,nullptr,GetModuleHandleW(nullptr),nullptr);
            check(parent && view->attached(parent,kPlatformTypeHWND)==kResultOk,"attach editor");
            ViewRect tooSmall{0,0,544,306};
            check(view->checkSizeConstraint(&tooSmall)==kResultOk && tooSmall.getWidth()>=800 &&
                  tooSmall.getHeight()>=450 && tooSmall.getWidth()*9==tooSmall.getHeight()*16,
                  "editor size constraint");
            check(view->checkSizeConstraint(&size)==kResultOk && view->onSize(&size)==kResultOk,"resize");
            check(GetWindow(parent,GW_CHILD)!=nullptr,"no editor child");
            for (int i=0;i<20;++i) {
                MSG message;
                while (PeekMessageW(&message,nullptr,0,0,PM_REMOVE)) {
                    TranslateMessage(&message);
                    DispatchMessageW(&message);
                }
                Sleep(5);
            }
            ViewRect actual{};
            check(view->getSize(&actual)==kResultOk && actual.getWidth()==size.getWidth() &&
                  actual.getHeight()==size.getHeight(), "editor did not adopt host size");
            check(view->removed()==kResultOk,"detach editor");
            DestroyWindow(parent);
        }
    }
#endif
    check(component->setActive(true) == kResultOk, "active");
    const int latency = audio->getLatencySamples();
    json << "],\"layout\":[1,1],\"rate\":" << rate << ",\"latency\":" << latency
         << ",\"offline\":" << offline << ",\"mixed\":" << mixed << "}\n";
    std::ifstream input(args[2], std::ios::binary | std::ios::ate);
    check(input.good() && input.tellg() > 0, "input");
    const int count = int(input.tellg()) / sizeof(float);
    std::vector<float> x(count + latency), y(count + latency);
    input.seekg(0);
    input.read(reinterpret_cast<char*>(x.data()), count * sizeof(float));
#ifdef _WIN32
    if (seconds) {
        check(rate==48000 && ctrl->getParameterCount()==8,"timed setup");
        x.resize(count);
        try {
#ifdef WHISKY_AND_CIGARS_ASIO_PROBE
            if (std::string(args[6])=="--asio")
                asioProbe(&*audio,x,args[3],seconds,block);
            else if (std::string(args[6])=="--replay")
                replayProbe(*audio,x,args[3],seconds,block);
            else
#endif
            {
                check(block==64,"paced block size");
                paced(*audio,x,args[3],seconds);
            }
        } catch (...) {
            component->setActive(false);
            throw;
        }
        component->setActive(false);
        return;
    }
#endif
    std::ifstream events(args[6]);
    check(events.good(), "events file");
    Event event{};
    bool pending = bool(events >> event.frame >> event.id >> event.normalized);
    audio->setProcessing(true);
    constexpr std::array<int,9> sizes{32,127,1024,1,93,64,511,3,240};
    ParameterChanges changes(8), returned(8);
    size_t sequence=0;
    for (int pos = 0; pos < int(x.size()); ) {
        ProcessData data;
        data.processMode = setup.processMode;
        AudioBusBuffers in{}, out{};
        auto a = &x[pos], b = &y[pos];
        in.channelBuffers32 = &a;
        out.channelBuffers32 = &b;
        in.numChannels = out.numChannels = 1;
        data.inputs = &in;
        data.outputs = &out;
        data.numInputs = data.numOutputs = 1;
        data.numSamples = std::min(block, int(x.size()) - pos);
        if (mixed) data.numSamples=std::min<int32>(data.numSamples,sizes[sequence++%sizes.size()]);
        changes.clearQueue();
        returned.clearQueue();
        data.inputParameterChanges = &changes;
        data.outputParameterChanges = &returned;
        while (pending && event.frame < pos+(queued ? data.numSamples : 1)) {
            check(event.frame >= pos, "unsorted events");
            int32 index{};
            auto queue = changes.addParameterData(event.id, index);
            check(queue && queue->addPoint(event.frame-pos, event.normalized, index) == kResultOk, "automation");
            if (!queued) ctrl->setParamNormalized(event.id, event.normalized);
            pending = bool(events >> event.frame >> event.id >> event.normalized);
        }
        if (pending && !queued) {
            check(event.frame > pos, "unsorted events");
            data.numSamples = std::min(data.numSamples, event.frame - pos);
        }
        check(audio->process(data) == kResultOk, "process");
        pos += data.numSamples;
    }
    audio->setProcessing(false);
    component->setActive(false);
    MemoryStream state;
    check(component->getState(&state) == kResultOk, "save state");
    check(std::ofstream(std::string(args[3]) + ".state", std::ios::binary)
          .write(state.getData(), state.getSize()).good(), "state file");
    check(std::ofstream(args[3], std::ios::binary).write(reinterpret_cast<char*>(y.data()),
          y.size() * sizeof(float)).good(), "output file");
}
int main(int argc, char** argv) try {
    check(argc == 8, "whisky-and-cigars-host bundle input.f32 output.f32 rate block events.txt state-or-dash");
#if defined(_WIN32) && defined(WHISKY_AND_CIGARS_ASIO_PROBE)
    if (std::string(argv[6])=="--asio-control") {
        const int frames=std::stoi(argv[5]);
        check(std::string(argv[1])=="-" && std::stoi(argv[4])==48000 && frames>=32 && frames<=8192,
              "control: use - instead of a bundle, 48000 Hz and 32 to 8192 frames");
        std::ifstream in(argv[2],std::ios::binary|std::ios::ate);
        const auto bytes=static_cast<std::streamoff>(in.tellg());
        check(bytes>0 && bytes%sizeof(float)==0,"control input");
        std::vector<float> samples(size_t(bytes)/sizeof(float));
        in.seekg(0);
        check(in.read(reinterpret_cast<char*>(samples.data()),bytes).good(),"read control input");
        asioProbe(nullptr,samples,argv[3],std::stoi(argv[7]),frames);
        return 0;
    }
#endif
    HostApplication host;
    PluginContextFactory::instance().setPluginContext(&host);
#ifdef _WIN32
    if (const char* order = std::getenv("WHISKY_AND_CIGARS_LIFETIME_TEST")) {
        const bool retain=std::string(order)=="controller-first";
        check(retain || std::string(order)=="sdk","unknown release order");
        auto report = [](int n) {
            PROCESS_MEMORY_COUNTERS_EX stats{};
            check(GetProcessMemoryInfo(GetCurrentProcess(),
                  reinterpret_cast<PROCESS_MEMORY_COUNTERS*>(&stats),sizeof(stats)),"memory");
            std::cout << n << ',' << stats.PrivateUsage << std::endl;
        };
        auto module=loadBundle(argv[1]);
        std::cout << "instances,private_bytes\n";
        report(0);
        for (int i=1; i<=256; ++i) {
            render(argv,0,module,retain);
            if (i%16==0) report(i);
        }
        module.reset();
        report(-1);
        PluginContextFactory::instance().setPluginContext(nullptr);
        return 0;
    }
    if (std::string(argv[6])=="--asio" || std::string(argv[6])=="--replay" || std::string(argv[6])=="--paced") {
#ifndef WHISKY_AND_CIGARS_ASIO_PROBE
        check(std::string(argv[6])=="--paced","configure with PORTAUDIO_INCLUDE_DIR");
#endif
        int seconds=std::stoi(argv[7]);
        check(seconds>0,"positive duration required");
        render(argv,seconds);
        PluginContextFactory::instance().setPluginContext(nullptr);
        return 0;
    }
#endif
    render(argv);
    PluginContextFactory::instance().setPluginContext(nullptr);
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
