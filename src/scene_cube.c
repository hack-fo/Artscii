// scene_cube.c - a cube of loose pieces in a dark room of wire: taken apart, wound up and solved, all of it by the drums.
//
//   bar  0        the pieces whirl loose in the dark; every drum pulls them closer
//   bar  4  (2)   they click together. Every kick and snare snaps one layer round, and the snare bursts the cube a little
//   bar 12  (4)   its layers spin against each other; in the last bar it is wound up to nothing
//   bar 16  (8)   it is back, and turns as a whole while the layers go on
//   bar 22 (14)   it flies apart and gathers again, and the room changes its colour
//   bar 25 (17)   every drum sets one layer right, the last ones as fast as they can
//   bar 30        every side has one colour. It opens once more, shuts at 31, and stands
//
// It comes back with the drop of the music. That is looked for at bar 16 and at bar 8 of the scene (the numbers in brackets).
//
// The song decides what cube it is: 2, 3 or 4 pieces along an edge, cut in the middle or not, straight, round or with points, how large the
// plates are and what is left in them, whether it stands level or on a corner. The act decides how it moves and where it is seen from.
// Only the pieces are worked out here; light, shadows, room and mirror are those of the stage.
#include "stage.h"
#include "director.h"

enum { GOLDEN = 1 };                                            // 0: the room keeps its colour to the end
enum { BARS = 32, MOST = 64, HITS = 400 };

// Turns, one letter each: axis * 6 + layer * 2 + direction. The second list is read backwards: its first turn is the one that solves the cube.
// If the layer named here would be hidden at that moment, code() takes the one in front of it.
static const char mix[] = "mboaiflrblegeidldngr", solve[] = "jbmlokmfinckaiahq";

// M: where the three axes of a piece point to; the fourth is the place where it is.
static struct { float tick, inside, size, glow[MOST]; __m128 M[MOST][4]; } S;

// ------------------------------------------------------------------------------------------------ what belongs to the song
// From, to, and what it is in the built-in show, in hundredths. The first five are heard, in the order of demo.h; those up to CORNER are luck of
// the song: what the cube is; the rest is luck of the act: what it does.
enum { THICK, MORE, CUT, WIDER, CURVED, MANY, UNEVEN, ROUND, FACE, PLATE, HOLE, WIRES, FIELD, CORNER,
    LEAN, SIDE, PACE, PITCH, LENS, ROW, TWIST, TALL, LINE, TURNS, WAVES, WAVE, WAYS };
static const signed char ways[WAYS][3] = {
    [THICK] = { 19, -19 }, [MORE] = { -20, 59 }, [CUT] = { -10, 17 }, [WIDER] = { -8, 20 }, [CURVED] = { -10, 40 },
    [MANY] = { -60, 120 },                                      // pieces along an edge: 2, 3, 4
    [UNEVEN] = { -45, 28 }, [ROUND] = { -50, 50 },              // how far from the middle it is cut; 1: a ball, below 0: with points
    [FACE] = { 100, 100, 100 }, [PLATE] = { 76, 93, 83 }, [HOLE] = { -60, 50 },      // black, plate, hole
    [WIRES] = { 0, 99 }, [FIELD] = { 50, 127, 100 },            // the room
    [CORNER] = { 62, 127 },                                     // 1 and more: it stands on a corner
    [LEAN] = { 5, 95, 35 }, [SIDE] = { -127, 127, 100 }, [PACE] = { -99, 99 }, [PITCH] = { 12, 69, 34 }, [LENS] = { 80, 125, 100 },
    [ROW] = { 0, 127 },                                         // which layers turn, and which sides are seen at the end
    [TWIST] = { 0, 99 }, [TALL] = { -4, 6 },                    // winding it up
    [LINE] = { -60, 99 }, [TURNS] = { 36, 50 }, [WAVES] = { 35, 80 }, [WAVE] = { 0, 85 },   // above 0: the loose ones are on one line, a screw to a snake
};
static float K[WAYS], unit, off;                                // unit: one piece and its gap. off: how far the cube is beside the middle of its cuts
static int edge, N, row;                                        // pieces along an edge, and in all; where in the lists of turns it begins
static __m128 H[MOST];                                          // where the pieces belong

