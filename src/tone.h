// tone.h - the arithmetic that music.c and song.c share: powers of two, sine, filter. Only + - * / of 32-bit floats,
// so that every machine and every language comes to the same bits.
#ifndef TONE_H
#define TONE_H
#include <stdint.h>
typedef uint32_t u32;

static inline float power2(float x) {                    // 2^x, error 1 in 10 million
    int i = (int)(x + 1024) - 1024;
    float f = x - i;
    union { int32_t i; float f; } u = { (i + 127) << 23 };
    return u.f * (1 + f * (.69315163f + f * (.24016018f + f * (.05581549f + f * (.00899546f + f * .00187725f)))));
}
static inline float sine(u32 phase) {                    // 2^32 is once round
    float a = (float)(int32_t)phase * (1.f / 2147483648.f), z;
    if (a > .5f) a = 1 - a; else if (a < -.5f) a = -1 - a;
    z = a * a;
    return a * (3.14158061f - z * (5.16708802f - z * (2.54138533f - z * .55329169f)));
}

// Filter: low pass, high pass, band pass or notch (state variable filter, trapezoidal).
enum { LOW = 1, BAND = 2, HIGH = 4, NOTCH = LOW | HIGH };
typedef struct { float a, b; } Mem;
typedef struct { float g, k, h, lo, bp, hi; } Cut;
static inline Cut cut_at(u32 step, float k, int kind) {  // step = 2^32 * hertz / rate, k = 1/Q
    u32 p = step > 0x74000000 ? 0x3a000000 : step / 2;
    float g = sine(p) / sine(p + 0x40000000);            // tan(pi * hertz / rate)
    Cut c = { g, k, 1 / (1 + g * (g + k)), (float)(kind & 1), (float)(kind >> 1 & 1), (float)(kind >> 2) };
    return c;
}
static inline float filter(Mem *m, const Cut *c, float x) {
    float hi = (x - (c->g + c->k) * m->a - m->b) * c->h, bp = c->g * hi + m->a, lo = c->g * bp + m->b;
    m->a = bp + c->g * hi;
    m->b = lo + c->g * bp;
    return lo * c->lo + bp * c->bp + hi * c->hi;
}
#endif
