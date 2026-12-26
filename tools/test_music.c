// test_music.c - is the music still the same, bit for bit? And what does the program make of a song?
//
//   gcc -O2 -ffp-contract=off -DSONG_TEST -Isrc tools/test_music.c src/music.c -o test_music
//   ./test_music               renders the track and compares it with the table of docs/MUSIC.md
//   ./test_music song.wav      tempo, first beat, phrases, drop of a 16 bit stereo WAV file
//                              (any other file: ffmpeg -i song.mp3 -c:a pcm_s16le song.wav)
#include "../src/song.c"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

void *mem(size_t bytes) { void *p = 0; bytes = (bytes + 63) & ~(size_t)63;
#ifdef _WIN32
    p = _aligned_malloc(bytes, 64);
#else
    p = aligned_alloc(64, bytes);
#endif
    memset(p, 0, bytes); return p; }
double now(void) { return (double)clock() / CLOCKS_PER_SEC; }

// 48000 frames a second, sections of eight bars: check sum of the bits of the samples (FNV-1a over 32-bit words),
// and the left sample in the middle of the section.
static const struct { uint32_t sum; float middle; } expected[11] = {
    { 0x32153be0, 0.0580345541f },    // bars  0 to  7
    { 0x36905e34, -0.17270112f },    // bars  8 to 15
    { 0xf206893e, -0.629165828f },    // bars 16 to 23
    { 0x3b147800, -0.0395833813f },    // bars 24 to 31
    { 0xd4f53ce5, -0.270164996f },    // bars 32 to 39
    { 0x64fc825b, -0.019480858f },    // bars 40 to 47
    { 0xedbc3d89, 0.0102677289f },    // bars 48 to 55
    { 0x9a33baf6, 0.10601937f },    // bars 56 to 63
    { 0x3882afef, -0.13239187f },    // bars 64 to 71
    { 0x47ebc5e1, -0.422635734f },    // bars 72 to 79
    { 0xcf853c36, 0.034008041f },    // bars 80 to 87
};

static int track(void) {
    enum { RATE = 48000 };
    music_init(RATE);
    long all = (long)(music_length() * RATE + .5f), wrong = 0;
    double t = now();
    float *f = mem(all * 2 * sizeof(float));
    music_render(f, 0, all);
    t = now() - t;
    for (int i = 0; i < 11; i++) {
        long a = (long)((int64_t)all * i / 11), b = (long)((int64_t)all * (i + 1) / 11);
        uint32_t sum = 2166136261u, word;
        for (long k = 2 * a; k < 2 * b; k++) { memcpy(&word, f + k, 4); sum = (sum ^ word) * 16777619u; }
        float middle = f[(a + b) / 2 * 2];
        int ok = sum == expected[i].sum && middle == expected[i].middle;
        wrong += !ok;
        printf("    { 0x%08x, %.9gf },    // bars %2d to %2d%s\n", sum, middle, i * 8, i * 8 + 7, ok ? "" : "   DIFFERENT");
    }
    printf("%ld frames in %.2f s, %.1f %% of one core while playing. %s\n", all, t, 100 * t / music_length(), wrong ? "NOT THE SAME MUSIC" : "All the same.");
    printf("second   bar      beat   low    mid    high   kick   snare  lead   all\n");
    for (int i = 0; i < 12; i++) {
        Beat b; double s = i * 10.37;
        music_at(s, &b);
        printf("%6.2f  %7.4f  %.4f  %.4f %.4f %.4f %.4f %.4f %.4f %.4f\n", s, b.bar, b.beat, b.low, b.mid, b.high, b.kick, b.snare, b.lead, b.all);
    }
    return wrong != 0;
}

static int song(const char *file) {
    FILE *f = fopen(file, "rb");
    unsigned char head[12], c[8], fmt[16] = { 0 };
    if (!f || fread(head, 1, 12, f) != 12 || memcmp(head, "RIFF", 4)) { printf("no WAV file\n"); return 1; }
    uint32_t bytes = 0;
    while (fread(c, 1, 8, f) == 8) {                                    // look for "fmt " and "data"
        memcpy(&bytes, c + 4, 4);
        if (!memcmp(c, "data", 4)) break;
        if (!memcmp(c, "fmt ", 4)) { if (fread(fmt, 1, 16, f) != 16) break; bytes -= 16; }
        fseek(f, bytes + (bytes & 1), SEEK_CUR);
    }
    int rate; memcpy(&rate, fmt + 4, 4);
    if (fmt[2] != 2 || fmt[14] != 16) { printf("16 bit stereo, please\n"); return 1; }
    int16_t *raw = malloc(bytes);
    long n = (long)fread(raw, 4, bytes / 4, f);
    float *x = mem(n * 2 * sizeof(float));
    for (long i = 0; i < 2 * n; i++) x[i] = raw[i] / 32768.f;
    double t = now();
    song_analyse(x, n, rate);
    t = now() - t;
    const Song *s = own;
    if (!s) { printf("too short\n"); return 1; }
    printf("%.1f s, %.3f beats a minute (measured: %.4f), bar 0 at %.4f s, phrases of eight begin on bar %d,\n"
           "drop at bar %d = %.2f s, the show begins at bar %d = %.2f s. Took %.2f s.\n",
           (double)n / rate, s->bpm, s->raw_bpm, s->bar0, s->phrase, s->drop, s->bar0 + s->drop * s->bar,
           s->bars_to_start, (double)s->start / rate, t);
    return 0;
}

int main(int argc, char **argv) { return argc > 1 ? song(argv[1]) : track(); }
