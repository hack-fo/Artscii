// SceneMirrors.cs - 820 small mirrors hang in the air over black water: a burst, and on the last beat of every bar
// they are in the next figure: a ring, a cube, a knot, a ball, and into the ball we fly.
//
//   frame()   where every mirror is, how it is lit; then, on all cores, all of them as discs with a glow, and once more upside down
//   rows()    smoke in the sky, the water with everything in it
//
// Written for size: eight of everything at a time, the numbers of one group lie side by side in memory (f8* m, a, d, r, c), and what is
// used twice is a function that works on them there. A point is x, z, y; z points away from the camera's first place.
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

[SkipLocalsInit]
static unsafe class SceneMirrors
{
    public const int BARS = 4;
    const MethodImplOptions INLINE = MethodImplOptions.AggressiveInlining, ONCE = MethodImplOptions.NoInlining;
    const int MIRRORS = 820, GROUPS = 104, ROOM = 8 * GROUPS, FIGURES = 5, FOIL = 156, PAPER = 998;
    const int SAMPLES = 1 << 19, PLANE = SAMPLES + 1040;        // the planes lie so that they do not push each other out of the cache
    const float MID = 1.2122f, WATER = -.42f;

    // One piece of memory: red, green, blue and distance of what hangs in the air; the same of what is seen in the water; the lists of the
    // discs on the picture (X, Y, how far away, radius; upside down; colour); the figures, 6 numbers: where, and which way it looks.
    static float* ink;
    const int FAR = 3 * PLANE, BELOW = 4 * PLANE, DISCS = 8 * PLANE, PLACE = DISCS + 11 * ROOM;
    const int X = 0, Y = ROOM, D = 2 * ROOM, R = 3 * ROOM, UNDER = 4 * ROOM, C = 8 * ROOM;

    struct State
    {
        public fixed float v[8];                                // the camera, see camera_(); 6: how far the mirrors have turned, 7: and tipped
        public fixed float turns[2 * 8 * 8];                    // cosine and sine of these, every one eight times
        public fixed float eye[3 * 8];
        public fixed float m[40 * 8];                           // the group in work, for frame() and what it calls
        public fixed float step[FIGURES];                       // since when every figure is there, beats
        public float foc, mx, my, kick, snare, beat, bright;
        public int w, h, line;
    }
    static State state;
    static State* S => at(ref state);
    const int YAW = 1, PITCH = 2, ROLL = 5, TURN = 6, TIP = 7;
    [MethodImpl(ONCE)] static f8* by(int k) => (f8*)S->turns + k;

    [MethodImpl(INLINE)] static f8 soft(f8 x) => x * x * (F(3) - x * 2f);        // 0..1, gently there and away

    // n angles become cosines, and eight places further on sines
    [MethodImpl(ONCE)] static void circle(f8* a, int n)
    {
        for (; n > 0; n--, a++) { a[8] = vsin(a[0]); a[0] = vcos(a[0]); }
    }
    // a = cos a + sin b, b = cos b - sin a
    [MethodImpl(ONCE)] static void turn(f8* a, f8* b, f8* by)
    {
        f8 x = *a, y = *b;
        *a = mad(x, by[0], y * by[8]); *b = Fma.MultiplySubtract(y, by[0], x * by[8]);
    }
    // n waves over two directions and time: p[w[4]] += sin(p[0] w[0] + p[1] w[1] + beat w[2]) w[3]
    static void waves(f8* p, float* w, int n)
    {
        for (; n > 0; n--, w += 5) p[whole(w[4])] += vsin(p[0] * w[0] + p[1] * w[1] + F(S->beat * w[2])) * w[3];
    }
    [MethodImpl(ONCE)] static void ramp(f8* a) => *a = soft(clamp01(*a));

