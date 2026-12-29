// Mp3.cs - MPEG 1, 2 and 2.5 Layer III, after ISO 11172-3 and 13818-3.
//
// An MP3 is a row of frames of 1152 moments (576 at the low rates), cut into granules of 576. A granule holds the
// strength of 576 tones, from low to high. On the way back to sound:
//   huffman()   the bits become 576 small whole numbers, those become loudness: power 4/3, times the gain of their band
//   both_sides() middle and difference become left and right; or one channel with a direction
//   sound()     18 tones at a time become 18 moments of one of 32 bands (IMDCT), and the 32 bands become sound
//
// The last two are done the plain way, as matrices of cosines: a processor that adds up 16 products in one step does not
// need the clever short cuts, and the program gets short. All tables but the standard's own are worked out at the start.
//
// A frame does not know where it stands and may borrow bits from the frames before it. So all frames are listed first,
// and their bits put in one long row. Then every core can start anywhere: two granules earlier, and everything that
// carries over from one to the next is there.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

static unsafe partial class Decode
{
    const double PI = 3.14159265358979323846;
    const int TREES = 17, QUICK = 9, GROUP = 32, SILENCE = 8192, DELAY = 529;      // DELAY: moments the filters need until the first one comes out

    // ---- tables ------------------------------------------------------------------------------------------------------
    // Numbers come in pairs, each pair one Huffman code, then a bit for the sign of each one that is not 0.
    // quick[first 9 bits of the code] is the answer: bits 0..5 the length with signs, 6..11 where the sign of the second one
    // is, 12..17 where that of the first one is, 18..21 the second number, 22..25 the first. Bit 30: 15 stands for more, some
    // bits follow. Bit 31: the code is longer, and what is above is the number of the first leaf it can be. A leaf is the
    // code (left in the upper half) and the answer. Out come the numbers to the power of 4/3, with their signs.
    static float* power;                                                    // [8208]
    static ulong* leaf;                                                     // [1600]
    static uint* quick;                                                     // [TREES][512]
    static float* back, wave, window;                                       // [2][4][18][64]  [16][64]  [16][32]
    static byte* band;                                                      // [7][35] widths: 22 long bands, 13 short ones

