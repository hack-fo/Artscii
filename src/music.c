// music.c - one drum & bass track, 174 beats a minute, 88 bars, made by arithmetic only: no samples, no library.
//
// Everything runs in blocks of 32 frames. A note starts at the beginning of a block (at most 0.7 ms early or late),
// so the length of the song and the place of every note are whole numbers, and each pass of the code gives the same bits.
// For the same bits on every machine: 32-bit floats, only + - * / and conversions, no fused multiply-add, no reordering.
// (Build this file without -ffast-math and with -ffp-contract=off.)  docs/MUSIC.md explains score and sounds.
#include "demo.h"
#include "song.h"
#include "tone.h"
#ifdef __FAST_MATH__
#error "music.c must be built without -ffast-math"
#endif

enum { N = 32, BARS = 88, SLOTS = BARS / 2, STEPS = BARS * 16 };   // a slot is two bars, a pattern of 32 sixteenths

// ---------------------------------------------------------------- the score
enum { KICK, SNARE, GHOST, HAT, OPEN, RIM, CRASH, BASS, GROWL, HOOK, ARP, LEVEL, TRACKS };

// Patterns of 32 sixteenths. Drums: how hard (1-9). Bass and growl: see below. '.' = nothing new, '-' = note off.
static const char pat[][33] = {
    // kick
    /* a */ "9.........9.....9.........9.....",
    /* b */ "9.........9.....9..7......9..6..",
    /* c */ "8...8...8...8...8...8...8...8...",
    /* d */ "9.....8.........9.....8...8.....",      // half time
    /* e */ "9.........9.....9..8..8.........",      // before a fill
    // snare
    /* f */ "....9.......9.......9.......9...",
    /* g */ "........9...............9.......",      // half time
    /* h */ "4...4...4...4...5...5...5...5...",      // rolls
    /* i */ "5.5.5.5.6.6.6.6.6666777788899...",
    /* j */ "....9.......9.......9..9..9.9.99",      // fill
    // ghost notes
    /* k */ ".......3.2.....3.......3.2....23",
    /* l */ "..2....4.2.....4.2.....3.2.4..34",
    // hats
    /* m */ "4.7.4.7.4.7.4.7.4.7.4.7.4.7.4.75",
    /* n */ "52735273527352735273527352735275",
    /* o */ "..3...3...3...3...3...3...3...3.",
    // open hat, ride
    /* p */ "..7...7.8.7...7...7...7.8.7...7.",
    /* q */ "6.7.6.7.8.7.6.7.6.7.6.7.8.7.6.7.",
    // rim
    /* r */ "...5..4....5..3....5..4..5...3..",
    /* s */ "...4..................4.........",
    // crash
    /* t */ "9...............................",
    // bass: half tones above the root of the chord, 7 = fifth, c = octave
    /* u */ "0.......-.0...0.0.....0.-.0...7.",
    /* v */ "0.....0.-.0...c.0..0..0.-.0.7.c.",
    /* w */ "0...............................",
    /* x */ "0.........-.0.0.0.........0.c.7.",
    /* y */ "0..0..0.-.0..0..0..0..0.0.-.c.7.",
    // growl: which vowel to begin with (1-5)
    /* z */ "........1.-3..-...........4.-.2.",
    /* A */ "......2.-.....4.....1..3..-5.3.1",
    /* B */ "1.....3...5...-.2...4...1.3.5.4.",
    // hook, one line for each chord: a = C4, b = C#4 ... m = C5
    /* C */ "h..c..h.j...k.j.h..c..f.c.......",
    /* D */ "j..a..j.m...o.m.j..f..h.f.......",
    /* E */ "h..d..h.j...k.j.h..d..f.d.......",
    /* F */ "g..c..g.j...k.m.k..j..g.j.......",
    /* G */ "h..c..h.j...k.j.h..c..f.o..m..k.",
    /* H */ "j..a..j.m...o.m.j..f..h.m..o..m.",
    /* I */ "h..d..h.j...k.j.h..d..f.k..j..h.",
    /* J */ "g..c..g.j...k.m.o..m..j.o..p..s.",
    // arpeggio: which note of the chord, 4-7 = an octave higher
    /* K */ "02134253021342530213425302134256",
    // level of everything (echo and room ring on)
    /* L */ "5...............................",
    /* M */ "6...............................",
    /* N */ "6...............6...........0...",      // the last beat before a drop is empty
    /* O */ "8...............................",
    /* P */ "9...............................",
};
static const char order[TRACKS][SLOTS + 1] = {
//   intro  build  drop 1                     break  drop 2                            out
//   0      8      16     24     32           40     48     56     64     72           80
    "...." "ccc." "aaba" "aabe" "babe" "..c." "abae" "bbbe" "dd.." "bbbe" "aa..",   // kick
    "...." "..hi" "fffj" "fffj" "fffj" "..hi" "fffj" "fffj" "gghi" "fffj" "ff..",
    "...." "...." "kkkk" "kkkk" "llll" "...." "llll" "llll" "k..." "llll" "kk..",
    "..oo" "mmm." "mmmm" "mmmm" "nnnn" "...." "nnnn" "nnnn" "mm.." "nnnn" "mmoo",
    "...." "...." "..pp" "pppp" "pppp" "...." "pppp" "qqqq" "...." "qqqq" "p...",
    "ss.." "...." "rrrr" "rrrr" "rrrr" "...." "rrrr" "rrrr" "ss.." "rrrr" "rrss",
    "...." "...." "t..." "t..." "t.t." "t..." "t.t." "t.t." "t..." "t.t." "t...",
    "wwww" "www." "uuuu" "uuuv" "vvvv" "ww.." "yyyy" "vvvv" "xx.." "vvyy" "wwww",
    "...." "...." "zzAz" "z.z." "zzzA" "...." "AAAB" "z.zA" "BB.." "z.zA" "....",
    "...." "CDE." "...F" "CDEF" "GHIJ" "CDE." "...." "GHIJ" "..I." "IHGJ" "C.E.",
    "KKKK" "KKKK" "...." "...." "KKKK" "KKKK" "...." "...." "..KK" "KKKK" "KKKK",
    "L..M" "...N" "O..." "...." "P..." "L..N" "O..." "P..." "O.MN" "P..." "O.ML",
};
static const char chords[SLOTS + 1] = "0123" "0123" "0123" "0123" "0123" "0123" "0123" "0123" "0023" "2103" "0123";
static const signed char root[4] = { 31, 29, 27, 26 };                       // G1 F1 Eb1 D1, as MIDI notes
static const signed char tones[4][4] = { { 55, 58, 62, 69 }, { 53, 57, 60, 67 }, { 51, 58, 62, 67 }, { 54, 57, 60, 66 } };
// Slow moves: where a control stands at the end of every slot (0-9). It goes there in a straight line; only when the
// slot begins with a crash it is there at once.
enum { PAD, PADCUT, LEADCUT, BASSVOL, BASSCUT, RISE, MOVES };
static const char moves[MOVES][SLOTS + 1] = {
    "4566" "6678" "2222" "2222" "3333" "7778" "2222" "3333" "5567" "4444" "5554",
    "1122" "3457" "3333" "3333" "4444" "3457" "3333" "4444" "3357" "5555" "4321",
    "2222" "1247" "5555" "6667" "7788" "3457" "5555" "7788" "3468" "8899" "6543",
    "5555" "7775" "9999" "9999" "9999" "6664" "9999" "9999" "9999" "9999" "8765",
    "1111" "1123" "4455" "4456" "5566" "1123" "5566" "6677" "3345" "6778" "4321",
    "0000" "0259" "0000" "0000" "0003" "0259" "0000" "0003" "0049" "0000" "0000",
};
// Drum voices: a tone that falls, a second tone, noise. A hit of the score starts one or more of them.
typedef struct {
    float hz, sweep, sweep_ms, tone, hold_ms, tone_ms, ratio, second;        // falls from hz+sweep to hz; second tone = hz*ratio
    float noise, noise_ms, metal, lo, hi, drive, pan, room, wide;            // noise between lo and hi, metal 0..1, drive, -1..1, to the room, left differs from right
} Drum;
static const Drum kit[] = {
    //  hz sweep  ms  tone hold  ms  ratio 2nd | noise  ms metal  lo     hi   drive pan  room   wide
    {  50, 330,  15, 1.00, 45,  55, 0,    0,     0,    1, 0,   100,  9000, 1.6f, 0,    .00f, 0    },    // 0 kick: body
    { 170,1400,   3,  .60f, 2,   9, 0,    0,    .80f,  5, 0,  2000, 14000, 1.2f, 0,    .02f, 0    },    // 1 kick: click
    { 196, 120,  12,  .85f, 8,  58, 1.71f,.35f, .10f, 60, 0,   300,  5000, 1.8f, 0,    .10f, 0    },    // 2 snare: body
    { 400, 0,     5,  0,    1,   1, 0,    0,    1.00f, 62, 0,   750,  7000, 2.2f, 0,    .10f, .20f },    // 3 snare: crack
    { 400, 0,     5,  0,    1,   1, 0,    0,    .50f,140, .1f,2200, 12000, 1.2f, 0,    .35f, .50f },    // 4 snare: tail
    { 220, 60,   10,  .30f, 2,  30, 1.6f, .3f,  .45f, 35, 0,  1200,  8000, 1.2f,-.15f, .15f, .30f },    // 5 ghost
    { 400, 0,     5,  0,    1,   1, 0,    0,    .55f, 17, .4f,7500, 17000, 1.0f, .25f, .02f, .30f },    // 6 hat
    { 400, 0,     5,  0,    1,   1, 0,    0,    .40f, 75, .5f,6500, 16000, 1.0f,-.2f,  .05f, .45f },    // 7 open hat, ride
    { 830, 200,   4,  .40f, 1,  16, 1.47f,.6f,  .12f, 10, 0,  2000,  9000, 1.0f,-.45f, .25f, 0    },    // 8 rim
    { 400, 0,     5,  0,    1,   1, 0,    0,    .60f,600, .4f,3500, 15000, 1.0f, .1f,  .30f, .55f },    // 9 crash
    {  34,  60, 110,  .80f, 60,330, 0,    0,    .10f,250, 0,   100,  1500, 1.4f, 0,    .20f, 0    },    // 10 boom under the crash
};
enum { DRUMS = sizeof kit / sizeof *kit };