    // ---------------------------------------------------------------- the five figures
    public static void init()
    {
        ink = (float*)mem((PLACE + 6 * FIGURES * ROOM) * 4);
        float* a = S->m, o = a + 32, k = Table<float>([
            46, 0, .25f, 1.25f, .16f, 0,                        // a burst of 46 rays, that hang a little: points on a ball, first one, radius, more, hanging
            1, 1.12f, 0, 0, .34f, 14,                           // a ring, 14 mirrors round it: times round, radius, how much it changes, height, thick, round it
            0, 0, 0, 0, 0, 0,                                   // a cube, 11 x 11 on every side
            2, .816f, .408f, .561f, .17f, -7,                   // a knot, 7 round it
            MIRRORS, .5f, 1.02f, 0, 0, 0]);                     // a ball
        for (int f = 0; f < FIGURES; f++, k += 6) for (int j = 0; j < MIRRORS; j++)
        {
            int n = whole(k[0]);
            *(f8*)o = f8.Zero;                                  // where (3), and which way it looks (3)
            if (f == 2)
            {
                int side = j % 6, e = side & 6, m = j / 6 % 121;
                o[3 + e % 3] = 1 - 2 * (side & 1);
                o[e % 3] = o[3 + e % 3] * .80f; o[(e + 1) % 3] = (m / 11 - 5) * (1.6f / 11); o[(e + 2) % 3] = (m % 11 - 5) * (1.6f / 11);     // along the two edges of the side
                o[1] = -o[1]; o[4] = -o[4];
            }
            else if ((f & 3) == 0)
            {
                a[0] = (j % n + k[1]) * -2.39996323f;
                circle((f8*)a, 1);
                float y = 1 - (j % n + .5f) * 2 / n, s = sqrt1(1 - y * y), r = k[2] + pow1((j / n + .5f) * n / MIRRORS, .8f) * k[3];
                o[3] = a[0] * s; o[4] = a[64] * s; o[5] = y;
                for (int i = 0; i < 3; i++) o[i] = o[3 + i] * r;
                o[2] -= pow1(r, 2.2f) * k[4];
            }
            else
            {
                float t = (j + .5f) * (TAU / MIRRORS);
                a[0] = t * k[0]; a[1] = t * 3; a[2] = j % whole(k[5]) * TAU / k[5];
                circle((f8*)a, 1);
                float r = k[1] + a[1] * k[2], u = a[65] * -3 * k[2], q = r * k[0], z = a[1] * 3 * k[3];     // where; which way it goes on: outwards, round, up
                float l = u * u + q * q, l1 = 1 / sqrt1(l), l2 = 1 / sqrt1(l + z * z);
                t = z * a[66] * l2;
                o[3] = (q * a[2] + u * t) * l1; o[5] = (q * t - u * a[2]) * l1; o[4] = -(l * l1 * l2 * a[66]);
                for (int i = 0; i < 3; i++) o[i] = o[3 + i] * k[4];
                o[0] += r; o[1] += a[65] * k[3];
                for (int i = 0; i < 6; i += 3) { t = o[i + 2]; o[i + 2] = t * a[0] + o[i] * a[64]; o[i] = o[i] * a[0] - t * a[64]; }
            }
            for (int i = 0; i < 6; i++) ink[PLACE + ((j & ~7) * FIGURES + 8 * f) * 6 + 8 * i + (j & 7)] = o[i];
        }
    }

