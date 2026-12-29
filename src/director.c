// director.c - see director.h. Once for every song:
//
//   strokes_of()   every stroke of kick and snare
//   plan_of()      1  where the scene changes: the best way through the borders of the parts that listen() found
//                  2  how strong every act is
//                  3  which scene, how fast, in which colours
#include "director.h"
#include "song.h"
#include "app.h"
#include "text.h"
#include "vec.h"

enum { CUTS = 4096, ACTS = 1024, MOST = 1 << 16, FULL = 1 << 16 };         // borders, acts of the director, strokes, acts of a plan: enough for hours
#define DESIGN .7273f                           // bars a second of the music the scenes were made for

// ---------------------------------------------------------------- the strokes
// Built-in music, and songs whose bars are sure: a stroke is looked for on every sixteenth; it is there when the level jumps up.
// The built-in music says exactly what it plays. In a song that is only listened to, hats and voices look like snares now and
// then, and a cymbal drowns the kick: whatever hits on two and four is the snare, whatever hits on the one is the kick, and
// other kicks have to be a quarter away from the last.
// Only the beat is sure, or the song is in 3/4: strokes are looked for everywhere. No beat, or not heard yet: the same, but all of them are soft.
// A whole bar without a kick, or without a snare: soft ones on their places, so that nothing on the stage ever stands still.
typedef struct Show {                           // all that is made for one song
    int strokes, bars;                          // how many strokes, how many bars
    int number;                                 // of the song; 0: the built-in music
    float heard[2][OWN_LUCK];                   // what was heard in it, 0..1, see demo.h: in the first 30 s, for the first act, for the show begins before the rest is known; and in all of it
    int first, acts, opening, soft;             // the acts that play begin with `first`. soft: no beat, the scenes come out of the dark and go back into it
    float end;                                  // the last sound; 0: the built-in music, always light
    Act plan[FULL];
    struct { float pace, age; } speed[FULL];    // see director.h
    Stroke stroke[MOST];
} Show;
enum { SOFT = 4 };                              // bit 0: kick, 1: snare; times SOFT: half as hard

static void level_at(const Song *s, double t, float *v) {       // 2 high, 3 kick, 4 snare
    Beat x;
    if (s) { song_levels(s, t, v); return; }
    music_at(t, &x);
    v[2] = x.high; v[3] = x.kick; v[4] = x.snare;
}

static void strokes_of(Show *w, const Song *own, const Heard *h) {
    const float length = own ? song_length(own) : music_length();
    Beat x;
    if (!own) music_at(length - .01, &x);
    w->bars = (own ? song_bars(own) : (int)x.bar) + 1;
    int strokes = 0;
    const int sure = own ? h->sure : HEARD_BARS, grid = !own || (sure == HEARD_BARS && h->metre == 4), steps = !own ? w->bars * 16 : grid ? h->beats * 4 - 4 : h->steps;
    float last[3] = { -9, -9, -9 }, before = -9, real[2] = { -9, -9 };      // bars: the last one kept of each kind, the one before that of `any`; the last that was no made-up one
    for (int i = 0; i < steps; i++) {
        float t = i * .01f;
        if (!own) t = i * (length / steps);
        else if (grid) { const float *b = h->beat + i / 4; t = b[0] + (b[1] - b[0]) * (i & 3) * .25f; }
        float bar = own ? (float)song_bar_of(own, t) : i / 16.f, now_[6], was[6], hit_[2] = { 0, 0 }, high = 0;
        if (grid) bar = floor1(bar * 16 + .5f) / 16;
        const int at = (int)(bar * 16);
        level_at(own, t - .020f, was);
        for (int j = 0; j < (grid ? 5 : 1); j++) {
            level_at(own, t - .006f + j * .012f, now_);
            for (int k = 0; k < 2; k++) hit_[k] = max1(hit_[k], now_[3 + k]);
            if (j < 3) high = now_[2] - was[2];
        }
        int is = 0, out = 0;
        for (int k = 0; k < 2; k++) if (hit_[k] > (own ? .45f : .28f) && hit_[k] > was[3 + k] * 1.4f) is |= (hit_[k] < .45f || !sure ? SOFT : 1) << k;
        if (own && grid) {
            const float loud = max1(hit_[0], hit_[1]);
            is = (at & 7) == 4 ? 2 * (loud > .35f) : at & 15 ? is & 1 & ~at : loud > .3f || high > .15f;
        }
        for (int k = 0; k < 2; k++) {
            if (is & (1 | SOFT) << k) real[k] = bar;
            else if (sure && bar - real[k] > 1.01f && (at & (k ? 7 : 15)) == 4 * k) is |= SOFT << k;
        }
        for (int k = 0; k < 3; k++) {                           // a roll counts as eighths
            if (!(is & (1 | SOFT) * (k + 1)) || bar - last[k] < (own && grid && !k && at & 3 ? .24f : .1f)) continue;
            // In a roll the light of every stroke is soft, or the whole picture flashes more than three times a second.
            const int roll = k == 2 && bar - before < .3f;
            if (k == 2) before = last[2];
            last[k] = bar;
            out |= (is & (k + 1) && !roll ? 1 : 2) << 2 * k;
        }
        if (out && strokes < MOST) w->stroke[strokes++] = (Stroke){ bar, out };
    }
    w->strokes = strokes;
}

