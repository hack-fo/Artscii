// SceneWhirl.cs - the ground is a whirlpool of columns, and every kick sends a ring through it; from bar 4 on their tops leave them, wind up
// into the air and are a flower that opens and shuts.
//
// 750 columns in 15 rings, 420 tops: more than a thousand boxes on the stage of Stage.cs, set up anew for every picture.
using System.Runtime.CompilerServices;
using static Demo;
using static Stage;

[SkipLocalsInit]
static unsafe class SceneWhirl
{
    public const int BARS = 8;
    const int COLUMNS = 750, TOPS = 420;
    const float RISE = 4, BASE = -2;
    static float* col;                                          // three numbers each: how far out, on which side, how high just now

    public static void init()
    {
        float* at = col = (float*)mem(3 * COLUMNS * 4);
        for (int n = 8; n < 98; n += 6) for (int i = 0; i < n; i++, at += 3)        // 15 rings, 8 columns in the first, 6 more in every next one
        {
            at[0] = .15f + .10f * n; at[1] = (i + (n & 2) * .25f) / n * TAU;       // every second ring half a place further
        }
    }

    // p: middle (3 numbers), half sizes (3), turn (9), room for the colours of its sides. k: how far the colour is on the way from the first to the
    // second of t; behind those two: how bright the sides are, right left top foot front back.
    static void box(float* p, float k, float glow, float* t)
    {
        float* rgb = p + 15;
        for (int i = 0; i < 6; i++) for (int c = 0; c < 3; c++) *rgb++ = mix1(t[c], t[3 + c], k) * t[6 + i];
        stage_box(p, p + 3, p + 6, p + 15, glow);
    }

    public static void frame(Beat* q, int cols, int rows, float aspect)
    {
        Drums* d = stage_drums(q, BARS);
        float b = q->k * BARS, c = b - RISE, up = smooth1(0, 1, c);
        Pad pad; float* p = (float*)&pad, R = p + 6, m = p + 33, n = m + 3, at = col;
        float* t = Table<float>([.07f, .10f, .55f, 1.30f, .22f, .72f, .55f, .55f, 1.15f, .2f, .55f, .55f,       // the columns: to PINK
                                 1.30f, .22f, .72f, 1.25f, .80f, .16f, 1, 1, 1, 1, 1, 1,                        // their tops: PINK to GOLD
                                 0, 1, .001f]);
        stage_begin(cols, rows, aspect);

        // Three arms that go round, a push further with every snare; a ring runs out from the middle with every kick.
        // When the camera has come down the columns around it stay low: none may stand before the lens.
        float turn = TAU * (.22f * b + .10f * went(&d->snare, b, .18f)), grow = smooth1(0, .12f, b), loud = 1.15f + .7f * hit(&d->kick, b, 5.3f);
        for (; at < col + 3 * COLUMNS; at += 3)
        {
            float r = at[0], h = pow1(sin1((at[1] - turn) * 3 + r * 1.15f) * .55f + .55f, 1.6f) * loud;
            for (int i = d->kick.n; i-- > 0;)
            {
                float u = b - d->kick.at[i], x = (r - 13 * u) * (1 / .75f);
                if (u >= 1) break;
                h += exp1(-x * x - 2.2f * u) * 1.5f;
            }
            at[2] = h = h * grow * lin1(10.2f - 3.4f * up - r, 0, 2) + .04f;
            turn3(R, 0, 1, 0, at[1]);
            p[0] = r * R[2]; p[1] = h * .5f + BASE; p[2] = r * R[0];
            p[3] = min1(.235f, r * .29f); p[4] = h * .5f; p[5] = .235f;
            box(p, min1(1, h * (1 / 2.1f)), lin1(h, 1.2f, 2.2f) * .35f, t);
        }

        // From the middle outwards the tops leave. Each has its place on a ball; how far out it stands there runs round in waves: petals.
        at = col;
        for (int j = 0; c >= 0 && j < TOPS; j++, at += 3)
        {
            float g = smooth1(0, .55f, c - j * (.55f / TOPS)), v = 1 - 1f / TOPS - j * (2f / TOPS), there = min1(1, c * 20);
            float pop = 1 + .34f * sin1(j % 13 * (TAU / 13) + 2.2f * v - c * (TAU * .75f)) + .16f * hit(&d->kick, b, 7);
            float to = (j * 2.39996323f * (1 + .012f * sin1(c * 1.7f)) + 1.3f * c - at[1]) * (1 / TAU), a = at[1] + (to - floor1(to) + 1) * g * TAU;      // the way round, and once more
            float r = mix1(at[0], pop * sqrt1(1 - v * v) * 1.75f, g);
            p[0] = n[0] = r * sin1(a); p[2] = n[2] = r * cos1(a);
            p[1] = n[1] = mix1(at[2] + (BASE + .1f), .35f + pop * v * 1.75f, g) + 1.3f * sin1(PI * g);
            n[1] -= .35f;
            unit1(n);                                           // the long side points away from the middle of the flower
            for (int i = 0; i < 3; i++) n[i] *= g;
            n[1] += 1 - g;
            unit1(n); cross1(m, n, t + 24); unit1(m);           // across it and level
            cross1(m + 6, m, n);
            for (int i = 0; i < 9; i++) R[i] = m[i % 3 * 3 + i / 3];
            p[3] = p[5] = .125f * there; p[4] = (.10f + g * lin1(pop, .7f, 1.7f) * .55f) * there;
            box(p, lin1(pop, .85f, 1.35f), .33f + .13f * hit(&d->kick, b, 5), t + 12);
        }

        float away = 9.6f - 1.4f * smooth1(0, 3.5f, b) - 1.6f * up;
        p[0] = p[2] = 0; p[1] = mix1(-1.5f, .1f, up);
        Cam cam = orbit(d, b, *(Ride*)Table<float>([.75f, .12f, .22f, .18f]), .2f + .36f * b,
            1.02f - .28f * smooth1(0, 3, b) - .41f * up + .12f * sin1(max1(0, c) * 1.5f), away, p, 27, 0);
        for (int i = 0; i < 45; i++) p[i] = Table<float>([
            -.6f, .62f, .35f, 0, -1, 0, 7.5f,
            1.05f, 0, 0, .5f, 26, .10f, .14f, .34f,
            0, 0, .05f, 4.5f, 0, 0, .12f,
            .012f, .008f, .050f, .012f, .007f, .044f,
            BASE - .3f, 7.5f, 11, 1, .018f, 1.04f, .176f, .576f, 0, 0, 26,
            0, 0, 0, 0, 1.75f, 1])[i];
        Look* l = (Look*)p;
        l->near = away - 4.2f; l->far = away + 6.5f; l->amb = .14f - .0864f * up; l->shine = .6f + (.5f - .25f * up) * hit(&d->both, b, 6);
        stage_show(&cam, l);
    }
}
