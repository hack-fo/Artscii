// Model.cs - the guessers of the packer and the arithmetic coder. docs/PRESS.md
//
// The packer guesses the next bit, notes how surprised it is, and learns. The unpacker (Unpacker.cs) has to make the very same
// guesses, so every number here comes out exactly as there: float arithmetic step by step in the same order, no fused steps.
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;

static unsafe class Model
{
    // N guessers. Each looks at some of sixteen bytes (its mask) and counts what came next the last times it saw the same.
    // Four more say always the same. All answers are weighed and added; which weights count depends on four of these bytes.
    //
    //   0..6   the last seven bytes, 6 = the last one               bits 0..6 of a mask
    //   7      this byte as far as it is known                      never in a mask: every guesser takes it in at the end
    //   8..11  field, opcode, ModRM, prefix of this instruction     bits 8..11
    //   12..15 opcode, ModRM, prefix of the one before, and the opcode before that
    // For data 8 is the place inside a group of four bytes, 9..15 are 0.
    public const int N = 16, SETS = 4, W = N + 4, FIRST_SET = 5;
    public static int bits;
    public static float doubt = .1536f, learn = .0009f, weight = .2f;
    public static uint prime = 0x2F0B4C47;
    public static readonly ushort[] masks = [                   // 16 for the code, 16 for the data. They stand at the start of the file: "MZ" and 0x40, 0 are fixed
        0x5a4d, 0x0300, 0x0158, 0x0120, 0x3a20, 0x1307, 0x0140, 0x4b00, 0x9b00, 0x002c, 0x1300, 0x0110, 0x2540, 0x0100, 0x2500, 0x0160,
        0x0160, 0x0140, 0x0020, 0x0060, 0x0002, 0x0008, 0x007b, 0x0130, 0x0100, 0x0024, 0x004c, 0x0028, 0x0078, 0x0050, 0x0040, 0x0000];

    public static uint Bits(float f) => BitConverter.SingleToUInt32Bits(f);
    public static float Float(uint i) => BitConverter.UInt32BitsToSingle(i);

    // The bits of a float, read as a whole number, are nearly its logarithm: 2^23 for every doubling, 1.0 is ONE.
    const float ONE = 1065353216f;
    static float Log(uint bits) => (float)(int)bits - ONE;

    // The weight every guesser starts with. The four that never change their mind say "one" once and "zero" three times, a third
    // as loud: together nothing. Their numbers are the bytes of the weight in another order, that is why it is chosen so.
    public static float FirstWeight => Float(Bits(weight / SETS) & 0xffff0000 | 0x3f40);
    static void Constant(float* x)
    {
        uint one = System.Buffers.Binary.BinaryPrimitives.ReverseEndianness(Bits(FirstWeight)), zero = one << 8 | one >> 24;
        x[0] = Log(one); x[1] = x[2] = x[3] = Log(zero);
    }

    // The logarithm of the odds after n1 ones and n0 zeros. The unpacker divides with the old floating point unit, which may be
    // set to 53 or to 64 bits. That can only matter if the first rounding ends exactly between two floats: not allowed then.
    static float Odds(int n1, int n0)
    {
        double a = (double)doubt + n1, b = (double)doubt + n0, q = a / b;
        if ((BitConverter.DoubleToInt64Bits(q) & 0x1fffffff) == 0x10000000 && Math.FusedMultiplyAdd(q, b, -a) != 0)
            throw new Fail($"{n1} : {n0} is rounded differently on some machines; take another -e");
        return Log(Bits((float)q));
    }
    const int FEW = 512;
    static readonly float[] few = new float[FEW * FEW];         // one of the counts is always small, so nearly everything can be computed before
    public static void Init()
    {
        for (int a = 0; a < FEW; a++) for (int b = 0; b < FEW; b++) if (a <= 4 || b <= 4) few[a * FEW + b] = Odds(a, b);
    }
    static float OddsFast(int a, int b) => a >= 0 && b >= 0 && a < FEW && b < FEW && (a <= 4 || b <= 4) ? few[a * FEW + b] : Odds(a, b);

