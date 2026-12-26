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

enum { CUTS = 4096, ACTS = 1024, MOST = 1 << 18 };            // borders, acts, strokes: enough for a whole night
#define DESIGN .7273f                           // bars a second of the music the scenes were made for

// ---------------------------------------------------------------- the strokes
// Built-in music, and songs whose bars are sure: a stroke is looked for on every sixteenth; it is there when the level jumps up.
// The built-in music says exactly what it plays. In a song that is only listened to, hats and voices look like snares now and
// then, and a cymbal drowns the kick: whatever hits on two and four is the snare, whatever hits on the one is the kick, and
// other kicks have to be a quarter away from the last.
// Only the beat is sure, or the song is in 3/4: strokes are looked for everywhere. No beat: the same, but all of them are soft.
// A whole bar without a kick, or without a snare: soft ones on their places, so that nothing on the stage ever stands still.
Stroke *stroke;
int strokes, stroke_bars;
enum { SOFT = 4 };                              // bit 0: kick, 1: snare; times SOFT: half as hard

static void level_at(double t, float *v) {      // 2 high, 3 kick, 4 snare
    Beat x;
    if (own) { song_levels(t, v); return; }
    music_at(t, &x);
    v[2] = x.high; v[3] = x.kick; v[4] = x.snare;
}

