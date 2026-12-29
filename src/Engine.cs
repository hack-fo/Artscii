// Engine.cs - light into letters. A scene gives 3 x 5 samples of light for every letter cell; this file makes the picture of it.
// The C# side of engine.c and letters.asm, same names, and the same picture for the same light.
//
//   1  scene->rows()   the light, one row of cells at a time, on all cores
//   2  choose()        a letter, an ink and a ground colour for every cell
//   3  the glow        what is really bright is blurred over the cells, twice: tight and wide
//   4  set_row()       the letters sharp at full resolution, with the glow in and between them
//
// Only the last step touches every pixel of the screen. The first two run right after each other on the same row, while it is in the cache.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

[SkipLocalsInit]
static unsafe partial class Engine
{
    const MethodImplOptions INLINE = MethodImplOptions.AggressiveInlining, ONCE = MethodImplOptions.NoInlining;
    const int SX = 3, SY = 5, LETTERS = 95, NEAR = 5, FAR = 17, BORDER = 24, CURVE = 1024, LEVELS = 20;

    // Letters from dark to bright in twenty steps, one line for each M_... of Demo.cs: grass looks like grass and glass like glass.
    static byte* family { [MethodImpl(INLINE)] get => Text(" ....::++==x%%%OO#@@ ....::++===EEEE#HB@ ''',~;/|<vv%YVX#&WM ....-~~++==xxx$$XX# ....::++**xxooOO0@@ ...,~:;;***xxooXXX# ....::!!||[[]III##H ``````..---::::+++="u8); }

    public static int engine_turned;                                // other colours for the scene, 0..4: see light_and_choose()
    public static float engine_light = 1;                           // 0 dark .. 1 as always
#if !SMALLEST                                                       // only --bench wants to know
    public static float* step_ms;                                   // scene, choosing letters, setting letters: milliseconds of the last picture
    static float* cost;                                             // seconds for scene and letters, for every row
#endif

    static Field field;
    static nint samples;                                            // of one colour of the field
    static int width, height, cw, ch, cols, rows, line, plane;      // cell in pixels; cells; cells of a row in memory, of one colour in memory
    static byte* atlas;                                             // the pictures of the letters: ALPHABET x ch x cw
    static float* miss, curve, grain;
    static int* ramps, letter, turns, thirds;
    static byte* shape;
    static float* told, held, greys, ink, paper, lum, near, far;    // ink ...: one r, one g and one b row for every row of cells
    static float* near_x, far_x, near_y, far_y;                     // blur, measured from the corner between two cells
    static short* down, dither;
    static byte* drawn;                                             // the outlines with places instead of steps
    static Line* sign_line;                                         // the words in the corner
    static int sign_lines;
    static float* inked;                                            // how much of its cell a letter covers; how much of the light of a full cell it gives
    static float* shine;                                            // the glow at the corners of the cells: one r, one g and one b row for every line between two rows

    [MethodImpl(INLINE)] static float* floats(nint n) => (float*)mem(n * 4);

    // ------------------------------------------------------------------------------------------------ the letters
    // Draws letter c (33 = '!') w x h pixels large into cover[0..1]. Horizontal strokes are moved on to whole pixels, or small letters look soft.
    static void draw_letter(int c, int w, int h, float* cover)
    {
        byte* p = drawn;
        for (int k = 33; k < c; k++) for (int n = *p++; n > 0; n--) p += 1 + 2 * *p;
        for (int i = 0; i < w * h; i++) cover[i] = 0;
        float to_x = w / 61.65f, foot = h * .8f, to_y = h / (c >= 130 && c < 135 ? 123 : 102.4f);      // Á Í Ó Ú Ý lower, for the accent has to fit

        // The heights where the outline runs level, from the top down; each goes to the nearest line of pixels.
        Room room; float* level = (float*)&room, to = level + 24, X = level + 48, Y = X + 256;
        int levels = 0;
        byte* q = p;
        for (int n = *q++; n > 0; n--)
        {
            int m = *q++;
            for (int i = 0; i < m; i++)
            {
                if (q[2 * i + 1] != q[2 * ((i + 1) % m) + 1]) continue;
                float y = foot - (q[2 * i + 1] - 25) * to_y;
                int at = 0;
                while (at < levels && level[at] < y - .02f) at++;
                if ((at < levels && level[at] < y + .02f) || levels == 24) continue;
                for (int k = levels++; k > at; k--) level[k] = level[k - 1];
                level[at] = y;
            }
            q += 2 * m;
        }
        for (int k = 0; k < levels; k++)
        {
            to[k] = floor1(level[k] + .5f);
            if (k == 0) continue;
            float gap = level[k] - level[k - 1];
            to[k] = gap > h * .04f ? max1(to[k], to[k - 1] + max1(1, floor1(gap + .4f))) : to[k - 1];       // no stroke gets lost
        }

        for (int n = *p++; n > 0; n--)
        {
            int m = *p++;
            for (int i = 0; i < m; i++)
            {
                float y = foot - (p[2 * i + 1] - 25) * to_y;
                int k = 0;
                while (k < levels && level[k] < y) k++;
                if (k == 0 || k == levels) { if (levels > 0) { if (k > 0) k--; y += to[k] - level[k]; } }
                else y = mix1(to[k - 1], to[k], (y - level[k - 1]) / (level[k] - level[k - 1]));
                X[i] = (p[2 * i] >> 1) * to_x; Y[i] = y;
            }
            // Points off the curve are the handles of parabolas; between two handles lies a point of the curve.
            int start = 0;
            while ((p[2 * start] & 1) == 0) start++;
            float x0 = X[start], y0 = Y[start], hx = 0, hy = 0;
            bool handle = false;
            for (int i = 1; i <= m; i++)
            {
                int j = (start + i) % m;
                bool on = (p[2 * j] & 1) != 0;
                float x1 = X[j], y1 = Y[j], ex = x1, ey = y1;
                if (!on && !handle) { hx = x1; hy = y1; handle = true; continue; }
                if (!on) { ex = (hx + x1) / 2; ey = (hy + y1) / 2; }
                float ax = x0, ay = y0;
                for (int s = 1; s <= 8; s++)                        // eight straight pieces; a straight line is one piece
                {
                    float u = s / 8f, bx = ex, by = ey;
                    if (handle) { bx = mix1(mix1(x0, hx, u), mix1(hx, ex, u), u); by = mix1(mix1(y0, hy, u), mix1(hy, ey, u), u); }
                    // 16 scan lines a pixel: everything to the right of the edge is inside (going down) or outside (going up).
                    float sign = by > ay ? 1 / 16f : -1 / 16f, t0 = min1(ay, by), t1 = max1(ay, by);
                    for (int l = whole(max1(t0, 0) * 16 + .5f); l < h * 16 && (l + .5f) / 16 < t1; l++)
                    {
                        float yy = (l + .5f) / 16;
                        if (yy < t0) continue;
                        float x = max1(0, min1(w, ax + (bx - ax) * (yy - ay) / (by - ay)));
                        int c0 = whole(x);
                        float* dot = cover + (l >> 4) * w + c0;
                        x -= c0;
                        if (c0 < w) dot[0] += sign * (1 - x);
                        if (c0 + 1 < w) dot[1] += sign * x;
                    }
                    ax = bx; ay = by;
                    if (!handle) break;
                }
                x0 = ex; y0 = ey;
                handle = !on;
                if (!on) { hx = x1; hy = y1; }
            }
            p += 2 * m;
        }
        for (int y = 0; y < h; y++)
        {
            float sum = 0;
            for (int x = 0; x < w; x++, cover++) { sum += *cover; *cover = min1(1, sum < 0 ? -sum : sum); }
        }
    }