    static void tables()
    {
        if (power != null) return;
        power = (float*)mem(8208 * 4); leaf = (ulong*)mem(1600 * 8); quick = (uint*)mem(TREES * 512 * 4);
        back = (float*)mem(2 * 4 * 18 * 64 * 4); wave = (float*)mem(16 * 64 * 4); window = (float*)mem(16 * 32 * 4); band = (byte*)mem(7 * 35);
        byte* sides = Table<byte>([2, 3, 3, 4, 4, 6, 6, 6, 8, 8, 8, 16, 16, 16, 16, 1, 1]);     // x is below this; y too, but 0 to 15 for the fours
        sbyte* p = Table(given);
        Hall room; byte* left = (byte*)&room;
        int i, j, k, n = 0;
        left[256] = 0;
        for (k = 0; k < TREES; k++)
        {
            uint code = 0;
            int length = 0, x, y, side = sides[k], high = side > 1 ? side : 16;
            for (i = 0, j = 2 * 15 * 15; j >= 0; j--) for (y = high; y-- > 0;) for (x = 0; x < side; x++) if (x * x + y * y == j) left[i++] = (byte)(x << 4 | y);
            do
            {
                length += *p;
                i = p++[LEAVES];
                y = left[i];
                for (; i < 256; i++) left[i] = left[i + 1];
                x = y >> 4; y &= 15;
                int second = length + (x != 0 ? 1 : 0), more = k > 12 && k < 15 && (x == 15 || y == 15) ? 1 : 0;
                uint answer = (uint)(second + (y != 0 ? 1 : 0) + (second << 6) + (length << 12) + (y << 18) + (x << 22) + (more << 30));
                leaf[n] = (ulong)code << 32 | answer;
                for (i = (int)(code + (1u << (32 - QUICK)) - 1 >> (32 - QUICK)); i < 1 << QUICK; i++) quick[k * 512 + i] = length > QUICK ? 1u << 31 | (uint)n : answer;
                n++;
                code += 1u << (32 - length);
            } while (code != 0);
            leaf[n++] = ~0ul;
        }
        p += LEAVES;
        int value = 0, d1 = -1, d2 = 1;                                     // the window, mirrored in the middle
        for (i = 0; i <= 256; i++)
        {
            float x = value * (1 / 65536f);
            window[i] = (i & 64) != 0 ? -x : x;
            window[512 - i & 511] = (512 - i & 64) != 0 ? -x : x;
            value += d1; d1 += d2;
            if (i < 254) d2 += *p++;
        }
        for (k = n = 0; k < 7; k++) for (i = j = 0; i < 35; i++)
        {
            int last = i == 21 ? 576 : i == 34 ? 192 : 0;
            j += band[k * 35 + i] = (byte)(last != 0 ? last - j : 2 * (n += *p++));
            if (last != 0) j = 0;
        }
        double root = 1;
        for (i = 1; i < 8207; i++)
        {
            for (k = 0; k < 8; k++) root += (i / (root * root) - root) / 3; // the cube root, after Newton
            power[i] = (float)(i * root);
        }
        for (k = 0; k < 4; k++) for (j = 0; j < 18; j++) for (i = 0; i < 36; i++)
        {
            // k: 0 = long, 1 = from long to short, 2 = three short ones, 3 = from short to long
            double w = 0;
            int m = k == 3 ? 35 - i : i, at = i - 6 - 6 * (j % 3);
            if (k != 2) w = (k == 0 || m < 18 ? sin(PI / 36 * (m + .5)) : m < 24 ? 1 : m < 30 ? sin(PI / 12 * (m - 18 + .5)) : 0) * cos(PI / 72 * (2 * i + 19) * (2 * j + 1));
            else if (at >= 0 && at < 12) w = sin(PI / 12 * (at + .5)) * cos(PI / 24 * (2 * at + 7) * (2 * (j / 3) + 1));
            float* to = back + (k * 18 + j) * 64 + i + (i > 17 ? 14 : 0);
            to[0] = (float)w;
            to[4 * 18 * 64] = (float)((i & 1) != 0 ? -w : w);               // the filter bank wants every other band turned round in time
        }
        for (j = 0; j < 16; j++) for (i = 0; i < 64; i++) wave[j * 64 + i] = (float)cos(PI / 64 * ((16 + i) * (2 * j + 1)));
    }

    // ---- the loops where the time goes ---------------------------------------------------------------------------------
    // n pairs of numbers from the bits. The place in the bits is kept as in rice(), Flac.cs. No branch asks whether a number
    // is 0: that would be guessed wrong all the time. A 0 may get a sign, it does no harm.
    static void pairs(Bits* b, float* to, int n, uint* quick, int more)
    {
        byte* p = b->data + (b->pos >> 3);
        ulong w = next64(p) << (int)(b->pos & 7);
        int have = 56 - (int)(b->pos & 7);
        uint* pow = (uint*)power;
        p += 7;
        for (; n > 0; n--, to += 2)
        {
            w |= next64(p) >> have;
            p += (63 - have) >> 3;
            have |= 56;
            uint e = quick[w >> (64 - QUICK)];
            if (e >> 31 != 0)                                               // the code is longer than 9 bits: go through the leaves, they are sorted
            {
                ulong* l = leaf + (e & 0xffff);
                while ((w | 0xffffffff) > l[1]) l++;
                e = (uint)*l;
            }
            if (e >> 30 == 0)
            {
                ((uint*)to)[0] = pow[e >> 22 & 15] | (uint)(w << (int)(e >> 12) >> 63) << 31;
                ((uint*)to)[1] = pow[e >> 18 & 15] | (uint)(w << (int)(e >> 6) >> 63) << 31;
                w <<= (int)e;
                have -= (int)(e & 63);
                continue;
            }
            w <<= (int)(e >> 12);                                           // 15 is 15 plus some bits
            have -= (int)(e >> 12 & 63);
            for (int i = 0; i < 2; i++, e <<= 4)
            {
                uint v = e >> 22 & 15;
                if (v == 15) { v += (uint)(w >> 1 >> (63 - more)); w <<= more; have -= more; }
                ((uint*)to)[i] = pow[v] | (v != 0 ? (uint)(w >> 63) << 31 : 0);
                if (v != 0) { w <<= 1; have--; }
            }
        }
        b->pos = (nint)(p - b->data) * 8 - have;
    }

