// scene_cube.c - the cube with nine plates on every side: 27 solid cubes in a dark room of wire.
//
//   bar  0        the 27 whirl loose in the dark; every drum pulls them closer
//   bar  4  (2)   they click together. Every kick and snare snaps one layer round, and the snare bursts the cube a little
//   bar 12  (4)   its three layers spin against each other; in the last bar it is wound up to nothing
//   bar 16  (8)   it is back, and turns as a whole while the layers go on
//   bar 22 (14)   it flies apart and gathers again, and the room turns to gold
//   bar 25 (17)   every drum sets one layer right, the last ones as fast as they can
//   bar 30        every side has one colour. It opens once more, shuts at 31, and stands
//
// It comes back with the drop of the music. That is looked for at bar 16 and at bar 8 of the scene (the numbers in brackets).
//
// Every sample is one ray against the cubes that can be there, met exactly. Room, floor and ceiling are plain planes; the
// cube in the floor is the same cube seen from under it. Two small maps are made first: how far the light comes (for the
// shadows) and what stands near (for the dark rim that sets the cube off from everything behind it).
#include "demo.h"
#include "vec.h"

enum { GOLD = 1 };                                              // 0: the room stays blue to the end
enum { BARS = 32, N = 27, HITS = 400, SHADOW = 256, RIM = 1 << 19 };
static const float NONE = 1e6f, NEAR_ = .12f;                   // nothing there; closer to the eye is not seen
static const float FLOOR = -2.55f, ROOF = 5.4f, WALL = 11;      // the room; the middle of the cube is 0, a small cube is 1 wide
static const float REACH = 4.8f;                                // the shadow map goes from -REACH to REACH
static const float POWER = 1.05f, AMBIENT = .17f, HEAD = .30f, GLOSS = .45f, EXPOSURE = 1.7f;

// The sides +x -x +y -y +z -z of the solved cube: pink orange white yellow blue green.
static const float plate[6][3] = { {1.25f,.12f,.56f}, {1.15f,.26f,.02f}, {.98f,.98f,1.05f}, {1.15f,.80f,.04f}, {.07f,.60f,1.30f}, {.04f,1.02f,.30f} };
// Turns, one letter each: axis * 6 + layer * 2 + direction. The second list is read from its end, and its last turn solves the cube.
// If the layer named here would be hidden at that moment, code() takes the one in front of it.
static const char mix[] = "mboaiflrblegeidldngr", solve[] = "qhaiakcnifmkolmbj";

typedef struct { float o[3], d[3], a[3], b[3], h; int x0, x1, y0, y1; } Seen;       // one cube: eye and ray in its own directions, where it is on the screen

static struct {
    float eye[3], right[3], up[3], ahead[3], half_w, half_h, pix;
    float near, far, shine, dark, tick, gold;                   // gold: how far the new colour of the room has come, squared
    float light[3], light_a[3], light_b[3];                     // towards the light, and the two sides of its map
    float face[N * 6][8];                                       // every side of every cube: which way it looks, colour, light on it, own light
    float inside, glow[N], P[N][3], M[N][3][3], size;
    Seen seen[2][N];                                            // from the eye; and from the eye under the floor
    int cols, rows;
} S;
static float *shadow, *rim;

