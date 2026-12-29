// Model.cs - the guessers of the packer and the arithmetic coder. docs/PRESS.md
//
// The packer guesses the next bit, notes how surprised it is, and learns. The unpacker (Unpacker.cs) has to make the very same
// guesses, so every number here comes out exactly as there: float arithmetic step by step in the same order, no fused steps.
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;

static unsafe class Model
{
    // N guessers. Each looks at some of sixteen bytes (its mask) and counts what came next the last times it saw the same. Four more
    // say always the same. All answers are weighed and added; which weights count depends on SETS of these bytes, too (looks).
    //
    //   0       the register that the last ModRM byte named, among the usual instructions or among those with VEX, as this one is
    //   1       how many instructions it is to the next one to which there is a jump, times 8; 64 = more than seven
    //   2       what came the last time in the same field after the same opcode and ModRM byte, without its register
    //   3       the ModRM byte of this instruction without its register
    //   4..6    the last three bytes, 6 = the last one
    //   7       this byte as far as it is known: every mask has it
    //   8..11   field, opcode, ModRM, prefix of this instruction
    //   12..15  opcode, ModRM, prefix of the one before, and the opcode before that
    // For data 0 is what came the last time after the same two bytes, 1 and 3..6 are the last six bytes without the fifth, 8 is the
    // place inside a group of four bytes, 11..14 are the bytes 32 to 29 before this one, 15 is the eighth before it, 9 and 10 are 0.
    // In the list of looks the numbers are higher by one; 0 there is how many guessers see something new.
    public const int N = 28, SETS = 8, W = N + 4;               // 4 * W = 128: the unpacker shifts by 7
    public static int bits;
    public static float doubt = .064f, learn = .00031f, weight = .072f, fix = .032f;
    public static uint prime = 0x2F0B4C47;
    public static readonly ushort[] masks = [                   // N for the code, N for the data
        0x6, 0x301, 0x980e, 0x150, 0x5e01, 0x144, 0x120, 0x3308, 0x9300, 0x121c, 0x1108, 0xd49, 0x48, 0x100,
        0x8, 0x30, 0x4b00, 0x6108, 0x904, 0xf769, 0x1301, 0xb0a, 0x900, 0x7c7a, 0x103, 0x8b0a, 0x148, 0x1126,
        0x160, 0x140, 0x20, 0x60, 0x70, 0x4, 0x130, 0x24, 0x100, 0x58, 0x74, 0x101, 0x26, 0x50,
        0x40, 0x0, 0x42, 0xf902, 0x804c, 0x2, 0x974, 0x7940, 0x8000, 0x8140, 0x5974, 0x800, 0x30, 0x4140];
    public static readonly byte[] looks = [4, 6, 7, 8, 9, 10, 13, 0, 2, 6, 10, 8, 9, 7, 5, 0];

    public static uint Bits(float f) => BitConverter.SingleToUInt32Bits(f);
    public static float Float(uint i) => BitConverter.UInt32BitsToSingle(i);

    // The weight every guesser starts with. The four that never change their mind say yes, no, yes, no, together nothing. Their number
    // is the bytes of the weight in another order, that is why it is chosen so.
    public static float FirstWeight => Float(Bits(weight / SETS) & 0xffff0000 | 0x8000);

    // The bits of a float, read as a whole number, are nearly its logarithm: 2^23 for every doubling. The difference of two of them
    // is the logarithm of the odds after so many ones and zeros.
    static readonly int[] logs = new int[256];
    public static void Init() { for (int i = 0; i < 256; i++) logs[i] = (int)Bits(i + doubt); }

