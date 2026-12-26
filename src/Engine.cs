// Engine.cs - from light to letters, in three steps. Every step is cut into rows of letters and shared by all cores.
//
//   scene     the scene fills a small field of light: 3 x 4 samples behind every letter, about 100 000 in all
//   choosing  for every cell: which letter, which ink, which paper; and what is bright enough to glow, blurred
//   setting   the letters are set sharp in full resolution, the glow is spread softly between them
//
// Stand-in for the port of the finished C engine: the steps and the hot loop are the real thing, the taste
// (families of letters, calm between pictures) is only as far as the test pattern needs it.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;

static unsafe partial class Demo
{
    const int LETTERS = 95, LEVELS = 32;                    // letters ' ' to '~'; shades
    const int REACH = 10, BELL = REACH + 1;                 // how many cells the glow reaches

    static int cw, ch;                                      // one letter in dots
    static byte* atlas;                                     // every letter as an image, 0..127, cw bytes a row
    static byte* shades;                                    // the letter for every shade of the ramp
    static byte* shapes;                                    // the letter for every on/off pattern of 3 x 4 samples
    static byte* glyph;                                     // the picture as letters
    static float* ink, paper, spill, half, glow;            // planes of cells, 3 colours each, with a margin all round
    static int pitch_c, plane_c;                            // floats from cell row to cell row, from colour to colour
    static float* bells;                                    // the glow is a narrow and a wide bell: both across, both down
    static short* dither;                                   // 4 x 4 pattern that hides the steps in dark gradients
    static Field field;

    // what the threads need to know about the picture in work
    static Beat* now_beat;
    static Scene* now_scene;
    static uint* now_bgra;
    static int now_pitch;

    static void engine_init(int width, int height)
    {
        int low = width < height ? width : height;
        cw = (low + 180) / 360 * 4;                         // 90 letters across the short side: 12 x 20 dots in full HD
        if (cw < 4) cw = 4;
        ch = (cw * 5 + 1) / 3;
        int cols = (width + cw - 1) / cw, rows = (height + ch - 1) / ch;

        field.cols = cols; field.rows = rows; field.sx = 3; field.sy = 4;
        field.w = cols * 3; field.h = rows * 4;
        nint n = field.row_len * (nint)field.h;
        field.r = (float*)mem(n * 5 * 4); field.g = field.r + n; field.b = field.g + n; field.z = field.b + n; field.m = field.z + n;

        pitch_c = (cols + 2 * REACH + 15) & ~7;
        plane_c = pitch_c * (rows + 2 * REACH);
        ink = (float*)mem(plane_c * 3 * 4); paper = (float*)mem(plane_c * 3 * 4);
        spill = (float*)mem(plane_c * 3 * 4); half = (float*)mem(plane_c * 6 * 4); glow = (float*)mem(plane_c * 3 * 4);
        glyph = (byte*)mem(cols * rows);

        bells = (float*)mem(4 * BELL * 4);
        float flat = (float)cw / ch;                        // letters are taller than wide: a round glow is flatter in cells
        bell(bells, 1.0f, 1); bell(bells + BELL, 4.0f, 1);
        bell(bells + 2 * BELL, 1.0f * flat, .64f); bell(bells + 3 * BELL, 4.0f * flat, .98f);
        dither = (short*)mem(4 * 32);
        System.ReadOnlySpan<byte> bayer = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
        for (int i = 0; i < 64; i++) dither[i] = (short)(bayer[i / 4] * 8 + 4);
        draw_letters();
    }

    static void bell(float* k, float sigma, float gain)
    {
        float sum = 0;
        for (int i = 0; i < BELL; i++) { k[i] = exp1(-.5f * i * i / (sigma * sigma)); sum += i == 0 ? k[i] : 2 * k[i]; }
        for (int i = 0; i < BELL; i++) k[i] *= gain / sum;
    }

