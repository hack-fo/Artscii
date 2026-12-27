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
// Only the places of the 27 are worked out here; light, shadows, room and mirror are those of the stage.
#include "stage.h"
#include "director.h"

enum { GOLDEN = 1 };                                            // 0: the room stays blue to the end
enum { BARS = 32, N = 27, HITS = 400 };

// Turns, one letter each: axis * 6 + layer * 2 + direction. The second list is read from its end, and its last turn solves the cube.
// If the layer named here would be hidden at that moment, code() takes the one in front of it.
static const char mix[] = "mboaiflrblegeidldngr", solve[] = "qhaiakcnifmkolmbj";

static struct { float tick, inside, glow[N], P[N][3], M[N][3][3], size; } S;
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
    speed *= act_time.pace;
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
    if (t >= 0) layer(code(n), over1(t / .115f, 1.4f), .55f * exp1(-9 * t));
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
        for (int i = 0; i < D.n && D.bar[i] <= b; i++) went += ease1((b - D.bar[i]) / .16f) * D.force[i];
        float g = (.25f + .75f * exp1(-.13f * went)) * (1 - .24f / join * b), shut = 1 - smooth1(join - .4f, join - .01f, b);
        whirl(g * shut * sqrt1(shut), b - 2, join - 2, 1 + 1.5f * (1 - ease1(b * .8f)), shut);
        S.inside = .85f * (1 - smooth1(join - .4f, join, b));
        all = .25f * S.tick;
    } else if (b < spin) {
        S.inside = 0;
        e = .26f * rings(b, 1, 6.5f) + .10f * rings(b, 0, 9);
    } else if (b < drop) {
        float u = b - spin, x = u * 4, no = min1(floor1(x), 12), wound = max1(0, u - 3);
        e = 1 - min1(1, wound / .75f); e = 1 - e * e;
        x -= no;                                                // on every beat they jump a little further apart
        float beats = no + ease1(x / .48f), beat = no < 12 ? exp1(-1.75f * x) : 0;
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
            for (int i = 0; i < D.n && D.bar[i] <= b; i++) if (D.bar[i] > apart + .5f) went += ease1((b - D.bar[i]) / .16f) * D.force[i];
            float g = ease1(u / .6f) * (.45f + .55f * exp1(-.13f * went)), shut = 1 - smooth1(2.55f, 2.98f, u);
            whirl(g * shut * sqrt1(shut), u, 2.2f, 1.1f, shut * ease1(u / .6f));
            S.inside = .1f + .75f * smooth1(0, .2f, u) * (1 - smooth1(2.6f, 3, u));
            all = .2f * S.tick;
        } else if (b < 30) e = .24f * rings(b, 1, 6.5f) + .08f * rings(b, 0, 9);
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
        for (int k = 0; k < 3; k++) S.P[i][k] *= 1 + e;
        if (b >= join && !(b >= spin && b < drop)) turn_by(R, S.P[i], S.M[i]);
        S.glow[i] += all;
    }
}

// ------------------------------------------------------------------------------------------------ once per picture
static float yaw_at(float b) { return .785f + .272f * (b - BARS); }
static float pitch_at(float b) { return .34f + .16f * sin1((b - 2) * .7f); }
static void looks(float b, float *ahead) {
    float yaw = yaw_at(b), pitch = pitch_at(b);
    ahead[0] = -sin1(yaw) * cos1(pitch); ahead[1] = -sin1(pitch); ahead[2] = -cos1(yaw) * cos1(pitch);
}

COLD void frame(const Beat *q, int cols, int rows, float aspect) {
    const float b = q->k * BARS;
    listen(q, b);
    move(b);
    stage_begin(cols, rows, aspect);
    for (int i = 0; i < N; i++) {
        int x = i / 9, y = i / 3 % 3, z = i % 3, outer = (x == 2) | (x == 0) << 1 | (y == 2) << 2 | (y == 0) << 3 | (z == 2) << 4 | (z == 0) << 5;
        stage_cube(S.P[i], S.size, S.M[i][0], outer, S.inside, S.glow[i]);
    }

    const int wide = aspect > 1;
    const float u = b - D.drop, away = 9.6f - 2.75f * smooth1(0, JOIN, b) + 1.55f * smooth1(-4, -1.5f, u) - 2.0f * smooth1(-1, -.2f, u)
        + .45f * smooth1(0, 1, u) + 1.7f * smooth1(5.9f, 6.6f, u) - 1.7f * smooth1(7.5f, 9, u) - (wide ? 0 : .45f * smooth1(31, 31.8f, b));
    const float yaw = yaw_at(b), dark = 1 - .75f * smooth1(-.4f, -.05f, u) * (u < 0);
    float ahead[3], to[3] = { 0, wide ? -.25f : -.05f, 0 }, eye[3];
    looks(b, ahead);
    for (int i = 0; i < 3; i++) eye[i] = to[i] - away * ahead[i];
    Cam cam = camera(eye, to, .06f * sin1(b * 1.2f), wide ? 28 : 24);
    Look k = stage_look(); k.trace = 0;
    // The light goes round with the camera, high up on the left: whatever side is seen can be read.
    k.light[0] = .681f * sin1(yaw - .4f); k.light[1] = .732f; k.light[2] = .681f * cos1(yaw - .4f);
    k.reach = 4.8f; k.near = away - 2.6f; k.far = away + 3.1f; k.floor = -2.55f; k.roof = 5.4f; k.mirror = .75f; k.amb = .17f; k.head = .3f; k.gloss = .45f;
    k.shine = .55f + .9f * S.tick + 1.6f * exp1(-3 * max1(0, u)) * (u >= 0 && u < 4);
    const float r = 26 * max1(0, u - 6);                        // the room turns to gold from its middle outwards, while the cube is apart
    k.reached = GOLDEN ? r * r : 0;
    for (int i = 0; i < 3; i++) k.line[i] = ICE[i] * .7f * dark, k.line2[i] = GOLD[i] * .7f, k.sky[i] *= dark, k.foot[i] *= dark;
    stage_show(&cam, &k);
}

const Scene scene_cube = { "cube", BARS, 0, frame, stage_rows };