    // What does not depend on the size of the window.
    static void tables()
    {
        byte* o = outlines, p = (byte*)mem(OUTLINES), end = o + OUTLINES;
        drawn = p;
        while (o < end) for (int n = *p++ = *o++; n > 0; n--)
            {
                int m = *p++ = *o++;
                for (int x = 0, y = 0; m > 0; m--) { x = (x & 254) + *o++; *p++ = (byte)x; y += *o++; *p++ = (byte)y; }
            }

        curve = floats(3 * CURVE);
        for (int i = 0; i < CURVE; i++)
        {
            float x = (i + .5f) / (CURVE / 2); x *= x;
            float bright = 1 - exp1(-2.1f * x);
            curve[i] = pow1(bright, .72f);                          // brightness of an even area
            curve[CURVE + i] = .8f * bright;                        // brightness of a thin line in a dark cell
            curve[2 * CURVE + i] = min1(1, pow1(.13f / x, .75f));   // how much of a bright sky goes from the ground into the letters
        }

        // How much each letter covers of each of the 15 parts of its cell, and what it costs if light and letter disagree there.
        Room room; float* cover = (float*)&room, part = cover + 24 * 40;
        miss = floats(ALPHABET * 96);
        for (int g = 0; g < LETTERS; g++)
        {
            if (g > 0) draw_letter(32 + g, 24, 40, cover);
            for (int j = 0; j < 15; j++) part[j] = 0;
            for (int i = 0; g > 0 && i < 24 * 40; i++) part[i / 24 / 8 * 3 + i % 24 / 8] += cover[i] / 64;
            for (int k = 0; k < 96; k++)
            {
                float sum = 0;
                for (int j = 0; j < 5; j++)
                {
                    float c = min1(1, part[k / 32 * 5 + j] / .72f);
                    sum += (k >> j & 1) != 0 ? (1 - c) * (1 - c) : 1.25f * c * c;
                }
                miss[g * 96 + k] = sum;
            }
        }
        shape = (byte*)mem(32768 + 32);                             // four bytes at a time are read
        for (int hi = 1; hi < 32 * 32 * 32; hi++)
        {
            float best = 1e9f;
            for (int g = 1; g < LETTERS; g++)
            {
                float* e = miss + g * 96;
                if (g >= '0' - 32 && g <= '9' - 32) continue;       // a 3 in an outline looks like a misprint
                float cost = e[hi & 31] + e[32 + (hi >> 5 & 31)] + e[64 + (hi >> 10)];
                if (cost < best) { best = cost; shape[hi] = (byte)g; }
            }
        }

        ramps = (int*)mem(8 * LEVELS * 4);
        for (int i = 0; i < 8 * LEVELS; i++) ramps[i] = family[i] - 32;
        thirds = (int*)mem(48 * 4);                                 // for 24 samples of a row: which cell, which bit of the pattern
        for (int i = 0; i < 24; i++) { thirds[i] = i / 3; thirds[24 + i] = 1 << i % 3; }

        // Half a bell curve over the cells, weight in all; from the corner between two cells: 0 is the cell next to it.
        near_x = floats(4 * 32); far_x = near_x + 32; near_y = far_x + 32; far_y = near_y + 32;
        bell(near_x, NEAR, 1.01f, 1); bell(far_x, FAR, 4.35f, 1);
        bell(near_y, NEAR, .61f, .75f * .85f * .55f * 1.9f); bell(far_y, FAR, 2.61f, 1.15f * .85f * .55f * 1.9f);     // cells are taller than wide

#if !SMALLEST
        step_ms = floats(3);
#endif
        inked = floats(2 * ALPHABET);
        sign_line = (Line*)mem((SIGN_MAX + 1) * sizeof(Line));
        for (int i = 0; i < FLASHES; i++) H->flash[i] = -9;
    }
    static void bell(float* w, int n, float wide, float weight)
    {
        float sum = 0;
        for (int i = 0; i < n; i++) { w[i] = exp1(-.5f * i * i / (wide * wide)); sum += i > 0 ? 2 * w[i] : w[i]; }
        for (int i = 0; i < n; i++) w[i] = (w[i] + w[i + 1]) * .5f * weight / sum;
    }