// ---------------------------------------------------------------- arithmetic
static int rate, blocks;                                 // blocks in one round of the song
static float per_hz;                                     // hertz -> phase step

static float clip(float x) {                             // soft clipping, 1 at 3
    if (x > 3) return 1;
    if (x < -3) return -1;
    return x * (27 + x * x) / (27 + 9 * x * x);
}
static float knee(float x) {                             // straight up to .65, then bending over to 1
    float a = x < 0 ? -x : x;
    if (a <= .65f) return x;
    a = .65f + .35f * clip((a - .65f) * (1 / .35f));
    return x < 0 ? -a : a;
}
static float decay(float ms) { return power2(-1442.695f / (ms * rate)); }                      // factor per frame, 1/e after ms
static u32 step_of(float hz) { return (u32)(int)(hz * per_hz); }
static float pitch(float note) { return 440 * power2((note - 69) * (1 / 12.f)); }

// A saw tooth without the hard edge (which would fold back as wrong notes). d = 2 * step / 2^32.
static float saw(u32 phase, float d) {
    float s = (float)(int32_t)phase * (1.f / 2147483648.f), x;
    if (s + 1 < d) { x = (s + 1) / d; return s - (x + x - x * x - 1); }
    if (1 - s < d) { x = (s - 1) / d; return s - (x * x + x + x + 1); }
    return s;
}

