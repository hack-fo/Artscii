// vec.h - eight numbers at a time: the maths kit of the scenes (AVX2 + FMA, no libraries).
//
// f8 is eight floats. + - * / work as usual, also with plain numbers: a * 2.f + 1.f.
// A comparison gives a mask; sel(mask, yes, no) picks. The scalar twins (sin1, exp1 ...) are for frame().
#ifndef VEC_H
#define VEC_H
#include <immintrin.h>
#include <stdint.h>

#define VEC static inline __attribute__((always_inline))
#define ONCE static __attribute__((noinline, unused))       // one copy instead of one at every call: a little slower, much smaller
#define COLD static __attribute__((cold, noinline))          // runs once, or once per picture: small is better than fast
#ifndef VEC_MATH
#define VEC_MATH ONCE                                       // a scene that lives in one of these can say VEC before it includes this file
#endif
#define PI 3.14159265f
#define TAU 6.28318531f

typedef __m256 f8;
typedef __m256i i8;
typedef struct { f8 x, y, z; } v3;

VEC f8 F(float a) { return _mm256_set1_ps(a); }
VEC i8 I(int a) { return _mm256_set1_epi32(a); }
VEC f8 steps8(float first, float step) { return F(first) + _mm256_setr_ps(0, 1, 2, 3, 4, 5, 6, 7) * step; }
VEC f8 mad(f8 a, f8 b, f8 c) { return _mm256_fmadd_ps(a, b, c); }                        // a * b + c
VEC f8 vmin(f8 a, f8 b) { return _mm256_min_ps(a, b); }
VEC f8 vmax(f8 a, f8 b) { return _mm256_max_ps(a, b); }
VEC f8 vabs(f8 a) { return _mm256_andnot_ps(F(-0.f), a); }
VEC f8 vfloor(f8 a) { return _mm256_floor_ps(a); }
VEC f8 vround(f8 a) { return _mm256_round_ps(a, _MM_FROUND_TO_NEAREST_INT | _MM_FROUND_NO_EXC); }
VEC f8 vfract(f8 a) { return a - vfloor(a); }
VEC f8 vsqrt(f8 a) { return _mm256_sqrt_ps(vmax(a, F(0))); }
VEC f8 clamp01(f8 a) { return vmin(vmax(a, F(0)), F(1)); }

// masks
VEC f8 lt(f8 a, f8 b) { return _mm256_cmp_ps(a, b, _CMP_LT_OQ); }
VEC f8 gt(f8 a, f8 b) { return _mm256_cmp_ps(a, b, _CMP_GT_OQ); }
VEC f8 both(f8 a, f8 b) { return _mm256_and_ps(a, b); }
VEC f8 either(f8 a, f8 b) { return _mm256_or_ps(a, b); }
VEC f8 but(f8 a, f8 b) { return _mm256_andnot_ps(b, a); }                                // a and not b
VEC f8 sel(f8 m, f8 yes, f8 no) { return _mm256_blendv_ps(no, yes, m); }
VEC int any(f8 m) { return _mm256_movemask_ps(m); }                                      // 0: nobody
VEC f8 keep(f8 m, f8 a) { return _mm256_and_ps(m, a); }                                  // a, or 0 where the mask is off

VEC f8 vmix(f8 a, f8 b, f8 k) { return mad(b - a, k, a); }
VEC f8 smooth(f8 a, f8 b, f8 x) { f8 t = clamp01((x - a) / (b - a)); return t * t * (3.f - 2.f * t); }

// The numbers in vsin, vexp, vlog and vatan2 come from tools/curves.py.
// sin and cos to about 1e-6 for |x| < 10000
VEC_MATH f8 vsin(f8 x) {
    f8 n = vround(x * (1 / PI));
    x = _mm256_fnmadd_ps(n, F(3.140625f), x);
    x = _mm256_fnmadd_ps(n, F(9.67653589793e-4f), x);
    f8 q = x * x, s = mad(mad(mad(mad(F(2.5988224e-6f), q, F(-.00019806028f)), q, F(.0083330087f)), q, F(-.16666657f)) * q, x, x);
    return _mm256_xor_ps(s, _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_cvtps_epi32(n), 31)));
}
VEC f8 vcos(f8 x) { return vsin(x + PI / 2); }

VEC_MATH f8 vexp(f8 x) {                                                                      // to about 3e-6
    x = vmin(vmax(x * 1.44269504f, F(-126)), F(126));
    f8 n = vfloor(x), f = x - n;
    f8 p = mad(mad(mad(mad(mad(F(.0018669525f), f, F(.0090174805f)), f, F(.055799514f)), f, F(.24016459f)), f, F(.6931513f)), f, F(1.f));
    return p * _mm256_castsi256_ps(_mm256_slli_epi32(_mm256_add_epi32(_mm256_cvtps_epi32(n), I(127)), 23));
}
VEC f8 vlog(f8 x) {                                                                      // x > 0, to about 1e-4
    i8 i = _mm256_castps_si256(vmax(x, F(1e-30f)));
    f8 e = _mm256_cvtepi32_ps(_mm256_sub_epi32(_mm256_srli_epi32(i, 23), I(127)));
    f8 m = _mm256_castsi256_ps(_mm256_or_si256(_mm256_and_si256(i, I(0x7fffff)), I(0x3f800000)));
    f8 p = mad(mad(mad(mad(mad(F(-.026457367f), m, F(.25573808f)), m, F(-1.0379165f)), m, F(2.3021655f)), m, F(-3.0995288f)), m, F(3.0485523f));
    return (p * (m - 1.f) + e) * .693147181f;
}
VEC f8 vpow(f8 a, f8 b) { return keep(gt(a, F(0)), vexp(vlog(a) * b)); }