static void own_cube(void) {
    static int is = -1;
    if (is == made) return;
    is = made;
    for (int i = 0; i < WAYS; i++)
        K[i] = vary(i < MANY ? i : i < LEAN ? OWN_LUCK + 64 - MANY + i : OWN_ACT + 64 - LEAN + i, ways[i][0] * .01f, ways[i][1] * .01f, ways[i][2] * .01f);
    edge = (int)(3 + K[MANY] + K[MORE] + K[THICK]); N = edge * edge * edge; unit = 3.f / edge;
    for (int i = 0; i < N; i++) for (int k = 3, j = i; k--; j /= edge) H[i][k] = (j % edge + .5f) * unit - 1.5f;
    row = (int)(K[ROW] * 47);
    off = max1(0, K[UNEVEN] + K[CUT]) * unit;
}
static int lies(int i, int axis) { return (int)((S.M[i][3][axis] + 1.5f) / unit); }     // the layer it is in now

// ------------------------------------------------------------------------------------------------ the drums
// The whole scene is worked out from the time alone, so the drums are looked up in the music and kept: when, how hard, which,
// and which of them turn a layer. music_at() is asked in steps of 5 ms, a few steps ahead with every picture.
static struct { int is; double start; float drop, length, speed, kick, snare, burst, at; int steps, n, turns, second; float bar[HITS], force[HITS], turn[HITS]; char bursts[HITS]; float near[HITS][3]; } D;
#define STEP .005
#define JOIN (D.drop / 4)                                       // here they click together
#define SPIN (D.drop - 4)                                       // the layers spin
#define APART (D.drop + 6)                                      // it flies apart

COLD float rises(float b) {                                     // how much more bass there is from this bar on
    Beat q;
    float sum = 0;
    for (int i = -16; i < 16; i++) music_at(D.start + (b + (i + .5f) / 8) / D.speed, &q), sum += i < 0 ? -q.low : q.low;
    return sum / 16;
}

static void looks(float b, float *ahead);
static void whole(float b, __m128 *R);

