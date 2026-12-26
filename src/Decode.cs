// Decode.cs - music files into samples: which kind of file it is, WAV, and the change to another sampling rate.
// FLAC is in Flac.cs, MP3 in Mp3.cs. All of it is our own, nothing comes from the system.
//
// decode(): the whole file is in memory, followed by PAD readable bytes (the bit readers look a little ahead).
// Gives left, right, left, right.. as floats, -1..1, in memory from take(); one channel goes to both sides, of more than
// two only the first two play. Returns false if this is no such file. It uses all cores and is never harmed by a broken
// file: what cannot be read stays silent.
using System.Buffers.Binary;
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

[SkipLocalsInit]
static unsafe partial class Decode
{
    public const int PAD = 64, LONGEST = 1 << 28;                           // frames: 100 minutes at 44100, 2 GB
    const int STRETCH = 1 << 16;                                            // frames for one core at a time
    const MethodImplOptions INLINE = MethodImplOptions.AggressiveInlining;

    static long least(long a, long b) => a < b ? a : b;
    static uint little(byte* p, int n) { uint v = 0; while (n-- != 0) v = v << 8 | p[n]; return v; }
    static bool usual(int rate) => rate >= 4000 && rate <= 400000;
    static int pieces(long all, int size) => (int)((all + size - 1) / size);
    static void zero(void* p, nint bytes)
    {
        byte* q = (byte*)p, end = q + bytes;
        for (; q + 32 <= end; q += 32) Avx.Store(q, Vector256<byte>.Zero);
        while (q < end) *q++ = 0;
    }

    // ---- bits ------------------------------------------------------------------------------------------------------
    // A place in a row of bits, the highest bit of a byte first. Never reads further than 8 bytes after `bytes`.
    struct Bits { public byte* data; public nint bytes, pos; }
    [MethodImpl(INLINE)] static ulong next64(byte* p) => BinaryPrimitives.ReverseEndianness(*(ulong*)p);
    [MethodImpl(INLINE)] static int zeros(ulong x) => (int)Lzcnt.X64.LeadingZeroCount(x);      // before the first 1
    static ulong peek(Bits* b)                                              // at least 57 bits, the first one on top
    {
        nint at = b->pos >> 3;
        return next64(b->data + (at < b->bytes ? at : b->bytes)) << (int)(b->pos & 7);
    }
    static uint get(Bits* b, int n) { ulong w = peek(b); b->pos += n; return (uint)(w >> 1 >> (63 - n)); }      // 0..32 bits

    // ---- WAV -------------------------------------------------------------------------------------------------------
    struct Wav { public byte* data; public float* pcm; public long frames; public int size, block, kind; }

    static void wav_piece(void* ctx, int i)
    {
        Wav* w = (Wav*)ctx;
        for (long k = (long)i * STRETCH, end = least(k + STRETCH, w->frames); k < end; k++)
            for (int side = 0; side < 2; side++)
            {
                byte* p = w->data + k * w->block + (side != 0 && w->block > w->size ? w->size : 0);
                uint v = little(p, w->size) << (32 - 8 * w->size);
                if (w->kind == 3 && v << 1 >= 0x90000000) v = 0;            // a float that is no number, or far too large for a sound
                w->pcm[2 * k + side] = w->kind == 3 ? *(float*)&v : (int)(w->size == 1 ? v ^ 0x80000000 : v) * (1 / 2147483648f);
            }
    }

    static bool decode_wav(byte* file, nint bytes, float** stereo, long* frames, int* rate)
    {
        Wav w = default;
        nint at = 12, size;
        for (; at + 8 <= bytes; at += 8 + size + (size & 1))                // a row of boxes: name, size, content
        {
            byte* p = file + at + 8;
            size = (nint)least(little(p - 4, 4), bytes - at - 8);           // cut off, or never filled in
            uint name = little(p - 8, 4);
            if (name == 0x20746d66 && size >= 16)                           // "fmt "
            {
                w.kind = (int)little(p, 2);
                if (w.kind == 0xfffe && size >= 26) w.kind = (int)little(p + 24, 2);
                *rate = (int)little(p + 4, 4);
                w.block = (int)little(p + 12, 2);
                w.size = (int)(little(p + 14, 2) + 7) / 8;
            }
            if (name != 0x61746164) continue;                               // "data"
            if (!usual(*rate) || w.size < 1 || w.size > 4 || w.block < w.size || (w.kind != 1 && !(w.kind == 3 && w.size == 4))) return false;
            w.data = p;
            w.frames = least(size / w.block, LONGEST);
            if (w.frames == 0 || (w.pcm = (float*)take((nint)w.frames * 8)) == null) return false;
            par_for(pieces(w.frames, STRETCH), &wav_piece, &w);
            *stereo = w.pcm;
            *frames = w.frames;
            return true;
        }
        return false;
    }