    static bool fresh;                                              // the next picture has nothing to do with the last one

    public static void engine_init(int w, int h)
    {
        width = w; height = h;
        // About 90 letters across the shorter side: large enough to read on a phone. Always a multiple of four pixels wide.
        cw = ((w < h ? w : h) / 90 + 2) / 4 * 4;
        if (cw < 4) cw = 4;
        ch = (cw * 5 + 1) / 3;
        cols = (w + cw - 1) / cw;                                   // the last ones may stick out: the picture always reaches the edge
        rows = (h + ch - 1) / ch;

        field.cols = cols; field.rows = rows; field.sx = SX; field.sy = SY; field.w = cols * SX; field.h = rows * SY;
        samples = field.row_len * (nint)field.h + 64;               // choose() reads whole groups of eight cells, a little past the end
        field.r = floats(5 * samples); field.g = field.r + samples; field.b = field.g + samples; field.z = field.b + samples; field.m = field.z + samples;

        line = ((cols + 7) & ~7) + 2 * BORDER;                      // dark cells left and right: the blur needs no special case at the edge
        plane = line * (rows + 2 * FAR);                            // and dark rows above and below
        int cells = line * rows;
        near = floats((nint)plane * 4 * 6) + FAR * line * 3 + BORDER; far = near + 3 * plane;
        ink = far + 3 * plane; paper = ink + 3 * cells; lum = paper + 3 * cells;
        told = lum + 3 * cells; held = told + cells; grain = held + cells; greys = grain + cells;
        letter = (int*)mem(cells * 4);
        shine = floats((cells + line) * 3);
        for (int i = 0; i < cells; i++) grain[i] = (hash1(i % line, i / line) - .5f) * .06f;
        turns = (int*)mem(line * 4 * 4);                            // who may change: one half of the cells, the other half, everybody, nobody
        for (int i = 0; i < line; i++) { turns[i] = -(i / 3 & 1); turns[line + i] = ~turns[i]; turns[2 * line + i] = -1; }

#if !SMALLEST
        cost = floats(2 * rows);
#endif
        int dots = cw * ch;
        atlas = (byte*)mem(ALPHABET * dots);
        float* cover = floats(dots);
        for (int g = 1; g < ALPHABET; g++)
        {
            draw_letter(32 + g, cw, ch, cover);
            float full = 0, thin = 0;
            // The edge of a letter is blended after the tone curve; this bends it back to what it is when blended before.
            for (int i = 0; i < dots; i++)
            {
                float c = cover[i] * 2 / (1 + cover[i]);
                atlas[g * dots + i] = (byte)whole(255 * c + .5f);
                full += c; thin += c * c * (c * .3f + .7f);         // real()
            }
            inked[g] = full / dots; inked[ALPHABET + g] = thin / dots;
        }

        down = (short*)mem(ch * 32);
        for (int i = 0; i < ch * 16; i++) down[i] = (short)whole((i / 16 + .5f) / ch * 32767);
        // The last bit of every colour is a pattern, not a step: no bands in the glow. Black stays black.
        dither = (short*)mem(4 * 32);
        for (int i = 0; i < 64; i++) dither[i] = (short)(8 + Table<byte>([0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5])[i / 4] * 7);
        sign_lines = text_lines(text_sign, w / cw, true, null, sign_line);
        fresh = true;
    }
    public static void engine_first() => tables();                  // before the first engine_init(): what stays

    // ------------------------------------------------------------------------------------------------ one picture
    struct Job { public Beat* beat; public Scene* scene; public uint* @out; public int pitch, turn; }

    // The words of --sign: ordinary letters in the lower right corner, small and quiet, on black.
    [MethodImpl(INLINE)] static void sign(int y)
    {
        int l = y - height / ch + sign_lines;                       // the last whole row is the last line
        if (l < 0 || l >= sign_lines) return;
        for (int i = sign_line[l].to, x = width / cw; x > 0 && i-- > sign_line[l].from;)
        {
            letter[y * line + --x] = text_sign->letter[i];
            for (int k = 0; k < 3; k++) { ink[(3 * y + k) * line + x] = Table<float>([.45f, .25f, .68f])[k]; paper[(3 * y + k) * line + x] = 0; }
        }
    }

