// Mini.cs - the whole class library of the small build. C# needs surprisingly little to stand on.
//
// A normal NativeAOT program carries about a megabyte: garbage collector, exceptions, reflection, strings, culture...
// This demo works on pointers and never creates an object, so it needs none of that. What is left is what the compiler
// itself insists on: names for the built-in types, a few attributes, and a handful of helpers it calls by name.
// No garbage collector is in the program at all, so there is nothing that could pause it.
//
// What that means for the rest of the source: no `new` of classes or arrays, no strings beyond "..."u8, no exceptions,
// no static fields with a start value other than a constant. Break a rule and the build stops with a missing symbol.
// Methods that only call themselves are not a mistake: the compiler replaces them with one machine instruction.
//
// The other build (dotnet publish -p:Full=true) leaves this file out and takes the real .NET library.
#pragma warning disable CS8500, CS0169, CS0649, CS0626, CS0824, CS0660, CS0661, IDE0060

using System.Runtime;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;

namespace System
{
    public class Object { IntPtr type; }
    public struct Void { }
    public struct Boolean { } public struct Char { }
    public struct SByte { } public struct Byte { }
    public struct Int16 { } public struct UInt16 { }
    public struct Int32 { } public struct UInt32 { }
    public struct Int64 { } public struct UInt64 { }
    public struct IntPtr { } public struct UIntPtr { }
    public struct Single { } public struct Double { }
    public abstract class ValueType { }
    public abstract class Enum : ValueType { }
    public struct Nullable<T> where T : struct { }
    public sealed class String { public readonly int Length; char first; }
    public abstract class Array { }
    public abstract class Delegate { }
    public abstract class MulticastDelegate : Delegate { }
    public abstract class Type { }
    public class Exception { }
    public class Attribute { }
    public struct RuntimeTypeHandle { }
    public struct RuntimeMethodHandle { }
    public struct RuntimeFieldHandle { }
    public enum AttributeTargets { All = 32767 }
    public sealed class AttributeUsageAttribute : Attribute
    {
        public AttributeUsageAttribute(AttributeTargets t) { }
        public bool AllowMultiple { get; set; }
        public bool Inherited { get; set; }
    }

    // Text and tables that live in the file: "..."u8 and `static ReadOnlySpan<int> Table => [1, 2, 3]`.
    public readonly ref struct ReadOnlySpan<T>
    {
        readonly ref T _reference;
        readonly int _length;
        public unsafe ReadOnlySpan(void* p, int n) { _reference = ref *(T*)p; _length = n; }
        public ReadOnlySpan(T[] a) { }              // the compiler asks for these two and then takes the first one
        public ReadOnlySpan(T[] a, int start, int n) { }
        public int Length => _length;
        public ref readonly T GetPinnableReference() => ref _reference;
        public unsafe ref readonly T this[int i] { [MethodImpl(MethodImplOptions.AggressiveInlining)] get => ref ((T*)Unsafe.AsPointer(in _reference))[i]; }     // not `fixed`: that puts the address on the stack every time
    }

    static unsafe class SpanHelpers     // copying and clearing of large structs ends up here
    {
        static void Memmove(ref byte to, ref byte from, nuint n)
        {
            fixed (byte* a = &to, b = &from)
            {
                nuint i = 0;
                for (; i + 32 <= n; i += 32) Avx.Store(a + i, Avx.LoadVector256(b + i));
                for (; i < n; i++) a[i] = b[i];
            }
        }
        static void Fill(ref byte to, byte v, nuint n) { fixed (byte* a = &to) for (nuint i = 0; i < n; i++) a[i] = v; }
        static void ClearWithoutReferences(ref byte to, nuint n)
        {
            fixed (byte* a = &to)
            {
                nuint i = 0;
                for (; i + 32 <= n; i += 32) Avx.Store(a + i, Vector256<byte>.Zero);
                for (; i < n; i++) a[i] = 0;
            }
        }
    }