static Cut cut(float hz, float k, int kind) { return cut_at(step_of(hz), k, kind); }

static float two(Mem *m, const Cut *c, float x) { return filter(m + 1, c + 1, filter(m, c, x)); }
static float hiss_of(u32 *seed) {                        // white noise
    *seed = *seed * 1664525 + 1013904223;
    return (float)(int32_t)*seed * (1.f / 2147483648.f);
}

// A stack of saws: number 0, 3, 6.. in the middle, 1, 4, 7.. left, 2, 5, 8.. right.
typedef struct { u32 p[12], step[12]; float d[12], gain[12]; } Stack;
static void tune(Stack *v, int i, float hz, float gain) {
    v->step[i] = step_of(hz); v->d[i] = v->step[i] * (1.f / 1073741824.f); v->gain[i] = gain;
}
static void saws(Stack *v, int n, float *y) {            // one frame, left and right
    y[0] = y[1] = 0;
    for (int i = 0, side = 0; i < n; i++, side = side == 2 ? 0 : side + 1) {
        float x = saw(v->p[i], v->d[i]) * v->gain[i];
        v->p[i] += v->step[i];
        if (side != 2) y[0] += x;
        if (side != 1) y[1] += x;
    }
}

// ---------------------------------------------------------------- everything that sounds, and its memory
enum { BELLS = 4, LINES = 8 };
typedef struct { u32 p, q, seed; int age; float fall, tone, noise, vel; Mem f[2], g[2]; } Hit;
static struct {
    int block, next[TRACKS];                             // the block to come, the next sixteenth of every track
    Hit hit[DRUMS];
    int kick_age, snare_age;                             // frames since the last one
    float duck;                                          // side chain: how far the drums push the rest down
    float all, want;                                     // level of everything
    struct { Stack v; u32 p; int on; float note, want, level, open; Mem f[2][4]; } bass;
    struct { u32 p, q; int on, from, to; float note, level, t; Mem f[2][3]; } growl;
    struct { Stack v; int on; float note, want, level, open; Mem f[2][2]; } hook;
    struct { Stack v; Mem f[2][2]; } pad;
    struct { u32 p, q, dp, dq; float level, pan; } bell[BELLS];
    int bells;
    Mem rise[2], echo_f[2][2], room_f;
    u32 rise_seed;
    float damp[LINES];
    float lean[2], gain, need, late[2 * N];              // the constant part, taken out; limiter
    int at;                                              // frames since the start, for the places in echo and room
} s;
static float *echo[2], *room[LINES];                     // delay lines
static int echo_len, room_len[LINES];
static float room_keep[LINES];

