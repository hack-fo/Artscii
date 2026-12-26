// song.c - somebody's own song: where are the beats, the bars, the drops? docs/MUSIC.md explains the way it is found.
//
// 1. Five bands, 200 times a second: how loud, and how suddenly louder (attacks).
// 2. Beats a minute: the tempo between 120 and 180 whose beats, eighths and sixteenths fit the attacks best,
//    first in pieces of the song, then along the whole of it.
// 3. The beat: where in the beat period kick and snare fall.
// 4. The bar and the phrase of eight bars: snares belong on two and four, kicks on one, and songs change on phrases.
// 5. Drops: bars where it gets louder and stays loud. The show begins eight bars before the strongest.
#include "song.h"
#include "tone.h"
#include <immintrin.h>

enum { BANDS = 5, LEVELS = 6 };                 // bass, body, middle, crack, air | low, mid, high, kick, snare, lead
struct Song {
    const float *pcm;
    long frames, start;                         // where the show begins, in frames
    int rate, hop, count, bars_to_start, turn;  // samples a step, steps, bar of the show = bar of the song - bars_to_start
    double bar0, bar;                           // second of bar 0 in the file, seconds a bar
    unsigned char *level[LEVELS];
#ifdef SONG_TEST
    double bpm, raw_bpm; int drop[16], drops;
#endif
};
const Song *volatile own;

// The three songs the films were made for are known exactly: length, tempo, second of bar 0, bar of the main drop.
static const struct { float length; double bpm, bar0; int drop; } known[] = {
    { 197.972f, 137, .0013, 64 }, { 236.426f, 134, .2258, 32 }, { 309.497f, 175, .0020, 64 },
};

static float root(float x) { return _mm_cvtss_f32(_mm_sqrt_ss(_mm_set_ss(x))); }
static float larger(float a, float b) { return a > b ? a : b; }
static float smaller(float a, float b) { return a < b ? a : b; }
static int whole(double x) { int i = (int)x; return i > x ? i - 1 : i; }              // rounds down
static float log_2(float x) {                                                       // right to 0.0001
    union { float f; int32_t i; } u = { x };
    int e = (u.i >> 23) - 127;
    u.i = (u.i & 0x7fffff) | 0x3f800000;
    return e - 2.5198295f + u.f * (4.0863836f + u.f * (-2.1341352f + u.f * (.6497118f - u.f * .0821307f)));
}
static float share_of(const float *x, int n, float share) {                         // the value that `share` of all stay below
    static int bin[4096];
    float top = 0;
    int i, left;
    for (i = 0; i < 4096; i++) bin[i] = 0;
    for (i = 0; i < n; i++) top = larger(top, x[i]);
    if (top <= 0) return 0;
    for (i = 0; i < n; i++) bin[(int)(x[i] / top * 4095.f)]++;
    for (i = 0, left = (int)(share * n); i < 4095 && left >= bin[i]; i++) left -= bin[i];
    return (i + .5f) / 4096 * top;
}
static float mean(const float *x, int n, double a, double b) {                      // steps a..b
    int i = whole(larger(a, 0)), j = whole(b), k;
    float sum = 0;
    if (j > n) j = n;
    for (k = i; k < j; k++) sum += x[k];
    return j > i ? sum / (j - i) : 0;
}
static float most(const float *x, int n, double at) {                               // the largest within two steps
    float m = 0;
    for (int i = whole(at) - 2, k = 0; k < 5; k++, i++) if (i >= 0 && i < n) m = larger(m, x[i]);
    return m;
}

// ---- how well does a frequency (turns per step) fit? ---------------------------------------------------------------
typedef struct { float re, im; } Wave;
enum { PIECE = 4096, SETS = 4 };
static const float times[SETS] = { .5f, 1, 2, 4 }, weight[SETS] = { .4f, 1, .9f, .7f };    // half notes, beats, eighths, sixteenths

