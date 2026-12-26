// song.c - somebody's own song: plays it, and says at every moment where in the bar it is and how loud.
// What there is to know about it comes from listen.c.
#include "song.h"
#include "app.h"
#include "decode.h"
#include "director.h"

#define PACE .25
struct Song {
    const float *pcm;
    long frames, start;                             // where the show begins, in frames
    int rate;                                       // of the file
    Rate *card;                                     // from there to the rate of the sound card
    unsigned mark;                                  // see song_number()
    const Heard *heard;
    float *number;                                  // of every beat: bars since the first one
    double zero, turn;                              // number of bar 0 of the show; bars of a whole round
    struct Show *show;
};
const Song *volatile own;
float song_ms;

static float larger(float a, float b) { return a > b ? a : b; }
static float smaller(float a, float b) { return a < b ? a : b; }
static int whole(double x) { int i = (int)x; return i > x ? i - 1 : i; }              // rounds down

// Bars since the first one, at second t of the file. No beat, or not known yet: four seconds a bar, slower than any song.
static double bar_at(const Song *s, double t) {
    const Heard *h = s->heard;
    if (!h->sure || h->beats < 2) return t * PACE;
    int a = 0, z = h->beats - 1;                    // the beat before t: halve until found; outside of all beats the nearest two go on
    while (z - a > 1) { int m = (a + z) / 2; if (h->beat[m] <= t) a = m; else z = m; }
    return s->number[a] + ((double)s->number[z] - s->number[a]) * (t - h->beat[a]) / ((double)h->beat[z] - h->beat[a]);
}

// Only with everything in place, and in one step: from here on this song plays. The two before may still be in use just now (every
// file comes twice), the one before that is not.
static void publish(Song *s) {
    static Song *old[3];
    __atomic_store_n(&own, s, __ATOMIC_RELEASE);
    if (old[2]) { give((void *)old[2]->heard); give(old[2]->number); give(old[2]->card); give(old[2]->show); give(old[2]); }
    old[2] = old[1]; old[1] = old[0]; old[0] = s;
}

static void hear_and_play(const float *pcm, long frames, int rate, int all) {
    const double began = now();
    Heard *h = listen(pcm, all || frames < 30L * rate ? frames : 30L * rate, rate);       // half a minute is heard before it begins
    Song *s = take(sizeof *s);
    song_ms = (float)((now() - began) * 1000);
    if (!h || !s || !(s->card = rate_new(rate, song_rate)) || !(s->number = take((size_t)h->beats * 4 + 4))) return;      // no memory: nothing changes
    s->pcm = pcm; s->frames = frames; s->rate = rate; s->heard = h;
    if (!all) {                                     // of 30 seconds only the levels count
        h->sure = h->parts = 0;
        for (int k = 0; k < 6; k++) h->level[k][h->steps - 1] = 0;
    }
    // A number that belongs to this song, from its first 20 seconds: is each sixteenth of them louder than the one before? The last bit: does it begin loud?
    const int64_t many = smaller(frames, 20.f * rate);
    float sum = 0, before = 0, top = 0, early = 0;
    s->mark = 1;
    for (int64_t i = 1; i <= 1 << 16; i++) {
        const float x = pcm[((i * many - 1) >> 16) * 2];
        sum += x < 0 ? -x : x;
        if (i & 0xfff) continue;
        s->mark = s->mark * 2 + (sum > before); before = sum;
        top = larger(top, sum);
        if (i <= 0x2000) early = larger(early, sum);
        sum = 0;
    }
    s->mark = s->mark * 2 + (early > .5f * top);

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

    // A song begins with its first second. Only in a build with COMPOSED: eight bars before the bar at that second
    const double length = (double)frames / rate;
    double from = 0;
    if (COMPOSED > 0) for (int i = 8; i < h->bars; i++) if (h->bar[i] < COMPOSED + .5) from = h->bar[i - 8];
    s->start = (long)(from * rate + .5);
    s->zero = from > 0 ? bar_at(s, from) : whole(bar_at(s, 0) + .1);      // a song that begins with a part of a bar begins inside of bar 0
    // After the last second the file begins again. The bars go on counting upwards there, by whole phrases
    s->turn = (whole(bar_at(s, length) - bar_at(s, 0)) + 8) / 8 * 8;
    s->show = direct_song(s);
    if (!all || COMPOSED > 0) paused = 0, clock_set(0, 0);         // first the clock: the new song is never asked for a second of the old one
    publish(s);
    if (!all || COMPOSED > 0) sound_order++;
}
void song_start(const float *pcm, long frames, int rate) { hear_and_play(pcm, frames, rate, 0); }
void song_analyse(const float *pcm, long frames, int rate) { hear_and_play(pcm, frames, rate, 1); }

