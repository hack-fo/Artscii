// song.c - somebody's own song: plays it, and says at every moment where in the bar it is and how loud.
// What there is to know about it comes from listen.c.
#include "song.h"
#include "app.h"
#include <immintrin.h>

enum { LEVELS = 6, LIVE = 2000 };                   // low, mid, high, kick, snare, lead; steps of 10 ms that the ear without foresight hears
#define PACE .25
struct Song {
    const float *pcm;
    long frames, start;                             // where the show begins, in frames
    int rate, steps;                                // steps of 10 ms in level[]
    const Heard *heard;                             // 0 = not yet
    float *number;                                  // of every beat: bars since the first one
    double zero, turn, joined, soft;                // number of bar 0 of the show; bars of a whole round; when the beat was found, seconds to get there
    unsigned char *level[LEVELS];
    unsigned char live[LEVELS][LIVE];
};
const Song *volatile own;
float song_ms;
static volatile double asked;                       // the last second that somebody wanted to know about

static float root(float x) { return _mm_cvtss_f32(_mm_sqrt_ss(_mm_set_ss(x))); }
static float larger(float a, float b) { return a > b ? a : b; }
static float smaller(float a, float b) { return a < b ? a : b; }
static int whole(double x) { int i = (int)x; return i > x ? i - 1 : i; }              // rounds down

// Bars since the first one, at second t of the file. Not known yet: four seconds a bar, slower than any song.
static double bar_at(const Song *s, double t) {
    const Heard *h = s->heard;
    if (!h || h->beats < 2) return t * PACE;
    int a = 0, z = h->beats - 1;                    // the beat before t: halve until found; outside of all beats the nearest two go on
    while (z - a > 1) { int m = (a + z) / 2; if (h->beat[m] <= t) a = m; else z = m; }
    return s->number[a] + ((double)s->number[z] - s->number[a]) * (t - h->beat[a]) / ((double)h->beat[z] - h->beat[a]);
}

// ---- the ear without foresight ---------------------------------------------------------------------------------------
// Loudness of four bands, measured by the loudest so far; a stroke is where bass or crack jump up.
static void live(Song *s) {
    float low[4] = { 0 }, top[4], usual[2] = { 0, 0 }, v[LEVELS] = { 0 };
    static const float cut[4] = { 110, 500, 2500, 7000 }, fall[LEVELS] = { .895f, .895f, .882f, .895f, .895f, .9f };
    for (int k = 0; k < 4; k++) top[k] = .02f;
    s->steps = (int)((int64_t)s->frames * 100 / s->rate);
    if (s->steps > LIVE) s->steps = LIVE;
    for (int i = 0; i < s->steps; i++) {
        float sum[4] = { 0 };
        const long a = (long)((int64_t)i * s->rate / 100), z = (long)((int64_t)(i + 1) * s->rate / 100);
        for (long f = a; f < z; f++) {
            float x = (s->pcm[2 * f] + s->pcm[2 * f + 1]) * .5f, before = 0;
            if (!(x > -8 && x < 8)) x = 0;
            for (int k = 0; k < 4; k++) {
                low[k] += (x - low[k]) * smaller(1, cut[k] * 6.2832f / s->rate);
                const float y = k < 3 ? low[k] - before : x - low[k];
                before = low[k]; sum[k] += y * y;
            }
        }
        for (int k = 0; k < 4; k++) { sum[k] = root(sum[k] / (z - a)); top[k] = larger(top[k] * .9995f, sum[k]); sum[k] /= top[k]; }
        const float is[LEVELS] = { sum[0], sum[1], sum[3], sum[0] > 1.5f * usual[0] + .15f ? sum[0] : 0, sum[3] > 1.6f * usual[1] + .2f ? sum[3] : 0, sum[2] };
        usual[0] += (sum[0] - usual[0]) * .15f; usual[1] += (sum[3] - usual[1]) * .15f;
        for (int k = 0; k < LEVELS; k++) { v[k] = larger(v[k] * fall[k], is[k]); s->live[k][i] = (unsigned char)(smaller(1, v[k]) * 255 + .5f); }
    }
    for (int k = 0; k < LEVELS; k++) s->level[k] = s->live[k];
}

static Song *new_song(const float *pcm, long frames, int rate) {
    if (!pcm || rate < 8000 || frames < rate) return 0;
    Song *s = take(sizeof *s);
    if (s) { s->pcm = pcm; s->frames = frames; s->rate = rate; s->joined = -1e9; s->soft = 1; }
    return s;
}
// Only with everything in place, and in one step: from here on this song plays. The one before may still be in use just now,
// the one before that is not.
static void publish(Song *s) {
    static Song *old[2];
    __atomic_store_n(&own, s, __ATOMIC_RELEASE);
    if (old[1]) { give((void *)old[1]->heard); give(old[1]->number); give(old[1]); }
    old[1] = old[0]; old[0] = s;
}

void song_start(const float *pcm, long frames, int rate) {
    Song *s = new_song(pcm, frames, rate);
    if (!s) return;
    live(s);
    asked = 0;
    publish(s);
}

// ---- from what listen() heard to the bars of the show ------------------------------------------------------------------
// The three songs the films were made for begin where the films do: length of the file, second of that drop.
static const struct { float length, drop; } known[] = { { 197.972f, 112.12f }, { 236.426f, 57.31f }, { 309.497f, 87.77f } };