static Wave turn(double turns) {                                                    // e^(-2 pi i turns)
    u32 p = (u32)(int64_t)(-(turns - (double)(int64_t)turns) * 4294967296.);
    Wave w = { sine(p + 0x40000000), sine(p) };
    return w;
}
static Wave piece(const float *x, int n, double f) {
    Wave s = { 0, 0 }, w = { 1, 0 }, d = turn(f);
    for (int i = 0; i < n; i++) {
        float t = w.re * d.re - w.im * d.im;
        s.re += x[i] * w.re; s.im += x[i] * w.im;
        w.im = w.re * d.im + w.im * d.re; w.re = t;
    }
    return s;
}
// The beats per step: every piece of 20 s says on its own how much it likes a tempo; then the pieces are laid
// end to end, and only the exact tempo keeps them all in step.
static double tempo(const float *x, int n, double per_minute) {                     // per_minute: 1 beat a minute in beats per step
    static Wave part[SETS][1024];
    double best = 0, f = 0;
    int pieces = n / PIECE, i, k, j;
    if (pieces > 1024) pieces = 1024;
    if (pieces < 1) pieces = 1;
    int size = n < PIECE ? n : PIECE;
    for (j = 0; j <= 240; j++) {
        double sum = 0, at = (120 + j * .25) * per_minute;
        for (k = 0; k < SETS; k++)
            for (i = 0; i < pieces; i += 1 + pieces / 48) {
                Wave w = piece(x + i * PIECE, size, at * times[k]);
                sum += weight[k] * root(w.re * w.re + w.im * w.im);
            }
        if (sum > best) { best = sum; f = at; }
    }
    for (double step = .02 * per_minute; step > .0002 * per_minute; step *= .2) {
        double middle = f; best = 0;
        for (k = 0; k < SETS; k++) for (i = 0; i < pieces; i++) part[k][i] = piece(x + i * PIECE, size, middle * times[k]);
        for (j = -14; j <= 14; j++) {
            double sum = 0;
            for (k = 0; k < SETS; k++) {
                Wave s = { 0, 0 };
                for (i = 0; i < pieces; i++) {
                    Wave t = turn(((middle + j * step) * i - 0) * times[k] * PIECE), p = part[k][i];
                    s.re += p.re * t.re - p.im * t.im; s.im += p.re * t.im + p.im * t.re;
                }
                sum += weight[k] * root(s.re * s.re + s.im * s.im);
            }
            if (sum > best) { best = sum; f = middle + j * step; }
        }
    }
    return f;
}

