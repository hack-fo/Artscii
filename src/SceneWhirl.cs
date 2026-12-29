// SceneWhirl.cs - the ground is a whirlpool of columns, and every kick sends a ring through it; from bar 4 on their tops leave them, wind up
// into the air and are a flower that opens and shuts.
//
// 750 columns in 15 rings, 420 tops: more than a thousand boxes on the stage of Stage.cs, set up anew for every picture.
//
// So it is in the own track. In a song the rings may have 3 to 6 corners, the whirlpool three to six arms, and the tops wind up to one
// of four bodies: the flower with 13, 18 or 23 petals, or one of strands in two colours that sway round it. See frame().
// All of them are full in the middle, and the ground always has arms: a dark hole with a ring round it looks like an eye.
using System.Runtime.CompilerServices;
using static Demo;
using static Stage;
using static SceneKnot;

[SkipLocalsInit]
static unsafe class SceneWhirl
{
    public const int BARS = 8;
    const int COLUMNS = 750, TOPS = 420;
    const float BASE = -2;
    const int THICK = 0, DEEP = 3, CORNERS = 4, SHARP = 5, SLOPE = 6, ARMS = 7, WIND = 8, WAY = 9, OUT = 10, RISE = 11, BODY = 12, STRANDS = 13, PETALS = 14, WRAP = 15, WOBBLE = 16, ALL = 17;

    // p: middle (3 numbers), half sizes (3), turn (9), room for the colours of its sides. k: how far the colour is on the way from a to b;
    // sides: how bright they are, in 20ths, right left top foot front back.
    [MethodImpl(INLINE)] static void box(float* p, float* a, float* b, float k, float glow, byte* sides)
    {
        float* rgb = p + 15;
        for (int i = 0; i < 6; i++) for (int c = 0; c < 3; c++) *rgb++ = mix1(a[c], b[c], k) * sides[i] * .05f;
        stage_box(p, p + 3, p + 6, p + 15, glow);
    }