enum { SUB = DRUMS, REESE, GROWLS, LEAD, PADS, BELL, WIND, PARTS };
static const float volume[PARTS] = {
//  kick  click snare crack tail  ghost hat   open  rim   crash boom  sub   reese growl hook  pad   bells wind
    1.0f, .55f, .75f, .95f, .90f, .75f,1.10f, .95f, .60f, .90f, .60f, .46f, .24f, .30f, .36f, .12f, .15f, .25f };
static const float send[PARTS - SUB][2] = {              // to echo, to room (the drums have theirs in kit[])
    { 0, 0 }, { 0, 0 }, { 0, .07f }, { .22f, .14f }, { 0, .30f }, { .40f, .30f }, { 0, .20f } };

// The block in the making: drums and music, left and right in turn; what goes to echo and room; the side chain.
static float drum[2 * N], music[2 * N], to_room[N], to_echo[N], duck[N], out[2 * N];
#ifdef MUSIC_TEST
unsigned music_mute;                                     // tests: leave parts out
#define MUTED(part) (music_mute >> (part) & 1)
#else
#define MUTED(part) 0
#endif
static void put(int part, int i, int c, float x) {
    if (MUTED(part)) return;
    x *= volume[part];
    music[2 * i + c] += x;
    to_echo[i] += x * send[part - SUB][0];
    to_room[i] += x * send[part - SUB][1];
}

// ---------------------------------------------------------------- the score in time
static int step_start(int step) { return (int)((int64_t)step * blocks / STEPS); }
static int swing(int track) { return track == GHOST || track == HAT || track == RIM || track == ARP; }
static int late_by(int track, int step) { return (step & 1) && swing(track) ? blocks / (STEPS * 8) : 0; }   // odd sixteenths come 1/8 of a step late
static int cell(int track, int step) {
    int c = order[track][step >> 5];
    return c == '.' ? '.' : pat[c <= 'Z' ? c - 'A' + 26 : c - 'a'][step & 31];
}
static float level_at(int block) {                       // level of everything at this place, 0..1
    for (int c, step = (int)((int64_t)block * STEPS / blocks); step >= 0; step--)
        if ((c = cell(LEVEL, step)) != '.') return (c - '0') * (1 / 9.f);
    return 0;
}
static float move(int row, int block) {                  // 0..1
    float x = (float)block * SLOTS / blocks;
    int i = (int)x, to = moves[row][i] - '0', from = order[CRASH][i] == '.' ? moves[row][i ? i - 1 : SLOTS - 1] - '0' : to;
    return (from + (to - from) * (x - i)) * (1 / 9.f);
}

// ---------------------------------------------------------------- notes begin
static void strike(int drum, float vel) {
    Hit *h = &s.hit[drum];
    const Drum *d = &kit[drum];
    h->p = h->q = 0; h->seed = 77777u * (drum + 1); h->age = 0;
    h->fall = d->sweep; h->tone = d->tone; h->noise = d->noise; h->vel = vel;
}
static void start(int track, int step) {
    int c = cell(track, step), chord = chords[step >> 5] - '0';
    if (order[track][step >> 5] == '.') {                // an empty slot ends the note
        if (track == BASS) s.bass.on = 0;
        if (track == GROWL) s.growl.on = 0;
        if (track == HOOK) s.hook.on = 0;
    }
    if (c == '.') return;
    float vel = (c - '0') * (1 / 9.f);
    switch (track) {
    case KICK:  strike(0, vel); strike(1, vel); s.kick_age = 0; break;
    case SNARE: strike(2, vel); strike(3, vel); strike(4, vel); if (c > '6') s.snare_age = 0; break;
    case GHOST: strike(5, vel); break;
    case HAT:   strike(6, vel); break;
    case OPEN:  strike(7, vel); break;
    case RIM:   strike(8, vel); break;
    case CRASH: strike(9, vel); strike(10, vel); break;
    case BASS:
        s.bass.on = c != '-';
        if (s.bass.on) { s.bass.want = root[chord] + (c == 'c' ? 12 : c - '0'); s.bass.open = 1; }
        break;
    case GROWL:
        s.growl.on = c != '-';
        if (s.growl.on) {
            s.growl.from = c - '1'; s.growl.to = (c - '1' + 2) % 5; s.growl.t = 0;
            s.growl.note = root[chord] + 24;
        }
        break;
    case HOOK:
        s.hook.on = 1; s.hook.want = 60 + c - 'a'; s.hook.open = 1;
        if (s.hook.level < .01f) s.hook.note = s.hook.want;
        break;
    case LEVEL: s.want = vel; break;
    case ARP: {
        int i = s.bells++ & (BELLS - 1);
        float hz = pitch(tones[chord][(c - '0') & 3] + (c > '3' ? 24 : 12));
        s.bell[i].dp = step_of(hz); s.bell[i].dq = step_of(hz * 2.76f);
        s.bell[i].p = s.bell[i].q = 0; s.bell[i].level = (step & 3) == 0 ? 1.f : .6f; s.bell[i].pan = i & 1 ? .8f : .2f;
        break; }
    }
}