    static class Buffer { static void BulkMoveWithWriteBarrier() { } }      // must exist, never called
}

namespace System.Buffers.Binary
{
    public static class BinaryPrimitives { [Intrinsic] public static ulong ReverseEndianness(ulong x) => ReverseEndianness(x); }
}

namespace System.Reflection { public sealed class DefaultMemberAttribute : Attribute { public DefaultMemberAttribute(string s) { } } }

namespace System.Runtime.CompilerServices
{
    public sealed class IntrinsicAttribute : Attribute { }
    public sealed class ExtensionAttribute : Attribute { }
    public sealed class IsReadOnlyAttribute : Attribute { }
    public sealed class IsByRefLikeAttribute : Attribute { }
    public sealed class IsUnmanagedAttribute : Attribute { }
    public sealed class ObsoleteAttribute : Attribute { public ObsoleteAttribute(string s, bool b) { } }
    public sealed class CompilerFeatureRequiredAttribute : Attribute { public CompilerFeatureRequiredAttribute(string s) { } }
    public sealed class SkipLocalsInitAttribute : Attribute { }             // room from stackalloc is not cleared first
    public sealed class FixedBufferAttribute : Attribute { public FixedBufferAttribute(Type t, int n) { } }
    public static class IsVolatile { }
    public sealed class CallConvSuppressGCTransition { }                    // delegate* unmanaged[SuppressGCTransition]: a call without telling the garbage collector
    public enum MethodImplOptions { InternalCall = 4096, NoInlining = 8, AggressiveInlining = 256, AggressiveOptimization = 512 }
    public sealed class MethodImplAttribute : Attribute { public MethodImplAttribute(MethodImplOptions o) { } }
    public static class RuntimeFeature
    {
        public const string ByRefFields = nameof(ByRefFields);
        public const string UnmanagedSignatureCallingConvention = nameof(UnmanagedSignatureCallingConvention);
    }
    public static unsafe class Unsafe
    {
        [Intrinsic] public static void* AsPointer<T>(ref readonly T x) => AsPointer(in x);
    }
    public static class RuntimeHelpers
    {
        [Intrinsic] public static ReadOnlySpan<T> CreateSpan<T>(RuntimeFieldHandle table) => CreateSpan<T>(table);
    }
}

namespace System.Runtime.InteropServices
{
    public enum LayoutKind { Sequential = 0, Explicit = 2, Auto = 3 }
    public enum CharSet { None = 1, Ansi, Unicode, Auto }
    public enum UnmanagedType { }                                           // the compiler marks "where T : unmanaged" with it
    public sealed class StructLayoutAttribute : Attribute { public StructLayoutAttribute(LayoutKind k) { } public int Pack, Size; public CharSet CharSet; }
    public sealed class FieldOffsetAttribute : Attribute { public FieldOffsetAttribute(int n) { } }
    public sealed class InAttribute : Attribute { }
    public sealed class DllImportAttribute : Attribute { public DllImportAttribute(string dll) { } public string EntryPoint; public bool ExactSpelling, SetLastError; public CharSet CharSet; }
    public sealed class UnmanagedCallersOnlyAttribute : Attribute { public Type[] CallConvs; public string EntryPoint; }
    public sealed class SuppressGCTransitionAttribute : Attribute { }
    public interface IDynamicInterfaceCastable { RuntimeTypeHandle GetDynamicInterfaceImplementation(RuntimeTypeHandle t); }
}

namespace System.Runtime
{
    public sealed class RuntimeExportAttribute : Attribute { public RuntimeExportAttribute(string name) { } }
    public sealed class RuntimeImportAttribute : Attribute { public RuntimeImportAttribute(string name) { } }     // artscii.csproj, NoAsking