    public static void frame(Beat* q, int cols, int rows, float aspect)
    {
        Pad numbers; float* own = (float*)&numbers, @is = own + ALL, low = @is + 7;
        // What is different in every song: from, to, and as in the own track, in 16ths. First its bass and how wide it is, then luck of the song, from ARMS on of the act
        wishes(own, Table<sbyte>([
            12, 18, 16,  0, 0, 0,  0, 0, 0,                     // columns and strands
            12, 21, 16,                                         // how far the body opens and shuts
            16, 112, 0,                                         // the rings of columns have so many corners; less than 3: they are round
            12, 28, 16,                                         // how narrow the crests of the waves are
            -12, 12, 0,                                         // the ground is higher outside, or inside
            48, 111, 48,                                        // arms of the whirlpool
            9, 24, 16,                                          // how tightly they wind
            -16, 16, 16,                                        // which way round
            6, 11, 0,                                           // how fast the waves run outwards
            32, 79, 64,                                         // the bar in which the tops leave, at its first beat
            -8, 63, 0,                                          // body, the first more often
            64, 127, 80,                                        // half of its strands
            32, 79, 32,                                         // how the tops of the flower are laid, which makes its petals: 13, 18 or 23
            16, 44, 16,                                         // waves from one end to the other
            2, 6, 16]),                                         // how much they wind and unwind, and how softly one colour of the flower goes over into the other
            ALL, 1 / 16f, CORNERS, OWN_LUCK + 32 - CORNERS, ARMS, OWN_ACT + 32 - ARMS);
        Drums* d = stage_drums(q, BARS);
        float b = q->k * BARS, way = own[WAY] < 0 ? -1 : 1, c = b - floor1(own[RISE]), up = smooth1(0, 1, c);
        Hall places; float* col = (float*)&places, at = col;    // of the columns that will leave their tops: how far out, on which side, how high just now
        Pad pad; float* p = (float*)&pad, R = p + 6, m = p + 33, n = m + 3;
        for (int i = 0; i < 3; i++) { float x = .3f * PINK[i] * PINK[i]; low[i] = vary(OWN_LUCK + 32, x, x, Table<float>([.07f, .10f, .55f])[i]); }       // the same colour, dark and full
        stage_begin(cols, rows, aspect);

        // The arms go round, a push further with every snare; a ring runs out from the middle with every kick.
        // When the camera has come down the columns around it stay low: none may stand before the lens.
        float turn = TAU * (.22f * b + .10f * went(&d->snare, b, .18f)), grow = smooth1(0, .12f, b) * (1 - .6f * own[OUT] * up), loud = 1.15f + .7f * hit(&d->kick, b, 5.3f), side = TAU / floor1(own[CORNERS]);
        for (int k = 8; k < 98; k += 6) for (int i = 0; i < k; i++)     // 15 rings, 8 columns in the first, 6 more in every next one
            {
                float out_ = .15f + .10f * k, r = out_, a = (i + (k & 2) * .25f) / k * TAU, w = .235f * own[THICK];       // every second ring half a place further
                if (own[CORNERS] >= 3) r *= .85f / cos1(a - (floor1(a / side) + .5f) * side);        // from the round ring out to the side of a triangle, a square ..
                float h = pow1(sin1(floor1(own[ARMS]) * way * (a - turn * way) + 1.15f * own[WIND] * (out_ - turn * own[OUT])) * .55f + .55f, 1.6f * own[SHARP]) * loud * (1 + own[SLOPE] * (1 - up) * (r * .2f - 1));
                for (int j = d->kick.n; j-- > 0;)
                {
                    float u = b - d->kick.at[j], x = (r - 13 * u) * (1 / .75f);
                    if (u >= 1) break;
                    h += exp1(-x * x - 2.2f * u) * 1.5f;
                }
                h = h * grow * lin1(10.2f - 3.4f * up - r, 0, 2) + .04f;
                if (at < col + 3 * TOPS) { at[0] = r; at[1] = a; at[2] = h; at += 3; }
                turn3(R, 0, 1, 0, a);
                p[0] = r * R[2]; p[1] = h * .5f + BASE; p[2] = r * R[0];
                p[3] = min1(w, r * .29f); p[4] = h * .5f; p[5] = w;
                box(p, low, PINK, min1(1, h * (1 / 2.1f)), lin1(h, 1.2f, 2.2f) * .35f, Table<byte>([11, 11, 23, 4, 11, 11]));
            }

        // From the middle outwards the tops leave. Each has its place on the body: in the flower they are laid out like the seeds of a sunflower,
        // in a strand one below the other, and so broad that nothing is open between the strands, only far out a little. How far out a top stands
        // there runs round in waves: petals.
        int kind = whole(own[BODY]), laid = whole(own[PETALS]), petals = kind != 0 ? 2 * whole(own[STRANDS]) : 5 * laid + 3;
        float step = TAU / (kind != 0 ? petals : laid + .6180342f), broad = kind != 0 ? 3.3f / petals : 0;
        // How far a body reaches up and down; 16: a ball; how thick it is, how much thicker where it begins, and at both ends; how much higher the
        // camera stands; how far it opens and shuts. In 16ths.
        sbyte* body = Table<sbyte>([
            0, 16, 28, 0, 0, 0, 16,                             // flower
            0, 16, 32, 0, 0, 2, 3,                              // ball
            27, 0, 34, 0, -34, 2, 3,                            // two cones
            9, 0, 18, -18, 0, 11, 6]) + kind * 7;               // galaxy
        for (int i = 0; i < 7; i++) @is[i] = body[i] * (1 / 16f);
        if (aspect < 1) @is[0] *= 1.3f;                         // taller where the picture is
        at = col;
        for (int j = 0; c >= 0 && j < TOPS; j++, at += 3)
        {
            float g = smooth1(0, .55f, c - j * (.55f / TOPS)), v = 1 - 1f / TOPS - j * (2f / TOPS), there = min1(1, c * 20);
            float pop = 1 + .34f * @is[6] * own[DEEP] * sin1(j % petals * TAU / petals + 2.2f * own[WRAP] * v - c * (TAU * .75f)) + .16f * hit(&d->kick, b, 7);
            float to = (way * (j * step * (1 + own[WOBBLE] * .012f * sin1(c * 1.7f)) + 1.3f * c) - at[1]) * (1 / TAU);
            // The way round, and once more. The strands sway; the more there are the less, or the tops of one would not touch any more.
            float a = at[1] + (to - floor1(to) + 1) * g * TAU + 27 * broad * broad * g / own[WRAP] * sin1(own[WRAP] * v + c);
            float size = @is[2] + @is[3] * v + @is[4] * max1(v, -v), n1 = @is[1] * v, mid = .35f + @is[0] * v;       // how far from the axis, and in which direction
            float r = mix1(at[0], pop * sqrt1(1 - n1 * n1) * size, g);
            p[0] = n[0] = r * sin1(a); p[2] = n[2] = r * cos1(a);
            p[1] = n[1] = mix1(at[2] + (BASE + .1f), mid + pop * n1 * size, g) + 1.3f * sin1(PI * g);
            n[1] -= mid;
            unit1(n);                                           // the long side points away from the axis of the body, or the middle of the ball
            for (int i = 0; i < 3; i++) n[i] *= g;
            n[1] += 1 - g;
            unit1(n); cross1(m, n, Table<float>([0, 1, .001f])); unit1(m);           // across it and level
            cross1(m + 6, m, n);
            for (int i = 0; i < 9; i++) R[i] = m[i % 3 * 3 + i / 3];
            p[3] = max1(.125f, broad * r * g * g * g * g) * there; p[5] = .125f * there; p[4] = (.10f + g * min1(1, size) * lin1(pop, .7f, 1.7f) * .55f) * there;
            box(p, PINK, GOLD, kind != 0 ? j & 1 : lin1((pop - 1.1f - .25f * own[OUT]) / own[WOBBLE], -.25f, .25f), .33f + .13f * hit(&d->kick, b, 5), Table<byte>([20, 20, 20, 20, 20, 20]));
        }

        float away = 9.6f - 1.4f * smooth1(0, 3.5f, b);
        away = mix1(away, 6.6f, up);
        p[0] = p[2] = 0; p[1] = mix1(-1.5f, .1f, up);
        Cam cam = orbit(d, b, *(Ride*)Table<float>([.75f, .12f, .22f, .18f]), way * (.2f + .36f * b),
            mix1(1.02f - .28f * smooth1(0, 3, b), .33f + @is[5], up) + .12f * sin1(max1(0, c) * 1.5f), away, p, 27, 0);
        Look l = look(Table<short>([LIGHT + 1, 620, LIGHT + 2, 350, MID + 1, -1000, REACH, 7500, DARK, 50, GLOSS, 500, HALO, 4500, TRACE, 0, FLOOR, -2300, ROOF, 7500, MIRROR, 0, SEE, 26000, EXPO, 1750, -1]));
        l.light[0] = -.6f * way; l.near = away - 4.2f; l.far = away + 6.5f; l.amb = .14f - .0864f * up; l.shine = .6f + (.5f - .25f * up) * hit(&d->both, b, 6);
        for (int i = 0; i < 3; i++) l.line[i] = PINK[i] * .8f;
        stage_show(&cam, &l);
    }
}