// ---------------------------------------------------------------- what belongs to the song alone
int made;
float tint[6][3], sides[6][3];
static int luck, again;                         // number of the song; how often the scene was there before
static const float *heard;

float vary(int what, float from, float to, float usual) {
    return luck ? mix1(from, to, what < OWN_LUCK ? heard[what] : hash1((float)luck, what + (what < OWN_ACT ? 0 : 128 * again))) : usual;
}
int choose(int what, int many, int usual) { return luck ? (int)min1(vary(what, 0, (float)many, 0), many - .5f) : usual; }

static void hear(float *is, const Heard *h) {
    float sum[6] = { 0 }, all = 1e-3f, hits = 0, soft = 0, even = 0;
    const int steps = h->steps;
    for (int i = 1; i < steps; i++) {
        float now_ = 0;
        for (int k = 0; k < 6; k++) sum[k] += h->level[k][i];
        for (int k = 0; k < 3; k++) now_ += h->level[k][i];
        for (int k = 3; k < 5; k++) hits += h->level[k][i] > 90 && h->level[k][i - 1] <= 90;
        all += now_;
        soft += (now_ - soft) * .01f; const float x = soft - all / i; even += x < 0 ? -x : x;    // against the average up to here
    }
    // half of 136 songs are below the first number; the second one spreads them evenly over 0..1
    static const short half[5][2] = { { 370, 110 }, { 270, 54 }, { 32, 40 }, { 220, 30 }, { 314, 65 } };
    const float x[5] = { sum[0] / all, sum[2] / all, hits / steps, even / all, sum[5] / all };
    for (int i = 0; i < 5; i++) is[i] = 1 / (1 + pow1(half[i][0] * .001f / max1(x[i], 1e-4f), half[i][1] * .1f));
}

// The six colours of the built-in show and the sides of its cube, in the order of stage.h. A song has six others, from a wheel of eight that glow:
// 0 turquoise, 1 ice, 2 blue, 3 violet, 4 pink, 5 ruby, 6 fire, 7 gold, 0 again. PINK, which covers half the picture, and VIOLET, which lies in the
// dark, are neighbours between ice and ruby: a whole ground in gold or green is mud. The other four come from the other side of the wheel and
// stand out. The order of an act says which of the two is PINK and which goes where: 0 for quiet ones, 1 for loud ones, 2 for what comes back,
// 3 and 4 only by hand.
static const float usual[12][3] = { { .16f, .80f, 1.25f }, { 1.25f, .80f, .16f }, { 1.30f, .22f, .72f }, { .50f, .26f, 1.35f }, { .10f, 1.10f, .62f }, { 1.35f, .40f, .10f },
    { 1.25f, .20f, .66f }, { 1.15f, .30f, .06f }, { .98f, .98f, 1.10f }, { 1.20f, .86f, .10f }, { .10f, .62f, 1.30f }, { .10f, 1.02f, .42f } };