    // Boxing and casting. The compiler looks the names up before it starts, the program never gets there.
    static class TypeCast
    {
        static void CheckCastAny() { } static void CheckCastInterface() { } static void CheckCastClass() { } static void CheckCastClassSpecial() { }
        static void IsInstanceOfAny() { } static void IsInstanceOfInterface() { } static void IsInstanceOfClass() { } static void IsInstanceOfException() { }
        static void StelemRef() { } static void LdelemaRef() { }
    }
    static class RuntimeExports { static void RhBox() { } static void RhUnbox2() { } static void RhUnboxNullable() { } static void RhUnboxTypeTest() { } }
}

namespace System.Threading
{
    public static class Interlocked
    {
        [Intrinsic] public static int ExchangeAdd(ref int p, int v) => ExchangeAdd(ref p, v);
        [Intrinsic] public static long ExchangeAdd(ref long p, long v) => ExchangeAdd(ref p, v);
        [Intrinsic] public static int Exchange(ref int p, int v) => Exchange(ref p, v);
        [Intrinsic] public static long Exchange(ref long p, long v) => Exchange(ref p, v);
        [MethodImpl(MethodImplOptions.AggressiveInlining)] public static int Add(ref int p, int v) => ExchangeAdd(ref p, v) + v;
        [MethodImpl(MethodImplOptions.AggressiveInlining)] public static long Add(ref long p, long v) => ExchangeAdd(ref p, v) + v;
    }
    public static class Volatile
    {
        [Intrinsic] public static int Read(ref readonly int p) => Read(in p);
        [Intrinsic] public static void Write(ref int p, int v) => Write(ref p, v);
    }
}

namespace Internal.Runtime.CompilerHelpers
{
    static class StartupCodeHelpers
    {
        // Going from C# to Windows and back normally tells the garbage collector. There is none.
        [RuntimeExport("RhpPInvoke")] static void Out(nint frame) { }
        [RuntimeExport("RhpPInvokeReturn")] static void OutDone(nint frame) { }
        [RuntimeExport("RhpReversePInvoke")] static void In(nint frame) { }
        [RuntimeExport("RhpReversePInvokeReturn")] static void InDone(nint frame) { }
        // Methods with a buffer on the stack keep a known number behind it and check it at the end. Any constant does,
        // and the machine code of an empty method is one.
        // Large frames ask first whether the stack goes down so far. On Windows all of it is there from the start (/STACK in artscii.csproj).
        [RuntimeExport("RhpStackProbe")] static void Probe() { }
        [RuntimeExport("RhpTrapThreads")] static void Trap() { }                // asked for around [Direct] calls
        [RuntimeExport("RhpGcPoll")] static void Poll() { }
        [RuntimeExport("__security_cookie")] static void Cookie() { }
        [RuntimeExport("RhpFallbackFailFast")] static void Overrun() => ThrowHelpers.Stop();
    }

    static class LdTokenHelpers         // looked up for constant tables, never called
    {
        static void GetRuntimeTypeHandle() { } static void GetRuntimeType() { } static void GetRuntimeMethodHandle() { } static void GetRuntimeFieldHandle() { }
    }

    static unsafe class ThrowHelpers
    {
        public static void Stop() => *(int*)0 = 0;      // there is nobody to catch anything: end the program
        static void ThrowInvalidProgramException(int id) => Stop();
        static void ThrowInvalidProgramExceptionWithArgument(int id, string name) => Stop();
        static void ThrowOverflowException() => Stop();
        static void ThrowIndexOutOfRangeException() => Stop();
        static void ThrowNullReferenceException() => Stop();
        static void ThrowDivideByZeroException() => Stop();
        static void ThrowArgumentException() => Stop();
        static void ThrowArgumentOutOfRangeException() => Stop();
        static void ThrowPlatformNotSupportedException() => Stop();
        static void ThrowNotImplementedException() => Stop();
        static void ThrowFeatureBodyRemoved() => Stop();
        static void ThrowInstructionSetBodyRemoved() => Stop();
    }
}

