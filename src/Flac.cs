// Flac.cs - FLAC, after RFC 9639.
//
// The music comes in frames of some 4096 samples that know nothing of each other. The file does not say where they begin,
// but a frame starts with 14 fixed bits, has a checksum over its first bytes and one over all of it. So every core takes a
// stretch of the file, looks for the first frame that begins in there and goes on from frame to frame.
//   A frame tells how far each sample is from a guess, and the guess is a weighted sum of the samples before it. The
// differences (2, -3 written as 4, 5: the lowest bit is the sign) are each a row of zeros, a 1 and k bits.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

static unsafe partial class Decode
{
    const int PIECE = 1 << 18;                                              // bytes for one core at a time
    // A guess is a row of pairs, left and right: by how many bits the sum is moved, 36 weights with the one for the newest
    // sample first, and how many bits were left out at the bottom.
    const int WEIGHTS = 2, WASTE = 74, GUESS = 76;
    struct Guesses { public fixed long at[2 * GUESS]; }

    struct Flac { public byte* file; public nint bytes, start; public float* pcm; public long total, block; public int bits; }

    // ---- checksums --------------------------------------------------------------------------------------------------
    // The remainder of a division of polynomials: the bits of the data by x^16 + x^15 + x^2 + 1, eight bytes at a time.
    // crc[256 * i + b] = what a byte b is worth when i more bytes follow it.
    static ushort* crc;

    static uint crc_bytes(byte* p, nint n, uint c, uint by)                 // bit by bit
    {
        for (; n > 0; n--)
        {
            c ^= (uint)*p++ << 8;
            for (int i = 0; i < 8; i++) c = c << 1 ^ ((c & 0x8000) != 0 ? 0x10000 | by : 0);
        }
        return c;
    }
    [MethodImpl(ONCE)] static void crc_table()
    {
        if (crc != null) return;
        crc = (ushort*)mem(8 * 256 * 2);
        for (int i = 0; i < 256; i++) { byte b = (byte)i; crc[i] = (ushort)crc_bytes(&b, 1, 0, 0x8005); }
        for (int i = 256; i < 8 * 256; i++) crc[i] = (ushort)(crc[i - 256] << 8 ^ crc[crc[i - 256] >> 8]);
    }
    static uint crc16(byte* p, nint n)
    {
        uint c = 0;
        ushort* t = crc;
        for (; n >= 8; n -= 8, p += 8)
            c = (uint)(t[7 * 256 + (p[0] ^ c >> 8)] ^ t[6 * 256 + (p[1] ^ c & 255)] ^ t[5 * 256 + p[2]] ^ t[4 * 256 + p[3]]
                     ^ t[3 * 256 + p[4]] ^ t[2 * 256 + p[5]] ^ t[256 + p[6]] ^ t[p[7]]);
        for (; n > 0; n--) c = c << 8 & 0xff00 ^ t[c >> 8 ^ *p++];
        return c;
    }

    // ---- the differences --------------------------------------------------------------------------------------------
    // One number out of w; changes nothing and says no if there are not enough bits.
    [MethodImpl(INLINE)]
    static bool number(ref ulong w, ref int have, ref int* to, int step, int k)
    {
        int z = zeros(w), used = z + k + 1;
        if (used > have) return false;
        have -= used;
        *to = (int)(w << z >> (63 - k)) + ((z - 1) << k);                   // the 1 and the k bits after it, plus the zeros but one
        w <<= used;
        to += step;
        return true;
    }

    // The next n numbers go to `to`. w holds the next bits, the first one on top, and `have` says how many of them are
    // counted. Eight bytes are read at once, but p only moves on by the whole ones that fit; the bits beyond are there
    // already and later get written over with themselves. One filling is enough for two numbers of music with 24 bits.
    // If the file ends before, the place is beyond its end afterwards, that is all.
    static void rice(Bits* b, int* to, int step, int n, int k)
    {
        byte* last = b->data + b->bytes + 8;                                // no reading from beyond here
        while (n > 0)
        {
            if (b->pos > b->bytes * 8) return;
            byte* p = b->data + (b->pos >> 3);
            ulong w = next64(p) << (int)(b->pos & 7);
            int have = 56 - (int)(b->pos & 7);
            bool stuck = false;
            p += 7;
            while (n > 0 && p <= last)
            {
                w |= next64(p) >> have;
                p += (63 - have) >> 3;
                have |= 56;
                if (stuck = !number(ref w, ref have, ref to, step, k)) break;
                if (--n > 0 && number(ref w, ref have, ref to, step, k)) n--;
            }
            b->pos = (nint)(p - b->data) * 8 - have;
            if (!stuck) continue;
            uint more = 0;                                                  // a very long row of zeros
            while (peek(b) >> 32 == 0)
            {
                if (b->pos > b->bytes * 8) return;
                b->pos += 32; more += 32;
            }
            int z = zeros(peek(b));
            b->pos += z + 1;
            *to = (int)(more + (uint)z << k | get(b, k));
            to += step; n--;
        }
    }