enum { MINE = OWN_LUCK + 80 };                                  // numbers for vary(): colours 0 to 5 and 26 to 37, cast 8 to 15 and 25; the room has 16 to 24

static void colour(float *to, float at, float light) {          // where on the wheel
    static const signed char wheel[9][3] = { { 8, 73, 86 }, { 13, 57, 107 }, { 20, 34, 116 }, { 50, 21, 116 }, { 110, 14, 64 }, { 112, 9, 39 }, { 112, 29, 3 }, { 108, 62, 3 }, { 8, 73, 86 } };
    at -= 8 * floor1(at / 8);
    const int i = (int)at;
    float t = at - i;
    if (i == 5 || i == 7) t = t > .5f;                          // between ruby and fire lies salmon, between gold and turquoise olive: not those
    for (int k = 0; k < 3; k++) to[k] = mix1(wheel[i][k], wheel[i + 1][k], t) * light * (1 / 80.f);
}

static void colours_of(int set) {
    // where each of the six lies, off its place; the middle between PINK and VIOLET, how far they are from it; the order, first side and first colour
    // of the cube; how far the others are apart
    enum { MID = 6, APART, WHO, TURN, SIDE, WIDE, LIGHT = 26 };
    static const signed char range[12][2] = { { 35, 45 }, { 35, 45 }, { 0, 0 }, { 0, 0 }, { 35, 45 }, { 35, 45 }, { 19, 41 }, { 6, 11 }, { 0, 60 }, { 0, 60 }, { 15, 37 }, { 4, 14 } };     // in tenths
    for (int i = 0; i < 36; i++) (i < 18 ? tint : sides)[i / 3 % 6][i % 3] = usual[i / 3][i % 3];
    if (!luck) return;
    float v[12];
    for (int i = 0; i < 12; i++) v[i] = vary(MINE + (i < 6 ? 32 + i : i - 6), range[i][0] * .1f, range[i][1] * .1f, 0);
    const int who = (int)v[WHO] + set;
    for (int i = 0; i < 6; i++) {
        float *to = sides[(i + (int)v[TURN]) % 6];
        colour(tint[i], v[MID] + v[i] + (i / 2 == 1 ? (who + i) % 2 ? v[APART] : -v[APART] : ((i + who) % 3 - 1) * v[WIDE]), vary(MINE + LIGHT + i, i == 3 ? .5f : .8f, i == 3 ? .8f : 1.1f, 0));
        colour(to, v[SIDE] + 1.6f * i, i & 1 ? 1 : .6f);
        if (i == 5) for (int k = 0; k < 3; k++) to[k] = k < 2 ? 1.05f : 1.4f;         // nearly white: a cold one, or it was grey where it is dim
    }
}

// ---------------------------------------------------------------- the plan
extern const Scene scene_title, scene_cube, scene_tunnel;
enum { CUBE = 1, KNOT, TUNNEL, TOWER, WHIRL, MIRRORS, CALM = 0, MIDDLE, BUILD, STRONG };   // the numbers of scene_list; how strong an act is
// For every scene of scene_list: how well it fits a calm act, one in the middle, a build-up, a strong one;
// and what a song that likes it has much of: OWN_... "": never by itself.
static const char kinds[][8] = { "", "00182", "14270", "", "46361", "45362", "84714", "35351", "56244" };

static float seconds;                                           // of a bar, in this act

// A scene fills its act; but it is at most as fast as in the built-in show, times `quick`: with too little time it stops before its end.
static void act(Show *w, const Scene *s, float from, float to, float bars, float room, int turned, float quick) {
    const float usual = DESIGN * seconds, pace = min1((to - from) / max1(room, .01f), quick * usual);
    w->speed[w->acts].pace = pace; w->speed[w->acts].age = max1(pace, usual);
    w->plan[w->acts++] = (Act){ s, from, bars, turned };
}

