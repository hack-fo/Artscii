// test/decode.c - are the decoders right, and does a broken file do any harm? (Linux)
//
//   nasm -f elf64 -o /tmp/hot.o src/decode_hot.asm
//   F="-O2 -Isrc -mavx2 -mfma -mbmi2 -mlzcnt -mpclmul -mpopcnt"
//   gcc $F -o /tmp/decode test/decode.c src/decode.c src/decode_mp3.c /tmp/hot.o -lm          the assembler
//   gcc $F -g -fsanitize=address,undefined -DPLAIN -o /tmp/decode test/decode.c src/decode.c src/decode_mp3.c src/decode_hot.c -lm      its C twin
//   /tmp/decode SECONDS song.flac song.mp3 song.wav ..
//
// First every file as it is: a FLAC has the MD5 of its samples in it. With "to:DIR" after the seconds the samples go to
// DIR/1.f32, DIR/2.f32.., to compare with another decoder. Then broken copies, for so many seconds. The input ends 64
// bytes before a page that may not be touched, the output right before one: the first wrong byte ends the test.
#define _GNU_SOURCE
#include "decode.h"
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return (double)t.tv_sec + (double)t.tv_nsec * 1e-9; }
void spare_for(int n, void (*fn)(void *, int), void *ctx) { for (int i = 0; i < n; i++) fn(ctx, i); }

