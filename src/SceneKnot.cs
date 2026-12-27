// SceneKnot.cs - a knot, all the way round and all the way in. scene_knot.c of the C version.
//
//   knot     4 bars   it is there with the drop, as thick as an arm, and twisted like a rope that never stops turning; lumps
//                     run through it with every kick, and at the end it swallows the camera
//   tunnel   4 bars   inside it: the walls turn, every snare turns them the other way, a ring of light runs ahead with every
//                     drum, and 27 cubes fly in front in a whirl
using System.Runtime.CompilerServices;
using static Demo;

[SkipLocalsInit]
static unsafe class SceneKnot
{
    public const int BARS = 4;
    const int PARTS = 440, SLICES = 130;                            // pieces the rope is made of, pieces of the tunnel

    const int END = 18;
    struct State { public fixed float two[2 * END + 6]; }           // both ends of the newest piece of the tube, first the one before: middle, four corners and the first one again
    static State state;

    // The usual look with other numbers: which one, how much in thousandths.
    public static Look look(short* t)
    {
        Look l = stage_look();
        for (; *t >= 0; t += 2) ((float*)&l)[t[0]] = t[1] * .001f;
        return l;
    }

    // The next piece of a tube with four sides, from where the last one ended to c, which stands in its middle and looks along it.
    // turn: how far the tube is turned there, thick: from the middle to a corner, below 0: seen from inside.
    static void piece(Cam* c, float turn, float thick, float dim, float glow)
    {
        float* s = (float*)at(ref state), here = s + END + 3, n = s + 2 * END;
        for (int j = 0; j < 5; j++, here += 3)
        {
            float a = turn + (j + .5f) * (PI / 2), x = cos1(a) * thick, y = sin1(a) * thick;
            for (nint k = 0; k < 3; k++)
            {
                float m = c->p[k], q = m + c->r[k] * x - c->u[k] * y;
                (s + END)[k] = m; here[k] = q;
                n[k] = (q + (here - 3)[k] + (here - END)[k] + (here - END - 3)[k] - 2 * (s[k] + m)) * thick;
                (n + 3)[k] = max1(.02f, ((j & 1) != 0 ? GOLD : VIOLET)[k] * dim);
            }
            if (j > 0) stage_face(here - END - 3, here - 3, here, here - END, n, n + 3, glow);
        }
        for (nint i = 0; i < END; i++) s[i] = (s + END)[i];
    }

    // What runs along with the strokes: hills that began at 0 and at .5 with every one of them and meet. All round is 1.
    static float hills(Strokes* s, float b, float last, float x, float speed, float steep, float fade)
    {
        float sum = 0;
        last = min1(last, b + .01f);                                // not those before the scene
        for (int i = s->n; i-- > 0;)
        {
            float t = b - s->at[i], at = speed * t;
            if (t > last) break;
            if (t < 0) continue;
            for (int k = 0; k < 2; k++, at = .5f - at)
            {
                float y = x - at;
                y = (y - floor1(y + .5f)) * steep;
                sum += s->how[i] * exp1(t * fade - y * y);
            }
        }
        return sum;
    }