    static void light_and_choose(void* ctx, int y)
    {
        Job* j = (Job*)ctx;
        int stride = field.row_len, cells = y * line;
#if !SMALLEST
        double t0 = now();
#endif
        for (int i = 0; i < stride * SY; i += 8) store(field.m + y * SY * stride + i, f8.Zero);
        Field f = field;
        for (int k = 0; k < 3; k++) (&f.r)[k] = field.r + samples * ('r' - plan_words[COLOURS + engine_turned * 4 + k] >> 3);       // r 0, g 1, b 2
        j->scene->rows(j->beat, &f, y * SY, y * SY + SY);
#if !SMALLEST
        double t1 = now();
#endif

        if (fresh) for (int i = 0; i < line; i++) { letter[cells + i] = 0; held[cells + i] = -9; }
        choose(y, turns + (j->turn < 2 ? (y / 2 + j->turn) & 1 : j->turn) * line);
        sign(y);

        // The glow, across: from here on it is known at the corners of the cells.
        Hall hall; float* tmp = (float*)&hall, @in = tmp + BORDER;
        for (int k = 0; k < 3; k++)
        {
            float* a = near + (3 * y + k) * line, b = a + 3 * plane, l = lum + (3 * y + k) * line - BORDER;
            for (int i = 0; i < line; i++) tmp[i] = i >= BORDER && i < BORDER + cols ? l[i] : 0;
            for (int x = 0; x <= cols; x += 8)
            {
                f8 n = f8.Zero, w = n;
                for (int i = 0; i < FAR; i++)
                {
                    f8 two = load(@in + x + i) + load(@in + x - 1 - i);
                    w = mad(two, F(far_x[i]), w);
                    if (i < NEAR) n = mad(two, F(near_x[i]), n);
                }
                store(a + x, n);
                store(b + x, w);
            }
        }
#if !SMALLEST
        cost[2 * y] = (float)(t1 - t0); cost[2 * y + 1] = (float)(now() - t1);
#endif
    }

    // ---- one row of cells: light in, letters and colours out; eight cells at a time, three samples in a row belong to one cell
    // Of 24 numbers the first of every three. 0 3 6 stand in the first register, 9 12 15 in the second, 18 21 in the third.
    [MethodImpl(INLINE)] static f8 firsts(f8 a, f8 b, f8 c) => Avx2.PermuteVar8x32(Avx.Blend(Avx.Blend(a, b, 0x92), c, 0x24), Vector256.Create(0, 3, 6, 1, 4, 7, 2, 5));
    [MethodImpl(INLINE)] static f8 sum3(float* p) => load(p) + load(p + 1) + load(p + 2);
    [MethodImpl(INLINE)] static f8 max3(f8 a, f8 b, f8 c) => vmax(vmax(a, b), c);
    [MethodImpl(INLINE)] static f8 far_from(f8 a, float* p) => vabs(a - load(p));
    [MethodImpl(INLINE)] static f8 look(float* table, i8 at) => Avx2.GatherVector256(table, at, 4);
    // Three curves of CURVE steps over sqrt(light)
    static f8 bent(int which, f8 light) => look(curve + which * CURVE, Avx2.ConvertToVector256Int32WithTruncation(vmin(Vector256.Sqrt(light) * (CURVE / 2f), F(CURVE - 1))));
    static f8 fits(i8 g, i8 pattern)                                // how badly letter g fits the pattern: three numbers to be added
    {
        float* m = miss;
        g = (g << 5) + (g << 6);
        return look(m, g + (pattern & I(31))) + look(m + 32, g + ((pattern >>> 5) & I(31))) + look(m + 64, g + (pattern >>> 10));
    }

