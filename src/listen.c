// listen.c - hears a whole song before it is played. docs/LISTEN.md explains the way and gives the numbers.
#include "listen.h"
#include "app.h"
#include "vec.h"
#include "tone.h"

enum { BANDS = 64, FINE = 4096, CURVES = 5 };               // a row of the picture: 64 bands, ln(1 + ..) * FINE
typedef uint16_t u16;
typedef unsigned char u8;

static int round_(double x) { return (int)(x + (x < 0 ? -.5 : .5)); }
static float log_2(float x) { return vlog(F(x))[0] * 1.44269504f; }
static float root(double x) { return sqrt1((float)x); }

// the value that `share` of all stay below
static float share_of(const float *x, int n, float share) {
    static int bin[4096];
    float top = 0;
    int i, left;
    for (i = 0; i < 4096; i++) bin[i] = 0;
    for (i = 0; i < n; i++) top = max1(top, x[i]);
    if (top <= 0) return 0;
    for (i = 0; i < n; i++) bin[x[i] > 0 ? (int)(x[i] / top * 4095.f) : 0]++;
    for (i = 0, left = (int)(share * n); i < 4095 && left >= bin[i]; i++) left -= bin[i];
    return (i + .5f) / 4096 * top;
}

// All memory for the work comes out of one block and goes back with it. Zeroed, 64-byte aligned.
static struct { char *at, *end; } block;
static void *room(size_t bytes) {
    bytes = (bytes + 63) & ~(size_t)63;
    if (bytes > (size_t)(block.end - block.at)) return mem(bytes);           // was counted to be enough, but better safe
    block.at += bytes;
    return block.at - bytes;
}

// ---- 1. the picture of the sound ----------------------------------------------------------------------------------
typedef struct { const float *pcm; long frames; int rate, n, steps, first; float gain; int *place, edge[BANDS + 1]; float *wave; u16 *pic; } Ear;

// Fourier transform of n samples, eight at once. wave = one turn of the cosine; the sine is the same a quarter later.
static void fft(f8 *re, f8 *im, int n, const float *wave) {
    int len = n;
    for (; len >= 4; len >>= 2) {
        int q = len >> 2, st = n / len;
        for (int j = 0; j < q; j++) {
#define TURN(k) f8 c##k = F(wave[k * j * st]), s##k = F(wave[(k * j * st + 3 * n / 4) & (n - 1)])
            TURN(1); TURN(2); TURN(3);
            for (int i = j; i < n; i += len) {
                f8 *r = re + i, *m = im + i;
                f8 pr = r[0] + r[2 * q], pi = m[0] + m[2 * q], mr = r[0] - r[2 * q], mi = m[0] - m[2 * q];
                f8 qr = r[q] + r[3 * q], qi = m[q] + m[3 * q], nr = r[q] - r[3 * q], ni = m[q] - m[3 * q];
                f8 xr = pr - qr, xi = pi - qi;
                r[0] = pr + qr; m[0] = pi + qi;
                r[q] = xr * c2 + xi * s2; m[q] = xi * c2 - xr * s2;
                xr = mr + ni; xi = mi - nr;
                r[2 * q] = xr * c1 + xi * s1; m[2 * q] = xi * c1 - xr * s1;
                xr = mr - ni; xi = mi + nr;
                r[3 * q] = xr * c3 + xi * s3; m[3 * q] = xi * c3 - xr * s3;
            }
        }
    }
    if (len == 2) for (int i = 0; i < n; i += 2) {
        f8 a = re[i], b = re[i + 1]; re[i] = a + b; re[i + 1] = a - b;
        a = im[i]; b = im[i + 1]; im[i] = a + b; im[i + 1] = a - b;
    }
}

// Sixteen steps of the picture. Each of the eight lanes carries two windows, one as the real and one as the imaginary part.
static void sixteen(void *ear, int part) {
    const Ear *e = ear;
    const int n = e->n, t0 = (e->first + part) * 16;
    int at[16];
    for (int i = 0; i < 16; i++) at[i] = (int)((int64_t)(t0 + i) * e->rate / 100 - (int64_t)t0 * e->rate / 100);
    long from = (long)((int64_t)t0 * e->rate / 100) - n / 2;
    f8 re[n], im[n];
    float mono[at[15] + n + 8];
    for (int i = 0; i < at[15] + n; i++) {
        long f = from + i;
        float x = f >= 0 && f < e->frames ? (e->pcm[2 * f] + e->pcm[2 * f + 1]) * .5f : 0;
        mono[i] = x > -8 && x < 8 ? x : 0;                   // also what is no number at all
    }
    for (int i = 0; i < n; i++) {
        const float *x = mono + i;
        f8 w = F(.5f - .5f * e->wave[i]);
        re[i] = _mm256_setr_ps(x[at[0]], x[at[2]], x[at[4]], x[at[6]], x[at[8]], x[at[10]], x[at[12]], x[at[14]]) * w;
        im[i] = _mm256_setr_ps(x[at[1]], x[at[3]], x[at[5]], x[at[7]], x[at[9]], x[at[11]], x[at[13]], x[at[15]]) * w;
    }
    fft(re, im, n, e->wave);
    for (int b = 0; b < BANDS; b++) {
        f8 even = F(0), odd = F(0), size = F(e->gain * 31.25f / 2 * 2048 / n / (e->edge[b + 1] - e->edge[b]));
        for (int k = e->edge[b]; k < e->edge[b + 1]; k++) {  // the two windows apart: even and odd part of the spectrum
            int i = e->place[k], j = e->place[n - k];
            f8 ar = re[i] + re[j], ai = im[i] - im[j], br = im[i] + im[j], bi = re[j] - re[i];
            even += _mm256_sqrt_ps(ar * ar + ai * ai); odd += _mm256_sqrt_ps(br * br + bi * bi);
        }
        int v[2][8];
        _mm256_storeu_si256((void *)v[0], _mm256_cvtps_epi32(vmin(vlog(even * size + 1.f) * (float)FINE, F(65535))));
        _mm256_storeu_si256((void *)v[1], _mm256_cvtps_epi32(vmin(vlog(odd * size + 1.f) * (float)FINE, F(65535))));
        for (int i = 0; i < 16 && t0 + i < e->steps; i++) e->pic[(size_t)(t0 + i) * BANDS + b] = (u16)v[i & 1][i >> 1];
    }
}

// How loud is the song where it is loud? Pieces of 10 ms, every eighth: 90 % are softer than this.
static float loudness(const float *pcm, long frames, int rate) {
    const int hop = rate / 100, n = (int)(frames / hop / 8);
    float *power = room((size_t)n * 4);
    for (int i = 0; i < n; i++) {
        const float *p = pcm + (int64_t)i * 16 * hop;
        for (int k = 0; k < hop; k++) { const float x = p[2 * k] + p[2 * k + 1]; if (x > -16 && x < 16) power[i] += x * x; }
        power[i] = root(power[i] / (4 * hop));
    }
    return share_of(power, n, .9f);
}