    // 64 sums of `rows` products: two numbers from x (then two `step` floats further on..) times a row of 64: 1st, 2nd, 1st,
    // 2nd.. Eight sums of eight, because a processor starts two of these every step and needs four steps for each.
    static void mix(float* sum, float* x, int step, float* row, int rows)
    {
        f8 a = f8.Zero, b = a, c = a, d = a, e = a, f = a, g = a, h = a;
        for (; rows > 0; rows--, row += 64, x += step)
        {
            f8 v = Avx2.BroadcastScalarToVector256((long*)x).AsSingle();
            a = mad(v, load(row), a); b = mad(v, load(row + 8), b); c = mad(v, load(row + 16), c); d = mad(v, load(row + 24), d);
            e = mad(v, load(row + 32), e); f = mad(v, load(row + 40), f); g = mad(v, load(row + 48), g); h = mad(v, load(row + 56), h);
        }
        store(sum, a); store(sum + 8, b); store(sum + 16, c); store(sum + 24, d);
        store(sum + 32, e); store(sum + 40, f); store(sum + 48, g); store(sum + 56, h);
    }

    // 32 moments of sound out of the last 16 rows of 64, v = the newest: from the 1st row the left half, from the 2nd the right..
    [MethodImpl(INLINE)] static void fold(float* to, float* v)
    {
        f8 a = f8.Zero, b = a, c = a, d = a;
        float* w = window;
        for (int i = 0; i < 16; i++, w += 32, v += (i & 1) != 0 ? -32 : -96)
        {
            a = mad(load(v), load(w), a); b = mad(load(v + 8), load(w + 8), b); c = mad(load(v + 16), load(w + 16), c); d = mad(load(v + 24), load(w + 24), d);
        }
        store(to, a); store(to + 8, b); store(to + 16, c); store(to + 24, d);
    }

    // ---- one granule ----------------------------------------------------------------------------------------------------
    struct Head { public uint at, bits; }                                   // of a frame: where in the file; where in the row of bits
    struct Music
    {
        public byte* file, row, band;
        public Head* head;
        public float* pcm;
        public long skip, total;
        public int count, low, size;                                        // low: MPEG 2, one granule a frame; size: 576 or 1152
    }
    struct Part                                                             // one channel of a granule
    {
        public int kind, mixed, fine, longs, bands, start;                  // so many of the bands are long; the first tone of the others
        public fixed byte width[40], scale[40], none[40];                   // none: the value of scale that means "no direction"
        public fixed float x[576 + 8], over[32 * 24], v[33 * 64], pcm[576];
    }

    struct Two { Part a, b; }

    [MethodImpl(INLINE)] static float quarter(int e)                                             // 2 to the power of e / 4
    {
        float* root = Table<float>([1, 1.1892071f, 1.4142136f, 1.6817928f]);
        int two = (127 + (e >> 2)) << 23;
        return root[e & 3] * *(float*)&two;
    }

    static byte* slen { [MethodImpl(INLINE)] get => Table<byte>([0, 1, 2, 3, 48, 17, 18, 19, 33, 34, 35, 49, 50, 51, 66, 67]); } // MPEG 1: the length in the first bands * 16 + in the last ones
    static byte* bends { [MethodImpl(INLINE)] get => Table<byte>([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 3, 3, 3, 2, 0]); }
    static byte* which => Table<byte>([                             // which of the trees a table number means, + 16 * how many more bits follow a 15; 255 = all is 0
        255, 0, 1, 2, 255, 3, 4, 5, 6, 7, 8, 9, 10, 11, 255, 12, 29, 45, 61, 77, 109, 141, 173, 221, 78, 94, 110, 126, 142, 158, 190, 222]);
    static byte* many => Table<byte>([                              // MPEG 2: how many scales have the 1st, 2nd.. length; long, short, mixed bands
        6, 5, 5, 5,   9, 9, 9, 9,    6, 9, 9, 9,        6, 5, 7, 3,  9, 9, 12, 6,   6, 9, 12, 6,
        11, 10, 0, 0, 18, 18, 0, 0,  15, 18, 0, 0,      7, 7, 7, 0,  12, 12, 12, 0, 6, 15, 12, 0,
        6, 6, 6, 3,   12, 9, 9, 6,   6, 12, 9, 6,       8, 8, 5, 0,  15, 12, 9, 0,  6, 18, 9, 0]);
    static byte* digits => Table<byte>([5, 4, 4, 5, 4, 1, 3, 1, 1, 6, 6, 1, 4, 4, 1, 3, 1, 1]);
    static short* ranges => Table<short>([0, 400, 500, 0, 180, 244, 0]); // of `code`, each with another way to cut it up

