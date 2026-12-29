// SceneKnot.cs - a knot, all the way round and all the way in. scene_knot.c of the C version.
//
//   knot     4 bars   it is there with the drop, as thick as an arm, and twisted like a rope that never stops turning; lumps
//                     run through it with every kick, and at the end it swallows the camera
//   tunnel   4 bars   inside it: the walls turn, every snare turns them the other way, a ring of light runs ahead with every
//                     drum, and 27 cubes fly in front in a whirl
//
// A song of your own gets a rope of its own: one of 12 knots, 3 to 6 corners, pearls or notches, its twist and two of the colours;
// the tunnel is the inside of that rope, and the cubes fly in a whirl or as one whole cube.
using System.Runtime.CompilerServices;
using static Demo;

[SkipLocalsInit]
static unsafe class SceneKnot
{
    public const int BARS = 4;
    const int PARTS = 440, SLICES = 130;                            // pieces the rope is made of, pieces of the tunnel

    // ---------------------------------------------------------------- what the rope of this song is like
    // What is added to the numbers of the own track, from .. to, in fiftieths. Up to BENDS it is heard in the song, up to SKEW it is luck
    // of the song, for the tunnel is made like the rope; the rest is luck of the act. SPEED: more than 3, and the stripes of the tunnel flash.
    const int FAT = 0, GLOW = 1, SPEED = 2, LENS = 3, BENDS = 4, MINE = 5, CORNERS = OWN_LUCK, WAIST = 9, CUT = 10, TWIST = 11, PAIR = 12, FLIGHT = 13, SKEW = 14,
        KIND = 15, AXIS_X = 16, AXIS_Y = 17, TURN = 18, SPIN = 19, OWNS = 20;       // MINE: 1, in the own track 0
    const int END = 24;
    struct State
    {
        public int @is, corners;
        public float thick, skew;
        public float* paint;                                        // its two colours: the first and the third from here
        public fixed float own[OWNS], way[9 * (PARTS + 1)];         // the line of the rope: place, and two directions across it, just what seat() works out
        public fixed float two[2 * END + 9];                        // both ends of the newest piece of a tube, first the one before: middle, corners and the first one again
    }
    static State state;
    static State* S => at(ref state);

    static void rope_made()
    {
        State* s = S;
        float* own = s->own, to = s->way;
        if (s->@is == made) return;
        s->@is = made;
        wishes(own, Table<sbyte>([
            -2, 5, 0,  10, 14, 0,  -12, 3, 0,  0, 32, 0,  -35, 40, 0,  50, 50, 0,  0, 0, 0,  0, 0, 0,
            -99, 127, 0,  -5, 10, 0,  70, 127, 0,  -120, 45, 0,  15, 99, 0,  -90, 127, 0,  -11, 11, 0,
            0, 119, 0,  -6, 6, 0,  -6, 6, 0,  0, 127, 0,  -9, 27, 0]), OWNS, .02f, KIND, 0, 0, OWN_ACT - KIND);
        // the line: how often it goes round the axis, how often round the tube; how thick, in 64ths
        byte* kind = Table<byte>([2, 3, 64,  3, 4, 51,  4, 5, 39,  1, 0, 112,  5, 3, 42,  4, 1, 49,  3, 2, 63,  5, 2, 47,  4, 3, 49,  2, 1, 69,  3, 1, 59,  5, 4, 38]) + whole(own[KIND] * 5) * 3;
        int P = kind[0], Q = kind[1];
        s->paint = tint + 3 - 3 * whole(own[PAIR]);
        s->corners = 4 + whole(own[CORNERS]); s->skew = s->corners > 3 ? own[SKEW] : 0;
        s->thick = kind[2] * (1 / 64f) * (.437f + own[FAT]);
        Pad pad; float* p = (float*)&pad, t = p + 3;
        for (int i = 0; i <= PARTS; i++)
        {
            float u = i * (TAU / PARTS), c2 = cos1(P * u), s2 = sin1(P * u), c3 = cos1(Q * u), s3 = sin1(Q * u) * .64f, r = 1.36f + .64f * c3;
            p[0] = r * c2; p[1] = r * s2; p[2] = -s3;
            t[0] = -P * p[1] - Q * s3 * c2; t[1] = P * p[0] - Q * s3 * s2; t[2] = Q * -.64f * c3;
            Cam c = seat(p, t, Table<float>([0, 0, 1]), 0);
            for (int k = 0; k < 9; k++) *to++ = c.p[k];             // all three, they lie side by side
        }
    }

    static float bulge(int j)                                       // how wide it is there: pearls, or notches
    {
        float* own = S->own;
        float x = j % 20 * .1f - 1;
        return min1(1, max1(1 + own[WAIST], own[CUT] * (1 - x * x)));
    }

    // The usual look with other numbers: which one, how much in thousandths.
    public static Look look(short* t)
    {
        Look l = stage_look();
        for (; *t >= 0; t += 2) ((float*)&l)[t[0]] = t[1] * .001f;
        return l;
    }