static u16 *picture(const float *pcm, long frames, int rate, int *steps) {
    Ear e = { pcm, frames, rate, 512, (int)((int64_t)frames * 100 / rate) + 1, 0, 1, 0, { 1 }, 0, 0 };
    e.gain = min1(300, .27f / (loudness(pcm, frames, rate) + 1e-9f));        // a soft master is heard as if it were as loud as others
    while (e.n < 4096 && e.n * 22 < rate) e.n *= 2;          // 1024 samples up to 22 kHz, 2048 up to 45 kHz ..
    if (rate <= 60000 && e.n > 2048) e.n = 2048;
    e.place = room((size_t)e.n * 4); e.wave = room((size_t)e.n * 4); e.pic = room((size_t)e.steps * BANDS * 2);
    for (int k = 0; k < e.n; k++) {
        e.wave[k] = sine((u32)k * (u32)(0x100000000 / e.n) + 0x40000000);
        int len = e.n, digits = k, p = 0;                    // the transform leaves its results in another order: k read backwards, two bits at a time
        for (; len >= 4; len >>= 2, digits >>= 2) p += ((digits & 1) << 1 | (digits >> 1 & 1)) * (len >> 2);
        e.place[k] = p + (len == 2 ? digits & 1 : 0);
    }
    for (int b = 1; b <= BANDS; b++) {                       // 30 Hz to 16 kHz in even steps to the ear
        int k = round_(30 * power2(b * (9.0588937f / BANDS)) * e.n / rate);
        if (k <= e.edge[b - 1]) k = e.edge[b - 1] + 1;
        if (k > e.n / 2) k = e.n / 2;
        e.edge[b] = k;
    }
    enum { AT_ONCE = 128 };                                  // the picture on the screen needs the cores, too: let go of them every 20 s of sound
    for (const int all = (e.steps + 15) / 16; e.first < all; e.first += AT_ONCE) par_for(all - e.first < AT_ONCE ? all - e.first : AT_ONCE, sixteen, &e);
    *steps = e.steps;
    return e.pic;
}

// ---- 2. attacks ---------------------------------------------------------------------------------------------------
// Five groups of bands: how much louder than 30 ms ago, compared with what is usual within three seconds to either side.
// curve: five numbers a step, 24 = one spread above the usual. The sum of the five, 64 = one spread, comes back.
static int *attacks(const u16 *pic, int n, signed char *curve) {
    static const u8 from[CURVES + 1] = { 0, 6, 16, 34, 48, 64 };
    int *sum = room((size_t)n * 4);
    float *x = room((size_t)n * 4), *spread = room((size_t)n * 4), *all = room((size_t)n * 4);
    for (int c = 0; c < CURVES; c++) {
        enum { NEAR = 300 };
        int64_t s = 0, q = 0;
        for (int t = 3; t < n; t++) {
            int v = 0;
            const u16 *now_ = pic + (size_t)t * BANDS, *old = now_ - 3 * BANDS;
            for (int b = from[c]; b < from[c + 1]; b++) if (now_[b] > old[b]) v += now_[b] - old[b];
            sum[t] = v;
        }
        for (int t = 0; t < 3 && t < n; t++) sum[t] = 0;
        for (int t = 0; t < NEAR && t < n; t++) s += sum[t], q += (int64_t)sum[t] * sum[t];
        for (int t = 0; t < n; t++) {                        // mean and spread of steps t - 300 .. t + 300
            int in = t + NEAR, out = t - NEAR - 1, a = out < 0 ? 0 : out + 1, z = in >= n ? n : in + 1;
            if (in < n) s += sum[in], q += (int64_t)sum[in] * sum[in];
            if (out >= 0) s -= sum[out], q -= (int64_t)sum[out] * sum[out];
            double m = (double)s / (z - a);
            x[t] = (float)(sum[t] - m);
            spread[t] = root(max1(0, (float)((double)q / (z - a) - m * m)));
        }
        float least = max1(.25f * share_of(spread, n, .9f), .03f * FINE * (from[c + 1] - from[c]));
        for (int t = 0; t < n; t++) x[t] = min1(4, max1(-1.5f, x[t] / max1(spread[t], least)));
        for (int t = 0; t < n; t++) {                        // the largest of three: a step early or late does not matter
            float v = max1(x[t], max1(x[t ? t - 1 : 0], x[t < n - 1 ? t + 1 : t]));
            all[t] += v;
            curve[t * CURVES + c] = (signed char)round_(v * 24);
        }
    }
    for (int t = 0; t < n; t++) sum[t] = round_(all[t] * 64);
    return sum;
}

// ---- 3. the beats -------------------------------------------------------------------------------------------------
// All lengths of a beat from 28 to 109 steps (214 to 55 a minute) at every step: the best sum of attacks of a row of beats that ends here
// with this length. The length may change from beat to beat, but that costs.
enum { LEAST = 28, MOST = 109, LENGTHS = MOST - LEAST + 1 };
static int beat_path(const int *o, int n, int *beat) {
    u8 *back = room((size_t)n * LENGTHS);
    int (*w)[LENGTHS] = room(sizeof(int[LENGTHS]) * 128), cost[LENGTHS], taste[LENGTHS], best = -2000000000, bt = 0, bp = 0, count = 0;
    for (int j = 0; j < LENGTHS; j++) {
        float p = j + LEAST, u = 1 / (2 * p + 1), l = log_2(50 / p);
        cost[j] = round_(400 * 64 * 2 * u * (1 + u * u / 3));          // 400 ln((p + 1) / p)
        taste[j] = round_(64 * (-3 - 4 * l * l));
    }
    for (int t = 0; t < n; t++) {
        int *v = w[t & 127];
        u8 *g = back + (size_t)t * LENGTHS;
        for (int j = 0; j < LENGTHS; j++) {
            int p = j + LEAST;
            v[j] = o[t];
            if (t >= p) v[j] += w[(t - p) & 127][j] + round_(.3 * o[t - p + (p + 1) / 2]) + taste[j];
            if (t >= n - p && v[j] > best) best = v[j], bt = t, bp = j;
            g[j] = (u8)j;
        }
        for (int j = 1; j < LENGTHS; j++) if (v[j - 1] - cost[j - 1] > v[j]) v[j] = v[j - 1] - cost[j - 1], g[j] = g[j - 1];
        for (int j = LENGTHS - 2; j >= 0; j--) if (v[j + 1] - cost[j] > v[j]) v[j] = v[j + 1] - cost[j], g[j] = g[j + 1];
    }
    for (;;) {
        beat[count++] = bt;
        if (bt < LEAST + bp) break;
        bt -= LEAST + bp;
        bp = back[(size_t)bt * LENGTHS + bp];
    }
    for (int i = 0, k = count - 1; i < k; i++, k--) { int s = beat[i]; beat[i] = beat[k]; beat[k] = s; }
    return count;
}

// ---- 4. one steady grid? ------------------------------------------------------------------------------------------
// Music made with machines has one exact tempo. The attack curve is turned with the frequency of half notes, beats, eighths and
// sixteenths in pieces of 5 s; only the exact tempo lets all pieces point the same way.
typedef struct { float re, im; } Wave;
enum { PIECE = 512, SETS = 4 };
static double part_(double x) { x -= (double)(int64_t)x; return x < 0 ? x + 1 : x; }
static Wave turn(double turns) {                             // e^(-2 pi i turns)
    u32 p = (u32)(int64_t)(-part_(turns) * 4294967296.);
    return (Wave){ sine(p + 0x40000000), sine(p) };
}
static Wave times(Wave a, Wave b) { return (Wave){ a.re * b.re - a.im * b.im, a.re * b.im + a.im * b.re }; }
static float size(Wave a) { return sqrt1(a.re * a.re + a.im * a.im); }

typedef struct { double f, phase; float hold[SETS], near, same, quarter; } Grid;    // beats per step, where the first one lies; how well the pieces hold together