static void hit_at(float b, float force, int snare) {           // a snare bursts the cube, but not again at once
    int bursts = snare && b - D.burst > .2f;
    if (bursts) D.burst = b;
    if (D.n < HITS) { D.bar[D.n] = b; D.force[D.n] = force; D.bursts[D.n++] = (char)bursts; }
}
static void turn_at(float b) {
    int first = b > JOIN + .2f && b < SPIN - .15f, second = (b > D.drop + .2f && b < APART - .2f) || (b > APART + 3.1f && b < 29.9f);
    // Two may follow each other quickly, but not three: nobody could see that. Only at the very end there are more.
    if (D.turns && b - D.turn[D.turns - 1] < .11f) return;
    if (D.turns > 1 && b - D.turn[D.turns - 2] < .35f && b < 28.9f) return;
    if (!(first || second) || D.turns == HITS) return;
    __m128 R[4];
    float a[3];
    looks(b, a); whole(b, R);
    for (int i = 0; i < 3; i++) D.near[D.turns][i] = -a[0] * R[i][0] - a[1] * R[i][1] - a[2] * R[i][2];     // which end of this axis looks at the eye
    D.turn[D.turns++] = b;
    if (first) D.second = D.turns;
}
COLD void listen(const Beat *q, float b) {
    Beat x, y;
    double other = q->t > 5 ? q->t - 4 : q->t + 4;           // how fast the bars go by
    music_at(q->t, &x); music_at(other, &y);
    float speed = (x.bar - y.bar) / (float)(q->t - other), length = music_length();
    if (speed < .1f || speed > 2) speed = .725f;
    speed *= act_time.pace;
    double start = q->t - b / speed, jump = start - D.start;
    if (D.is != made || !D.speed || jump * jump > .0025 || length != D.length) {
        D.is = made; D.start = start; D.speed = speed; D.length = length;
        D.kick = D.snare = 0; D.burst = D.at = -1; D.n = D.turns = D.second = 0;
        D.steps = (int)(start / STEP);                          // always the same moments of the music, wherever somebody jumps in
        float early = rises(8);
        D.drop = early > .25f && early > rises(16) + .1f ? 8 : 16;
    }
    float to = b > D.drop - 1 ? BARS : b + .02f;                // how many turns there will be has to be known at the drop
    for (int extra = 32; extra > 0 || (D.steps * STEP - D.start) * D.speed < to; extra--) {
        float at = (float)(D.steps * STEP - D.start) * D.speed, last = D.n ? D.bar[D.n - 1] : 0;
        if (at >= BARS) return;
        music_at(D.steps++ * STEP, &x);
        int k = x.kick > .25f && x.kick > D.kick + .1f, s = x.snare > .25f && x.snare > D.snare + .1f;
        D.kick = x.kick; D.snare = x.snare;
        float force = max1(x.kick, x.snare), *old = &D.force[D.n ? D.n - 1 : 0];
        if (D.n && at - last < .11f) {                          // still the same one, or one of a roll: only a much harder one counts, or a snare after a kick
            if (at - last < .02f && (k || s)) {
                *old = max1(*old, force);
                if (s && at - D.burst > .2f) D.bursts[D.n - 1] = 1, D.burst = at;
                k = s = 0;
            }
            if (force < *old + (s && !D.bursts[D.n - 1] ? 0 : .25f)) k = s = 0;
        }
        // No drums: slowly on, at every half bar (looked for a moment later, a real one may come). And the quick end.
        float half = floor1(at * 2 - .02f) / 2, part = at < 29 ? 4 : 8, grid = at < 28 ? 0 : floor1(at * part) / part, before = D.at;
        D.at = at;
        if (!k && !s && half > before - .01f && half - last > .44f) hit_at(half, .6f, 0), turn_at(half);
        if (k || s) hit_at(at, force, s);
        if (grid > before && at < 29.8f) turn_at(grid);
        if ((k || s) && at < 29) turn_at(at);
    }
}

// How often it has happened by now, every time with an ease of `took` bars; how much of the last one still rings.
COLD float rings(float b, int which, float fall) {            // 0 kicks, 1 what bursts the cube, 2 all
    for (int i = D.n; i--; ) if (D.bar[i] <= b && (which == 2 || D.bursts[i] == which)) return D.force[i] * exp1((D.bar[i] - b) * fall);
    return 0;
}

COLD float drawn(float b, float from) {                          // how far the drums since then have pulled the loose ones
    float sum = 0;
    for (int i = 0; i < D.n && D.bar[i] <= b; i++) if (D.bar[i] > from) sum += ease1((b - D.bar[i]) / .16f) * D.force[i];
    return sum;
}

