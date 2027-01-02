// Offline tap for auto_accents.py. Input is mono 48 kHz native Float32.
#include "WhiskyAndCigarsDSP.h"
#include <cstdio>

int main(int argc, char** argv) {
    if (argc != 3) return 1;
    auto in = std::fopen(argv[1], "rb");
    auto out = std::fopen(argv[2], "wb");
    if (!in || !out) return 1;
    WhiskyAndCigarsDSP fixed, follow;
    fixed.prepare(48000);
    follow.prepare(48000);
    float x;
    while (std::fread(&x, sizeof(x), 1, in)) {
        fixed.process(x, whisky_and_cigars::Values{1,1,0,0,0,0});
        follow.process(x, whisky_and_cigars::Values{1,1,0,0,0,1});
        // The fixed meter includes the common gate and knob smoothing.
        const float row[]{fixed.meters().activeRasp, follow.meters().activeRasp,
                          follow.meters().activeGrowl};
        if (std::fwrite(row, sizeof(row), 1, out) != 1) return 2;
    }
    const bool failed = std::ferror(in) != 0;
    std::fclose(in);
    return std::fclose(out) || failed;
}
