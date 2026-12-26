// letters.c - letters.asm in plain C, one cell and one pixel after the other: easier to read, and the measure for the assembler.
#include "letters.h"
#include <immintrin.h>

enum { WIRE = 5 };                                              // M_WIRE of demo.h

#define mad(a, b, c) __builtin_fmaf(a, b, c)                    // one rounding, as in the assembler
static inline float max2(float a, float b) { return a > b ? a : b; }
static inline float min2(float a, float b) { return a < b ? a : b; }
static inline float dist(float a, float b) { return a > b ? a - b : b - a; }
static inline int step(float light) { return (int)(min2(_mm_cvtss_f32(_mm_sqrt_ss(_mm_set_ss(light))) * (CURVE / 2), CURVE - 1)); }

void letters_choose(const Choose *c) {
    const long row = c->pitch / 4, plane = c->plane / 4;
    for (long i = 0; i < c->cells; i++) {
        // The light of the 15 samples: sums, brightest, darkest, and what of it lies behind everything (z = 0).
        float R[3] = {0}, G[3] = {0}, B[3] = {0}, T[3] = {0}, hi[3] = {0}, lo[3], fam[3] = {0};
        float none[3] = {0}, bR[3] = {0}, bG[3] = {0}, bB[3] = {0}, L[15];
        for (int x = 0; x < 3; x++) {
            lo[x] = 1e9f;
            for (int y = 0; y < 5; y++) {
                long at = i * 3 + x + y * row;
                float r = c->r[at], g = c->g[at], b = c->b[at];
                float l = mad(r, .32f, mad(g, .56f, mad(b, .12f, max2(max2(r, g), b) * .10f)));
                L[y * 3 + x] = l;
                R[x] += r; G[x] += g; B[x] += b; T[x] += l;
                if (l > hi[x]) hi[x] = l, fam[x] = c->m[at];
                lo[x] = min2(lo[x], l);
                if (c->z[at] == 0) none[x] += 1, bR[x] += r, bG[x] += g, bB[x] += b;
            }
        }
        const float n = 1 / 15.f;
        float r = (R[0] + R[1] + R[2]) * n, g = (G[0] + G[1] + G[2]) * n, b = (B[0] + B[1] + B[2]) * n, mean = (T[0] + T[1] + T[2]) * n;
        float br = bR[0] + bR[1] + bR[2], bg = bG[0] + bG[1] + bG[2], bb = bB[0] + bB[1] + bB[2], empty = none[0] + none[1] + none[2];
        float top = hi[0], low = min2(min2(lo[0], lo[1]), lo[2]), family = fam[0];
        if (hi[1] > top) top = hi[1], family = fam[1];
        if (hi[2] > top) top = hi[2], family = fam[2];
        float big = max2(max2(max2(r, g), b), 1e-4f);
        int sky = empty == 15, was = c->letter[i], letter;

        // An outline or a wire runs through the cell: the letter whose shape is closest. The old one stays while it does nearly as well.
        float tone = c->curve[step(mean)];
        int edge = (((empty > 1 && empty < 13) || top - low > (top + .03f) * .80f) && top > .10f) && (!sky || family == WIRE);
        if (edge) {
            float cut = mad(top - low, .42f, low);
            int pattern = 0;
            for (int j = 0; j < 15; j++) pattern |= (L[j] > cut) << j;
            letter = c->shape[pattern];
            const float *a = c->miss + was * 96, *e = c->miss + letter * 96;
            int p = pattern & 31, q = 32 + (pattern >> 5 & 31), s = 64 + (pattern >> 10);
            if (was > 0 && a[p] + a[q] + a[s] - (e[p] + e[q] + e[s]) < 7.5f) letter = was;
            tone = max2(tone, c->curve[CURVE + step(top)]);
            c->held[i] = tone;
        } else {                                                // an even area: a letter as dense as it is bright
            float t = c->held[i];
            if (!(dist(tone, t) < (sky ? .028f : .10f))) t = tone;
            c->held[i] = t;
            int f = (int)family;
            if (sky && f == 0) f = 7;
            letter = c->ramps[f * LEVELS + (int)min2(max2((t + c->grain[i]) * LEVELS, 0), LEVELS - 1)];
        }

        // Ink for the letter, a darker shade of it for the ground. The empty sky is mostly ground: calm behind everything.
        float f, k, lift;
        if (sky) f = 1.9f - max2((tone - .5f) * 1.2f, 0), k = c->curve[2 * CURVE + step(big)] * .80f, lift = .006f;
        else f = mad(tone, 1.22f, .14f) / big, k = .30f, lift = tone * .04f;
        float ir = mad(r, f, lift), ig = mad(g, f, lift), ib = mad(b, f, lift);
        float pr = r * k, pg = g * k, pb = b * k;
        if (!sky) {                                             // where sky shows through, its ground goes on
            float one = 1 / max2(empty, 1), q = c->curve[2 * CURVE + step(max2(max2(br, bg), bb) * one)] * .80f * one;
            pr = max2(pr, br * q); pg = max2(pg, bg * q); pb = max2(pb, bb * q);
        }
        float most = .55f / max2(max2(max2(pr, pg), pb), .55f);
        pr *= most; pg *= most; pb *= most;

        // Letters take turns to change, unless the light has jumped; and colours do not change for nothing.
        if (was > 0 && !c->turn[i] && dist(tone, c->told[i]) < .30f) letter = was;
        float *ink = c->ink + i, *paper = c->paper + i, *lum = c->lum + i;
        if (letter != was) c->told[i] = tone;
        else {
            float w = sky ? .25f : 1.f;
            float di = max2(max2(dist(ir, ink[0]), dist(ig, ink[plane])), dist(ib, ink[2 * plane]));
            float dp = max2(max2(dist(pr, paper[0]), dist(pg, paper[plane])), dist(pb, paper[2 * plane]));
            if (di < mad(max2(max2(ir, ig), ib), .10f, .02f) * w && dp < mad(max2(max2(pr, pg), pb), .08f, .004f) * w) {
                ir = ink[0]; ig = ink[plane]; ib = ink[2 * plane];
                pr = paper[0]; pg = paper[plane]; pb = paper[2 * plane];
            }
        }
        c->letter[i] = letter;
        ink[0] = ir; ink[plane] = ig; ink[2 * plane] = ib;
        paper[0] = pr; paper[plane] = pg; paper[2 * plane] = pb;

        // Only what is really bright glows.
        float glow = min2(max2(big - .42f, 0) * (sky ? .55f : 1.f), 2.2f) / big;
        lum[0] = r * glow; lum[plane] = g * glow; lum[2 * plane] = b * glow;
    }
}

