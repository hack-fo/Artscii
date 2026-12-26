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
    double bpm, raw_bpm; float score[4], *jump, *drive; int bars, phrase, drop;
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
enum { PIECE = 4096, SHORT = 1024, SETS = 4 };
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
// The beats per step. First every piece of 20 s says on its own how much it likes a tempo.
static double tempo(const float *x, int n, double per_minute) {                     // per_minute: 1 beat a minute in beats per step
    double best = 0, f = 174 * per_minute;                                          // silence has no tempo
    int pieces = (n + PIECE - 1) / PIECE, i, k, j;
    for (j = 0; j <= 240; j++) {
        double sum = 0, at = (120 + j * .25) * per_minute;
        for (k = 0; k < SETS; k++)
            for (i = 0; i < pieces; i += 1 + pieces / 48) {
                Wave w = piece(x + i * PIECE, i < pieces - 1 ? PIECE : n - i * PIECE, at * times[k]);
                sum += weight[k] * root(w.re * w.re + w.im * w.im);
            }
        if (sum > best) { best = sum; f = at; }
    }
    return f;
}
// Then short pieces of 5 s are laid end to end, and only the exact tempo keeps them all in step.
// Tries f + j * step for j = -reach..reach, gives back the best, and how well it fits.
static double exact(const float *x, int n, double f, double step, int reach, double *fits) {
    static Wave part[SETS][1024];
    int pieces = (n + SHORT - 1) / SHORT, i, k, j, best = 0;
    if (pieces > 1024) pieces = 1024;                                               // an hour and a half is enough
    for (k = 0; k < SETS; k++) for (i = 0; i < pieces; i++)
        part[k][i] = piece(x + i * SHORT, n - i * SHORT < SHORT ? n - i * SHORT : SHORT, f * times[k]);
    for (*fits = 0, j = -reach; j <= reach; j++) {
        double sum = 0;
        for (k = 0; k < SETS; k++) {
            Wave s = { 0, 0 };
            for (i = 0; i < pieces; i++) {
                Wave t = turn((f + j * step) * i * times[k] * SHORT), p = part[k][i];
                s.re += p.re * t.re - p.im * t.im; s.im += p.re * t.im + p.im * t.re;
            }
            sum += weight[k] * root(s.re * s.re + s.im * s.im);
        }
        if (sum > *fits) { *fits = sum; best = j; }
    }
    return f + best * step;
}