    // Reads one channel: `side` stands at its description, `b` at its bits.
    static void huffman(Music* m, Bits* side, Bits* b, Part* p, int again, bool right)
    {
        float* x = p->x;
        int bits = (int)get(side, 12), count = 2 * (int)get(side, 9), gain = (int)get(side, 8) - 210, code = (int)get(side, m->low != 0 ? 9 : 4);
        Pad room; int* table = (int*)&room, end = table + 3, less = end + 3, size = less + 3;
        int i, j, k, n, first = 8, second = 22;
        nint last = b->pos + bits;
        if (count > 576) count = 576;
        for (i = 0; i < 3; i++) { table[i] = less[i] = 0; end[i] = 576; }
        p->kind = p->mixed = 0;
        if (get(side, 1) != 0)
        {
            p->kind = (int)get(side, 2);
            p->mixed = (int)get(side, 1);
            for (i = 0; i < 2; i++) table[i] = (int)get(side, 5);
            for (i = 0; i < 3; i++) less[i] = 8 * (int)get(side, 3);
        }
        else
        {
            for (i = 0; i < 3; i++) table[i] = (int)get(side, 5);
            first = (int)get(side, 4) + 1; second = first + (int)get(side, 3) + 1;
        }
        for (i = n = 0; i < 22; n += m->band[i++])
        {
            if (i == first) end[0] = n;
            if (i == second) end[1] = n;
        }
        if (p->kind == 2) end[0] = 9 * m->band[22];
        int bend = m->low != 0 ? 0 : (int)get(side, 1), step = 1 + (int)get(side, 1), fours = 15 + (int)get(side, 1);

        // the bands: 22 long ones, or 13 short ones for each of three moments, or a few long and then short ones
        p->longs = p->kind != 2 ? 22 : p->mixed == 0 ? 0 : m->low != 0 ? 6 : 8;
        for (i = p->start = 0; i < p->longs; i++) p->start += p->width[i] = m->band[i];
        if (p->kind == 2) for (j = 9 * p->mixed; j < 39; j++) p->width[i++] = m->band[22 + j / 3];
        p->bands = i;

        // the scale of every band, in four groups with a length each
        int line = 0;
        if (m->low != 0)
        {
            if (right) { p->fine = code & 1; code >>= 1; line = 3; }        // the right channel holds directions, no loudness
            while (line % 3 < 2 && code >= ranges[line + 1]) line++;
            code -= ranges[line];
            bend = line == 2 ? 1 : 0;
            for (i = 3; i > 0; i--) { int d = digits[3 * line + i - 1]; size[i] = code % d; code /= d; }
            size[0] = code;
        }
        else { size[0] = size[1] = slen[code] >> 4; size[2] = size[3] = slen[code] & 15; }
        for (i = k = 0; k < 4; k++)
        {
            bool same = (again >> (3 - k) & 1) != 0 && p->kind != 2;        // the second granule may use the scales of the first
            n = many[12 * line + 4 * (p->kind != 2 ? 0 : 1 + p->mixed) + k] + (m->low == 0 && k == 0 && p->kind == 2 ? 2 * p->mixed : 0);
            for (; n-- > 0; i++)
            {
                if (!same) p->scale[i] = (byte)get(b, size[k]);
                p->none[i] = (byte)(m->low == 0 ? 7 : size[k] == 0 ? 255 : (1 << size[k]) - 1);
            }
        }
        for (; i < 40; i++) { p->scale[i] = 0; p->none[i] = 7; }

        // the numbers: pairs from up to three tables, then fours of 0 and 1
        zero(x, 576 * 4);
        for (i = k = 0; k < 3; k++)
        {
            int until = end[k] < count ? end[k] : count, tree = which[table[k]];
            if (until <= i) continue;
            if (tree < 255) pairs(b, x + i, (until - i) / 2, quick + (tree & 15) * 512, tree >> 4);
            i = until;
        }
        for (; i < 573 && b->pos < last; i += 4)
        {
            ulong w = peek(b);
            uint e = quick[fours * 512 + (int)(w >> (64 - QUICK))];
            int used = (int)(e >> 12 & 63);
            for (k = 0; k < 4; k++) if ((e >> (21 - k) & 1) != 0) x[i + k] = w << used++ >> 63 != 0 ? -1 : 1;
            b->pos += used;
            if (b->pos > last) zero(x + i, 4 * 4);                          // these were not meant any more
        }
        b->pos = last;

        for (i = 0; i < p->bands; i++)                                      // the gain of every band
        {
            int e = p->scale[i], low = 0;
            if (i < p->longs) e += bend != 0 ? bends[i] : 0; else low = less[(i - p->longs) % 3];
            float g = quarter(gain - low - (e << step));
            for (n = p->width[i]; n-- > 0;) *x++ *= g;
        }
    }