    // ---- the letters as images ----------------------------------------------------------------------------------
    // Exact coverage: every edge adds the area to its right to the dots it touches; a running sum along the row fills it.
    static void edge(float* area, float x0, float y0, float x1, float y1)
    {
        if (y0 == y1) return;
        float dir = 1;
        if (y0 > y1) { dir = -1; float s = x0; x0 = x1; x1 = s; s = y0; y0 = y1; y1 = s; }
        float slope = (x1 - x0) / (y1 - y0), x = x0;
        if (y0 < 0) x -= y0 * slope;
        for (int y = (int)max1(0, y0); y < ch && y < y1; y++)
        {
            float dy = min1(y + 1, y1) - max1(y, y0), next = x + slope * dy, d = dir * dy;
            float a = max1(0, min1(cw, min1(x, next))), b = max1(0, min1(cw, max1(x, next)));
            float* row = area + y * (cw + 2);
            int i = (int)a, j = (int)b;
            if (i == j) { float m = (a + b) * .5f - i; row[i] += d * (1 - m); row[i + 1] += d * m; }
            else
            {
                float s = d / (b - a);                      // the edge crosses several dots of this row
                for (float at = a; i <= j; i++)
                {
                    float to = min1(i + 1, b), part = s * (to - at), m = (at + to) * .5f - i;
                    row[i] += part * (1 - m); row[i + 1] += part * m;
                    at = to;
                }
            }
            x = next;
        }
    }

    static void draw_letters()
    {
        atlas = (byte*)mem(LETTERS * cw * ch + 32);
        shades = (byte*)mem(LEVELS); shapes = (byte*)mem(4096);
        float* area = (float*)mem((cw + 2) * ch * 4), black = (float*)mem(LETTERS * 4), part = (float*)mem(LETTERS * 12 * 4);
        float scale = ch / 204.8f, foot = ch * .8f + 50 * scale;
        fixed (byte* data = outlines)
        {
            byte* p = data;
            for (int c = 1; c < LETTERS; c++)
            {
                for (int i = 0; i < (cw + 2) * ch; i++) area[i] = 0;
                for (int contours = *p++; contours > 0; contours--)
                {
                    int n = *p++;
                    byte* last = p + n * 2 - 2;
                    // Between two points off the curve lies one on it, halfway. The pen starts on such a point.
                    float x0 = (p[0] >> 1), y0 = p[1];
                    if ((p[0] & 1) == 0)
                    {
                        float back = (last[0] & 1) != 0 ? 1 : .5f;
                        x0 = mix1(x0, last[0] >> 1, back); y0 = mix1(y0, last[1], back);
                    }
                    x0 *= scale; y0 = foot - y0 * scale;
                    float px = x0, py = y0, cx = 0, cy = 0;             // pen, and the point that pulls at the curve
                    bool pull = false;
                    for (int k = 0; k <= n; k++, p += 2)
                    {
                        bool on = k == n || (p[0] & 1) != 0;
                        float x = k == n ? x0 : (p[0] >> 1) * scale, y = k == n ? y0 : foot - p[1] * scale;
                        if (pull)
                        {
                            float ex = on ? x : (cx + x) * .5f, ey = on ? y : (cy + y) * .5f, ax = px, ay = py;
                            for (int i = 1; i <= 4; i++)                // four straight pieces are round enough at this size
                            {
                                float t = i * .25f, u = 1 - t;
                                float bx = u * u * px + 2 * u * t * cx + t * t * ex, by = u * u * py + 2 * u * t * cy + t * t * ey;
                                edge(area, ax, ay, bx, by);
                                ax = bx; ay = by;
                            }
                            px = ex; py = ey;
                        }
                        else if (on) { edge(area, px, py, x, y); px = x; py = y; }
                        pull = !on; cx = x; cy = y;
                    }
                    p -= 2;
                }
                for (int y = 0; y < ch; y++)
                {
                    float sum = 0;
                    for (int x = 0; x < cw; x++)
                    {
                        sum += area[y * (cw + 2) + x];
                        float a = min1(1, sum < 0 ? -sum : sum);
                        black[c] += a / (cw * ch);
                        part[c * 12 + y * 4 / ch * 3 + x * 3 / cw] += a * 12 / (cw * ch) / .72f;
                        // Setting mixes finished colours, not light. A half covered dot must be brighter than half for that.
                        atlas[(c * ch + y) * cw + x] = (byte)(pow1(a, .65f) * 127 + .5f);
                    }
                }
            }
        }
        // the ramp: even steps of ink
        System.ReadOnlySpan<byte> family = " .-~=+*xX#$"u8;
        float most = 0;
        for (int i = 0; i < 11; i++) most = max1(most, black[family[i] - 32]);
        for (int l = 0; l < LEVELS; l++)
        {
            float want = pow1(l / (LEVELS - 1f), 1.15f) * most, best = 9;
            for (int i = l > 0 ? 1 : 0; i < 11; i++)
            {
                float d = black[family[i] - 32] - want;
                if (d * d < best) { best = d * d; shades[l] = (byte)(family[i] - 32); }
            }
        }
        // outlines: missing light costs a little less than ink where there should be none
        for (int bits = 1; bits < 4096; bits++)
        {
            float best = 99;
            for (int c = 1; c < LETTERS; c++)
            {
                float cost = 0;
                for (int i = 0; i < 12; i++) { float a = min1(1, part[c * 12 + i]); cost += (bits >> i & 1) != 0 ? (1 - a) * (1 - a) : 1.25f * a * a; }
                if (cost < best) { best = cost; shapes[bits] = (byte)c; }
            }
        }
    }