VEC_MATH f8 vatan2(f8 y, f8 x) {                                                              // to about 1e-4
    f8 ax = vabs(x), ay = vabs(y), a = vmin(ax, ay) / vmax(vmax(ax, ay), F(1e-20f)), s = a * a;
    f8 r = mad(mad(mad(F(-.043812886f), s, F(.15531611f)), s, F(-.32623819f)) * s, a, a);
    r = sel(gt(ay, ax), PI / 2 - r, r);
    r = sel(lt(x, F(0)), PI - r, r);
    return _mm256_or_ps(r, _mm256_and_ps(y, F(-0.f)));
}
VEC f8 vasin(f8 x) { return vatan2(x, vsqrt(1.f - x * x)); }

// a number 0..1 that belongs to a pair of whole numbers, and smooth noise made of them
VEC_MATH f8 hash(f8 a, f8 b) {
    i8 h = _mm256_add_epi32(_mm256_mullo_epi32(_mm256_cvtps_epi32(a), I(0x27d4eb2d)), _mm256_mullo_epi32(_mm256_cvtps_epi32(b), I(0x165667b1)));
    h = _mm256_mullo_epi32(_mm256_xor_si256(h, _mm256_srli_epi32(h, 15)), I(0x2c1b3c6d));
    h = _mm256_xor_si256(h, _mm256_srli_epi32(h, 13));
    return _mm256_castsi256_ps(_mm256_or_si256(_mm256_srli_epi32(h, 9), I(0x3f800000))) - 1.f;
}
VEC f8 noise(f8 x, f8 y) {
    f8 i = vfloor(x), j = vfloor(y), u = x - i, v = y - j;
    u = u * u * (3.f - 2.f * u); v = v * v * (3.f - 2.f * v);
    return vmix(vmix(hash(i, j), hash(i + 1.f, j), u), vmix(hash(i, j + 1.f), hash(i + 1.f, j + 1.f), u), v);
}

VEC v3 V(f8 x, f8 y, f8 z) { return (v3){ x, y, z }; }
VEC v3 V1(float x, float y, float z) { return (v3){ F(x), F(y), F(z) }; }
VEC v3 add3(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
VEC v3 sub3(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
VEC v3 mul3(v3 a, f8 k) { return V(a.x * k, a.y * k, a.z * k); }
VEC v3 along(v3 o, v3 d, f8 t) { return V(mad(d.x, t, o.x), mad(d.y, t, o.y), mad(d.z, t, o.z)); }
VEC f8 dot3(v3 a, v3 b) { return mad(a.x, b.x, mad(a.y, b.y, a.z * b.z)); }
VEC f8 inv_sqrt(f8 a) { f8 r = _mm256_rsqrt_ps(a); return r * (1.5f - .5f * a * r * r); }
VEC v3 unit3(v3 a) { return mul3(a, inv_sqrt(vmax(dot3(a, a), F(1e-20f)))); }
VEC v3 sel3(f8 m, v3 a, v3 b) { return V(sel(m, a.x, b.x), sel(m, a.y, b.y), sel(m, a.z, b.z)); }
VEC v3 mix3(v3 a, v3 b, f8 k) { return V(vmix(a.x, b.x, k), vmix(a.y, b.y, k), vmix(a.z, b.z, k)); }

// one of n colours (n rows of r g b x), by a whole number 0..n-1 in every lane
VEC v3 pick3(const float (*table)[4], i8 i) {
    i8 j = _mm256_slli_epi32(i, 2);
    const float *p = table[0];
    return V(_mm256_i32gather_ps(p, j, 4), _mm256_i32gather_ps(p + 1, j, 4), _mm256_i32gather_ps(p + 2, j, 4));
}

// one number at a time, for frame()
ONCE float sin1(float x) { return vsin(F(x))[0]; }
ONCE float cos1(float x) { return vcos(F(x))[0]; }
ONCE float exp1(float x) { return vexp(F(x))[0]; }
ONCE float pow1(float a, float b) { return vpow(F(a), F(b))[0]; }
ONCE float atan1(float y, float x) { return vatan2(F(y), F(x))[0]; }
VEC float sqrt1(float x) { return _mm_cvtss_f32(_mm_sqrt_ss(_mm_set_ss(x))); }
ONCE float floor1(float x) { return vfloor(F(x))[0]; }
VEC float min1(float a, float b) { return a < b ? a : b; }
VEC float max1(float a, float b) { return a > b ? a : b; }
VEC float mix1(float a, float b, float k) { return a + (b - a) * k; }
ONCE float smooth1(float a, float b, float x) { x = max1(0, min1(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
ONCE float hash1(float a, float b) { return hash(F(a), F(b))[0]; }
#endif