// What a song begins with is known before the song is, from its number alone: the opening and the plan begin with the same scene in
// the same colours. One of tower, whirlpool, mirrors, whatever the song likes best; a song that begins loud gets no mirrors but the knot.
static int number;                                              // of the song, see song.h; the last bit: it begins loud
static float luck_of(int what) { return hash1((float)number, what); }   // as in vary(), which only knows the song that plays
static float like(int scene) { return luck_of(MINE + 7 + scene); }
static int first_scene(void) {
    int best = number & 1 ? KNOT : MIRRORS;
    for (int i = TOWER; i < MIRRORS; i++) if (like(i) > like(best)) best = i;
    return best;
}
static int first_set(void) { return number & 1; }

static void opening(Show *w) {                                  // over and over, until the plan is ready
    const Scene *s = scene_list[first_scene()];
    w->opening = 1; w->end = 1e9f; seconds = 4;
    if (text_title.n) act(w, &scene_title, 0, 3, 1, 1, first_set(), 9);
    act(w, s, 0, s->bars * .992f, 8, 8, first_set(), .55f);
}

static void plan_of(Show *w, const Song *own, const Heard *h) {
    static struct { float at, worth, best; int part, from; } cut[CUTS];     // second; .. ; the best sum up to here, and where the act before began
    static struct { float at, bar, power; int part; } on[ACTS + 1];         // the acts: second, bar, how strong, the part it begins with
    const int high = h->best, parts = h->parts;
    const Part *part = h->part;
    const float length = song_length(own);
    // The cube turns by the bars of the music: they have to be sure, even, and neither very short nor very long
    const float one = h->sure == HEARD_BARS && h->steady ? h->bar[1] - h->bar[0] : 0;
    const int cube = one > .92f && one < 2.8f;
    const int soft = w->soft = !h->sure;

    // Some songs have long acts, some short ones: a song with many strokes rather short ones
    const float slow = .65f + .35f * (1 - w->heard[1][OWN_BUSY]) + .6f * luck_of(MINE + 25);

    // 1. Changes come only where a part begins: best of all with a drop, or where it gets much louder or softer. Where a part goes on
    // for very long also after 8, 16 .. bars of it. All ways to choose are weighed: what the borders are worth, less what it costs that
    // an act is much longer or shorter than it should be (20 s when it is loud, 30 s when it is quiet). Less than 8 s is never enough.
    int n = 1, m = 0, best = -9;
    int i = h->steps;
    while (--i > 0 && h->level[0][i] + h->level[1][i] + h->level[2][i] < 12) ;
    const float song_end = w->end = min1(length, max1(i * .01f + .5f, length - 3));
    for (int p = 0; p < parts; p++) for (int b = 0; b < part[p].bars; b += 8) {
        const float at = h->bar[part[p].bar + b], jump = part[p].better;
        if (at < 8 || n == CUTS - 1) continue;
        cut[n].at = at; cut[n].part = p;
        cut[n++].worth = b ? -.6f : 4.5f * max1(jump, -jump) - .35f + .8f * (part[p].kind == PART_DROP) + 2 * (p == high);
    }
    cut[n].at = song_end; cut[n].worth = 0; cut[n].part = parts;
    for (int j = 1; j <= n; j++) {
        cut[j].best = -1e9f;
        for (int i = 0; i < j; i++) {
            const float long_ = cut[j].at - cut[i].at, x = long_ / ((30 - 10 * part[cut[i].part].power) * slow);
            float v = cut[i].best + cut[j].worth - 1.3f * (x + 1 / x - 2);
            if (i && long_ < 8) v = -1e9f;
            if (cube && cut[i].part == high && cut[i].worth > 0 && long_ > one * 16.1f) v -= 6;         // the cube has 16 bars after the drop
            if (v > cut[j].best) cut[j].best = v, cut[j].from = i;
        }
    }
    for (int i = n; i; i = cut[i].from) m++;
    if (m > ACTS) m = ACTS;                                     // hours and hours
    for (int i = n, a = m; a >= 0; i = cut[i].from, a--) {
        float at = cut[i].at, most = 0;
        // Bars that are not sure: the moment close by where the loudness changes most, half a second before against half a second after; if there is a beat, the beat next to it
        if (a && a < m && h->sure < HEARD_BARS) for (int s = (int)(at * 100) - 200, e = s + 400; s < e; s++) {
            int sum = 0;
            if (s + 50 > h->steps) break;
            for (int k = 0; k < 3; k++) for (int j = 0; j < 50; j++) sum += h->level[k][s + j] - h->level[k][s - 1 - j];
            const float c = (float)sum;
            if (max1(c, -c) > most) most = max1(c, -c), on[a].at = s * .01f;
        }
        if (!most) on[a].at = at;
        float bar = a ? (float)song_bar_of(own, on[a].at) : 0;
        if (!soft) bar = floor1(bar * 4 + .5f) / 4;
        on[a].bar = bar; on[a].part = cut[i].part;
    }

    // 2. How strong is every act, on average over its parts?
    float top = .01f;
    for (int a = 0; a < m; a++) {
        float sum = 0, many = 1e-3f;
        int p = on[a].part;
        do {
            sum += (part[p].bars + 1e-3f) * part[p].power; many += part[p].bars;
            if (p == high) best = a;
        } while (++p < on[a + 1].part);
        on[a].power = sum / many;
        top = max1(top, on[a].power);
    }

    // 3. The scenes. The one that fits best, with some luck that belongs to the song, and not one that was just there.
    int last[16], had[16];                                      // act and set where a scene was last seen
    for (int i = 0; i < 16; i++) last[i] = had[i] = -9;
    for (int a = 0; a < m; a++) {
        const float power = on[a].power, long_ = on[a + 1].at - on[a].at;
        float bar = on[a].bar, room = on[a + 1].bar - bar, most = -1e9f, from = 0;
        int pick = 0;
        seconds = long_ / max1(room, .01f);
        if (!a && text_title.n) {                               // first the words, four seconds and up to the next bar
            from = min1(floor1(3.5f / seconds) + 1, room);
            act(w, &scene_title, 0, 3, from, from, first_set(), 9);
            bar += from; room -= from; from = 0;
        }
        const float bars = (a + 1 < m ? on[a + 1].bar : w->bars) - bar;
        const int role = part[on[a].part].kind == PART_DROP || power > .8f * top ? STRONG : a + 1 < m && part[on[a + 1].part].kind == PART_DROP ? BUILD : power > .5f * top;
        for (int i = CUBE; i < scene_count; i++) {
            const int ago = a - last[i];
            float v = (kinds[i][role] - '0') * .35f + 1.2f * hash1((float)(number + a), i) - 10.f / (ago * ago * ago);
            if (*kinds[i]) v += 4.5f * like(i) + 1.5f * w->heard[1][kinds[i][4] - '0'];
            if (i == CUBE) v -= !cube || room > 16.1f || a + 1 == best || a + 2 == best ? 99 : ago < 5 ? 3 : 0;
            if (v > most) most = v, pick = i;
        }
        // The high point is the cube's: it turns through the bars before, and with the drop it is back
        const int before = a + 1 == best && role != STRONG;
        if (cube && room < 16.1f && (a == best || (before && on[a + 2].bar - on[a + 1].bar < 16.1f))) pick = CUBE;
        if (!a) pick = first_scene();
        int turned = a ? role == STRONG || pick == CUBE : first_set();
        if (last[pick] == a - 1) turned = had[pick]; else if (turned == had[pick]) turned = 2;
        had[pick] = turned; last[pick] = a;
        const Scene *s = scene_list[pick];
        if (pick == CUBE) act(w, s, before ? 16 - room : 16, before ? 16 : 16 + room, bars, room, turned, 9);        // bar for bar
        else if (pick == KNOT && long_ > 15 && !soft) {         // it swallows the camera, and on we go inside
            const float half = floor1(room * .5f + .5f);
            act(w, s, 0, 4, half, half, turned, 9); act(w, &scene_tunnel, 0, 3.96f, bars - half, room - half, turned, 9);
        } else act(w, s, 0, pick == KNOT ? 4 : s->bars * .992f, bars, room, turned, .55f + .45f * (role == STRONG ? 1 : power));
    }
}