    // Before every byte: what the guessers look at. `image` = the program, `at` = the place of the byte in it.
    // First where in an instruction we are: follows prefixes, VEX, opcode, ModRM and counts what comes behind, as unpress.asm does.
    // Field: 80 = an opcode comes, C0 = one byte of VEX, E0 = two; 20 = ModRM; 60 = SIB; 40 alone = a jump; 10 = VEX, to the end of the
    // instruction; and so many bytes more.
    public const int TWO = 0xC80000, MANY = 1 << 16, STEP = 256, FUNCTIONS = 2048 - STEP, NEAR = 1 << 16;
    public struct Look
    {
        public fixed byte w[17];                                // w[0]: how many guessers see something new; the others: as above, one higher
        public fixed byte after[TWO + (1 << 16)];               // what came last in a field after opcode and ModRM, what after two bytes
        public int two, op;                                     // where in it
        public fixed byte last[2];                              // the last ModRM byte of the usual instructions, of those with VEX
        public int many, functions, places;
        public fixed uint begin[MANY], jump[MANY];              // where every instruction begins; the number of the one to which the one before jumps
        public fixed byte size[MANY], mark[MANY + 8];           // how many bytes this jump has for that; 1 = there is a jump to this instruction
        public fixed uint function[MANY], place[1 << 17];       // where every function begins, from 1 on; where calls and variables are named
    }
    static void Follow(Look* l, byte* image, uint at)
    {
        byte* w = l->w + 1, to = image + at;
        byte c = to[-1];
        int k = w[8];
        if (k >= 0xC0) { w[9] = c; k = (k & 0x20) != 0 ? 0xD0 | c & 3 : k & ~0x40; }
        else if (k >= 0x80 || k == 0)
        {
            w[11] = w[9]; w[9] = c;                             // what stood there was only a prefix
            int map = k & 3;
            byte[] list = map != 0 ? Unpacker.list1 : Unpacker.list0;
            if (map == 0 && c == 0xE8) l->place[l->places++] = at;
            if (map == 0 && c < 0x40) c &= 7;
            if (map == 2) c = 2;                                // every opcode behind 0F 38 is like this one, every one behind 0F 3A like that one
            if (map == 3) c = 0xC6;
            int i = 0;
            while (c > list[i]) i += 2;
            k = list[i + 1] | k & 0x10;
            if (k == 8 && (w[11] & 8) == 0) k = 4;              // MOV with a whole number: only with REX.W it has eight bytes
        }
        else if ((k & 0x60) == 0x20)
        {
            w[10] = l->last[k >> 4 & 1] = c;
            k -= 0x20;
            if (c < 0xC0) k += ((c & 7) == 4 ? 0x60 : 0) + ((c & 0x80) != 0 || c < 0x40 && (c & 7) == 5 ? 4 : c >> 6);
            if ((c & 0xC7) == 5) l->place[l->places++] = at;
        }
        else if ((k & 0x60) == 0x60) k += (c & 7) == 5 && w[10] < 0x40 ? 4 - 0x60 : -0x60;
        else k--;
        if ((k & 0xAF) == 0)
        {
            if (++l->many == MANY) throw new Fail("the code is too large");
            l->begin[l->many] = at;
            if ((k & 0x40) != 0)
            {
                bool near = w[9] != 0xEB && w[9] >= 0x80;
                uint x = (uint)l->many + (near ? System.Buffers.Binary.BinaryPrimitives.ReverseEndianness(*(uint*)(to - 4)) : (uint)(sbyte)to[-1]);
                l->jump[l->many] = x;
                l->size[l->many] = (byte)(near ? 4 : 1);
                l->mark[(ushort)x] = 1;
            }
            if ((at & 3) == 0 && w[9] is 0x90 or 0xC3) l->function[++l->functions] = at;
            w[8] = 0;
            *(ulong*)(w + 8) <<= 24;
            k = 0;
        }
        w[8] = (byte)k;
        w[0] = (byte)(l->last[k >> 4 & 1] & 0x38);
        w[1] = (byte)System.Numerics.BitOperations.TrailingZeroCount(*(ulong*)(l->mark + l->many));
        w[3] = (byte)(w[10] & 0xC7);
    }
    static void Before(Look* l, byte* image, uint at, bool data)
    {
        byte* w = l->w + 1, to = image + at;
        l->two = TWO + (to[-2] | to[-1] << 8);
        *(ulong*)w = *(ulong*)(to - 7);
        w[0] = l->after[l->two];
        w[7] = 1;                                               // a one in front of the bits shows when all eight are there
        if (data)
        {
            w[8] = (byte)(at & 3);
            *(uint*)(w + 11) = *(uint*)(to - 32);               // what stood here in the last row of a table
            w[15] = to[-8];
        }
        else Follow(l, image, at);
        l->op = *(int*)(w + 8) & 0xC7FFFF;
        w[2] = l->after[l->op];
    }
    // The same way through the program, only for the lists
    public static Look* Walk(byte* image, uint start, int n)
    {
        var l = (Look*)NativeMemory.AllocZeroed((nuint)sizeof(Look));
        for (uint i = 0; i < n; i++) Follow(l, image, start + i);
        return l;
    }
    static void Behind(Look* l, byte whole) => l->after[l->op] = l->after[l->two] = whole;