// ---- the whole analysis --------------------------------------------------------------------------------------------
void song_analyse(const float *pcm, long frames, int rate) {
    if (!pcm || frames < rate) { own = 0; return; }
    Song *s = mem(sizeof *s);
    int hop = rate / 200, n = (int)(frames / hop), i, k, b;
    float quiet[BANDS], *band[BANDS], *rise[BANDS], *drum[2], *on = mem(n * sizeof(float)), *hits = mem(n * sizeof(float));
    s->pcm = pcm; s->frames = frames; s->rate = rate; s->hop = hop; s->count = n;

    // 1. loudness of the bands, and their attacks: how many times louder than two steps before
    static const float from[BANDS] = { 25, 160, 300, 1800, 8500 }, to[BANDS] = { 120, 480, 2800, 8000, 16000 };
    float hz = 4294967296.f / rate;
    for (b = 0; b < BANDS; b++) {
        band[b] = mem(n * sizeof(float)); rise[b] = mem(n * sizeof(float));
        Cut hp = cut_at((u32)(from[b] * hz), 1.2f, HIGH), lp = cut_at((u32)(to[b] * hz), 1.2f, LOW);
        Mem m[2] = { { 0, 0 }, { 0, 0 } };
        for (i = 0; i < n; i++) {
            float sum = 0;
            for (k = i * hop; k < (i + 1) * hop; k++) {
                float y = filter(m, &hp, filter(m + 1, &lp, (pcm[2 * k] + pcm[2 * k + 1]) * .5f + 1e-12f));
                sum += y * y;
            }
            band[b][i] = root(sum / hop);
        }
        quiet[b] = share_of(band[b], n, .9f) * .05f + 1e-7f;
        for (i = 2; i < n; i++) rise[b][i] = larger(0, log_2(1 + band[b][i] / quiet[b]) - log_2(1 + band[b][i - 2] / quiet[b]));
    }
    for (k = 0; k < 2; k++) {                   // a kick is low and crack together, a snare is body and crack together
        drum[k] = mem(n * sizeof(float));
        for (i = 0; i < n; i++) drum[k][i] = root(rise[k][i] * rise[3][i]);
        float top = 1 / (share_of(drum[k], n, .993f) + 1e-9f);
        for (i = 0; i < n; i++) drum[k][i] = smaller(1.5f, drum[k][i] * top);
    }
    float crack = 1 / (share_of(rise[3], n, .993f) + 1e-9f), air = .5f / (share_of(rise[4], n, .993f) + 1e-9f), slow = 0;
    for (i = 0; i < n; i++) {
        float x = hits[i] = smaller(1.5f, rise[3][i] * crack) + smaller(.7f, rise[4][i] * air) + .5f * drum[0][i];
        slow += (x - slow) * .01f;              // away with what is always there
        on[i] = x - slow;
    }

    // 2. tempo. Whole numbers are what people choose: take one (or a half) if that makes less than 20 ms by the end
    double steps = (double)rate / hop, bpm = tempo(on, n, 1 / (60 * steps)) * 60 * steps, near = whole(bpm * 2 + .5) * .5;
    double play = (bpm - near) * n / steps / bpm;                       // how far that would be off at the end
#ifdef SONG_TEST
    s->raw_bpm = bpm;
#endif
    if (play < .02 && play > -.02) bpm = near;
    double beat = 60 / bpm * steps;             // steps a beat

    // 3. the beat: all beats of the song on top of each other, in 128 parts
    float fold[128], best = 0;
    int at = 0;
    for (k = 0; k < 128; k++) fold[k] = 0;
    for (i = 0; i < n; i++) {
        double x = i / beat; x -= whole(x);
        x *= 128; k = (int)x; float f = (float)(x - k), v = hits[i];
        fold[k & 127] += v * (1 - f); fold[(k + 1) & 127] += v * f;
    }
    float base = share_of(fold, 128, .5f);
    for (k = 0; k < 128; k++) {
        float v = 0;
        for (i = -3; i <= 3; i++) v += fold[(k + i) & 127] * (4 - (i < 0 ? -i : i));
        if (v > best) { best = v; at = k; }
    }
    float sum = 0, off = 0;                     // the middle of the peak, finer than a step
    for (i = -5; i <= 5; i++) { float v = larger(0, fold[(at + i) & 127] - base); sum += v; off += v * i; }
    double first = (at + off / (sum + 1e-9f)) / 128 * beat - .35;       // the attack is seen a little late

    // 4. which beat is the one, and which one begins a phrase
    int beats = (int)((n - 1 - first) / beat), o, one = 0;
    float score[4], top = -1e9f, drums[2] = { 1e-9f, 1e-9f }, *power = mem((beats + 64) * sizeof(float)), *news = mem((beats + 64) * sizeof(float));
    float loud = share_of(band[2], n, .9f) + 1e-9f, deep = share_of(band[0], n, .9f) + 1e-9f, airy = share_of(band[4], n, .9f) + 1e-9f;
    for (b = 0; b < beats; b++) {
        double a = first + b * beat;
        power[b] = .5f * smaller(1.3f, mean(band[0], n, a, a + beat) / deep) + .25f * smaller(1.3f, mean(band[2], n, a, a + beat) / loud)
                 + .25f * smaller(1.3f, mean(band[4], n, a, a + beat) / airy);
        for (k = 0; k < BANDS; k++) {           // how different are the next four beats from the last four?
            float x = log_2(1 + mean(band[k], n, a, a + 4 * beat) / quiet[k]) - log_2(1 + mean(band[k], n, a - 4 * beat, a) / quiet[k]);
            news[b] += x * x;
        }
        drums[0] += most(drum[0], n, a); drums[1] += most(drum[1], n, a);
    }
    for (o = 0; o < 4; o++) {
        float k1 = 0, k3 = 0, kh = 0, s1 = 0, s2 = 0, c = 0, change = 0;
        for (b = o; b + 3 < beats; b += 4, c++) {
            double a = first + b * beat;
            k1 += most(drum[0], n, a); k3 += most(drum[0], n, a + 2 * beat); kh += most(drum[0], n, a + 2.5 * beat);
            s1 += most(drum[1], n, a); s2 += most(drum[1], n, a + beat) + most(drum[1], n, a + 3 * beat);
            change += news[b];
        }
        (void)k3;
        score[o] = 4 * (k1 + .5f * kh) / drums[0] + 4 * (s2 - 1.4f * s1) / drums[1];
        float all = 0; for (b = 0; b < beats; b++) all += news[b];
        score[o] += 2 * change * 4 / (all + 1e-9f);
#ifdef SONG_TEST
        extern int printf(const char *, ...); printf("   beat %d: kick %.2f half %.2f snare %.2f on one %.2f news %.2f -> %.2f\n", o, 4*k1/drums[0], 4*kh/drums[0], 4*s2/drums[1], 4*s1/drums[1], change*4/(all+1e-9f), score[o]);
#endif
        if (score[o] > top) { top = score[o]; one = o; }
    }
    s->bar = 240 / bpm;
    s->bar0 = (first + one * beat) / steps;
    int bars = (beats - one) / 4;
    float *drive = mem((bars + 32) * sizeof(float));
    for (b = 0; b < bars; b++) drive[b] = mean(power, beats, one + 4 * b, one + 4 * b + 4);

    // 5. drops
    int drop = -1, drops = 0; float strongest = 0, full = share_of(drive, bars, .8f);
    for (b = 4; b < bars - 8; b++) {
        float after = mean(drive, bars, b, b + 8), jump = after - mean(drive, bars, b - 4, b), step = mean(drive, bars, b, b + 2) - drive[b - 1];
        float v = larger(0, jump) + .5f * larger(0, step);
        drive[bars + 8 + b % 8] += v * 0;
        if (v < .24f || after < .72f * full) continue;
        if (drops && b - drop < 4) { if (v <= strongest) continue; drops--; }
        strongest = v; drop = b;
#ifdef SONG_TEST
        if (drops < 16) s->drop[drops] = b;
#endif
        drops++;
    }
    s->bars_to_start = 0;
#ifdef SONG_TEST
    s->bpm = bpm; s->drops = drops;
#endif
    own = s;
}

// ---- what music.c asks for -------------------------------------------------------------------------------------------
float song_length(const Song *s) { return (float)s->frames / s->rate; }
void song_render(const Song *s, float *stereo, long first, long frames) { (void)s; (void)stereo; (void)first; (void)frames; }
void song_at(const Song *s, double t, Beat *b) { (void)s; (void)t; (void)b; }