// ---------------------------------------------------------------- a show set by hand
Act plan_line[PLAN_MOST];
int plan_lines;

#ifdef EXTRAS
enum { ROUNDS = 2 };                            // the built-in show is two rounds of the track long
#else
enum { ROUNDS = 1 };
#endif
static double bar_of(const Song *s, double t) { return s ? song_bar_of(s, t) : t * (88 / music_length()); }

double second_of(const Song *s, double bar) {                   // halve until found: the bars only ever grow
    double a = 0, z = s ? song_length(s) : ROUNDS * music_length();
    while (z - a > 1e-4) { const double m = (a + z) / 2; if (bar_of(s, m) < bar) a = m; else z = m; }
    return z;
}

// The acts from bar `bar` on, over and over: what lies between two bars goes into the plan. The acts are those of the show that is there
// without a plan, or the one with the number `only`. The answer: where the next part of that show begins; the tunnel is one part with the knot.
static float copy(Show *w, int only, float bar, float at, float to) {
    for (int i = only; bar < to || (!only && w->plan[i].scene == &scene_tunnel); ) {
        const Act *p = w->plan + i;
        const float a = max1(at, bar), z = min1(to, bar + p->bars);
        if (a > at && z > a && a > to - 1.9f) {                 // too short to be seen: the act before goes on, slower
            const float bars = w->plan[w->acts - 1].bars;
            w->speed[w->acts - 1].pace *= bars / (w->plan[w->acts - 1].bars = bars + z - a);
        } else if (z > a) {
            w->speed[w->acts] = w->speed[i];
            w->plan[w->acts++] = (Act){ p->scene, p->from + (a - bar) * w->speed[i].pace, z - a, p->turned };
        }
        bar += p->bars;
        if (!only && ++i == w->first) i = 0;
    }
    return bar;
}