// ---------------------------------------------------------------- one block of 32 frames
static float side(int age, float ms, float depth) {      // 1 = untouched; drops at the hit, comes back in a curve
    float x = age / (ms * .001f * rate);
    return x >= 1 ? 1 : 1 - depth * (1 - x) * (1 - x);
}
static float glide(float *v, float want, float speed) {  // goes a part of the way, says where it was
    float old = *v;
    *v += (want - old) * speed;
    return old;
}
static float between(float a, float b, int i) { return a + (b - a) * i * (1.f / N); }

static void drums(int block) {
    // "Metal" is six square waves that do not fit together; their phase follows from the time alone.
    static const float clang[6] = { 411, 609, 739, 1045, 1267, 1601 };
    static float metal[N];
    int i, k;
    for (i = 0; i < N; i++) metal[i] = 0;
    for (k = 0; k < 6; k++) {
        u32 d = step_of(clang[k]), p = d * ((u32)block * N);
        for (i = 0; i < N; i++, p += d) metal[i] += (int32_t)p < 0 ? -.3f : .3f;
    }
    for (k = 0; k < DRUMS; k++) {
        const Drum *d = &kit[k];
        Hit *h = &s.hit[k];
        if (h->tone + h->noise < 1e-4f) continue;
        float fallen = decay(d->sweep_ms), tone = decay(d->tone_ms), hiss = decay(d->noise_ms), hold = d->hold_ms * .001f * rate;
        float up = k == 2 ? 1 + .8f * move(RISE, block) : 1;                    // the snare climbs in a roll
        float vel = h->vel * volume[k], left = (1 - d->pan) * vel, right = (1 + d->pan) * vel;
        Cut f[2] = { cut(d->lo, 1, HIGH), cut(d->hi, 1, LOW) };
        for (i = 0; i < N; i++) {
            float hz = d->hz * up + h->fall, x = h->tone * (sine(h->p) + d->second * sine(h->q)), n, apart = 0;
            h->p += step_of(hz); h->q += step_of(hz * d->ratio); h->fall *= fallen;
            if (h->age++ > hold) h->tone *= tone;
            n = hiss_of(&h->seed);
            n += d->metal * (metal[i] - n);
            x = clip((x + h->noise * two(h->f, f, n)) * d->drive);
            if (d->wide > 0) apart = h->noise * two(h->g, f, hiss_of(&h->seed)) * d->drive * d->wide * vel;
            h->noise *= hiss;
            if (MUTED(k)) continue;
            drum[2 * i] += x * left + apart; drum[2 * i + 1] += x * right - apart; to_room[i] += x * vel * d->room;
        }
        if (h->tone < 1e-4f) h->tone = 0;                // numbers near zero would be slow
        if (h->noise < 1e-4f) h->noise = 0;
    }
}

// A pure sine below, above it saws that beat against each other, through two wandering notches and a low pass.
static void bass(int block, float place) {
    static const float tune_[4] = { 2, 2.017f, 1.985f, 4.01f };
    if (!s.bass.on && s.bass.level < 1e-3f) return;
    glide(&s.bass.note, s.bass.want, .3f);
    s.bass.open *= decay(130 / (float)N);
    float hz = pitch(s.bass.note), l0 = glide(&s.bass.level, s.bass.on, .15f), deep = move(BASSVOL, block), y[2];
    float wave = sine((u32)(int)(place * (65536 / 16.f)) << 16);              // once round in a bar
    for (int k = 0; k < 4; k++) tune(&s.bass.v, k, hz * tune_[k], k < 3 ? 1 : .5f);
    Cut f[4] = { cut(115, 1, HIGH), cut(620 * power2(1.5f * wave), 1.3f, NOTCH), cut(2200 * power2(-1.2f * wave), 1.3f, NOTCH),
                 cut(240 * power2(4.4f * move(BASSCUT, block) + 1.6f * s.bass.open), .8f, LOW) };
    for (int i = 0; i < N; i++) {
        float g = between(l0, s.bass.level, i) * duck[i] * deep, low = clip(1.3f * sine(s.bass.p)) * g;
        s.bass.p += step_of(hz);
        saws(&s.bass.v, 4, y);
        for (int c = 0; c < 2; c++) {
            Mem *m = s.bass.f[c];
            put(SUB, i, c, low);
            float x = clip(2 * filter(m + 1, f + 1, clip(1.4f * filter(m, f, y[c]))));
            put(REESE, i, c, clip(2 * two(m + 2, f + 2, x)) * g);
        }
    }
}

