cmake_minimum_required(VERSION 3.20)
project(Rasp VERSION 0.9.7 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(MSVC)
    set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
    add_compile_options("$<$<COMPILE_LANGUAGE:C,CXX>:/utf-8>")
endif()
if(CMAKE_VS_PLATFORM_NAME STREQUAL "ARM64EC" OR MSVC_CXX_ARCHITECTURE_ID STREQUAL "ARM64EC"
   OR (MSVC AND CMAKE_SYSTEM_PROCESSOR MATCHES "^(ARM64EC|arm64ec)$"))
    set(RASP_BUILD_ARM64EC ON)
    set(DPF_VST3_ARCHITECTURE arm64ec)
    add_compile_definitions(RASP_ARM64EC)
endif()

include(FetchContent)
FetchContent_Declare(dpf
    GIT_REPOSITORY https://github.com/DISTRHO/DPF.git
    GIT_TAG b2db699be0a10fb06690313ac5e097bfb4fe5d66
    GIT_SUBMODULES "dgl/src/pugl-upstream")
FetchContent_MakeAvailable(dpf)

# Apply the host compatibility patches to a private copy of pinned DPF.
set(DPF_ROOT_DIR "${CMAKE_CURRENT_BINARY_DIR}/dpf-runtime")
file(COPY "${dpf_SOURCE_DIR}/distrho" "${dpf_SOURCE_DIR}/utils" "${dpf_SOURCE_DIR}/dgl" DESTINATION "${DPF_ROOT_DIR}")
set(vst_adapter "distrho/src/DistrhoPluginVST3.cpp")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${dpf_SOURCE_DIR}/${vst_adapter}")
file(READ "${dpf_SOURCE_DIR}/${vst_adapter}" adapter_source)
function(unique_offset needle result)
    string(FIND "${adapter_source}" "${needle}" first)
    string(FIND "${adapter_source}" "${needle}" last REVERSE)
    if(first LESS 0 OR NOT first EQUAL last)
        message(FATAL_ERROR "Unexpected DPF revision at ${needle}")
    endif()
    set(${result} ${first} PARENT_SCOPE)
endfunction()
function(replace_once needle replacement)
    unique_offset("${needle}" position)
    string(REPLACE "${needle}" "${replacement}" changed "${adapter_source}")
    set(adapter_source "${changed}" PARENT_SCOPE)
endfunction()
replace_once("DISTRHO_SAFE_ASSERT_RETURN(outparamsptr != nullptr,);" "if (outparamsptr == nullptr) return;")
replace_once("#define DPF_VST3_MAX_LATENCY     DPF_VST3_MAX_SAMPLE_RATE * 10"
             "#define DPF_VST3_MAX_LATENCY     (DPF_VST3_MAX_SAMPLE_RATE * 10)")
replace_once("#include <map>" "#include <map>\n#include \"StateReader.h\"")
# The integrated controller must reflect bypass even before the next audio block.
replace_once("v3_result setParameterNormalized(const v3_param_id rindex, const double normalized)\n    {"
    "v3_result setParameterNormalized(const v3_param_id rindex, const double normalized)\n    {
        if (rindex==kVst3InternalParameterCount+rasp::Bypass && normalized>=0 && normalized<=1) {
            _setNormalizedPluginParameterValue(rasp::Bypass,normalized);
            return V3_OK;
        }")
replace_once("updateParametersFromProcessing(data->output_params, 0);"
    "#include \"Flush.inc\"\n            updateParametersFromProcessing(data->output_params, 0);")
replace_once("#endif\n\n        if (v3_param_changes** const inparamsptr = data->input_params)"
             "#endif\n\n        #include \"Automation.inc\"\n        if (v3_param_changes** const inparamsptr = data->input_params)")
# A host may send an unknown ID. Skip it without dropping subsequent queues.
set(queue_check "DISTRHO_SAFE_ASSERT_UINT_BREAK(rindex < fVst3ParameterCount, rindex);")
string(REPLACE "${queue_check}" "" stripped "${adapter_source}")
string(LENGTH "${adapter_source}" original_size)
string(LENGTH "${stripped}" stripped_size)
string(LENGTH "${queue_check}" check_size)
math(EXPR expected_size "${original_size} - 2 * ${check_size}")
if(NOT stripped_size EQUAL expected_size)
    message(FATAL_ERROR "Expected two DPF parameter queue checks")
endif()
string(REPLACE "${queue_check}"
    "if (rindex >= fVst3ParameterCount) continue;" adapter_source "${adapter_source}")
unique_offset("bool componentValuesChanged = false;" start)
unique_offset("if (fComponentHandler != nullptr && componentValuesChanged)" end)
string(SUBSTRING "${adapter_source}" 0 ${start} prefix)
string(SUBSTRING "${adapter_source}" ${end} -1 suffix)
file(WRITE "${DPF_ROOT_DIR}/${vst_adapter}" "${prefix}#include \"Restore.inc\"\n        ${suffix}")

dpf_add_plugin(Rasp TARGETS vst3 FILES_DSP src/RaspPlugin.cpp FILES_UI src/RaspUI.cpp)
target_include_directories(Rasp PUBLIC src)
target_compile_definitions(Rasp PUBLIC RASP_MAJOR=${PROJECT_VERSION_MAJOR}
    RASP_MINOR=${PROJECT_VERSION_MINOR} RASP_PATCH=${PROJECT_VERSION_PATCH})

set(bundle "${PROJECT_BINARY_DIR}/bin/Rasp.vst3")
if(WIN32)
    enable_language(RC)
    configure_file(plugin/version.rc.in "${PROJECT_BINARY_DIR}/version.rc" @ONLY)
    target_sources(Rasp-vst3 PRIVATE "${PROJECT_BINARY_DIR}/version.rc")
    # Windows hosts discover the PE module by a fixed path inside the bundle.
    # With MinGW, CMAKE_SYSTEM_PROCESSOR can spell arm64 as aarch64.
    if(MSVC)
        set(windows_cpu "${MSVC_CXX_ARCHITECTURE_ID}")
    else()
        set(windows_cpu "${CMAKE_SYSTEM_PROCESSOR}")
    endif()
    string(TOLOWER "${windows_cpu}" windows_cpu)
    if(RASP_BUILD_ARM64EC)
        set(vst3_windows_arch arm64ec)
    elseif(windows_cpu MATCHES "^(arm64|aarch64)$")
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

set(resources "${bundle}/Contents/Resources")
set(RASP_ARTWORK "${CMAKE_CURRENT_SOURCE_DIR}/plugin/rasp.jpeg" CACHE FILEPATH "Optional faceplate")
if(EXISTS "${RASP_ARTWORK}")
    configure_file("${RASP_ARTWORK}" "${resources}/rasp.jpeg" COPYONLY)
endif()
configure_file(LICENSE "${resources}/LICENSE.txt" COPYONLY)
configure_file("${dpf_SOURCE_DIR}/dgl/src/resources/LICENSE-DejaVuSans.ttf.txt" "${resources}/FONT.txt" COPYONLY)
configure_file("${dpf_SOURCE_DIR}/dgl/src/nanovg/LICENSE.txt" "${resources}/NanoVG.txt" COPYONLY)
configure_file("${dpf_SOURCE_DIR}/dgl/src/pugl-upstream/COPYING" "${resources}/Pugl/COPYING" COPYONLY)
configure_file(plugin/NOTICES.txt "${resources}/NOTICES.txt" COPYONLY)
file(COPY "${dpf_SOURCE_DIR}/dgl/src/pugl-upstream/LICENSES" DESTINATION "${resources}/Pugl")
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
    add_executable(rasp-modern tests/modern.cpp)
    target_include_directories(rasp-modern PRIVATE src)
    add_test(NAME modern COMMAND rasp-modern)
    add_executable(rasp-dsp-check tests/smoke.cpp)
    target_include_directories(rasp-dsp-check PRIVATE src)
    add_test(NAME dsp-signal COMMAND rasp-dsp-check)
endif()
