// Stage.cs - the stage of the solid scenes: cubes, knot, tower ... in a dark room of wire over a floor that mirrors.
// The C# side of stage.h and stage.c, same names.
//
// A scene only says what stands there: in its frame() it calls stage_begin(), adds flat faces with four corners (boxes, tubes,
// single faces) and ends with stage_show(). Its rows() is stage_rows(), which is the same for all of them.
//
//   stage_drums()   the strokes of kick and snare of this scene so far, of whatever song is playing
//   orbit()         a camera that rides on them: every kick pushes it in, every snare swings it over to the other side
//   stage_show()    1  every face is projected three times: for the camera, for the camera under the floor (the reflection) and
//                      for the lamp (the shadows), and becomes triangles
//                   2  three depth pictures are filled, in strips, on all cores: how near the nearest thing is, and which face it is
//   stage_rows()    3  every sample looks up its face, and what is lit, and how near its neighbours are (the black rim);
//                      where nothing stands it meets the floor, the roof or a wall by calculation
//
// A sample of light is one ray, or two (Look.rays): then the pictures of camera and mirror have two lines for every row of samples,
// the upper one a little to the left and the lower one a little to the right, and narrow gaps neither flicker nor vanish.
// Units are free (the shapes are 2 to 8 large), y is up. Time is counted in bars since the scene began.
global using static Stage;
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

#pragma warning disable CS0649              // Look comes out of a table

unsafe struct Strokes { public int n; public fixed float at[192], how[192]; }       // bars since the scene began, in order; how hard: 1, or .5 where the song has no drums and the stage makes them up
struct Drums { public Strokes kick, snare, both; }              // the last bar before the scene is in them too (at < 0)

unsafe struct Cam { public fixed float p[3], r[3], u[3], f[3]; public float lens; }     // place; right, up, ahead; lens = tangent of half the angle across the shorter side
struct Ride { public float swing, push, lean, took; }           // what the drums do to the camera

// How it is lit. All of them are floats, for the usual ones come out of a table: stage_look().
unsafe struct Look
{
    public fixed float light[3], mid[3]; public float reach;            // where the light comes from; middle and half size of what throws shadows
    public float power, amb, head, gloss, sharp;                        // the light, how bright it is without, a light on the camera, the gloss and how sharp it is
    public fixed float rim[3];                                          // light along the edges
    public float near, far, dark;                                       // from near on it gets darker, and at far only this much is left
    public float halo;                                                  // how black the rim round everything that stands in front is
    public float trace;                                                 // how much of what the upper and left edge cut off darkens the rest, see stage_show(); 0: nothing
    public float open;                                                  // 1: the backs of faces are seen too
    public float nearest;                                               // nothing nearer than this is seen
    public fixed float sky[3], foot[3];                                 // what is nowhere: at the top and at the bottom of the picture
    public float floor, roof, room;                                     // heights, and half the width of the room. floor < -90: no room at all
    public float field, thick; public fixed float line[3]; public float shine, mirror, see;     // wires: how far apart, how thick, colour, light; how much the floor mirrors; how far one sees
    public fixed float line2[3]; public float reached;                  // the wires have another colour as far as this from the middle, squared
    public float expo;
    public float rays;                                                  // 1, or 2: smoother edges, for things with narrow gaps; the picture takes half as long again
}

[SkipLocalsInit]
static unsafe class Stage
{
    const MethodImplOptions INLINE = MethodImplOptions.AggressiveInlining, ONCE = MethodImplOptions.NoInlining;

    public static float* ICE => Table<float>([.16f, .80f, 1.25f]);
    public static float* GOLD => Table<float>([1.25f, .80f, .16f]);
    public static float* PINK => Table<float>([1.30f, .22f, .72f]);
    public static float* VIOLET => Table<float>([.50f, .26f, 1.35f]);
    public static float* MINT => Table<float>([.10f, 1.10f, .62f]);
    public static float* FIRE => Table<float>([1.35f, .40f, .10f]);
    // the sides of a cube, three numbers each: right left top foot front back = pink orange white yellow blue green
    public static float* SIDES => Table<float>([1.25f, .20f, .66f, 1.15f, .30f, .06f, .98f, .98f, 1.10f, 1.20f, .86f, .10f, .10f, .62f, 1.30f, .10f, 1.02f, .42f]);

    const int SAMPLES = 1 << 20, WIDEST = 8192, SHADOW = 360, STRIP = 24, CHUNK = 256, RIM = 9;
    public const int FACES_MAX = 10240;