// A tone bent by another one (FM), then the mouth: three filters that glide from vowel to vowel.
static void growl(void) {
    static const float vowel[5][2] = { { 320, 700 }, { 460, 900 }, { 780, 1250 }, { 480, 1900 }, { 300, 2500 } };      // u o a e i
    static const float mouth[3] = { .25f, .30f, .60f };
    if (!s.growl.on && s.growl.level < 1e-3f) return;
    const float *from = vowel[s.growl.from], *to = vowel[s.growl.to];
    float l0 = glide(&s.growl.level, s.growl.on, .2f), hz = pitch(s.growl.note), t = s.growl.t += N / (.17f * rate);
    if (t > 1) t = 1;
    float f1 = from[0] + (to[0] - from[0]) * t, f2 = from[1] + (to[1] - from[1]) * t;
    float bend = 20000 + 50000 * sine((u32)(int)(t * 16384) << 16);           // how far the second tone bends the first, in 1/65536 turns
    u32 dp = step_of(hz * (1 + .15f * (1 - t) * (1 - t))), dq = step_of(hz * .5f);
    Cut f[2][3] = { { cut(f1, .22f, BAND), cut(f2, .18f, BAND), cut(2900, .3f, BAND) },
                    { cut(f1 * 1.05f, .22f, BAND), cut(f2 * .94f, .18f, BAND), cut(3300, .3f, BAND) } };
    for (int i = 0; i < N; i++) {
        float x = sine(s.growl.p + ((u32)(int)(bend * sine(s.growl.q)) << 16)) + .5f * saw(s.growl.p, dp * (1.f / 1073741824.f));
        s.growl.p += dp; s.growl.q += dq;
        x = clip(2.2f * x);
        for (int c = 0; c < 2; c++) {
            float y = .25f * x;
            for (int k = 0; k < 3; k++) y += mouth[k] * filter(&s.growl.f[c][k], &f[c][k], x);
            put(GROWLS, i, c, clip(2.2f * y) * between(l0, s.growl.level, i) * duck[i]);
        }
    }
}

// Six saws side by side, and six more an octave higher.
static void hook(int block) {
    static const float wide[6] = { 1, 1.0024f, .9975f, 1.0061f, 1.0098f, .9907f };
    if (!s.hook.on && s.hook.level < 1e-3f) return;
    glide(&s.hook.note, s.hook.want, .12f);              // slides quickly into the note
    s.hook.open *= decay(180 / (float)N);
    float hz = pitch(s.hook.note), l0 = glide(&s.hook.level, s.hook.on ? .55f + .45f * s.hook.open : 0, .12f), y[2];
    for (int k = 0; k < 12; k++) tune(&s.hook.v, k, hz * (k < 6 ? wide[k] : 2 * wide[k - 6]), k < 6 ? 1 : .8f);
    Cut f[2] = { cut(360, 1, HIGH), cut(300 * power2(5 * move(LEADCUT, block) + 1.2f * s.hook.open), .7f, LOW) };
    for (int i = 0; i < N; i++) {
        saws(&s.hook.v, 12, y);
        for (int c = 0; c < 2; c++)
            put(LEAD, i, c, clip(.4f * two(s.hook.f[c], f, y[c])) * between(l0, s.hook.level, i) * (.3f + .7f * duck[i]));
    }
}

// The chord, three saws for every note.
static void pad(int block) {
    static const float wide[3] = { 1, 1.0043f, .9958f };
    const signed char *chord = tones[chords[(int)((int64_t)block * SLOTS / blocks)] - '0'];
    float level = move(PAD, block), y[2];
    for (int k = 0; k < 12; k++) tune(&s.pad.v, k, pitch(chord[k / 3]) * wide[k % 3], k % 3 ? 1 : .6f);
    Cut f[2] = { cut(180, 1, HIGH), cut(200 * power2(6 * move(PADCUT, block)), .8f, LOW) };
    for (int i = 0; i < N; i++) {
        saws(&s.pad.v, 12, y);
        for (int c = 0; c < 2; c++) put(PADS, i, c, two(s.pad.f[c], f, y[c]) * level * level * (.2f + .8f * duck[i]));
    }
}