// Tries f + j * step for j = -reach .. reach (all near f, or the pieces blur) and keeps what is better than *best.
static double comb(const int *o, int n, double f, double step, int reach, float *best, Wave (*w)[SETS], Grid *g) {
    static const float mul[SETS] = { .5f, 1, 2, 4 }, weight[SETS] = { .4f, 1, .9f, .7f };
    const int pieces = (n + PIECE - 1) / PIECE;
    float mean = 0;
    double found = 0;
    for (int t = 0; t < n; t++) mean += (float)o[t] / n;
    for (int i = 0; i < pieces; i++) for (int k = 0; k < SETS; k++) {
        Wave s = { 0, 0 }, r = { 1, 0 }, d = turn(f * mul[k]);
        for (int t = i * PIECE; t < n && t < (i + 1) * PIECE; t++) { float v = o[t] - mean; s.re += v * r.re; s.im += v * r.im; r = times(r, d); }
        w[i][k] = s;
    }
    for (int j = -reach; j <= reach; j++) {
        float all = 0;
        for (int k = 0; k < SETS; k++) {
            Wave s = { 0, 0 }, two = s;
            float parts = 0;
            for (int i = 0; i < pieces; i++) {
                Wave x = times(w[i][k], turn((f + j * step) * mul[k] * i * PIECE));
                s.re += x.re; s.im += x.im; two.re += x.re; two.im += x.im;
                if (i & 1 || i == pieces - 1) { parts += size(two); two = (Wave){ 0, 0 }; }
            }
            if (!reach) g->hold[k] = size(s) / (parts + 1e-9f);
            all += weight[k] * size(s);
        }
        if (all > *best) *best = all, found = f + j * step;
    }
    return found;
}

static void steady(const int *o, int n, double f, Grid *g) {
    Wave (*w)[SETS] = room((size_t)(n / PIECE + 1) * sizeof *w);
    float best = -1, fold[128] = { 0 }, top = -1;
    double from = f, step = .25 / n;
    for (int k = -8; k <= 8; k++) {                          // 2 % to either side, then finer
        double x = comb(o, n, from * (1 + k * .0025), step, (int)(.00125 * from / step) + 1, &best, w, g);
        if (x > 0) f = x;
    }
    best = -1; f = comb(o, n, f, .02 / n, 14, &best, w, g);
    best = -1; f = comb(o, n, f, .002 / n, 14, &best, w, g);
    double whole = round_(f * 6000), off = (whole / 6000 - f) * n;
    if (off < .12 && off > -.12) f = whole / 6000;           // people like whole numbers: less than an eighth of a beat away at the end of the song
    best = -1; comb(o, n, f, 0, 0, &best, w, g);
    // all beats on top of each other, in 128 parts: the highest place
    for (int t = 0; t < n; t++) if (o[t] > 0) fold[(int)(part_(t * f) * 128)] += (float)o[t];
    int peak = 0;
    float flat[128];
    for (int k = 0; k < 128; k++) {
        flat[k] = 0;
        for (int j = -3; j <= 3; j++) flat[k] += fold[(k + j) & 127] * (4 - (j < 0 ? -j : j));
        if (flat[k] > top) top = flat[k], peak = k;
    }
    float a = flat[(peak - 1) & 127], z = flat[(peak + 1) & 127];
    g->phase = part_((peak + .5 + .5 * (a - z) / (a - 2 * top + z - 1e-9)) / 128);
    g->f = f;
}

// ---- 5. ten numbers for every beat, and what they say about the one -------------------------------------------------
enum { NUMBERS = 10, SIDES = 3, EIGHT = 8 };
static const signed char weight[2 * SIDES + 1][NUMBERS] = {     // in 1/20
    { -1,  2,  2,  0, -3,  7, -5,  1,  3,  1 }, { -5, -2,  0, -1, -2, -7,  2, -7, -3,  1 }, { -2, -1, -2,  2, -2,  3, -7,  4,  2, -2 },
    { 10,  0,  1, -2, 15, -5, 14,  2, -2, -3 },
    { -4,  3,  1,  0, -9,  8,-11,  1, -1,  7 }, { -3, -1,  1, -1, -3, -7,  3, -9, -1, -6 }, {  2, -2, -2,  1,  1,  3, -4,  7,  3,  1 } };

typedef struct {
    const u16 *pic; int steps; signed char *curve; int *o; float (*tone)[48];
    float *rise[EIGHT], *loud[EIGHT];                        // attack and loudness of eight groups of bands, measured by what is usual in this song
} Sound;

static float product(const float *a, const float *b, int n) { float s = 0; for (int i = 0; i < n; i++) s += a[i] * b[i]; return s; }

static void groups(Sound *q) {
    static const u8 e[EIGHT + 1] = { 0, 8, 17, 29, 36, 41, 46, 53, 60 };
    const int n = q->steps;
    for (int g = 0; g < EIGHT; g++) {
        float *l = q->loud[g] = room((size_t)n * 4), *r = q->rise[g] = room((size_t)n * 4), unit = 1.f / (FINE * (e[g + 1] - e[g]));
        double s = 0, sq = 0;
        for (int t = 0; t < n; t++) {
            const u16 *p = q->pic + (size_t)t * BANDS;
            int v = 0, up = 0;
            for (int b = e[g]; b < e[g + 1]; b++) { v += p[b]; if (t >= 3 && p[b] > p[b - 3 * BANDS]) up += p[b] - p[b - 3 * BANDS]; }
            l[t] = v * unit; r[t] = up * unit;
            s += l[t]; sq += l[t] * l[t];
        }
        s /= n;
        float scale = 1 / (root(max1(0, (float)(sq / n - s * s))) + .05f), usual = 1 / (share_of(r, n, .98f) + 1e-3f);
        for (int t = 0; t < n; t++) l[t] = (l[t] - (float)s) * scale, r[t] = min1(1.5f, r[t] * usual);
    }
}

// beat = steps with fraction, n of them. num = the ten numbers, mean = how loud every band is during the beat
typedef float Ten[NUMBERS];
static void numbers(const Sound *q, const float *beat, int n, Ten *num, float (*mean)[BANDS]) {
    const int steps = q->steps;
    float (*tone)[48] = q->tone;
    for (int i = 0; i < n; i++) {
        float next = i < n - 1 ? beat[i + 1] : 2 * beat[i] - beat[i ? i - 1 : 0], len = next - beat[i];
        int t0 = round_(beat[i]), t1 = round_(next), half = round_(beat[i] + len * .5f), fourth = round_(beat[i] + len * .25f);
        if (t0 < 0) t0 = 0;                                  // the first beat may lie a moment before the file
        if (t0 > steps - 1) t0 = steps - 1;
        if (t1 <= t0) t1 = t0 + 1;
        if (t1 > steps) t1 = steps;
        if (half <= t0) half = t0 + 1;
        if (fourth <= t0) fourth = t0 + 1;
        if (half > t1) half = t1;
        if (fourth > t1) fourth = t1;
        f8 sum[8];
        for (int j = 0; j < 8; j++) sum[j] = F(0);
        for (int t = t0; t < t1; t++) for (int j = 0; j < 8; j++)
            sum[j] += _mm256_cvtepi32_ps(_mm256_cvtepu16_epi32(_mm_load_si128((const __m128i *)(q->pic + (size_t)t * BANDS) + j)));
        for (int j = 0; j < 8; j++) _mm256_storeu_ps(mean[i] + 8 * j, sum[j] * (1.f / FINE / (t1 - t0)));
        for (int g = 0; g < EIGHT; g++) {
            float top = 0, v = 0;
            for (int t = t0 - 4; t <= t0 + 4; t++) if (t >= 0 && t < steps) top = max1(top, q->rise[g][t]);
            num[i][g < 2 ? 0 : g < 3 ? 1 : g < 6 ? 2 : 3] += top;
            for (int t = t0; t < (g < 2 ? half : fourth); t++) v += q->loud[g][t];
            if (g < 2) num[i][4] += v / 2 / (half - t0); else num[i][5] += v / 6 / (fourth - t0);
        }
        for (int b = 0; b < 45; b++) {                       // colour: how far each band stands out of its neighbours
            float s = 0;
            for (int k = -2; k <= 2; k++) s += mean[i][5 + (b + k < 0 ? 0 : b + k > 44 ? 44 : b + k)];
            tone[i][b] = mean[i][5 + b] - s / 5;
        }
    }
    for (int i = 1; i < n; i++) for (int k = 0; k < 4; k++) {
        int w = k < 3 ? 1 << k : 4, a = i - w < 0 ? 0 : i - w, z = i + w > n ? n : i + w;
        float before[BANDS] = { 0 }, after[BANDS] = { 0 }, d = 0;
        const int m = k < 3 ? 45 : BANDS;
        for (int j = a; j < z; j++) { float *x = j < i ? before : after; const float *y = k < 3 ? tone[j] : mean[j]; for (int b = 0; b < m; b++) x[b] += y[b]; }
        if (k < 3) num[i][6 + k] = 1 - product(before, after, m) / root(product(before, before, m) * product(after, after, m) + 1e-6f);
        else { for (int b = 0; b < m; b++) { float x = before[b] / (i - a) - after[b] / (z - i); d += x * x; } num[i][9] = root(d / BANDS); }
    }
}
// out[i] = log odds that beat i is a one; average = the mean of each of the ten numbers
static void ones(const Ten *num, int n, float *out, float *average) {
    for (int i = 0; i < n; i++) out[i] = -1.55f;
    for (int k = 0; k < NUMBERS; k++) {
        double s = 0, q = 0;
        for (int i = 0; i < n; i++) s += num[i][k], q += num[i][k] * num[i][k];
        s /= n;
        average[k] = (float)s;
        float unit = 1 / (root(max1(0, (float)(q / n - s * s))) + .05f);
        for (int i = 0; i < n; i++) {
            float v = min1(3, max1(-3, (num[i][k] - (float)s) * unit)) / 20;
            for (int j = -SIDES; j <= SIDES; j++) if (i - j >= 0 && i - j < n) out[i - j] += v * weight[j + SIDES][k];
        }
    }
}

