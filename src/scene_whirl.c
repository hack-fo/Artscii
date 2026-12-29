// scene_whirl.c - the ground is a whirlpool of columns, and every kick sends a ring through it; from bar 4 on their tops leave them, wind up
// into the air and are a flower that opens and shuts.
//
// 750 columns in 15 rings, 420 tops: more than a thousand boxes on the stage of stage.h, set up anew for every picture.
//
// So it is in the built-in show. In a song the rings may have 3 to 6 corners, the whirlpool three to six arms, and the tops wind up to one
// of four bodies: the flower with 13, 18 or 23 petals, or one of strands in two colours that sway round it. See range and bodies.
// All of them are full in the middle, and the ground always has arms: a dark hole with a ring round it looks like an eye.
#include "stage.h"

enum { BARS = 8, RINGS = 15, COLUMNS = 750, TOPS = 420, BODIES = 4, SONG = OWN_LUCK + 32, AGAIN = OWN_ACT + 32 };
static const float BASE = -2, LOW[3] = { .07f, .10f, .55f };

// What is different in every song: its number for vary(); from, to, and as in the built-in show, in 16ths.
enum { CORNERS, SHARP, SLOPE, THICK, DEEP, ARMS, WIND, WAY, OUT, RISE, BODY, STRANDS, PETALS, WRAP, WOBBLE, ALL };
static const signed char range[ALL][3] = {
    {  16, 112,   0 },      // the rings of columns have so many corners; less than 3: they are round
    {  12,  28,  16 },      // how narrow the crests of the waves are
    { -12,  12,   0 },      // the ground is higher outside, or inside
    {  12,  18,  16 },      // columns and strands
    {  12,  21,  16 },      // how far the body opens and shuts
    {  48, 111,  48 },      // arms of the whirlpool
    {   9,  24,  16 },      // how tightly they wind
    { -16,  16,  16 },      // which way round
    {   6,  11,   0 },      // how fast the waves run outwards
    {  32,  79,  64 },      // the bar in which the tops leave, at its first beat
    {  -8,  63,   0 },      // body, the first more often
    {  64, 127,  80 },      // half of its strands
    {  32,  79,  32 },      // how the tops of the flower are laid, which makes its petals: 13, 18 or 23
    {  16,  44,  16 },      // waves from one end to the other
    {   2,   6,  16 },      // how much they wind and unwind, and how softly one colour of the flower goes over into the other
};

// How far a body reaches up and down; 16: a ball; how thick it is, how much thicker where it begins, and at both ends; how much higher the
// camera stands; how far it opens and shuts. In 16ths.
static const signed char bodies[BODIES][7] = {
    {   0, 16, 28,  0,   0,  0, 16 },   // flower
    {   0, 16, 32,  0,   0,  2,  3 },   // ball
    {  27,  0, 34,  0, -34,  2,  3 },   // two cones
    {   9,  0, 18, -18,  0, 11,  6 },   // galaxy
};

// how high just now; how far out; how far out its ring is; on which side, and its sine and cosine
static struct { float h[COLUMNS + 2], r[COLUMNS + 2], w[COLUMNS + 2], a[COLUMNS + 2], s[COLUMNS + 2], c[COLUMNS + 2]; } col;

// Where the columns stand.
static void lay(const float *own) {
    const float side = TAU / floor1(own[CORNERS]);
    for (int n = 0, j = 0; j < RINGS; j++) for (int i = 0; i < 8 + 6 * j; i++, n++) {
        const float a = (i + .5f * (j & 1)) / (8 + 6 * j) * TAU;
        float r = col.w[n] = .95f + .60f * j;
        if (own[CORNERS] >= 3) r *= .85f / cos1(a - (floor1(a / side) + .5f) * side);     // from the round ring out to the side of a triangle, a square ..
        col.r[n] = r; col.a[n] = a; col.s[n] = sin1(a); col.c[n] = cos1(a);
    }
}