// ------------------------------------------------------------------------------------------------ the pieces
COLD void rotate(__m128 *R, float x, float y, float z, float a) {       // round an axis
    float l = 1 / sqrt1(x * x + y * y + z * z), c = cos1(a), s = sin1(a);
    const __m128 v = (__m128){ x, y, z } * l;
    if (c * c < 1e-10f) c = 0;                                  // a quarter is a quarter, however often
    for (int i = 0; i < 3; i++) R[i] = v * v[i] * (1 - c), R[i][i] += c;
    R[1][0] -= v[2] * s; R[0][1] += v[2] * s; R[2][0] += v[1] * s; R[0][2] -= v[1] * s; R[2][1] -= v[0] * s; R[1][2] += v[0] * s;
}
VEC __m128 by(const __m128 *R, __m128 v) { return R[0] * v[0] + R[1] * v[1] + R[2] * v[2]; }
COLD void turn_by(const __m128 *R, __m128 *M, int many) {       // 4: a piece and the place where it is, 3: without its place
    for (int i = 0; i < many; i++) M[i] = by(R, M[i]);
}
// One layer round by part * 90 degrees. Of four layers the first two go together, or it would be too little to see.
COLD void layer(int code, float part, float glow) {
    __m128 R[4], v = { 0 };
    const int axis = code / 6, no = code / 2 % 3 * (edge - 1) / 2;
    v[axis] = code & 1 ? 1 : -1;
    rotate(R, v[0], v[1], v[2], part * (PI / 2));
    for (int i = 0; i < N; i++) if (lies(i, axis) * 2 / (edge - 1) == no * 2 / (edge - 1)) turn_by(R, S.M[i], 4), S.glow[i] = glow;
}
static int code(int n) {                                        // of turn number n
    enum { MIX = sizeof mix - 1, SOLVE = sizeof solve - 1 };
    const char *list = mix;
    int at = n, many = MIX;
    if (n >= D.second) list = solve, at = D.turns - 1 - n, many = SOLVE;
    const int c = (list[(at + row) % many] - 'a' + 6 * row) % 18, layer = c / 2 % 3 - 1;
    const float near = D.near[n][c / 6];
    if (!layer) return c + 2 * (int)(near * (1 / .7f));         // the middle one, hidden behind the first: the first
    return layer * near < -.2f ? c - layer * 4 : c;             // it would be at the back: the opposite one
}
COLD void turned(float b) {                                   // every turn up to now
    for (int i = 0; i < N; i++) {
        for (int k = 0; k < 3; k++) S.M[i][k] = (__m128){ 0 }, S.M[i][k][k] = 1;
        S.M[i][3] = H[i];
        S.glow[i] = 0;
    }
    int early = b < D.drop, from = early ? 0 : D.second, to = early ? D.second : D.turns, n = from;
    while (n < to && D.turn[n] <= b) n++;                       // n: the next one
    if (n > from) n--; else if (early) return;
    if (early) for (int i = 0; i < n; i++) layer(code(i), 1, 0);
    else for (int i = to; i-- > n; ) layer(code(i) ^ 1, 1, 0);  // backwards from the solved cube
    float t = n < to ? b - D.turn[n] : -1;
    if (t >= 0) layer(code(n), over1(t / .115f, 1.4f), .55f * exp1(-9 * t) / unit);
}
COLD void tumble(int i, float a) {                              // a piece turns about its own middle, every one about another axis
    __m128 R[4];
    rotate(R, hash1(i, 3) - .5f, hash1(i, 4) - .5f, hash1(i, 5) - .49f, a);
    turn_by(R, S.M[i], 3);
}