// Songs change on the one. Adds to the odds how far the change between the 8 beats before and the 8 after stands out from the beats
// around; altogether not more than 20, for a fill that comes back every 8 bars is one witness, not twenty.
static void turning_points(const float (*mean)[BANDS], int n, float *odds) {
    enum { K = 8 };
    float *d = (float *)room((size_t)(n + 6) * 4) + 3, *extra = room((size_t)n * 4), spread = 0, middle = 0, all = 0;
    for (int i = 1; i < n; i++) {
        const int a = i < K ? i : K, z = n - i < K ? n - i : K;
        float s = 0;
        for (int j = 0; j < BANDS; j += 8) {
            f8 x = F(0), y = F(0);
            for (int b = i - a; b < i; b++) x += _mm256_loadu_ps(mean[b] + j);
            for (int b = i; b < i + z; b++) y += _mm256_loadu_ps(mean[b] + j);
            x = x * (1.f / a) - y * (1.f / z); x = x * x;
            for (int b = 0; b < 8; b++) s += x[b];
        }
        d[i] = root(s / BANDS * (a < z ? a : z) / K);
        middle += d[i] / n; spread += d[i] * d[i] / n;
    }
    spread = 8 / (root(max1(0, spread - middle * middle)) + .02f);
    for (int i = 0; i < n; i++) {
        float near = max1(max1(max1(d[i - 1], d[i + 1]), max1(d[i - 2], d[i + 2])), max1(d[i - 3], d[i + 3]));
        all += extra[i] = min1(4, max1(0, d[i] - near) * spread);
    }
    for (int i = 0; i < n; i++) odds[i] += extra[i] * min1(1, 20 / (all + 1e-9f));
}

// The way through the bars. States: beat 1..3 of three, 1..4 of four. The ones earn what `odds` says; a bar of another length costs.
static void bar_path(const float *odds, int n, u8 *metre, u8 *place) {
    enum { STATES = 7 };
    static const u8 len[STATES] = { 3, 3, 3, 4, 4, 4, 4 }, pos[STATES] = { 0, 1, 2, 0, 1, 2, 3 };
    float v[STATES] = { -3, -3, -3 }, w[STATES];
    u8 (*from)[STATES] = room((size_t)(n + 1) * STATES);
    for (int i = 0; i < n; i++) {
        for (int s = 0; s < STATES; s++) w[s] = v[s] + (pos[s] ? 0 : odds[i]);
        for (int s = 0; s < STATES; s++) {
            float best = -1e18f;
            for (int r = 0; r < STATES; r++) {
                float c = len[r] == len[s] && pos[s] == (pos[r] + 1) % len[s] ? w[r]
                        : !pos[s] && pos[r] == len[r] - 1 ? w[r] - 16
                        : !pos[s] || r == s ? w[r] - 24 : -1e18f;
                if (c > best) best = c, from[i + 1][s] = (u8)r;
            }
            v[s] = best;
        }
    }
    int s = 0;
    for (int r = 1; r < STATES; r++) if (v[r] > v[s]) s = r;
    for (int i = n; i > 0; i--) s = from[i][s], metre[i - 1] = len[s], place[i - 1] = pos[s];
}

// ---- 6. which of the candidates? ------------------------------------------------------------------------------------
// The path and the grid may both lie beside what a listener would clap: half a beat off, twice or half as fast. Each way of counting
// gets some numbers: what the attacks do on the beat and between, whether beats take turns, how fast it is, how clear the ones are.
enum { FEATS = 43 };
static const signed char pick[FEATS] = {                     // in 1/32
    9, -9, -10, 19, 0,   -11, -12, 9, -2, 9,   -15, -15, 26, 21, -34,   -24,   // five curves: on the beat, half way, at the quarters; at the thirds
    31, 19, -10, 6,   48, -59,                            // taking turns: snare against kick, all, bass, hats; tempo, its square
    81, 73, 38, 33, -85, 32, 86, -21, 22, 4,   23, 10, 19, 4, 89,                   // the ten numbers; how clear the ones are
    2, 10,   15, 22, -14, -25 };                      // the grid, the grid moved by a quarter; how the low end falls after the beat, after the half