// The bells of the arpeggio, and the wind that rises before a drop.
static void bells_and_wind(int block) {
    float fade = decay(150), rise = move(RISE, block);
    for (int k = 0; k < BELLS; k++) {
        float l = s.bell[k].level;
        if (l < 1e-3f) continue;
        for (int i = 0; i < N; i++, l *= fade) {
            float x = l * sine(s.bell[k].p + ((u32)(int)(l * 9000 * sine(s.bell[k].q)) << 16));
            s.bell[k].p += s.bell[k].dp; s.bell[k].q += s.bell[k].dq;
            put(BELL, i, 0, x * (1 - s.bell[k].pan)); put(BELL, i, 1, x * s.bell[k].pan);
        }
        s.bell[k].level = l;
    }
    if (rise < .01f) return;
    Cut band = cut(300 * power2(5 * rise), .5f, BAND);
    for (int i = 0; i < 2 * N; i++) put(WIND, i >> 1, i & 1, filter(&s.rise[i & 1], &band, hiss_of(&s.rise_seed)) * rise * rise);
}

// Echo: three sixteenths, left and right in turn. Room: eight delay lines that feed each other.
static void space(float all0) {
    Cut f[2] = { cut(3800, 1.2f, LOW), cut(350, 1.2f, HIGH) }, high = cut(300, 1.2f, HIGH);
    for (int i = 0; i < N; i++, s.at++) {
        float g = between(all0, s.all, i) * .85f, l, r, x, sum = 0, v[LINES];
        int e = s.at % echo_len, k;
        drum[2 * i] *= g; drum[2 * i + 1] *= g; music[2 * i] *= g; music[2 * i + 1] *= g;
        l = two(s.echo_f[0], f, echo[0][e]);
        r = two(s.echo_f[1], f, echo[1][e]);
        echo[0][e] = to_echo[i] * g + .48f * r + 1e-15f; // the tiny number keeps the tail away from the slow range near zero
        echo[1][e] = .48f * l + 1e-15f;
        music[2 * i] += l; music[2 * i + 1] += r;
        x = filter(&s.room_f, &high, to_room[i] * g + .25f * (l + r));
        for (k = 0; k < LINES; k++) {
            s.damp[k] += (room[k][s.at % room_len[k]] - s.damp[k]) * .42f;
            v[k] = s.damp[k] * room_keep[k];
            sum += v[k];
        }
        sum *= -2.f / LINES;
        for (k = 0; k < LINES; k++) {
            room[k][s.at % room_len[k]] = v[k] + sum + (k & 1 ? -x : x) + 1e-15f;
            drum[2 * i + (k >> 2)] += k & 1 ? -v[k] : v[k];
        }
    }
}

static void make_block(void) {
    int i, k, b = s.block;
    for (i = 0; i < 2 * N; i++) drum[i] = music[i] = 0;
    for (i = 0; i < N; i++) to_room[i] = to_echo[i] = 0;
    for (k = 0; k < TRACKS; k++)                         // at most one new note per track and block
        if (s.next[k] < STEPS && b >= step_start(s.next[k]) + late_by(k, s.next[k])) start(k, s.next[k]++);

    float duck0 = s.duck, all0 = glide(&s.all, s.want, .2f);
    s.duck = side(s.kick_age, 160, .95f) * side(s.snare_age, 120, .6f);
    s.kick_age += N; s.snare_age += N;
    for (i = 0; i < N; i++) duck[i] = between(duck0, s.duck, i);
    drums(b);
    bass(b, (float)b * STEPS / blocks);
    growl();
    hook(b);
    pad(b);
    bells_and_wind(b);
    space(all0);

    // Everything together: the drums and the whole are clipped softly, then a limiter that sees one block ahead.
    static float mix[2 * N];
    float peak = 0, from = s.gain, next, to = s.gain + (1 - s.gain) * .012f;  // it lets go slowly
    for (i = 0; i < 2 * N; i++) {
        float x = knee(drum[i]) + music[i];
        s.lean[i & 1] += (x - s.lean[i & 1]) * .0007f;
        x = mix[i] = knee(x - s.lean[i & 1]);
        if (x < 0) x = -x;
        if (x > peak) peak = x;
    }
    next = peak > .78f ? .78f / peak : 1;                // what the new block needs
    if (to > s.need) to = s.need;
    if (to > next) to = next;
    for (i = 0; i < 2 * N; i++) { out[i] = s.late[i] * between(from, to, (i >> 1) + 1); s.late[i] = mix[i]; }
    s.gain = to; s.need = next;

    if (++s.block == blocks) { s.block = 0; for (k = 0; k < TRACKS; k++) s.next[k] = 0; }     // round again, tails go on
}

// ---------------------------------------------------------------- what the others call
static int64_t at_frame;                                 // the frame music_render() expects next