    public static void knot(Beat* q, int cols, int rows, float aspect)
    {
        float b = q->k * BARS;
        Drums* d = stage_drums(q, BARS);
        float phase = TAU * (.42f * b + .16f * went(&d->snare, b, .16f)), size = max1(.02f, over1(b / .13f, 1.6f));
        float thick = .437f * (1 + .10f * hit(&d->kick, b, 5.3f)) * size;
        Pad pad; float* p = (float*)&pad, t = p + 3;
        Cam c;
        for (int i = 0; i <= PARTS; i++)
        {
            if (i == 1) stage_begin(cols, rows, aspect);            // the first piece only says where the second one begins
            float x = i * (1f / PARTS), u = x * (3 * TAU), v = x * (2 * TAU) + .55f * b;
            float c2 = cos1(v), s2 = sin1(v), c3 = cos1(u) * size, r = 1.36f * size + .64f * c3;
            p[0] = r * c2; p[1] = r * s2; p[2] = sin1(u) * size * -.64f;
            t[0] = 3 * p[2] * c2 - 2 * p[1]; t[1] = 3 * p[2] * s2 + 2 * p[0]; t[2] = -1.92f * c3;
            c = seat(p, t, Table<float>([0, 0, 1]), 0);
            float w = hills(&d->kick, b, 1.2f, x, .52f, 1 / .035f, -1.6f);      // the lumps: from every kick one runs each way
            piece(&c, u + phase, thick * (1 + .55f * min1(w, 1.4f)), ((i - 1) / 5 & 1) != 0 ? .62f : 1, .75f * min1(w, 1));
        }

        float go = lin1(b, BARS - .22f, BARS);
        p[0] = p[2] = 0; p[1] = 1.25f * go;
        c = orbit(d, b, *(Ride*)Table<float>([.95f, .15f, .28f, .18f]), -.5f + .34f * b, .28f + .22f * sin1(b * 1.1f), mix1(7, 1.9f, go * go), p, 24 + 14 * go, .12f * sin1(b * 2.1f) + .8f * go * go);
        Look l = look(Table<short>([REACH, 3200, NEAR, 5000, FAR, 9200, FLOOR, -2750, ROOF, 5200, DARK, 70, GLOSS, 800, NEAREST, 50, HEAD, 180,
            LINE, 450, LINE + 1, 234, LINE + 2, 1215, -1]));        // VIOLET * .9
        l.shine = .5f + .9f * hit(&d->both, b, 8);
        stage_show(&c, &l);
    }
    // places in Look
    public const int REACH = 6, POWER = 7, AMB = 8, HEAD = 9, GLOSS = 10, RIM = 12, NEAR = 15, FAR = 16, DARK = 17, HALO = 18, TRACE = 19, OPEN = 20, NEAREST = 21, SKY = 22, FLOOR = 28, ROOF = 29, LINE = 33, RAYS = 44;

    // ---------------------------------------------------------------- inside it
    // Where the cubes fly and how they tumble: an axis, and five numbers 0..1.
    static sbyte* loose { [MethodImpl(INLINE)] get => Table<sbyte>([
        25, -26, 127, 100, 53, 93, 90, 118,
        25, -127, 86, 93, 118, 123, 2, 110,
        127, 92, -69, 122, 19, 124, 113, 104,
        -127, -63, 4, 30, 102, 117, 34, 68,
        -127, -12, -68, 118, 5, 93, 78, 4,
        -127, -94, -55, 2, 96, 65, 118, 8,
        50, 127, -16, 8, 44, 55, 123, 71,
        127, -62, 33, 31, 113, 29, 16, 37,
        127, 13, -105, 70, 103, 71, 37, 52,
        -127, -63, 30, 80, 122, 47, 70, 75,
        -127, -26, -20, 18, 52, 116, 5, 104,
        127, 50, 83, 105, 1, 46, 10, 83,
        -106, -21, 127, 89, 120, 16, 110, 8,
        125, -106, 127, 55, 62, 124, 99, 39,
        127, 74, 25, 110, 112, 65, 44, 126,
        -20, 94, 127, 23, 112, 103, 85, 122,
        127, 93, 25, 95, 109, 31, 18, 85,
        -127, 0, 69, 21, 50, 116, 71, 73,
        -127, 39, 42, 67, 66, 11, 125, 73,
        75, -127, -71, 98, 124, 75, 41, 24,
        -32, -85, 127, 25, 73, 76, 122, 9,
        -127, 84, -66, 95, 23, 49, 8, 92,
        127, 106, 51, 50, 111, 60, 116, 97,
        -127, 3, 39, 16, 9, 9, 110, 81,
        70, -43, 127, 21, 86, 40, 90, 58,
        -127, -64, 90, 100, 12, 74, 25, 103,
        3, 127, 12, 126, 23, 122, 102, 61]); }