static size_t limit = ~(size_t)0;
static int out;                                 // pieces of memory not given back
#ifdef PLAIN
void *take(size_t n) { if (n > limit) return 0; out++; return calloc(n, 1); }
void give(void *p) { if (p) out--; free(p); }
#else
static struct { char *base; size_t all; void *p; } got[16];
void *take(size_t n) {
    size_t all = (n + 4095) / 4096 * 4096 + 4096;
    if (n > limit) return 0;
    char *b = mmap(0, all, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    if (b == MAP_FAILED || mprotect(b + all - 4096, 4096, PROT_NONE)) return 0;
    for (int i = 0; i < 16; i++) if (!got[i].p) { got[i].base = b; got[i].all = all; out++; return got[i].p = b + all - 4096 - n; }
    abort();
}
void give(void *p) { for (int i = 0; p && i < 16; i++) if (got[i].p == p) { munmap(got[i].base, got[i].all); got[i].p = 0; out--; return; } }
#endif

static void md5(uint32_t s[4], const uint8_t *p) {      // one block of 64 bytes
    static const uint8_t turn[16] = { 7, 12, 17, 22, 5, 9, 14, 20, 4, 11, 16, 23, 6, 10, 15, 21 };
    double sin(double), fabs(double);
    uint32_t a = s[0], b = s[1], c = s[2], d = s[3], w[16];
    memcpy(w, p, 64);
    for (int i = 0; i < 64; i++) {
        uint32_t f = i < 16 ? (b & c) | (~b & d) : i < 32 ? (d & b) | (~d & c) : i < 48 ? b ^ c ^ d : c ^ (b | ~d);
        int g = (i < 16 ? i : i < 32 ? 5 * i + 1 : i < 48 ? 3 * i + 5 : 7 * i) & 15, r = turn[i / 16 * 4 + i % 4];
        f += a + w[g] + (uint32_t)(fabs(sin(i + 1.)) * 4294967296.);
        a = d; d = c; c = b; b += f << r | f >> (32 - r);
    }
    s[0] += a; s[1] += b; s[2] += c; s[3] += d;
}

static const char *right(const uint8_t *file, const float *pcm, long frames) {
    if (memcmp(file, "fLaC", 4)) return "";
    int channels = (file[20] >> 1 & 7) + 1, bits = ((file[20] & 1) << 4 | file[21] >> 4) + 1, size = (bits + 7) / 8, n = 0;
    uint32_t s[4] = { 0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476 };
    uint8_t block[64 + 4];
    if (channels > 2) return "(more than two channels: MD5 not checked)";
    for (long i = 0; i < 2 * frames; i++) {
        if (channels == 1 && i & 1) continue;
        int32_t v = (int32_t)((double)pcm[i] * (1 << (bits - 1)));
        memcpy(block + n, &v, 4);
        if ((n += size) >= 64) { md5(s, block); memcpy(block, block + 64, 4); n -= 64; }
    }
    block[n] = 0x80;
    memset(block + n + 1, 0, sizeof block - 1 - (size_t)n);
    if (n > 55) { md5(s, block); memset(block, 0, 64); }
    uint64_t all = (uint64_t)frames * (unsigned)(channels * size) * 8;
    memcpy(block + 56, &all, 8);
    md5(s, block);
    return memcmp(s, file + 26, 16) ? "MD5 IS NOT RIGHT" : "MD5 is right";
}

static uint64_t seed;
static uint32_t any(size_t n) { seed = seed * 6364136223846793005u + 1442695040888963407u; return (uint32_t)((seed >> 33) % (n ? n : 1)); }
static volatile long rounds;
static void crash(int s) { char t[80]; int n = snprintf(t, 80, "SIGNAL %d in round %ld\n", s, rounds); if (write(1, t, (size_t)n) < 0) _exit(4); _exit(3); }

int main(int argc, char **argv) {
    if (argc < 3) return 1;
    int first = strncmp(argv[2], "to:", 3) ? 2 : 3, files = argc - first, bad = 0;
    struct { uint8_t *p; size_t n; } f[files];
#ifndef PLAIN
    signal(SIGSEGV, crash); signal(SIGBUS, crash); signal(SIGFPE, crash); signal(SIGALRM, crash);
#else
    (void)crash;
#endif
    for (int i = 0; i < files; i++) {
        FILE *in = fopen(argv[first + i], "rb");
        if (!in) return 2;
        fseek(in, 0, SEEK_END); f[i].n = (size_t)ftell(in); rewind(in);
        f[i].p = calloc(f[i].n + 64, 1);
        if (fread(f[i].p, 1, f[i].n, in) != f[i].n) return 2;
        fclose(in);
        float *pcm = 0; long frames = 0; int rate = 0;
        double t = now();
        int ok = decode(f[i].p, f[i].n, &pcm, &frames, &rate);
        t = now() - t;
        const char *say = ok ? right(f[i].p, pcm, frames) : "no song";
        bad += !ok || strstr(say, "NOT ");
        printf("%s: %ld frames, %d Hz, %.0f ms on one core  %s\n", argv[first + i], frames, rate, t * 1e3, say);
        if (ok && first == 3) { char name[4096]; snprintf(name, sizeof name, "%s/%d.f32", argv[2] + 3, i + 1); FILE *o = fopen(name, "wb"); if (o) { fwrite(pcm, 8, (size_t)frames, o); fclose(o); } }
        if (ok) give(pcm);
    }
    limit = 64 << 20;
    long played = 0;
    float sum = 0;
    for (double end = now() + atof(argv[1]); now() < end; rounds++) {
        alarm(20);
        seed = (uint64_t)rounds * 0x9E3779B97F4A7C15u + 1; any(1);
        int k = (int)any((size_t)files);
        size_t most = f[k].n < 60000 ? f[k].n : 60000, from = any(4) ? 0 : any(f[k].n - most), n = any(2) ? most : any(most), cut = any(n), gone = any(3) ? 0 : any(n - cut < 3000 ? n - cut : 3000);
        uint8_t *p = take(n - gone + DECODE_PAD);
        memcpy(p, f[k].p + from, cut); memcpy(p + cut, f[k].p + from + cut + gone, n - cut - gone);       // the end, the beginning or something in between is missing
        n -= gone;
        for (int i = (int)any(30); n && i--; ) p[any(any(3) ? n : n < 200 ? n : 200)] ^= (uint8_t)(1 << any(8));
        if (any(2)) for (size_t i = 0; i + 20 < n; i++) if (p[i] == 0xff && p[i + 1] >> 1 == 0x7c && any(3)) {  // a FLAC frame: another head, whose checksum is right again
            p[i + 2 + any(4)] ^= (uint8_t)(1 << any(8));
            for (int h = 5; h < 9; h++) {
                uint32_t c = 0;
                for (int j = 0; j < h; j++) { c ^= p[i + (size_t)j]; for (int b = 0; b < 8; b++) c = c << 1 ^ (c & 128 ? 0x107 : 0); }
                if (h == 5 + (p[i + 4] > 0xbf) + (p[i + 4] > 0xdf) + (p[i + 2] >> 4 == 6) + 2 * (p[i + 2] >> 4 == 7)) p[i + (size_t)h] = (uint8_t)c;
            }
        }
        float *pcm = 0; long frames = 0; int rate = 0;
        if (decode(p, n, &pcm, &frames, &rate)) {
            played++;
            for (long i = 0; i < 2 * frames; i++) sum += pcm[i];
            Rate *r = any(20) ? 0 : rate_new(rate, any(2) ? 48000 : 44100);
            float *other = take(960 * 8);
            for (int i = 0; r && i < 20; i++) {                             // round the end, the beginning, anywhere
                const int64_t first = (int64_t)(frames * (any(2) ? 1 : 1e-6 * (double)any(3000000))) * r->to / r->from;
                rate_play(r, pcm, frames, any(4) ? 0 : (long)any((size_t)frames), first > 480 ? first - 480 : 0, other, 960);
                for (int k = 0; k < 1920; k++) sum += other[k];
            }
            give(other); give(r); give(pcm);
        }
        give(p);
        if (sum - sum != 0) { printf("a sample that is no number in round %ld\n", rounds); return 4; }
        if (out) { printf("memory not given back in round %ld\n", rounds); return 4; }
    }
    for (int i = 0; i < files; i++) free(f[i].p);
    printf("%ld broken files, %ld of them still played, no harm done%s\n", rounds, played, sum == 12345 ? "." : "");
    return bad ? 5 : 0;
}