    // ---------------------------------------------------------------- the camera
    [MethodImpl(INLINE)] static void camera_(float b, float turned)
    {
        State* s = S;
        f8* a = (f8*)s->m;
        // Bar, round it, up, away, where it looks, how it leans. Below: how fast that changes there, a bar; still where it turns back.
        float* k = Table<float>([
            0, -.6f, .02f, 4.0f, .9656f, .08f, 0, 0,    0, 0, 0, 0, 0, 0, 0, 0,
            1, .1f, .10f, 4.4f, .99968f, 0, 0, 0,       0, .7f, 0, 0, .03976f, -.065f, 0, 0,
            2, .8f, .04f, 3.9f, 1.04512f, -.05f, 0, 0,  0, .7f, 0, 0, 0, 0, 0, 0,
            3, 1.5f, .12f, 4.2f, 1.0224f, .04f, 0, 0,   0, .680952f, 0, 0, 0, 0, 0, 0,
            3.75f, 2.0f, .04f, 3.7f, 1.136f, 0, 0, 0,   0, 0, 0, 0, 0, 0, 0, 0,
            4, 2.15f, 0, 1.3f, 1.27232f, .20f, 0, 0,    0, 0, 0, 0, 0, 0, 0, 0,
            0, .754f, .8228f, 0, 0, .96f, 0, 0,         0, 1, 2, 0, 0, 3, 0, 0,             // a hand that is never quite still: how fast, where it begins
            0, .01375f, .00625f, 0, 0, .005f, 0, 0]);   // how far
        a[0] = load(k + 96) * b; a[1] = load(k + 104); a[2] = f8.Zero;
        waves(a, Table<float>([1, 1.7f, 0, 1, 2, 2.3f, 4.1f, 0, .6f, 2, 4.9f, 2.9f, 0, .3f, 2]), 3);
        f8 v = a[2] * load(k + 112);
        float* last = k + 4 * 16;
        while (k < last && b >= k[16]) k += 16;
        float len = k[16] - k[0], u = (b - k[0]) / len;
        v += vmix(load(k), load(k + 16), F(u * u * (k == last ? u : 3 - 2 * u))) + (load(k + 8) * (u - 1) + load(k + 24) * u) * (len * u * (u - 1));
        store(s->v, v);
        s->v[TURN] = s->v[YAW] - turned; s->v[TIP] = .42f * sin1(s->beat * (PI / 8) + .6f);
        a = by(0);
        for (int i = 0; i < 8; i++) a[i] = F(s->v[i]);
        circle(a, 8);

        int w = s->w, h = s->h;
        float away = s->v[3], wide = smooth1(2.3f, 3.4f, away);
        f8 back = a[PITCH] * -away;
        s->foc = (w < h ? w * 1.3056f : h * 1.12f) * (1 + .14f * wide);
        s->mx = w * .5f - .5f; s->my = h * (.485f + .045f * wide) - .5f;
        f8* eye = (f8*)s->eye;
        eye[0] = back * a[8 + YAW]; eye[1] = back * a[YAW]; eye[2] = a[8 + PITCH] * away + F(s->v[4]);
    }

    // Eight points, turned round the upright as the camera is, onto the picture, and once more upside down.
    [MethodImpl(INLINE)] static void disc(f8* p, float size, float* o)
    {
        State* s = S;
        f8* a = p + 6;
        for (int i = 0; i < 2; i++, o += UNDER)
        {
            a[0] = p[0]; a[1] = p[1]; a[2] = p[2] - F(s->v[4]);
            turn(a + 2, a + 1, by(PITCH)); turn(a + 2, a, by(ROLL));
            f8 d = a[1] + F(s->v[3]), near = F(.3f), f = F(s->foc) / vmax(d, near);
            store(o + X, a[0] * f + F(s->mx)); store(o + Y, F(s->my) - a[2] * f); store(o + D, d);
            store(o + R, sel(lt(d, near), F(-1e6f), vmax(f * size, F(1.1f))));      // behind us: nowhere
            p[2] = F(2 * WATER) - p[2];
        }
    }

    // ---------------------------------------------------------------- discs, a strip of rows at a time
    // Colour k times c over (all: instead of) what is there, where m says so.
    static void strips(void* ctx, int part)
    {
        State* s = S;
        int n = (s->h + 7) >> 3, line = s->line;
        float* o = ink + DISCS, p = ink;
        nint hue = C;
        if (part >= n) { part -= n; o += UNDER; hue -= UNDER; p += BELOW; }
        int y0 = part * 8, y1 = y0 + 7;
        for (float* at = p + y0 * line; at < p + (y0 + 8) * line; at += 8)
        {
            for (int k = 0; k < 3; k++) store(at + k * PLANE, f8.Zero);
            store(at + FAR, F(1000));
        }
        for (int j = 0; j < 2 * MIRRORS; j++, o++)              // all of them, then the glow of all of them
        {
            if (j == MIRRORS) o -= MIRRORS;
            float x0 = o[X], ym = o[Y], r = o[R], far = j >= MIRRORS ? r * 2.5f : r;
            if (ym + far < y0 || ym - far > y1) continue;
            int xa = whole(max1(0, x0 - far)) & ~7, xb = whole(min1(s->w - 1, x0 + far)), y = whole(max1(y0, ym - far)), yb = whole(min1(y1, ym + far));
            f8 r2 = F(r * r), d = F(o[D]), f2 = F(far * far);
            for (; y <= yb; y++) for (int x = xa; x <= xb; x += 8)
            {
                float* at = p + y * line + x;
                f8 a = steps8(x - x0, 1), q = mad(a, a, F((y - ym) * (y - ym))), z = load(at + FAR), m = lt(q, f2), k, all;
                if (j < MIRRORS)
                {
                    m = both(m, lt(d, z)); all = m;
                    k = F(1.61f) - q * (.746f / (r * r));
                }
                else
                {
                    m = both(both(m, gt(q, r2)), lt(d, z + F(.25f))); all = f8.Zero;
                    k = (F(far) - vsqrt(q)) * (1 / (far - r));
                    k = k * k * sel(lt(z, F(999)), F(.21f), F(.42f));
                }
                if (any(m) == 0) continue;
                k = keep(m, k);
                for (int i = 0; i < 3; i++) store(at + i * PLANE, mad(k, F(o[hue + i * ROOM]), but(load(at + i * PLANE), all)));
                store(at + FAR, sel(all, d, z));
            }
        }
    }