    // Every sample has to wait for the one before it: that is what makes this slow, not the multiplications. So left and
    // right are done side by side, and the sums are turned round: a finished sample is at once multiplied with all weights
    // and added to the sums of the samples to come. Those stand on the stack, two moments in time (left, right, left, right)
    // to a register. Only the very next sample takes the short way, through registers alone.
    [MethodImpl(INLINE)] static Vector128<long> times(Vector128<long> x, long* w) => Sse41.Multiply(x.AsInt32(), Sse2.LoadVector128(w).AsInt32());
    [MethodImpl(INLINE)] static Vector256<long> times(Vector256<long> x, long* w) => Avx2.Multiply(x.AsInt32(), Avx.LoadVector256((int*)w));

    struct Sums { public fixed long at[4 * 20]; }
    static void predict(int* s, int n, long* g, int pairs)
    {
        Sums room; long* sum = (long*)((nint)(&room) + 31 & ~31), w = g + WEIGHTS;
        for (int i = 0; i < 4 * (pairs + 1); i++) sum[i] = 0;
        Vector128<long> next = Vector128<long>.Zero;                        // the sum for the next sample
        Vector128<ulong> shift = Sse2.LoadVector128(g).AsUInt64();
        for (; ; s += 4)
        {
            Vector128<int> d = Sse2.LoadVector128(s);
            d = d >>> 1 ^ d << 31 >> 31;                                    // 0 1 2 3 4 -> 0 -1 1 -2 2
            // the first and the second sample; only the lower halves count: it does not matter what comes in on top
            Vector128<long> one = Avx2.ShiftRightLogicalVariable(next, shift) + Sse41.ConvertToVector128Int64(d.AsUInt32());
            Vector128<long> two = Avx2.ShiftRightLogicalVariable(times(one, w) + Sse2.LoadVector128(sum + 2), shift) + Sse2.UnpackHigh(d, d).AsInt64();
            Vector128<float> both = Sse.Shuffle(one.AsSingle(), two.AsSingle(), 0x88);
            if (n == 1) { Sse.StoreLow((float*)s, both); return; }
            Sse2.Store(s, both.AsInt32());
            next = times(two, w) + (times(one, w + 2) + Sse2.LoadVector128(sum + 4));
            Vector256<long> a = Vector256.Create(one, one), b = Vector256.Create(two, two);
            for (long* t = sum, c = w, end = sum + 4 * pairs; t < end; t += 4, c += 4)
                Avx.Store((int*)t, (Avx.LoadVector256((int*)(t + 4)).AsInt64() + times(a, c + 2) + times(b, c)).AsInt32());
            if ((n -= 2) == 0) return;
        }
    }

    // ---- one frame ---------------------------------------------------------------------------------------------------
    static int sign_last(int v) => v << 1 ^ v >> 31;                        // 0 -1 1 -2 2 -> 0 1 2 3 4
    [MethodImpl(ONCE)] static int get_signed(Bits* b, int n) => n != 0 ? (int)(get(b, n) << (32 - n)) >> (32 - n) : 0;

