// Tone.cs - the arithmetic that Music.cs and Listen.cs share: powers of two, sine, filter. Only + - * / of 32-bit floats, so
// that every machine and every language comes to the same bits.
global using static Tone;
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;

[module: SkipLocalsInit]                                                    // stackalloc is not cleared, anywhere: as in C, set what you read

// Filter: low pass, high pass, band pass or notch (state variable filter, trapezoidal).
struct Mem { public float a, b; }
struct Cut { public float g, k, h, lo, bp, hi; }

static unsafe class Tone
{
    // ONCE: one copy that is called, not one at every place where it is needed. Measured, not guessed: docs/PRESS.md
    public const MethodImplOptions INLINE = MethodImplOptions.AggressiveInlining, ONCE = MethodImplOptions.NoInlining;
    public const int LOW = 1, BAND = 2, HIGH = 4, NOTCH = LOW | HIGH;

    // a float without what is behind the point; (int)x does the same, but also looks whether it fits
    [MethodImpl(INLINE)] public static int whole(float x) => Sse.ConvertToInt32WithTruncation(Vector128.CreateScalarUnsafe(x));

    public static float power2(float x)                                     // 2^x, error 1 in 10 million
    {
        int i = whole(x + 1024) - 1024, e = (i + 127) << 23;
        float f = x - i;
        return *(float*)&e * (1 + f * (.69315163f + f * (.24016018f + f * (.05581549f + f * (.00899546f + f * .00187725f)))));
    }
    public static float sine(uint phase)                                    // 2^32 is once round
    {
        float a = (int)phase * (1 / 2147483648f);
        if (a > .5f) a = 1 - a; else if (a < -.5f) a = -1 - a;
        float z = a * a;
        return a * (3.14158061f - z * (5.16708802f - z * (2.54138533f - z * .55329169f)));
    }

    public static void cut_at(Cut* c, uint step, float k, int kind)         // step = 2^32 * hertz / rate, k = 1/Q
    {
        uint p = step > 0x74000000 ? 0x3a000000 : step / 2;
        float g = sine(p) / sine(p + 0x40000000);                           // tan(pi * hertz / rate)
        c->g = g; c->k = k; c->h = 1 / (1 + g * (g + k));
        c->lo = kind & 1; c->bp = kind >> 1 & 1; c->hi = kind >> 2;
    }
    [MethodImpl(ONCE)]
    public static float filter(Mem* m, Cut* c, float x)
    {
        float hi = (x - (c->g + c->k) * m->a - m->b) * c->h, bp = c->g * hi + m->a, lo = c->g * bp + m->b;
        m->a = bp + c->g * hi;
        m->b = lo + c->g * bp;
        return lo * c->lo + bp * c->bp + hi * c->hi;
    }
}