    // A scrap of foil, tumbling down through the picture: broad when it faces us, a line when it does not, a glint now and then.
    static void scrap(int j)
    {
        State* s = S;
        float ph = s->beat * .10f;
        float* at = ink + DISCS + ROOM - 8, o = s->m + 16 * 8;    // the lists have room for one more group
        f8* m = (f8*)s->m;
        store(o, hash(F(j), steps8(60, 1)));
        float r0 = o[3], r1 = o[4], y = o[1] * 5.2f - ph * (.55f + .7f * r0);
        m[0] = F(o[0] * 8 - 4 + .16f * sin1(ph * 2.6f + r1 * 40)); m[1] = F(3.2f - o[2] * 6.2f); m[2] = F(y - 5.2f * floor1(y * (1 / 5.2f)) - .8f);
        turn(m + 1, m, by(YAW));
        disc(m, 0, at);
        float x = at[X], d = at[D];
        y = at[Y];
        if (d < .45f) return;
        float round = ph * (5 + 7 * r1) + r0 * 60, f = cos1(round), size = (.030f + .022f * r0) * s->foc / d, bright = max1(.25f, min1(1.05f, 2.4f / d));
        f = max1(f, -f);
        float thin = max1(.6f, size * 1.35f * f), glint = pow1(cos1(round + 1.1f), 24) * 1.3f * bright, e = bright * (.35f + .75f * f);
        m[8] = F(r1 * 40 + round * .13f);
        circle(m + 8, 1);
        float* c = Table<float>([1, .22f, .34f, 1, .74f, .20f, .22f, .90f, 1, .60f, .34f, 1, 1, .56f, .10f]) + whole(r1 * 97) % 5 * 3;
        int reach = whole(min1(24, max1(size, thin) * .75f + 1)), xa = whole(x) - reach, ya = whole(y) - reach;
        size = max1(.5f, size * .5f); thin = max1(.5f, thin * .5f);
        for (int yy = ya < 0 ? 0 : ya; yy <= ya + 2 * reach + 1 && yy < s->h; yy++) for (int xx = xa < 0 ? 0 : xa & ~7; xx <= xa + 2 * reach + 1 && xx < s->w; xx += 8)
        {
            float* p = ink + yy * s->line + xx;
            m[0] = steps8(xx - x, 1); m[1] = F(yy - y);
            turn(m, m + 1, m + 8);
            f8 z = load(p + FAR), here = both(both(lt(vabs(m[0]), F(size)), lt(vabs(m[1]), F(thin))), gt(z, F(d)));
            for (int k = 0; k < 3; k++) store(p + k * PLANE, sel(here, F(c[k] * e + glint), load(p + k * PLANE)));
            store(p + FAR, sel(here, F(PAPER), z));
        }
    }

