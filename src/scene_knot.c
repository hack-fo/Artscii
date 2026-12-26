// scene_knot.c - a knot, all the way round and all the way in.
//
//   knot     4 bars   it is there with the drop, as thick as an arm, and twisted like a rope that never stops turning; lumps
//                     run through it with every kick, and at the end it swallows the camera
//   tunnel   4 bars   inside it: the walls turn, every snare turns them the other way, a ring of light runs ahead with every
//                     drum, and 27 cubes fly in front in a whirl
#include "stage.h"

// ---------------------------------------------------------------- the knot
enum { PARTS = 440, SLICES = 130 };                             // pieces the rope is made of, pieces of the tunnel
static float way[PARTS + 1][3][3];                              // the line of the rope: place, and two directions across it

static void set_across(float (*w)[3], const float *t, const float *up) {   // t: the way ahead
    float *a = w[1], *b = w[2], l;
    a[0] = t[1] * up[2] - t[2] * up[1]; a[1] = t[2] * up[0] - t[0] * up[2]; a[2] = t[0] * up[1] - t[1] * up[0];
    l = 1 / sqrt1(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]);
    for (int i = 0; i < 3; i++) a[i] *= l;
    b[0] = t[1] * a[2] - t[2] * a[1]; b[1] = t[2] * a[0] - t[0] * a[2]; b[2] = t[0] * a[1] - t[1] * a[0];
    l = 1 / sqrt1(t[0] * t[0] + t[1] * t[1] + t[2] * t[2]);
    for (int i = 0; i < 3; i++) b[i] *= l;
}

COLD void knot_init(void) {
    static const float up[3] = { 0, 0, 1 };
    for (int i = 0; i <= PARTS; i++) {
        float u = i * TAU / PARTS, c2 = cos1(2 * u), s2 = sin1(2 * u), c3 = cos1(3 * u), s3 = sin1(3 * u), r = 1.36f + .64f * c3;
        float t[3] = { -2 * r * s2 - 1.92f * s3 * c2, 2 * r * c2 - 1.92f * s3 * s2, -1.92f * c3 };
        way[i][0][0] = r * c2; way[i][0][1] = r * s2; way[i][0][2] = -.64f * s3;
        set_across(way[i], t, up);
    }
}

// The four corners round one point of a line. turn: how far the rope is turned there, thick: from its middle to a corner.
VEC void ring(float (*p)[3], const float (*w)[3], float turn, float thick) {
    for (int j = 0; j < 4; j++) {
        float a = turn + (j + .5f) * (PI / 2), c = cos1(a) * thick, s = sin1(a) * thick;
        for (int k = 0; k < 3; k++) p[j][k] = w[0][k] + w[1][k] * c + w[2][k] * s;
    }
}
// The four sides between one point and the next. in: 1 to look outwards, -1 inwards.
static void piece(float (*p)[3], float (*q)[3], const float *mid, const float rgb[4][3], float in, float glow) {
    for (int j = 0; j < 4; j++) {
        int k = (j + 1) & 3;
        float n[3];
        for (int i = 0; i < 3; i++) n[i] = (p[j][i] + p[k][i] + q[j][i] + q[k][i] - 4 * mid[i]) * in;
        stage_face(p[j], q[j], q[k], p[k], n, rgb[j], glow);
    }
}