    static void line_at(float* p, float z)                          // the middle of the tunnel
    {
        p[0] = 1.5f * sin1(z * .21f) + .5f * sin1(z * .47f);
        p[1] = .9f * sin1(z * .17f + 1) + .4f * cos1(z * .39f);
        p[2] = z;
    }
    // There, and looking from `back` before it to `ahead` after it.
    [MethodImpl(ONCE)] static Cam in_line(float z, float back, float ahead, float* up, float fov)
    {
        Pad pad; float* p = (float*)&pad;
        line_at(p, z); line_at(p + 3, z + ahead); line_at(p + 6, z - back);
        for (int k = 3; k < 6; k++) p[k] -= p[k + 3];
        return seat(p, p + 3, up, fov);
    }

    public static void tunnel(Beat* q, int cols, int rows, float aspect)
    {
        const float dz = .15f;
        float b = q->k * BARS;
        Drums* d = stage_drums(q, BARS);
        Pad pad; float* p = (float*)&pad, R = p + 3, rnd = R + 9;
        sbyte* some = loose;
        float side = side_of(d, b, .20f), turned = went(&d->snare, b, .2f);
        float z0 = 7.5f * b + 1.7f * went(&d->kick, b, .16f), wide = -1.55f * (1 + .07f * hit(&d->kick, b, 5.3f));
        int j = whole(floor1((z0 - 1.2f) / dz));
        Cam c;
        for (int i = 0; i < SLICES; i++, j++)
        {
            if (i == 1) stage_begin(cols, rows, aspect);
            float z = j * dz, ahead = z - z0;
            c = in_line(z, dz, dz, Table<float>([0, 1, 0]), 0);
            // rings of light, counted in 100ths of the way, so that the second hill lies outside
            float light = hills(&d->both, b, .9f, (ahead - dz - 2.4f) / 100, .15f, 100 / .34f, -1.3f);
            uint rib = (uint)(j + 9) % 10;                          // a black one every five pieces, and between them light and dark in turns
            piece(&c, ahead * .20f * side + .9f * b + .5f * turned, wide, rib % 5 == 0 ? 0 : rib > 5 ? .62f * .50f : .62f * .92f, 1.25f * min1(light, 1.2f));
        }

        float kick = hit(&d->kick, b, 8), glow = .22f + .35f * hit(&d->both, b, 8);
        for (int i = 0; i < 27; i++)
        {
            for (nint k = 0; k < 8; k++) rnd[k] = *some++ * (1 / 127f);
            float r = .34f + .62f * rnd[3], f = i * 2.39996f + b * 4.2f + 1.1f * turned;
            line_at(p, z0 + 2 + 2.9f * rnd[4] + .35f * sin1(b * 2 + TAU * rnd[5] + 4.053f) - .55f * kick);
            p[0] += r * cos1(f); p[1] += r * sin1(f);
            turn3(R, rnd[0], rnd[1], rnd[2], b * (3 + 4 * rnd[6]) + TAU * rnd[7]);
            // the sides that show while the 27 are one cube
            int outer = 0;
            for (int k = 0, n = i; k < 3; k++, n /= 3) outer = outer << 2 | (0x12 >> n % 3 * 2 & 3);
            stage_cube(p, .215f, R, outer, .9f, glow);
        }

        float tilt = .35f * sin1(b * 1.9f + 3.536f);
        p[0] = sin1(tilt); p[1] = cos1(tilt); p[2] = 0;
        c = in_line(z0, 0, 2.6f, p, 45 * (1 - .11f * hit(&d->kick, b, 10)));
        Look l = look(Table<short>([POWER, 0, AMB, 90, HEAD, 1350, NEAR, 1200, FAR, 17000, DARK, 0, HALO, 2200, OPEN, 1000, GLOSS, 0, NEAREST, 30,
            RIM, 0, RIM + 1, 0, RIM + 2, 0, SKY, 0, SKY + 1, 0, SKY + 2, 0, SKY + 3, 0, SKY + 4, 0, SKY + 5, 0, -1]));
        if (b > BARS - .06f && q->all < .1f) l.expo = 0;            // a blink of black, if the music is silent, too
        stage_show(&c, &l);
    }
}