    // What a mirror catches: all colours round about, white where the lamp stands, and now and then a flash.
    // m: 3 its way, 6 the side it looks to, 22 the flash. o: into the lists.
    [MethodImpl(INLINE)] static void light(State* s, f8* m, float* o)
    {
        float* hue = Table<float>([1, .16f, .50f, 1.05f, 1, .40f, .12f, 1.05f, 1, .64f, .18f, 1.1f, 1, .84f, .40f, 0, .10f, .92f, .90f, 0, .16f, .64f, 1, 0, .56f, .28f, 1, 0,
                                   1, .16f, .50f, 0]);          // the first one again: there is always a next one. Fourth: how much of the white is red, green, blue
        f8 zero = f8.Zero, l = F(1) / vsqrt(m[3] * m[3] + m[4] * m[4] + m[5] * m[5]), g = vmax((m[3] * -.42f + m[4] * -.66f + m[5] * .62f) * l, zero);
        f8 k = (m[5] * l * .5f - m[6] * (1 / TAU) + F(s->beat / 16 + s->v[YAW] * (1 / TAU))) * 7f, f = vfloor(k), fl = vmax(m[22], zero);
        i8 c = Avx.ConvertToVector256Int32(f - vfloor(f * (1 / 7f)) * 7f) << 2;
        k = soft(k - f);
        f8 e = F(s->bright) + g * .75f;
        g *= g; fl = fl * fl * fl; fl *= fl; fl *= fl;          // squared; to the 12th
        f8 g4 = g * g, white = g4 * g4 * g4 * g * 2.2f + fl * fl * 1.6f;
        for (int i = 0; i < 3; i++, hue++, o += ROOM) store(o, vmix(Avx2.GatherVector256(hue, c, 4), Avx2.GatherVector256(hue + 4, c, 4), k) * e + white * hue[3 + 3 * i]);
    }

    // Eight mirrors: from figure to figure, turned, lit, onto the picture.
    static void mirrors(int j, float size)
    {
        State* s = S;
        f8* p = (f8*)(ink + PLACE + 6 * FIGURES * j), m = (f8*)s->m;
        float* o = ink + DISCS + j;
        f8 late = vfract(steps8(j, 1) * .61803398875f);
        m[13] = late * (TAU * 5); m[14] = late * (TAU * 11) + F(s->beat * 5.1f);
        for (int i = 0; i < FIGURES; i++)
        {
            f8 x = clamp01((F(s->step[i]) - late * .40f) * (1 / .594f));
            m[15 + i] = x * PI; m[28 + i] = soft(x);
        }
        circle(m + 13, 7);
        for (int i = 0; i < FIGURES; i++)
        {
            f8 far = F(1) + m[23 + i] * (m[21] * m[21] * (.6f * .55f) + F(.4f * .55f));
            for (int k = 0; k < 6; k++, p++) m[k] = vmix(m[k], *p, m[28 + i]) * far;
        }
        for (int k = 0; k < 6; k += 3) { turn(m + k + 2, m + k + 1, by(TIP)); turn(m + k + 1, m + k, by(TURN)); }
        m[6] = vatan2(m[4], m[3]);
        light(s, m, o + C);
        for (int k = 0; k < 3; k++) m[k] *= size;
        m[2] += F(MID);
        disc(m, .030f, o);
    }

    public static void frame(Beat* q, int cols, int rows, float aspect)
    {
        const float FALL = 13.7f;                               // how fast a stroke dies away, a bar
        State* s = S;
        float b = q->k * BARS, t = b * 4;
        Drums* d = stage_drums(q, BARS);
        s->beat = 352 + t;
        int w = cols * 3, h = rows * 5, line = (w + 15) & ~15;
        s->w = w; s->line = line; s->h = h < SAMPLES / line - 8 ? h : SAMPLES / line - 8;
        s->kick = hit(&d->kick, b, FALL); s->snare = hit(&d->snare, b, FALL * .83f);

        // How far it has turned: steadily, faster after every kick and whenever a figure is there.
        float near = 0, turned = t;
        for (int i = 0; i < d->kick.n; i++) if (d->kick.at[i] >= 0) turned += .379f * (1 - exp1((d->kick.at[i] - b) * (4 / .758f)));
        s->step[0] = 9;                                         // the first figure is there from the start
        for (int i = 1; i < FIGURES; i++)
        {
            float x = t + 1 - 4 * i;
            if (x >= 0) { near = exp1(x * (-1 / .55f)); turned += 1.76f * (1 - near); }
            s->step[i] = x + .98f;                              // it sets out nearly a beat before
        }
        camera_(b, turned * .55f);
        s->bright = .42f + .7f * near + .35f * s->snare;
        for (int j = 0; j < MIRRORS; j += 8) mirrors(j, (1 + .10f * s->kick + .16f * near) * ease1(t * (1 / .9f)));
        par_for((s->h + 7) >> 3 << 1, &strips, null);
        for (int j = 0; j < FOIL; j++) scrap(j);
    }