COLD void knot_frame(const Beat *q, int cols, int rows, float aspect) {
    const float bars = 4, b = q->k * bars;
    const Drums *d = stage_drums(q, bars);
    const float bass = hit(&d->kick, b, 5.3f), phase = TAU * (.42f * b + .16f * went(&d->snare, b, .16f));
    const float size = max1(.02f, over1(b / .13f, 1.6f));
    float turn[9];
    turn3(turn, 0, 0, 1, .55f * b);
    stage_begin(cols, rows, aspect);
    float ring_[2][4][3], mid[2][3];
    for (int i = 0; i <= PARTS; i++) {
        // the lumps: from every kick one runs each way
        float w = 0, x = i / (float)PARTS;
        for (int j = d->kick.n; j--; ) {
            float t = b - d->kick.at[j];
            if (t > 1.2f) break;
            if (t < 0 || d->kick.at[j] < -.01f) continue;
            for (int s = 0; s < 2; s++) {
                float y = x - (s ? .5f - .52f * t : .52f * t) + .5f;
                y = (y - floor1(y) - .5f) * (1 / .035f);
                if (y * y < 20) w += d->kick.how[j] * exp1(-y * y - t * 1.6f);
            }
        }
        float at[3][3], (*now_)[3] = ring_[i & 1], (*was)[3] = ring_[~i & 1];
        for (int k = 0; k < 3; k++) mul3v(at[k], turn, way[i][k]);
        for (int k = 0; k < 3; k++) at[0][k] *= size, mid[i & 1][k] = at[0][k];
        ring(now_, at, 3 * x * TAU + phase, .437f * (1 + .10f * bass) * (1 + .55f * min1(w, 1.4f)) * size);
        if (!i) continue;
        float rgb[4][3], m[3], dim = (i - 1) / 5 & 1 ? .62f : 1;
        for (int k = 0; k < 12; k++) rgb[k / 3][k % 3] = (k / 3 & 1 ? VIOLET : GOLD)[k % 3] * dim;
        for (int k = 0; k < 3; k++) m[k] = (mid[0][k] + mid[1][k]) / 2;
        piece(was, now_, m, rgb, 1, .75f * min1(w, 1));
    }

    const float go = lin1(b, bars - .22f, bars), to[3] = { 0, 1.25f * go, 0 };
    Cam c = orbit(d, b, (Ride){ .95f, .15f, .28f, .18f }, -.5f + .34f * b, .28f + .22f * sin1(b * 1.1f), mix1(7, 1.9f, go * go), to, 24 + 14 * go, .12f * sin1(b * 2.1f) + .8f * go * go);
    Look l = stage_look();
    l.reach = 3.2f; l.near = 5; l.far = 9.2f; l.floor = -2.75f; l.roof = 5.2f; l.dark = .07f; l.gloss = .8f; l.nearest = .05f; l.head = .18f;
    for (int i = 0; i < 3; i++) l.line[i] = VIOLET[i] * .9f;
    l.shine = .5f + .9f * hit(&d->both, b, 8);
    stage_show(&c, &l);
}

// ---------------------------------------------------------------- inside it
// Where the cubes fly and how they tumble: an axis, and five numbers 0..1.
static const signed char loose[27][8] = {
    { 25, -26, 127, 100, 53, 93, 90, 118 },
    { 25, -127, 86, 93, 118, 123, 2, 110 },
    { 127, 92, -69, 122, 19, 124, 113, 104 },
    { -127, -63, 4, 30, 102, 117, 34, 68 },
    { -127, -12, -68, 118, 5, 93, 78, 4 },
    { -127, -94, -55, 2, 96, 65, 118, 8 },
    { 50, 127, -16, 8, 44, 55, 123, 71 },
    { 127, -62, 33, 31, 113, 29, 16, 37 },
    { 127, 13, -105, 70, 103, 71, 37, 52 },
    { -127, -63, 30, 80, 122, 47, 70, 75 },
    { -127, -26, -20, 18, 52, 116, 5, 104 },
    { 127, 50, 83, 105, 1, 46, 10, 83 },
    { -106, -21, 127, 89, 120, 16, 110, 8 },
    { 125, -106, 127, 55, 62, 124, 99, 39 },
    { 127, 74, 25, 110, 112, 65, 44, 126 },
    { -20, 94, 127, 23, 112, 103, 85, 122 },
    { 127, 93, 25, 95, 109, 31, 18, 85 },
    { -127, 0, 69, 21, 50, 116, 71, 73 },
    { -127, 39, 42, 67, 66, 11, 125, 73 },
    { 75, -127, -71, 98, 124, 75, 41, 24 },
    { -32, -85, 127, 25, 73, 76, 122, 9 },
    { -127, 84, -66, 95, 23, 49, 8, 92 },
    { 127, 106, 51, 50, 111, 60, 116, 97 },
    { -127, 3, 39, 16, 9, 9, 110, 81 },
    { 70, -43, 127, 21, 86, 40, 90, 58 },
    { -127, -64, 90, 100, 12, 74, 25, 103 },
    { 3, 127, 12, 126, 23, 122, 102, 61 },
};

static void line_at(float *p, float z) {                        // the middle of the tunnel
    p[0] = 1.5f * sin1(z * .21f) + .5f * sin1(z * .47f); p[1] = .9f * sin1(z * .17f + 1) + .4f * cos1(z * .39f); p[2] = z;
}

