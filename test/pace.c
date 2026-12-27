// pace.c - does the picture move evenly and stay with the sound? Gives src/main.c the times that screens and sound
// cards of different kinds would produce, thirty seconds of each.
//   gcc -O2 -Isrc -o /tmp/pace test/pace.c -lm && /tmp/pace
#include "../src/main.c"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static double T;
double now(void) { return T; }
// not needed here
float step_ms[3], waited; const Scene *const scene_list[] = { 0 }; const int scene_count = 0;
void *mem(size_t n) { return calloc(1, n); } void mem_part(int p) { (void)p; } void say(const char *s) { (void)s; } int cores(void) { return 1; }
int file_save(const char *p, const void *d, size_t n) { (void)p; (void)d; (void)n; return 0; } int song_load(const char *p) { (void)p; return 0; }
void pool_init(int n) { (void)n; } void fast_floats(void) {} void music_init(int r) { (void)r; } float music_length(void) { return 100; }
const Song *volatile own; float song_ms; const Heard *song_heard(const Song *s) { (void)s; return 0; } const Act *show_plan; int show_acts; void show_title(void) {}
Act plan_line[PLAN_MOST]; int plan_lines; const char engine_orders[] = ""; void *file_load(const char *p, size_t *n) { (void)p; (void)n; return 0; } double second_of(const Song *s, double b) { (void)s; return b; }
void direct(void) {} void act_on(const Act *a, float f, Beat *b) { (void)a; (void)f; (void)b; } Text text_title, text_sign;
void text_read(Text *t, int l, const char *s) { (void)t; (void)l; (void)s; } uint32_t text_dots(int l, int *a) { (void)l; (void)a; return 0; }
void music_render(float *s, int64_t a, long n) { (void)s; (void)a; (void)n; } void music_at(double t, Beat *b) { (void)t; (void)b; }
void engine_init(int w, int h) { (void)w; (void)h; } void engine_draw(const Beat *b, const Scene *s, uint32_t *p, int q) { (void)b; (void)s; (void)p; (void)q; }

static double chance(void) { return rand() / (double)RAND_MAX; }

// real = seconds between two pictures of the screen, told = what Windows says, late = the thread wakes up to this much
// too late, miss = share of pictures that come one refresh late, card = speed of the sound card against the clock
static int run(const char *name, double real, double told, double late, double miss, double card, double allowed) {
    static double start;
    start += 1000;
    double song = 5, heard = 0, was = 0, was_shown = 0, sum = 0, most = 0, away = 0;
    int slot = 0, n = 0, pictures_ = (int)(30 / real);
    T = start;
    clock_set(song, 1);
    for (int i = 0; i < pictures_; i++) {
        slot += 1 + (chance() < miss);
        double shown = start + slot * real, woke = shown + late * chance();
        for (; heard < woke - start; heard += .0156) {                  // the card counts in blocks of 10 ms and is 30 ms behind
            double p = floor((heard - .03) / .01) * .01;
            T = start + heard;
            if (p > 0) clock_heard(song + p * card, T);
        }
        T = woke;
        double t = clock_at(show_pace(woke, told)), off = (t - was) - (shown - was_shown);
        was = t; was_shown = shown;
        if (i < pictures_ / 5) continue;                                // it may take a moment to settle
        sum += off * off; n++;
        if (fabs(off) > most) most = fabs(off);
        off = fabs(t - song - (shown - start - .035) * card);
        if (off > away) away = off;
    }
    double rms = sqrt(sum / n) * 1000;
    int ok = rms < allowed && away < .015;
    printf("%-36s uneven by %.3f ms on average, %.2f at most; sound and picture at most %.1f ms apart%s\n", name, rms, most * 1000, away * 1000, ok ? "" : "   TOO MUCH");
    return ok;
}

int main(void) {
    int ok = 1;
    ok &= run("60 Hz, wakes up to 2 ms late", 1 / 60., 1 / 60., .002, 0, 1, .15);
    ok &= run("59.94 Hz, Windows says 59", 1 / 59.94, 1 / 59., .002, 0, 1, .15);
    ok &= run("144 Hz, wakes up to 1 ms late", 1 / 144., 1 / 144., .001, 0, 1, .15);
    ok &= run("60 Hz, every 20th picture too late", 1 / 60., 1 / 60., .002, .05, 1, .15);
    ok &= run("60 Hz, the sound card 0.05 % fast", 1 / 60., 1 / 60., .002, 0, 1.0005, .15);
    ok &= run("told 60 Hz, really 83", 1 / 83., 1 / 60., .001, 0, 1, .6);
    return !ok;
}