    [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential, Size = 4 * (WIDEST + 64))] struct Wide { int _; }
    struct Tri { public float x0, y0, a1, b1, a2, b2, i0, i1, i2; public short xa, xb; }     // see fill()
    struct Layer                                                // one depth picture
    {
        public int w, h, line;
        public float* z;                                        // 1 / distance (or height towards the lamp): the largest one wins
        public int* who;                                        // number of the face
        public Tri* tri;
        public short* top, end;                                 // first and last row
    }
    struct Seen { public double t; public int step, @is; }
    struct State
    {
        public int cols, rows, w, h, line, n;
        public float tx, ty;                                    // the picture reaches this far to the side and up, one unit ahead
        public Cam cam; public Look look;
        public fixed float lamp[9];                             // towards the light, and the two directions across
        public int mirror, rays, lines;                         // lines of the depth pictures: one or two for every row
        public Layer view, under, lit;                          // in this order
        public float* corner, skin, soft;                       // 12 a face: x, y, z of the corners; 8 a face: normal, own light, colour
        public fixed byte full[WIDEST];                         // is there anything solid in this line?
        public fixed float left[WIDEST], beside[WIDEST];        // what of this line touches the left edge, and how dark that makes it, see stage_show()
        public fixed float over_it[WIDEST];                     // what hangs into the picture from above
        public Drums drums;
        public float length;                                    // tells one song from another
    }
    static State state;
    static State* S => at(ref state);
    static Seen* seen;

    public static void stage_init()
    {
        State* s = S;
        Layer* l = &s->view;
        for (int i = 0; i < 3; i++, l++)
        {
            l->z = (float*)mem(SAMPLES * 4);
            if (i < 2) l->who = (int*)mem(SAMPLES * 4);
            l->tri = (Tri*)mem(2 * FACES_MAX * sizeof(Tri));
            l->top = (short*)mem(4 * FACES_MAX + 32); l->end = (short*)mem(4 * FACES_MAX + 32);
        }
        s->soft = (float*)mem(SAMPLES * 4);
        s->corner = (float*)mem(FACES_MAX * 48); s->skin = (float*)mem(FACES_MAX * 32);
        seen = (Seen*)mem(SIX * sizeof(Seen));
    }

    // ---------------------------------------------------------------- time
    [MethodImpl(ONCE)] public static float lin1(float b, float from, float to) => max1(0, min1(1, (b - from) / (to - from)));
    public static float ease1(float x) { x = 1 - max1(0, min1(1, x)); return 1 - x * x * x; }                                 // fast away, softly there
    public static float over1(float x, float k) { x = max1(0, min1(1, x)) - 1; return 1 + (k + 1) * x * x * x + k * x * x; }   // there, a little too far, and back

    // ---------------------------------------------------------------- small things for frame()
    static float dot1(float* a, float* b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    public static void cross1(float* o, float* a, float* b)
    {
        float x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0];
        o[0] = x; o[1] = y; o[2] = z;
    }
    public static void unit1(float* a) { float l = 1 / sqrt1(max1(dot1(a, a), 1e-20f)); a[0] *= l; a[1] *= l; a[2] *= l; }

    public static void turn3(float* R, float x, float y, float z, float angle)      // a turn about an axis, as three rows
    {
        Pad pad; float* a = (float*)&pad;
        a[0] = x; a[1] = y; a[2] = z;
        float s = sin1(angle), c = cos1(angle);
        unit1(a);
        for (int i = 0; i < 9; i++) R[i] = a[i / 3] * a[i % 3] * (1 - c) + (i % 4 != 0 ? 0 : c);
        x = a[0] * s; y = a[1] * s; z = a[2] * s;
        R[1] -= z; R[2] += y; R[3] += z; R[5] -= x; R[6] -= y; R[7] += x;
    }
    [MethodImpl(INLINE)] public static void mul3v(float* o, float* a, float* v) { for (int i = 0; i < 3; i++, a += 3) o[i] = dot1(a, v); }
    [MethodImpl(INLINE)] public static void mul33(float* o, float* a, float* b) { for (int i = 0; i < 9; i++) { float* r = a + i / 3 * 3, c = b + i % 3; o[i] = r[0] * c[0] + r[1] * c[3] + r[2] * c[6]; } }

    // ---------------------------------------------------------------- the strokes of the drums
    // A stroke is looked for on every sixteenth: it is there when the level jumps up.
    // The own music says exactly what it plays. In a song that is only listened to, hats and voices look like snares now and
    // then, and a cymbal drowns the kick: if its bars are sure, whatever hits on two and four is the snare, whatever hits on the one is the
    // kick, and other kicks have to be a quarter away from the last.
    // A whole bar without a kick, or without a snare: soft ones on their places, so that nothing on the stage ever stands still.
    const int SIX = 512, KICK = 1, SNARE = 2, SOFT = 4;         // SOFT * KICK, SOFT * SNARE: half as hard

    static int stroke_at(int s, double t)
    {
        Seen* q = seen + (s & (SIX - 1));
        if (q->step == s && q->t - t < .005 && t - q->t < .005) return q->@is;
        Beat x, was;
        float kick = 0, snare = 0, high = 0;
        music_at(t - .020, &was);
        for (int j = 0; j < 5; j++) { music_at(t - .006 + j * .012, &x); kick = max1(kick, x.kick); snare = max1(snare, x.snare); if (j < 3) high = x.high - was.high; }
        float any = max1(kick, snare), least = Song.own != null ? .45f : .28f;
        bool k = kick > least && kick > was.kick * 1.4f, n = snare > least && snare > was.snare * 1.4f;
        int hard = 0;
        if (song_sure())
        {
            n = (s & 7) == 4 && any > .35f;
            k = (s & 15) != 0 ? k && (s & 1) == 0 && !n : any > .3f || high > .15f;
            kick = snare = 1;
        }
        if (k) hard = kick < .45f ? KICK * SOFT : KICK;         // a roll that begins quietly
        if (n) hard |= snare < .45f ? SNARE * SOFT : SNARE;
        q->step = s; q->t = t;
        return q->@is = hard;
    }

    public static Drums* stage_drums(Beat* q, float bars)       // bars: how long the scene is. Everything up to now, nothing of what comes
    {
        State* S_ = S;
        Drums* d = &S_->drums;
        float b = q->k * bars;
        Beat x;
        if (S_->length != music_length()) { S_->length = music_length(); for (int i = 0; i < SIX; i++) seen[i].step = -9999999; }
        music_at(q->t + .5, &x);
        float bar = x.bar - q->bar, len;                        // seconds a bar
        if (bar <= 0) { music_at(q->t - .5, &x); bar = q->bar - x.bar; }
        len = .5f / max1(bar, .05f);

        int first = whole(floor1((q->bar - b) * 16 + .5f)), last = whole(floor1(q->bar * 16 + .002f));
        long two = 0; int* quiet = (int*)&two;                // sixteenths without a kick, without a snare
        for (int k = 0; k < 3; k++) (&d->kick + k)->n = 0;
        for (int s = first - 32; s <= last; s++)
        {
            int hits = stroke_at(s, q->t - (q->bar - s * (1 / 16f)) * len);
            for (int k = 0; k < 2; k++)
            {
                if ((hits & (1 | SOFT) << k) != 0) quiet[k] = 0;
                else if (++quiet[k] > 16 && (k != 0 ? s & 7 : s & 15) == 4 * k) hits |= SOFT << k;
            }
            if (s < first - 16) continue;
            float at = (s - first) * (1 / 16f);
            for (int k = 0; k < 3; k++)                         // a roll counts as eighths
            {
                Strokes* o = &d->kick + k;
                int n = o->n;
                if ((hits & (1 | SOFT) * (k + 1)) == 0 || n == 192 || (n > 0 && at - o->at[n - 1] < (k == 0 && (s & 3) != 0 && Song.own != null ? .24f : .1f))) continue;
                // In a roll the light of every stroke is soft, or the whole picture flashes more than three times a second.
                bool roll = k == 2 && n > 1 && at - o->at[n - 2] < .3f;
                o->how[n] = (hits & (k + 1)) != 0 && !roll ? 1 : .5f; o->at[n] = at; o->n++;
            }
        }
        return d;
    }

    // bars since the last stroke, 9: none yet. A soft one counts as one that was a tenth of a bar ago
    [MethodImpl(INLINE)] public static float since(Strokes* s, float b)
    {
        for (int i = s->n; i-- > 0;) if (s->at[i] <= b + 1e-3f) return max1(0, b - s->at[i]) + (s->how[i] < 1 ? .1f : 0);
        return 9;
    }
    public static float hit(Strokes* s, float b, float fall)    // 1 at every stroke, dying away
    {
        float v = 0;
        for (int i = s->n; i-- > 0;) if (s->at[i] <= b + 1e-3f) // a hard one may still ring louder than the soft one after it
            {
                v = max1(v, s->how[i] * exp1(-max1(0, b - s->at[i]) * fall));
                if (s->how[i] == 1) break;
            }
        return v;
    }
    // How many strokes since the scene began, every one of them taking its time. A soft stroke goes half as far, in twice the time.
    public static float went(Strokes* s, float b, float took)
    {
        float sum = 0;
        for (int i = 0; i < s->n; i++) if (s->at[i] > -.01f && s->at[i] <= b + 1e-3f)
                sum += s->how[i] * (i + 1 < s->n && s->at[i + 1] <= b + 1e-3f ? 1 : ease1((b - s->at[i]) * s->how[i] / took));
        return sum;
    }
    public static float side_of(Drums* d, float b, float took)  // runs between -1 and 1, to the other side with every snare
    {
        Strokes* s = &d->snare;
        float from = -1, to = -1, way = 1, on = 1;
        for (int i = 0; i < s->n; i++) if (s->at[i] > -.01f && s->at[i] <= b + 1e-3f)
            {
                from = to; to = way * s->how[i]; way = -way; on = (b - s->at[i]) * s->how[i] / took;
            }
        return from + (to - from) * over1(on, 1.3f);
    }

    // ---------------------------------------------------------------- cameras
    public static Cam seat(float* p, float* ahead, float* up, float fov)    // looks ahead, with up above it. fov: half the angle, degrees
    {
        Cam c;
        for (int i = 0; i < 3; i++) { c.p[i] = p[i]; c.f[i] = ahead[i]; }
        unit1(c.f);
        cross1(c.r, c.f, up);
        unit1(c.r);
        cross1(c.u, c.r, c.f);
        fov *= PI / 180;
        c.lens = sin1(fov) / cos1(fov);
        return c;
    }
    public static Cam camera(float* p, float* to, float roll, float fov)
    {
        Pad pad; float* f = (float*)&pad;
        for (int i = 0; i < 3; i++) f[i] = to[i] - p[i];
        Cam c = seat(p, f, Table<float>([0, 1, 0]), fov);
        float k = cos1(roll), q = sin1(roll);
        for (int i = 0; i < 3; i++) { float r = c.r[i], u = c.u[i]; c.r[i] = r * k + u * q; c.u[i] = u * k - r * q; }
        return c;
    }
    public static Cam orbit(Drums* d, float b, Ride r, float yaw, float pitch, float away, float* to, float fov, float roll)
    {
        float q = side_of(d, b, r.took);
        yaw += q * r.swing / 2; pitch += .06f * q;
        away *= (1 - r.push * hit(&d->kick, b, 11)) * (1 - .05f * hit(&d->snare, b, 14));
        float c = away * cos1(pitch);
        Pad pad; float* p = (float*)&pad;
        p[0] = to[0] + c * sin1(yaw); p[1] = to[1] + away * sin1(pitch); p[2] = to[2] + c * cos1(yaw);
        return camera(p, to, roll + q * r.lean / 2, fov);
    }
    public static Cam between(Cam* a, Cam* b, float g)          // on the way from one to the other
    {
        if (g <= 0) return *a;
        if (g >= 1) return *b;
        Cam c;
        for (int i = 0; i < 12; i++) c.p[i] = mix1(a->p[i], b->p[i], g);        // all four, they lie side by side
        c = seat(c.p, c.f, c.u, 45);
        c.lens = a->lens * pow1(b->lens / a->lens, g);
        return c;
    }

    // ---------------------------------------------------------------- faces
    public static void stage_begin(int cols, int rows, float aspect)
    {
        State* s = S;
        s->cols = cols; s->rows = rows; s->w = cols * 3; s->h = rows * 5; s->line = (s->w + 15) & ~15; s->n = 0;
        s->tx = aspect < 1 ? 1 : aspect; s->ty = s->tx / aspect;        // times the lens
    }

    // Corners in order round the face, which way it looks (any length), colour, own light.
    public static void stage_face(float* a, float* b, float* c, float* d, float* n, float* rgb, float glow)
    {
        State* t = S;
        if (t->n >= FACES_MAX) return;
        float* v = t->corner + 12 * t->n, s = t->skin + 8 * t->n++;
        float l = 1 / sqrt1(max1(dot1(n, n), 1e-20f));
        for (int i = 0; i < 3; i++, v += 4) { v[0] = a[i]; v[1] = b[i]; v[2] = c[i]; v[3] = d[i]; s[i] = n[i] * l; s[4 + i] = rgb[i]; }
        s[3] = glow;
    }
    // Middle, half sizes, turn (null: none), one colour for each side (right left top foot front back, 18 numbers), own light.
    public static void stage_box(float* p, float* half, float* R, float* rgb, float glow)
    {
        if (R == null) R = Table<float>([1, 0, 0, 0, 1, 0, 0, 0, 1]);
        Pad pad; float* v = (float*)&pad, n = v + 12;
        for (int k = 0; k < 6; k++, rgb += 3)
        {
            int i = k / 2, j = (i + 1) % 3, l = (i + 2) % 3;
            float s = (k & 1) != 0 ? -1 : 1;
            for (int c = 0; c < 3; c++)
            {
                float* r = R + 3 * c;
                float q = p[c] + s * half[i] * r[i], a = half[j] * r[j], b = half[l] * r[l];
                n[c] = s * r[i];
                v[c] = q + a + b; v[3 + c] = q - a + b; v[6 + c] = q - a - b; v[9 + c] = q + a - b;
            }
            stage_face(v, v + 3, v + 6, v + 9, n, rgb, glow);
        }
    }
    // A small cube with coloured plates on a black body. outer: bit k = side k shows on the whole cube, the others have `within` of their colour.
    public static void stage_cube(float* p, float half, float* R, int outer, float within, float glow)
    {
        State* s = S;
        Pad pad; float* rgb = (float*)&pad, size = rgb + 18;
        float k = half * .96f;
        for (int i = 0; i < 21; i++) rgb[i] = i < 18 ? .035f : k;
        stage_box(p, size, R, rgb, 0);
        // The plates are the six sides of three boxes; the two sides of each box that stick out are used.
        int n = s->n;
        for (int i = 0; i < 18; i++) rgb[i] = SIDES[i] * ((outer >> (i / 3) & 1) != 0 ? 1 : within);
        for (int i = 0; i < 3; i++)
        {
            for (int j = 0; j < 3; j++) size[j] = k * (i == j ? 1.03f : .83f);
            int m = s->n;
            stage_box(p, size, R, rgb, glow);
            m += 2 * i;
            for (int j = 0; j < 2; j++, n++, m++) if (m < s->n)
                {
                    for (int c = 0; c < 12; c++) s->corner[12 * n + c] = s->corner[12 * m + c];
                    for (int c = 0; c < 8; c++) s->skin[8 * n + c] = s->skin[8 * m + c];
                }
            s->n = n;
        }
    }

    // ---------------------------------------------------------------- 1: faces become triangles
    [MethodImpl(ONCE)]
    static void add_tri(Layer* l, int at, float* x, int b)      // x: 4 x, 4 y and 4 numbers of the corners; of these the first, b and b + 1
    {
        float x0 = x[0], y0 = x[4], x1 = x[b], y1 = x[4 + b], x2 = x[b + 1], y2 = x[b + 5];
        float area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0);
        if (area < 1e-5f && area > -1e-5f) return;
        int xa = whole(max1(min1(min1(x0, x1), x2), 0)), xb = whole(min1(max1(max1(x0, x1), x2) + 1, l->w - 1));
        int ya = whole(max1(min1(min1(y0, y1), y2), 0)), yb = whole(min1(max1(max1(y0, y1), y2) + 1, l->h - 1));
        if (xa > xb || ya > yb) return;
        float v = 1 / area;
        Tri* t = l->tri + at;
        t->x0 = x0 - .5f; t->y0 = y0 - .5f; t->a1 = (y2 - y0) * v; t->b1 = (x0 - x2) * v; t->a2 = (y0 - y1) * v; t->b2 = (x1 - x0) * v;
        t->i0 = x[8]; t->i1 = x[8 + b] - x[8]; t->i2 = x[9 + b] - x[8]; t->xa = (short)xa; t->xb = (short)xb;
        l->top[at] = (short)ya; l->end[at] = (short)yb;
    }
    static void add_two(Layer* l, int q, float* x) { add_tri(l, 2 * q, x, 1); add_tri(l, 2 * q + 1, x, 2); }
    [MethodImpl(ONCE)] static void none(Layer* l, int q) { *(int*)(l->top + 2 * q) = 0x7fff7fff; *(int*)(l->end + 2 * q) = -1; }       // both triangles in no row

    [MethodImpl(INLINE)] static f4 four(float x) => Vector128.Create(x);
    static f4 dot4(float* a, f4 x, f4 y, f4 z) => Fma.MultiplyAdd(four(a[0]), x, Fma.MultiplyAdd(four(a[1]), y, four(a[2]) * z));

    static void project(void* _, int part)
    {
        State* s = S;
        int q = part * CHUNK, q1 = q + CHUNK < s->n ? q + CHUNK : s->n;
        Cam* c = &s->cam;
        float half_w = s->w * .5f, half_h = s->lines * .5f, zoom = SHADOW / (2 * s->look.reach);
        Pad pad; float* X = (float*)&pad;
        for (; q < q1; q++)
        {
            float* v = s->corner + 12 * q, n = s->skin + 8 * q;
            f4 x = Sse.LoadVector128(v), y = Sse.LoadVector128(v + 4), z = Sse.LoadVector128(v + 8), dx, dy, dz;
            for (int m = 0; m <= s->mirror; m++)                // seen by the camera, and turned over at the floor
            {
                Layer* l = &s->view + m;
                none(l, q);
                dx = x - four(c->p[0]); dy = (m != 0 ? four(2 * s->look.floor) - y : y) - four(c->p[1]); dz = z - four(c->p[2]);
                f4 far = dot4(c->f, dx, dy, dz), i = four(1) / far;
                if (Vector128.LessThan(far, four(s->look.nearest)).ExtractMostSignificantBits() != 0) continue;
                if (s->look.open == 0)                          // the back of a face is never seen
                {
                    Sse.Store(X, dx); Sse.Store(X + 4, dy); Sse.Store(X + 8, dz);
                    float a = (X[0] + X[2]) * .5f, b = (X[4] + X[6]) * .5f, e = (X[8] + X[10]) * .5f;
                    if (n[0] * a + (m != 0 ? -n[1] : n[1]) * b + n[2] * e > .02f * sqrt1(a * a + b * b + e * e)) continue;
                }
                Sse.Store(X, Fma.MultiplyAdd(dot4(c->r, dx, dy, dz) * i, four(half_w / s->tx), four(half_w)));
                Sse.Store(X + 4, Fma.MultiplyAdd(dot4(c->u, dx, dy, dz) * i, four(-half_h / s->ty), four(half_h)));
                Sse.Store(X + 8, i);
                add_two(l, q, X);
            }
            none(&s->lit, q);
            if (s->look.power <= 0 || (s->look.open == 0 && dot1(n, s->lamp) <= 0)) continue;       // no light, or the back of a closed thing: its front throws the same shadow
            dx = x - four(s->look.mid[0]); dy = y - four(s->look.mid[1]); dz = z - four(s->look.mid[2]);
            Sse.Store(X, (dot4(s->lamp + 3, dx, dy, dz) + four(s->look.reach)) * four(zoom));
            Sse.Store(X + 4, (dot4(s->lamp + 6, dx, dy, dz) + four(s->look.reach)) * four(zoom));
            Sse.Store(X + 8, dot4(s->lamp, dx, dy, dz));
            add_two(&s->lit, q, X);
        }
    }

    // ---------------------------------------------------------------- 2: triangles become depth pictures
    // Rows y0..y1-1. Inside a triangle, p and r say how far a sample is on the way from corner 0 to corners 1 and 2; both are plain slopes, and so is 1 / distance.
    // over: a triangle reaches this far over its edges. For the light it is 2 in 100: the upper edge of a thing draws a line of shadow on its own side.
    [MethodImpl(ONCE)]
    static void fill(Layer* l, int y0, int y1, float empty, float over, float aside)
    {
        int line = l->line, all = 2 * S->n;
        for (int i = y0 * line; i < y1 * line; i += 8) store(l->z + i, F(empty));
        for (int k = 0; k < all; k += 16)
        {
            var a = Vector256.GreaterThan(Vector256.Create((short)y1), Avx.LoadVector256(l->top + k)) & Vector256.GreaterThan(Avx.LoadVector256(l->end + k), Vector256.Create((short)(y0 - 1)));
            uint here = (uint)Avx2.MoveMask(a.AsByte()) & 0x55555555;
            if (all - k < 16) here &= (1u << 2 * (all - k)) - 1;
            for (; here != 0; here &= here - 1)
            {
                int at = k + (int)Bmi1.TrailingZeroCount(here) / 2;
                Tri* t = l->tri + at;
                f8 a1 = F(t->a1), a2 = F(t->a2), i1 = F(t->i1), i2 = F(t->i2), i0 = F(t->i0), eps = F(-over), one = F(1);
                i8 who = I(at >> 1);
                int ya = l->top[at] > y0 ? l->top[at] : y0, yb = l->end[at] < y1 - 1 ? l->end[at] : y1 - 1;
                // From where to where a row lies between the three edges, a sample wider on either side: only there it is worth looking.
                // Each edge crosses row e at first + e * step; it is the limit on the left or on the right, by the sign of its slope.
                f4 slope = Vector128.Create(t->a1, t->a2, -t->a1 - t->a2, 1), left = Vector128.GreaterThan(slope, four(1e-6f)), right = Vector128.LessThan(slope, four(-1e-6f));
                f4 inv = four(-1) / slope, step = Vector128.Create(t->b1, t->b2, -t->b1 - t->b2, 0) * inv;
                f4 first = Vector128.Create(over, over, 1 + over, 1e9f) * inv + four(t->x0);
                f4 l0 = Sse41.BlendVariable(four(t->xa), first - four(1.3f), left), l1 = step & left;
                f4 r0 = Sse41.BlendVariable(four(t->xb), first + four(1.3f), right), r1 = step & right;
                for (int y = ya; y <= yb; y++)
                {
                    float e = y - t->y0, x0 = t->x0 + ((y & 1) != 0 ? -aside : aside);
                    float* z = l->z + y * line;
                    f4 from = Fma.MultiplyAdd(four(e), l1, l0), to = Fma.MultiplyAdd(four(e), r1, r0);
                    from = Vector128.MaxNative(from, Sse.MoveHighToLow(from, from)); from = Vector128.MaxNative(from, Sse.Shuffle(from, from, 1));
                    to = Vector128.MinNative(to, Sse.MoveHighToLow(to, to)); to = Vector128.MinNative(to, Sse.Shuffle(to, to, 1));
                    int x = whole(min1(max1(from.ToScalar(), t->xa), l->w)) & ~7, xb = whole(min1(to.ToScalar(), t->xb));
                    f8 d = steps8(x - x0, 1), p0 = F(e * t->b1), r0_ = F(e * t->b2);
                    for (; x <= xb; x += 8, d += F(8))
                    {
                        f8 p = mad(d, a1, p0), r = mad(d, a2, r0_), i = mad(p, i1, mad(r, i2, i0));
                        f8 was = load(z + x), @in = both(gt(vmin(vmin(p, r), one - p - r), eps), gt(i, was));
                        store(z + x, sel(@in, i, was));
                        if (l->who != null) Avx2.MaskStore(l->who + y * line + x, @in.AsInt32(), who);
                    }
                }
            }
        }
    }

    // How near the neighbourhood is: a blur of the depth picture as wide as three letters, here across, in stage_rows() down.
    static float* bell => Table<float>([37 / 361f, 34 / 361f, 30 / 361f, 26 / 361f, 22 / 361f, 18 / 361f, 14 / 361f, 10 / 361f, 6 / 361f, 2 / 361f]);

    static void depths(void* _, int part)
    {
        State* s = S;
        int strips = (s->lines + STRIP - 1) / STRIP, line = s->line;
        if (part >= strips)                                     // a strip of the shadows
        {
            part = (part - strips) * STRIP;
            if (s->look.power > 0) fill(&s->lit, part, part + STRIP < SHADOW ? part + STRIP : SHADOW, -1e9f, .02f, 0);
            return;
        }
        int y0 = part * STRIP, y1 = y0 + STRIP < s->lines ? y0 + STRIP : s->lines;
        for (int m = 0; m <= s->mirror; m++) fill(&s->view + m, y0, y1, 0, 1e-4f, s->rays == 2 ? .25f : 0);
        Wide wide; float* row = (float*)&wide + 16;
        for (int y = y0; y < y1; y++)
        {
            float* z = s->view.z + y * line;
            f8 some = f8.Zero;
            for (int x = 0; x < line; x += 8) { f8 v = load(z + x); some = vmax(some, v); store(row + x, v); }
            s->left[y] = (z[0] * 31 + 2 * (z[1] + z[2] + z[3] + z[4])) * (1 / 361f);
            if ((s->full[y] = (byte)any(gt(some, f8.Zero))) == 0) continue;
            for (int x = -16; x < 0; x++) row[x] = z[0];
            for (int x = s->w; x < line + 24; x++) row[x] = z[s->w - 1];        // as far as the blur reads
            float* to = s->soft + y * line;
            for (int x = 0; x < line; x += 8)
            {
                f8 v = load(row + x) * bell[0];
                for (int i = 1; i <= RIM; i++) v = mad(load(row + x - i) + load(row + x + i), F(bell[i]), v);
                store(to + x, v);
            }
        }
    }

    // The usual one; change what is different.
    [MethodImpl(INLINE)] public static Look stage_look() => *(Look*)Table<float>([
        -.55f, .80f, .50f,  0, 0, 0,  3.4f,                     // light, mid, reach
        1.05f, .13f, 0, .55f, 26,  .10f, .14f, .34f,            // power, amb, head, gloss, sharp, rim
        2, 9, .10f, 5, 1, 0, .12f,                              // near, far, dark, halo, trace, open, nearest
        .012f, .008f, .050f,  .012f, .007f, .044f,              // sky, foot
        -99, 5, 11,  1, .018f, .16f, .34f, .95f, .8f, .5f, 16,  // floor, roof, room, field, thick, line, shine, mirror, see
        0, 0, 0, 0,  1.7f, 1]);                                 // line2, reached, expo, rays

    public static void stage_show(Cam* cam, Look* look)
    {
        State* s = S;
        s->cam = *cam; s->look = *look;
        float wide = s->tx > 1 ? s->tx : 1, high = s->tx > 1 ? 1 : s->ty;       // tx, ty came from the shape of the picture
        s->tx = wide * cam->lens; s->ty = high * cam->lens;
        int line = s->line;
        if (line > WIDEST) return;                              // a picture that wide stays black, see stage_rows()
        s->rays = look->rays == 2 ? 2 : 1;
        int lines = s->rays * s->h;
        if (lines > SAMPLES / line) lines = SAMPLES / line;
        if (lines > WIDEST) lines = WIDEST;
        s->lines = lines;
        s->mirror = look->floor > -90 && look->mirror > 0 ? 1 : 0;

        float* L = s->lamp;
        for (int i = 0; i < 3; i++) L[i] = look->light[i];
        unit1(L);
        cross1(L + 3, L, L[2] < .9f && L[2] > -.9f ? Table<float>([0, 0, 1]) : Table<float>([0, 1, 0]));
        unit1(L + 3);
        cross1(L + 6, L, L + 3);

        s->view.w = s->under.w = s->w; s->view.h = s->under.h = lines; s->view.line = s->under.line = line;
        s->lit.w = s->lit.h = s->lit.line = SHADOW;
        par_for((s->n + CHUNK - 1) / CHUNK, &project, null);
        par_for((lines + STRIP - 1) / STRIP + (SHADOW + STRIP - 1) / STRIP, &depths, null);
        // What is cut off by the upper (or the left) edge leaves a trace of its nearness on everything below it (or to the right of it):
        // that makes the black columns beside a tower that is higher than the picture, and the dusk on the tower itself.
        // In a room only a thing along most of the left edge does that: a single one would draw a straight black bar across the picture.
        int n = 0;
        for (int y = 0; y < lines; y++) if (s->view.z[y * line] > 0) n++;
        float dusk = look->trace * (look->floor < -90 ? 1 : lin1((float)n / lines, .35f, .6f));
        for (int y = 0; y < lines; y++)
        {
            float v = 0;
            for (int j = -RIM; j <= RIM; j++) v += bell[j < 0 ? -j : j] * s->left[within(y + s->rays * j, lines)];
            s->beside[y] = v * dusk;
        }
        for (int x = 0; x < line; x += 8)
        {
            f8 v = f8.Zero;
            for (int y = 0; y < 5 * s->rays && y < lines; y++)
                if (s->full[y] != 0) v = mad(load(s->soft + y * line + x) + F(s->left[y] * dusk), F((s->rays == 2 ? y != 0 ? 1 : 30 : y != 0 ? 2 : 31) * (1 / 361f)), v);
            store(s->over_it + x, v * look->trace);
        }
    }
    [MethodImpl(ONCE)] static int within(int y, int lines) => y < 0 ? 0 : y >= lines ? lines - 1 : y;

    // ---------------------------------------------------------------- 3: light
    // 1 in the light, 0 in the shadow, something between at the edge.
    [MethodImpl(INLINE)] static f8 dot(v3 a, float* b, f8 more) => mad(a.x, F(b[0]), mad(a.y, F(b[1]), mad(a.z, F(b[2]), more)));

    [MethodImpl(ONCE)]
    static f8 lit_at(v3 p)
    {
        State* s = S;
        float* z = s->lit.z, L = s->lamp, m = s->look.mid;
        f8 f = F(SHADOW / (2 * s->look.reach)), R = F(s->look.reach), one = F(1);
        v3 a = V(p.x - F(m[0]), p.y - F(m[1]), p.z - F(m[2]));
        f8 u = mad(dot(a, L + 3, R), f, F(-.5f)), v = mad(dot(a, L + 6, R), f, F(-.5f)), d = dot(a, L, F(.03f));
        f8 i = vfloor(u), j = vfloor(v), @in = both(gt(vmin(i, j), F(-.5f)), lt(vmax(i, j), F(SHADOW - 1.5f)));
        if (any(@in) == 0) return one;
        u -= i; v -= j;
        i8 at = Avx.ConvertToVector256Int32(keep(@in, mad(j, F(SHADOW), i)));
        f8 a00 = keep(lt(Avx2.GatherVector256(z, at, 4), d), one), a10 = keep(lt(Avx2.GatherVector256(z + 1, at, 4), d), one);
        f8 a01 = keep(lt(Avx2.GatherVector256(z + SHADOW, at, 4), d), one), a11 = keep(lt(Avx2.GatherVector256(z + SHADOW + 1, at, 4), d), one);
        return sel(@in, vmix(vmix(a00, a10, u), vmix(a01, a11, u), v), one);
    }

    struct Skin { public v3 n; public f8 glow; public v3 c; }   // normal, own light and colour of eight faces
    [MethodImpl(ONCE)]
    static void skins(i8 who, Skin* o)
    {
        int* w = (int*)&who;
        float* s = S->skin;
        Pad pad; f8* to = &o->n.x, t = (f8*)&pad;
        for (int i = 0; i < 8; i += 4)                          // four at a time: unpack pairs, put the pairs together
        {
            f8 a = load(s + 8 * w[i]), b = load(s + 8 * w[i + 1]), c = load(s + 8 * w[i + 2]), d = load(s + 8 * w[i + 3]);
            f8 a0 = Avx.UnpackLow(a, b), a1 = Avx.UnpackHigh(a, b), a2 = Avx.UnpackLow(c, d), a3 = Avx.UnpackHigh(c, d);
            t[i] = Avx.Shuffle(a0, a2, 0x44); t[i + 1] = Avx.Shuffle(a0, a2, 0xee); t[i + 2] = Avx.Shuffle(a1, a3, 0x44); t[i + 3] = Avx.Shuffle(a1, a3, 0xee);
        }
        for (int i = 0; i < 4; i++)
        {
            to[i] = Avx.Permute2x128(t[i], t[i + 4], 0x20);
            if (i < 3) to[i + 4] = Avx.Permute2x128(t[i], t[i + 4], 0x31);
        }
    }

    // How much of a sample is covered by a wire: x from its middle, half as thick as `half`, soft over `wide`.
    [MethodImpl(INLINE)] static f8 wire(f8 x, f8 field, f8 half, f8 wide)
    {
        f8 g = x / field, e = vabs(g - vround(g)) * field, i = F(1) / wide;
        return clamp01(mad(half - e, i, F(.5f))) * vmin(F(1), half * 2f * i);
    }

    // A solid. t: distance along d (which is 1 long straight ahead), i = 1 / t, near = how near its neighbours are.
    [MethodImpl(INLINE)] static v3 solid(Look* k, v3 d, f8 i, f8 t, f8 near, i8 who)
    {
        State* s = S;
        Skin a_;
        skins(who, &a_);
        v3 n = a_.n, c = a_.c;
        v3 to = mul3(d, -inv_sqrt(dot3(d, d)));                 // towards the camera
        f8 nv = dot3(n, to), back = nv & F(-0f);
        n = V(n.x ^ back, n.y ^ back, n.z ^ back); nv = vabs(nv);

        f8 e = F(1) - clamp01((t - F(k->near)) / F(k->far - k->near));
        f8 f = mad(e * vsqrt(e), F(1 - k->dark), F(k->dark));
        f8 a = mad(n.y, F(.30f * k->amb), F(.70f * k->amb)) + nv * vsqrt(nv) * k->head, sp = f8.Zero;
        if (k->power > 0)
        {
            float* p = s->cam.p, l = s->lamp;
            v3 L = V1(l[0], l[1], l[2]);
            f8 nl = dot3(n, L), sh = keep(gt(nl, f8.Zero), lit_at(along(V1(p[0], p[1], p[2]), d, t)));
            a = mad(vmax(nl, f8.Zero) * sh, F(k->power), a);
            v3 h = unit3(add3(L, to));
            sp = sh * vpow(vmax(dot3(n, h), f8.Zero), F(k->sharp)) * k->gloss;
        }
        // something in front of it is near: black round that
        f8 rim = vmax(F(1) - vmax(f8.Zero, near - i) * t * k->halo, f8.Zero);
        f8 fr = F(1) - nv, all = f * rim, own = a_.glow * mad(f, F(.65f), F(.35f)), mine = mad(sp, F(.55f), a) * all + own, white = sp * .45f * all;
        fr = fr * fr * fr * mad(e, F(.65f), F(.35f)) * all;
        return V(mad(c.x, mine, mad(fr, F(k->rim[0]), white)), mad(c.y, mine, mad(fr, F(k->rim[1]), white)), mad(c.z, mine, mad(fr, F(k->rim[2]), white)));
    }

    // The room: floor, roof and four walls, all of them drawn with wires.
    [MethodImpl(INLINE)] static v3 room(Look* k, v3 d, f8 near, f8 down, f8 mirror, i8 who, f8* dist)
    {
        State* s = S;
        v3 c = V(vmix(F(k->sky[0]), F(k->foot[0]), down), vmix(F(k->sky[1]), F(k->foot[1]), down), vmix(F(k->sky[2]), F(k->foot[2]), down));
        *dist = f8.Zero;
        if (k->floor < -90) return c;
        float* p = s->cam.p, L = s->lamp;
        f8 big = F(1e9f), none = F(1e-6f), one = F(1), zero = f8.Zero, side = F(-0f);
        f8 zx = sel(gt(vabs(d.x), none), ((F(k->room) | (d.x & side)) - F(p[0])) / d.x, big);
        f8 zq = sel(gt(vabs(d.z), none), ((F(k->room) | (d.z & side)) - F(p[2])) / d.z, big), zw = vmin(zx, zq);
        f8 sinks = lt(d.y, zero), flat = (sel(sinks, F(k->floor), F(k->roof)) - F(p[1])) / d.y, level = both(gt(vabs(d.y), F(1e-4f)), lt(flat, zw));
        f8 floor = both(level, sinks);
        f8 t = sel(level, flat, zw);
        v3 q = along(V1(p[0], p[1], p[2]), d, t);
        f8 left = lt(zx, zq);                                   // on a wall to the side the wires count along z
        f8 u = sel(level, q.x, sel(left, q.z, q.x)), v = sel(level, q.z, q.y - F(k->floor));
        f8 field = sel(level, F(k->field), F(2 * k->field)), thick = sel(level, F(k->thick), F(2.4f * k->thick));
        f8 wide = t * vsqrt(dot3(d, d)) * (1.2f * 2 * s->tx / s->w), slant = one / vmax(vabs(d.y), F(.05f));
        f8 w = vmax(wire(u, field, thick, wide), wire(v, field, thick, sel(level, wide * slant, wide)));
        f8 b = one - vmin(one, t * sel(level, sel(floor, F(1 / k->see), F(1 / (1.7f * k->see))), F(1 / (2.4f * k->see))));
        b = b * sel(floor, b, vsqrt(b));
        f8 sh = one;
        if (any(floor) != 0 && k->power > 0) sh = sel(floor, lit_at(q), one);
        f8 g = mad(w * sel(floor, mad(sh, F(.75f), F(.25f)), one), F(k->shine), sel(floor, sh * .05f, F(.035f))) * b;
        f8 other = clamp01((F(k->reached) - dot3(q, q)) * .05f);
        c = V(mad(g, vmix(F(k->line[0]), F(k->line2[0]), other), c.x), mad(g, vmix(F(k->line[1]), F(k->line2[1]), other), c.y), mad(g, vmix(F(k->line[2]), F(k->line2[2]), other), c.z));

        f8 seen = both(floor, gt(mirror, zero));
        if (any(seen) != 0)                                     // what hangs over the floor, the higher the fainter
        {
            Skin a;
            skins(who & seen.AsInt32(), &a);
            f8 high = vmax(zero, F(k->floor - p[1]) - d.y / vmax(mirror, none));
            f8 f = keep(seen, mad(vmax(zero, dot(a.n, L, zero)), F(.55f * k->power), F(.8f * k->amb) + a.glow) * k->mirror * vexp(high * -.55f) * b);
            c = along(c, a.c, f);
        }
        *dist = t;
        return mul3(c, vmax(zero, one - near * t * (.8f * k->halo)));
    }

    public static void stage_rows(Beat* beat, Field* o, int y0, int y1)
    {
        State* s = S;
        Look* k = &s->look;
        Cam* c = &s->cam;
        int line = s->line, rays = s->rays;
        if (o->row_len != line || line > WIDEST)
        {
            for (int i = y0 * o->row_len; i < y1 * o->row_len; i++) o->r[i] = o->g[i] = o->b[i] = o->z[i] = o->m[i] = 0;
            return;
        }
        Room pad; v3* ahead = (v3*)&pad; float** r = (float**)(ahead + 2); float* weight = (float*)(r + 2 * (2 * RIM + 1)); int* n = (int*)(weight + 2 * (2 * RIM + 1));
        for (int y = y0; y < y1; y++)
        {
            for (int ray = 0; ray < rays; ray++)                // the lines round it that have anything in them; with two rays: the same ray of the rows above and below
            {
                int l = rays * y + ray, m = ray * (2 * RIM + 1);
                f8 v = F(s->ty * (1 - (2 * l + 1) / (float)(rays * o->h)));
                ahead[ray] = V(v * c->u[0] + F(c->f[0]), v * c->u[1] + F(c->f[1]), v * c->u[2] + F(c->f[2]));
                for (int j = -RIM; j <= RIM; j++)
                {
                    int q = within(l + rays * j, s->lines);
                    if (s->full[q] != 0) { r[m] = s->soft + q * line; weight[m++] = bell[j < 0 ? -j : j]; }
                }
                n[ray] = m;
            }
            f8 down = F(y / (float)o->h);
            for (int x = 0; x < line; x += 8)
            {
                v3 a = V1(0, 0, 0), e = a;
                i8 face = I(-1);
                f8 t = f8.Zero, m = t, on = t;                  // the first ray says what the sample is made of, if it meets anything at all
                for (int ray = 0; ray < rays; ray++)
                {
                    int l = rays * y + ray, here = l * line + x;
                    bool known = l < s->lines;
                    f8 u = steps8((2 * x + 1 + (rays == 1 ? 0 : ray - .5f)) * s->tx / s->w - s->tx, 2 * s->tx / s->w);      // where the ray goes through the sample
                    v3 d = V(mad(u, F(c->r[0]), ahead[ray].x), mad(u, F(c->r[1]), ahead[ray].y), mad(u, F(c->r[2]), ahead[ray].z));
                    f8 i = f8.Zero, below = i, near = load(s->over_it + x), far = i;
                    if (!known) here = 0;
                    else { i = load(s->view.z + here); near += F(s->beside[l]); if (s->mirror != 0) below = load(s->under.z + here); }
                    f8 hits = gt(i, f8.Zero);
                    i8 who = Avx.LoadVector256(s->view.who + here);
                    uint solid_ = any(hits);
                    // Inside a face the second ray sees what the first one saw: only edges need two.
                    if (solid_ == 255 && any(Vector256.Equals(face, who).AsSingle()) == 255) { a = add3(a, e); continue; }
                    for (int j = ray * (2 * RIM + 1); j < n[ray]; j++) near = mad(load(r[j] + x), F(weight[j]), near);
                    if (solid_ != 255) e = room(k, d, near, down, below, Avx.LoadVector256(s->under.who + here), &far);
                    f8 made = keep(gt(far, f8.Zero), F(M_WIRE)), first = gt(t, f8.Zero);
                    if (solid_ != 0)
                    {
                        f8 z = F(1) / vmax(i, F(1e-6f));
                        e = sel3(hits, solid(k, d, i, z, near, who & hits.AsInt32()), e);
                        if (solid_ == 255) face = who;
                        far = sel(hits, z, far); made = sel(hits, F(M_WALL), made);
                    }
                    a = add3(a, e);
                    t = sel(first, t, far); m = sel(first, m, made); on = sel(first, on, hits);
                }
                // Colours a little stronger than they are; what loses its colour goes towards ice, not towards grey.
                f8 grey = (a.x * .3f + a.y * .59f + a.z * .11f) * -.15f, loud = F(k->expo / rays);
                int at = y * line + x;
                store(o->r + at, vmax(f8.Zero, mad(a.x, F(1.15f), grey * .30f)) * loud);
                store(o->g + at, vmax(f8.Zero, mad(a.y, F(1.15f), grey * .95f)) * loud);
                store(o->b + at, vmax(f8.Zero, mad(a.z, F(1.15f), grey * 1.75f)) * loud);
                store(o->z + at, keep(on, t));                  // the room counts as empty sky: a calm ground of small letters
                store(o->m + at, m);
            }
        }
    }
}