static float judge(const Sound *q, const float *beat, int n, int kind, float *odds, Ten *num, float (*mean)[BANDS], float *f) {
    const int steps = q->steps, k = n < 16 ? n & ~1 : 16;
    float line[4][16] = { { 0 } }, sum[4] = { 0 }, usual[4] = { 0 };
    static const float at[6] = { 0, .5f, .25f, .75f, 1 / 3.f, 2 / 3.f };
    for (int i = 0; i < FEATS; i++) f[i] = 0;
#define CURVE(t, c) q->curve[((t) < 0 ? 0 : (t) >= steps ? steps - 1 : (t)) * CURVES + (c)]
    for (int i = 0; i < n; i++) {
        float len = i < n - 1 ? beat[i + 1] - beat[i] : beat[i] - beat[i - 1];
        for (int p = 0; p < 6; p++) { int t = round_(beat[i] + at[p] * len); for (int c = 0; c < CURVES; c++) f[p > 3 ? 15 : (p > 1 ? 2 : p) * CURVES + c] += CURVE(t, c) / (24.f * n) * (p > 3 ? .1f : p > 1 ? .5f : 1); }
    }
    for (int pass = 0; pass < 2; pass++) for (int i = 0; i < n; i++) {       // do they take turns? kick against snare, everything, bass, hats
        int t = round_(beat[i]);
        float v[4] = { (CURVE(t, 1) + CURVE(t, 2) + CURVE(t, 3)) / 72.f - CURVE(t, 0) / 16.f, 0, CURVE(t, 0) / 24.f, CURVE(t, 4) / 24.f };
        for (int c = 0; c < CURVES; c++) v[1] += CURVE(t, c) / 120.f;
        for (int j = 0; j < 4; j++) {
            if (!pass) { usual[j] += v[j] / n; continue; }
            float u = (v[j] - usual[j]) * (i & 1 ? -1 : 1);
            sum[j] += u - line[j][i % k]; line[j][i % k] = u;
            if (i >= k - 1) f[16 + j] += (sum[j] < 0 ? -sum[j] : sum[j]) / k / (n - k + 1);
        }
    }
    float len = (beat[n - 1] - beat[0]) / (n - 1), l = log_2(50 / len);
    f[20] = l; f[21] = l * l;
    for (int i = 0; i < n; i++) for (int j = 0; j < NUMBERS; j++) num[i][j] = 0;
    numbers(q, beat, n, num, mean);
    ones(num, n, odds, f + 22);
    for (int m = 3; m < 5; m++) {                            // how far do the ones stand out, with bars of three, of four?
        float s[4] = { 0 }, a = -1e9f, z = -1e9f;
        for (int i = 0; i < n; i++) s[i % m] += odds[i] / (n / m + 1);
        for (int j = 0; j < m; j++) if (s[j] > a) z = a, a = s[j]; else if (s[j] > z) z = s[j];
        f[26 + 2 * m] = a; f[27 + 2 * m] = a - z;            // 32, 33: three; 34, 35: four
    }
    for (int i = 0; i < n; i++) f[36] += odds[i] > 0 ? 1.f / n : 0;
    f[37] = kind >= 5; f[38] = kind >= 10;
    for (int i = 0; i < n; i++) {                            // a kick dies away at once, a note of the bass stays: how much does the low end fall, after the beat and after the half?
        float gap = i < n - 1 ? beat[i + 1] - beat[i] : beat[i] - beat[i - 1];
        for (int p = 0; p < 2; p++) {
            int a = round_(beat[i] + p * .5f * gap) + 4, z = round_(beat[i] + p * .5f * gap + .4f * gap);
            if (a >= 0 && z < steps) for (int j = 0; j < 2; j++) f[39 + 2 * p + j] += (q->loud[j][a] - q->loud[j][z]) / n;
        }
    }
    float score = 0;
    for (int i = 0; i < FEATS; i++) score += f[i] * pick[i] / 32;
    return score;
}

// ---- the whole of it ----------------------------------------------------------------------------------------------
// The ways of counting that are compared: as found, off the beat, twice as fast, half as fast (two ways), a quarter off (two ways)
static int recount(int way, const float *from, int n, float *to) {
    int m = 0;
    for (int i = 0; i < n; i++) {
        float len = i < n - 1 ? from[i + 1] - from[i] : 0;
        if (way == 0 || way == 2 || (way == 3 && !(i & 1)) || (way == 4 && (i & 1))) to[m++] = from[i];
        if (len > 0 && way) if (way < 3 || way > 4) to[m++] = from[i] + len * (way < 3 ? .5f : way == 5 ? .25f : .75f);
    }
    return m;
}

// ---- 7. parts: where does the song change, and what is each part? ------------------------------------------------------
enum { GROUPS = 14, COLOURS = 45, LONGEST_PART = 40, TELL = 2 * GROUPS + COLOURS };

// How good is a part of so many bars? People write 8 and 16.
static float taste(int bars) {
    return bars == 8 || bars == 16 ? 0 : bars == 4 ? -.7f : bars == 12 ? -.5f : bars == 24 ? -.3f : bars == 32 ? -.2f : !(bars & 1) ? -1.2f : bars > 3 ? -1.8f : -2.5f;
}
static float spread_of(const float *x, int n, int step, float *mean) {
    double s = 0, q = 0;
    for (int i = 0; i < n; i++) s += x[i * step], q += (double)x[i * step] * x[i * step];
    *mean = (float)(s /= n);
    return root(max1(0, (float)(q / n - s * s)));
}
// brings the values between their 5 % and 95 % places to 0..1
static void even_out(float *x, int n) {
    float low = 1e9f;
    for (int i = 0; i < n; i++) low = min1(low, x[i]);
    for (int i = 0; i < n; i++) x[i] -= low;
    float a = share_of(x, n, .05f), z = share_of(x, n, .95f);
    for (int i = 0; i < n; i++) x[i] = min1(1, max1(0, (x[i] - a) / (z - a + 1e-6f)));
}