    // ---- one picture --------------------------------------------------------------------------------------------
    static void engine_draw(Beat* b, Scene* s, uint* bgra, int pitch)
    {
        now_beat = b; now_scene = s; now_bgra = bgra; now_pitch = pitch;
        double t0 = now();
        if (s->frame != null) s->frame(b, field.cols, field.rows, (float)width / height);
        par_for(field.rows, &light_row, null);
        double t1 = now();
        par_for(field.rows, &choose_row, null);
        par_for(field.rows + 2, &glow_row, null);
        double t2 = now();
        par_for(field.rows, &set_row, null);
        step_ms[0] = (float)(t1 - t0) * 1000; step_ms[1] = (float)(t2 - t1) * 1000; step_ms[2] = (float)(now() - t2) * 1000;
    }

    static void light_row(void* _, int gy)
    {
        fixed (Field* f = &field)
        {
            int n = f->row_len;
            float* m = f->m + gy * 4 * n;
            for (int x = 0; x < n * 4; x += 8) store(m + x, f8.Zero);
            now_scene->rows(now_beat, f, gy * 4, gy * 4 + 4);
        }
    }

    static void choose_row(void* _, int gy)
    {
        const int Q = 6;                                                // red, green, blue, brightness: sums; brightest, darkest
        int cols = field.cols, n = field.row_len, at = (gy + REACH) * pitch_c + REACH;
        float* r = field.r + gy * 4 * n, g = field.g + gy * 4 * n, b = field.b + gy * 4 * n;
        int wide = n + 32;
        float* light = stackalloc float[n * 4], up = stackalloc float[wide * Q];
        // four samples on top of each other
        for (int x = 0; x < n; x += 8)
        {
            f8 R = f8.Zero, G = R, B = R, S = R, top = R, low = F(1e9f);
            for (int j = 0; j < 4 * n; j += n)
            {
                f8 cr = load(r + j + x), cg = load(g + j + x), cb = load(b + j + x);
                f8 l = mad(cr, F(.32f), mad(cg, F(.56f), mad(cb, F(.12f), vmax(cr, vmax(cg, cb)) * .10f)));
                store(light + j + x, l);
                R += cr; G += cg; B += cb; S += l;
                top = vmax(top, l); low = vmin(low, l);
            }
            store(up + x, R); store(up + wide + x, G); store(up + 2 * wide + x, B); store(up + 3 * wide + x, S);
            store(up + 4 * wide + x, top); store(up + 5 * wide + x, low);
        }
        // and three next to each other: a cell; eight cells at a time
        i8 third = Vector256.Create(0, 3, 6, 9, 12, 15, 18, 21);
        float* thr = stackalloc float[8];
        int* shade = stackalloc int[8];
        for (int c = 0; c < cols; c += 8)
        {
            float* p = up + c * 3;
            f8 R = three(p, third), G = three(p + wide, third), B = three(p + 2 * wide, third), S = three(p + 3 * wide, third);
            p += 4 * wide;
            f8 top = vmax(vmax(pick(p, third), pick(p + 1, third)), pick(p + 2, third));
            p += wide;
            f8 low = vmin(vmin(pick(p, third), pick(p + 1, third)), pick(p + 2, third));
            const float expo = 1.25f;
            R *= expo / 12; G *= expo / 12; B *= expo / 12;
            f8 one = F(1), tone = vpow(one - vexp(S * (-2.1f * expo / 12)), F(.72f));
            // half light, half dark: an edge goes through this cell, the letter follows its shape
            f8 shape = both(gt((top - low) / (top + F(.03f)), F(.72f)), gt(top, F(.10f / expo)));
            tone = sel(shape, vmax(tone, (one - vexp(top * (-2.1f * expo))) * .8f), tone);
            store(thr, mad(top - low, F(.42f), low));
            Avx.Store(shade, Avx.ConvertToVector256Int32(vmin(tone, one) * (LEVELS - 1f)));

            f8 big = vmax(vmax(R, G), vmax(B, F(1e-4f))), k = mad(tone, F(1.22f), F(.14f)) / big, lift = tone * .04f;
            store(ink + at + c, mad(R, k, lift)); store(ink + plane_c + at + c, mad(G, k, lift)); store(ink + 2 * plane_c + at + c, mad(B, k, lift));
            k = vmin(F(.30f), F(.55f) / big);
            store(paper + at + c, R * k); store(paper + plane_c + at + c, G * k); store(paper + 2 * plane_c + at + c, B * k);
            k = vmin(vmax(big - F(.42f), f8.Zero), F(2.2f)) / big;
            store(spill + at + c, R * k); store(spill + plane_c + at + c, G * k); store(spill + 2 * plane_c + at + c, B * k);

            uint edges = any(shape);
            for (int i = 0; i < 8 && c + i < cols; i++)
            {
                byte letter = shades[shade[i]];
                if ((edges >> i & 1) != 0)
                {
                    float limit = thr[i];
                    float* l = light + (c + i) * 3;
                    int bits = 0;
                    for (int j = 0; j < 4; j++, l += n)
                        bits |= ((l[0] > limit ? 1 : 0) | (l[1] > limit ? 2 : 0) | (l[2] > limit ? 4 : 0)) << j * 3;
                    letter = shapes[bits];
                }
                glyph[gy * cols + c + i] = letter;
            }
        }
        // blur what glows along the row, narrow and wide
        for (int at3 = at; at3 < at + 3 * plane_c; at3 += plane_c)
        {
            float* from = spill + at3, to = half + at3;
            for (int i = cols; i < cols + 8; i++) from[i] = 0;
            for (int c = 0; c < cols; c += 8)
            {
                f8 a = load(from + c) * bells[0], w = load(from + c) * bells[BELL];
                for (int i = 1; i <= REACH; i++)
                {
                    f8 two = load(from + c - i) + load(from + c + i);
                    a = mad(two, F(bells[i]), a); w = mad(two, F(bells[BELL + i]), w);
                }
                store(to + c, a); store(to + 3 * plane_c + c, w);
            }
        }
    }
    [MethodImpl(MethodImplOptions.AggressiveInlining)] static f8 pick(float* p, i8 i) => Avx2.GatherVector256(p, i, 4);
    [MethodImpl(MethodImplOptions.AggressiveInlining)] static f8 three(float* p, i8 i) => pick(p, i) + pick(p + 1, i) + pick(p + 2, i);