    // Where in an instruction are we? Follows prefixes, VEX, opcode, ModRM and counts what comes behind, as unpress.asm does.
    static void Follow(byte* w, byte c)
    {
        int k = w[8];
        byte[]? list = null;
        if (k >= 0x80 && (k & 0x40) != 0) { w[11] = c; k = (k & 0x20) != 0 ? 0xC0 | c & 3 : k & ~0x40; }
        else if (k >= 0x80 || k == 0)
        {
            w[9] = c;
            list = (k & 3) switch { 0 => Unpacker.list0, 3 => Unpacker.list3, _ => Unpacker.list1 };
            if ((k & 3) == 0 && c < 0x40) c &= 7;
            int i = 0;
            while (c > list[i]) i += 2;
            k = list[i + 1];
        }
        else if ((k & 0x20) != 0)
        {
            w[10] = c;
            k -= 0x20;
            if (c < 0xC0) k += ((c & 7) == 4 ? 1 : 0) + ((c & 0x80) != 0 || c < 0x40 && (c & 7) == 5 ? 4 : c >> 6);
        }
        else k--;
        if (k == 0) *(ulong*)(w + 8) <<= 24;
        w[8] = (byte)k;
    }
    // Before every byte: what the guessers look at. `at` = its place in the program.
    static void Look(byte* w, byte* image, uint at, bool data)
    {
        if (data) w[8] = (byte)(at & 3); else Follow(w, image[at - 1]);
        *(ulong*)w = *(ulong*)(image + at - 7);
    }
    // Where a guesser keeps what it knows about this situation. The bits of this byte that are known only change the last step, so
    // that all eight questions about one byte lie close together: that alone makes the unpacker three times as fast.
    static uint Home(uint mask, byte* w)
    {
        uint h = mask;
        for (int i = 15; i >= 0; i--) if ((mask >> i & 1) != 0) h = (h ^ w[i]) * prime;
        return h >> (32 - bits);
    }
    static void Count(ushort* q, int bit) { q[bit]++; q[bit ^ 1] = (ushort)((ushort)(q[bit ^ 1] + 3) >> 2); }     // the other kind counts a quarter from now on

    // ---- arithmetic coder ---------------------------------------------------------------------------------------
    // The packed file is one long binary number between 0 and 1. Every bit narrows the range where it may lie.
    public static bool clamp;                                   // never be quite sure. Costs nine bytes in the unpacker, so only if it has to be
    static uint Cut(uint range, float p)
    {
        uint c = (uint)(long)((float)(long)range * p);
        return clamp ? c - (c >> 20) + 1 : c;
    }

    public class Out
    {
        readonly List<byte> bit = [];
        ulong low;
        uint range = 1;
        public bool tooSure;                                    // something happened that a guess had ruled out

        void Carry() { int i = bit.Count; do i--; while (bit[i]++ != 0); for (; i < bit.Count; i++) bit[i] &= 1; low &= 0xffffffff; }
        void Push() { bit.Add((byte)(low >> 31 & 1)); low = low << 1 & 0xffffffff; range <<= 1; }
        public void Put(int one, float p)
        {
            if (tooSure) return;
            while (range >> 31 == 0) Push();
            uint c = Cut(range, p);
            if (c > range || (one != 0 ? c == 0 : c == range)) { tooSure = true; return; }
            if (one != 0) range = c; else { low += c; range -= c; }
            if (low >> 32 != 0) Carry();
        }
        public byte[] End()
        {
            for (int k = 32; k >= 0; k--)                       // of all numbers in the range the one with most zeros at the end
            {
                ulong m = (1ul << k) - 1, v = low + m & ~m;
                if (v < low + range) { low = v; break; }
            }
            if (low >> 32 != 0) Carry();
            for (int i = 0; i < 32; i++) Push();
            int last = bit.LastIndexOf(1) - 32;                 // the unpacker starts with 32 zeros in its register, so the first 32 are not written
            byte[] p = new byte[last / 8 + 1];
            for (int i = 0; i <= last; i++) p[i >> 3] |= (byte)(bit[i + 32] << (i & 7));
            return p;
        }
    }
    public class In(byte[] p)
    {
        uint range = 1, code, at;
        public int Get(float q)
        {
            for (; range >> 31 == 0; range <<= 1, at++) code = code * 2 + (at >> 3 < p.Length ? (uint)p[at >> 3] >> (int)(at & 7) & 1 : 0);
            uint c = Cut(range, q);
            if (code < c) { range = c; return 1; }
            code -= c; range -= c;
            return 0;
        }
    }