    // One more point of a line, and the sides from the last one to it. at: the point, and two directions across. turn: how far the rope is turned there,
    // wide: from its middle to a corner, j: number of the piece, way: 1 to look outwards, -1 inwards; dim 0: a rib of black; deep: how much of the
    // colour is that of a wall.
    static void slice(float* at, float turn, float wide, int j, float way, float dim, float deep, float glow)
    {
        State* t = S;
        float* s = t->two, here = s + END + 3, n = s + 2 * END;
        float slope = (bulge(j) - bulge(j + 1)) * 80;
        int corners = t->corners;
        wide *= bulge(j + 1);
        for (int c = 0; c <= corners; c++, here += 3)
        {
            int e = c % corners;
            float a = turn + (e + .5f) * (TAU / corners) + ((e & 1) != 0 ? t->skew : -t->skew), x = cos1(a) * wide, y = sin1(a) * wide;
            float* hue = t->paint + (((t->own[WAIST] < 0 && way < 0 ? j / 20 : c - 1 + corners) & 1) != 0 ? 6 : 0), wall = n + 6;       // rings of colour are for the inside: on a knot they were patches
            // On a wall all colours are equally bright, and not very, or it would flash as it goes by. Gold and fire would be brown then, and green dull:
            // they become pink, red and blue
            wall[0] = hue[0]; wall[1] = .4f * min1(hue[1], hue[2]); wall[2] = 1.5f * max1(hue[1], hue[2]);
            for (nint k = 0; k < 3; k++)
            {
                float m = at[k], q = m + at[3 + k] * x - at[6 + k] * y;
                (s + END)[k] = m; here[k] = q;
                n[k] = (q + (here - 3)[k] + (here - END)[k] + (here - END - 3)[k] - 2 * (s[k] + m) + (m - s[k]) * slope) * way;
                (n + 3)[k] = dim > 0 ? mix1(hue[k], wall[k], deep) * dim : .02f;
            }
            if (c > 0) stage_face(here - END - 3, here - 3, here, here - END, n, n + 3, glow);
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
        rope_made();
        State* s = S;
        float* own = s->own, way = s->way;
        float b = q->k * BARS;
        Drums* d = stage_drums(q, BARS);
        float phase = TAU * ((.42f + own[SPEED]) * b + .16f * went(&d->snare, b, .16f)), size = max1(.02f, over1(b / .13f, 1.6f)) * ((2.437f + .35f * own[MINE]) / (2 + s->thick));
        float thick = s->thick * (1 + .10f * hit(&d->kick, b, 5.3f)) * size;
        Pad pad; float* p = (float*)&pad, turn = p + 9;
        turn3(turn, own[AXIS_X], own[AXIS_Y], 1, (.55f + own[SPIN]) * b + own[TURN]);
        for (int i = 0; i <= PARTS; i++)
        {
            if (i == 1) stage_begin(cols, rows, aspect);            // the first piece only says where the second one begins
            float x = i * (1f / PARTS), w = hills(&d->kick, b, 1.2f, x, .52f, 1 / .035f, -1.6f);        // the lumps: from every kick one runs each way
            for (int k = 0; k < 9; k += 3, way += 3) mul3v(p + k, turn, way);
            for (int k = 0; k < 3; k++) p[k] *= size;
            slice(p, (3 + whole(own[TWIST] * 3)) * x * TAU + phase, thick * (1 + .55f * min1(w, 1.4f)), i + 19, 1, ((i + 4) / 5 & 1) != 0 ? 1 : .62f, 0, .75f * min1(w, 1));
        }

        float go = lin1(b, BARS - .22f, BARS);
        p[0] = p[2] = 0; p[1] = 1.25f * go;
        Cam c = orbit(d, b, *(Ride*)Table<float>([.95f, .15f, .28f, .18f]), (.34f * b - .5f) * (1 - own[MINE]), .28f - .16f * own[MINE] + .22f * sin1(b * 1.1f), mix1(7 - 3 * own[LENS], 1.9f, go * go), p, 24 + 14 * go + 12 * own[LENS], .12f * sin1(b * 2.1f) + .8f * go * go);
        Look l = look(Table<short>([REACH, 3200, NEAR, 5000, FAR, 9200, FLOOR, -2750, ROOF, 5200, DARK, 70, GLOSS, 800, NEAREST, 50, HEAD, 180, -1]));
        for (int i = 0; i < 3; i++) l.line[i] = s->paint[6 + i] * .9f;
        l.shine = .5f + .9f * hit(&d->both, b, 8);
        stage_show(&c, &l);
    }
    // places in Look
    public const int LIGHT = 0, MID = 3, REACH = 6, POWER = 7, AMB = 8, HEAD = 9, GLOSS = 10, RIM = 12, NEAR = 15, FAR = 16, DARK = 17, HALO = 18, TRACE = 19, OPEN = 20, NEAREST = 21, SKY = 22, FLOOR = 28, ROOF = 29, MIRROR = 37, SEE = 38, EXPO = 45, RAYS = 46;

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
        float bends = 1 + S->own[BENDS];
        p[0] = (1.5f * sin1(z * .21f) + .5f * sin1(z * .47f)) * bends;
        p[1] = (.9f * sin1(z * .17f + 1) + .4f * cos1(z * .39f)) * bends;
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
        rope_made();
        State* s = S;
        float* own = s->own;
        float b = q->k * BARS;
        Drums* d = stage_drums(q, BARS);
        Pad pad; float* p = (float*)&pad, R = p + 3, rnd = R + 9;
        float side = side_of(d, b, .20f), turned = went(&d->snare, b, .2f);
        float z0 = (7.5f + 10 * own[SPEED]) * b + 1.7f * went(&d->kick, b, .16f), wide = (s->corners < 4 ? 2.1f : 1.55f) * (1 + .07f * hit(&d->kick, b, 5.3f));
        int j = whole(floor1((z0 - 1.2f) / dz));
        Cam c;
        for (int i = 0; i < SLICES; i++, j++)
        {
            if (i == 1) stage_begin(cols, rows, aspect);
            float z = j * dz, ahead = z - z0, a = ahead - dz;
            c = in_line(z, dz, dz, Table<float>([0, 1, 0]), 0);
            // rings of light, counted in 100ths of the way, so that the second hill lies outside
            float light = min1(hills(&d->both, b, .9f, (a - 2.4f) / 100, .15f, 100 / .34f, -1.3f), 1.2f);
            uint rib = (uint)(j + 9) % 10;                          // a black one every five pieces, and between them light and dark in turns
            // In a song the walls have light of their own, down to the end, and a ring of light brings out the full colour
            slice(c.p, ahead * (.20f + .15f * own[TWIST]) * side + .9f * b + .5f * turned, wide, 2 * j - 2, -1, rib % 5 == 0 ? 0 : .62f * (rib > 5 ? .50f + .20f * own[MINE] : .92f),
                own[MINE] * max1(0, 1 - light), (1.25f - 1.5f * own[GLOW]) * light + own[GLOW] * (1 + .4f * a));
        }

        float kick = hit(&d->kick, b, 8), glow = .22f + .35f * hit(&d->both, b, 8);
        bool one = own[FLIGHT] > 0;                                 // not a whirl but the whole cube of the song, which breathes
        for (int i = 0; i < (one ? 64 : 27); i++)
        {
            sbyte* some = loose + 8 * (one ? 0 : i);
            for (nint k = 0; k < 8; k++) rnd[k] = *some++ * (1 / 127f);
            if (one) { rnd[3] = -.548f; rnd[4] = .19f * kick; }     // in the middle, and it does not rush at the camera
            float r = .34f + .62f * rnd[3], f = i * (2.39996f - own[TURN]) + b * 4.2f + 1.1f * turned;
            turn3(R, rnd[0], rnd[1], rnd[2], b * (3 + 4 * rnd[6]) + TAU * rnd[7]);
            if (one) for (int k = 0; k < 3; k++)                    // it turns about the corner that points at the camera: three sides are always seen
            {
                float w = b * 1.7f + .8f * turned + k * (TAU / 3);
                R[k] = .8165f * cos1(w); R[3 + k] = .8165f * sin1(w); R[6 + k] = .5774f;
            }
            line_at(p, z0 + 2 + 2.9f * rnd[4] + .35f * sin1(b * 2 + TAU * rnd[5] + 4.053f) - .55f * kick);
            p[0] += r * cos1(f); p[1] += r * sin1(f);
            SceneCube.cube_piece(i, p, R, .43f, one ? -.03f - .08f * kick : .43f, one ? 0 : .9f, glow + own[GLOW]);
        }

        float tilt = .35f * sin1(b * 1.9f + 3.536f);
        p[0] = sin1(tilt); p[1] = cos1(tilt); p[2] = 0;
        c = in_line(z0, 0, 2.6f, p, 45 * (1 - .11f * hit(&d->kick, b, 10)));
        Look l = look(Table<short>([POWER, 0, AMB, 90, NEAR, 1200, FAR, 17000, DARK, 0, HALO, 2200, OPEN, 1000, GLOSS, 0, NEAREST, 30,
            RIM, 0, RIM + 1, 0, RIM + 2, 0, SKY, 0, SKY + 1, 0, SKY + 2, 0, SKY + 3, 0, SKY + 4, 0, SKY + 5, 0, -1]));
        l.head = 1.35f - 4.6f * own[GLOW];
        if (b > BARS - .06f && q->all < .1f) l.expo = 0;            // a blink of black, if the music is silent, too
        stage_show(&c, &l);
    }
}