    // joint: 1 = above what the right channel holds, one channel and a direction for every band; 2 = middle and difference
    static void both_sides(Music* m, Part* s, int joint)
    {
        float* parts = Table<float>([0, .21132487f, .3660254f, .5f, .6339746f, .78867513f, 1]);  // tan(way * 15 degrees) = l / r, and l + r = 1
        Part* p = s + 1;
        int at = 576, heard = 0, step = p->longs == p->bands ? 1 : 3;       // heard: bit 0..2 = the right channel has something at this short moment
        for (int i = p->bands; i-- > 0;)
        {
            int n = p->width[i], moment = i < p->longs ? 7 : 1 << (i - p->longs) % 3, from = i < p->bands - step ? i : i - step, way = p->scale[from];
            at -= n;
            float l = .70710678f, r = l;
            float* x = s->x + at, y = p->x + at;
            for (int k = 0; k < n; k++) if (y[k] != 0) heard |= moment;
            if ((joint & 1) != 0 && (heard & moment) == 0 && (m->low != 0 ? way != p->none[from] : way < 7))
            {
                if (m->low == 0) { l = parts[way]; r = 1 - l; }
                else
                {
                    float g = quarter(-(way + 1 >> 1 << p->fine));
                    l = (way & 1) != 0 ? g : 1; r = (way & 1) != 0 ? 1 : g;
                }
            }
            else if ((joint & 2) == 0) continue;
            for (int k = 0; k < n; k++)
            {
                float a = x[k], b = y[k] * .70710678f;
                x[k] = a * l + b;
                y[k] = a * r - b;
            }
        }
    }

    static float* keeps => Table<float>([0.857492926f, 0.881741997f, 0.949628649f, 0.983314592f, 0.995517816f, 0.999160558f, 0.999899195f, 0.999993155f]);
    static float* leaks => Table<float>([-0.514495755f, -0.471731969f, -0.313377454f, -0.1819132f, -0.0945741925f, -0.0409655829f, -0.0141985686f, -0.00369997467f]);

