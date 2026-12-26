// scene_whirl.c - the ground is a whirlpool of columns, and every kick sends a ring through it; from bar 4 on their tops leave them, wind up
// into the air and are a flower that opens and shuts, until the wind takes it.
//
// 750 columns in 15 rings, 420 tops: more than a thousand boxes on the stage of stage.h, set up anew for every picture.
#include "stage.h"

enum { BARS = 8, RINGS = 15, COLUMNS = 750, TOPS = 420 };
static const float RISE = 4, WIND = 7.5f, BASE = -2, LOW[3] = { .07f, .10f, .55f };

static struct { float r[COLUMNS + 2], a[COLUMNS + 2], s[COLUMNS + 2], c[COLUMNS + 2], h[COLUMNS + 2]; } *col;      // how far out, on which side (and its sine and cosine), how high just now

COLD void init(void) {
    col = mem(sizeof *col);
    int n = 0;
    for (int j = 0; j < RINGS; j++) for (int i = 0; i < 8 + 6 * j; i++, n++) {
        float a = (i + .5f * (j & 1)) / (8 + 6 * j) * TAU;
        col->r[n] = .95f + .60f * j; col->a[n] = a; col->s[n] = sin1(a); col->c[n] = cos1(a);
    }
}

// Three arms that go round, a push further with every snare; a ring runs out from the middle with every kick.
static void heights(const Drums *d, float b) {
    const f8 turn = F(TAU * (.22f * b + .10f * went(&d->snare, b, .18f))), grow = F(smooth1(0, .12f, b)), loud = F(1.15f + .7f * hit(&d->kick, b, 5.3f));
    for (int i = 0; i < COLUMNS; i += 8) {
        f8 r = _mm256_loadu_ps(col->r + i), h = vsin(3.f * (_mm256_loadu_ps(col->a + i) - turn) + 1.15f * r) * .55f + .55f;
        h = vpow(h, F(1.6f)) * loud;
        for (int k = d->kick.n; k--; ) {
            float u = b - d->kick.at[k];
            if (u >= 1) break;
            f8 x = (r - 13 * u) * (1 / .75f);
            h = h + vexp(-(x * x) - 2.2f * u) * 1.5f;
        }
        _mm256_storeu_ps(col->h + i, h * grow * clamp01((10.2f - r) * .5f) + .04f);
    }
}