static void parts(const Sound *q, Heard *h) {
    static const u8 e[GROUPS + 1] = { 0, 4, 8, 12, 18, 24, 31, 34, 37, 39, 42, 46, 50, 55, 60 };
    const int n = h->bars, steps = q->steps;
    if (n < 2) return;
    float (*x)[TELL] = room((size_t)n * sizeof *x), *bass = room((size_t)n * 4), *full = room((size_t)n * 4), *hits = room((size_t)n * 4), *hiss = room((size_t)n * 4), *snap = room((size_t)(n + 1) * 4);
    // 1. every bar in numbers: loudness and attacks of 14 groups of bands, colour
    for (int i = 0; i < n; i++) {
        float mean[BANDS], end = i < n - 1 ? h->bar[i + 1] : 2 * h->bar[i] - h->bar[i - 1];
        int a = round_(h->bar[i] * 100), z = round_(end * 100);
        if (a > steps - 2) a = steps - 2;
        if (a < 0) a = 0;
        if (z > steps) z = steps;
        if (z <= a) z = a + 1;
        for (int b = 0; b < BANDS; b++) { int s = 0; for (int t = a; t < z; t++) s += q->pic[(size_t)t * BANDS + b]; mean[b] = (float)s / FINE / (z - a); }
        for (int g = 0; g < GROUPS; g++) {
            int up = 0, w = (e[g + 1] - e[g]) * FINE;
            for (int b = e[g]; b < e[g + 1]; b++) x[i][g] += mean[b] / (e[g + 1] - e[g]);
            for (int t = a < 3 ? 3 : a; t < z; t++) { int d = 0; for (int b = e[g]; b < e[g + 1]; b++) d += q->pic[(size_t)t * BANDS + b] - q->pic[(size_t)(t - 3) * BANDS + b]; if (d > 0) up += d; }
            x[i][GROUPS + g] = (float)up / w / (z - a);
            full[i] += x[i][g] / GROUPS;
            if (g < 3) bass[i] += x[i][g] / 3;
            if (g > 3) hits[i] += x[i][GROUPS + g] / (GROUPS - 4);
            if (g > 6) hiss[i] += (x[i][g] - 6 * x[i][GROUPS + g]) / (GROUPS - 7);
        }
        for (int b = 0; b < COLOURS; b++) {
            float s = 0;
            for (int k = -2; k <= 2; k++) s += mean[5 + (b + k < 0 ? 0 : b + k > COLOURS - 1 ? COLOURS - 1 : b + k)];
            x[i][2 * GROUPS + b] = mean[5 + b] - s / 5;
        }
    }
    // A build-up is a hiss that swells (loud, but without attacks) and breaks off at the drop: snap = how far it rose and fell
    for (int b = 4; b < n; b++) {
        float before = 0, after = (hiss[b] + hiss[b + 1 < n ? b + 1 : b]) / 2;
        int many = 0;
        for (int i = b < 8 ? 0 : b - 8; i <= b - 4; i++) before += hiss[i], many++;
        snap[b] = max1(0, hiss[b - 1] - max1(before / many, after));
    }
    // what happens again and again is no build-up: take off what the fifth strongest has (more in long mixes)
    float usual_snap = 1e9f;
    for (int rank = n / 32 + 5; rank; rank--) {
        float next = 0;
        for (int b = 0; b < n; b++) if (snap[b] < usual_snap) next = max1(next, snap[b]);
        usual_snap = next;
    }
    for (int b = 0; b < n; b++) snap[b] = min1(1.5f, max1(0, snap[b] - usual_snap));
    even_out(bass, n); even_out(full, n); even_out(hits, n);
    // 2. news[b] = how much is different after bar line b, compared with the bar lines around it
    float *news = room((size_t)(n + 1) * 4), *one = room((size_t)(n + 1) * 4), *all = room((size_t)(n + 1) * 4), unused;
    for (int set = 0; set < 3; set++) {
        const int from = set * GROUPS, many = set < 2 ? GROUPS : COLOURS;
        float dev[COLOURS], mid[COLOURS], usual = 0;
        for (int j = 0; j < many; j++) dev[j] = spread_of(&x[0][from + j], n, TELL, mid + j), usual += dev[j] / many;
        for (int i = 0; i < n; i++) for (int j = 0; j < many; j++) x[i][from + j] = (x[i][from + j] - mid[j]) / (dev[j] + .3f * usual + 1e-3f) / root(many);
        for (int b = 1; b < n; b++) {
            one[b] = 0;
            for (int k = 2; k <= 4; k += 2) {
                int a = b < k ? b : k, z = n - b < k ? n - b : k;
                float s = 0;
                for (int j = from; j < from + many; j++) {
                    float d = 0;
                    for (int i = b - a; i < b; i++) d += x[i][j] / a;
                    for (int i = b; i < b + z; i++) d -= x[i][j] / z;
                    s += d * d;
                }
                one[b] += s * root((float)(a < z ? a : z) / k);
            }
        }
        float scale = 1 / (spread_of(one + 1, n - 1, 1, &unused) + 1e-9f);
        for (int b = 1; b < n; b++) all[b] += one[b] * scale;
    }
    for (int b = 1; b < n; b++) {
        float s = 0;
        int many = 0;
        for (int i = b - 3; i <= b + 3; i++) if (i > 0 && i < n && i != b) s += all[i], many++;
        news[b] = many ? all[b] - s / many : 0;
    }
    float scale = 1 / (spread_of(news + 1, n - 1, 1, &unused) + 1e-6f);
    // 3. the best way to cut: great news at the cuts, lengths that people write
    float *best = all;
    int *from = room((size_t)(n + 1) * 4), count = 0;
    best[0] = 0;
    for (int j = 1; j <= n; j++) {
        best[j] = -1e18f;
        for (int l = 1; l <= j && l <= LONGEST_PART; l++) {
            float v = best[j - l] + (j == n ? 0 : news[j] * scale + 1.5f * snap[j] + taste(l));
            if (v > best[j]) best[j] = v, from[j] = j - l;
        }
    }
    for (int j = n; j; j = from[j]) count++;
    Part *p = h->part = room((size_t)count * sizeof *p);
    h->parts = count;
    for (int j = n, i = count - 1; j; j = from[j], i--) p[i].bar = from[j], p[i].bars = j - from[j];
    // 4. what is each part?
    float top = 1e-9f, *low = room((size_t)count * 4), *climb = room((size_t)count * 4), most = -1;
    for (int i = 0; i < count; i++) {
        float middle = (p[i].bars - 1) * .5f, s = 0, v = 1e-9f;
        for (int b = 0; b < p[i].bars; b++) {
            const int c = p[i].bar + b;
            low[i] += bass[c] / p[i].bars;
            p[i].power += (.5f * bass[c] + .3f * full[c] + .2f * hits[c]) / p[i].bars;
            s += (b - middle) * (full[c] + hits[c]) / 2; v += (b - middle) * (b - middle);
        }
        climb[i] = s / v * p[i].bars;
        top = max1(top, p[i].power);
    }
    for (int i = 0; i < count; i++) {
        const float w = p[i].power, before = i ? p[i - 1].power : 0, after = i + 1 < count ? p[i + 1].power : 0;
        p[i].better = w - before;
        p[i].kind = w > .8f * top ? PART_FULL : w < .5f * top || low[i] < .35f ? PART_CALM : PART_MIDDLE;
        const float sn = snap[p[i].bar], next = i + 1 < count ? snap[p[i + 1].bar] : 0;
        if ((p[i].kind != PART_FULL && after > w + .15f && climb[i] > .15f) || (next > .6f && after > .7f * top && next > sn)) p[i].kind = PART_BUILD;
        if (i && w > .7f * top && p[i].kind != PART_BUILD && (sn > .6f || (w > before + .12f && low[i] > low[i - 1] + .15f))) p[i].kind = PART_DROP;
        float good = p[i].kind == PART_DROP ? 1 + w + low[i] - low[i - 1] + sn / 2 : p[i].bars > 2 ? w : 0;
        if (good > most) most = good, h->best = i;
    }
}

// ---- 8. levels ------------------------------------------------------------------------------------------------------
// Kick or snare? A kick is low and crack together, a snare is body and crack together: every such peak is a stroke. What hits on the one
// is a kick for the most part, what hits on two and four a snare, what hits on the odd sixteenths neither. How each kind sounds in this
// song (eight groups of bands over 40 ms, and how much the low end grows) then tells for every stroke where it belongs.
enum { KINDS = 3, MARKS = EIGHT + 1 };
static void strokes(const Sound *q, const Heard *h, float *kick, float *snare) {
    const int n = q->steps, sixteenths = h->metre * 4;
    float *hard[2] = { kick, snare }, kind[KINDS][MARKS] = { { 0 } }, spread[MARKS] = { 0 }, count[KINDS] = { 1e-9f, 1e-9f, 1e-9f };
    float *loud = room((size_t)n * 4), *hit = room((size_t)n * 4);       // loud: the low end
    for (int t = 0; t < n; t++) {
        const float crack = q->rise[6][t] + q->rise[7][t];
        kick[t] = root((q->rise[0][t] + q->rise[1][t]) * crack); snare[t] = root(q->rise[2][t] * crack);
        loud[t] = q->loud[0][t] + q->loud[1][t];
    }
    for (int k = 0; k < 2; k++) { float unit = 1 / (share_of(hard[k], n, .99f) + 1e-6f); for (int t = 0; t < n; t++) hard[k][t] = min1(1, hard[k][t] * unit); }
    for (int t = 0; t < n; t++) hit[t] = max1(kick[t], snare[t]);
    for (int pass = 0; pass < 3; pass++) {                   // the averages, how far strokes lie from them, and then all strokes
        for (int t = 6, i = 0; t < n - 6; t++) {
            const float v = hit[t];
            int top = v > .2f;
            for (int j = t - 4; j <= t + 4 && top; j++) if (hit[j] > v || (hit[j] == v && j < t)) top = 0;
            if (!top) { if (pass == 2) kick[t] = snare[t] = 0; continue; }
            float sound[MARKS], far[KINDS] = { 0 };
            for (int g = 0; g < EIGHT; g++) sound[g] = (q->loud[g][t] + q->loud[g][t + 1] + q->loud[g][t + 2] + q->loud[g][t + 3]) / 4;
            const float grown = sound[EIGHT] = (loud[t + 1] + loud[t + 2] + loud[t + 3] + loud[t + 4]) / 4 - (loud[t - 4] + loud[t - 3]) / 2;
            if (pass < 2) {
                const float at = t * .01f - .007f;
                while (i < h->beats - 1 && h->beat[i + 1] <= at) i++;
                if (i >= h->beats - 1 || at < h->beat[i]) continue;
                const float x = (at - h->beat[i]) / (h->beat[i + 1] - h->beat[i]) * 4;
                const int near = round_(x), s = (h->place[i] * 4 + near) % sixteenths, o = !s ? 0 : s & 1 ? 2 : s == 4 || s == sixteenths - 4 ? 1 : -1;
                if (x - near > .25f || near - x > .25f || o < 0) continue;
                count[o] += !pass;
                for (int k = 0; k < MARKS; k++) if (!pass) kind[o][k] += sound[k]; else spread[k] += (sound[k] - kind[o][k]) * (sound[k] - kind[o][k]);
                continue;
            }
            int o = 0;
            for (int j = 0; j < KINDS; j++) { for (int k = 0; k < MARKS; k++) far[j] += (sound[k] - kind[j][k]) * (sound[k] - kind[j][k]) * spread[k]; if (far[j] < far[o]) o = j; }
            if (!h->sure) o = kick[t] < snare[t];            // without a beat nobody knows what sounds how
            snare[t] = o == 1 && v > .3f ? v : 0;
            kick[t] = !o || (o == 1 && grown > .6f * kind[0][EIGHT] && kind[1][EIGHT] > .6f * kind[0][EIGHT]) ? v : 0;     // a kick under every clap
        }
        for (int k = 0; k < MARKS; k++)
            if (!pass) for (int j = 0; j < KINDS; j++) kind[j][k] /= count[j];
            else if (pass == 1) spread[k] = 1 / (spread[k] / (count[0] + count[1] + count[2]) + .03f);
        if (!pass && kind[1][EIGHT] > 1.3f * kind[0][EIGHT] + .1f) for (int k = 0; k < MARKS; k++) { float v = kind[0][k]; kind[0][k] = kind[1][k]; kind[1][k] = v; }     // counted from the wrong beat
    }
    for (int k = 0; k < 2; k++) {                            // the usual stroke of this song is a full one
        int many = 0;
        for (int t = 0; t < n; t++) { if (t < 6 || t >= n - 6) hard[k][t] = 0; if (hard[k][t]) loud[many++] = hard[k][t]; }
        const float unit = .9f / (share_of(loud, many, .5f) + 1e-6f);
        for (int t = 0; t < n; t++) hard[k][t] = min1(1, hard[k][t] * unit);
    }
}

