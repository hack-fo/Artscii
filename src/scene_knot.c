// scene_knot.c - a knot, all the way round and all the way in.
//
//   knot     4 bars   it is there with the drop, as thick as an arm, and twisted like a rope that never stops turning; lumps
//                     run through it with every kick, and at the end it swallows the camera
//   tunnel   4 bars   inside it: the walls turn, every snare turns them the other way, a ring of light runs ahead with every
//                     drum, and 27 cubes fly in front in a whirl
//
// A song of your own gets a rope of its own: one of 12 knots, 3 to 6 corners, pearls or notches, its twist and two of the colours;
// the tunnel is the inside of that rope, and the cubes fly in a whirl or as one whole cube.
#include "stage.h"

// ---------------------------------------------------------------- what the rope of this song is like
enum { PARTS = 440, SLICES = 130 };                             // pieces the rope is made of, pieces of the tunnel
static Cam way[PARTS + 1];                                      // the line of the rope: place, and two directions across it, just what seat() works out

// What is added to the numbers of the built-in show, from .. to, in fiftieths. Up to BENDS it is heard in the song, up to SKEW it is luck
// of the song, for the tunnel is made like the rope; the rest is luck of the act. SPEED: more than 3, and the stripes of the tunnel flash.
enum { FAT, LIGHT, SPEED, LENS, BENDS, MINE, CORNERS = OWN_LUCK, WAIST, CUT, TWIST, PAIR, FLIGHT, SKEW, KIND, AXIS_X, AXIS_Y, TURN, SPIN, OWNS };
static const signed char range[OWNS][2] = {
    [FAT] = { -2, 5 }, [LIGHT] = { 10, 14 }, [SPEED] = { -12, 3 }, [LENS] = { 0, 32 }, [BENDS] = { -35, 40 }, [MINE] = { 50, 50 },
    [CORNERS] = { -99, 127 }, [WAIST] = { -5, 10 }, [CUT] = { 70, 127 }, [TWIST] = { -120, 45 }, [PAIR] = { 15, 99 }, [FLIGHT] = { -90, 127 },
    [SKEW] = { -11, 11 }, [KIND] = { 0, 119 }, [AXIS_X] = { -6, 6 }, [AXIS_Y] = { -6, 6 }, [TURN] = { 0, 127 }, [SPIN] = { -9, 27 },
};
static float own[OWNS], thick, skew;
static const float (*paint)[3];                                 // its two colours: the first and the third from here
static int corners;

static void rope_made(void) {
    // the line: how often it goes round the axis, how often round the tube; how thick, in 64ths
    static const char kinds[][3] = { "\2\3\100", "\3\4\63", "\4\5\47", "\1\0\160", "\5\3\52", "\4\1\61", "\3\2\77", "\5\2\57",
                                     "\4\3\61", "\2\1\105", "\3\1\73", "\5\4\46" };
    static const float up[3] = { 0, 0, 1 };
    static int is;
    if (is == made) return;
    is = made;
    for (int i = 0; i < OWNS; i++) own[i] = vary(i < KIND ? i : i + OWN_ACT - KIND, range[i][0] * .02f, range[i][1] * .02f, 0);
    const char *kind = kinds[(int)(own[KIND] * 5)];
    const int P = kind[0], Q = kind[1];
    paint = tint + 1 - (int)own[PAIR];
    corners = 4 + (int)own[CORNERS]; skew = corners > 3 ? own[SKEW] : 0;
    thick = kind[2] * (1 / 64.f) * (.437f + own[FAT]);
    for (int i = 0; i <= PARTS; i++) {
        const float u = i * TAU / PARTS, c2 = cos1(P * u), s2 = sin1(P * u), c3 = cos1(Q * u), s3 = sin1(Q * u), r = 1.36f + .64f * c3;
        const float t[3] = { -P * r * s2 - Q * .64f * s3 * c2, P * r * c2 - Q * .64f * s3 * s2, -Q * .64f * c3 };
        const float at[3] = { r * c2, r * s2, -.64f * s3 };
        way[i] = seat(at, t, up, 0);
    }
}