static void strokes_of(const Heard *h) {
    static Stroke all[MOST];
    const float length = music_length();
    Beat x;
    music_at(length - .01, &x);
    stroke_bars = (int)x.bar + 1;
    stroke = all;
    strokes = 0;
    if (own && !h) return;
    const int sure = own ? h->sure : HEARD_BARS, grid = !own || (sure == HEARD_BARS && h->metre == 4), steps = !own ? stroke_bars * 16 : grid ? h->beats * 4 - 4 : h->steps;
    float last[3] = { -9, -9, -9 }, before = -9, real[2] = { -9, -9 };      // bars: the last one kept of each kind, the one before that of `any`; the last that was no made-up one
    int was_at = 0, cut = 0;
    for (int i = 0; i < steps; i++) {
        float t = i * .01f;
        if (!own) t = i * (length / steps);
        else if (grid) { const float *b = h->beat + i / 4; t = b[0] + (b[1] - b[0]) * (i & 3) * .25f; }
        float bar = own ? (float)song_bar_of(t) : i / 16.f, now_[6], was[6], hit_[2] = { 0, 0 }, high = 0;
        if (grid) bar = floor1(bar * 16 + .5f) / 16;
        const int at = (int)(bar * 16);
        if (COMPOSED > 0 && at < was_at - 16) {                 // the show begins in the middle: what came before this place belongs to its end
            cut = strokes;
            last[0] = last[1] = last[2] = before = real[0] = real[1] = -9;
        }
        was_at = at;
        level_at(t - .020f, was);
        for (int j = 0; j < (grid ? 5 : 1); j++) {
            level_at(t - .006f + j * .012f, now_);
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
        if (out && strokes < MOST / 2) all[strokes++] = (Stroke){ bar, out };
    }
    if (COMPOSED > 0) for (int i = 0; i < cut; i++) all[strokes + i] = all[i];
    stroke += cut;
}

// ---------------------------------------------------------------- the plan
extern const Scene scene_title, scene_cube, scene_knot, scene_tunnel;
enum { CUBE = 1, KNOT, TUNNEL, CALM = 0, MIDDLE, BUILD, STRONG };   // the numbers of scene_list; how strong an act is
// For every scene of scene_list: how well it fits a calm act, one in the middle, a build-up, a strong one;
// and the order of the colours (engine_turned) it takes in mood 1 and in mood 2; mood 0 is as it was painted. "": never by itself.
static const char kinds[][8] = { "", "001822", "142712", "", "463642", "453631", "847131", "353522", "562400" };
static const char moods[8][2] = { { 1, 0 }, { 0, 1 }, { 1, 2 }, { 0, 2 }, { 2, 0 }, { 0, 2 }, { 2, 1 }, { 0, 1 } };     // four for loud songs, four for quiet ones: strong acts, the others

static Act plan[2 * ACTS + 1];
static struct { float pace, age; } speed[2 * ACTS + 1];         // see director.h
static int acts, soft;                                          // soft: no beat, the scenes come out of the dark and go back into it
static float seconds, song_end;                                 // of a bar, in this act; the last sound

// A scene fills its act; but it is at most as fast as in the built-in show, times `quick`: with too little time it stops before its end.
static void act(const Scene *s, float from, float to, float bars, float room, int turned, float quick) {
    const float usual = DESIGN * seconds, pace = min1((to - from) / max1(room, .01f), quick * usual);
    speed[acts].pace = pace; speed[acts].age = max1(pace, usual);
    plan[acts++] = (Act){ s, from, bars, turned };
}

static void plan_of(const Heard *h) {
    static struct { float at, worth, best; int part, from; } cut[CUTS];     // second; .. ; the best sum up to here, and where the act before began
    static struct { float at, bar, power; int part; } on[ACTS + 1];         // the acts: second, bar, how strong, the part it begins with
    const int high = h->best, parts = h->parts;
    const Part *part = h->part;
    const float length = music_length();
    // The cube turns by the bars of the music: they have to be sure, even, and neither very short nor very long
    const float one = h->sure == HEARD_BARS && h->steady ? h->bar[1] - h->bar[0] : 0;
    const int cube = one > .92f && one < 2.8f;
    soft = !h->sure;

    // 1. Changes come only where a part begins: best of all with a drop, or where it gets much louder or softer. Where a part goes on
    // for very long also after 8, 16 .. bars of it. All ways to choose are weighed: what the borders are worth, less what it costs that
    // an act is much longer or shorter than it should be (20 s when it is loud, 30 s when it is quiet). Less than 8 s is never enough.
    int n = 1, m = 0, best = -9;
    int i = h->steps;
    while (--i > 0 && h->level[0][i] + h->level[1][i] + h->level[2][i] < 12) ;
    song_end = min1(length, max1(i * .01f + .5f, length - 3));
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
        float bar = a ? (float)song_bar_of(on[a].at) : 0;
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
    const int number = song_number() & 0xffff;
    const char *pair = moods[(number >> 4 & 3) + 4 * (all < .55f || soft)];
    int last[16], had[16];                                      // act and colours where a scene was last seen
    for (int i = 0; i < 16; i++) last[i] = had[i] = -9;
    acts = 0;
    for (int a = 0; a < m; a++) {
        const float power = on[a].power, long_ = on[a + 1].at - on[a].at;
        float bar = on[a].bar, room = on[a + 1].bar - bar, most = -1e9f, from = 0;
        int pick = 0;
        seconds = long_ / max1(room, .01f);
        if (!a && text_title.n) {                               // first the words, four seconds and up to the next bar
            from = min1(floor1(3.5f / seconds) + 1, room);
            act(&scene_title, 0, 3, from, from, pair[1], 9);
            bar += from; room -= from; from = 0;
        }
        const float bars = (a + 1 < m ? on[a + 1].bar : stroke_bars) - bar;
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
        int turned = pair[role != STRONG && pick != CUBE];
        if (last[pick] == a - 1) turned = had[pick]; else if (turned == had[pick]) turned = pair[0] + pair[1] - turned;
        had[pick] = turned; last[pick] = a;
        if (turned) turned = kinds[pick][3 + turned] - '0';
        const Scene *s = scene_list[pick];
        if (pick == CUBE) act(s, before ? 16 - room : 16, before ? 16 : 16 + room, bars, room, turned, 9);        // bar for bar
        else if (pick == KNOT && long_ > 15 && !soft) {         // it swallows the camera, and on we go inside
            const float half = floor1(room * .5f + .5f);
            act(s, 0, 4, half, half, turned, 9); act(&scene_tunnel, 0, 3.96f, bars - half, room - half, turned, 9);
        } else act(s, 0, pick == KNOT ? 4 : s->bars * .992f, bars, room, turned, .55f + .45f * (role == STRONG ? 1 : power));
    }
}

// ---------------------------------------------------------------- for main.c
struct ActTime act_time = { 0, 1, 1 };

void direct(void) {
    static const Song *last = (const Song *)1;
    static const Act *composed;                                 // the plan of show.c
    static int composed_acts;
    if (own == last) return;
    last = own;
    if (!composed) composed = show_plan, composed_acts = show_acts;
    const Heard *h = song_heard();
    strokes_of(h);
    show_acts = composed_acts; show_plan = composed;
    if (h && h->parts && song_number()) { plan_of(h); show_plan = plan; show_acts = acts; }
}

void act_on(const Act *p, float from, Beat *b) {
    act_time.pace = act_time.age = engine_light = 1;
    if (show_plan == plan) {
        act_time.pace = speed[p - plan].pace; act_time.age = speed[p - plan].age;
        float up = min1(b->t, song_end - b->t);
        if (soft) up = min1(up, 5 * min1(b->bar - from, from + p->bars - b->bar));
        engine_light = smooth1(0, 1, up);
    }
    act_time.start = from - p->from / act_time.pace;
    b->k = (p->from + (b->bar - from) * act_time.pace) / p->scene->bars;
    engine_turned = p->turned;
}