static void levels(const Sound *q, Heard *h) {
    const int n = q->steps;
    float *x = room((size_t)n * 4), *y = room((size_t)n * 4), ring[2] = { 0, 0 };
    for (int i = 0; i < 6; i++) h->level[i] = room((size_t)n);
    // 1. a stroke is there at once and rings for 90 ms
    strokes(q, h, x, y);
    for (int t = 0; t < n; t++) for (int k = 0; k < 2; k++) {
        ring[k] = max1(ring[k] * .8947f, k ? y[t] : x[t]);
        h->level[3 + k][t] = (u8)(ring[k] * 255 + .5f);
    }
    // 2. how loud are bass, body, air, and what sings? Between the quiet and the loud places of this song: a soft master shows as much as a loud one
    static const u8 from[4] = { 0, 17, 57, 30 }, to[4] = { 10, 29, 64, 50 }, where[4] = { 0, 1, 2, 5 };
    static const float keep[4] = { .8947f, .8947f, .8825f, 0 };              // 90, 90, 80 ms
    for (int k = 0; k < 4; k++) {
        float v = 0;
        for (int t = 0; t < n; t++) { int s = 0; for (int b = from[k]; b < to[k]; b++) s += q->pic[(size_t)t * BANDS + b]; x[t] = (float)s; }
        const float low = share_of(x, n, .08f), unit = 1 / (max1(share_of(x, n, .97f) - low, .1f * FINE * (to[k] - from[k])));
        for (int t = 0; t < n; t++) {
            float z = min1(1, max1(0, (x[t] - low) * unit));
            z *= z;
            v = k == 3 ? v + (z - v) * (z > v ? .19f : .0975f) : max1(v * keep[k], z);     // the melody rises and falls slowly: not the drums in between
            h->level[where[k]][t] = (u8)(v * 255 + .5f);
        }
    }
}

// How likely are the beats right, and the bars? Fitted on 2200 pieces; the last number is set so that .5 is the point from which we dare.
enum { SIGNS = 11 };
static const float trust[2][SIGNS + 1] = {
//  strength, over between, rise, same length, sixteenths hold, log length, ahead of second, grid, far from 120, the one stands out, share of ones
    { .80f, 1.72f, .87f, 2.68f, .46f, -.35f, .38f, .59f, 1.45f, 0, 0,   -4.44f },
    { .75f, .31f, -.10f, 1.15f, 1.18f, 0, .28f, 0, -.13f, .63f, 1.57f,   -5.15f } };