    // One channel of a frame: the first samples as they are, then how far each one is from its guess. `g` is its place
    // in the guesses for predict(). step = 0: nobody wants to hear it, only find its end.
    static bool channel(Bits* b, int* s, int step, int n, int bits, long* g, int* most)
    {
        sbyte* simple = Table<sbyte>([1, 0, 0, 0, 2, -1, 0, 0, 3, -3, 1, 0, 4, -6, 4, -1]);
        int kind = (int)get(b, 8), order, first, waste = 0, i;
        if ((kind & 1) != 0) do waste++; while (get(b, 1) == 0 && waste < bits);        // the lowest bits are all 0 and left out
        kind >>= 1;
        bits -= waste;
        order = kind == 0 ? 1 : kind == 1 ? 0 : kind >= 32 ? kind - 31 : kind - 8;
        first = kind == 1 ? n : order;
        if (kind > 63 || order < 0 || (kind < 32 && order > 4) || first > n || bits < 1) return false;
        for (i = 0; i < first; i++) s[i * step] = get_signed(b, bits);
        if (kind == 0) for (; i < n; i++) s[i * step] = 0;                  // always the same value: no difference
        if (kind >= 32)
        {
            int size = (int)get(b, 4) + 1;
            if ((g[0] = get(b, 5)) > 15) return false;
            for (i = 0; i < order; i++) g[WEIGHTS + 2 * i] = get_signed(b, size);
        }
        else for (i = 0; i < 4 && order > 0; i++) g[WEIGHTS + 2 * i] = simple[4 * order - 4 + i];

        if (kind > 1)                                                       // the differences, in 1, 2, 4.. parts with a k of their own
        {
            int five = (int)get(b, 2), parts = (int)get(b, 4), size = n >> parts, done = order;
            if (five > 1 || size << parts != n || size < order) return false;
            for (int end = size; end <= n; done = end, end += size)
            {
                int k = (int)get(b, 4 + five);
                if (k == (five != 0 ? 31 : 15))                             // written out plainly
                    for (k = (int)get(b, 5); done < end; done++) s[done * step] = sign_last(get_signed(b, k));
                else rice(b, s + done * step, step, end - done, k);
                if (b->pos > b->bytes * 8) return false;
            }
        }
        if (step != 0) for (i = first; i-- > 0;)                            // make the first ones differences, too, from a guess out of silence
        {
            long sum = 0;
            for (int j = 0; j < i && j < order; j++) sum += g[WEIGHTS + 2 * j] * s[(i - 1 - j) * step];
            s[i * step] = sign_last(s[i * step] - (int)(sum >> (int)g[0]));
        }
        g[WASTE] = waste;
        if (*most < order) *most = order;
        return b->pos <= b->bytes * 8;
    }

    // Whole numbers, left right left right.., become floats, and what two channels have in common two channels again.
    [MethodImpl(INLINE)]
    static void finish(int* s, int n, int mode, long* waste, float scale)
    {
        i8 lost = Vector256.Create((int)waste[0], (int)waste[1], (int)waste[0], (int)waste[1], (int)waste[0], (int)waste[1], (int)waste[0], (int)waste[1]);
        i8 room; int* last = (int*)&room;
        for (; n > 0; n -= 4, s += 8)
        {
            int* p = s;
            if (n < 4) { for (int i = 0; i < 2 * n; i++) last[i] = s[i]; p = last; }       // what comes after belongs to another core
            i8 x = Avx2.ShiftLeftLogicalVariable(Avx.LoadVector256(p), lost.AsUInt32()), a = Avx2.Shuffle(x, 0xa0), b = Avx2.Shuffle(x, 0xf5);
            if (mode == 0) x = a;                                                           // one channel
            if (mode == 8) x = Avx2.Blend(x, a - b, 0xaa);                                  // left and difference
            if (mode == 9) x = Avx2.Blend(x, a + b, 0x55);                                  // difference and right
            if (mode == 10) x = Avx2.Blend(a + (b + I(1) >> 1), a - (b >> 1), 0xaa);        // middle and difference
            store((float*)p, Vector256.ConvertToSingle(x) * scale);
            if (n < 4) for (int i = 0; i < 2 * n; i++) s[i] = last[i];
        }
    }

