#pragma once
#if defined(_M_X64) && !defined(_M_ARM64EC)
#include <xmmintrin.h>
#endif

namespace whisky_and_cigars {
// Silence can otherwise leave the recursive filters operating on subnormals.
// Flush only underflowing results in the modern x64 DSP. Never enable DAZ,
// unmask exceptions, or leave the calling audio thread in a different mode.
class ScopedFlush {
#if defined(_M_X64) && !defined(_M_ARM64EC)
    const unsigned saved;
    const bool change;
#endif
public:
    explicit ScopedFlush(bool modern) noexcept
#if defined(_M_X64) && !defined(_M_ARM64EC)
        : saved(_mm_getcsr()),
          change(modern && (saved & _MM_MASK_UNDERFLOW) && !(saved & _MM_FLUSH_ZERO_ON)) {
        if (change) _mm_setcsr(saved | _MM_FLUSH_ZERO_ON);
#else
        { (void)modern;
#endif
    }
    ~ScopedFlush() noexcept {
#if defined(_M_X64) && !defined(_M_ARM64EC)
        if (change) _mm_setcsr(saved);
#endif
    }
    ScopedFlush(const ScopedFlush&)=delete;
    ScopedFlush& operator=(const ScopedFlush&)=delete;
};
}