static float bulge(int j) {                                     // how wide it is there: pearls, or notches
    const float x = j % 20 * .1f - 1;
    return min1(1, max1(1 + own[WAIST], own[CUT] * (1 - x * x)));
}
// One more point of a line, `at`, and the sides from the last one to it. turn: how far the rope is turned there, wide: from its middle to a corner,
// j: number of the piece, in: 1 to look outwards, -1 inwards; dim 0: a rib of black; deep: how much of the colour is that of a wall. With i = 0 a line begins
static void slice(int i, const float (*at)[3], float turn, float wide, int j, float in, float dim, float deep, float glow) {
    static float ring[2][6][3], mid[2][3];
    float (*p)[3] = ring[~i & 1], (*q)[3] = ring[i & 1], *m = mid[~i & 1], *o = mid[i & 1], slope = (bulge(j) - bulge(j + 1)) * 80;
    wide *= bulge(j + 1);
    for (int k = 0; k < 3; k++) o[k] = at[0][k];
    for (int c = 0; c < corners; c++) {
        const float a = turn + (c + .5f) * (TAU / corners) + (c & 1 ? skew : -skew), x = cos1(a) * wide, y = sin1(a) * wide;
        for (int k = 0; k < 3; k++) q[c][k] = o[k] + at[1][k] * x - at[2][k] * y;
    }
    if (i) for (int c = 0; c < corners; c++) {
        const int e = (c + 1) % corners, which = (own[WAIST] < 0 && in < 0 ? j / 20 : c + corners) & 1;       // rings of colour are for the inside: on a knot they were patches
        // On a wall all colours are equally bright, and not very, or it would flash as it goes by. Gold and fire would be brown then, and green dull:
        // they become pink, red and blue
        const float *hue = paint[2 * which], on_wall[3] = { hue[0], .4f * min1(hue[1], hue[2]), 1.5f * max1(hue[1], hue[2]) };
        float n[3], rgb[3];
        for (int k = 0; k < 3; k++) {
            n[k] = (p[c][k] + p[e][k] + q[c][k] + q[e][k] - 2 * (m[k] + o[k]) + (o[k] - m[k]) * slope) * in;
            rgb[k] = dim > 0 ? mix1(hue[k], on_wall[k], deep) * dim : .02f;
        }
        stage_face(p[c], q[c], q[e], p[e], n, rgb, glow);
    }
}

// ---------------------------------------------------------------- the knot
COLD void knot_frame(const Beat *q, int cols, int rows, float aspect) {
    rope_made();
    const float bars = 4, b = q->k * bars;
    const Drums *d = stage_drums(q, bars);
    const float bass = hit(&d->kick, b, 5.3f), phase = TAU * ((.42f + own[SPEED]) * b + .16f * went(&d->snare, b, .16f));
    const float size = max1(.02f, over1(b / .13f, 1.6f)) * ((2.437f + .35f * own[MINE]) / (2 + thick));
    float turn[9];
    turn3(turn, own[AXIS_X], own[AXIS_Y], 1, (.55f + own[SPIN]) * b + own[TURN]);
    stage_begin(cols, rows, aspect);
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
        float at[3][3];
        for (int k = 0; k < 3; k++) mul3v(at[k], turn, way[i].p + 3 * k);
        for (int k = 0; k < 3; k++) at[0][k] *= size;
        slice(i, at, (3 + (int)(own[TWIST] * 3)) * x * TAU + phase, thick * (1 + .10f * bass) * (1 + .55f * min1(w, 1.4f)) * size, i + 19, 1, (i + 4) / 5 & 1 ? 1 : .62f, 0, .75f * min1(w, 1));
    }

    const float go = lin1(b, bars - .22f, bars), to[3] = { 0, 1.25f * go, 0 };
    Cam c = orbit(d, b, (Ride){ .95f, .15f, .28f, .18f }, (.34f * b - .5f) * (1 - own[MINE]), .28f - .16f * own[MINE] + .22f * sin1(b * 1.1f), mix1(7 - 3 * own[LENS], 1.9f, go * go), to, 24 + 14 * go + 12 * own[LENS], .12f * sin1(b * 2.1f) + .8f * go * go);
    Look l = stage_look();
    l.reach = 3.2f; l.near = 5; l.far = 9.2f; l.floor = -2.75f; l.roof = 5.2f; l.dark = .07f; l.gloss = .8f; l.nearest = .05f; l.head = .18f;
    for (int i = 0; i < 3; i++) l.line[i] = paint[2][i] * .9f;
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
    p[0] = (1.5f * sin1(z * .21f) + .5f * sin1(z * .47f)) * (1 + own[BENDS]); p[1] = (.9f * sin1(z * .17f + 1) + .4f * cos1(z * .39f)) * (1 + own[BENDS]); p[2] = z;
}