    // and down the columns; -1 and rows: the glow just outside the picture, for the corners of the outer cells
    static void glow_row(void* _, int gy)
    {
        int at = (gy - 1 + REACH) * pitch_c + REACH, down = pitch_c;
        for (int at3 = at; at3 < at + 3 * plane_c; at3 += plane_c)
        {
            float* a = half + at3, w = a + 3 * plane_c, to = glow + at3;
            for (int c = -1; c < field.cols + 1; c += 8)
            {
                f8 sum = mad(load(a + c), F(bells[2 * BELL]), load(w + c) * bells[3 * BELL]);
                for (int i = 1, j = down; i < REACH; i++, j += down)
                {
                    sum = mad(load(a + c - j) + load(a + c + j), F(bells[2 * BELL + i]), sum);
                    sum = mad(load(w + c - j) + load(w + c + j), F(bells[3 * BELL + i]), sum);
                }
                store(to + c, sum);
            }
        }
    }

    // ---- setting the letters: the hot loop ----------------------------------------------------------------------
    // Two million dots, so everything that can be is done once per cell: the light in the four corners of a cell is
    // turned into finished colour there, in 16 bits. Between the corners it is mixed: down once per row, across and
    // paper -> ink for four dots at a time. `lo` is paper + glow, `up` what the ink adds to it.
    static void set_row(void* _, int gy)
    {
        int cols = field.cols, at = (gy + REACH) * pitch_c + REACH, down = pitch_c;
        // per cell 2 x 32 bytes: [lo left, lo right - left, up left, up right - left] at the top edge, and bottom - top
        byte* memory = stackalloc byte[(cols + 8) * 64 + 32 + (cols + 2) * cw * 4 + 32];
        short* cells = (short*)(((nint)memory + 31) & ~31);
        uint* line = (uint*)(cells + (cols + 8) * 32);
        f8* q = stackalloc f8[24];                                      // [top, bottom][colour][lo l, lo r, up l, up r]
        for (int c = 0; c < cols; c += 8)
        {
            for (int colour = 0; colour < 3; colour++)
            {
                int i = at + c + (2 - colour) * plane_c;                // the screen wants blue first
                f8 pa = load(paper + i) * 1.9f, on = mad(load(ink + i), F(1.9f), pa);
                float* g = glow + i;
                f8 g0 = load(g - down - 1), g1 = load(g - down), g2 = load(g - down + 1), g3 = load(g - 1), g4 = load(g), g5 = load(g + 1);
                f8* to = q + colour * 4;
                corner(to, pa, on, (g0 + g1 + g3 + g4) * (.25f * 1.9f * .55f));
                corner(to + 1, pa, on, (g1 + g2 + g4 + g5) * (.25f * 1.9f * .55f));
                g0 = load(g + down - 1); g1 = load(g + down); g2 = load(g + down + 1);
                corner(to + 12, pa, on, (g0 + g1 + g3 + g4) * (.25f * 1.9f * .55f));
                corner(to + 13, pa, on, (g1 + g2 + g4 + g5) * (.25f * 1.9f * .55f));
            }
            turn(q, cells + c * 32);
            turn(q + 12, cells + c * 32 + 16);
            for (int i = c * 32; i < (c + 8) * 32; i += 32)
                Avx.Store(cells + i + 16, Avx.LoadVector256(cells + i + 16) - Avx.LoadVector256(cells + i));
        }

        Vector256<byte> spread = Vector256.Create(-1, 0, -1, 0, -1, 0, -1, -1, -1, 1, -1, 1, -1, 1, -1, -1, -1, 2, -1, 2, -1, 2, -1, -1, -1, 3, -1, 3, -1, 3, -1, -1).AsByte();
        short* across = stackalloc short[16 * 16];                      // how far to the right each dot is, 32768 = one cell
        for (int x = 0; x < cw; x++) for (int i = 0; i < 4; i++) across[x * 4 + i] = (short)((x + .5f) / cw * 32768);
        int wide = width, high = height - gy * ch;
        if (high > ch) high = ch;
        byte* letters_of = glyph + gy * cols;
        for (int y = 0; y < high; y++)
        {
            var v = Vector256.Create((short)((y + .5f) / ch * 32768));
            var rounding = Avx.LoadVector256(dither + (y & 3) * 16);
            uint* to = line;
            short* cell = cells;
            for (int c = 0; c < cols; c++, cell += 32, to += cw)
            {
                var a = (Avx.LoadVector256(cell) + Avx2.MultiplyHighRoundScale(Avx.LoadVector256(cell + 16), v)).AsInt64();
                var lo = Avx2.Permute4x64(a, 0x00).AsInt16();
                var lod = Avx2.Permute4x64(a, 0x55).AsInt16();
                var up = Avx2.Permute4x64(a, 0xaa).AsInt16();
                var upd = Avx2.Permute4x64(a, 0xff).AsInt16();
                int* cover = (int*)(atlas + (letters_of[c] * ch + y) * cw);
                int x = 0;
                for (; x < cw - 4; x += 8)
                {
                    var one = four_dots(across + x * 4, *(cover + x / 4), lo, lod, up, upd, spread) + rounding;
                    var two = four_dots(across + x * 4 + 16, *(cover + x / 4 + 1), lo, lod, up, upd, spread) + rounding;
                    var both = Avx2.PackUnsignedSaturate(one >>> 7, two >>> 7);
                    Avx.Store((byte*)(to + x), Avx2.Permute4x64(both.AsInt64(), 0xd8).AsByte());
                }
                if (x < cw)                                             // four are left; the other four are overwritten by the next cell
                {
                    var one = (four_dots(across + x * 4, *(cover + x / 4), lo, lod, up, upd, spread) + rounding) >>> 7;
                    Avx.Store((byte*)(to + x), Avx2.Permute4x64(Avx2.PackUnsignedSaturate(one, one).AsInt64(), 0xd8).AsByte());
                }
            }
            // the finished line goes out in one stretch
            byte* o = (byte*)(now_bgra + (nint)(gy * ch + y) * now_pitch), s = (byte*)line;
            int bytes = wide * 4, k = 0;
            if (((nint)o & 31) == 77) for (; k <= bytes - 32; k += 32) Avx.StoreAlignedNonTemporal(o + k, Avx.LoadVector256(s + k));
            for (; k <= bytes - 32; k += 32) Avx.Store(o + k, Avx.LoadVector256(s + k));
            for (; k < bytes; k += 4) *(int*)(o + k) = *(int*)(s + k);
        }
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static Vector256<short> four_dots(short* across, int cover, Vector256<short> lo, Vector256<short> lod, Vector256<short> up, Vector256<short> upd, Vector256<byte> spread)
    {
        var x = Avx.LoadVector256(across);
        var a = Avx2.Shuffle(Vector256.Create(cover).AsByte(), spread).AsInt16();
        lo += Avx2.MultiplyHighRoundScale(lod, x);
        up += Avx2.MultiplyHighRoundScale(upd, x);
        return lo + Avx2.MultiplyHighRoundScale(up, a);
    }

    // light -> what the screen shows: bright things bend over gently instead of clipping. 128 steps per grey level.
    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static f8 film(f8 t) => vmin(t * mad(t, F(.0625f), F(1)) * Avx.Reciprocal(t + F(1)), F(1)) * (255 * 128f);

    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    static void corner(f8* to, f8 pa, f8 on, f8 g)
    {
        f8 lo = film(pa + g);
        to[0] = lo;
        to[2] = film(on + g * 2f) - lo;
    }

    // Eight cells, sorted by colour -> cell after cell. Left and right become left and the way from left to right.
    static void turn(f8* q, short* to)
    {
        i8 low = I(0xffff);
        i8* t = stackalloc i8[8];
        for (int i = 0; i < 4; i++)
        {
            f8 b = q[i], g = q[4 + i], r = q[8 + i];
            if ((i & 1) != 0) { b -= q[i - 1]; g -= q[4 + i - 1]; r -= q[8 + i - 1]; }
            i8 bg = (Avx.ConvertToVector256Int32(b) & low) | (Avx.ConvertToVector256Int32(g) << 16), rx = (Avx.ConvertToVector256Int32(r) & low) | I(i == 0 ? 255 * 128 << 16 : 0);
            t[i * 2] = Avx2.UnpackLow(bg, rx); t[i * 2 + 1] = Avx2.UnpackHigh(bg, rx);
        }
        for (int i = 0; i < 2; i++)                                     // cells 0 1 4 5, then 2 3 6 7
        {
            var a = Avx2.UnpackLow(t[i].AsInt64(), t[i + 2].AsInt64()); var b = Avx2.UnpackLow(t[i + 4].AsInt64(), t[i + 6].AsInt64());
            var c = Avx2.UnpackHigh(t[i].AsInt64(), t[i + 2].AsInt64()); var d = Avx2.UnpackHigh(t[i + 4].AsInt64(), t[i + 6].AsInt64());
            Avx.Store(to + i * 64, Avx2.Permute2x128(a, b, 0x20).AsInt16());
            Avx.Store(to + i * 64 + 32, Avx2.Permute2x128(c, d, 0x20).AsInt16());
            Avx.Store(to + i * 64 + 128, Avx2.Permute2x128(a, b, 0x31).AsInt16());
            Avx.Store(to + i * 64 + 160, Avx2.Permute2x128(c, d, 0x31).AsInt16());
        }
    }
}