// Loose: each on its own way round the middle, or all on one line that winds round it, a screw or a snake or something between.
// g = 1: all the way out there, 0: in its place. `home`: when they will be back there, so that nobody has to go round once too often.
// solid: whoever comes too close is pushed away, 1 fully, 0 not at all.
COLD void whirl(float g, float t, float home, float wide, float solid) {
    if (g <= 0) return;
    const float thin = K[LINE] > 0 ? 1 - .3f * g : 1;
    for (int i = 0; i < N; i++) {
        __m128 *P = &S.M[i][3];
        float r = 2.1f + 1.9f * hash1(i, 1), pace = (1.9f - .35f * r) * 1.7f, high = (hash1(i, 2) - .5f) * 4.6f;
        float a = i * 2.39996f + pace * home, spin = g * (hash1(i, 6) * TAU + t * (1.5f + 3 * hash1(i, 7)));
        if (thin < 1) {
            const float x = (2 * i + 1.f) / N - 1;
            pace = 1.6f; a = edge * edge * K[TURNS] * x + pace * home; spin = 0;
            const float q = (a + pace * (t - home)) * K[WAVES] * 3;
            r = 2.7f - x * x + .5f * K[WAVE] * cos1(q);
            high = mix1(2.7f * x, 1.4f * sin1(q), K[WAVE]);
        }
        float r0 = sqrt1((*P)[0] * (*P)[0] + (*P)[2] * (*P)[2]), a0 = r0 > 0 ? atan1((*P)[0], (*P)[2]) : 0;
        a += pace * (t - home) - floor1((a - a0) / TAU + .5f) * TAU;
        r = mix1(r0, r * wide, g); a = mix1(a0, a, g);
        *P = (__m128){ r * sin1(a), mix1((*P)[1], high * wide, g), r * cos1(a) };
        tumble(i, spin);
    }
    // Tumbling they need more room than in the whole cube. Two that would meet pass one over the other (lift).
    S.size *= thin;
    const float room = unit * (1 + .6f * solid) * thin * thin, lift = .2f * solid;
    for (int n = 0; n < 6 * N; n++) for (int i = n % N, j = 0; j < i; j++) {
        __m128 *P = &S.M[i][3], *Q = &S.M[j][3], d = *P - *Q + (__m128){ 0, hash1(i, 2) > hash1(j, 2) ? lift : -lift };
        float l = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
        if (l >= room * room - .15f) continue;
        l = .3f * solid * (room / sqrt1(l + .15f) - 1);
        *P += d * l; *Q -= d * l;
    }
}

static float ramp(float b, float from, float to) {              // the way somebody has gone who speeds up from 0 to 1 between two bars
    float t = max1(0, min1(1, (b - from) / (to - from)));
    return (to - from) * (t * t * t - t * t * t * t / 2) + max1(0, b - to);
}

static void whole(float b, __m128 *R) {                     // how the cube stands: level or on a corner, and turned as a whole
    __m128 A[4];
    float a = 0;
    if (b >= D.drop) a = 1.023f * (b - 16) + 2.6f * ramp(b, 29.85f, 30.15f) - 3.623f * ramp(b, 30.9f, 31.6f);
    else if (b > JOIN && b < SPIN) a = .35f * sin1((b - JOIN) * PI / 2);
    rotate(R, -1, 0, 1, (int)K[CORNER] * .9553f);
    if (K[PACE] < 0) a = -a;
    rotate(A, b < D.drop ? .3f : K[LEAN], 1, b < D.drop ? .15f : .1f, a);
    turn_by(A, R, 3);
}

