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

// ---------------------------------------------------------------- the plan
extern const Scene scene_title, scene_cube, scene_tunnel;
enum { CUBE = 1, KNOT, TUNNEL, TOWER, CALM = 0, MIDDLE, BUILD, STRONG };   // the numbers of scene_list; how strong an act is
// For every scene of scene_list: how well it fits a calm act, one in the middle, a build-up, a strong one;
// and the order of the colours (engine_turned) it takes in mood 1 and in mood 2; mood 0 is as it was painted. "": never by itself.
static const char kinds[][8] = { "", "001822", "142712", "", "463642", "453631", "847131", "353522", "562400" };
static const char moods[8][2] = { { 1, 0 }, { 0, 1 }, { 1, 2 }, { 0, 2 }, { 2, 0 }, { 2, 1 }, { 0, 2 }, { 1, 2 } };     // four for loud songs, four for quiet ones, in the same order: strong acts, the others

static float seconds;                                           // of a bar, in this act

// A scene fills its act; but it is at most as fast as in the built-in show, times `quick`: with too little time it stops before its end.
static void act(Show *w, const Scene *s, float from, float to, float bars, float room, int turned, float quick) {
    const float usual = DESIGN * seconds, pace = min1((to - from) / max1(room, .01f), quick * usual);
    w->speed[w->acts].pace = pace; w->speed[w->acts].age = max1(pace, usual);
    w->plan[w->acts++] = (Act){ s, from, bars, turned };
}

// What a song begins with is known before the song is, from its number alone: the opening and the plan begin with the same scene in
// the same colours. One of tower, whirlpool, mirrors; a song that begins loud gets no mirrors.
static int number;                                              // of the song, see song.h
static int first_scene(void) { return TOWER + (number >> 1) % (3 - (number & 1)); }
static int first_mood(void) { return moods[number >> 4 & 3][1]; }
static int colours(int scene, int mood) { return mood ? kinds[scene][3 + mood] - '0' : 0; }

static void opening(Show *w) {                                  // over and over, until the plan is ready
    const Scene *s = scene_list[first_scene()];
    w->opening = 1; w->end = 1e9f; seconds = 4;
    if (text_title.n) act(w, &scene_title, 0, 3, 1, 1, first_mood(), 9);
    act(w, s, 0, s->bars * .992f, 8, 8, colours(first_scene(), first_mood()), .55f);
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
            const float long_ = cut[j].at - cut[i].at, x = long_ / (30 - 10 * part[cut[i].part].power);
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
    float all = 0, top = .01f;
    for (int a = 0; a < m; a++) {
        float sum = 0, many = 1e-3f;
        int p = on[a].part;
        do {
            sum += (part[p].bars + 1e-3f) * part[p].power; many += part[p].bars;
            if (p == high) best = a;
        } while (++p < on[a + 1].part);
        on[a].power = sum / many;
        top = max1(top, on[a].power); all += on[a].power / m;
    }

    // 3. The scenes. The one that fits best, with some luck that belongs to the song, and not one that was just there.
    const char *pair = moods[(number >> 4 & 3) + 4 * (all < .55f || soft)];
    int last[16], had[16];                                      // act and colours where a scene was last seen
    for (int i = 0; i < 16; i++) last[i] = had[i] = -9;
    for (int a = 0; a < m; a++) {
        const float power = on[a].power, long_ = on[a + 1].at - on[a].at;
        float bar = on[a].bar, room = on[a + 1].bar - bar, most = -1e9f, from = 0;
        int pick = 0;
        seconds = long_ / max1(room, .01f);
        if (!a && text_title.n) {                               // first the words, four seconds and up to the next bar
            from = min1(floor1(3.5f / seconds) + 1, room);
            act(w, &scene_title, 0, 3, from, from, first_mood(), 9);
            bar += from; room -= from; from = 0;
        }
        const float bars = (a + 1 < m ? on[a + 1].bar : w->bars) - bar;
        const int role = part[on[a].part].kind == PART_DROP || power > .8f * top ? STRONG : a + 1 < m && part[on[a + 1].part].kind == PART_DROP ? BUILD : power > .5f * top;
        for (int i = CUBE; i < scene_count; i++) {
            const int ago = a - last[i];
            float v = (kinds[i][role] - '0') * .35f + 1.2f * hash1((float)(number + a), i) - 10.f / (ago * ago * ago);
            if (i == CUBE) v -= !cube || room > 16.1f || a + 1 == best || a + 2 == best ? 99 : ago < 5 ? 3 : 0;
            if (v > most) most = v, pick = i;
        }
        // The high point is the cube's: it turns through the bars before, and with the drop it is back
        const int before = a + 1 == best && role != STRONG;
        if (cube && room < 16.1f && (a == best || (before && on[a + 2].bar - on[a + 1].bar < 16.1f))) pick = CUBE;
        if (!a) pick = first_scene();
        int mood = a ? pair[role != STRONG && pick != CUBE] : first_mood();
        if (last[pick] == a - 1) mood = had[pick]; else if (mood == had[pick]) mood = pair[0] + pair[1] - mood;
        had[pick] = mood; last[pick] = a;
        const int turned = colours(pick, mood);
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

Show *direct_song(const Song *own) {
    Show *w = take(sizeof *w);
    const Heard *h = own ? song_heard(own) : 0;
    if (!w) return 0;
    strokes_of(w, own, h);
    seconds = 1;
    if (!own) for (; w->acts < show_acts; w->acts++) w->plan[w->acts] = show_plan[w->acts], w->speed[w->acts].pace = w->speed[w->acts].age = 1;     // the built-in show, just as it is
    else {
        number = song_number(own) & 0xffff;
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
    engine_turned = p->turned;
}