namespace System.Runtime.Intrinsics
{
    [Intrinsic, StructLayout(LayoutKind.Sequential, Size = 16)]
    public readonly struct Vector128<T>
    {
        readonly ulong a, b;
        public static Vector128<T> Zero { [Intrinsic] get => Zero; }
        [Intrinsic] public static Vector128<T> operator +(Vector128<T> x, Vector128<T> y) => x + y;
        [Intrinsic] public static Vector128<T> operator -(Vector128<T> x, Vector128<T> y) => x - y;
        [Intrinsic] public static Vector128<T> operator *(Vector128<T> x, Vector128<T> y) => x * y;
        [Intrinsic] public static Vector128<T> operator /(Vector128<T> x, Vector128<T> y) => x / y;
        [Intrinsic] public static Vector128<T> operator &(Vector128<T> x, Vector128<T> y) => x & y;
        [Intrinsic] public static Vector128<T> operator ^(Vector128<T> x, Vector128<T> y) => x ^ y;
        [Intrinsic] public static Vector128<T> operator <<(Vector128<T> x, int n) => x << n;
        [Intrinsic] public static Vector128<T> operator >>(Vector128<T> x, int n) => x >> n;
        [Intrinsic] public static Vector128<T> operator >>>(Vector128<T> x, int n) => x >>> n;
    }

    public static class Vector128
    {
        [Intrinsic] public static Vector256<T> ToVector256Unsafe<T>(this Vector128<T> x) => ToVector256Unsafe(x);
        [Intrinsic] public static Vector128<float> CreateScalarUnsafe(float x) => CreateScalarUnsafe(x);
        [Intrinsic] public static Vector128<double> CreateScalarUnsafe(double x) => CreateScalarUnsafe(x);
        [Intrinsic] public static Vector128<float> Create(float x) => Create(x);
        [Intrinsic] public static Vector128<float> Create(float a, float b, float c, float d) => Create(a, b, c, d);
        [Intrinsic] public static Vector128<float> MinNative(Vector128<float> x, Vector128<float> y) => MinNative(x, y);
        [Intrinsic] public static Vector128<float> MaxNative(Vector128<float> x, Vector128<float> y) => MaxNative(x, y);
        [Intrinsic] public static Vector128<T> LessThan<T>(Vector128<T> x, Vector128<T> y) => LessThan(x, y);
        [Intrinsic] public static Vector128<T> GreaterThan<T>(Vector128<T> x, Vector128<T> y) => GreaterThan(x, y);
        [Intrinsic] public static uint ExtractMostSignificantBits<T>(this Vector128<T> x) => ExtractMostSignificantBits(x);
        [Intrinsic] public static T ToScalar<T>(this Vector128<T> x) => ToScalar(x);
        [Intrinsic] public static Vector128<int> AsInt32<T>(this Vector128<T> x) => AsInt32(x);
        [Intrinsic] public static Vector128<uint> AsUInt32<T>(this Vector128<T> x) => AsUInt32(x);
        [Intrinsic] public static Vector128<long> AsInt64<T>(this Vector128<T> x) => AsInt64(x);
        [Intrinsic] public static Vector128<ulong> AsUInt64<T>(this Vector128<T> x) => AsUInt64(x);
        [Intrinsic] public static Vector128<float> AsSingle<T>(this Vector128<T> x) => AsSingle(x);
    }