    static void choose(int y, int* turn)
    {
        int n = field.row_len, cells = y * line, next = line;
        nint apart = samples;
        float* p = field.r + y * SY * n;
        int* old = letter + cells;
        float* t_ = told + cells, h_ = held + cells, i_ = ink + 3 * cells, p_ = paper + 3 * cells, l_ = lum + 3 * cells, noise_ = grain + cells;
        Room room; f8* sum = (f8*)&room; float* L = (float*)(sum + 8), column = L + 5 * 24;
        f8 one = F(1), zero = f8.Zero;
        for (int left = cols; left > 0; left -= 8)
        {
            // The light of the 15 samples: sums, brightest, darkest, and what of it lies behind everything (z = 0); first down the columns
            for (int x = 0; x < 24; x += 8)
            {
                f8 R = zero, G = zero, B = zero, T = zero, none = zero, bR = zero, bG = zero, bB = zero, hi = zero, fam = zero, lo = F(1e9f);
                float* q = p + x;
                for (int j = 0; j < 5 * 24; j += 24, q += n)
                {
                    f8 r = load(q), g = load(q + apart), b = load(q + 2 * apart), l = mad(r, F(.32f), mad(g, F(.56f), mad(b, F(.12f), max3(r, g, b) * .10f)));
                    store(L + j + x, l);
                    R += r; G += g; B += b; T += l;
                    lo = vmin(lo, l);
                    fam = sel(gt(l, hi), load(q + 4 * apart), fam);
                    hi = vmax(l, hi);
                    f8 behind = Vector256.Equals(load(q + 3 * apart), zero);
                    none += behind & one; bR += behind & r; bG += behind & g; bB += behind & b;
                }
                float* c = column + x;
                store(c, R); store(c + 32, G); store(c + 64, B); store(c + 96, T); store(c + 128, bR); store(c + 160, bG); store(c + 192, bB); store(c + 224, none);
                store(c + 256, lo); store(c + 288, hi); store(c + 320, fam);
            }
            // and then three columns are one cell
            for (int k = 0; k < 8; k++) { float* c = column + 32 * k; sum[k] = firsts(sum3(c), sum3(c + 8), sum3(c + 16)); }
            f8 low = firsts(min_of(column + 256), min_of(column + 264), min_of(column + 272));
            f8 top = firsts(max_of(column + 288), max_of(column + 296), max_of(column + 304));
            f8 kind = firsts(kind_of(column + 288), kind_of(column + 296), kind_of(column + 304));

            f8 r_ = sum[0] * (1 / 15f), g_ = sum[1] * (1 / 15f), b_ = sum[2] * (1 / 15f), big = vmax(max3(r_, g_, b_), F(1e-4f)), empty = sum[7];
            f8 tone = bent(0, sum[3] * (1 / 15f)), sky = Vector256.Equals(empty, F(15));
            i8 was = Avx.LoadVector256(old), had = Vector256.GreaterThan(was, i8.Zero);

            // an even area: a letter as dense as it is bright; the brightness it is chosen for lags a little
            f8 keeps = load(h_);
            keeps = sel(lt(vabs(tone - keeps), sel(sky, F(.028f), F(.10f))), keeps, tone);
            i8 f = Avx2.ConvertToVector256Int32WithTruncation(kind);
            f += Vector256.Equals(f, i8.Zero) & sky.AsInt32() & I(7);           // the empty sky has its own family
            f = (f << 4) + (f << 2) + Avx2.ConvertToVector256Int32WithTruncation(vmin(vmax((keeps + load(noise_)) * LEVELS, zero), F(LEVELS - 1)));
            i8 choice = Avx2.GatherVector256(ramps, f, 4);

            // An outline or a wire runs through the cell: the letter whose shape is closest. The old one stays while it does nearly as well.
            f8 edge = ((gt(empty, one) & lt(empty, F(13))) | gt(top - low, (top + F(.03f)) * .80f)) & gt(top, F(.10f));
            edge = but(edge, but(sky, Vector256.Equals(kind, F(M_WIRE))));      // in the empty sky only where it is a wire
            if (any(edge) != 0)
            {
                tone = sel(edge, vmax(tone, bent(1, top)), tone);
                keeps = sel(edge, tone, keeps);
                f8 cut = mad(top - low, F(.42f), low);
                for (int x = 0; x < 24; x += 8)
                {
                    f8 at = Avx2.PermuteVar8x32(cut, Avx.LoadVector256(thirds + x));
                    i8 bits = i8.Zero;
                    for (int j = 4 * 24; j >= 0; j -= 24) bits = (bits << 3) | (gt(load(L + j + x), at).AsInt32() & Avx.LoadVector256(thirds + 24 + x));
                    Avx.Store((int*)column + x, bits);
                }
                i8 pattern = firsts(or_of(column), or_of(column + 8), or_of(column + 16)).AsInt32();
                i8 best = Avx2.GatherVector256((int*)shape, pattern, 1) & I(255);
                best = pick(lt(fits(was, pattern) - fits(best, pattern), F(7.5f)).AsInt32() & had, was, best);
                choice = pick(edge.AsInt32(), best, choice);
            }
            store(h_, keeps);

            // Ink for the letter, a darker shade of it for the ground. The empty sky is mostly ground: calm behind everything.
            f8 k_ = sel(sky, F(1.9f) - vmax((tone - F(.5f)) * 1.2f, zero), mad(tone, F(1.22f), F(.14f)) / big), lift = sel(sky, F(.006f), tone * .04f);
            f8 ir = mad(r_, k_, lift), ig = mad(g_, k_, lift), ib = mad(b_, k_, lift);
            k_ = sel(sky, bent(2, big) * .80f, F(.30f));
            // where sky shows through, its ground goes on
            f8 part = one / vmax(empty, one), more = but(bent(2, max3(sum[4], sum[5], sum[6]) * part) * .80f * part, sky);
            f8 pr = vmax(r_ * k_, sum[4] * more), pg = vmax(g_ * k_, sum[5] * more), pb = vmax(b_ * k_, sum[6] * more);
            k_ = F(.55f) / vmax(max3(pr, pg, pb), F(.55f));         // never brighter than that
            pr *= k_; pg *= k_; pb *= k_;

            // Letters take turns to change, unless the light has jumped; and colours do not change for nothing.
            f8 then = load(t_);
            choice = pick(but(lt(vabs(tone - then), F(.30f)) & had.AsSingle(), Avx.LoadVector256(turn).AsSingle()).AsInt32(), was, choice);
            Avx.Store(old, choice);
            f8 stays = Vector256.Equals(choice, was).AsSingle(), calm = sel(sky, F(.25f), one);
            store(t_, sel(stays, then, tone));
            stays &= lt(max3(far_from(ir, i_), far_from(ig, i_ + next), far_from(ib, i_ + 2 * next)), mad(max3(ir, ig, ib), F(.10f), F(.02f)) * calm)
                   & lt(max3(far_from(pr, p_), far_from(pg, p_ + next), far_from(pb, p_ + 2 * next)), mad(max3(pr, pg, pb), F(.08f), F(.004f)) * calm);
            set3(i_, next, ir, ig, ib, stays); set3(p_, next, pr, pg, pb, stays);

            // Only what is really bright glows.
            k_ = vmin(vmax(big - F(.42f), zero) * sel(sky, F(.55f), one), F(2.2f)) / big;
            store(l_, r_ * k_); store(l_ + next, g_ * k_); store(l_ + 2 * next, b_ * k_);

            p += 24; old += 8; turn += 8; t_ += 8; h_ += 8; i_ += 8; p_ += 8; l_ += 8; noise_ += 8;
        }
    }
    [MethodImpl(INLINE)] static f8 min_of(float* c) => vmin(vmin(load(c), load(c + 1)), load(c + 2));
    [MethodImpl(INLINE)] static f8 max_of(float* c) => max3(load(c), load(c + 1), load(c + 2));
    [MethodImpl(INLINE)] static f8 or_of(float* c) => load(c) | load(c + 1) | load(c + 2);
    [MethodImpl(ONCE)] static f8 kind_of(float* c)                // what the brightest of three is made of; that stands 32 further on
    {
        f8 a = load(c), b = load(c + 1);
        return sel(gt(load(c + 2), vmax(a, b)), load(c + 34), sel(gt(b, a), load(c + 33), load(c + 32)));
    }
    [MethodImpl(INLINE)] static i8 pick(i8 m, i8 yes, i8 no) => sel(m.AsSingle(), yes.AsSingle(), no.AsSingle()).AsInt32();
    static void set3(float* p, int next, f8 r, f8 g, f8 b, f8 stays)
    {
        store(p, sel(stays, load(p), r)); store(p + next, sel(stays, load(p + next), g)); store(p + 2 * next, sel(stays, load(p + 2 * next), b));
    }

