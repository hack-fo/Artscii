// song.c - a song is dropped on the running show. When does it play, when does the show made for it take over, does the picture still move in between?
// And: is that show the same on every sound card?
//
//   OUT=/tmp/o ./build.sh linux
//   gcc -O2 -mavx2 -mfma -ffast-math -flto -Isrc -o /tmp/song test/song.c $(ls /tmp/o/linux/*.o | grep -v platform) -pthread -ldl
//   /tmp/song song.mp3 [1920x1080]
static int card = 48000;
#define CARD card
#define main linux_main
#include "../src/platform_linux.c"
#undef main
#include <stdio.h>
#include <math.h>
#include "../src/director.h"

static volatile double plays, heard;
static void drop(void *file) { if (!song_load(file)) say(NO_SONG); heard = now(); }
static void ear(void *unused) {                                 // the sound card asks for 10 ms, 100 times a second
    (void)unused;
    static float block[960 * 4];
    for (long at = 0;; at++) { music_render(block, at * 480, 480); nap(.01); }
}

int main(int count, char **word) {
    int w = 1920, h = 1080;
    if (count < 2) return 1;
    if (count > 2) sscanf(word[2], "%dx%d", &w, &h);
    pool_init(threads = cores()); fast_floats(); music_init(48000); show_init(); show_size(w, h);
    uint32_t *bgra = mem((size_t)w * h * 4);
    double sum[3] = { 0 }, worst[3] = { 0 }, start = now(), dropped = 0, next = start;
    int many[3] = { 0 };
    sys_thread(ear, 0);
    while (!heard || now() < heard + 4) {                       // 60 pictures a second
        if (!dropped && now() > start + 2) { dropped = now(); sys_thread(drop, word[1]); }
        const double from = now();
        if (own && !plays) plays = from;
        const int part = !dropped ? 0 : heard ? 2 : 1;
        show_draw(plays ? from - plays : from - start, bgra, w);
        const double ms = (now() - from) * 1000;
        if (from > start + .5) { sum[part] += ms; many[part]++; if (ms > worst[part]) worst[part] = ms; }
        next += 1 / 60.;
        if (next > now()) nap(next - now()); else next = now();
    }
    printf("plays after %.2f s, its show is there after %.2f s. Milliseconds for a picture, average and worst: before %.1f %.1f, while it is heard %.1f %.1f, after %.1f %.1f\n",
        plays - dropped, heard - dropped, sum[0] / many[0], worst[0], sum[1] / many[1], worst[1], sum[2] / many[2], worst[2]);

    static const int rates[] = { 44100, 48000, 96000 };
    static Act acts[2][2100];
    static Stroke all[1 << 17];
    int n = 0, m = 0, same = 1;
    for (int i = 0; i < 3; i++) {
        card = rates[i];
        if (!song_load(word[1])) return 1;
        direct();
        if (!i) { n = show_acts; m = strokes; memcpy(acts, show_plan, (size_t)n * sizeof(Act)); memcpy(all, stroke, (size_t)m * sizeof *all); }
        same &= song_rate == card && n == show_acts && m == strokes && !memcmp(acts, show_plan, (size_t)n * sizeof(Act)) && !memcmp(all, stroke, (size_t)m * sizeof *all);
        nap(.6); give(song_before);
    }
    printf("sound card at 44100, 48000, 96000: %d acts, %d strokes, %s\n", n, m, same ? "the same show" : "NOT THE SAME SHOW");
    return !same;
}