COLD void move(float b) {
    const float join = JOIN, spin = SPIN, drop = D.drop, apart = APART;
    __m128 R[4];
    float e = 0;
    turned(b);
    S.size = 1; S.inside = .1f; S.tick = rings(b, 2, 8);
    float all = 0;                                              // own light of all of them
    if (b < join) {
        float g = (.25f + .75f * exp1(-.13f * drawn(b, -1))) * (1 - .24f / join * b), shut = 1 - smooth1(join - .4f, join - .01f, b);
        whirl(g * shut * sqrt1(shut), b - 2, join - 2, 1 + 1.5f * (1 - ease1(b * .8f)), shut);
        S.inside = .85f * (1 - smooth1(join - .4f, join, b));
        all = .25f * S.tick;
    } else if (b < spin) {
        S.inside = 0;
        e = (.26f + K[WIDER]) * rings(b, 1, 6.5f) + .10f * rings(b, 0, 9);
    } else if (b < drop) {
        float u = b - spin, x = u * 4, no = min1(floor1(x), 12), wound = max1(0, u - 3);
        e = 1 - min1(1, wound / .75f); e = 1 - e * e;
        x -= no;                                                // on every beat they jump a little further apart
        float beats = no + ease1(x / .48f), beat = no < 12 ? exp1(-1.75f * x) : 0;
        float wide = 1 + ((.045f - .5f * K[TALL]) * beats + .26f * beat) * (1 - e), lift = 1 + (.085f + K[TALL]) * beats * (1 - e), gone = 1 - smooth1(3.70f, 3.97f, u);
        for (int i = 0; i < N; i++) {
            float w = (.9f * u + .75f * u * u + 9 * wound * wound) * (TAU * .16f);
            rotate(R, 0, 1, 0, w * ((lies(i, 1) & 1 ? -1 : 1) + K[TWIST] * S.M[i][3][1]));
            S.M[i][3] *= (__m128){ wide, lift, wide } * ((1 - .55f * e) * gone);
            turn_by(R, S.M[i], 4);
            if (e > 0) tumble(i, e * 7 * (1 + hash1(i, 7)));
        }
        S.size *= (1 - .45f * e) * max1(gone, .01f);
        S.inside = .75f * smooth1(0, 1, u);
        S.tick = max1(S.tick, beat);
        all = .30f * beat + .8f * e;
        e = 0;
    } else {
        float u = b - apart;
        if (u >= 0 && u < 3) {
            float g = ease1(u / .6f) * (.45f + .55f * exp1(-.13f * drawn(b, apart + .5f))), shut = 1 - smooth1(2.55f, 2.98f, u);
            whirl(g * shut * sqrt1(shut), u, 2.2f, 1.1f, shut * ease1(u / .6f));
            S.inside = .1f + .75f * smooth1(0, .2f, u) * (1 - smooth1(2.6f, 3, u));
            all = .2f * S.tick;
        } else if (b < 30) e = (.24f + K[WIDER]) * rings(b, 1, 6.5f) + .08f * rings(b, 0, 9);
        else {
            all = .10f + .5f * exp1(-3 * (b < 31 ? b - 30 : b - 31));
            S.inside = .8f;
            if (b > 30.7f && b < 31) e = 1.1f * pow1(sin1(PI * (b - 30.7f) / .3f), .8f);
        }
        float pop = over1((b - drop) / .14f, 1.6f);
        S.size *= max1(pop, .01f);
        e = (1 + e) * max1(pop, .01f) - 1;
    }
    whole(b, R);
    for (int i = 0; i < N; i++) {
        S.M[i][3] = S.M[i][3] * (1 + e) - off * S.size;
        turn_by(R, S.M[i], 4);
        S.glow[i] += all;
    }
}

// ------------------------------------------------------------------------------------------------ once per picture
static float yaw_at(float b, float from) { return from + row * (K[CORNER] < 1 ? PI / 2 : TAU / 3) + .272f * K[SIDE] * (b - BARS); }
static float pitch_at(float b) { return K[PITCH] + .16f * sin1((b - 2) * .7f); }
static void looks(float b, float *ahead) {
    float yaw = yaw_at(b, .785f), pitch = pitch_at(b);
    ahead[0] = -sin1(yaw) * cos1(pitch); ahead[1] = -sin1(pitch); ahead[2] = -cos1(yaw) * cos1(pitch);
}