// The lines of the plan, over and over, up to the end of the music. A scene goes bar by bar with the music; in an act that is longer
// it goes slower, down to a seventh of that (as the director has it), or plays several times. The words of --title lie over what the plan begins with.
COLD void by_hand(Show *w, const Song *own) {
    const float end = own ? w->bars : 88 * ROUNDS, words = w->plan->scene == &scene_title ? w->plan->bars : 0;
    float at = 0, to;
    double off = 0;
    if (own) seconds = song_length(own) / end;
    w->first = w->acts;
    copy(w, 0, 0, 0, words);
    for (int i = 0; at < end; at = to) {
        const Act *l = plan_line + i;
        const Scene *s = l->scene;
        const float free = max1(at, words);
        if (++i >= plan_lines) i = !plan_line->scene;           // the first line only says where the others begin
        to = l->bars ? at + l->bars : copy(w, 0, 0, 1e9f, free + 1.9f);
        if (l->bars < 0) {
            const double due = second_of(own, at) + off - l->bars;
            to = (float)bar_of(own, due);
            if (!w->soft) to = floor1(to * 4 + .5f) / 4;        // on the beat; what that moves counts for the next act, so that it does not add up
            off = due - second_of(own, to);
        } else off = 0;
        to = max1(to, at + .2f);                                // the last bar may last longer than the song: seconds stand still there
        if (to > end - .1f) to = end;                           // what is left is no act: --acts rounds the bars
        int only = 0;
        if (s) {
            const float rest = s->bars - l->from;
            float bars = to - at;
            const int acts = w->acts;
            while (bars > 7 * rest) bars = floor1(bars * .5f + .5f);
            w->acts = only = FULL - 1;
            act(w, s, l->from, l->from + min1(rest, bars), bars, bars, l->turned, 9);
            w->acts = acts;
        }
        copy(w, only, only ? at : 0, free, to);
    }
}