    // The tone curve: linear light 0..infinity to the 255 steps of the screen, times 128.
    static float dim, brake;                                        // see hold(): engine_light times the brake
    [MethodImpl(INLINE)] static f8 tone(f8 t) { t = t * dim; return vmin(t * mad(t, F(.0625f), F(1)) / (t + F(1)), F(1)) * (254.5f * 128); }

    // ---- never more than three flashes a second, whatever a scene does and whatever song plays
    // The picture is cut into 4 x 7 fields, and once more into 8 x 14. A flash: within 1/15 s a quarter of the large ones, or of the small ones,
    // more gain a tenth of full light than lose as much. Three in the last second: until the first of them is a second old, the light is held
    // just below the next one.
    const int SMALL = 112, FIELDS = SMALL + 28, FLASHES = 3;        // the small ones, then the large ones
    const float RISE = .10f, SURE = .0125f;                         // SURE: fields_() is off against the pixels on the screen by .008 at most in a large field; in a small one by .014, one time in 1,000 more
    struct Held
    {
        public float was, lit;
        public fixed float flash[2 * FLASHES], rose[FIELDS], fell[FIELDS];          // when: three of the small fields, three of the large ones; a field, by a tenth
        public fixed float lo[FIELDS], hi[FIELDS];                  // what a field was since then
        public fixed sbyte up[FIELDS];                              // 2: it rose. 1: perhaps; on the screen it may be a little less, and can still do it. -1: perhaps it fell
    }
    static Held flashes;
    public static float waited;                                     // seconds since the last picture, by the clock of the computer; 0: test switches, as many as in the music
    static Held* H => at(ref flashes);

    static void glow_down(void* _, int y)                           // the glow on the line above row y
    {
        nint to_far = 3 * plane, row = 3 * line;
        for (int k = 0; k < 3; k++) for (int x = 0; x <= cols; x += 8)
            {
                f8 s = f8.Zero;
                float* dn = near + (3 * y + k) * line + x, up = dn - row;
                for (int i = 0; i < 11; i++, dn += row, up -= row)  // far_y is nearly nothing after that
                {
                    s = mad(load(up + to_far) + load(dn + to_far), F(far_y[i]), s);
                    if (i < NEAR) s = mad(load(up) + load(dn), F(near_y[i]), s);
                }
                store(shine + (3 * y + k) * line + x, s);
            }
    }

    // How much light a screen gives for a colour, both 0..1: a third-degree curve, nowhere more than .003 off the one of the sRGB standard.
    [MethodImpl(INLINE)] static f8 real(f8 c) => c * c * mad(c, F(.3f), F(.7f));

    static void fields_(float* v)                                   // light of the fields, 0..1, as the screen will show them with this `dim`
    {
        for (int y = 0; y < rows; y++) for (int x = 0; x < cols; x += 8)            // of the cells
            {
                i8 g = Avx.LoadVector256(letter + y * line + x);
                f8 full = look(inked, g), thin = look(inked + ALPHABET, g), grey = f8.Zero;
                for (int k = 0; k < 3; k++)
                {
                    int at = (3 * y + k) * line + x;
                    float* up = shine + at, dn = up + 3 * line;
                    f8 glow = (load(up) + load(up + 1) + load(dn) + load(dn + 1)) * .25f;
                    f8 lo = load(paper + at) * 1.9f + glow, a = tone(lo) * (1 / 32640f), b = tone(lo + load(ink + at) * 1.9f + glow) * (1 / 32640f);
                    f8 cover = mad(full - thin, 2 * a / (a + b + F(1e-9f)), thin);       // the edges of a letter: how much they give depends on the ground
                    a = real(a);
                    grey = mad(mad(real(b) - a, cover, a), F(Table<float>([.2126f, .7152f, .0722f])[k]), grey);
                }
                store(greys + y * line + x, grey);
            }
        float w = width / (8f * cw), h = height / (14f * ch);       // size of a small field in cells
        for (int f = 0; f < SMALL; f++)
        {
            float x0 = f % 8 * w, x1 = x0 + w, y0 = f / 8 * h, y1 = y0 + h;
            f8 sum = f8.Zero;
            for (int y = whole(y0); y < y1 - .01f; y++) for (int x = whole(x0) & ~7; x < x1; x += 8)
                {
                    f8 i = steps8(x, 1), part = vmax(vmin(i + F(1), F(x1)) - vmax(i, F(x0)), f8.Zero) * (min1(y + 1, y1) - max1(y, y0));      // of a cell in this field
                    sum = mad(load(greys + y * line + x), part, sum);
                }
            v[f] = Vector256.Sum(sum) / w / h;
        }
        for (int f = 0; f < FIELDS - SMALL; f++)
        {
            float* a = v + f / 4 * 16 + f % 4 * 2;
            v[SMALL + f] = (a[0] + a[1] + a[8] + a[9]) / 4;
        }
    }