// One piece: on each side a black face, on it a plate, and on that, if the song has it so, a black one again.
// The cuts lie where the layers turn. The outer sides may be out of the middle (off), and all of it drawn in towards a ball or out into points:
// that depends on the distance from the middle alone, so every layer stays free to turn.
void cube_piece(int i, const __m128 *M, float size, float back, float within, float glow) {
    own_cube();
    if (i >= N && back < 0) return;                             // of the whole cube every piece once
    i %= N;
    for (int s = 0; s < 6; s++) for (int t = 0; t < 2 + (K[HOLE] > .15f); t++) {
        const float out = s & 1 ? -1 : 1;
        const int outer = H[i][s / 2] * out > .5f;
        if (!outer && edge > 3 && t > (within > .1f)) break;  // of 64 pieces no more than can be seen, for the time it takes
        float rgb[3], n[3];
        __m128 v[4];
        for (int c = 0; c < 4; c++) {
            __m128 q;
            float l = 0;
            for (int j = 0; j < 3; j++) {                       // j = 0: outwards, 1 and 2: along the side
                const int k = (s / 2 + j) % 3;
                float x = j ? (c + 2 - j) & 2 ? -K[FACE + t] : K[FACE + t] : out + .03f * t * out;
                x = H[i][k] + x * .48f * unit;
                x += off * max1(0, (max1(x, -x) - 1.5f) / unit + 1);
                q[k] = x; l += x * x;
            }
            q = q * (1 + (K[ROUND] + K[CURVED]) * (1.95f / sqrt1(max1(2.25f, l)) - 1)) * size - H[i] * back;
            v[c] = M[3] + by(M, q);
        }
        const __m128 a = (v[0] - v[2]) * out, e = v[1] - v[3];
        cross1(n, (float *)&a, (float *)&e);
        for (int k = 0; k < 3; k++) rgb[k] = t & 1 ? SIDES[s][k] * (outer ? 1 : within) : .035f;
        stage_face((float *)v, (float *)(v + 1), (float *)(v + 2), (float *)(v + 3), n, rgb, t & 1 ? glow : 0);
    }
}

COLD void frame(const Beat *q, int cols, int rows, float aspect) {
    const float b = q->k * BARS;
    own_cube();
    listen(q, b);
    move(b);
    stage_begin(cols, rows, aspect);
    for (int i = 0; i < N; i++) cube_piece(i, S.M[i], S.size, S.size, S.inside, S.glow[i]);

    const int wide = aspect > 1;
    const float u = b - D.drop, away = (9.6f - 2.75f * smooth1(0, JOIN, b) + 1.55f * smooth1(-4, -1.5f, u) - 2.0f * smooth1(-1, -.2f, u)
        + .45f * smooth1(0, 1, u) + 1.7f * smooth1(5.9f, 6.6f, u) - 1.7f * smooth1(7.5f, 9, u) - (wide ? 0 : .45f * smooth1(31, 31.8f, b))) / K[LENS];
    const float yaw = yaw_at(b, .385f), dark = 1 - .75f * smooth1(-.4f, -.05f, u) * (u < 0);
    float ahead[3], to[3] = { 0, wide ? -.25f : -.05f, 0 }, eye[3];
    looks(b, ahead);
    for (int i = 0; i < 3; i++) eye[i] = to[i] - away * ahead[i];
    Cam cam = camera(eye, to, .06f * sin1(b * 1.2f), (wide ? 28 : 24) * K[LENS]);
    Look k = stage_look(); k.trace = 0;
    // The light goes round with the camera, high up on the left: whatever side is seen can be read.
    k.light[0] = .681f * sin1(yaw); k.light[1] = .732f; k.light[2] = .681f * cos1(yaw);
    k.reach = 4.8f; k.near = away - 2.6f; k.far = away + 3.1f; k.floor = -2.55f; k.roof = 5.4f; k.field = K[FIELD]; k.mirror = .75f; k.amb = .17f; k.head = .3f; k.gloss = .45f;
    k.shine = .55f + .9f * S.tick + 1.6f * exp1(-3 * max1(0, u)) * (u >= 0 && u < 4);
    const float r = 26 * max1(0, u - 6);                        // the room turns to gold from its middle outwards, while the cube is apart
    k.reached = GOLDEN ? r * r : 0;
    const float (*wires)[3] = tint + (int)(K[WIRES] * 3);       // ICE and GOLD, or two after them
    for (int i = 0; i < 3; i++) k.line[i] = wires[0][i] * .7f * dark, k.line2[i] = wires[1][i] * .7f, k.sky[i] *= dark, k.foot[i] *= dark;
    stage_show(&cam, &k);
}

const Scene scene_cube = { "cube", BARS, 0, frame, stage_rows };
