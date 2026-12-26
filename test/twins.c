// twins.c - do letters.asm and letters.c make exactly the same picture, and how much faster is the assembler?
//
//   nasm -f elf64 src/letters.asm -o /tmp/letters.o
//   gcc -O2 -mavx2 -mfma -ffp-contract=off -Isrc -Dletters_choose=plain_choose -Dletters_set=plain_set -c src/letters.c -o /tmp/plain.o
//   gcc -O2 -mavx2 -mfma -Isrc test/twins.c /tmp/letters.o /tmp/plain.o -o /tmp/twins && /tmp/twins
//
// No plain -ffast-math for letters.c here: it would round differently.
#include "letters.h"
#include <stdio.h>
#include <string.h>
#include <time.h>

void plain_choose(const Choose *);
void plain_set(const Set *);

enum { CELLS = 96, ROW = 304, LETTERS = 95, CW = 12, CH = 20 };
static _Alignas(64) float light[5][5 * ROW + 64], grain[CELLS], curve[3 * CURVE], miss[LETTERS * 96];
static _Alignas(64) int32_t turn[CELLS], ramps[8 * LEVELS];
static _Alignas(64) uint8_t shape[32768 + 32], atlas[LETTERS * CW * CH];
typedef struct { _Alignas(64) int32_t letter[CELLS]; float told[CELLS], held[CELLS], ink[3 * CELLS], paper[3 * CELLS], lum[3 * CELLS]; } Out;
static Out a, b;
static _Alignas(64) int16_t cells[CELLS * 32], down[CH * 16], dither[64];
static uint32_t pa[CELLS * CW * CH], pb[CELLS * CW * CH];

static uint32_t seed = 1;
static uint32_t rnd(void) { seed ^= seed << 13; seed ^= seed >> 17; seed ^= seed << 5; return seed; }
static float unit(void) { return (rnd() >> 8) / 16777216.f; }
static double seconds(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }

static Choose job(Out *o) {
    return (Choose){ light[0], light[1], light[2], light[3], light[4], ROW * 4, CELLS, o->letter, o->told, o->held, o->ink, o->paper, o->lum, CELLS * 4,
                     grain, turn, curve, ramps, shape, miss };
}

int main(void) {
    long wrong = 0, seen = 0;
    for (int i = 0; i < 3 * CURVE; i++) curve[i] = (i % CURVE) / (CURVE - 1.f);
    for (int i = 0; i < LETTERS * 96; i++) miss[i] = 5 * unit();
    for (int i = 0; i < 32768; i++) shape[i] = rnd() % LETTERS;
    for (int i = 0; i < 8 * LEVELS; i++) ramps[i] = rnd() % LETTERS;
    for (int i = 0; i < LETTERS * CW * CH; i++) atlas[i] = (uint8_t)rnd();
    for (int i = 0; i < CELLS; i++) grain[i] = (unit() - .5f) * .06f;
    for (int n = 0; n < 20000; n++) {
        // Light of every kind: dark, bright, even, full of edges, with and without sky; and what the last round left behind.
        float most = (n % 7) * (n % 7) * .06f, sky = (n % 5) * .25f, last = 0;
        for (int i = 0; i < 5 * ROW; i++) {
            int new = unit() < .1f + (n % 3) * .4f;
            if (new) last = unit() < sky;
            for (int k = 0; k < 3; k++) if (new || !i) light[k][i] = most * unit(); else light[k][i] = light[k][i - 1];
            light[3][i] = last > 0 ? 0 : 1 + unit();
            light[4][i] = rnd() % 8;
        }
        for (int i = 0; i < CELLS; i++) turn[i] = -(int)(rnd() & 1);
        Choose ja = job(&a), jb = job(&b);
        letters_choose(&ja); plain_choose(&jb);
        wrong += memcmp(&a, &b, sizeof a) != 0; seen++;
    }
    printf("choosing letters: %ld of %ld rows differ\n", wrong, seen);

    const uint8_t *face[CELLS];
    for (int y = 0; y < CH; y++) for (int j = 0; j < 16; j++) down[y * 16 + j] = (int16_t)((y + .5f) / CH * 32767);
    for (int i = 0; i < 64; i++) dither[i] = 8 + rnd() % 112;
    Set sa = { pa, CELLS * CW * 4, CELLS, CW / 4, CH, cells, face, down, dither, 0 }, sb = sa;
    sb.out = pb;
    wrong = seen = 0;
    for (int n = 0; n < 2000; n++) {
        for (int i = 0; i < CELLS; i++) {
            face[i] = atlas + rnd() % LETTERS * CW * CH;
            for (int j = 0; j < 8; j++) {                       // values as the engine makes them: ground + letter never above 254.5 * 128
                float g0 = 32000 * unit(), g1 = 32000 * unit(), h0 = 32000 * unit(), h1 = 32000 * unit();
                float l0 = j < 4 ? g0 : (32000 - g0) * h0 / 32000, l1 = j < 4 ? g1 : (32000 - g1) * h1 / 32000;
                cells[i * 32 + j] = (int16_t)(l0 / 2); cells[i * 32 + 8 + j] = (int16_t)((l1 - l0) / 2 / CW);
                cells[i * 32 + 16 + j] = (int16_t)(l1 / 8); cells[i * 32 + 24 + j] = (int16_t)(l0 / 64 / CW);
            }
        }
        letters_set(&sa); plain_set(&sb);
        wrong += memcmp(pa, pb, sizeof pa) != 0; seen++;
    }
    printf("setting letters:  %ld of %ld rows differ\n", wrong, seen);

    double best[4] = { 1, 1, 1, 1 };
    for (int n = 0; n < 3000; n++) {
        Choose ja = job(&a), jb = job(&b);
        double t[5] = { seconds() };
        letters_choose(&ja); t[1] = seconds();
        plain_choose(&jb);   t[2] = seconds();
        letters_set(&sa);    t[3] = seconds();
        plain_set(&sb);      t[4] = seconds();
        for (int i = 0; i < 4; i++) if (t[i + 1] - t[i] < best[i]) best[i] = t[i + 1] - t[i];
    }
    printf("one row of %d cells (%d x %d dots), best of 3000, one core:\n", CELLS, CELLS * CW, CH);
    printf("  choosing: assembler %6.2f us, C %7.2f us, %4.1f times as fast\n", best[0] * 1e6, best[1] * 1e6, best[1] / best[0]);
    printf("  setting:  assembler %6.2f us, C %7.2f us, %4.1f times as fast\n", best[2] * 1e6, best[3] * 1e6, best[3] / best[2]);
    return wrong != 0;
}