static Heard *hear(const u16 *pic, int steps) {
    Heard *h = room(sizeof *h);
    h->steps = steps;
    if (steps < 200) return h;
    Sound q = { pic, steps, room((size_t)steps * CURVES), 0, 0, { 0 }, { 0 } };
    q.o = attacks(pic, steps, q.curve);
    groups(&q);
    int *at = room((size_t)(steps / LEAST + 2) * 4), n = beat_path(q.o, steps, at);
    if (n < 4) return h;
    const size_t most = (size_t)(steps / LEAST + 8) * 2;     // beats
    float *path = room(most * 4), *grid = room(most * 4), *beat = room(most * 4), *best = room(most * 4), *odds = room(most * 4), (*mean)[BANDS] = room(most * sizeof *mean);
    Ten *num = room(most * sizeof *num);
    q.tone = room(most * sizeof *q.tone);
    int count[MOST + 1] = { 0 }, middle = 0, left = n / 2;
    for (int i = 1; i < n; i++) count[at[i] - at[i - 1]]++;
    while ((left -= count[middle]) >= 0) middle++;           // the usual length of a beat
    double sum = 0, many = 0;
    for (int i = 1; i < n; i++) {
        int d = at[i] - at[i - 1];
        if (10 * (d - middle) < middle && 10 * (middle - d) < middle) sum += d, many++;
    }
    Grid g = { 0 };
    steady(q.o, steps, many / sum, &g);
    int near = 0, far = 0, m = 0;
    for (int i = 0; i < n; i++) {
        path[i] = (float)at[i];
        double x = part_(at[i] * g.f - g.phase + .1);
        near += x < .2; far += x >= .5 && x < .7;
        double y = part_((at[i] * g.f - g.phase) * 4 + .24); g.quarter += y < .48 ? 1.f / n : 0;
    }
    g.near = (float)(near > far ? near : far) / n;
    const int row = n > 32 ? 16 : n / 2;                     // rows of 16 beats: how many of them last exactly as long as the grid says?
    for (int i = 0; i + row < n; i++) { double d = at[i + row] - at[i] - row / g.f; g.same += (d < 2.1 && d > -2.1) / (float)(n - row); }
    for (; (m + g.phase) / g.f < steps - 1; m++) grid[m] = (float)((m + g.phase) / g.f);
    float top = -1e9f, second = -1e9f, f[FEATS];
    int won = 0, beats = 0;
    const int machine = steps > 4500 && g.quarter > .785f && g.hold[3] > .79f && g.same > .45f;
    for (int j = 0; j < 12; j++) {
        const int k = (j + 5) % 12, beside = machine && k < 5;   // the grid first; a machine is on the grid unless the path is far better
        int c = k < 5 ? recount(k, path, n, beat) : recount(k - 5, grid, m, beat);
        if (c < 4) continue;
        if (2 * beat[0] - beat[1] > -2) { for (int i = c++; i; i--) beat[i] = beat[i - 1]; beat[0] = 2 * beat[1] - beat[2]; }     // a song may begin with a beat
        float len = (beat[c - 1] - beat[0]) / (c - 1);
        if (len < 26 || len > 150) continue;
        float score = judge(&q, beat, c, k, odds, num, mean, f) - 1.5f * beside;
        if (score > top) { second = top; top = score; won = k; beats = c; float *swap = best; best = beat; beat = swap; }
        else if (score > second && !beside) second = score;
    }
    if (!beats) return h;
    judge(&q, best, beats, won, odds, num, mean, f);
    for (int i = 0; i < beats && beats > 64; i++) odds[i] *= 64.f / beats;     // a loop that repeats a hundred times is one witness, not a hundred
    turning_points(mean, beats, odds);
    u8 *metre = room((size_t)beats);
    h->place = room((size_t)beats);
    bar_path(odds, beats, metre, h->place);
    int three = 0;
    for (int i = 0; i < beats; i++) three += metre[i] == 3;
    h->metre = three * 2 > beats ? 3 : 4;
    h->beats = beats; h->beat = best; h->bar = room((size_t)beats * 4);
    float *step = room((size_t)beats * 4);
    for (int i = 0; i < beats; i++) step[i] = best[i];
    if (won < 5) {
        float last = best[0], x;
        for (int i = 1; i < beats - 1; i++, last = x) x = best[i], best[i] = (last + 2 * x + best[i + 1]) / 4;
    }
    for (int i = 0; i < beats; i++) best[i] = best[i] * .01f - (won < 5 ? .009f : .007f);
    h->steady = won >= 5;
    for (int i = 0; i < beats; i++) if (!h->place[i]) h->bar[h->bars++] = best[i];
    // how sure? A few signs, weighed together
    float strength = 0, between = 0, rise = 0, sum4[4] = { 0 }, one = -1e9f, two = -1e9f, sign[SIGNS];
    for (int c = 0; c < CURVES; c++) strength += f[c] / CURVES, between += (f[5 + c] + f[10 + c]) / (2 * CURVES);
    for (int i = 0; i < beats; i++) {
        int t = round_(step[i]);
        for (int b = 0; b < BANDS && t >= 3 && t < steps; b++) { int d = pic[(size_t)t * BANDS + b] - pic[(size_t)(t - 3) * BANDS + b]; if (d > 0) rise += d; }
        sum4[i % h->metre] += odds[i];
    }
    rise /= (float)beats * BANDS * FINE;
    for (int k = 0; k < h->metre; k++) if (sum4[k] > one) two = one, one = sum4[k]; else if (sum4[k] > two) two = sum4[k];
    sign[0] = strength; sign[1] = strength - between; sign[2] = min1(1, rise); sign[3] = g.same; sign[4] = g.hold[3]; sign[5] = min1(3, log_2(steps / 1000.f)); sign[6] = min1(4, top - second);
    sign[7] = won >= 5; sign[8] = f[20] < 0 ? -f[20] : f[20]; sign[9] = min1(4, (one - two) / 8); sign[10] = f[36];
    float sure[2];
    for (int j = 0; j < 2; j++) {
        sure[j] = trust[j][SIGNS];
        for (int i = 0; i < SIGNS; i++) sure[j] += trust[j][i] * sign[i];
        sure[j] = 1 / (1 + exp1(-sure[j]));
    }
    h->beat_sure = sure[0]; h->bar_sure = min1(sure[0], sure[1]);
    h->sure = h->beat_sure < .5f ? HEARD_NOTHING : h->bar_sure < .5f ? HEARD_BEATS : HEARD_BARS;
    parts(&q, h);
    levels(&q, h);
    return h;
}

// The picture has steps of 10 ms. All beats of a steady grid on top of each other show in steps of 2.5 ms where the attack lies:
// seconds from the beats to it.
static float late(const float *pcm, long frames, int rate, const float *beat, int n) {
    enum { SIDE = 24, REACH = 8, MANY = 2 * SIDE + 3, MOST_BEATS = 1000 };
    const int hop = rate / 400, skip = n / MOST_BEATS + 1;
    float (*e)[MANY] = room((size_t)(n / skip + 1) * sizeof *e), fold[MANY] = { 0 }, best = -1e9f, sum = 1e-9f, off = 0;
    int many = 0, at = 0;
    for (int i = 0; i < n; i += skip) {
        const long from = (long)(beat[i] * (double)rate + .5) - (long)(SIDE + 2) * hop;
        if (from < 0 || from + (long)MANY * hop > frames) continue;
        for (int j = 0; j < MANY; j++) {
            float s = 0;
            for (long k = from + (long)j * hop; k < from + (long)(j + 1) * hop; k++) { float x = pcm[2 * k] + pcm[2 * k + 1]; if (x > -9 && x < 9) s += x * x; }
            e[many][j] = root(s / hop);
        }
        many++;
    }
    const float quiet = 1 / (share_of(e[0], many * MANY, .9f) * .05f + 1e-7f);
    for (int i = 0; i < many; i++) for (int j = MANY - 1; j > 1; j--) fold[j] += max1(0, min1(2, log_2(1 + e[i][j] * quiet) - log_2(1 + e[i][j - 2] * quiet)));
    for (int j = -REACH; j <= REACH; j++) {
        const float *f = fold + SIDE + 2 + j, v = f[-2] + 2 * f[-1] + 3 * f[0] + 2 * f[1] + f[2];
        if (v > best) best = v, at = j;
    }
    for (int j = at - 2; j <= at + 2; j++) { const float v = max1(0, fold[SIDE + 2 + j] - share_of(fold, MANY, .5f)); sum += v; off += v * j; }
    return off / sum * hop / rate;
}

static void sharpen(Heard *h, const float *pcm, long frames, int rate) {
    if (!h->steady || !h->beats) return;
    const float by = late(pcm, frames, rate, h->beat, h->beats);
    for (int i = 0; i < h->beats; i++) h->beat[i] += by;
    for (int i = 0; i < h->bars; i++) h->bar[i] += by;
}

// The result alone, in a block of its own.
static Heard *kept(const Heard *h) {
    const size_t n = (size_t)h->steps, b = (size_t)h->beats, bytes = sizeof *h + 4 * (b + (size_t)h->bars) + (size_t)h->parts * sizeof *h->part + b + 6 * n;
    Heard *k = take(bytes);
    if (!k) return 0;
    *k = *h;
    char *to = (char *)(k + 1);
#define KEEP(what, size) do { const char *from = (const char *)h->what; k->what = (void *)to; for (size_t i = 0; from && i < (size); i++) *to++ = from[i]; } while (0)
    KEEP(beat, 4 * b); KEEP(bar, 4 * (size_t)h->bars); KEEP(part, (size_t)h->parts * sizeof *h->part); KEEP(place, b);
    for (int i = 0; i < 6; i++) KEEP(level[i], n);
    return k;
}

Heard *listen(const float *stereo, long frames, int rate) {
    int steps;
    if (!stereo || rate < 8000 || frames < rate) return 0;
    const size_t bytes = ((size_t)((int64_t)frames * 100 / rate) + 4096) * 448;
    char *all = take(bytes);
    if (!all) return 0;
    block.at = (char *)(((uintptr_t)all + 63) & ~(uintptr_t)63); block.end = all + bytes;
    const u16 *pic = picture(stereo, frames, rate, &steps);
    Heard *h = hear(pic, steps);
    sharpen(h, stereo, frames, rate);
    h = kept(h);
    block.at = block.end = 0;
    give(all);
    return h;
}