    [MethodImpl(INLINE)] static bool rises(Held* s, int f, float x) => s->up[f] < 2 && x - s->lo[f] >= RISE - SURE && (s->up[f] < 1 || x > s->hi[f]);

    static void hold(float t)
    {
        Held* s = H;
        Room room; float* v = (float*)&room;
        float since = t - s->was, real = waited;
        if (brake == 0) { brake = 1; since = -9; }                  // the first picture of all: nothing was before
        dim = engine_light * brake;
        if (since == 0) return;                                     // paused
        if (real == 0) real = since < 0 || since > 1 ? .015f : since;
        if (since < 0 || since - real > .05f)                       // a key, another song, the music begins again: what was a moment ago still is
        {
            for (int i = 0; i < 2 * (FLASHES + FIELDS); i++) s->flash[i] += since - real;       // and rose and fell, right behind it
            since = real;
        }
        s->was = t;
        bool fast = since < .0145f;                                 // more than 69 pictures a second: more chances to go over the limit
        float lit, step = 1;
        int flash;                                                  // 1: this picture is one in the small fields. 2: in the large ones
        // The light comes back slowly, or that would be a flash itself: by a tenth in 1/18 s, on every screen.
        for (brake = min1(1, brake * (1 + 1.8f * min1(since, .05f))); ; brake *= step)
        {
            dim = engine_light * brake;
            fields_(v);
            lit = 0; flash = 0;
            bool over = false;
            for (int k = 0; k < 2; k++)
            {
                int from = k * SMALL, to = k == 0 ? SMALL : FIELDS, quarter = (to - from) / 4, fallen = 0, most = 0;
                float* last = s->flash + k * FLASHES;
                for (int f = from; f < to; f++)                     // fallen: fields that lost light since the last flash, or perhaps lost again what it gave them
                {
                    lit += v[f];
                    if (s->fell[f] > last[FLASHES - 1] || (s->up[f] < 0 && s->rose[f] > last[FLASHES - 1] - .07f)) fallen++;
                }
                bool same = t - last[FLASHES - 1] < .065f && fallen < quarter;       // the last flash is still coming up; longer than `ago`, or it would count twice
                bool full = !same && t - last[0] < 1.06f;          // that was the last one for now
                for (float ago = .008f; ago < .07f; ago += .0185f)  // what falls at the same time counts against it
                {
                    int n = 0;
                    for (int f = from; f < to; f++)
                    {
                        if (rises(s, f, v[f]) || t - s->rose[f] < ago) n++;
                        if (s->hi[f] - v[f] >= RISE + SURE && ((s->up[f] & 1) == 0 || t - s->fell[f] < ago)) n--;
                    }
                    if (n > most) most = n;
                }
                if (most >= quarter && !same) flash |= 1 << k;
                if (full && most >= quarter - quarter / 7 + (fast ? 1 : 0)) over = true;
            }
            if (over && !(brake < .3f && lit <= s->lit))            // a black picture is worse than a flash
            {
                if (step == 1) step = fast ? .774f : .9f;           // .774: five of the small steps at once
                continue;
            }
            if (step > .8f) break;
            brake /= step; step = .95f;                             // back again, and down in small steps
        }
        s->lit = lit;
        for (int k = 0; k < 2; k++) if ((flash >> k & 1) != 0)
            {
                float* last = s->flash + k * FLASHES;
                last[0] = last[1]; last[1] = last[2]; last[2] = t;
                // The next pictures come so soon that they still see this flash: what is gone again does not make another one
                if (fast) for (int f = k * SMALL; f < (k == 0 ? SMALL : FIELDS); f++) if (s->up[f] < 0) s->rose[f] = s->fell[f] = -9;
            }
        for (int f = 0; f < FIELDS; f++)
        {
            float x = v[f];
            if (rises(s, f, x))
            {
                s->up[f] = 1; s->rose[f] = t; s->hi[f] = x;
                if (x - s->lo[f] >= RISE + SURE) { s->up[f] = 2; s->lo[f] = x; }
            }
            else if (s->up[f] >= 0 && s->hi[f] - x >= RISE - SURE)
            {
                if (s->up[f] == 1) s->fell[f] = -9; else { s->fell[f] = t; s->lo[f] = x; }
                s->up[f] = -1;
            }
            s->lo[f] = min1(s->lo[f], x); s->hi[f] = max1(s->hi[f], x);
        }
    }

    // b g r 0 of one row of colours
    [MethodImpl(INLINE)] static f4 bgr(float* p) => Vector128.Create(p[2 * line], p[line], p[0], 0);
    [MethodImpl(INLINE)] static f8 twice(f4 a) => Avx.InsertVector128(a.ToVector256Unsafe(), a, 1);