// ---- the whole analysis --------------------------------------------------------------------------------------------
void song_analyse(const float *pcm, long frames, int rate) {
    if (!pcm || rate < 8000 || frames < rate) { own = 0; return; }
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

    // 2. tempo. Whole numbers are what people choose: take one if it fits (nearly) as well, or else a half
    double steps = (double)rate / hop, minute = 1 / (60 * steps), f = tempo(on, n, minute), step, fits, also;
    for (step = .02; step > .0002; step *= .2) f = exact(on, n, f, step * minute, 14, &fits);
    double bpm = f / minute, near = whole(bpm + .5), half = whole(bpm) + .5;
#ifdef SONG_TEST
    s->raw_bpm = bpm;
#endif
    exact(on, n, half * minute, 0, 0, &also);
    if (also > .99 * fits) bpm = half;
    exact(on, n, near * minute, 0, 0, &also);
    if (also > .98 * fits) bpm = near;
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
    double first = (at + off / (sum + 1e-9f)) / 128 * beat + .05;

    // 4. which beat is the one, and which bars begin a phrase of eight?
    // deep, under = bass of every beat, power = how full it is, news = how different the next four beats are from the last four
    int beats = (int)((n - 1 - first) / beat), o, one = 0, phrase = 0;
    float *deep = mem((beats + 64) * sizeof(float)), *under = mem((beats + 64) * sizeof(float)), *power = mem((beats + 64) * sizeof(float)), *news = mem((beats + 64) * sizeof(float));
    float comb[32], low[4], energy[4], snare[4], mid[4], full[BANDS], top = -1e9f, all = 1e-9f;
    for (k = 0; k < BANDS; k++) full[k] = share_of(band[k], n, .9f) + 1e-9f;
    for (b = 0; b < beats; b++) {
        double a = first + b * beat;
        deep[b] = log_2(1 + mean(band[0], n, a, a + beat) / quiet[0]);
        under[b] = smaller(1.3f, mean(band[0], n, a, a + beat) / full[0]);
        power[b] = .5f * under[b] + .25f * smaller(1.3f, mean(band[2], n, a, a + beat) / full[2])
                 + .25f * smaller(1.3f, mean(band[4], n, a, a + beat) / full[4]);
        if (b >= 4 && b + 4 < beats) for (k = 0; k < BANDS; k++) {
            float x = log_2(1 + mean(band[k], n, a, a + 4 * beat) / quiet[k]) - log_2(1 + mean(band[k], n, a - 4 * beat, a) / quiet[k]);
            news[b] += x * x;
        }
        all += news[b];
    }
    for (o = 0; o < 32; o++) for (comb[o] = 0, b = o; b < beats; b += 32) comb[o] += news[b];
    for (o = 0; o < 4; o++) {
        low[o] = energy[o] = snare[o] = mid[o] = 1e-9f;
        for (b = o; b < beats; b += 4) {
            double a = first + b * beat;
            low[o] += most(rise[0], n, a); energy[o] += deep[b]; mid[o] += most(rise[2], n, a);
            snare[o] += root(most(rise[1], n, a) * most(rise[3], n, a));
        }
    }
    float low4 = low[0] + low[1] + low[2] + low[3], energy4 = energy[0] + energy[1] + energy[2] + energy[3];
    float snare4 = snare[0] + snare[1] + snare[2] + snare[3], mid4 = mid[0] + mid[1] + mid[2] + mid[3];
    for (o = 0; o < 4; o++) {
        // Learned from ten songs: the one has the deep attack and the most bass, two (and four) the snare, three is
        // the emptiest; and what changes in the song changes every 32 beats, on a one.
        int p = o;
        for (b = o; b < 32; b += 4) if (comb[b] > comb[p]) p = b;
        float score = 5.2f * low[o] / low4 + 30 * energy[o] / energy4 + 1.8f * log_2(comb[p] / all * 32 + 1e-3f)
                    + 4 * (1.7f * snare[(o + 1) & 3] + .65f * snare[(o + 3) & 3] - 1.4f * snare[(o + 2) & 3]) / snare4 - 9.6f * mid[(o + 2) & 3] / mid4;
#ifdef SONG_TEST
        s->score[o] = score;
#endif
        if (score > top) { top = score; one = o; phrase = p >> 2; }
    }
    s->bar = 240 / bpm;
    s->bar0 = (first + one * beat) / steps;
    int bars = (beats - one) / 4;
    float *drive = mem((bars + 32) * sizeof(float)), *jump = mem((bars + 32) * sizeof(float));
    for (b = 0; b < bars; b++) drive[b] = mean(power, beats, one + 4 * b, one + 4 * b + 4);

    // 5. drops: from here on it is louder than before and stays so, and the bass comes in (a snare roll is loud, too, but
    // has none). The first of the good ones is where it begins
    float best_jump = 0;
    int drop = 0;
    for (b = 2; b < bars - 8; b++) {
        float before = mean(drive, bars, b - 4, b), after = mean(drive, bars, b, b + 8), later = mean(drive, bars, b + 8, b + 16);
        float bass = mean(under, beats, one + 4 * b, one + 4 * b + 8) - mean(under, beats, one + 4 * b - 8, one + 4 * b);
        jump[b] = after + .4f * later - before + .5f * (mean(drive, bars, b, b + 2) - drive[b - 1]) + .9f * bass + (b % 8 == phrase ? .08f : 0);
        if (jump[b] > best_jump) best_jump = jump[b];
    }
    for (b = 2; b < bars - 8 && !drop; b++) {
        if (jump[b] < .72f * best_jump) continue;
        for (drop = b, k = b + 1; k < b + 8 && k < bars - 8; k++) if (jump[k] > jump[drop]) drop = k;     // the best one near
    }
    // One of the three songs? Then length, tempo and beat fit (another file of it may begin up to 60 ms earlier or later).
    for (k = 0; k < (int)(sizeof known / sizeof *known); k++) {
        double beat_s = 60 / known[k].bpm, late = (s->bar0 - known[k].bar0) / beat_s;
        late = (late - whole(late + .5)) * beat_s;
        float longer = (float)n / (float)steps - known[k].length;
        if (longer > .4f || longer < -.4f || bpm - known[k].bpm > .05 || known[k].bpm - bpm > .05 || late > .06 || late < -.06) continue;
        s->bar = 240 / known[k].bpm;
        s->bar0 = known[k].bar0 + (late > .008 || late < -.008 ? late : 0);
        drop = known[k].drop;
    }
    double from_s = s->bar0 + (drop > 8 ? drop - 8 : 0) * s->bar;
    s->start = (long)(from_s * rate);
    if (s->start < 0) s->start = 0;
    s->bars_to_start = drop > 8 ? drop - 8 : 0;
    // After the last second the file begins again. The bars go on counting upwards there, by whole phrases.
    int in_file = whole(((double)frames / rate - s->bar0) / s->bar) + 1 + whole(s->bar0 / s->bar + 1);
    s->turn = (in_file + 7) / 8 * 8;

    // 6. Kick or snare? The hits on the one are kicks for the most part, those on two and four snares, those on the odd
    // sixteenths neither. What each kind sounds like in this song (five bands over 40 ms, and how much the bass grows)
    // then tells for every hit where it belongs.
    enum { KINDS = 3, MARKS = BANDS + 1 };
    float kind[KINDS][MARKS], spread[MARKS], count[KINDS];
    unsigned char *hit[KINDS];
    for (o = 0; o < KINDS; o++) { hit[o] = mem(n); count[o] = 1e-9f; for (k = 0; k < MARKS; k++) kind[o][k] = 0; }
    for (k = 0; k < MARKS; k++) spread[k] = 0;
    for (int pass = 0; pass < 3; pass++) {      // the averages, how far hits lie from them, and then all hits
        for (i = 6; i < n - 10; i++) {
            float v = larger(drum[0][i], drum[1][i]), sound[MARKS], far[KINDS] = { 0, 0, 0 };
            for (k = i - 4; k <= i + 4 && v > .3f; k++) if (larger(drum[0][k], drum[1][k]) > v) v = 0;
            if (v <= .3f) continue;
            for (k = 0; k < BANDS; k++) sound[k] = log_2(1 + mean(band[k], n, i, i + 8) / quiet[k]);
            sound[BANDS] = log_2(1 + mean(band[0], n, i + 2, i + 10) / quiet[0]) - log_2(1 + mean(band[0], n, i - 6, i - 1) / quiet[0]);
            double x = ((i + .5 - first) / beat - one) * 4;
            int near16 = whole(x + .5), q = near16 & 15;
            q = q == 0 ? 0 : q == 4 || q == 12 ? 1 : q & 1 ? 2 : -1;
            if (pass < 2) {
                if (x - near16 > .25 || near16 - x > .25 || q < 0) continue;
                count[q] += !pass;
                for (k = 0; k < MARKS; k++)
                    if (!pass) kind[q][k] += sound[k]; else spread[k] += (sound[k] - kind[q][k]) * (sound[k] - kind[q][k]);
                continue;
            }
            for (q = o = 0; o < KINDS; o++) {
                for (k = 0; k < MARKS; k++) far[o] += (sound[k] - kind[o][k]) * (sound[k] - kind[o][k]) * spread[k];
                if (far[o] < far[q]) q = o;
            }
            hit[q][i] = (unsigned char)(smaller(1, v) * 255);
        }
        for (k = 0; k < MARKS; k++)
            if (!pass) for (o = 0; o < KINDS; o++) kind[o][k] /= count[o];
            else if (pass == 1) spread[k] = 1 / (spread[k] / (count[0] + count[1] + count[2]) + .03f);
    }

    // 7. levels: up at once, down slowly
    static const float fall[LEVELS] = { 90, 90, 80, 90, 110, 0 };               // milliseconds
    static const unsigned char of[LEVELS] = { 0, 1, 4, 0, 0, 2 };               // which band
    for (k = 0; k < LEVELS; k++) {
        const float *x = band[of[k]];
        float floor = share_of(x, n, .08f), top = share_of(x, n, .97f) + 1e-9f, v = 0, keep = power2(-1442.695f / ((fall[k] + 1) * (float)steps));
        s->level[k] = mem(n);
        for (i = 0; i < n; i++) {
            float y = k ? x[i] : mean(x, n, i - 2, i + 3);          // one wave of the bass is longer than a step
            y = k == 3 || k == 4 ? hit[k - 3][i] / 255.f : smaller(1, larger(0, (y - floor) / (top - floor)));
            if (k == 5) v += (y - v) * (y > v ? .1f : .05f);         // the melody: not the drums in between
            else v = larger(v * keep, y);
            s->level[k][i] = (unsigned char)(v * 255 + .5f);
        }
    }
#ifdef SONG_TEST
    s->bpm = bpm; s->bars = bars; s->jump = jump; s->drive = drive; s->phrase = phrase; s->drop = drop;
#endif
    __atomic_store_n(&own, s, __ATOMIC_RELEASE);        // only now, with everything in place: from here on this song plays
}

