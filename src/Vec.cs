// Vec.cs - eight numbers at a time: the maths kit of the scenes (AVX2 + FMA, no libraries).
//
// The same names and the same numbers as vec.h of the C version, so a scene can be carried over line by line.
// f8 is eight floats. + - * / work as usual; a plain number is allowed next to * only, elsewhere write F(1).
// A comparison gives a mask; sel(mask, yes, no) picks. The scalar twins (sin1, exp1 ...) are for frame().
global using f8 = System.Runtime.Intrinsics.Vector256<float>;
global using i8 = System.Runtime.Intrinsics.Vector256<int>;
global using f4 = System.Runtime.Intrinsics.Vector128<float>;
global using static Vec;

using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;

struct v3 { public f8 x, y, z; }

static unsafe class Vec
{
    const MethodImplOptions INLINE = MethodImplOptions.AggressiveInlining, ONCE = MethodImplOptions.NoInlining;
    public const float PI = 3.14159265f, TAU = 6.28318531f;

    [MethodImpl(INLINE)] public static f8 F(float a) => Vector256.Create(a);
    [MethodImpl(INLINE)] public static i8 I(int a) => Vector256.Create(a);
    [MethodImpl(INLINE)] public static f8 steps8(float first, float step) => mad(Vector256.Create(0f, 1, 2, 3, 4, 5, 6, 7), F(step), F(first));
    [MethodImpl(INLINE)] public static f8 load(float* p) => Avx.LoadVector256(p);
    [MethodImpl(INLINE)] public static void store(float* p, f8 a) => Avx.Store(p, a);
    [MethodImpl(INLINE)] public static f8 mad(f8 a, f8 b, f8 c) => Fma.MultiplyAdd(a, b, c);                    // a * b + c
    [MethodImpl(INLINE)] public static f8 vmin(f8 a, f8 b) => Vector256.MinNative(a, b);
    [MethodImpl(INLINE)] public static f8 vmax(f8 a, f8 b) => Vector256.MaxNative(a, b);
    [MethodImpl(INLINE)] public static f8 vabs(f8 a) => Vector256.Abs(a);
    [MethodImpl(INLINE)] public static f8 vfloor(f8 a) => Vector256.Floor(a);
    [MethodImpl(INLINE)] public static f8 vround(f8 a) => Avx.RoundToNearestInteger(a);
    [MethodImpl(INLINE)] public static f8 vfract(f8 a) => a - Vector256.Floor(a);
    [MethodImpl(INLINE)] public static f8 vsqrt(f8 a) => Vector256.Sqrt(vmax(a, f8.Zero));
    [MethodImpl(INLINE)] public static f8 clamp01(f8 a) => vmin(vmax(a, f8.Zero), F(1));

    // masks
    [MethodImpl(INLINE)] public static f8 lt(f8 a, f8 b) => Vector256.LessThan(a, b);
    [MethodImpl(INLINE)] public static f8 gt(f8 a, f8 b) => Vector256.GreaterThan(a, b);
    [MethodImpl(INLINE)] public static f8 both(f8 a, f8 b) => a & b;
    [MethodImpl(INLINE)] public static f8 either(f8 a, f8 b) => a | b;
    [MethodImpl(INLINE)] public static f8 but(f8 a, f8 b) => a & ~b;                                            // a and not b
    [MethodImpl(INLINE)] public static f8 sel(f8 m, f8 yes, f8 no) => Avx.BlendVariable(no, yes, m);
    [MethodImpl(INLINE)] public static uint any(f8 m) => m.ExtractMostSignificantBits();                        // 0: nobody
    [MethodImpl(INLINE)] public static f8 keep(f8 m, f8 a) => m & a;                                            // a, or 0 where the mask is off

    [MethodImpl(INLINE)] public static f8 vmix(f8 a, f8 b, f8 k) => mad(b - a, k, a);
    [MethodImpl(INLINE)] public static f8 smooth(f8 a, f8 b, f8 x) { f8 t = clamp01((x - a) / (b - a)); return t * t * (F(3) - t * 2f); }