    // Where a guesser keeps what it knows about this situation. That is asked twice for every byte; the three bits that come next only
    // change the last step, so that four answers lie side by side.
    static uint Home(uint mask, byte* w)
    {
        uint h = mask |= 0x80;
        for (int i = 15; i >= 0; i--) if ((mask >> i & 1) != 0) h = (h ^ w[i]) * prime;
        return h;
    }
    // Four bytes for every situation: zeros and ones seen there, and the rest of its number
    static void Count(byte* q, int bit)
    {
        if (q[bit] < 255) q[bit]++;
        q[bit ^ 1] = (byte)((byte)(q[bit ^ 1] + 7) >> 3);       // the other kind counts an eighth from now on
    }
    static byte* Find(byte* table, uint h, int bits, uint known, ref byte fresh)
    {
        nint at = 4 * (nint)(h >> 32 - bits ^ known);
        byte* q = table + at, r = q + 64;                       // two places; if both are taken, the one that knows less becomes free
        if (*(ushort*)(q + 2) == (ushort)h) return q;
        if (*(ushort*)(r + 2) == (ushort)h) return r;
        if (*(ushort*)q >= *(ushort*)r) q = r;
        *(uint*)q = h << 16;
        fresh++;
        return q;
    }

    // ---- weighing -----------------------------------------------------------------------------------------------
    // Every sum is made in the order in which the unpacker makes it.
    const int ROWS = 32;                                        // at the end something is added that depends on this byte, the field and the sum itself
    struct Scales
    {
        public Vector128<float>* weight, y;                     // (SETS + 1) * 256 rows of W; the answers
        public int* fixes, fix;
        public fixed long used[SETS];
    }
    static Scales* NewScales()
    {
        const int all = (SETS + 1) * 256 * W;
        byte* p = (byte*)NativeMemory.AlignedAlloc((nuint)(sizeof(Scales) + 16 + 4 * (all + W + ROWS * 65540)), 64);
        var s = (Scales*)p;
        s->weight = (Vector128<float>*)(p + (sizeof(Scales) + 15 & ~15));
        s->y = s->weight + all / 4;
        s->fixes = (int*)(s->y + W / 4);
        new Span<float>(s->weight, all).Fill(FirstWeight);
        new Span<int>(s->fixes, ROWS * 65540).Clear();
        float yes = (int)System.Buffers.Binary.BinaryPrimitives.ReverseEndianness(Bits(FirstWeight));
        s->y[0] = Vector128.Create(yes, -yes, yes, -yes);
        return s;
    }
    static float Weigh(Scales* s, int* x, Look* l, bool data, byte[] looks)
    {
        var sum = Vector128<float>.Zero;
        for (int i = 1; i < W / 4; i++, x += 4) s->y[i] = Sse2.ConvertToVector128Single(Sse2.LoadVector128(x));
        for (int k = SETS - 1; k >= 0; k--)
        {
            var w = s->weight + ((k + 1) * 256 + l->w[looks[data ? SETS + k : k]]) * (W / 4);
            s->used[k] = (long)w;
            for (int i = W / 4 - 1; i >= 0; i--) sum = Sse.Add(sum, Sse.Multiply(w[i], s->y[i]));
        }
        float f = sum[0] + sum[1] + (sum[2] + sum[3]);
        if (!(MathF.Abs(f) < 520000000f)) throw new Fail("a guess left all bounds; take a smaller -l");
        int v = Sse.ConvertToInt32(Vector128.CreateScalarUnsafe(f));
        s->fix = s->fixes + (l->w[8] | l->w[9] << 8) * ROWS + (v >> 24);
        float odd = Float((uint)(v + s->fix[0] + s->fix[1] + 0x3f800000));
        return odd / (odd + 1);
    }
    static void Learn(Scales* s, float wrong, int many)         // with every instruction a little less
    {
        var much = Vector128.Create(wrong * Float(Bits(-learn / 8388608f) - ((uint)many << 8)));
        for (int k = 0; k < SETS; k++)
        {
            var w = (Vector128<float>*)s->used[k];
            for (int i = 0; i < W / 4; i++) w[i] = Sse.Add(w[i], Sse.Multiply(much, s->y[i]));
        }
        int v = Sse.ConvertToInt32(Vector128.CreateScalarUnsafe(wrong * (fix * 8388608f)));
        s->fix[0] -= v; s->fix[1] -= v;
    }