    static void sound(Part* p)
    {
        Hall room; float* x = p->x, line = (float*)&room, both = line + 32 * 24, sorted = both + 16 * 48, sum = sorted + 576, twice = sum + 64, to = sorted;
        int i, j, k;
        // short: the same tone at three moments goes side by side
        for (i = p->longs; i < p->bands; i += 3) for (k = 0; k < p->width[i]; k++, to += 3)
            for (j = 0; j < 3; j++) to[j] = x[p->start + (int)(to - sorted) - 2 * k + j * p->width[i]];
        for (i = 0; sorted + i < to; i++) x[p->start + i] = sorted[i];
        for (i = 1; i < (p->kind != 2 ? 32 : p->longs != 0 ? 2 : 1); i++)   // neighbouring bands leak into each other: undo it
            for (k = 0; k < 8; k++)
            {
                float* up = x + 18 * i - 1 - k, down = x + 18 * i + k;
                float a = *up, b = *down;
                *up = a * keeps[k] - b * leaks[k];
                *down = b * keeps[k] + a * leaks[k];
            }
        for (i = 0; i < 32; i++)
        {
            for (k = 0; k < 18; k++) twice[2 * k] = twice[2 * k + 1] = x[18 * i + k];
            mix(sum, twice, 2, back + ((i & 1) * 4 + (p->mixed != 0 && i < 2 ? 0 : p->kind)) * 18 * 64, 18);
            float* over = p->over + 24 * i;
            for (k = 0; k < 24; k += 8)                                     // half of it came with the last granule, half is still to come
            {
                store(line + 24 * i + k, load(sum + k) + load(over + k));
                store(over + k, load(sum + 32 + k));
            }
        }
        // The cosines of band 31 - i are those of band i, every other one negative. So half the rows will do: with the sum
        // of the two bands and with their difference.
        for (i = 0; i < 16; i++) for (k = 0; k < 24; k += 8)
        {
            f8 a = load(line + 24 * i + k), b = load(line + 24 * (31 - i) + k);
            f8 add = Avx2.Permute4x64((a + b).AsInt64(), 0xd8).AsSingle();  // unpack works on the two halves of a register by themselves
            f8 sub = Avx2.Permute4x64((a - b).AsInt64(), 0xd8).AsSingle();
            store(both + 48 * i + 2 * k, Avx.UnpackLow(add, sub));
            store(both + 48 * i + 2 * k + 8, Avx.UnpackHigh(add, sub));
        }
        float* v = p->v;                                                    // the filter bank looks 16 steps back
        for (i = 0; i < 15 * 64; i += 8) store(v + i, load(v + 18 * 64 + i));
        for (i = 0; i < 18; i++)
        {
            mix(v + (15 + i) * 64, both + 2 * i, 48, wave, 16);
            fold(p->pcm + 32 * i, v + (15 + i) * 64);
        }
    }

    // ---- all of them ------------------------------------------------------------------------------------------------------
    static void group(void* ctx, int number)
    {
        Music* m = (Music*)ctx;
        Two room; Part* s = (Part*)&room;                                   // left, right
        zero(s, sizeof(Two));
        int first = number * GROUP, f = first - 1 - m->low;
        for (f = f < 0 ? 0 : f; f < first + GROUP && f < m->count; f++)
        {
            byte* h = m->file + m->head[f].at;
            int channels = h[3] >> 6 == 3 ? 1 : 2, joint = h[3] >> 6 == 1 ? h[3] >> 4 & 3 : 0;
            Bits side, b;
            side.data = h + ((h[1] & 1) != 0 ? 4 : 6); side.bytes = 64; side.pos = 0;
            b.data = m->row; b.bytes = (nint)m->head[m->count].bits + SILENCE;
            long begin = (long)m->head[f].bits - get(&side, m->low != 0 ? 8 : 9);
            get(&side, m->low != 0 ? channels : channels == 1 ? 5 : 3);
            int again = m->low != 0 ? 0 : (int)get(&side, 4 * channels);
            b.pos = (nint)begin * 8;
            for (int g = 0; g < m->size; g += 576)
            {
                for (int c = 0; c < channels; c++)
                {
                    if (begin >= 0) { huffman(m, &side, &b, s + c, g != 0 ? again >> (4 * (channels - 1 - c)) : 0, (joint & 1) != 0 && c != 0); continue; }
                    for (int k = 0; k < 2; k++)                             // it borrows bits from a frame that is not there
                    {
                        zero(s[k].x, 576 * 4);
                        s[k].kind = s[k].mixed = s[k].longs = s[k].bands = s[k].start = 0;
                    }
                    joint = 0;
                }
                if (joint != 0) both_sides(m, s, joint);
                for (int c = 0; c < channels; c++) sound(s + c);
                if (f < first) continue;                                    // only to warm up
                long at = (long)f * m->size + g - m->skip;
                float* l = s->pcm, r = s[channels - 1].pcm;
                for (int i = 0; i < 576; i++, at++) if (at >= 0 && at < m->total) { m->pcm[2 * at] = l[i]; m->pcm[2 * at + 1] = r[i]; }
            }
        }
    }

    const uint KIND = 0xfffe0c00;                                           // what is the same in the head of every frame: version, layer, rate
    static uint head(byte* p) => (uint)(next64(p) >> 32);
    // 0 to 2 = 44100, 48000, 32000, then the same for half (MPEG 2) and a quarter (2.5) of it.
    static int which_rate(uint h) => (int)(h >> 10 & 3) + 3 * (2 - (int)((h >> 19 & 3) + 1 >> 1));
    static int hertz(int r) => (r % 3 == 0 ? 44100 : r % 3 == 1 ? 48000 : 32000) >> r / 3;
    static byte* speeds { [MethodImpl(INLINE)] get => Table<byte>([0, 8, 10, 12, 14, 16, 20, 24, 28, 32, 40, 48, 56, 64, 80, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20, 0]); }