// ---- what music.c asks for -------------------------------------------------------------------------------------------
float song_length(const Song *s) { return (float)s->frames / s->rate; }

void song_render(const Song *s, float *stereo, long first, long frames) {
    static long expected = -1;
    static float fade = 1;
    long at = (long)(((int64_t)first + s->start) % s->frames);
    if (first != expected) fade = 0;            // the beginning, or a jump: fade in over a third of a second
    expected = first + frames;
    float up = 3.f / s->rate;
    for (; frames--; at++) {
        if (at >= s->frames) at = 0;
        *stereo++ = s->pcm[2 * at] * fade; *stereo++ = s->pcm[2 * at + 1] * fade;
        if (fade < 1) fade = smaller(1, fade + up);
    }
}

void song_at(const Song *s, double t, Beat *b) {
    double length = (double)s->frames / s->rate, in_file, bar;
    t -= whole(t / length) * length;
    in_file = t + (double)s->start / s->rate;
    bar = (in_file - s->bar0) / s->bar;
    if (in_file >= length) { in_file -= length; bar = (in_file - s->bar0) / s->bar + s->turn; }
    bar -= s->bars_to_start;
    if (bar < 0) bar = 0;
    b->t = (float)t; b->bar = (float)bar; b->k = (float)(t / length);
    b->beat = (float)(bar * 4 - whole(bar * 4));
    double x = in_file * s->rate / s->hop - .5;
    int i = whole(x), k;
    float f = (float)(x - i), v[LEVELS];
    for (k = 0; k < LEVELS; k++) {
        int i0 = i < 0 ? 0 : i >= s->count ? s->count - 1 : i, i1 = i0 + 1 < s->count ? i0 + 1 : i0;
        v[k] = (s->level[k][i0] + (s->level[k][i1] - s->level[k][i0]) * f) * (1 / 255.f);
    }
    b->low = v[0]; b->mid = v[1]; b->high = v[2]; b->kick = v[3]; b->snare = v[4]; b->lead = v[5];
    b->all = smaller(1, .35f * v[0] + .25f * v[1] + .2f * v[2] + .15f * v[5] + .25f * larger(v[3], v[4]));
}
