// SceneMirrors.cs - 820 small mirrors hang in the air over black water, and on the last beat of every bar they are in the
// next figure: a burst, a ring, a cube, a knot, a ball, and into the ball we fly. A song has five others.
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
        public int w, h, line, @is;
        public fixed float own[WISHES], hue[4 * 16];            // what the song decides; the colours, see make()
    }
    static State state;
    static State* S => at(ref state);
    const int YAW = 1, PITCH = 2, ROLL = 5, TURN = 6, TIP = 7;
    [MethodImpl(INLINE)] static f8* by(int k) => (f8*)S->turns + k;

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

    // ---------------------------------------------------------------- what the song decides
    // Everything from -1 to 1, 0 in the own track: first what was heard in the song (OWN_BASS ..), then luck of the act.
    //   much bass    large mirrors, the camera low          many strokes   more rays, faster turns
    //   much melody  it tips over further                   quiet and loud parts far apart   they fly out wide
    // TWIST: how twisted a body is; LINE above 0: they set out one after the other along the line; ROW: which figures
    const int TWIST = 5, LINE = 6, ROW = 7, WISHES = 8;

    // ---------------------------------------------------------------- the figures
    // A song has five of these, one for every bar: the last one closed all round, the others so many steps further in the list each.
    //   RING   A from the middle, THICK, so many mirrors ROUND it; FLAT: the ring is a band, HALVES: with so many half turns
    //   TUBE   the same round a closed line, A + B cos(Q u) from the middle and 1.4 B sin(Q u) deep, P times round
    //   BODY   |x|^e + |y|^e + |z|^e = 1, e = E/10; 0: a cube. BALL, BURST. All three: BIG more, then so much HIGHer, WIDEr with the height, twisted (SCREW)
    // Lengths in 1/100. Only what is one clear solid from every side: 820 mirrors on a thin line look like something else in every other picture.
    const int RING = 0, TUBE = 1, BODY = 2, BALL = 3, BURST = 4, KINDS = 11;        // a prime number: whatever the step, five different ones
    const int A = 1, THICK = 2, ROUND = 3, B = 4, P = 5, Q = 6, FLAT = 7, HALVES = 8, BIG = 1, E = 2, HIGH = 3, WIDE = 4, SCREW = 5, WORDS = 9;
    static sbyte* form { [MethodImpl(INLINE)] get => Table<sbyte>([
        BODY, -26, 80, 0, -45, 0, 0, 0, 0,                      // a pyramid
        RING, 100, 44, 14, 0, 0, 0, 85, 1,                      // a band with one side
        BODY, -42, 80, 70, 0, 100, 0, 0, 0,                     // a twisted pillar
        BURST, 0, 0, 0, 0, 0, 0, 0, 0,
        BODY, -20, 0, 0, 0, 0, 0, 0, 0,                         // a cube
        BALL, 2, 0, 0, 0, 0, 0, 0, 0,                           // a ball
        BODY, 32, 10, 0, 0, 0, 0, 0, 0,                         // eight sides
        BODY, 45, 10, -40, 0, 0, 0, 0, 0,                       // .. flat
        BODY, 10, 10, 60, 0, 0, 0, 0, 0,                        // .. tall
        BALL, 20, 0, -60, 0, 0, 0, 0, 0,                        // a lens
        RING, 112, 34, 14, 0, 0, 0, 0, 0,                       // a ring
        TUBE, 80, 17, 7, 40, 2, 3, 0, 0]); }                    // a knot, only in the show of the own track

    static void swing(float* v, float t) { float c = cos1(t), s = sin1(t), x = v[0]; v[0] = x * c - v[2] * s; v[2] = v[2] * c + x * s; }

    // Mirror j of a figure. p: where (x, y, z; here y is up), and behind it which way it looks
    static void figure(sbyte* o, int j, float* p)
    {
        const int N = MIRRORS;
        int kind = *o;
        float* n = p + 3, own = S->own;
        Pad pad = default; float* L = (float*)&pad;
        for (int k = 0; k < WORDS; k++) L[k] = o[k] * .01f;
        if (kind <= TUBE)
        {
            float a = TAU * (j + .5f) / N, h = a * o[HALVES] * .5f, v = j % o[ROUND] * (TAU / o[ROUND]), f = 1 - L[FLAT];
            float* c = L + WORDS, m = c + 3, ahead = m + 3, x = ahead + 3, y = x + 3;     // the edge, and which way it looks; which way the line goes, across it, and across both
            c[0] = cos1(v); m[2] = sin1(v); c[2] = m[2] * f; m[0] = c[0] * f;
            swing(c, h); swing(m, h);
            if (kind == RING)
            {
                float r = L[A] + L[THICK] * c[0];
                n[0] = m[0] * cos1(a); n[1] = m[0] * sin1(a); n[2] = m[2];
                p[0] = r * cos1(a); p[1] = r * sin1(a); p[2] = L[THICK] * c[2];
                return;
            }
            line_at(ahead, a + .01f, L, o); line_at(p, a - .01f, L, o);
            for (int k = 0; k < 3; k++) ahead[k] -= p[k];
            line_at(p, a, L, o);
            unit1(ahead);
            x[0] = ahead[1]; x[1] = -ahead[0];
            unit1(x); cross1(y, ahead, x);
            for (int k = 0; k < 3; k++) { n[k] = x[k] * m[0] + y[k] * m[2]; p[k] += L[THICK] * (x[k] * c[0] + y[k] * c[2]); }
        }
        else
        {
            float e = L[E] * 10, s = 1, y;
            if (kind == BODY)                                   // 11 x 11 on every side
            {
                int side = j % 6, at = j / 6 % 121, x = side / 2;
                n[x] = 1 - 2 * (side & 1); n[(x + 1) % 3] = n[(x + 2) % 3] = 0;
                p[x] = n[x]; p[(x + 1) % 3] = (at % 11 - 5) * (2 / 11f); p[(x + 2) % 3] = (at / 11 - 5) * (2 / 11f);
            }
            else                                                // evenly all round; the rays hang a little
            {
                int rays = kind == BALL ? N : whole(46 + 18 * own[OWN_BUSY]), k = j % rays;
                float round = (kind == BALL ? k + .5f : k) * 2.39996323f, r = kind == BALL ? 1 : .25f + 1.25f * pow1((j / rays + .5f) * rays / N, .8f);
                n[1] = 1 - (k + .5f) * 2 / rays; y = sqrt1(1 - n[1] * n[1]);
                n[0] = cos1(round) * y; n[2] = sin1(round) * y;
                for (int i = 0; i < 3; i++) p[i] = n[i] * r;
                if (kind == BURST) p[1] -= .16f * pow1(r, 2.2f);
            }
            if (e > 0)
            {
                s = 0;
                for (int k = 0; k < 3; k++)
                {
                    float to = p[k] < 0 ? -1 : 1;
                    y = p[k] * to; y /= 1 + (1 - y) / (e * e);  // evenly on it, not on the cube
                    s += pow1(y, e); n[k] = pow1(y, e - 1) * to; p[k] = y * to;
                }
                s = pow1(s, -1 / e);
            }
            s *= 1 + L[BIG]; y = p[1] * s;
            float wide = (1 + L[WIDE] * y) * s, turned = y * (L[SCREW] + .7f * own[TWIST]);
            p[0] *= wide; p[1] = y * (1 + L[HIGH]); p[2] *= wide;
            swing(p, turned); swing(n, turned);
        }
    }
    static void line_at(float* p, float u, float* L, sbyte* o)  // the line of a TUBE
    {
        float r = (L[A] + L[B] * cos1(o[Q] * u)) * 1.02f, w = o[P] * u;
        p[0] = r * cos1(w); p[1] = r * sin1(w); p[2] = L[B] * -1.4025f * sin1(o[Q] * u);
    }

    static void make()                                          // on one thread, when vary() has other answers than before
    {
        State* s = S;
        if (ink == null) ink = (float*)mem((PLACE + 6 * FIGURES * ROOM) * 4);
        float* own = s->own, o = s->m, hue = s->hue;
        for (int i = 0; i < WISHES; i++) own[i] = vary(i < 5 ? i : OWN_ACT + 43 + i, -1, 1, 0);
        int row = whole(13.5f + 13.4f * own[ROW]), last = 4 + row % 3, step = 2 + row / 3, many = own[LINE] != 0 ? KINDS : 13;      // 13: then the second last is the knot
        for (int f = 0; f < FIGURES; f++) for (int j = 0; j < MIRRORS; j++)
        {
            figure(form + (last + (FIGURES - 1 - f) * step) % many * WORDS, j, o);
            for (int i = 0; i < 6; i++) ink[PLACE + ((j & ~7) * FIGURES + 8 * f) * 6 + 8 * i + (j & 7)] = i % 3 == 0 ? o[i] : i % 3 == 1 ? -o[i + 1] : o[i - 1];
        }
        // Four of the six colours of the show. The smoke takes its green from none of them: the sky must not be green or brown.
        byte* table = Table<byte>([
            100, 16, 50, 105, 100, 40, 12, 105, 100, 64, 18, 110, 100, 84, 40, 0, 10, 92, 90, 0, 16, 64, 100, 0, 56, 28, 100, 0,       // round about. Fourth: how much of the white is red, green, blue
            100, 16, 50, 0,                                     // the first one again: there is always a next one
            100, 22, 34, 0, 100, 74, 20, 0, 22, 90, 100, 0, 60, 34, 100, 0, 100, 56, 10, 0,       // the foil
            30, 8, 100, 0, 100, 6, 46, 0, 50, 4, 90, 0]);       // the smoke. Red and blue may change places (engine_turned): no yellow then
        for (int i = 0; i < 64; i++)
        {
            int k = i & 3;
            float t = tint[("2223334244555234"u8[i >> 2] - '0') * 3 + k];
            if (i > 51) t = t * .5f + k * .2f;
            hue[i] = own[LINE] == 0 || k == 3 || (i > 51 && k == 1) ? table[i] * .01f : t;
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
        s->v[PITCH] -= .25f * s->own[OWN_BASS];
        s->v[TURN] = s->v[YAW] - turned; s->v[TIP] = (.42f + .4f * s->own[OWN_LEAD]) * sin1(s->beat * (PI / 8) + .6f);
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
        float* c = s->hue + 4 * (8 + whole(r1 * 97) % 5);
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
        float* hue = s->hue;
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
        if (s->own[LINE] > 0) late = steps8(j, 1) * (1f / MIRRORS);
        float wide = .55f + .4f * s->own[OWN_WIDE];
        for (int i = 0; i < FIGURES; i++)
        {
            f8 x = clamp01((F(s->step[i]) - late * .40f) * (1 / .594f));
            m[15 + i] = x * PI; m[28 + i] = soft(x);
        }
        circle(m + 13, 7);
        for (int i = 0; i < FIGURES; i++)
        {
            f8 far = F(1) + m[23 + i] * (m[21] * m[21] * (.6f * wide) + F(.4f * wide));
            for (int k = 0; k < 6; k++, p++) m[k] = vmix(m[k], *p, m[28 + i]) * far;
        }
        for (int k = 0; k < 6; k += 3) { turn(m + k + 2, m + k + 1, by(TIP)); turn(m + k + 1, m + k, by(TURN)); }
        m[6] = vatan2(m[4], m[3]);
        light(s, m, o + C);
        for (int k = 0; k < 3; k++) m[k] *= size;
        m[2] += F(MID);
        disc(m, .030f + .006f * s->own[OWN_BASS], o);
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
        if (s->@is != made) { s->@is = made; make(); }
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
        camera_(b, turned * (.55f + .2f * s->own[OWN_BUSY]));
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
            1.7507f, 1.5f, -.021f, .014f, 11, 216, 4.4f]);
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
        k = S->hue + 4 * 13;                                    // the smoke: from its first colour to the second, and to the third
        for (int i = 0; i < 3; i++, k++) c[i] += vmix(vmix(F(k[0]), F(k[4]), a[5]), F(k[8]), a[4]) * b;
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