COLD void frame(const Beat *q, int cols, int rows, float aspect) {
    const float b = q->k * BARS;
    const Drums *d = stage_drums(q, BARS);
    float rgb[6][3];
    stage_begin(cols, rows, aspect);
    heights(d, b);
    for (int i = 0; i < COLUMNS; i++) {
        static const float side[6] = { .55f, .55f, 1.15f, .2f, .55f, .55f };           // right left top foot front back
        const float h = col->h[i], k = min1(1, h * (1 / 2.1f)), s = col->s[i], c = col->c[i];
        const float p[3] = { col->r[i] * s, BASE + h * .5f, col->r[i] * c }, half[3] = { min1(.235f, col->r[i] * .29f), h * .5f, .235f }, R[9] = { c, 0, s, 0, 1, 0, -s, 0, c };
        for (int j = 0; j < 18; j++) rgb[j / 3][j % 3] = mix1(LOW[j % 3], PINK[j % 3], k) * side[j / 3];
        stage_box(p, half, R, rgb, .35f * lin1(h, 1.2f, 2.2f));
    }

    // From the middle outwards the tops leave. Each has its place on a ball; how far out it stands there runs round in waves: petals.
    const float wind[3] = { cos1(.2f + .36f * BARS), 0, sin1(.2f + .36f * BARS) };         // across the picture
    const float c = b - RISE, up = smooth1(0, 1, c), beat = hit(&d->kick, b, 7), shine = .18f + .4f * hit(&d->kick, b, 8);
    for (int j = 0; c >= 0 && j < TOPS; j++) {
        const float no = (float)j / TOPS, g = smooth1(0, .55f, c - .55f * no), v = 1 - 2 * (no + .5f / TOPS), there = min1(1, c / .05f);
        const float pop = 1 + .34f * sin1(TAU * (j % 13) / 13 + 2.2f * v - c * TAU * .75f) + .24f * beat;
        float to = (j * 2.39996323f * (1 + .012f * sin1(c * 1.7f)) + 1.3f * c - col->a[j]) * (1 / TAU);
        float a = col->a[j] + (to - floor1(to) + 1) * TAU * g;                          // the way round, and once more
        float r = mix1(col->r[j], 1.75f * pop * sqrt1(1 - v * v), g), y = mix1(BASE + col->h[j] + .1f, .35f + 1.75f * pop * v, g) + 1.3f * sin1(PI * g);
        float p[3] = { r * sin1(a), y, r * cos1(a) };
        // the long side points away from the middle of the flower
        float n[3] = { p[0], y - .35f, p[2] }, l = 1 / sqrt1(n[0] * n[0] + n[1] * n[1] + n[2] * n[2] + 1e-9f), m[3];
        for (int i = 0; i < 3; i++) n[i] = n[i] * l * g;
        n[1] += 1 - g;
        l = 1 / sqrt1(n[0] * n[0] + n[1] * n[1] + n[2] * n[2] + 1e-9f);
        for (int i = 0; i < 3; i++) n[i] *= l;
        m[0] = n[1] * .001f - n[2]; m[1] = -n[0] * .001f; m[2] = n[0];                  // across it and level
        l = 1 / sqrt1(m[0] * m[0] + m[1] * m[1] + m[2] * m[2] + 1e-9f);
        for (int i = 0; i < 3; i++) m[i] *= l;
        // The wind: it takes the side away from it first, and each tumbles as it flies.
        const float lee = .5f - .5f * (n[0] * wind[0] + n[2] * wind[2]), fly = lin1(b, WIND + .22f * lee + .07f * hash1(j, 7), WIND + .22f * lee + .07f * hash1(j, 7) + .21f), curl = j * 2.4f + 9 * fly;
        p[0] += wind[0] * 10 * fly * fly + .9f * fly * sin1(curl) * wind[2]; p[1] += 1.6f * fly + .8f * fly * cos1(curl); p[2] += wind[2] * 10 * fly * fly - .9f * fly * sin1(curl) * wind[0];
        const float still[9] = { m[0], n[0], m[1] * n[2] - m[2] * n[1], m[1], n[1], m[2] * n[0] - m[0] * n[2], m[2], n[2], m[0] * n[1] - m[1] * n[0] };
        float R[9], tumble[9];
        turn3(tumble, n[2], .4f, -n[0], fly * (4 + 5 * hash1(j, 8)));
        mul33(R, tumble, still);
        const float half[3] = { .125f * there, (.10f + .55f * g * lin1(pop, .7f, 1.7f)) * there, .125f * there }, k = lin1(pop, .85f, 1.35f);
        for (int i = 0; i < 18; i++) rgb[i / 3][i % 3] = mix1(PINK[i % 3], GOLD[i % 3], k);
        stage_box(p, half, R, rgb, shine);
    }

    const float away = c < 0 ? mix1(9.6f, 8.2f, smooth1(0, 3.5f, b)) : mix1(8.2f, 6.6f, up);
    const float pitch = c < 0 ? mix1(1.02f, .74f, smooth1(0, 3, b)) : mix1(.74f, .26f, up) + .16f * sin1(c * 1.5f);
    const float to[3] = { 0, mix1(-1.5f, .1f, up), 0 };
    Cam cam = orbit(d, b, (Ride){ .75f, .12f, .22f, .18f }, .2f + .36f * b, pitch, away, to, 27, 0);
    Look k = stage_look();
    k.light[0] = -.6f; k.light[1] = .62f; k.light[2] = .35f; k.mid[1] = -1; k.reach = 7.5f;
    k.near = away - 4.2f; k.far = away + 6.5f; k.dark = .05f; k.gloss = .5f; k.halo = 4.5f; k.amb = .14f - .0864f * up;
    k.floor = BASE - .3f; k.roof = 7.5f; k.mirror = 0; k.see = 26; k.shine = .45f + .8f * hit(&d->both, b, 8); k.expo = 1.75f;
    for (int i = 0; i < 3; i++) k.line[i] = PINK[i] * .8f;
    stage_show(&cam, &k);
}

const Scene scene_whirl = { "whirl", BARS, init, frame, stage_rows };