    // The numbers in vsin, vexp, vlog and vatan2: our own fits, tools/curves.py of the C version.
    // sin and cos to about 1e-6 for |x| < 10000
    [MethodImpl(ONCE)] public static f8 vsin(f8 x)
    {
        f8 n = vround(x * (1 / PI));
        x = Fma.MultiplyAddNegated(n, F(3.140625f), x);
        x = Fma.MultiplyAddNegated(n, F(9.67653589793e-4f), x);
        f8 q = x * x, s = mad(mad(mad(mad(F(2.5988224e-6f), q, F(-.00019806028f)), q, F(.0083330087f)), q, F(-.16666657f)) * q, x, x);
        return s ^ (Avx.ConvertToVector256Int32(n) << 31).AsSingle();
    }
    [MethodImpl(INLINE)] public static f8 vcos(f8 x) => vsin(x + F(PI / 2));

    [MethodImpl(ONCE)] public static f8 vexp(f8 x)                                                            // to about 3e-6
    {
        x = vmin(vmax(x * 1.44269504f, F(-126)), F(126));
        f8 n = vfloor(x), f = x - n;
        f8 p = mad(mad(mad(mad(mad(F(.0018669525f), f, F(.0090174805f)), f, F(.055799514f)), f, F(.24016459f)), f, F(.6931513f)), f, F(1));
        return p * ((Avx.ConvertToVector256Int32(n) + I(127)) << 23).AsSingle();
    }
    [MethodImpl(INLINE)] public static f8 vlog(f8 x)                                                            // x > 0, to about 1e-4
    {
        i8 i = vmax(x, F(1e-30f)).AsInt32();
        f8 e = Vector256.ConvertToSingle((i >>> 23) - I(127));
        f8 m = ((i & I(0x7fffff)) | I(0x3f800000)).AsSingle();
        f8 p = mad(mad(mad(mad(mad(F(-.026457367f), m, F(.25573808f)), m, F(-1.0379165f)), m, F(2.3021655f)), m, F(-3.0995288f)), m, F(3.0485523f));
        return mad(p, m - F(1), e) * .693147181f;
    }
    [MethodImpl(ONCE)] public static f8 vpow(f8 a, f8 b) => keep(gt(a, f8.Zero), vexp(vlog(a) * b));

    [MethodImpl(ONCE)] public static f8 vatan2(f8 y, f8 x)                                                    // to about 1e-4
    {
        f8 ax = vabs(x), ay = vabs(y), a = vmin(ax, ay) / vmax(vmax(ax, ay), F(1e-20f)), s = a * a;
        f8 r = mad(mad(mad(F(-.043812886f), s, F(.15531611f)), s, F(-.32623819f)) * s, a, a);
        r = sel(gt(ay, ax), F(PI / 2) - r, r);
        r = sel(lt(x, f8.Zero), F(PI) - r, r);
        return r | (y & F(-0f));
    }
    [MethodImpl(INLINE)] public static f8 vasin(f8 x) => vatan2(x, vsqrt(F(1) - x * x));

    // a number 0..1 that belongs to a pair of whole numbers, and smooth noise made of them
    [MethodImpl(ONCE)] public static f8 hash(f8 a, f8 b)
    {
        i8 h = Avx.ConvertToVector256Int32(a) * 0x27d4eb2d + Avx.ConvertToVector256Int32(b) * 0x165667b1;
        h = (h ^ (h >>> 15)) * 0x2c1b3c6d;
        h ^= h >>> 13;
        return ((h >>> 9) | I(0x3f800000)).AsSingle() - F(1);
    }
    [MethodImpl(INLINE)] public static f8 noise(f8 x, f8 y)
    {
        f8 i = vfloor(x), j = vfloor(y), u = x - i, v = y - j, one = F(1);
        u = u * u * (F(3) - u * 2f); v = v * v * (F(3) - v * 2f);
        return vmix(vmix(hash(i, j), hash(i + one, j), u), vmix(hash(i, j + one), hash(i + one, j + one), u), v);
    }