    // ---------------------------------------------------------------- the sky and the water
    // Coloured smoke that drifts along; thick at the edge of the picture (a[2] 1), black in the middle. a: to the side, up, edge. Added to c.
    static void haze(f8* a, f8* c, float power)
    {
        float* k = Table<float>([
            // three sheets of smooth noise: how fine, how fast it drifts, comes round again after so many, its place, how much of it
            3.0239f, 3.3f, .035f, -.0245f, 19, 16, .64f,
            6.5254f, 7.1f, -.056f, .028f, 41, 116, .36f,
            1.7507f, 1.5f, -.021f, .014f, 11, 216, 4.4f,
            // Violet, to pink, to purple. Red and blue may change places (engine_turned): no yellow then.
            .30f, .08f, 1, .70f, -.02f, -.54f, -.50f, -.02f, .44f]);
        a[2] = soft(clamp01(a[2] * (1 / .62f) - F(.30f / .62f)));
        for (int j = 3; j < 6; j++, k += 7)
        {
            a[7] = a[0] * k[0] + F(S->beat * k[2]); a[8] = a[1] * k[1] + F(S->beat * k[3] + k[5]);
            a[9] = soft(vfract(a[7])); a[10] = soft(vfract(a[8]));
            a[j] = f8.Zero;
            for (int i = 0; i < 4; i++)                         // the four corners
            {
                f8 u = F(i & 1), v = F(i >> 1), x = vfloor(a[7]) + u;
                a[11] = (F(1) - u - a[9]) * (F(1) - v - a[10]) * k[6];
                a[j] += vabs(hash(x - vfloor(x * (1 / k[4])) * k[4], vfloor(a[8]) + v) * a[11]);
            }
        }
        f8 b = F(.54f) - a[2] * .17f;
        a[3] = (a[3] + a[4] - b) / (F(.90f) - a[2] * .16f - b);
        a[4] = a[5] - F(2.7f); a[5] -= F(.7f);
        ramp(a + 3); ramp(a + 4); ramp(a + 5);
        b = a[3] * (F(.10f) + a[2] * a[2] * .90f) * power;
        for (int i = 0; i < 3; i++, k++) c[i] += (F(k[0]) + a[5] * k[3] + a[4] * k[6]) * b;
    }

    // d: the way through sample d[0] of row y, seen from a camera that stands upright and level
    [MethodImpl(INLINE)] static void ray(f8* d, float y)
    {
        State* s = S;
        float k = 1 / s->foc;
        d[0] = (d[0] - F(s->mx)) * k; d[1] = F(1); d[2] = F((s->my - y) * k);
        turn(d, d + 2, by(ROLL));
    }