COLD void tunnel_frame(const Beat *q, int cols, int rows, float aspect) {
    rope_made();
    static const float up[3] = { 0, 1, 0 };
    const float bars = 4, b = q->k * bars, dz = .15f;
    const Drums *d = stage_drums(q, bars);
    const float bass = hit(&d->kick, b, 5.3f), side = side_of(d, b, .20f), turned = went(&d->snare, b, .2f);
    const float z0 = (7.5f + 10 * own[SPEED]) * b + 1.7f * went(&d->kick, b, .16f), wide = (corners < 4 ? 2.1f : 1.55f) * (1 + .07f * bass);
    const int j0 = (int)floor1((z0 - 1.2f) / dz);
    stage_begin(cols, rows, aspect);
    for (int i = 0; i < SLICES; i++) {
        const float z = (j0 + i) * dz, ahead = z - z0;
        float at[3], back[3], t[3];
        line_at(at, z); line_at(back, z - dz); line_at(t, z + dz);
        for (int k = 0; k < 3; k++) t[k] -= back[k];
        const Cam c = seat(at, t, up, 0);
        const float a = z - dz - z0;                            // rings of light
        float light = 0;
        for (int j = d->both.n; j--; ) {
            float s = b - d->both.at[j], y = (a - 2.4f - 15 * s) * (1 / .34f);
            if (s > .9f || d->both.at[j] < -.01f) break;
            if (s >= 0 && y * y < 20) light += d->both.how[j] * exp1(-y * y - s * 1.3f);
        }
        // In a song the walls have light of their own, down to the end, and a ring of light brings out the full colour
        const int dark = (int)floor1((z - dz) / .75f + 1e-3f) & 1;
        light = min1(light, 1.2f);
        slice(i, (const float (*)[3])c.p, ahead * (.20f + .15f * own[TWIST]) * side + .9f * b + .5f * turned, wide, 2 * (j0 + i - 1), -1,
            (j0 + i - 1) % 5 ? .62f * (dark ? .50f + .20f * own[MINE] : .92f) : 0, own[MINE] * max1(0, 1 - light), (1.25f - 1.5f * own[LIGHT]) * light + own[LIGHT] * (1 + .4f * a));
    }

    const float kick = hit(&d->kick, b, 8), glow = .22f + .35f * hit(&d->both, b, 8);
    const int one = own[FLIGHT] > 0;                            // not a whirl but the whole cube of the song, which breathes
    for (int i = 0; i < (one ? 64 : 27); i++) {
        const signed char *l = loose[one ? 0 : i];
        float rnd[5], p[3], R[9];
        for (int k = 0; k < 5; k++) rnd[k] = l[3 + k] * (1 / 127.f);
        if (one) rnd[0] = -.548f, rnd[1] = .19f * kick;         // in the middle, and it does not rush at the camera
        const float r = .34f + .62f * rnd[0], f = i * (2.39996f - own[TURN]) + b * 4.2f + 1.1f * turned;
        turn3(R, l[0], l[1], l[2], b * (3 + 4 * rnd[3]) + rnd[4] * TAU);
        line_at(p, z0 + 2 + 2.9f * rnd[1] + .35f * sin1(b * 2 + rnd[2] * TAU + 4.053f) - .55f * kick);
        __m128 M[4];
        for (int k = 0; k < 3; k++) {                           // the one cube turns about the corner that points at the camera: three sides are always seen
            const float w = b * 1.7f + .8f * turned + k * (TAU / 3);
            M[k] = one ? (__m128){ .8165f * cos1(w), .8165f * sin1(w), .5774f } : (__m128){ R[k], R[3 + k], R[6 + k] };
        }
        M[3] = (__m128){ p[0] + r * cos1(f), p[1] + r * sin1(f), p[2] };
        cube_piece(i, M, .43f, one ? -.03f - .08f * kick : .43f, one ? 0 : .9f, glow + own[LIGHT]);
    }

    float p[3], t[3];
    line_at(p, z0); line_at(t, z0 + 2.6f);
    for (int k = 0; k < 3; k++) t[k] -= p[k];
    const float tilt = .35f * sin1(b * 1.9f + 3.536f), high[3] = { sin1(tilt), cos1(tilt), 0 };
    Cam c = seat(p, t, high, 45 * (1 - .11f * hit(&d->kick, b, 10)));
    Look l = stage_look();
    l.power = 0; l.amb = .09f; l.head = 1.35f - 4.6f * own[LIGHT]; l.near = 1.2f; l.far = 17; l.dark = 0; l.halo = 2.2f; l.open = 1; l.gloss = 0; l.nearest = .03f;
    for (int k = 0; k < 3; k++) l.rim[k] = l.sky[k] = l.foot[k] = 0;
    if (b > bars - .06f && q->all < .1f) l.expo = 0;            // a blink of black, if the music is silent, too
    stage_show(&c, &l);
}

const Scene scene_knot = { "knot", 4, 0, knot_frame, stage_rows };
const Scene scene_tunnel = { "tunnel", 4, 0, tunnel_frame, stage_rows };
