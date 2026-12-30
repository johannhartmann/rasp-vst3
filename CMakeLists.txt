cmake_minimum_required(VERSION 3.20)
project(Rasp VERSION 0.1.0 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

include(FetchContent)
FetchContent_Declare(dpf
    GIT_REPOSITORY https://github.com/DISTRHO/DPF.git
    GIT_TAG b2db699be0a10fb06690313ac5e097bfb4fe5d66
    GIT_SUBMODULES "")
FetchContent_MakeAvailable(dpf)

# Keep the fetched checkout pristine. Two fixes to the pinned VST3 adapter
# handle hosts without an output parameter queue and the frame-unit readout.
set(DPF_ROOT_DIR "${CMAKE_CURRENT_BINARY_DIR}/dpf-runtime")
file(COPY "${dpf_SOURCE_DIR}/distrho" "${dpf_SOURCE_DIR}/utils" DESTINATION "${DPF_ROOT_DIR}")
set(vst_adapter "distrho/src/DistrhoPluginVST3.cpp")
file(READ "${dpf_SOURCE_DIR}/${vst_adapter}" adapter_source)
string(REPLACE "DISTRHO_SAFE_ASSERT_RETURN(outparamsptr != nullptr,);"
    "if (outparamsptr == nullptr) return;" adapter_source "${adapter_source}")
string(REPLACE "#define DPF_VST3_MAX_LATENCY     DPF_VST3_MAX_SAMPLE_RATE * 10"
    "#define DPF_VST3_MAX_LATENCY     (DPF_VST3_MAX_SAMPLE_RATE * 10)" adapter_source "${adapter_source}")
file(WRITE "${DPF_ROOT_DIR}/${vst_adapter}" "${adapter_source}")

dpf_add_plugin(Rasp TARGETS vst3 FILES_DSP src/RaspPlugin.cpp)
target_include_directories(Rasp PUBLIC src)

set(bundle "${PROJECT_BINARY_DIR}/bin/Rasp.vst3")
if(WIN32)
    # Windows hosts discover the PE module by a fixed path inside the bundle.
    # With MinGW, CMAKE_SYSTEM_PROCESSOR can spell arm64 as aarch64.
    if(MSVC)
        set(windows_cpu "${MSVC_CXX_ARCHITECTURE_ID}")
    else()
        set(windows_cpu "${CMAKE_SYSTEM_PROCESSOR}")
    endif()
    string(TOLOWER "${windows_cpu}" windows_cpu)
    if(windows_cpu MATCHES "^(arm64|aarch64)$")
        set(vst3_windows_arch arm64)
    elseif(windows_cpu MATCHES "^(x64|x86_64|amd64)$")
        set(vst3_windows_arch x86_64)
    else()
        message(FATAL_ERROR "Unsupported Windows architecture: ${windows_cpu}")
    endif()
    set(module_directory "${bundle}/Contents/${vst3_windows_arch}-win/$<0:>")
    set_target_properties(Rasp-vst3 PROPERTIES
        RUNTIME_OUTPUT_DIRECTORY "${module_directory}"
        LIBRARY_OUTPUT_DIRECTORY "${module_directory}")
endif()

configure_file(plugin/DPF-LICENSE.txt "${bundle}/Contents/Resources/DPF-LICENSE.txt" COPYONLY)
if(APPLE)
    configure_file(plugin/Info.plist.in "${bundle}/Contents/Info.plist" @ONLY)
    if(NOT CMAKE_CROSSCOMPILING)
        add_custom_command(TARGET Rasp-vst3 POST_BUILD
            COMMAND /usr/bin/codesign --force --sign - "${bundle}"
            VERBATIM)
    endif()
endif()

include(CTest)
if(BUILD_TESTING)
    add_executable(rasp-dsp-check tests/smoke.cpp)
    target_include_directories(rasp-dsp-check PRIVATE src)
    add_test(NAME dsp-signal COMMAND rasp-dsp-check)
endif()