    // Eight floats (or 32 bytes of anything) in one register. Names and meaning as in the real library.
    [Intrinsic, StructLayout(LayoutKind.Sequential, Size = 32)]
    public readonly struct Vector256<T>
    {
        readonly ulong a, b, c, d;
        public static Vector256<T> Zero { [Intrinsic] get => Zero; }
        [Intrinsic] public static Vector256<T> operator +(Vector256<T> x, Vector256<T> y) => x + y;
        [Intrinsic] public static Vector256<T> operator -(Vector256<T> x, Vector256<T> y) => x - y;
        [Intrinsic] public static Vector256<T> operator *(Vector256<T> x, Vector256<T> y) => x * y;
        [Intrinsic] public static Vector256<T> operator *(Vector256<T> x, T y) => x * y;
        [Intrinsic] public static Vector256<T> operator *(T x, Vector256<T> y) => x * y;
        [Intrinsic] public static Vector256<T> operator /(Vector256<T> x, Vector256<T> y) => x / y;
        [Intrinsic] public static Vector256<T> operator &(Vector256<T> x, Vector256<T> y) => x & y;
        [Intrinsic] public static Vector256<T> operator |(Vector256<T> x, Vector256<T> y) => x | y;
        [Intrinsic] public static Vector256<T> operator ^(Vector256<T> x, Vector256<T> y) => x ^ y;
        [Intrinsic] public static Vector256<T> operator -(Vector256<T> x) => -x;
        [Intrinsic] public static Vector256<T> operator ~(Vector256<T> x) => ~x;
        [Intrinsic] public static Vector256<T> operator <<(Vector256<T> x, int n) => x << n;
        [Intrinsic] public static Vector256<T> operator >>(Vector256<T> x, int n) => x >> n;
        [Intrinsic] public static Vector256<T> operator >>>(Vector256<T> x, int n) => x >>> n;
    }

    public static class Vector256
    {
        [Intrinsic] public static Vector256<float> Create(float x) => Create(x);
        [Intrinsic] public static Vector256<int> Create(int x) => Create(x);
        [Intrinsic] public static Vector256<short> Create(short x) => Create(x);
        public static Vector256<long> Create(Vector128<long> low, Vector128<long> high) => Avx.InsertVector128(low.ToVector256Unsafe(), high, 1);
        [Intrinsic] public static Vector128<T> GetLower<T>(this Vector256<T> x) => GetLower(x);
        [Intrinsic] public static Vector128<T> GetUpper<T>(this Vector256<T> x) => GetUpper(x);
        [Intrinsic] public static Vector256<float> Create(float a, float b, float c, float d, float e, float f, float g, float h) => Create(a, b, c, d, e, f, g, h);
        [Intrinsic] public static Vector256<int> Create(int a, int b, int c, int d, int e, int f, int g, int h) => Create(a, b, c, d, e, f, g, h);
        [Intrinsic] public static Vector256<sbyte> Create(sbyte a, sbyte b, sbyte c, sbyte d, sbyte e, sbyte f, sbyte g, sbyte h, sbyte i, sbyte j, sbyte k, sbyte l, sbyte m, sbyte n, sbyte o, sbyte p,
            sbyte q, sbyte r, sbyte s, sbyte t, sbyte u, sbyte v, sbyte w, sbyte x, sbyte y, sbyte z, sbyte A, sbyte B, sbyte C, sbyte D, sbyte E, sbyte F) => Create(a, b, c, d, e, f, g, h, i, j, k, l, m, n, o, p, q, r, s, t, u, v, w, x, y, z, A, B, C, D, E, F);
        [Intrinsic] public static Vector256<float> Min(Vector256<float> x, Vector256<float> y) => Min(x, y);
        [Intrinsic] public static Vector256<float> Max(Vector256<float> x, Vector256<float> y) => Max(x, y);
        [Intrinsic] public static Vector256<float> MinNative(Vector256<float> x, Vector256<float> y) => MinNative(x, y);
        [Intrinsic] public static Vector256<float> MaxNative(Vector256<float> x, Vector256<float> y) => MaxNative(x, y);
        [Intrinsic] public static Vector256<float> Sqrt(Vector256<float> x) => Sqrt(x);
        [Intrinsic] public static Vector256<float> Abs(Vector256<float> x) => Abs(x);
        [Intrinsic] public static Vector256<float> Floor(Vector256<float> x) => Floor(x);
        [Intrinsic] public static Vector256<float> FusedMultiplyAdd(Vector256<float> x, Vector256<float> y, Vector256<float> z) => FusedMultiplyAdd(x, y, z);
        [Intrinsic] public static Vector256<T> LessThan<T>(Vector256<T> x, Vector256<T> y) => LessThan(x, y);
        [Intrinsic] public static Vector256<T> GreaterThan<T>(Vector256<T> x, Vector256<T> y) => GreaterThan(x, y);
        [Intrinsic] public static Vector256<T> Equals<T>(Vector256<T> x, Vector256<T> y) => Equals(x, y);
        [Intrinsic] public static Vector256<T> ConditionalSelect<T>(Vector256<T> mask, Vector256<T> yes, Vector256<T> no) => ConditionalSelect(mask, yes, no);
        [Intrinsic] public static uint ExtractMostSignificantBits<T>(this Vector256<T> x) => ExtractMostSignificantBits(x);
        [Intrinsic] public static T Sum<T>(Vector256<T> x) => Sum(x);
        [Intrinsic] public static T ToScalar<T>(this Vector256<T> x) => ToScalar(x);
        [Intrinsic] public static T GetElement<T>(this Vector256<T> x, int i) => GetElement(x, i);
        [Intrinsic] public static Vector256<float> ConvertToSingle(Vector256<int> x) => ConvertToSingle(x);
        [Intrinsic] public static Vector256<int> ConvertToInt32Native(Vector256<float> x) => ConvertToInt32Native(x);
        [Intrinsic] public static Vector256<int> AsInt32<T>(this Vector256<T> x) => AsInt32(x);
        [Intrinsic] public static Vector256<uint> AsUInt32<T>(this Vector256<T> x) => AsUInt32(x);
        [Intrinsic] public static Vector256<long> AsInt64<T>(this Vector256<T> x) => AsInt64(x);
        [Intrinsic] public static Vector256<ushort> AsUInt16<T>(this Vector256<T> x) => AsUInt16(x);
        [Intrinsic] public static Vector256<short> AsInt16<T>(this Vector256<T> x) => AsInt16(x);
        [Intrinsic] public static Vector256<float> AsSingle<T>(this Vector256<T> x) => AsSingle(x);
        [Intrinsic] public static Vector256<byte> AsByte<T>(this Vector256<T> x) => AsByte(x);
        [Intrinsic] public static Vector256<sbyte> AsSByte<T>(this Vector256<T> x) => AsSByte(x);
    }
}