void song_analyse(const float *pcm, long frames, int rate) {
    Song *s = new_song(pcm, frames, rate);
    const Song *before = own;
    const double began = now();
    const Heard *h = s ? listen(pcm, frames, rate) : 0;
    song_ms = (float)((now() - began) * 1000);
    if (h && !(s->number = take((size_t)h->beats * 4 + 4))) { give((void *)h); h = 0; }
    if (!s) { publish(0); return; }
    s->heard = h;
    if (!h) { live(s); publish(s); return; }
    s->steps = h->steps;
    for (int k = 0; k < LEVELS; k++) s->level[k] = h->level[k];

    // Four beats are a bar. Where the bars are sure, a bar line falls on every one, also after a bar that is shorter or longer
    int first = 0, bar = 0;
    while (first < h->beats && h->place[first]) first++;
    if (first == h->beats) first = 0;
    for (int i = 0; i < h->beats; i++) s->number[i] = (i - first) * .25f;
    if (h->sure == HEARD_BARS && h->metre == 4)
        for (int a = first, z; a < h->beats; a = z, bar++) {
            for (z = a + 1; z < h->beats && h->place[z]; z++) ;
            for (int i = a; i < z; i++) s->number[i] = bar + (float)(i - a) / (z < h->beats ? z - a : 4);
        }

    // Eight bars before the first of the good drops
    const double length = (double)frames / rate;
    double from = 0;
    if (h->sure == HEARD_BARS && h->parts && !(before && !before->heard && before->pcm == pcm)) {
        const Part *best = h->part + h->best, *p = h->part;
        while (p < best && (p->kind != PART_DROP || p->power < .85f * best->power || p->better < .6f * best->better)) p++;
        int drop = p->kind == PART_DROP ? p->bar : 0;
        for (int k = 0; k < 3; k++) {
            const float d = (float)length - known[k].length;
            if (d < .4f && d > -.4f) for (int i = 0; i < h->bars; i++) if (h->bar[i] < known[k].drop + .5f) drop = i;
        }
        if (drop > 8) from = h->bar[drop - 8];
    }
    s->start = (long)(from * rate + .5);
    s->zero = from > 0 ? bar_at(s, from) : whole(bar_at(s, 0) + .1);      // a song that begins with a part of a bar begins inside of bar 0
    // After the last second the file begins again. The bars go on counting upwards there, by whole phrases
    s->turn = (whole(bar_at(s, length) - bar_at(s, 0)) + 8) / 8 * 8;
    if (before && !before->heard && before->pcm == pcm) {   // it plays already: from its own pace to the true bars, never backwards
        s->joined = asked;
        double far = bar_at(s, asked) - bar_at(before, asked);
        s->soft = 1 + 8 * (far < 0 ? -far : far);
        for (int k = 0; k < LEVELS; k++) for (int i = 0; i < before->steps; i++) s->live[k][i] = before->live[k][i];
    }
    publish(s);
}

const Heard *song_heard(void) { const Song *s = own; return s ? s->heard : 0; }

// ---- what music.c asks for -------------------------------------------------------------------------------------------
float song_length(const Song *s) { return (float)s->frames / s->rate; }

void song_render(const Song *s, float *stereo, long first, long frames) {
    static long expected = -1;
    static float fade = 1;
    long at = (long)(((int64_t)first + s->start) % s->frames);
    if (first != expected) fade = 0;                // the beginning, or a jump: fade in over a third of a second
    expected = first + frames;
    float up = 3.f / s->rate;
    for (; frames--; at++) {
        if (at >= s->frames) at = 0;
        *stereo++ = s->pcm[2 * at] * fade; *stereo++ = s->pcm[2 * at + 1] * fade;
        if (fade < 1) fade = smaller(1, fade + up);
    }
}

static double show_bar(const Song *s, double t, int round) {
    double bar = bar_at(s, t) + (round ? s->turn : 0) - s->zero;
    return bar > 0 ? bar : 0;
}
double song_bar_of(double second) {
    const Song *s = own;
    return s ? show_bar(s, second, second * s->rate + .5 < s->start) : 0;
}

void song_at(const Song *s, double t, Beat *b) {
    double length = (double)s->frames / s->rate, in_file, bar, w = 1;
    t -= whole(t / length) * length;
    asked = t;
    in_file = t + (double)s->start / s->rate;
    const int round = in_file >= length;
    if (round) in_file -= length;
    bar = show_bar(s, in_file, round);
    if (t < s->joined + s->soft && s->heard) {
        w = t < s->joined ? 0 : (t - s->joined) / s->soft;
        w = w * w * (3 - 2 * w);
        bar = in_file * PACE + (bar - in_file * PACE) * w;
    }
    b->t = (float)t; b->bar = (float)bar; b->k = (float)(t / length);
    b->beat = (float)(bar * 4 - whole(bar * 4));
    float v[LEVELS], f;
    for (int k = 0; k < LEVELS; k++) {
        double x = in_file * 100 - (s->heard ? .3 : 1);        // .3: the picture of the sound hears an attack a little before it comes; 1: no foresight
        int i = whole(x), i0 = i < 0 ? 0 : i >= s->steps ? s->steps - 1 : i, i1 = i0 + 1 < s->steps ? i0 + 1 : i0;
        f = (float)(x - i);
        v[k] = (s->level[k][i0] + (s->level[k][i1] - s->level[k][i0]) * f) * (1 / 255.f);
        if (w < 1 && i0 < LIVE) v[k] = s->live[k][i0] * (1 / 255.f) * (1 - (float)w) + v[k] * (float)w;
    }
    b->low = v[0]; b->mid = v[1]; b->high = v[2]; b->kick = v[3]; b->snare = v[4]; b->lead = v[5];
    b->all = smaller(1, .35f * v[0] + .25f * v[1] + .2f * v[2] + .15f * v[5] + .25f * larger(v[3], v[4]));
}