    // ---- arithmetic coder ---------------------------------------------------------------------------------------
    // The packed file is one long binary number between 0 and 1. Every bit narrows the range where it may lie.
    static uint Cut(uint range, float p) => ((uint)((range - 2 >> 12) * p) << 12) + 1;          // however sure we are, both parts are at least 1

    public class Out
    {
        readonly List<byte> bit = [];
        ulong low;
        uint range = 1;

        void Carry() { int i = bit.Count; do i--; while (bit[i]++ != 0); for (; i < bit.Count; i++) bit[i] &= 1; low &= 0xffffffff; }
        void Push() { bit.Add((byte)(low >> 31 & 1)); low = low << 1 & 0xffffffff; range <<= 1; }
        public void Put(int one, float p)
        {
            while (range >> 31 == 0) Push();
            uint c = Cut(range, p);
            if (c >= range) throw new Fail("quite sure, and that must not be");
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
    // Packs (o) or unpacks (inp) n bytes, or only looks what they would cost. `cost` gets the bits every byte takes.
    public static double Run(byte* image, uint start, int n, bool data, Out? o = null, In? inp = null, float[]? cost = null)
    {
        byte* table = (byte*)NativeMemory.AllocZeroed(((nuint)4 << bits) + 64);
        Scales* s = NewScales();
        var l = (Look*)NativeMemory.AllocZeroed((nuint)sizeof(Look));
        byte** was = stackalloc byte*[N];
        uint* home = stackalloc uint[N];
        int* x = stackalloc int[N];
        for (int i = 0; i < N; i++) was[i] = table;
        double sum = 0;
        int bit = 0;
        fixed (int* log = logs)
        for (int pos = 0; pos < n; pos++)
        {
            byte* to = image + start + pos;
            byte whole = *to;
            uint known = 16;
            double spent = 0;
            Before(l, image, start + (uint)pos, data);
            for (int b = 7; b >= 0; b--)
            {
                if ((known & 16) != 0) { known = 1; for (int i = 0; i < N; i++) home[i] = Home(masks[data ? N + i : i], l->w + 1); }
                l->w[0] = N - 1;
                for (int i = N - 1; i >= 0; i--)
                {
                    Count(was[i], bit);
                    byte* q = was[i] = Find(table, home[i], bits, known, ref l->w[0]);
                    x[i] = log[q[1]] - log[q[0]];
                }
                float p = Weigh(s, x, l, data, looks);
                bit = whole >> b & 1;
                if (inp != null) bit = inp.Get(p); else o?.Put(bit, p);
                spent -= Math.Log2(Math.Max(bit != 0 ? p : 1 - p, 1e-7f));
                Learn(s, p - bit, l->many);
                l->w[8] = (byte)(l->w[8] << 1 | bit);
                known = known << 1 | (uint)bit;
            }
            Behind(l, *to = l->w[8]);
            if (cost != null) cost[pos] = (float)spent;
            sum += spent;
        }
        if (inp != null && !data) Exe.Back(image, l);
        NativeMemory.Free(table); NativeMemory.AlignedFree(s); NativeMemory.Free(l);
        return sum / 8;
    }

    // ---- which masks? ---------------------------------------------------------------------------------------------
    // What a guesser says does not depend on the others, only what it is worth in their company. So the answers of the present ones are
    // kept, one of them is replaced by another, and the better company stays. A trial ends as soon as it is clearly worse.
    const int STEPS = 32;
    class Trial { public byte* p, w; public int n; public int* many; public bool data; public int** x; public double[] cost = new double[STEPS]; }
    static void Answers(Trial t, uint mask, int* x, byte* table, int from, int to)      // 1 = something new
    {
        const int bits = 22;                                    // its share of the memory
        if (from == 0) new Span<byte>(table, (4 << bits) + 64).Clear();
        byte* w = stackalloc byte[16];
        byte fresh = 0;
        x += 8 * (nint)from;
        fixed (int* log = logs)
        for (int i = from; i < to; i++)
        {
            *(Vector128<byte>*)w = *(Vector128<byte>*)(t.w + 16 * (nint)i);
            for (int half = 4; half >= 0; half -= 4)
            {
                uint home = Home(mask, w), known = 1;
                for (int j = 3; j >= 0; j--)
                {
                    byte* q = Find(table, home, bits, known, ref fresh);
                    int bit = t.p[i] >> half + j & 1;
                    *x++ = *(ushort*)q != 0 ? log[q[1]] - log[q[0]] : 1;
                    Count(q, bit);
                    known = known << 1 | (uint)bit;
                }
                w[7] = (byte)(16 | t.p[i] >> 4);
            }
        }
    }
    // What everything costs with `other` instead of the answers of guesser `inPlace`, or more than is allowed: then it stopped.
    static double Worth(Trial t, byte[] look, double[] cost, int inPlace, uint mask, int* other, byte* table, bool compare)
    {
        Scales* s = NewScales();
        var l = (Look*)NativeMemory.AllocZeroed((nuint)sizeof(Look));
        int* x = stackalloc int[N];
        double sum = 0;
        int step = (t.n + STEPS - 1) / STEPS;
        for (int i = 0; i < t.n; i++)
        {
            if (i % step == 0)
            {
                cost[i / step] = sum;
                if (compare && sum > t.cost[i / step] + 48) { sum = 1e12; break; }      // six bytes
                if (inPlace >= 0) Answers(t, mask, other, table, i, Math.Min(i + step, t.n));
            }
            *(Vector128<byte>*)(l->w + 1) = *(Vector128<byte>*)(t.w + 16 * (nint)i);
            for (int j = 7; j >= 0; j--)
            {
                nint b = 8 * (nint)i + 7 - j;
                l->w[0] = N - 1;
                for (int k = 0; k < N; k++) { x[k] = (k == inPlace ? other : t.x[k])[b]; if (x[k] == 1) l->w[0]++; }
                float p = Weigh(s, x, l, t.data, look);
                int bit = t.p[i] >> j & 1;
                sum -= Math.Log2((bit != 0 ? p : 1 - p) + 1e-7f);
                Learn(s, p - bit, t.many[i]);
                l->w[8] = (byte)(l->w[8] << 1 | bit);
            }
        }
        NativeMemory.AlignedFree(s); NativeMemory.Free(l);
        return sum;
    }
    public static void Search(byte* image, uint start, int n, bool data, double time)
    {
        var clock = System.Diagnostics.Stopwatch.StartNew();
        int first = data ? N : 0, others = Math.Max(1, Environment.ProcessorCount / 2), tries = 0;
        var mine = masks.AsSpan(first, N);
        var t = new Trial { p = image + start, n = n, data = data, w = (byte*)NativeMemory.Alloc((nuint)n * 16), many = (int*)NativeMemory.Alloc((nuint)n * 4), x = (int**)NativeMemory.Alloc(N * 8) };
        var l = (Look*)NativeMemory.AllocZeroed((nuint)sizeof(Look));
        for (int i = 0; i < n; i++) { Before(l, image, start + (uint)i, data); t.many[i] = l->many; *(Vector128<byte>*)(t.w + 16 * (nint)i) = *(Vector128<byte>*)(l->w + 1); Behind(l, t.p[i]); }
        int** spare = stackalloc int*[others];
        byte** table = stackalloc byte*[others];
        for (int k = 0; k < others; k++) { spare[k] = (int*)NativeMemory.Alloc((nuint)n * 32); table[k] = (byte*)NativeMemory.Alloc((4 << 22) + 64); }
        for (int i = 0; i < N; i++) Answers(t, mine[i], t.x[i] = (int*)NativeMemory.Alloc((nuint)n * 32), table[0], 0, n);
        double best = Worth(t, looks, t.cost, -1, 0, null, null, false), was = best;
        uint dice = 1;
        uint Dice(int sides) { dice = dice * 1664525 + 1013904223; return (dice >> 8) % (uint)sides; }
        nint spares = (nint)spare, tables = (nint)table;
        while (clock.Elapsed.TotalSeconds < time)
        {
            // some changes at once, one on every second core; the best of them stays
            var change = new (int i, uint m, byte[] look, double[] cost, double worth)[others];
            for (int k = 0; k < others;)
            {
                int i = -1;
                uint m = 0;
                byte[] look = looks;
                if (Dice(8) != 0)                               // another mask: one bit of a present one changed, two bits, or anything
                {
                    i = (int)Dice(N);
                    m = Dice(6) != 0 ? mine[(int)Dice(N)] ^ 1u << (int)Dice(16) : Dice(65536) & Dice(65536);
                    if (Dice(4) == 0) m ^= 1u << (int)Dice(16);
                    m &= data ? 0xF97Fu : 0xFF7F;
                    if (mine.Contains((ushort)m)) continue;
                }
                else                                            // another byte that chooses weights
                {
                    byte v = (byte)Dice(17);
                    int at = data ? SETS : 0;
                    if (looks.AsSpan(at, SETS).Contains(v)) continue;
                    look = [.. looks];
                    look[at + (int)Dice(SETS)] = v;
                }
                change[k++] = (i, m, look, new double[STEPS], 0);
            }
            Parallel.For(0, others, k => { ref var c = ref change[k]; c.worth = Worth(t, c.look, c.cost, c.i, c.m, ((int**)spares)[k], ((byte**)tables)[k], true); });
            tries += others;
            for (int k = 0; k < others; k++)
            {
                var c = change[k];
                if (c.worth >= best || c.worth > change.Min(c => c.worth)) continue;
                best = c.worth; t.cost = c.cost;
                c.look.CopyTo(looks, 0);
                if (c.i >= 0) { mine[c.i] = (ushort)c.m; int* old = t.x[c.i]; t.x[c.i] = spare[k]; spare[k] = old; }
            }
        }
        Console.WriteLine($"  other guessers: {was / 8:0} -> {best / 8:0} bytes after {tries} tries");
        for (int k = 0; k < others; k++) { NativeMemory.Free(spare[k]); NativeMemory.Free(table[k]); }
        for (int i = 0; i < N; i++) NativeMemory.Free(t.x[i]);
        NativeMemory.Free(t.w); NativeMemory.Free(t.many); NativeMemory.Free(t.x); NativeMemory.Free(l);
    }
}

class Fail(string s) : Exception(s);