    static void set_row(void* ctx, int y)
    {
        Job* j = (Job*)ctx;
        // For every cell: ground and letter colour at its four corners after the tone curve, as start and step of a line of pixels, above
        // (16 numbers: ground b g r 0, letter - ground b g r 0, step of the ground, step of letter - ground), and how all that changes to the lower edge.
        short* light = stackalloc short[(cols + 1) * 32 + 16];
        light = (short*)(((nint)light + 31) & ~31);
        f8 step = F(1f / cw);
        for (int x = 0; x < cols; x++)
        {
            int at = 3 * y * line + x;
            f8 ground = twice(bgr(paper + at)) * 1.9f, both_ = ground + twice(bgr(ink + at)) * 1.9f;
            Vector256<short> above = default;
            for (int e = 0; e < 2; e++)
            {
                float* s = shine + at + 3 * e * line;               // the glow along the upper and the lower edge of the row
                f8 glow = Avx.InsertVector128(bgr(s).ToVector256Unsafe(), bgr(s + 1), 1);       // left corner, right corner
                f8 lo = tone(ground + glow), hi = tone(both_ + glow + glow) - lo;
                f8 l0 = Avx.Permute2x128(lo, lo, 0x00), l1 = (Avx.Permute2x128(lo, lo, 0x11) - l0) * step;
                f8 h0 = Avx.Permute2x128(hi, hi, 0x00), h1 = (Avx.Permute2x128(hi, hi, 0x11) - h0) * step;
                l0 = mad(l1, F(.5f), l0); h0 = mad(h1, F(.5f), h0);
                var edge = Avx2.PackSignedSaturate(Avx.ConvertToVector256Int32(Avx.Blend(l0, l1, 0xf0)), Avx.ConvertToVector256Int32(Avx.Blend(h0, h1, 0xf0)));
                Avx.Store(light + x * 32 + 16 * e, edge - above);
                above = edge;
            }
        }

        int cells = width / cw, over = width - cells * cw, lines = height - y * ch;
        if (lines > ch) lines = ch;
        uint* o = j->@out + (nint)(y * ch) * j->pitch;
        letters_set(o, j->pitch, y, 0, cells, lines, light);
        if (over > 0)                                               // the last cell sticks out of the picture
        {
            uint* cell = stackalloc uint[cw * ch];
            letters_set(cell, cw, y, cells, 1, lines, light + cells * 32);
            for (int l = 0; l < lines; l++) for (int x = 0; x < over; x++) o[l * j->pitch + cells * cw + x] = cell[l * cw + x];
        }
    }

    // The hot loop: `lines` lines of pixels through `cells` cells. Ground + (letter - ground) * cover, both blended between the corners of the cell.
    // 16-bit numbers, 128 = one step of the screen. The memory of the graphics driver likes to be written once, from left to right, and never read.
    static void letters_set(uint* o, int pitch, int y, int first, int cells, int lines, short* light)
    {
        var spread = Vector256.Create(0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3, 3, 3, 3).AsByte();
        var across = Vector256.Create(0, 0, 0x00010001, 0x00010001, 0x00020002, 0x00020002, 0x00030003, 0x00030003).AsInt16();
        int fours = cw / 4, dots = cw * ch;
        int* which = letter + y * line + first;
        for (int l = 0; l < lines; l++, o += pitch)
        {
            var far = Avx.LoadVector256(down + l * 16);             // how far down in the cell
            var dots4 = Avx.LoadVector256(dither + ((y * ch + l) & 3) * 16);
            byte* to = (byte*)o, letters = atlas + l * cw;
            short* t = light;
            for (int c = 0; c < cells; c++, t += 32)
            {
                // at this line: ground, letter - ground, and their steps from pixel to pixel
                var v = (Avx.LoadVector256(t) + Avx2.MultiplyHighRoundScale(Avx.LoadVector256(t + 16), far)).AsInt64();
                var lo_ = Avx2.Permute4x64(v, 0xaa).AsInt16(); var up_ = Avx2.Permute4x64(v, 0xff).AsInt16();
                var lo = Avx2.Permute4x64(v, 0x00).AsInt16() + lo_ * across + dots4; var up = Avx2.Permute4x64(v, 0x55).AsInt16() + up_ * across;
                lo_ <<= 2; up_ <<= 2;
                int* cover = (int*)(letters + which[c] * dots);
                for (int i = fours; i > 0; i--, cover++, to += 16)
                {
                    var a = Avx2.Shuffle(Vector256.Create(*cover).AsByte(), spread).AsUInt16();
                    var q = (Avx2.MultiplyHigh(a, up.AsUInt16()).AsInt16() + lo) >>> 7;
                    Sse2.Store(to, Sse2.PackUnsignedSaturate(q.GetLower(), q.GetUpper()));
                    lo += lo_; up += up_;
                }
            }
        }
    }

    static Scene* last;
    static float then;
    static int tick;
    [MethodImpl(INLINE)] public static void engine_draw(Beat* beat, Scene* scene, uint* bgra, int pitch)
    {
        // Letters may change thirty times a second, one half of the cells and then the other, however fast the screen is: that keeps the picture calm.
        int now_ = whole(beat->t * 30);
        if (scene != last || beat->t < then || beat->t > then + .3f) fresh = true;
        Job j;
        j.beat = beat; j.scene = scene; j.@out = bgra; j.pitch = pitch; j.turn = fresh ? 2 : now_ == tick ? 3 : now_ & 1;
        last = scene; then = beat->t; tick = now_;

#if !SMALLEST
        double t0 = now();
#endif
        scene->frame(beat, cols, rows, (float)(cols * cw) / (rows * ch));
#if !SMALLEST
        double t1 = now();
#endif
        par_for(rows, &light_and_choose, &j);
        par_for(rows + 1, &glow_down, null);
        hold(beat->t);
#if !SMALLEST
        double t2 = now();
#endif
        par_for(rows, &set_row, &j);
        fresh = false;
#if !SMALLEST
        double t3 = now();
        float a = 0, b = 1e-9f;                                     // both halves of the first pass ran on all cores: share its time between them
        for (int y = 0; y < rows; y++) { a += cost[2 * y]; b += cost[2 * y + 1]; }
        a /= a + b;
        step_ms[0] = (float)((t1 - t0) + (t2 - t1) * a) * 1000;
        step_ms[1] = (float)((t2 - t1) * (1 - a)) * 1000;
        step_ms[2] = (float)(t3 - t2) * 1000;
#endif
    }
}
