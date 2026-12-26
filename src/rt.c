// rt.c - the few things everybody expects from a C library, so that the program needs none.
// Linux uses the same mathematics, so that the pictures are the same on both systems.
#include <stddef.h>
#include <stdint.h>

#ifdef _WIN32
// the compiler itself puts calls to these into its code
void *memset(void *d, int c, size_t n) { void *p = d; __asm__ volatile("rep stosb" : "+D"(p), "+c"(n) : "a"(c) : "memory"); return d; }
void *memcpy(void *d, const void *s, size_t n) { void *p = d; __asm__ volatile("rep movsb" : "+D"(p), "+S"(s), "+c"(n) : : "memory"); return d; }
void *memmove(void *d, const void *s, size_t n) {
    char *p = d; const char *q = s;
    if (p <= q || p >= q + n) return memcpy(d, s, n);
    while (n--) p[n] = q[n];
    return d;
}
int memcmp(const void *a, const void *b, size_t n) {
    const unsigned char *p = a, *q = b;
    for (; n--; p++, q++) if (*p != *q) return *p - *q;
    return 0;
}

// Windows lets the stack grow by one page at a time, and only if the pages are touched in order. Functions with more
// than a page of local variables (rax = how much) call this first; it leaves every register as it was.
__asm__(".text\n.globl ___chkstk_ms\n___chkstk_ms:\n"
        "push %rcx\n push %rax\n lea 24(%rsp), %rcx\n"                  // rcx = the stack pointer of the caller
        "1: sub $4096, %rax\n jb 2f\n sub $4096, %rcx\n orb $0, (%rcx)\n jmp 1b\n"
        "2: add $4096, %rax\n sub %rax, %rcx\n orb $0, (%rcx)\n"
        "pop %rax\n pop %rcx\n ret\n");
#endif

// Computed in double and rounded: right to the last or second to last digit of a float, which is plenty for pictures.
static double whole(double x) { return (double)(int64_t)(x + (x < 0 ? -.5 : .5)); }

static double sine(double x) {
    double n = whole(x * 0.31830988618379067), y = x - n * 3.14159265358979323846, z = y * y;
    y += y * z * (-1.6666666666640e-1 + z * (8.3333333164e-3 + z * (-1.98412631e-4 + z * (2.7555e-6 - z * 2.3889859e-8))));
    return (int64_t)n & 1 ? -y : y;
}
float sinf(float x) { return (float)sine(x); }
float cosf(float x) { return (float)sine(x + 1.5707963267948966); }
float tanf(float x) { return (float)(sine(x) / sine(x + 1.5707963267948966)); }

static double power2(double x) {
    if (x < -1000) return 0;
    if (x > 1000) x = 1000;
    double n = whole(x), y = (x - n) * 0.6931471805599453;
    union { int64_t i; double d; } u = { ((int64_t)n + 1023) << 52 };
    return u.d * (1 + y * (1 + y * (.5 + y * (1.6666666666e-1 + y * (4.16666666e-2 + y * (8.3333e-3 + y * (1.38889e-3 + y * 1.9841e-4)))))));
}
static double log2_(double x) {
    union { double d; int64_t i; } u = { x };
    if (x <= 0) return -1e9;
    int e = (int)(u.i >> 52) - 1023;
    u.i = (u.i & 0xfffffffffffffll) | 0x3ff0000000000000ll;
    if (u.d > 1.4142135623730951) { u.d /= 2; e++; }
    double y = (u.d - 1) / (u.d + 1), z = y * y;
    return e + 2.8853900817779268 * y * (1 + z * (1 / 3. + z * (1 / 5. + z * (1 / 7. + z * (1 / 9. + z * (1 / 11. + z / 13.))))));
}
float expf(float x) { return (float)power2(x * 1.4426950408889634); }
float exp2f(float x) { return (float)power2(x); }
float logf(float x) { return (float)(log2_(x) * 0.6931471805599453); }
float log2f(float x) { return (float)log2_(x); }
float powf(float x, float y) { return x <= 0 ? (y == 0 ? 1.f : 0.f) : (float)power2(log2_(x) * y); }

float atan2f(float y, float x) {
    double a = x < 0 ? -(double)x : x, b = y < 0 ? -(double)y : y, big = a > b ? a : b, add = 0;
    if (big == 0) return 0;
    double q = (a > b ? b : a) / big;
    if (q > .41421356) { add = .78539816339744831; q = (q - 1) / (q + 1); }
    double z = q * q, r = add + q * (1 - z * (1 / 3. - z * (1 / 5. - z * (1 / 7. - z * (1 / 9. - z * (1 / 11. - z * .06))))));
    if (b > a) r = 1.5707963267948966 - r;
    if (x < 0) r = 3.1415926535897932 - r;
    return (float)(y < 0 ? -r : r);
}
float __powisf2(float x, int n) {                                       // GCC turns x*x*x*x into a call of this when it wants small code
    float r = 1;
    for (unsigned k = n < 0 ? 0u - (unsigned)n : (unsigned)n; k; k >>= 1, x *= x) if (k & 1) r *= x;
    return n < 0 ? 1 / r : r;
}
float atanf(float x) { return atan2f(x, 1); }

// one machine instruction each (SSE4.1)
#include <immintrin.h>
#define ONE __attribute__((target("sse4.1")))
ONE float floorf(float x) { __m128 v = _mm_set_ss(x); return _mm_cvtss_f32(_mm_floor_ss(v, v)); }
ONE float ceilf(float x)  { __m128 v = _mm_set_ss(x); return _mm_cvtss_f32(_mm_ceil_ss(v, v)); }
ONE double floor(double x) { __m128d v = _mm_set_sd(x); return _mm_cvtsd_f64(_mm_floor_sd(v, v)); }
float sqrtf(float x) { return _mm_cvtss_f32(_mm_sqrt_ss(_mm_set_ss(x))); }
float fabsf(float x) { return x < 0 ? -x : x == 0 ? 0 : x; }
ONE float fmodf(float x, float y) { double q = (double)x / y; return (float)(x - (double)y * (double)(int64_t)q); }
double sin(double x) { return sine(x); }
double cos(double x) { return sine(x + 1.5707963267948966); }
double sqrt(double x) { __m128d v = _mm_set_sd(x); return _mm_cvtsd_f64(_mm_sqrt_sd(v, v)); }
double fabs(double x) { return x < 0 ? -x : x == 0 ? 0 : x; }
