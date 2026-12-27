// Decode.cs - music files into samples: which kind of file it is, WAV, and the change to the rate of the sound card.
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

    [MethodImpl(ONCE)] static long least(long a, long b) => a < b ? a : b;
    static uint little(byte* p, int n) { uint v = 0; while (n-- != 0) v = v << 8 | p[n]; return v; }
    [MethodImpl(INLINE)] static bool usual(int rate) => rate >= 8000 && rate <= 400000;
    [MethodImpl(ONCE)] static int pieces(long all, int size) => (int)((all + size - 1) / size);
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

    // ---- the beginning first ---------------------------------------------------------------------------------------
    // If this is set, decode() calls it when about the first minute is there. The rest follows, much faster than it is listened to.
    public static delegate*<float*, long, int, void> begun;
    struct Rest { public delegate*<void*, int, void> fn; public void* ctx; public int first; }
    static void rest(void* ctx, int i) { Rest* r = (Rest*)ctx; r->fn(r->ctx, r->first + i); }

    static void in_order(int n, delegate*<void*, int, void> fn, void* ctx, float* pcm, long frames, int rate)      // all pieces on all cores
    {
        Rest r;
        r.fn = fn; r.ctx = ctx; r.first = (int)least((long)n * 60 * rate / (frames + 1) + 1, n);
        spare_for(r.first, fn, ctx);
        if (begun != null) begun(pcm, frames, rate);
        spare_for(n - r.first, &rest, &r);
    }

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
                if (w->size == 8) { float f = (float)*(double*)p; v = *(uint*)&f; }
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
            if (!usual(*rate) || w.size < 1 || w.block < w.size || !(w.kind == 1 ? w.size <= 4 : w.kind == 3 && w.size is 4 or 8)) return false;
            w.data = p;
            w.frames = least(size / w.block, LONGEST);
            if (w.frames == 0 || (w.pcm = (float*)take((nint)w.frames * 8)) == null) return false;
            in_order(pieces(w.frames, STRETCH), &wav_piece, &w, w.pcm, w.frames, *rate);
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
    // sine and cosine to twelve digits
    static double sin(double x)
    {
        double q = x * .31830988618379067, n = (long)(q + (x < 0 ? -.5 : .5)), y = x - n * 3.14159265358979323846, z = y * y;
        y += y * z * (-1.6666666666640e-1 + z * (8.3333333164e-3 + z * (-1.98412631e-4 + z * (2.7555e-6 - z * 2.3889859e-8))));
        return ((long)n & 1) != 0 ? -y : y;
    }
    static double cos(double x) => sin(x + 1.5707963267948966);

    const int AROUND = 80, STEPS = 1024, MOST_TAPS = 2048;
    public struct Rate { public int from, to, steps, taps; }                // the weights stand 64 bytes further on

    public static Rate* rate_new(int from, int to)                          // give() it back; null = no memory
    {
        int a = from, b = to;
        while (b != 0) { int left = a % b; a = b; b = left; }               // the largest number that divides both
        int steps = (int)least(to / a, STEPS), taps = from > to ? (int)((long)AROUND * from / to + 7) & ~7 : AROUND;      // to a lower rate: what is too high for it has to go
        Rate* r = taps > MOST_TAPS ? null : (Rate*)take(64 + (nint)steps * taps * 8);
        if (r == null) return null;
        r->from = from / a; r->to = to / a; r->steps = steps; r->taps = taps;
        float* w = (float*)r + 16;
        float cut = from > to ? (float)to / from : 1;
        for (int i = 0; i < steps; i++) for (int j = 0; j < taps; j++, w += 2)
        {
            double x = 3.14159265358979 * ((double)i / steps + taps / 2 - 1 - j), c = cos(x / (taps / 2)), v = x == 0 ? cut : sin(cut * x) / x;
            w[0] = w[1] = (float)(v * (.21747 + c * (.45325 + c * (.28256 + c * .04672))));
        }
        return r;
    }

    // The same music at another rate, while it plays: n frames from `first` on. After the last frame of the song its first one follows.
    public static void rate_play(Rate* r, float* pcm, long frames, long first, float* to, long n)
    {
        Hall room; float* edge = (float*)&room;
        for (; n-- > 0; first++, to += 2)
        {
            long at = first * r->from, from = at / r->to % frames - r->taps / 2 + 1;
            float* w = (float*)r + 16 + at % r->to * r->steps / r->to * (2 * r->taps), p = pcm + 2 * from;
            if (from < 0 || from + r->taps > frames)                        // round the end
            {
                for (int j = 0; j < 2 * r->taps; j++) edge[j] = pcm[(from + j / 2 + frames) % frames * 2 + (j & 1)];
                p = edge;
            }
            f8 sum = f8.Zero;
            for (int j = 0; j < 2 * r->taps; j += 8) sum = mad(load(p + j), load(w + j), sum);
            Vector128<float> two = sum.GetLower() + sum.GetUpper();
            Sse.StoreLow(to, two + Sse.MoveHighToLow(two, two));
        }
    }
}