// The arms go round, a push further with every snare; a ring runs out from the middle with every kick.
// When the camera has come down the columns around it stay low: none may stand before the lens.
static void heights(const float *own, const Drums *d, float b, float way, float up) {
    const float turn = TAU * (.22f * b + .10f * went(&d->snare, b, .18f));
    const f8 grow = F(smooth1(0, .12f, b) * (1 - .6f * own[OUT] * up)), loud = F(1.15f + .7f * hit(&d->kick, b, 5.3f)), end = F(10.2f - 3.4f * up);
    for (int i = 0; i < COLUMNS; i += 8) {
        f8 r = _mm256_loadu_ps(col.r + i), h = vsin(floor1(own[ARMS]) * way * (_mm256_loadu_ps(col.a + i) - turn * way) + 1.15f * own[WIND] * (_mm256_loadu_ps(col.w + i) - turn * own[OUT])) * .55f + .55f;
        h = vpow(h, F(1.6f * own[SHARP])) * loud * (1 + own[SLOPE] * (1 - up) * (r * .2f - 1));
        for (int k = d->kick.n; k--; ) {
            float u = b - d->kick.at[k];
            if (u >= 1) break;
            f8 x = (r - 13 * u) * (1 / .75f);
            h = h + vexp(-(x * x) - 2.2f * u) * 1.5f;
        }
        _mm256_storeu_ps(col.h + i, h * grow * clamp01((end - r) * .5f) + .04f);
    }
}

VEC void unit(float *a) {
    const float l = 1 / sqrt1(a[0] * a[0] + a[1] * a[1] + a[2] * a[2] + 1e-9f);
    for (int i = 0; i < 3; i++) a[i] *= l;
}