    // The length of the frame at byte `at`, if there is one, of the kind `like` (0 = any), and n more behind it: the pattern may
    // stand anywhere by chance, but not three times in a row.
    static int frame_size(byte* file, nint bytes, nint at, uint like, int n)
    {
        if (at + 4 >= bytes) return 0;
        uint h = head(file + at);
        if ((h & 0xffe60000) != 0xffe20000 || (h >> 19 & 3) == 1 || (h >> 10 & 3) == 3 || (like != 0 && (h & KIND) != like)) return 0;
        int size = speeds[(int)((~h >> 19 & 1) * 16 + (h >> 12 & 15))] * 576000;
        if (size == 0) return 0;
        size = size / hertz(which_rate(h)) + (int)(h >> 9 & 1);
        return n != 0 && frame_size(file, bytes, at + size, h & KIND, n - 1) == 0 ? 0 : size;
    }

    static bool decode_mp3(byte* file, nint bytes, float** stereo, long* frames, int* rate)
    {
        Music m = default;
        if (bytes >> 31 != 0) return false;
        byte* row = (byte*)take(bytes * 2 + SILENCE + 64);                  // the bits of all frames without the heads; then the list of frames
        if (row == null) return false;
        Head* list = (Head*)(row + (bytes + SILENCE + 7 & ~7));
        nint at = 0, filled = 0, seen = 0, end = 0;
        uint h = 0;
        int late = 0, early = 0;
        bool known = false, first = true;
        m.file = file; m.row = row; m.head = list;
        while (at + 4 < bytes)
        {
            int size = frame_size(file, bytes, at, h & KIND, known ? 0 : 2);
            if (size == 0 || at + size > bytes) { known = false; at++; continue; }
            byte* p = file + at;
            h = head(p);
            at += size;
            known = true;
            m.low = (int)(~h >> 19 & 1);
            bool one = (h >> 6 & 3) == 3;
            int side = 4 + (m.low != 0 ? one ? 9 : 17 : one ? 17 : 32);
            if (first)
            {
                // The first frame of many files is none: it tells how many follow and what the encoder has put before and
                // after the music to fill up the first and the last frame.
                uint name = head(p + side), flags = p[side + 7];
                first = false;
                if (name == 0x58696e67 || name == 0x496e666f)               // "Xing", "Info"
                {
                    byte* q = p + side + 8 + ((flags & 1) + (flags >> 1 & 1) + (flags >> 3 & 1)) * 4 + (flags & 4) * 25;
                    if (q + 24 <= p + size && q[0] == 'L')                  // "LAME", or "Lavf", "Lavc"
                    {
                        int both = (int)(head(q + 21) >> 8);
                        late = (both >> 12) + DELAY; early = both & 4095;
                    }
                    continue;
                }
                if (head(p + 36) == 0x56425249) continue;                   // "VBRI"
            }
            side += (h >> 16 & 1) != 0 ? 0 : 2;                             // a checksum
            list[m.count].at = (uint)(p - file);
            list[m.count++].bits = (uint)filled;
            seen += size;
            end = at;
            while (side < size) row[filled++] = p[side++];
        }
        list[m.count].bits = (uint)filled;                                  // a song, if from the first to the last frame at least a quarter is frames: around them may lie pictures of any size
        int r = which_rate(h);
        *rate = hertz(r);
        m.size = 1152 >> m.low;
        m.skip = late;
        m.total = (long)m.count * m.size - m.skip - (early > DELAY ? early - DELAY : 0);
        if (seen > (end - (nint)list[0].at) / 4 && m.total > 0 && m.total <= LONGEST && (m.pcm = (float*)take((nint)m.total * 8)) != null)
        {
            tables();
            m.band = band + 35 * (r == 8 ? 6 : r > 5 ? 5 : r);
            in_order(pieces(m.count, GROUP), &group, &m, m.pcm, m.total, *rate);
        }
        give(row);
        *stereo = m.pcm;
        *frames = m.total;
        return m.pcm != null;
    }
}