// Every pixel: ground + (letter - ground) * cover, both blended between the corners of the cell. 16-bit numbers, 128 = one step of the screen.
void letters_set(const Set *s) {
    for (long y = 0; y < s->lines; y++) {
        uint32_t *out = (uint32_t *)((char *)s->out + y * s->pitch);
        const int16_t *dither = s->dither + ((y + s->first) & 3) * 16;
        for (long i = 0; i < s->cells; i++) {
            const int16_t *t = s->light + i * 32, *d = t + 16;
            int16_t v[16];                                      // b g r 0 of: ground, letter - ground, and their steps to the next pixel
            for (int j = 0; j < 16; j++) v[j] = (int16_t)(t[j] + ((d[j] * s->down[y * 16 + j] + 16384) >> 15));
            const uint8_t *cover = s->letter[i] + y * s->fours * 4;
            for (int x = 0; x < s->fours * 4; x++) {
                uint32_t p = 0;
                for (int j = 0; j < 4; j++) {
                    uint16_t ground = v[j] + v[8 + j] * x, more = v[4 + j] + v[12 + j] * x;
                    uint16_t q = ground + ((uint32_t)more * (cover[x] * 257u) >> 16) + dither[(x & 3) * 4 + j];
                    q >>= 7;
                    p |= (q > 255 ? 255u : q) << (8 * j);
                }
                *out++ = p;
            }
        }
    }
}