COLD void tunnel_frame(const Beat *q, int cols, int rows, float aspect) {
    static const float up[3] = { 0, 1, 0 };
    const float bars = 4, b = q->k * bars, dz = .15f;
    const Drums *d = stage_drums(q, bars);
    const float bass = hit(&d->kick, b, 5.3f), side = side_of(d, b, .20f), turned = went(&d->snare, b, .2f);
    const float z0 = 7.5f * b + 1.7f * went(&d->kick, b, .16f), wide = 1.55f * (1 + .07f * bass);
    const int j0 = (int)floor1((z0 - 1.2f) / dz);
    stage_begin(cols, rows, aspect);
    float ring_[2][4][3], mid[2][3];
    for (int i = 0; i < SLICES; i++) {
        const float z = (j0 + i) * dz, ahead = z - z0;
        float at[3][3], back[3], t[3], (*now_)[3] = ring_[i & 1], (*was)[3] = ring_[~i & 1];
        line_at(at[0], z); line_at(back, z - dz); line_at(t, z + dz);
        for (int k = 0; k < 3; k++) t[k] -= back[k], mid[i & 1][k] = at[0][k];
        set_across(at, t, up);
        ring(now_, at, ahead * .20f * side + .9f * b + .5f * turned, wide);
        if (!i) continue;
        const float a = z - dz - z0;                            // rings of light
        float light = 0;
        for (int j = d->both.n; j--; ) {
            float s = b - d->both.at[j], y = (a - 2.4f - 15 * s) * (1 / .34f);
            if (s > .9f || d->both.at[j] < -.01f) break;
            if (s >= 0 && y * y < 20) light += d->both.how[j] * exp1(-y * y - s * 1.3f);
        }
        const int rib = (j0 + i - 1) % 5 == 0;
        const float dim = (int)floor1((z - dz) / .75f + 1e-3f) & 1 ? .50f : .92f;
        float rgb[4][3], m[3];
        for (int k = 0; k < 12; k++) rgb[k / 3][k % 3] = rib ? .02f : (k / 3 & 1 ? VIOLET[k % 3] * .62f : GOLD[k % 3] * .62f) * dim;
        for (int k = 0; k < 3; k++) m[k] = (mid[0][k] + mid[1][k]) / 2;
        piece(was, now_, m, rgb, -1, 1.25f * min1(light, 1.2f));
    }

    const float kick = hit(&d->kick, b, 8), glow = .22f + .35f * hit(&d->both, b, 8);
    for (int i = 0; i < 27; i++) {
        float rnd[5], p[3], R[9];
        for (int k = 0; k < 5; k++) rnd[k] = loose[i][3 + k] * (1 / 127.f);
        float r = .34f + .62f * rnd[0], f = i * 2.39996f + b * 4.2f + 1.1f * turned;
        line_at(p, z0 + 2 + 2.9f * rnd[1] + .35f * sin1(b * 2 + rnd[2] * TAU + 4.053f) - .55f * kick);
        p[0] += r * cos1(f); p[1] += r * sin1(f);
        turn3(R, loose[i][0], loose[i][1], loose[i][2], b * (3 + 4 * rnd[3]) + rnd[4] * TAU);
        // the sides that show while the 27 are one cube
        int x = i / 9, y = i / 3 % 3, z = i % 3, outer = (x == 2) | (x == 0) << 1 | (y == 2) << 2 | (y == 0) << 3 | (z == 2) << 4 | (z == 0) << 5;
        stage_cube(p, .215f, R, outer, .9f, glow);
    }

    float p[3], t[3];
    line_at(p, z0); line_at(t, z0 + 2.6f);
    for (int k = 0; k < 3; k++) t[k] -= p[k];
    const float tilt = .35f * sin1(b * 1.9f + 3.536f), high[3] = { sin1(tilt), cos1(tilt), 0 };
    Cam c = seat(p, t, high, 45 * (1 - .11f * hit(&d->kick, b, 10)));
    Look l = stage_look();
    l.power = 0; l.amb = .09f; l.head = 1.35f; l.near = 1.2f; l.far = 17; l.dark = 0; l.halo = 2.2f; l.open = 1; l.gloss = 0; l.nearest = .03f;
    for (int k = 0; k < 3; k++) l.rim[k] = l.sky[k] = l.foot[k] = 0;
    if (b > bars - .06f && q->all < .1f) l.expo = 0;            // a blink of black, if the music is silent, too
    stage_show(&c, &l);
}

const Scene scene_knot = { "knot", 4, knot_init, knot_frame, stage_rows };
const Scene scene_tunnel = { "tunnel", 4, 0, tunnel_frame, stage_rows };