    // The frame that begins at byte `at` of the file. Returns its length, 0 if there is none. want < 0: only looks whether it
    // is a good one, and puts where it belongs and how many samples it has into spot. Otherwise it has to belong to sample
    // `want`, and goes into place. The samples are worked out as whole numbers right where the floats will stand: that saves
    // a buffer and keeps everything near.
    static nint frame(Flac* f, nint at, long want, long* spot)
    {
        byte* h = f->file + at;
        if (h[0] != 0xff || (h[1] & 0xfe) != 0xf8) return 0;
        Bits b;
        b.data = f->file; b.bytes = f->bytes; b.pos = at * 8 + 32;
        int size = h[2] >> 4, rate = h[2] & 15, mode = h[3] >> 4;
        if (size == 0 || rate == 15 || mode > 10 || (h[3] & 1) != 0) return 0;
        ulong number = get(&b, 8);                                          // written like a letter in UTF-8
        int more = zeros(~(number << 56));
        if (more == 1 || more > 7) return 0;
        for (number &= 0x7fu >> more; more > 1; more--) number = number << 6 | get(&b, 8) & 63;
        int n = size == 1 ? 192 : size < 6 ? 144 << size : size < 8 ? (int)get(&b, 8 * size - 40) + 1 : 1 << size;
        if (rate > 11) get(&b, rate == 12 ? 8 : 16);
        uint check = crc_bytes(h, (b.pos >> 3) - at, 0, 0x700) >> 8 & 255;
        if (check != get(&b, 8)) return 0;
        spot[0] = (long)((h[1] & 1) != 0 ? number : number * (ulong)f->block);      // counted in samples or in frames
        spot[1] = n;
        if (want >= 0 && (spot[0] != want || want + n > f->total)) return 0;

        int nowhere, most = 1, channels = mode < 8 ? mode + 1 : 2;
        int* to = want < 0 ? &nowhere : (int*)f->pcm + 2 * want;
        Guesses room; long* g = (long*)&room;                               // the second one for what is not heard
        zero(g, 2 * GUESS * 8);
        bool good = true;
        for (int c = 0; c < channels && good; c++)
        {
            bool heard = want >= 0 && c < 2;                                // the third and more are not
            int bits = f->bits + (mode == 9 ? c ^ 1 : mode > 7 ? c : 0);    // a difference needs one bit more
            good = channel(&b, heard ? to + c : &nowhere, heard ? 2 : 0, n, bits, g + (heard ? c : GUESS), &most);
        }
        b.pos = b.pos + 7 & ~7;
        nint end = b.pos >> 3;
        good = good && end + 2 <= f->bytes && crc16(h, end - at) == get(&b, 16);
        if (want >= 0)
        {
            if (good) predict(to, n, g, most + 1 >> 1);
            finish(to, n, mode, g + WASTE, good ? 1f / (1u << (f->bits - 1)) : 0);
        }
        return good ? end + 2 - at : 0;
    }

    // ---- all of them -------------------------------------------------------------------------------------------------
    static void flac_piece(void* ctx, int i)
    {
        Flac* f = (Flac*)ctx;
        nint at = f->start + (nint)i * PIECE, end = (nint)least(at + PIECE, f->bytes), size;
        long want = -1;
        Vector128<long> two; long* spot = (long*)&two;
        for (; at < end; at += size != 0 ? size : 1)
        {
            size = want < 0 ? 0 : frame(f, at, want, spot);
            if (size == 0 && (size = frame(f, at, -1, spot)) != 0) frame(f, at, spot[0], spot);     // found one: now for real
            want = size != 0 ? spot[0] + spot[1] : -1;
        }
    }

    [MethodImpl(INLINE)] static bool decode_flac(byte* file, nint bytes, float** stereo, long* frames, int* rate)
    {
        Flac f = default;
        nint at = 4;
        Vector128<long> two; long* spot = (long*)&two;
        f.file = file; f.bytes = bytes;
        if ((file[4] & 127) != 0) return false;                             // the first box is always the one with the numbers
        f.block = file[10] << 8 | file[11];
        *rate = (int)(next64(file + 18) >> 44);
        f.bits = (int)(next64(file + 18) >> 36 & 31) + 1;
        for (int last = 0; last == 0;)                                      // names, pictures: not needed
        {
            if (at + 4 > bytes) return false;
            last = file[at] >> 7;
            at += 4 + (file[at + 1] << 16 | file[at + 2] << 8 | file[at + 3]);
        }
        if (at >= bytes || f.bits > 24 || !usual(*rate)) return false;
        crc_table();
        f.start = at;
        for (at = bytes; at-- > f.start;) if (frame(&f, at, -1, spot) != 0) { f.total = spot[0] + spot[1]; break; }     // the last frame knows how long it is
        if (at < f.start || f.total > LONGEST || (f.pcm = (float*)take((nint)f.total * 8 + 32)) == null) return false;
        in_order(pieces(bytes - f.start, PIECE), &flac_piece, &f, f.pcm, f.total, *rate);
        *stereo = f.pcm;
        *frames = f.total;
        return true;
    }
}