    // Eight samples: the smoke in the sky, or the water with everything in it, and what hangs before them.
    static void eight(Field* o, int x, int y)
    {
        State* s = S;
        Many many;
        // the way through the samples; numbers for haze(); the ripples, the sky; colour, how far, what is solid, what is water
        f8 q;
        f8* d = (f8*)&many, a = d + 3, r = a + 12, c = r + 7, eye = (f8*)s->eye;
        int i = y * s->line + x;
        float* p = ink + i, k = Table<float>([
            9.1f, 0, 1.7f, .030f, 3,  3, -14.3f, -2.38f, .024f, 3,  23, -23, 3.06f, .018f, 3,       // the ripples: how steep to the side ...
            0, -8.3f, -1.36f, -.034f, 4,  15.7f, 4, 2.04f, -.026f, 4,                               // ... and away from us
            .8f, -13, -2.38f, .0414f, 5,  0, -29, 3.74f, .023f, 5,                                  // what hangs over them, in slices that slide to and fro ...
            2, -8.3f, -1.36f, -.016f, 6,                                                            // ... and up and down
            .050f, .018f, .110f,  .017f, .008f, .042f,          // the water, the sky
            .3f, .59f, .11f, -.495f * .30f, -.495f * .95f, -.495f * 1.75f]);
        c[3] = load(p + FAR);
        c[4] = lt(c[3], F(999));
        d[0] = steps8(x, 1);
        ray(d, y);
        turn(d + 1, d + 2, by(PITCH)); turn(d, d + 1, by(YAW));
        c[6] = (F(WATER) - eye[2]) / vmin(d[2], F(-1e-5f));
        c[5] = lt(c[6], F(34));
        if (any(c[5]) != 0)
        {
            c[6] = vmin(c[6], F(34));
            for (int j = 0; j < 7; j++) r[j] = f8.Zero;
            for (int j = 0; j < 2; j++) r[j] = d[j] * c[6] + eye[j];
            waves(r, k, 8);
            turn(r + 5, r + 6, by(ROLL));                       // level with the horizon
            q = (d[0] * r[3] + d[2] + d[1] * r[4]) * 2f;
            for (int j = 0; j < 2; j++) a[7 + j] = d[j] - q * r[3 + j];
            r[0] = vmax(d[2] - q, F(.012f)); r[1] = F(1) / vsqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
            a[0] = vatan2(a[7], a[8]);
            a[1] = vasin(vmin(r[0] * r[1], F(1)));
            a[2] = F(2) + d[2] * r[1] * 2f;
            ramp(a + 2);
            q = vexp(r[0] * -3f) * (a[2] * (.68f * .45f) + F(.68f * .55f));
            for (int j = 0; j < 3; j++) c[j] = q * k[40 + j];
            float edge = 2 * (y + .5f) / s->h - 1;
            a[2] = F(max1(edge, -edge));
            haze(a, c, .40f * (.80f + .25f * s->kick + .20f * s->snare));
            q = F(s->foc) / c[6];
            r[5] = r[5] * q + steps8(x, 1); r[6] = r[6] * q + F(y);
            for (int j = 0; j < 2; j++) r[5 + j] = vmin(vmax(r[5 + j], f8.Zero), F((&s->w)[j] - 1));
            q = vexp(c[6] * -.055f);                            // how much of it is still seen
            i8 at = Avx.ConvertToVector256Int32(r[6]) * s->line + Avx.ConvertToVector256Int32(r[5]);
            for (int j = 0; j < 3; j++) c[j] = vmix(F(k[40 + j]), c[j] + Avx2.GatherVector256(ink + BELOW + j * PLANE, at, 4) * .70f, q) * 1.25f;
        }
        if (any(c[5]) != 255)                                   // one colour for every cell
        {
            int my = y / 5 * 5 + 2;
            d[0] = vfloor((steps8(x, 1) + F(.01f)) * (1 / 3f)) * 3f + F(1);
            a[2] = vmax(vabs(F(2 * (my + .5f) / s->h - 1)), vabs((d[0] + F(.5f)) * (2f / s->w) - F(1)) * .9f);
            ray(d, my);
            a[0] = vatan2(d[0], d[1]) + F(s->v[YAW]);
            a[1] = vatan2(d[2], vsqrt(d[0] * d[0] + d[1])) - F(s->v[PITCH]);
            r[0] = vexp(vabs(a[1] + F(.06f)) * -3.4f);
            r[1] = vsin(a[1] * 2.3f + F(.4f));
            r[1] = vsin(a[0] * 3f + r[1] * 1.7f);
            r[2] = a[1] * (1 / 1.1f) - F(.1f / 1.1f);
            ramp(r + 2);
            q = (F(.92f) + r[0] * 2f) * (F(1) - r[2] * .22f) * (1 + .20f * s->kick) * (F(1) + r[1] * .13f);
            for (int j = 0; j < 3; j++) r[j] = q * k[43 + j];
            haze(a, r, .40f * (.85f + .30f * s->kick + .25f * s->snare));
            for (int j = 0; j < 3; j++) c[j] = sel(c[5], c[j], r[j]);
        }
        f8 grey = f8.Zero, lit = lt(c[3], F(PAPER - 1));        // foil has no distance: plain coloured paper
        for (int j = 0; j < 3; j++) { c[j] = but(c[j], c[4]) + load(p + j * PLANE); grey += c[j] * k[46 + j]; }
        for (int j = 0; j < 3; j++) store((&o->r)[j] + i, vmax(f8.Zero, c[j] * 1.495f + grey * k[49 + j]));     // stronger colours than they are
        store(o->z + i, keep(lit, c[3]));
        store(o->m + i, sel(lit, F(M_LAMP), sel(c[5], F(M_WIRE), F(M_SKY))));
    }

    public static void rows(Beat* q, Field* o, int y0, int y1)
    {
        for (; y0 < y1 && y0 < S->h; y0++) for (int x = 0; x < S->line; x += 8) eight(o, x, y0);
    }
    [StructLayout(LayoutKind.Sequential, Size = 32 * 32)] struct Many { int _; }
}