    // ---- one piece, exactly as the unpacker does it ---------------------------------------------------------------
    // Packs (o) or unpacks (i) n bytes, or only looks what they would cost. `cost` gets the bits every byte takes.
    public static double Run(byte* image, uint start, int n, bool data, Out? o = null, In? inp = null, float[]? cost = null)
    {
        ushort[] table = new ushort[2 << bits];
        float[] weights = new float[SETS * 256 * W];
        Array.Fill(weights, FirstWeight);
        float* x = stackalloc float[W];
        float** v = stackalloc float*[SETS];
        uint* at = stackalloc uint[N], home = stackalloc uint[N];
        byte* w = stackalloc byte[16];
        new Span<byte>(w, 16).Clear();
        new Span<uint>(at, N).Clear();
        Constant(x);
        float learning = learn / 8388608f;
        double sum = 0;
        int last = 0;
        fixed (ushort* t = table) fixed (float* first = weights, ready = few)
        for (int pos = 0; pos < n; pos++)
        {
            byte* to = image + start + pos;
            byte whole = *to;
            double spent = 0;
            Look(w, image, start + (uint)pos, data);
            for (int i = 0; i < N; i++) home[i] = Home(masks[(data ? N : 0) + i], w);
            *to = 1;                                            // a one in front of the bits shows when all eight are there
            for (int b = 7; b >= 0; b--)
            {
                w[7] = *to;
                for (int i = N - 1; i >= 0; i--)
                {
                    Count(t + 2 * (nint)at[i], last);
                    at[i] = home[i] ^ *to;
                    ushort* q = t + 2 * (nint)at[i];
                    int ones = (short)q[1], zeros = (short)q[0];
                    x[4 + i] = (uint)ones < FEW && (uint)zeros < FEW && (ones <= 4 || zeros <= 4) ? ready[ones * FEW + zeros] : Odds(ones, zeros);
                }
                var s = Vector128<float>.Zero;
                for (int k = SETS - 1; k >= 0; k--)
                {
                    v[k] = first + (k * 256 + w[FIRST_SET + k]) * W;
                    for (int i = N; i >= 0; i -= 4) s = Sse.Add(s, Sse.Multiply(Sse.LoadVector128(v[k] + i), Sse.LoadVector128(x + i)));
                }
                float f = s[0] + s[1] + (s[2] + s[3]) + ONE;
                if (!(f > 0 && f < 2147480000f)) throw new Fail("a guess left all bounds; take a smaller -l");
                float odd = Float((uint)Sse.ConvertToInt32(Vector128.CreateScalarUnsafe(f))), p = odd / (odd + 1);
                int bit = whole >> b & 1;
                if (inp != null) bit = inp.Get(p); else o?.Put(bit, p);
                spent -= Math.Log2(Math.Max(bit != 0 ? p : 1 - p, 1e-9f));
                Learn(v, x, (p - bit) * -learning);
                *to = (byte)(*to << 1 | bit);
                last = bit;
            }
            if (cost != null) cost[pos] = (float)spent;
            sum += spent;
        }
        return sum / 8;
    }
    static void Learn(float** v, float* x, float much)
    {
        var e = Vector128.Create(much);
        for (int k = 0; k < SETS; k++) for (int i = 0; i < W; i += 4) Sse.Store(v[k] + i, Sse.Add(Sse.LoadVector128(v[k] + i), Sse.Multiply(e, Sse.LoadVector128(x + i))));
    }