// ------------------------------------------------------------------------------------------------ the drums
// The whole scene is worked out from the time alone, so the drums are looked up in the music and kept: when, how hard, which,
// and which of them turn a layer. music_at() is asked in steps of 5 ms, a few steps ahead with every picture.
static struct { double start; float drop, length, speed, kick, snare, burst, at; int steps, n, turns, second; float bar[HITS], force[HITS], turn[HITS]; char bursts[HITS], side[HITS][3]; } D;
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
static void whole(float b, float R[3][3]);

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
    float R[3][3], a[3];
    looks(b, a); whole(b, R);
    for (int i = 0; i < 3; i++) {                               // which end of this axis looks at the eye: 0 neither, 1 a little, 2 straight
        float near = -a[0] * R[0][i] - a[1] * R[1][i] - a[2] * R[2][i];
        D.side[D.turns][i] = (char)((near > .2f) + (near > .7f) - (near < -.2f) - (near < -.7f));
    }
    D.turn[D.turns++] = b;
    if (first) D.second = D.turns;
}
COLD void listen(const Beat *q, float b) {
    Beat x, y;
    double other = q->t > 5 ? q->t - 4 : q->t + 4;           // how fast the bars go by
    music_at(q->t, &x); music_at(other, &y);
    float speed = (x.bar - y.bar) / (float)(q->t - other), length = music_length();
    if (speed < .1f || speed > 2) speed = .725f;
    double start = q->t - b / speed, off = start - D.start;
    if (!D.speed || off > .05 || off < -.05 || length != D.length) {
        D.start = start; D.speed = speed; D.length = length;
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
static float settle(float x) { x = 1 - max1(0, min1(1, x)); return 1 - x * x * x; }
static float beyond(float x, float k) { x = max1(0, min1(1, x)) - 1; return 1 + (k + 1) * x * x * x + k * x * x; }      // there, a little too far, and back
COLD float rings(float b, int which, float fall) {            // 0 kicks, 1 what bursts the cube, 2 all
    for (int i = D.n; i--; ) if (D.bar[i] <= b && (which == 2 || D.bursts[i] == which)) return D.force[i] * exp1((D.bar[i] - b) * fall);
    return 0;
}

// ------------------------------------------------------------------------------------------------ the 27
COLD void rotate(float R[3][3], float x, float y, float z, float a) {        // round an axis
    float l = 1 / sqrt1(x * x + y * y + z * z), c = cos1(a), s = sin1(a), v[3] = { x * l, y * l, z * l };
    for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) R[i][j] = v[i] * v[j] * (1 - c) + (i == j ? c : 0);
    R[0][1] -= v[2] * s; R[1][0] += v[2] * s; R[0][2] += v[1] * s; R[2][0] -= v[1] * s; R[1][2] -= v[0] * s; R[2][1] += v[0] * s;
}
COLD void turn_by(float R[3][3], float P[3], float M[3][3]) { // the cube and the place where it is
    float p[3], m[3][3];
    for (int i = 0; i < 3; i++) {
        p[i] = R[i][0] * P[0] + R[i][1] * P[1] + R[i][2] * P[2];
        for (int j = 0; j < 3; j++) m[i][j] = R[i][0] * M[0][j] + R[i][1] * M[1][j] + R[i][2] * M[2][j];
    }
    for (int i = 0; i < 3; i++) { P[i] = p[i]; for (int j = 0; j < 3; j++) M[i][j] = m[i][j]; }
}
// One layer round by part * 90 degrees.
COLD void layer(int code, float part, float glow) {
    int axis = code / 6, u = (axis + 1) % 3, v = (axis + 2) % 3, no = code / 2 % 3 - 1;
    float c = part == 1 ? 0 : cos1(part * (PI / 2)), s = (part == 1 ? 1 : sin1(part * (PI / 2))) * (code & 1 ? 1 : -1);
    for (int i = 0; i < N; i++) {
        float *P = S.P[i], *A = S.M[i][u], *B = S.M[i][v], t;
        if ((int)(P[axis] + 1.5f) - 1 != no) continue;
        t = c * P[u] - s * P[v]; P[v] = s * P[u] + c * P[v]; P[u] = t;
        for (int k = 0; k < 3; k++) t = c * A[k] - s * B[k], B[k] = s * A[k] + c * B[k], A[k] = t;
        S.glow[i] = glow;
    }
}
static int code(int n) {                                        // of turn number n
    enum { MIX = sizeof mix - 1, SOLVE = sizeof solve - 1 };
    int c = (n < D.second ? mix[n % MIX] : solve[SOLVE - 1 - (D.turns - 1 - n) % SOLVE]) - 'a', layer = c / 2 % 3 - 1, side = D.side[n][c / 6];
    if (layer * side < 0) return c - layer * 4;                 // it would be at the back: the opposite one
    return !layer && side / 2 ? c + side : c;                   // the middle one, hidden behind the first: the first
}
COLD void turned(float b) {                                   // every turn up to now
    for (int i = 0; i < N; i++) {
        S.P[i][0] = i / 9 - 1; S.P[i][1] = i / 3 % 3 - 1; S.P[i][2] = i % 3 - 1;
        for (int j = 0; j < 9; j++) S.M[i][j / 3][j % 3] = j % 4 == 0;
        S.glow[i] = 0;
    }
    int early = b < D.drop, from = early ? 0 : D.second, to = early ? D.second : D.turns, n = from;
    while (n < to && D.turn[n] <= b) n++;                       // n: the next one
    if (n > from) n--; else if (early) return;
    if (early) for (int i = 0; i < n; i++) layer(code(i), 1, 0);
    else for (int i = to; i-- > n; ) layer(code(i) ^ 1, 1, 0);  // backwards from the solved cube
    float t = n < to ? b - D.turn[n] : -1;
    if (t >= 0) layer(code(n), beyond(t / .115f, 1.4f), .55f * exp1(-9 * t));
}

// Loose: each on its own way round the middle. g = 1: all the way out there, 0: in its place. `home`: when they will be back
// there, so that nobody has to go round once too often. solid: whoever comes too close is pushed away, 1 fully, 0 not at all.
COLD void whirl(float g, float t, float home, float wide, float solid) {
    if (g <= 0) return;
    float high[N];
    for (int i = 0; i < N; i++) {
        float *P = S.P[i], r = 2.1f + 1.9f * hash1(i, 1), pace = (1.9f - .35f * r) * 1.7f, R[3][3], one[3] = { 0, 0, 0 };
        float r0 = sqrt1(P[0] * P[0] + P[2] * P[2]), a0 = r0 > 0 ? atan1(P[0], P[2]) : 0, a = i * 2.39996f + pace * home;
        a += pace * (t - home) - floor1((a - a0) / TAU + .5f) * TAU;
        r = mix1(r0, r * wide, g); a = mix1(a0, a, g); high[i] = hash1(i, 2) - .5f;
        P[0] = r * sin1(a); P[1] = mix1(P[1], high[i] * 4.6f * wide, g); P[2] = r * cos1(a);
        rotate(R, hash1(i, 3) - .5f, hash1(i, 4) - .5f, hash1(i, 5) - .49f, g * (hash1(i, 6) * TAU + t * (1.5f + 3 * hash1(i, 7))));
        turn_by(R, one, S.M[i]);
    }
    // In the whole cube they stand 1 apart, tumbling they need more. Two that would meet pass one over the other (lift).
    const float room = 1 + .6f * solid, lift = .2f * solid;
    for (int n = 0; n < 6 * N; n++) for (int i = n % N, j = 0; j < i; j++) {
        float *P = S.P[i], *Q = S.P[j], d[3] = { P[0] - Q[0], P[1] - Q[1] + (high[i] > high[j] ? lift : -lift), P[2] - Q[2] };
        float l = d[0] * d[0] + d[1] * d[1] + d[2] * d[2];
        if (l >= room * room - .15f) continue;
        l = .3f * solid * (room / sqrt1(l + .15f) - 1);
        for (int k = 0; k < 3; k++) P[k] += d[k] * l, Q[k] -= d[k] * l;
    }
}

static float ramp(float b, float from, float to) {              // the way somebody has gone who speeds up from 0 to 1 between two bars
    float t = max1(0, min1(1, (b - from) / (to - from)));
    return (to - from) * (t * t * t - t * t * t * t / 2) + max1(0, b - to);
}

static void whole(float b, float R[3][3]) {                     // how the cube stands
    if (b < D.drop) rotate(R, .3f, 1, .15f, .35f * sin1((b - JOIN) * PI / 2));
    else rotate(R, .35f, 1, .1f, 1.023f * (b - 16) + 2.6f * ramp(b, 29.85f, 30.15f) - 3.623f * ramp(b, 30.9f, 31.6f));
}

COLD void move(float b) {
    const float join = JOIN, spin = SPIN, drop = D.drop, apart = APART;
    float R[3][3], went = 0, e = 0;
    turned(b);
    S.size = .5f; S.inside = .1f; S.tick = rings(b, 2, 8);
    float all = 0;                                              // own light of all of them
    if (b < join) {
        for (int i = 0; i < D.n && D.bar[i] <= b; i++) went += settle((b - D.bar[i]) / .16f) * D.force[i];
        float g = (.25f + .75f * exp1(-.13f * went)) * (1 - .24f / join * b), shut = 1 - smooth1(join - .4f, join - .01f, b);
        whirl(g * shut * sqrt1(shut), b - 2, join - 2, 1 + 1.5f * (1 - settle(b * .8f)), shut);
        S.inside = .85f * (1 - smooth1(join - .4f, join, b));
        all = .25f * S.tick;
    } else if (b < spin) {
        S.inside = 0;
        e = .26f * rings(b, 1, 6.5f) + .10f * rings(b, 0, 9);
    } else if (b < drop) {
        float u = b - spin, x = u * 4, no = min1(floor1(x), 12), wound = max1(0, u - 3);
        e = 1 - min1(1, wound / .75f); e = 1 - e * e;
        x -= no;                                                // on every beat they jump a little further apart
        float beats = no + settle(x / .48f), beat = no < 12 ? exp1(-1.75f * x) : 0;
        float wide = 1 + (.045f * beats + .26f * beat) * (1 - e), lift = 1 + .085f * beats * (1 - e), gone = 1 - smooth1(3.70f, 3.97f, u);
        for (int i = 0; i < N; i++) {
            float *P = S.P[i], w = (.9f * u + .75f * u * u + 9 * wound * wound) * (TAU * .16f), one[3] = { 0, 0, 0 };
            rotate(R, 0, 1, 0, P[1] * P[1] < .5f ? -w : w);
            P[0] *= wide; P[1] *= lift; P[2] *= wide;
            turn_by(R, P, S.M[i]);
            for (int k = 0; k < 3; k++) P[k] *= (1 - .55f * e) * gone;
            if (e > 0) rotate(R, hash1(i, 3) - .5f, hash1(i, 4) - .5f, hash1(i, 5) - .49f, e * 7 * (1 + hash1(i, 7))), turn_by(R, one, S.M[i]);
        }
        S.size *= (1 - .45f * e) * max1(gone, .01f);
        S.inside = .75f * smooth1(0, 1, u);
        S.tick = max1(S.tick, beat);
        all = .30f * beat + .8f * e;
        e = 0;
    } else {
        float u = b - apart;
        if (u >= 0 && u < 3) {
            for (int i = 0; i < D.n && D.bar[i] <= b; i++) if (D.bar[i] > apart + .5f) went += settle((b - D.bar[i]) / .16f) * D.force[i];
            float g = settle(u / .6f) * (.45f + .55f * exp1(-.13f * went)), shut = 1 - smooth1(2.55f, 2.98f, u);
            whirl(g * shut * sqrt1(shut), u, 2.2f, 1.1f, shut * settle(u / .6f));
            S.inside = .1f + .75f * smooth1(0, .2f, u) * (1 - smooth1(2.6f, 3, u));
            all = .2f * S.tick;
        } else if (b < 30) e = .24f * rings(b, 1, 6.5f) + .08f * rings(b, 0, 9);
        else {
            all = .10f + .5f * exp1(-3 * (b < 31 ? b - 30 : b - 31));
            S.inside = .8f;
            if (b > 30.7f && b < 31) e = 1.1f * pow1(sin1(PI * (b - 30.7f) / .3f), .8f);
        }
        float pop = beyond((b - drop) / .14f, 1.6f);
        S.size *= max1(pop, .01f);
        e = (1 + e) * max1(pop, .01f) - 1;
    }
    whole(b, R);
    for (int i = 0; i < N; i++) {
        for (int k = 0; k < 3; k++) S.P[i][k] *= 1 + e;
        if (b >= join && !(b >= spin && b < drop)) turn_by(R, S.P[i], S.M[i]);
        S.glow[i] += all;
    }
}

// ------------------------------------------------------------------------------------------------ once per picture
static float dot(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static void unit(float *a) { float l = 1 / sqrt1(dot(a, a)); for (int i = 0; i < 3; i++) a[i] *= l; }
static void cross(float *o, const float *a, const float *b) { for (int i = 0; i < 3; i++) o[i] = a[(i + 1) % 3] * b[(i + 2) % 3] - a[(i + 2) % 3] * b[(i + 1) % 3]; }

static float yaw_at(float b) { return .785f + .272f * (b - BARS); }
static void looks(float b, float *ahead) {
    float yaw = yaw_at(b), pitch = .34f + .16f * sin1((b - 2) * .7f);
    ahead[0] = -sin1(yaw) * cos1(pitch); ahead[1] = -sin1(pitch); ahead[2] = -cos1(yaw) * cos1(pitch);
}
COLD void camera(float b, float aspect) {
    const int wide = aspect > 1;
    const float u = b - D.drop, away = 9.6f - 2.75f * smooth1(0, JOIN, b) + 1.55f * smooth1(-4, -1.5f, u) - 2.0f * smooth1(-1, -.2f, u)
        + .45f * smooth1(0, 1, u) + 1.7f * smooth1(5.9f, 6.6f, u) - 1.7f * smooth1(7.5f, 9, u) - (wide ? 0 : .45f * smooth1(31, 31.8f, b));
    float roll = .06f * sin1(b * 1.2f), yaw = yaw_at(b);
    float to[3] = { 0, wide ? -.25f : -.05f, 0 }, side[3], up[3];
    looks(b, S.ahead);
    for (int i = 0; i < 3; i++) S.eye[i] = to[i] - away * S.ahead[i];
    float sky[3] = { 0, 1, 0 };
    cross(side, S.ahead, sky); unit(side); cross(up, side, S.ahead);
    for (int i = 0; i < 3; i++) S.right[i] = side[i] * cos1(roll) + up[i] * sin1(roll), S.up[i] = up[i] * cos1(roll) - side[i] * sin1(roll);
    S.half_w = .445f * (wide ? aspect * 1.2f : 1); S.half_h = S.half_w / aspect;      // the shorter side of the picture sees 24 degrees to each side
    // The light goes round with the camera, high up on the left: whatever side is seen can be read.
    S.light[0] = .681f * sin1(yaw - .4f); S.light[1] = .732f; S.light[2] = .681f * cos1(yaw - .4f);
    cross(S.light_a, sky, S.light); unit(S.light_a); cross(S.light_b, S.light, S.light_a);
    S.near = away - 2.6f; S.far = away + 3.1f;
}

static void small_maps(void *ctx, int no);

COLD void frame(const Beat *q, int cols, int rows, float aspect) {
    const float b = q->k * BARS;
    listen(q, b);
    move(b);
    camera(b, aspect);
    S.pix = 2 * S.half_w / (cols * 3);
    S.cols = cols; S.rows = rows;
    const float u = b - D.drop, r = 26 * max1(0, u - 6);        // from the middle of the room outwards, while the cube is apart
    S.dark = 1 - .75f * smooth1(-.4f, -.05f, u) * (u < 0);
    S.shine = .55f + .9f * S.tick + 1.6f * exp1(-3 * max1(0, u)) * (u >= 0 && u < 4);
    S.gold = GOLD ? r * r : 0;

    // The nearest cubes first: most of the others then lose at once.
    float far[N];
    int order[N];
    for (int i = 0; i < N; i++) {
        float d[3] = { S.P[i][0] - S.eye[0], S.P[i][1] - S.eye[1], S.P[i][2] - S.eye[2] };
        int k = i;
        for (far[i] = dot(d, d); k && far[order[k - 1]] > far[i]; k--) order[k] = order[k - 1];
        order[k] = i;
    }
    for (int k = 0; k < N; k++) {
        const int i = order[k];
        const float h = S.size * .97f, *P = S.P[i];
        float (*M)[3] = S.M[i];
        const int at[3] = { i / 9 - 1, i / 3 % 3 - 1, i % 3 - 1 };
        for (int s = 0; s < 6; s++) {
            float *f = S.face[k * 6 + s], sign = s & 1 ? -1 : 1, c = at[s / 2] == sign ? 1 : S.inside;       // the sides that are hidden in the whole cube
            for (int j = 0; j < 3; j++) f[j] = M[j][s / 2] * sign, f[3 + j] = plate[s][j] * c;
            f[6] = POWER * max1(0, dot(f, S.light)); f[7] = S.glow[i];
        }
        for (int m = 0; m < 2; m++) {                           // m = 1: the ray goes on under the floor
            Seen *c = &S.seen[m][k];
            float x0 = 9e9f, x1 = -9e9f, y0 = 9e9f, y1 = -9e9f;
            for (int j = 0; j < 3; j++) {
                float o[3] = { S.eye[0], m ? 2 * FLOOR - S.eye[1] : S.eye[1], S.eye[2] }, v[3] = { M[0][j], M[1][j], M[2][j] }, w[3] = { v[0], m ? -v[1] : v[1], v[2] };
                for (int n = 0; n < 3; n++) o[n] -= P[n];
                c->o[j] = dot(o, v); c->d[j] = dot(S.ahead, w); c->a[j] = dot(S.right, w); c->b[j] = dot(S.up, w);
            }
            c->h = h;
            for (int e = 0; e < 8; e++) {
                float x = -dot(c->o, c->a), y = -dot(c->o, c->b), z = -dot(c->o, c->d);         // the middle, and from there to a corner
                for (int j = 0; j < 3; j++) { float s = e >> j & 1 ? h : -h; x += c->a[j] * s; y += c->b[j] * s; z += c->d[j] * s; }
                if (z < .2f) { x0 = y0 = -9e9f; x1 = y1 = 9e9f; break; }
                x = x / z; y = y / z;
                x0 = min1(x0, x); x1 = max1(x1, x); y0 = min1(y0, y); y1 = max1(y1, y);
            }
            const float w = cols * 3, t = rows * 5;             // which samples
            c->x0 = (int)max1(0, (x0 / S.half_w + 1) * .5f * w - 1); c->x1 = (int)min1(w - 1, (x1 / S.half_w + 1) * .5f * w + 1);
            c->y0 = (int)max1(0, (1 - y1 / S.half_h) * .5f * t - 1); c->y1 = (int)min1(t - 1, (1 - y0 / S.half_h) * .5f * t + 1);
        }
    }
    par_for(2, small_maps, 0);
}

// ------------------------------------------------------------------------------------------------ rays and cubes
typedef struct { f8 t, u, v; i8 face; } Hit;                    // distance along `ahead`, place on the side (-1..1), number of the side

// The nearest of the cubes in `who` along ahead + a * right + b * up.
ONCE Hit meet(const Seen *c, uint32_t who, f8 a, float b) {
    Hit h = { F(NONE), F(0), F(0), I(0) };
    for (; who; who &= who - 1) {
        const int n = __builtin_ctz(who);
        const Seen *s = c + n;
        f8 dx = mad(a, F(s->a[0]), F(s->d[0] + b * s->b[0])), dy = mad(a, F(s->a[1]), F(s->d[1] + b * s->b[1])), dz = mad(a, F(s->a[2]), F(s->d[2] + b * s->b[2]));
        f8 ix = 1.f / dx, iy = 1.f / dy, iz = 1.f / dz, ox = F(s->o[0]), oy = F(s->o[1]), oz = F(s->o[2]), k = F(s->h);
        f8 mx = -ox * ix, my = -oy * iy, mz = -oz * iz, ex = vabs(ix) * k, ey = vabs(iy) * k, ez = vabs(iz) * k;
        f8 nx = mx - ex, ny = my - ey, nz = mz - ez, in = vmax(vmax(nx, ny), nz), out = vmin(vmin(mx + ex, my + ey), mz + ez);
        f8 on = both(both(lt(in, out), lt(in, h.t)), gt(in, F(NEAR_)));
        if (!any(on)) continue;
        f8 x = mad(dx, in, ox), y = mad(dy, in, oy), z = mad(dz, in, oz), is_x = _mm256_cmp_ps(nx, in, _CMP_EQ_OQ), is_y = but(_mm256_cmp_ps(ny, in, _CMP_EQ_OQ), is_x);
        f8 way = sel(is_x, dx, sel(is_y, dy, dz)), inv = F(1 / s->h);
        i8 side = _mm256_sub_epi32(I(n * 6 + 4), _mm256_add_epi32(_mm256_and_si256(_mm256_castps_si256(is_x), I(4)), _mm256_and_si256(_mm256_castps_si256(is_y), I(2))));
        side = _mm256_sub_epi32(side, _mm256_castps_si256(gt(way, F(0))));                  // one more: the ray flies towards +, so it meets the - side
        h.t = sel(on, in, h.t); h.u = sel(on, sel(is_x, y, x) * inv, h.u); h.v = sel(on, sel(either(is_x, is_y), z, y) * inv, h.v);
        h.face = _mm256_blendv_epi8(h.face, side, _mm256_castps_si256(on));
    }
    return h;
}

// Which cubes a row of samples can meet, for every eight samples.
static void near_by(const Seen *s, uint32_t *who, int y0, int y1, int per) {
    for (int i = 0; i <= (S.cols * 3) / per; i++) who[i] = 0;
    for (int n = 0; n < N; n++) if (s[n].y0 < y1 && s[n].y1 >= y0) for (int x = s[n].x0 / per; x <= s[n].x1 / per; x++) who[x] |= 1u << n;
}

// Map 0: from the light, how far up the first thing stands. Map 1: 1 / distance, two rows of dots to a row of letters, blurred.
static void small_maps(void *ctx, int no) {
    (void)ctx;
    if (!no) {
        const float dot_ = 2 * REACH / SHADOW;
        for (int i = 0; i < SHADOW * SHADOW; i += 8) _mm256_store_ps(shadow + i, F(-1e9f));
        for (int i = 0; i < N; i++) {
            const Seen *s = &S.seen[0][i];
            const float h = s->h;
            float l[3], u[3], v[3], ru = 0, rv = 0;                             // the cube's own directions, seen from the light
            for (int j = 0; j < 3; j++) {
                const float *f = S.face[i * 6 + j * 2];
                l[j] = dot(S.light, f); u[j] = dot(S.light_a, f); v[j] = dot(S.light_b, f);
                ru += max1(u[j], -u[j]) * h; rv += max1(v[j], -v[j]) * h;
            }
            const float cl = dot(S.eye, S.light) - dot(s->o, l), cu = dot(S.eye, S.light_a) - dot(s->o, u), cv = dot(S.eye, S.light_b) - dot(s->o, v);     // its middle
            int x0 = (int)max1(0, (cu - ru + REACH) / dot_ - 1), x1 = (int)min1(SHADOW - 1, (cu + ru + REACH) / dot_ + 1);
            int y0 = (int)max1(0, (cv - rv + REACH) / dot_ - 1), y1 = (int)min1(SHADOW - 1, (cv + rv + REACH) / dot_ + 1);
            float il[3];
            for (int j = 0; j < 3; j++) il[j] = 1 / (l[j] > -1e-5f && l[j] < 1e-5f ? 1e-5f : l[j]);
            for (int y = y0; y <= y1; y++) for (int x = x0 & ~7; x <= x1; x += 8) {
                f8 a = steps8((x + .5f) * dot_ - REACH - cu, dot_), in = F(-1e9f), out = F(1e9f);
                float b = (y + .5f) * dot_ - REACH - cv;
                for (int j = 0; j < 3; j++) {
                    f8 m = mad(a, F(-u[j] * il[j]), F(-b * v[j] * il[j]));
                    float e = max1(il[j], -il[j]) * h;
                    in = vmax(in, m - e); out = vmin(out, m + e);
                }
                float *p = shadow + y * SHADOW + x;
                _mm256_store_ps(p, sel(lt(in, out), vmax(_mm256_load_ps(p), out + cl), _mm256_load_ps(p)));
            }
        }
        return;
    }
    const int line = (S.cols + 7) / 8 * 8 + 16, rows = S.rows * 2;
    static const float across[4] = { .3107f, .2127f, .1148f, .0168f }, down[4] = { .2603f, .1918f, .1233f, .0548f };      // a blur as wide as three letters
    uint32_t who[S.cols * 3 / 24 + 2];
    float *raw = rim + (rows + 6) * (long)line;                 // three empty rows above and below
    for (int y = -3; y < rows + 3; y++) {
        float *to = raw + (y + 3) * (long)line;
        for (int x = 0; x < line; x += 8) _mm256_storeu_ps(to + x, F(0));
        if (y < 0 || y >= rows) continue;
        float at = y * 2.5f + .75f, b = S.half_h * (1 - 2 * (at + .5f) / (S.rows * 5));
        near_by(S.seen[0], who, (int)at, (int)at + 2, 24);
        float tmp[line];
        int some = 0;
        for (int x = 0; x < line; x += 8) _mm256_storeu_ps(tmp + x, F(0));
        for (int x = 0; x < S.cols; x += 8) if (who[x / 8]) {
            Hit h = meet(S.seen[0], who[x / 8], (steps8(x, 1) + .5f) * (2 * S.half_w / S.cols) - S.half_w, b);
            _mm256_storeu_ps(tmp + 8 + x, keep(lt(h.t, F(NONE)), 1.f / h.t));
            some = 1;
        }
        for (int x = 0; some && x < S.cols; x += 8) {
            f8 s = _mm256_loadu_ps(tmp + 8 + x) * across[0];
            for (int k = 1; k < 4; k++) s = mad(_mm256_loadu_ps(tmp + 8 + x - k) + _mm256_loadu_ps(tmp + 8 + x + k), F(across[k]), s);
            _mm256_storeu_ps(to + 8 + x, s);
        }
    }
    for (int y = 0; y < rows; y++) for (int x = 0; x < line; x += 8) {
        const float *p = raw + (y + 3) * (long)line + x;
        f8 s = _mm256_loadu_ps(p) * down[0];
        for (int k = 1; k < 4; k++) s = mad(_mm256_loadu_ps(p - k * line) + _mm256_loadu_ps(p + k * line), F(down[k]), s);
        _mm256_storeu_ps(rim + (y + 1) * (long)line + x, s);
    }
}

// 1 in the light, 0 in the shadow.
ONCE f8 lit(v3 p) {
    const float f = SHADOW / (2 * REACH);
    f8 u = mad(p.x, F(S.light_a[0] * f), mad(p.y, F(S.light_a[1] * f), p.z * (S.light_a[2] * f))) + (SHADOW / 2 - .5f);
    f8 v = mad(p.x, F(S.light_b[0] * f), mad(p.y, F(S.light_b[1] * f), p.z * (S.light_b[2] * f))) + (SHADOW / 2 - .5f);
    f8 d = mad(p.x, F(S.light[0]), mad(p.y, F(S.light[1]), p.z * S.light[2])) + .03f, i = vfloor(u), j = vfloor(v);
    f8 in = both(both(gt(i, F(-1)), gt(j, F(-1))), both(lt(i, F(SHADOW - 1)), lt(j, F(SHADOW - 1))));
    if (!any(in)) return F(1);
    i8 at = _mm256_and_si256(_mm256_cvtps_epi32(i + j * (float)SHADOW), _mm256_castps_si256(in));
    u = u - i; v = v - j;
    f8 a = keep(lt(_mm256_i32gather_ps(shadow, at, 4), d), F(1)), b = keep(lt(_mm256_i32gather_ps(shadow + 1, at, 4), d), F(1));
    f8 c = keep(lt(_mm256_i32gather_ps(shadow + SHADOW, at, 4), d), F(1)), e = keep(lt(_mm256_i32gather_ps(shadow + SHADOW + 1, at, 4), d), F(1));
    return sel(in, vmix(vmix(a, b, u), vmix(c, e, u), v), F(1));
}

typedef struct { v3 n, c; f8 light, glow; } Side;
VEC Side side_of(i8 face) {
    const float *p = S.face[0];
    i8 at = _mm256_slli_epi32(face, 3);
    #define G(n) _mm256_i32gather_ps(p + n, at, 4)
    return (Side){ { G(0), G(1), G(2) }, { G(3), G(4), G(5) }, G(6), G(7) };
}

// How much of a sample is covered by a line `half` wide to each side, x away from its middle; w: size of a sample there.
VEC f8 cover(f8 x, f8 half, f8 iw) { return clamp01((half - vabs(x)) * iw + .5f) * vmin(half * iw * 2.f, F(1)); }

static void rows(const Beat *q, Field *f, int y0, int y1) {
    (void)q;
    const int len = row_len(f), line = (S.cols + 7) / 8 * 8 + 16;
    const float sx = 2 * S.half_w / f->w, sy = 2 * S.half_h / f->h;
    uint32_t who[f->w / 8 + 2], below[f->w / 8 + 2];
    near_by(S.seen[0], who, y0, y1, 8);
    near_by(S.seen[1], below, y0, y1, 8);
    for (int y = y0; y < y1; y++) {
        const float b = S.half_h - (y + .5f) * sy;
        // The small map of what is near, spread over this row.
        float veil[f->w + 32], r = (y + .5f) * .4f - .5f, *v = veil + 8;
        int r0 = (int)(r + 1) - 1;
        const float k = r - r0, *p = rim + (r0 + 1) * (long)line + 8, *p2 = r0 + 1 < S.rows * 2 ? p + line : p;
        if (r0 < 0) p = p2;
        for (int i = 0; i < S.cols; i++) {
            float l = mix1(p[i - 1], p2[i - 1], k), m = mix1(p[i], p2[i], k), n = mix1(p[i + 1], p2[i + 1], k);
            v[3 * i] = m + (l - m) * (1 / 3.f); v[3 * i + 1] = m; v[3 * i + 2] = m + (n - m) * (1 / 3.f);
        }
        for (int i = 0; i < 8; i++) v[f->w + i] = 0;

        for (int x = 0; x < f->w; x += 8) {
            f8 a = steps8((x + .5f) * sx - S.half_w, sx), s = vsqrt(mad(a, a, F(1 + b * b))), veiled = _mm256_loadu_ps(v + x);
            v3 o = V1(S.eye[0], S.eye[1], S.eye[2]), c = V1(0, 0, 0);
            v3 d = V(mad(a, F(S.right[0]), F(S.ahead[0] + b * S.up[0])), mad(a, F(S.right[1]), F(S.ahead[1] + b * S.up[1])), mad(a, F(S.right[2]), F(S.ahead[2] + b * S.up[2])));
            f8 t = F(NONE), solid = F(0);
            if (who[x / 8]) {
                Hit h = meet(S.seen[0], who[x / 8], a, b);
                t = h.t; solid = lt(t, F(NONE));
                if (any(solid)) {
                    Side g = side_of(h.face);
                    f8 is = 1.f / s, nv = -(dot3(g.n, d) * is), w = t * S.pix * (.5f / S.size);          // how squarely it is seen; size of a sample
                    f8 edge = vmax(vabs(h.u), vabs(h.v)), on = clamp01((.84f - edge) / (w * (1.f + .35f / vmax(nv, F(.15f)))) + .5f);
                    v3 paint = V(vmix(F(.035f), g.c.x, on), vmix(F(.035f), g.c.y, on), vmix(F(.035f), g.c.z, on));
                    f8 sh = keep(gt(g.light, F(0)), F(1));
                    if (any(both(sh, solid))) sh = sh * lit(along(o, d, t));
                    v3 half = V(F(S.light[0]) - d.x * is, F(S.light[1]) - d.y * is, F(S.light[2]) - d.z * is);
                    f8 sharp = vmax(dot3(g.n, half) * inv_sqrt(dot3(half, half)), F(0));        // to the 32nd
                    for (int i = 0; i < 5; i++) sharp = sharp * sharp;
                    sharp = sharp * sh * GLOSS;
                    f8 far = clamp01((t - S.near) * (1 / (S.far - S.near))), dim = 1.f - far;
                    f8 fog = dim * vsqrt(dim) * .9f + .1f, back = 1.f - nv;
                    back = back * back * back * (.35f + .65f * dim);                            // blue light from behind, along the edges
                    f8 gone = vmax(1.f - 5.f * vmax(veiled * t - 1.f, F(0)), F(0)) * fog;       // something nearer: a dark rim round it
                    f8 base = (.70f + .30f * g.n.y) * AMBIENT + g.light * sh + nv * vsqrt(nv) * HEAD, own = g.glow * on * (.35f + .65f * fog);
                    base = (base + sharp * .55f) * gone + own; sharp = sharp * .45f * gone; back = back * gone;
                    c = V(paint.x * base + sharp + back * .10f, paint.y * base + sharp + back * .14f, paint.z * base + sharp + back * .34f);
                    c = V(keep(solid, c.x), keep(solid, c.y), keep(solid, c.z));
                }
            }
            if (any(solid) != 255) {                            // the room
                f8 idx = 1.f / d.x, idy = 1.f / d.y, idz = 1.f / d.z, down = lt(d.y, F(0));
                f8 tx = vabs(idx) * WALL - o.x * idx, tz = vabs(idz) * WALL - o.z * idz, ty = (sel(down, F(FLOOR), F(ROOF)) - o.y) * idy, tw = vmin(tx, tz);
                f8 flat = lt(ty, tw), side = lt(tx, tz), z = vmin(ty, tw), under = both(flat, down);
                v3 p = along(o, d, z);
                f8 px = sel(but(side, flat), p.z, p.x), pz = sel(flat, p.z, p.y - FLOOR), per = sel(flat, F(1), F(.5f)), half = sel(flat, F(.018f), F(.043f));
                f8 light = clamp01(1.f - z * sel(flat, sel(down, F(1 / 16.f), F(1 / 27.2f)), F(1 / 38.4f)));
                light = light * sel(under, light, vsqrt(light));
                f8 w = z * s * (S.pix * .65f), slope = keep(flat, vabs(idy));
                f8 gx = px * per, gz = pz * per;
                gx = (gx - vround(gx)) / per; gz = (gz - vround(gz)) / per;
                f8 l = vmax(cover(gx, half, 1.f / (w * (1.f + slope * vabs(d.x)))), cover(gz, half, 1.f / (w * (1.f + slope * vabs(d.z)))));
                f8 sh = F(1);
                if (any(under)) sh = sel(under, lit(p), sh);
                l = (l * S.shine * .62f * sel(under, .25f + .75f * sh, F(1)) + sel(under, .05f * sh, F(.035f))) * light;
                f8 warm = clamp01((S.gold - dot3(p, p)) * .05f);
                v3 e = V(mad(l, vmix(F(.11f), F(.92f), warm), vmix(F(.012f), F(.019f), warm)), mad(l, vmix(F(.68f), F(.68f), warm), vmix(F(.0078f), F(.0060f), warm)),
                         mad(l, vmix(F(.95f), F(.04f), warm), vmix(F(.050f), F(.046f), warm)));
                if (below[x / 8] && any(under)) {               // the cube once more, in the floor
                    Hit h = meet(S.seen[1], below[x / 8], a, b);
                    f8 there = both(under, lt(h.t, F(NONE)));
                    if (any(there)) {
                        Side g = side_of(h.face);
                        f8 on = clamp01((.84f - vmax(vabs(h.u), vabs(h.v))) / (h.t * S.pix * (1 / S.size)) + .5f), high = FLOOR - mad(d.y, h.t, o.y);
                        f8 much = keep(there, vexp(vmax(high, F(0)) * -.55f) * light * .75f), base = (g.light * .55f + AMBIENT * .8f + g.glow) * much;
                        base = base * (on * .95f + .05f);
                        e = V(mad(g.c.x, base, e.x), mad(g.c.y, base, e.y), mad(g.c.z, base, e.z));
                    }
                }
                e = mul3(e, vmax(1.f - 4.f * veiled * z, F(0)) * S.dark);
                c = sel3(solid, c, e); 
            }
            const long i = (long)y * len + x;
            c = mul3(c, F(EXPOSURE));
            _mm256_store_ps(f->r + i, c.x); _mm256_store_ps(f->g + i, c.y); _mm256_store_ps(f->b + i, c.z);
            _mm256_store_ps(f->z + i, keep(solid, t));
            _mm256_store_ps(f->m + i, sel(solid, F(M_WALL), F(M_WIRE)));
        }
    }
}

static void init(void) {
    shadow = mem(SHADOW * SHADOW * sizeof(float));
    rim = mem((size_t)RIM * 2 * sizeof(float));
}

const Scene scene_cube = { "cube", BARS, init, frame, rows };