static void jump(int block) {                            // forget everything, begin at this block
    unsigned char *p = (unsigned char *)&s;
    for (size_t i = 0; i < sizeof s; i++) p[i] = 0;
    for (int i = 0; i < echo_len; i++) echo[0][i] = echo[1][i] = 0;
    for (int k = 0; k < LINES; k++) for (int i = 0; i < room_len[k]; i++) room[k][i] = 0;
    s.block = block; s.gain = s.need = s.duck = 1; s.kick_age = s.snare_age = rate; s.want = level_at(block);
    for (int k = 0; k < TRACKS; k++) while (s.next[k] < STEPS && step_start(s.next[k]) + late_by(k, s.next[k]) < block) s.next[k]++;
}
void music_init(int r) {
    static const short primes[LINES] = { 1129, 1327, 1543, 1777, 1987, 2239, 2521, 2843 };      // frames at 48000
    rate = r; per_hz = 4294967296.f / r;
    blocks = (int)(((int64_t)BARS * 240 * r + 174 * N / 2) / (174 * N));
    echo_len = (int)((int64_t)3 * blocks * N / STEPS);
    for (int c = 0; c < 2; c++) echo[c] = mem(echo_len * sizeof(float));
    for (int k = 0; k < LINES; k++) {
        room_len[k] = (int)((int64_t)primes[k] * r / 48000);
        room[k] = mem(room_len[k] * sizeof(float));
        room_keep[k] = power2(-9.97f * room_len[k] / (1.5f * r));                               // 60 dB down after 1.5 s
    }
    jump(0); at_frame = 0;
}
float music_length(void) { const Song *o = own; return o ? song_length(o) : (float)blocks * N / rate; }

void music_render(float *stereo, int64_t first, long frames) {
    const Song *o = own;
    if (o) { song_render(o, stereo, first, frames); return; }
    long round = (long)blocks * N;
    if (first != at_frame) {                             // a jump: run up over two bars, so that echo and room are there
        long b = (long)(first % round / N), a = b - 2 * blocks / BARS;
        jump(a < 0 ? 0 : (int)a);
        while (s.block < b) make_block();
        if (first % N) make_block();
        at_frame = first;
    }
    for (; frames--; at_frame++) {
        int i = (int)(at_frame % N);
        if (!i) make_block();
        *stereo++ = out[2 * i]; *stereo++ = out[2 * i + 1];
    }
}

// Bar, beat and levels at second t, from the score alone: it needs no sound to have been made, any thread may ask.
static float ring(int track, int block, float ms, int least) {     // the last hit, dying away
    int step = (int)((int64_t)block * STEPS / blocks);
    for (int i = 0; i < 17 && step >= 0; i++, step--) {            // one bar back is enough
        int c = cell(track, step), age = block - step_start(step) - late_by(track, step);
        if (c != '.' && c != '-' && c >= least && age >= 0)
            return (track < BASS ? (c - '0') * (1 / 9.f) : 1) * power2(age * N * -1442.695f / (ms * rate));
    }
    return 0;
}
static int held(int track, int block) {                            // is a note on?
    int step = (int)((int64_t)block * STEPS / blocks);
    for (int i = 0; i < 65 && step >= 0; i++, step--) {
        if (order[track][step >> 5] == '.') return 0;
        int c = cell(track, step);
        if (c != '.') return c != '-';
    }
    return 0;
}
static float upto1(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }

void music_at(double t, Beat *b) {
    const Song *o = own;
    if (o) { song_at(o, t, b); return; }
    double length = (double)blocks * N / rate, bar;
    t -= (double)(int64_t)(t / length) * length; if (t < 0) t += length;
    int at = (int)(t * rate / N);
    if (at >= blocks) at = blocks - 1;
    bar = t / length * BARS;
    b->t = (float)t; b->bar = (float)bar; b->k = (float)(bar / BARS);
    b->beat = (float)(bar * 4 - (int)(bar * 4));
    float all = level_at(at), rise = move(RISE, at);
    float kick = ring(KICK, at, 90, 0), snare = ring(SNARE, at, 110, 0);
    float free = 1 - .8f * kick; if (free > 1 - .5f * snare) free = 1 - .5f * snare;      // what the side chain leaves
    float high = ring(HAT, at, 60, 0), open = ring(OPEN, at, 110, 0), crash = ring(CRASH, at, 500, 0);
    b->kick = all * kick; b->snare = all * snare;
    b->low  = all * upto1((held(BASS, at) ? free * move(BASSVOL, at) : 0) + .6f * kick);
    b->lead = all * (held(HOOK, at) ? ring(HOOK, at, 260, 0) * .7f + .3f : .5f * ring(ARP, at, 120, 0));
    b->mid  = all * upto1((held(GROWL, at) ? .75f * free : 0) + .45f * b->lead + .5f * move(PAD, at) * free);
    b->high = all * upto1(.6f * high + .6f * open + .7f * snare + .5f * crash + rise);
    b->all  = upto1(.35f * b->low + .25f * b->mid + .2f * b->high + .15f * b->lead + .25f * (b->kick > b->snare ? b->kick : b->snare));
}