    // ---- which masks? ---------------------------------------------------------------------------------------------
    // What a guesser says does not depend on the others, only what it is worth in their company. So the answers of the present
    // ones are kept, one of them is replaced by another, and the better company stays.
    static float[] Answers(byte* image, uint start, int n, byte* looks, uint mask)
    {
        ushort[] table = new ushort[2 << bits];
        float[] x = new float[8 * n];
        int o = 0;
        fixed (ushort* t = table)
        for (int i = 0; i < n; i++)
        {
            uint home = Home(mask, looks + 16 * i), known = 1;
            for (int j = 7; j >= 0; j--)
            {
                ushort* q = t + 2 * (nint)(home ^ known);
                int bit = image[start + i] >> j & 1;
                x[o++] = OddsFast((short)q[1], (short)q[0]);
                Count(q, bit);
                known = known << 1 | (uint)bit;
            }
        }
        return x;
    }
    static double Worth(byte* image, uint start, int n, byte* looks, float[][] x)       // the same sums as in Run(), without the counting
    {
        float[] weights = new float[SETS * 256 * W];
        Array.Fill(weights, FirstWeight);
        float* a = stackalloc float[W];
        float** v = stackalloc float*[SETS];
        Constant(a);
        float learning = learn / 8388608f;
        double sum = 0;
        fixed (float* first = weights)
        for (int i = 0, t = 0; i < n; i++)
        {
            uint known = 1;
            for (int j = 7; j >= 0; j--, t++)
            {
                for (int k = 0; k < N; k++) a[4 + k] = x[k][t];
                var s = Vector128<float>.Zero;
                for (int k = 0; k < SETS; k++)
                {
                    v[k] = first + (k * 256 + (FIRST_SET + k == 7 ? known : looks[16 * i + FIRST_SET + k])) * W;
                    for (int g = 0; g < W; g += 4) s = Sse.Add(s, Sse.Multiply(Sse.LoadVector128(v[k] + g), Sse.LoadVector128(a + g)));
                }
                float odd = Float((uint)Math.Clamp(s[0] + s[1] + s[2] + s[3] + ONE, 9e8f, 1.23e9f)), q = odd / (odd + 1);
                int bit = image[start + i] >> j & 1;
                sum -= Math.Log2(bit != 0 ? q : 1 - q);
                Learn(v, a, (q - bit) * -learning);
                known = known << 1 | (uint)bit;
            }
        }
        return sum / 8;
    }
    public static void Search(byte* image, uint start, int n, bool data, double time)
    {
        var clock = System.Diagnostics.Stopwatch.StartNew();
        byte[] windows = new byte[16 * n + 16];
        fixed (byte* looks = windows)
        {
            for (int i = 0; i < n; i++)
            {
                byte* w = looks + 16 * i;
                Look(w, image, start + (uint)i, data);
                w[7] = 0;
                Buffer.MemoryCopy(w, w + 16, 16, 16);
            }
            var mine = masks.AsSpan(data ? N : 0, N).ToArray();
            int free = data ? 0 : 1, many = data ? N - 2 : N - 1, tries = 0, others = Math.Max(1, Environment.ProcessorCount / 2);      // the fixed ones stay
            nint looked = (nint)looks, program = (nint)image;
            float[][] x = [.. mine.Select(m => Answers((byte*)program, start, n, (byte*)looked, m))];
            double best = Worth(image, start, n, looks, x), was = best;
            uint dice = 1;
            while (clock.Elapsed.TotalSeconds < time)
            {
                // some changes at once, one on every second core; the best of them stays
                var change = new (int i, ushort m, float[] x, double worth)[others];
                for (int k = 0; k < others;)
                {
                    uint Dice(int sides) { dice = dice * 1664525 + 1013904223; return (dice >> 8) % (uint)sides; }
                    uint m = Dice(6) == 0 ? Dice(65536) & Dice(65536) : mine[Dice(N)] ^ 1u << (int)Dice(16);     // anything, or a neighbour
                    if (Dice(6) == 0) m ^= 1u << (int)Dice(16);
                    m &= data ? 0x17Fu : 0xFF7F;
                    if (!mine.Contains((ushort)m)) change[k++] = (free + (int)Dice(many), (ushort)m, [], 0);
                }
                Parallel.For(0, others, k =>
                {
                    ref var c = ref change[k];
                    float[][] all = (float[][])x.Clone();
                    all[c.i] = c.x = Answers((byte*)program, start, n, (byte*)looked, c.m);
                    c.worth = Worth((byte*)program, start, n, (byte*)looked, all);
                });
                tries += others;
                var good = change.MinBy(c => c.worth);
                if (good.worth < best) { best = good.worth; mine[good.i] = good.m; x[good.i] = good.x; }
            }
            mine.CopyTo(masks, data ? N : 0);
            Console.WriteLine($"  other masks: {was:0} -> {best:0} bytes after {tries} tries");
        }
    }
}

class Fail(string s) : Exception(s);