    // ---- which is it? ----------------------------------------------------------------------------------------------
    public static bool decode(byte* file, nint bytes, float** stereo, long* frames, int* rate)
    {
        while (bytes > 10 && (little(file, 4) & 0xffffff) == 0x334449)      // "ID3": names and pictures of an MP3 (some put it before others, too)
        {
            nint skip = 10 + (file[6] << 21 | file[7] << 14 | file[8] << 7 | file[9]);
            if (skip >= bytes) return false;
            file += skip; bytes -= skip;
        }
        if (bytes < 44) return false;
        uint name = little(file, 4);
        return name == 0x43614c66 ? decode_flac(file, bytes, stereo, frames, rate)                                          // "fLaC"
             : name == 0x46464952 && little(file + 8, 4) == 0x45564157 ? decode_wav(file, bytes, stereo, frames, rate)      // "RIFF" "WAVE"
             : decode_mp3(file, bytes, stereo, frames, rate);
    }

    // ---- another rate ----------------------------------------------------------------------------------------------
    // Between two samples a sound is the sum of all samples around, each one weighted with sin(x)/x of its distance. A window
    // (Blackman's and Harris') lets the weights fade out after 40 of them on both sides: flat up to 20 kHz, mirror tones 90 dB
    // down. 44100 to 48000 is 147 to 160: only 160 different distances ever happen, so their weights are worked out once.
    const int AROUND = 80, STEPS = 1024;
    struct Rate { public float* data, pcm, weight; public long frames, count; public int from, to, steps, taps; }

    static void rate_piece(void* ctx, int i)
    {
        Rate* r = (Rate*)ctx;
        float* edge = stackalloc float[4096];
        for (long k = (long)i * STRETCH, end = least(k + STRETCH, r->count); k < end; k++)
        {
            long at = k * r->from, first = at / r->to - r->taps / 2 + 1;
            float* w = r->weight + at % r->to * r->steps / r->to * (2 * r->taps), p = r->data + 2 * first;
            if (first < 0 || first + r->taps > r->frames)                   // before the beginning and after the end is silence
            {
                for (int j = 0; j < 2 * r->taps; j++) edge[j] = first + j / 2 >= 0 && first + j / 2 < r->frames ? p[j] : 0;
                p = edge;
            }
            f8 sum = f8.Zero, more = sum;                                   // two sums: the processor works on one while the other is not ready yet
            for (int j = 0; j < 2 * r->taps; j += 16)
            {
                sum = mad(load(p + j), load(w + j), sum);
                more = mad(load(p + j + 8), load(w + j + 8), more);
            }
            sum += more;
            Vector128<float> two = sum.GetLower() + sum.GetUpper();
            Sse.StoreLow(r->pcm + 2 * k, two + Sse.MoveHighToLow(two, two));
        }
    }

    // sine and cosine to twelve digits
    static double sin(double x)
    {
        double q = x * .31830988618379067, n = (long)(q + (x < 0 ? -.5 : .5)), y = x - n * 3.14159265358979323846, z = y * y;
        y += y * z * (-1.6666666666640e-1 + z * (8.3333333164e-3 + z * (-1.98412631e-4 + z * (2.7555e-6 - z * 2.3889859e-8))));
        return ((long)n & 1) != 0 ? -y : y;
    }
    static double cos(double x) => sin(x + 1.5707963267948966);

    // The same music at another rate, again in memory from take(). *frames changes, too. null = no memory.
    public static float* resample(float* stereo, long* frames, int from, int to)
    {
        int a = from, b = to;
        while (b != 0) { int rest = a % b; a = b; b = rest; }               // the largest number that divides both
        Rate r = default;
        r.data = stereo; r.frames = *frames; r.from = from / a; r.to = to / a;
        r.steps = (int)least(r.to, STEPS);
        r.taps = from > to ? (int)((long)AROUND * from / to + 7) & ~7 : AROUND;     // to a lower rate: what is too high for it has to go
        r.count = *frames * r.to / r.from;
        if (r.taps > 2048 || r.count > LONGEST || (r.pcm = (float*)take((nint)r.count * 8)) == null || (r.weight = (float*)take((nint)r.steps * r.taps * 8)) == null) return null;
        float cut = from > to ? (float)to / from : 1;
        for (int i = 0; i < r.steps; i++) for (int j = 0; j < r.taps; j++)
        {
            double x = 3.14159265358979 * ((double)i / r.steps + r.taps / 2 - 1 - j), c = cos(x / (r.taps / 2)), w = x == 0 ? cut : sin(cut * x) / x;
            r.weight[(i * r.taps + j) * 2] = r.weight[(i * r.taps + j) * 2 + 1] = (float)(w * (.21747 + c * (.45325 + c * (.28256 + c * .04672))));
        }
        par_for(pieces(r.count, STRETCH), &rate_piece, &r);
        give(r.weight);
        *frames = r.count;
        return r.pcm;
    }
}