static const Show *playing(void) { return own ? song_show(own) : 0; }
Show *direct_song(const Song *own) {
    const Show *before = playing();
    Show *w = take(sizeof *w);
    const Heard *h = own ? song_heard(own) : 0;
    if (!w) return 0;
    strokes_of(w, own, h);
    seconds = 1;
    if (!own) for (; w->acts < show_acts; w->acts++) w->plan[w->acts] = show_plan[w->acts], w->speed[w->acts].pace = w->speed[w->acts].age = 1;     // the built-in show, just as it is
    else {
        w->number = number = song_number(own) & 0xffff;
        // The first act looks as it began: with what was heard in the first 30 s alone, for how loud is loud is not the same in the whole song
        const float *first = before && before->number == number ? before->heard[0] : w->heard[1];
        hear(w->heard[1], h);
        for (int i = 0; i < OWN_LUCK; i++) w->heard[0][i] = first[i];
        if (h->parts) plan_of(w, own, h); else opening(w);
    }
    if (plan_lines) by_hand(w, own);
    return w;
}

// ---------------------------------------------------------------- for main.c
struct ActTime act_time = { 0, 1, 1 };
Stroke *stroke;
int strokes, stroke_bars;
static Show *on;
static int fresh;                                               // the plan has just taken the place of the opening

void direct(void) {
    static const Song *last = (const Song *)1;
    static int opened;
    const Song *s = own;
    if (s == last) return;
    last = s;
    if (!(on = s ? song_show(s) : direct_song(0))) { strokes = 0; return; }     // no memory
    stroke = on->stroke; strokes = on->strokes; stroke_bars = on->bars;
    show_acts = on->acts - on->first; show_plan = on->plan + on->first;
    fresh = opened && !on->opening; opened = on->opening;
}

void act_on(const Act *p, float from, Beat *b) {
    static const Scene *before;
    static float at, ahead, then;                               // bars of the scene: where it is, how far the opening was ahead of the plan; since which second
    float slip = 0;
    int often = 0, first = 1;
    for (const Act *a = show_plan; a < p; a++) if (a->bars) {
        first &= a->scene == &scene_title;                      // twice in a row: the cube before and after the drop is the same one
        often += a->scene == p->scene && a[1].scene != p->scene;
    }
    static int was[3] = { -1 };
    const int is[3] = { on ? on->number : 0, often, p->turned * 2 + first };
    if (was[0] != is[0] || was[1] != is[1] || was[2] != is[2]) {
        for (int i = 0; i < 3; i++) was[i] = is[i];
        luck = is[0]; again = often; heard = on ? on->heard[!first] : 0;
        made++;
        colours_of(p->turned);
#ifdef TELL_OWN                                                     // for tests: what the song is like
        extern int dprintf(int, const char *, ...);
        dprintf(2, "own %d %s %d first %d", luck, p->scene->name, again, first);
        for (int i = 0; heard && i < 5; i++) dprintf(2, " %.4f", heard[i]);
        dprintf(2, " set %d", p->turned);
        for (int i = 0; i < 36; i++) dprintf(2, " %.3f", (i < 18 ? tint : sides)[i / 3 % 6][i % 3]);
        dprintf(2, "\n");
#endif
    }
    act_time.pace = act_time.age = engine_light = 1;
    if (on) {
        const float pace = act_time.pace = on->speed[p - on->plan].pace, is = p->from + (b->bar - from) * pace;
        act_time.age = on->speed[p - on->plan].age;
        float up = min1(b->t, on->end - b->t);
        if (on->soft) up = min1(up, 5 * min1(b->bar - from, from + p->bars - b->bar));
        if (on->end) engine_light = smooth1(0, 1, up);
        // The opening goes over into the first act without a jump: what it was ahead is made up for little by little
        if (fresh) ahead = at - is, then = b->t;
        if (p->scene != before || b->t < then) ahead = 0;
        fresh = 0; before = p->scene;
        slip = ahead * (1 - smooth1(0, 3 + 6 * max1(ahead, -ahead), b->t - then));
        at = is + slip;
    }
    act_time.start = from - (p->from + slip) / act_time.pace;
    b->k = (p->from + slip + (b->bar - from) * act_time.pace) / p->scene->bars;
    engine_turned = luck ? 0 : p->turned;                       // in a song the order says which of its three first colours goes where
}