const Heard *song_heard(const Song *s) { return s->heard; }
unsigned song_number(const Song *s) { return COMPOSED > 0 ? 0 : s->mark; }
struct Show *song_show(const Song *s) { return s->show; }

// ---- what music.c asks for -------------------------------------------------------------------------------------------
float song_length(const Song *s) { return (float)s->frames / s->rate; }

void song_render(const Song *s, float *stereo, int64_t first, long frames) {
    static int64_t expected = -1;
    static float fade = 1;
    if (first != expected) fade = 0;                // the beginning, or a jump: fade in over a third of a second
    expected = first + frames;
    rate_play(s->card, s->pcm, s->frames, s->start, first, stereo, frames);
    for (; frames--; stereo += 2) {
        stereo[0] *= fade; stereo[1] *= fade;
        fade = smaller(1, fade + 3.f / song_rate);
    }
}

// ---- a file ------------------------------------------------------------------------------------------------------------
// It plays as soon as its first minute is decoded; when all of it has been heard, the show made for it takes over.
float *song_before;
static float *now_playing;
static void begun(const float *pcm, long frames, int rate) {
    if (!(song_rate = card_rate())) song_rate = rate;
    if (frames < rate || COMPOSED > 0) return;      // shorter than a second is no song; the composed show has to know its first second
    song_start(pcm, frames, rate);
}
int song_load(const char *path) {
    float *pcm = 0;
    long frames;
    size_t bytes;
    int rate = 0;
    void *file = file_load(path, &bytes);
    decode_begun = begun;
    const int ok = file && decode(file, bytes, &pcm, &frames, &rate) && frames >= rate;
    give(file);
    if (!ok) { give(pcm); return 0; }
    song_analyse(pcm, frames, rate);
    song_before = now_playing; now_playing = pcm;
    return 1;
}

static double show_bar(const Song *s, double t, int round) {
    double bar = bar_at(s, t) + (round ? s->turn : 0) - s->zero;
    return bar > 0 ? bar : 0;
}
double song_bar_of(const Song *s, double second) { return show_bar(s, second, second * s->rate + .5 < s->start); }
int song_bars(const Song *s) { return (int)song_bar_of(s, (double)(s->start ? s->start : s->frames) / s->rate - .01); }

// Between two steps of 10 ms. The picture of the sound hears an attack a little before it comes: .3 steps.
void song_levels(const Song *s, double second, float level[6]) {
    const double x = second * 100 - .3;
    const int last = s->heard->steps - 1, i = whole(x), i0 = i < 0 ? 0 : i < last ? i : last, i1 = i0 < last ? i0 + 1 : last;
    for (int k = 0; k < 6; k++) {
        const unsigned char *of = s->heard->level[k];
        level[k] = (of[i0] + (of[i1] - of[i0]) * (float)(x - i)) * (1 / 255.f);
    }
}

void song_at(const Song *s, double t, Beat *b) {
    double length = (double)s->frames / s->rate, in_file, bar;
    t -= whole(t / length) * length;
    in_file = t + (double)s->start / s->rate;
    const int round = in_file >= length;
    if (round) in_file -= length;
    bar = show_bar(s, in_file, round);
    b->t = (float)t; b->bar = (float)bar; b->k = (float)(t / length);
    b->beat = (float)(bar * 4 - whole(bar * 4));
    float v[6];
    song_levels(s, in_file, v);
    b->low = v[0]; b->mid = v[1]; b->high = v[2]; b->kick = v[3]; b->snare = v[4]; b->lead = v[5];
    b->all = smaller(1, .35f * v[0] + .25f * v[1] + .2f * v[2] + .15f * v[5] + .25f * larger(v[3], v[4]));
}