    [MethodImpl(INLINE)] public static v3 V(f8 x, f8 y, f8 z) { v3 a; a.x = x; a.y = y; a.z = z; return a; }
    [MethodImpl(INLINE)] public static v3 V1(float x, float y, float z) => V(F(x), F(y), F(z));
    [MethodImpl(INLINE)] public static v3 add3(v3 a, v3 b) => V(a.x + b.x, a.y + b.y, a.z + b.z);
    [MethodImpl(INLINE)] public static v3 sub3(v3 a, v3 b) => V(a.x - b.x, a.y - b.y, a.z - b.z);
    [MethodImpl(INLINE)] public static v3 mul3(v3 a, f8 k) => V(a.x * k, a.y * k, a.z * k);
    [MethodImpl(INLINE)] public static v3 along(v3 o, v3 d, f8 t) => V(mad(d.x, t, o.x), mad(d.y, t, o.y), mad(d.z, t, o.z));
    [MethodImpl(INLINE)] public static f8 dot3(v3 a, v3 b) => mad(a.x, b.x, mad(a.y, b.y, a.z * b.z));
    [MethodImpl(INLINE)] public static f8 inv_sqrt(f8 a) { f8 r = Avx.ReciprocalSqrt(a); return r * (F(1.5f) - a * .5f * r * r); }
    [MethodImpl(INLINE)] public static v3 unit3(v3 a) => mul3(a, inv_sqrt(vmax(dot3(a, a), F(1e-20f))));
    [MethodImpl(INLINE)] public static v3 sel3(f8 m, v3 a, v3 b) => V(sel(m, a.x, b.x), sel(m, a.y, b.y), sel(m, a.z, b.z));
    [MethodImpl(INLINE)] public static v3 mix3(v3 a, v3 b, f8 k) => V(vmix(a.x, b.x, k), vmix(a.y, b.y, k), vmix(a.z, b.z, k));

    // one of n colours (n rows of r g b x), by a whole number 0..n-1 in every lane
    [MethodImpl(INLINE)] public static v3 pick3(float* table, i8 i)
    {
        i8 j = i << 2;
        return V(Avx2.GatherVector256(table, j, 4), Avx2.GatherVector256(table + 1, j, 4), Avx2.GatherVector256(table + 2, j, 4));
    }

    // one number at a time, for frame(): one copy each, small is better than fast there
    [MethodImpl(ONCE)] public static float sin1(float x) => vsin(F(x)).ToScalar();
    [MethodImpl(ONCE)] public static float cos1(float x) => sin1(x + PI / 2);
    [MethodImpl(ONCE)] public static float exp1(float x) => vexp(F(x)).ToScalar();
    [MethodImpl(ONCE)] public static float pow1(float a, float b) => vpow(F(a), F(b)).ToScalar();
    [MethodImpl(ONCE)] public static float atan1(float y, float x) => vatan2(F(y), F(x)).ToScalar();
    [MethodImpl(INLINE)] public static float sqrt1(float x) => Sse.SqrtScalar(Vector128.CreateScalarUnsafe(x)).ToScalar();
    [MethodImpl(INLINE)] public static float floor1(float x) => vfloor(F(x)).ToScalar();
    [MethodImpl(INLINE)] public static float min1(float a, float b) => Sse.MinScalar(Vector128.CreateScalarUnsafe(a), Vector128.CreateScalarUnsafe(b)).ToScalar();
    [MethodImpl(INLINE)] public static float max1(float a, float b) => Sse.MaxScalar(Vector128.CreateScalarUnsafe(a), Vector128.CreateScalarUnsafe(b)).ToScalar();
    public static float mix1(float a, float b, float k) => a + (b - a) * k;
    [MethodImpl(ONCE)] public static float smooth1(float a, float b, float x) { x = max1(0, min1(1, (x - a) / (b - a))); return x * x * (3 - 2 * x); }
    [MethodImpl(ONCE)] public static float hash1(float a, float b) => hash(F(a), F(b)).ToScalar();
}