namespace System.Runtime.Intrinsics.X86
{
    [Intrinsic] public abstract unsafe class X86Base
    {
        public static void Pause() => Pause();
        [Intrinsic] public abstract class X64 { }
    }
    [Intrinsic] public abstract unsafe class Sse : X86Base
    {
        public static void Prefetch0(void* p) => Prefetch0(p);
        public static void StoreFence() => StoreFence();
        public static int ConvertToInt32WithTruncation(Vector128<float> x) => ConvertToInt32WithTruncation(x);
        public static int ConvertToInt32(Vector128<float> x) => ConvertToInt32(x);
        public static Vector128<float> MinScalar(Vector128<float> x, Vector128<float> y) => MinScalar(x, y);
        public static Vector128<float> MaxScalar(Vector128<float> x, Vector128<float> y) => MaxScalar(x, y);
        public static Vector128<float> Shuffle(Vector128<float> x, Vector128<float> y, byte order) => Shuffle(x, y, order);
        public static Vector128<float> MoveHighToLow(Vector128<float> x, Vector128<float> y) => MoveHighToLow(x, y);
        public static void StoreLow(float* p, Vector128<float> v) => StoreLow(p, v);
        public static Vector128<float> SqrtScalar(Vector128<float> x) => SqrtScalar(x);
        public static Vector128<float> LoadVector128(float* p) => LoadVector128(p);
        public static void Store(float* p, Vector128<float> v) => Store(p, v);
    }
    [Intrinsic] public abstract unsafe class Sse2 : Sse
    {
        public static Vector128<int> LoadVector128(int* p) => LoadVector128(p);
        public static Vector128<long> LoadVector128(long* p) => LoadVector128(p);
        public static void Store(int* p, Vector128<int> v) => Store(p, v);
        public static int ConvertToInt32WithTruncation(Vector128<double> x) => ConvertToInt32WithTruncation(x);
        public static void Store(byte* p, Vector128<byte> v) => Store(p, v);
        public static Vector128<byte> PackUnsignedSaturate(Vector128<short> x, Vector128<short> y) => PackUnsignedSaturate(x, y);
        public static Vector128<int> UnpackHigh(Vector128<int> x, Vector128<int> y) => UnpackHigh(x, y);
        [Intrinsic] public new abstract class X64 : Sse.X64 { public static long ConvertToInt64WithTruncation(Vector128<double> x) => ConvertToInt64WithTruncation(x); }
    }
    [Intrinsic] public abstract unsafe class Sse41 : Sse2
    {
        public static Vector128<long> ConvertToVector128Int64(Vector128<uint> x) => ConvertToVector128Int64(x);
        public static Vector128<long> Multiply(Vector128<int> x, Vector128<int> y) => Multiply(x, y);
        public static Vector128<float> BlendVariable(Vector128<float> no, Vector128<float> yes, Vector128<float> mask) => BlendVariable(no, yes, mask);
    }
    [Intrinsic] public abstract class Bmi1 : X86Base { public static uint TrailingZeroCount(uint x) => TrailingZeroCount(x); }
    [Intrinsic] public abstract class Popcnt : X86Base { public static uint PopCount(uint x) => PopCount(x); }
    [Intrinsic] public abstract class Lzcnt : X86Base
    {
        public static uint LeadingZeroCount(uint x) => LeadingZeroCount(x);
        [Intrinsic] public new abstract class X64 : X86Base.X64 { public static ulong LeadingZeroCount(ulong x) => LeadingZeroCount(x); }
    }
    [Intrinsic] public abstract unsafe class Avx : Sse41
    {
        public static Vector256<long> InsertVector128(Vector256<long> x, Vector128<long> y, byte half) => InsertVector128(x, y, half);
        public static Vector256<float> InsertVector128(Vector256<float> x, Vector128<float> y, byte half) => InsertVector128(x, y, half);
        public static Vector256<int> ConvertToVector256Int32WithTruncation(Vector256<float> x) => ConvertToVector256Int32WithTruncation(x);
        public static Vector256<float> UnpackLow(Vector256<float> x, Vector256<float> y) => UnpackLow(x, y);
        public static Vector256<float> UnpackHigh(Vector256<float> x, Vector256<float> y) => UnpackHigh(x, y);
        public static Vector256<float> LoadVector256(float* p) => LoadVector256(p);
        public static Vector256<int> LoadVector256(int* p) => LoadVector256(p);
        public static Vector256<short> LoadVector256(short* p) => LoadVector256(p);
        public static Vector256<byte> LoadVector256(byte* p) => LoadVector256(p);
        public static void Store(float* p, Vector256<float> v) => Store(p, v);
        public static void Store(int* p, Vector256<int> v) => Store(p, v);
        public static void Store(short* p, Vector256<short> v) => Store(p, v);
        public static void Store(byte* p, Vector256<byte> v) => Store(p, v);
        public static void StoreAlignedNonTemporal(byte* p, Vector256<byte> v) => StoreAlignedNonTemporal(p, v);
        public static Vector256<float> BlendVariable(Vector256<float> no, Vector256<float> yes, Vector256<float> mask) => BlendVariable(no, yes, mask);
        public static Vector256<float> Blend(Vector256<float> x, Vector256<float> y, byte which) => Blend(x, y, which);
        public static Vector256<float> Shuffle(Vector256<float> x, Vector256<float> y, byte order) => Shuffle(x, y, order);
        public static Vector256<float> Permute2x128(Vector256<float> x, Vector256<float> y, byte order) => Permute2x128(x, y, order);
        public static Vector256<float> Reciprocal(Vector256<float> x) => Reciprocal(x);
        public static Vector256<float> ReciprocalSqrt(Vector256<float> x) => ReciprocalSqrt(x);
        public static Vector256<float> RoundToNearestInteger(Vector256<float> x) => RoundToNearestInteger(x);
        public static Vector256<int> ConvertToVector256Int32(Vector256<float> x) => ConvertToVector256Int32(x);
    }
    [Intrinsic] public abstract unsafe class Avx2 : Avx
    {
        public static Vector256<int> ConvertToVector256Int32(ushort* p) => ConvertToVector256Int32(p);
        public static Vector256<int> BroadcastScalarToVector256(int* p) => BroadcastScalarToVector256(p);
        public static Vector256<long> BroadcastScalarToVector256(long* p) => BroadcastScalarToVector256(p);
        public static Vector256<byte> Shuffle(Vector256<byte> x, Vector256<byte> order) => Shuffle(x, order);
        public static Vector256<short> MultiplyHighRoundScale(Vector256<short> x, Vector256<short> y) => MultiplyHighRoundScale(x, y);
        public static Vector256<byte> PackUnsignedSaturate(Vector256<short> x, Vector256<short> y) => PackUnsignedSaturate(x, y);
        public static Vector256<short> PackSignedSaturate(Vector256<int> x, Vector256<int> y) => PackSignedSaturate(x, y);
        public static Vector256<int> Shuffle(Vector256<int> x, byte order) => Shuffle(x, order);
        public static Vector256<int> Blend(Vector256<int> x, Vector256<int> y, byte which) => Blend(x, y, which);
        public static Vector256<long> Multiply(Vector256<int> x, Vector256<int> y) => Multiply(x, y);
        public static Vector256<int> ShiftLeftLogicalVariable(Vector256<int> x, Vector256<uint> n) => ShiftLeftLogicalVariable(x, n);
        public static Vector128<long> ShiftRightLogicalVariable(Vector128<long> x, Vector128<ulong> n) => ShiftRightLogicalVariable(x, n);
        public static Vector256<int> UnpackLow(Vector256<int> x, Vector256<int> y) => UnpackLow(x, y);
        public static Vector256<int> UnpackHigh(Vector256<int> x, Vector256<int> y) => UnpackHigh(x, y);
        public static Vector256<long> UnpackLow(Vector256<long> x, Vector256<long> y) => UnpackLow(x, y);
        public static Vector256<long> UnpackHigh(Vector256<long> x, Vector256<long> y) => UnpackHigh(x, y);
        public static Vector256<long> Permute2x128(Vector256<long> x, Vector256<long> y, byte order) => Permute2x128(x, y, order);
        public static Vector256<long> Permute4x64(Vector256<long> x, byte order) => Permute4x64(x, order);
        public static Vector256<int> GatherVector256(int* table, Vector256<int> index, byte scale) => GatherVector256(table, index, scale);
        public static Vector256<float> PermuteVar8x32(Vector256<float> x, Vector256<int> order) => PermuteVar8x32(x, order);
        public static void MaskStore(int* p, Vector256<int> mask, Vector256<int> v) => MaskStore(p, mask, v);
        public static int MoveMask(Vector256<byte> x) => MoveMask(x);
        public static Vector256<ushort> MultiplyHigh(Vector256<ushort> x, Vector256<ushort> y) => MultiplyHigh(x, y);
        public static Vector256<float> GatherVector256(float* table, Vector256<int> index, byte scale) => GatherVector256(table, index, scale);
    }
    [Intrinsic] public abstract unsafe class Fma : Avx
    {
        public static Vector128<float> MultiplyAdd(Vector128<float> x, Vector128<float> y, Vector128<float> z) => MultiplyAdd(x, y, z);
        public static Vector256<float> MultiplyAdd(Vector256<float> x, Vector256<float> y, Vector256<float> z) => MultiplyAdd(x, y, z);
        public static Vector256<float> MultiplyAddNegated(Vector256<float> x, Vector256<float> y, Vector256<float> z) => MultiplyAddNegated(x, y, z);
        public static Vector256<float> MultiplySubtract(Vector256<float> x, Vector256<float> y, Vector256<float> z) => MultiplySubtract(x, y, z);
    }
}
