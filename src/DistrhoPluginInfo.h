#pragma once

#define DISTRHO_PLUGIN_BRAND            "Whisky and Cigars Audio"
#define DISTRHO_PLUGIN_MAKER            "Whisky and Cigars Audio"
#define DISTRHO_PLUGIN_NAME             "Whisky and Cigars"
#define DISTRHO_PLUGIN_LABEL            "whisky-and-cigars"
#define DISTRHO_PLUGIN_DESCRIPTION      "Pitch-aware roughness for a monophonic vocal track."
#define DISTRHO_PLUGIN_URI              "urn:uuid:cd4c688a-a190-4334-a6cd-2db1be4d4711"
#define DISTRHO_PLUGIN_LICENSE          "MIT"
#define DISTRHO_PLUGIN_BRAND_ID         RaAu
#define DISTRHO_PLUGIN_UNIQUE_ID        Rp01
#define DISTRHO_PLUGIN_HAS_UI           1
#define DISTRHO_PLUGIN_WANT_DIRECT_ACCESS 1
#define DISTRHO_PLUGIN_WANT_STATE       1
#define DISTRHO_PLUGIN_WANT_FULL_STATE  1
#define DISTRHO_UI_USE_NANOVG           1
#define DISTRHO_UI_USER_RESIZABLE       1
#define DISTRHO_UI_DEFAULT_WIDTH        1088
#define DISTRHO_UI_DEFAULT_HEIGHT       612
#define DISTRHO_UI_FILE_BROWSER         0
#define DISTRHO_PLUGIN_IS_RT_SAFE       1
#define DISTRHO_PLUGIN_NUM_INPUTS       1
#define DISTRHO_PLUGIN_NUM_OUTPUTS      1
#define DISTRHO_PLUGIN_WANT_LATENCY     1
#define DISTRHO_PLUGIN_VST3_CATEGORIES  "Fx|Distortion|Mono"

#if defined(WHISKY_AND_CIGARS_ARM64EC) && !defined(_M_ARM64EC)
# error Incorrect Arm64EC target
#endif
