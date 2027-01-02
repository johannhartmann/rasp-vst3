#pragma once
#include <algorithm>
#if defined(_M_X64) && !defined(_M_ARM64EC)
#include <xmmintrin.h>
#endif

namespace whisky_and_cigars {
// Compute the inclusive range [low, high]. Row zero is the newest sample.
// Keep the summation order for each lag identical to the legacy tracker.
inline void pitchSums(const float* history, int rows, int stride, int low, int high,
                      float* cross, float* energy) noexcept {
#if defined(_M_X64) && !defined(_M_ARM64EC)
    // Four groups fit in the x64 register file. Recompute the final partial
    // group with overlap so no lane reads past the end of the snapshot.
    constexpr int width=16;
    if (high-low+1>=width) {
        for (int first=low;;first+=width) {
            first=std::min(first,high+1-width);
            __m128 xy[4]{}, yy[4]{};
            for (int j=0;j<rows;++j) {
                const float* row=history+j*stride;
                const __m128 x=_mm_set1_ps(row[0]);
                for (int lane=0;lane<4;++lane) {
                    const __m128 y=_mm_loadu_ps(row+first+lane*4);
                    xy[lane]=_mm_add_ps(xy[lane],_mm_mul_ps(x,y));
                    yy[lane]=_mm_add_ps(yy[lane],_mm_mul_ps(y,y));
                }
            }
            for (int lane=0;lane<4;++lane) {
                _mm_storeu_ps(cross+first+lane*4,xy[lane]);
                _mm_storeu_ps(energy+first+lane*4,yy[lane]);
            }
            if (first+width==high+1) return;
        }
    }
#endif
    std::fill(cross+low,cross+high+1,0.f);
    std::fill(energy+low,energy+high+1,0.f);
    for (int j=0;j<rows;++j) {
        const float* row=history+j*stride;
        const float x=row[0];
        for (int lag=low;lag<=high;++lag) {
            const float y=row[lag];
            cross[lag]+=x*y;
            energy[lag]+=y*y;
        }
    }
}
}