COLD void frame(const Beat *q, int cols, int rows, float aspect) {
    float own[ALL];         // the first three belong to the song, then its bass and how wide it is, the others to the act: numbers 32 to 41
    for (int i = 0; i < ALL; i++) own[i] = vary(i < 3 ? SONG + i : i < 5 ? 3 * i - 9 : AGAIN - 5 + i, range[i][0] / 16.f, range[i][1] / 16.f, range[i][2] / 16.f);
    const float b = q->k * BARS, way = own[WAY] < 0 ? -1 : 1, yaw = way * (.2f + .36f * b), c = b - floor1(own[RISE]), up = smooth1(0, 1, c);
    const Drums *d = stage_drums(q, BARS);
    float rgb[6][3], low[3];
    for (int i = 0; i < 3; i++) { const float x = .3f * PINK[i] * PINK[i]; low[i] = vary(SONG, x, x, LOW[i]); }      // the same colour, dark and full
    stage_begin(cols, rows, aspect);
    lay(own);
    heights(own, d, b, way, up);
    for (int i = 0; i < COLUMNS; i++) {
        static const float side[6] = { .55f, .55f, 1.15f, .2f, .55f, .55f };           // right left top foot front back
        const float h = col.h[i], k = min1(1, h * (1 / 2.1f)), s = col.s[i], c = col.c[i], w = .235f * own[THICK];
        const float p[3] = { col.r[i] * s, BASE + h * .5f, col.r[i] * c }, half[3] = { min1(w, col.r[i] * .29f), h * .5f, w }, R[9] = { c, 0, s, 0, 1, 0, -s, 0, c };
        for (int j = 0; j < 18; j++) rgb[j / 3][j % 3] = mix1(low[j % 3], PINK[j % 3], k) * side[j / 3];
        stage_box(p, half, R, rgb, .35f * lin1(h, 1.2f, 2.2f));
    }

    // From the middle outwards the tops leave. Each has its place on the body: in the flower they are laid out like the seeds of a sunflower,
    // in a strand one below the other, and so broad that nothing is open between the strands, only far out a little. How far out a top stands
    // there runs round in waves: petals.
    const float beat = hit(&d->kick, b, 7), shine = .33f + .13f * hit(&d->kick, b, 5), wind = sin1(c * 1.7f);
    const int kind = (int)own[BODY], laid = (int)own[PETALS], petals = kind ? 2 * (int)own[STRANDS] : 5 * laid + 3;
    const float step = TAU / (kind ? petals : laid + .6180342f), broad = kind ? 3.3f / petals : 0;
    float is[7];
    for (int i = 0; i < 7; i++) is[i] = bodies[kind][i] / 16.f;
    if (aspect < 1) is[0] *= 1.3f;                                                  // taller where the picture is
    for (int j = 0; c >= 0 && j < TOPS; j++) {
        const float no = (float)j / TOPS, g = smooth1(0, .55f, c - .55f * no), v = 1 - 2 * (no + .5f / TOPS), there = min1(1, c / .05f);
        const float pop = 1 + .34f * is[6] * own[DEEP] * sin1(TAU * (j % petals) / petals + 2.2f * own[WRAP] * v - c * TAU * .75f) + .16f * beat;
        float to = (way * (j * (1 + own[WOBBLE] * .012f * wind) * step + 1.3f * c) - col.a[j]) * (1 / TAU);
        // The way round, and once more. The strands sway; the more there are the less, or the tops of one would not touch any more.
        const float a = col.a[j] + (to - floor1(to) + 1) * TAU * g + 27 * broad * broad * g / own[WRAP] * sin1(own[WRAP] * v + c), s = sin1(a), co = cos1(a);
        const float size = is[2] + is[3] * v + is[4] * (v < 0 ? -v : v), n1 = is[1] * v, n0 = sqrt1(1 - n1 * n1);      // how far from the axis, and in which direction
        const float mid = .35f + is[0] * v;
        const float r = mix1(col.r[j], size * pop * n0, g), y = mix1(BASE + col.h[j] + .1f, mid + size * (pop * n1), g) + 1.3f * sin1(PI * g);
        // the long side points away from the axis of the body, or the middle of the ball
        const float p[3] = { r * s, y, r * co };
        float n[3] = { p[0], y - mid, p[2] }, m[3];
        unit(n);
        for (int i = 0; i < 3; i++) n[i] *= g;
        n[1] += 1 - g;
        unit(n);
        m[0] = n[1] * .001f - n[2]; m[1] = -n[0] * .001f; m[2] = n[0];                  // across it and level
        unit(m);
        const float R[9] = { m[0], n[0], m[1] * n[2] - m[2] * n[1], m[1], n[1], m[2] * n[0] - m[0] * n[2], m[2], n[2], m[0] * n[1] - m[1] * n[0] };
        const float half[3] = { max1(.125f, broad * r * g * g * g * g) * there, (.10f + .55f * g * min1(1, size) * lin1(pop, .7f, 1.7f)) * there, .125f * there }, k = kind ? j & 1 : lin1((pop - 1.1f - .25f * own[OUT]) / own[WOBBLE], -.25f, .25f);
        for (int i = 0; i < 18; i++) rgb[i / 3][i % 3] = mix1(PINK[i % 3], GOLD[i % 3], k);
        stage_box(p, half, R, rgb, shine);
    }

    const float away = mix1(mix1(9.6f, 8.2f, smooth1(0, 3.5f, b)), 6.6f, up);
    const float pitch = mix1(mix1(1.02f, .74f, smooth1(0, 3, b)), .33f + is[5], up) + .12f * sin1(max1(c, 0) * 1.5f);
    const float to[3] = { 0, mix1(-1.5f, .1f, up), 0 };
    Cam cam = orbit(d, b, (Ride){ .75f, .12f, .22f, .18f }, yaw, pitch, away, to, 27, 0);
    Look k = stage_look();
    k.light[0] = -.6f * way; k.light[1] = .62f; k.light[2] = .35f; k.mid[1] = -1; k.reach = 7.5f;
    k.near = away - 4.2f; k.far = away + 6.5f; k.dark = .05f; k.gloss = .5f; k.halo = 4.5f; k.amb = .14f - .0864f * up;
    k.floor = BASE - .3f; k.roof = 7.5f; k.mirror = 0; k.trace = 0; k.see = 26; k.shine = .6f + (.5f - .25f * up) * hit(&d->both, b, 6); k.expo = 1.75f;
    for (int i = 0; i < 3; i++) k.line[i] = PINK[i] * .8f;
    stage_show(&cam, &k);
}

const Scene scene_whirl = { "whirl", BARS, 0, frame, stage_rows };
