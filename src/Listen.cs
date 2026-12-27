// Listen.cs - hears a whole song while its first moment plays: beats, bars, parts, drops, drums. How: docs/LISTEN.md.
//
// Same steps and same bits as listen.c of the C version: 32-bit floats where it has them, 64 where it has those, no fused
// multiply-add. Different: the song is heard at the rate of the file; from 88200 Hz on, 2 to 9 samples count as one.
// Written for size: steps of 10 ms, beats and bars are rows of a fixed length, every number has its place in the row.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

unsafe struct Part
{
    public int bar, bars, kind;                                             // first bar, how many; Listen.CALM ..
    public float power, better, low, climb;                                 // 0..1; how much more than the part before; bass; how much it grows
}

unsafe struct Heard
{
    public int sure;                                                        // Listen.BEATS and more: the beats; Listen.SURE: bars, parts, drops, too
    public float beat_sure, bar_sure;                                       // 0..1, .5 and more = sure
    public int steps, beats, bars, steady, metre, parts, best;              // steps of 10 ms; 1 = one tempo all the way; beats in most of the bars; the part that is the high point
    public float* beat, bar;                                                // seconds; of the ones
    public byte* place, level;                                              // place of the beat in the bar, 0 = the one; [6][steps]: low, mid, high, kick, snare, lead
    public Part* part;
}

[SkipLocalsInit]                                                             // room from stackalloc is not cleared first
static unsafe class Listen
{
    public const int NOTHING = 0, BEATS = 1, SURE = 2;                      // sure: only loudness and attacks count | beats, too | bars, parts and drops, too
    public const int CALM = 0, MIDDLE = 1, BUILD = 2, FULL = 3, DROP = 4;   // kinds of parts
    const int BANDS = 64, FINE = 4096, CURVES = 5;                          // a row of the picture: 64 bands, ln(1 + ..) * FINE
    const MethodImplOptions ONCE = MethodImplOptions.NoInlining;            // one copy instead of one at every call

    // ---- what everybody works on -------------------------------------------------------------------------------------
    struct Work
    {
        public float* pcm;                                                  // the song
        public long frames;
        public int rate, thin, n;                                           // thin: at high rates so many samples are heard as one; length of a window
        public float gain, right;                                           // right: 1, or -1: the right side is upside down
        public int* place, edge;
        public float* wave;
        public int steps;
        public ushort* pic;                                                 // [steps][BANDS]
        public sbyte* curve;                                                // [steps][CURVES]: attacks in five groups of bands, 24 = one spread above the usual
        public int* o;                                                      // [steps]: their sum, 64 = one spread
        public float* step;                                                 // [steps][STEP]
        public float* row;                                                  // [beats][ROW]: the beats in question
        public float* f;                                                    // [FEATS] what they are judged by, then the SIGNS
        public int beats;
        public double freq, phase;                                          // the steady grid: beats per step, where the first one lies
        public float top;                                                   // the best so far
    }
    // A step of 10 ms: attack and loudness of eight groups of bands, measured by what is usual in this song; kick, snare, what sings; the low end; a stroke
    const int STEP = 24, RISE = 0, LOUD = 8, KICK = 16, SING = 18, LOW = 19, HIT = 20, EIGHT = 8;
    // A beat: when (in steps), how long, log odds that it is a one, how much changes there, how loud are kick against snare, everything, bass, hats;
    // ten numbers; how much the drums around it know; 1 in a bar of four; what its sound is like
    const int ROW = 160, AT = 0, LONG = 1, ODDS = 2, NEWS = 3, NUM = 4, NUMBERS = 10, KNOW = 14, FOUR = 15, MEAN = 16, IS = 80, TURN = 84, TONE = 112, COLOURS = 45;
    // A bar: bass, loudness, attacks, hiss; how far a build-up breaks off there; how much is new; the best way to cut up to here, and how long its last part is; then as a beat; 14 groups: loudness, attacks
    const int BASS = 0, BODY = 1, HITS = 2, HISS = 3, SNAP = 4, NEW = 5, ONE = 6, BEST = 7, LAST = 8, GROUPS = 14, G_LOUD = TONE - 32, G_RISE = TONE - 16;

    static int cut(double x) => Sse2.ConvertToInt32WithTruncation(Vector128.CreateScalarUnsafe(x));
    static long cut64(double x) => Sse2.X64.ConvertToInt64WithTruncation(Vector128.CreateScalarUnsafe(x));
    [MethodImpl(ONCE)] static int round(double x) => cut(x + (x < 0 ? -.5 : .5));
    [MethodImpl(ONCE)] static f8 ln(f8 x)                                   // vlog() without fused multiply-add at the end: the bits of the C version
    {
        i8 i = vmax(x, F(1e-30f)).AsInt32();
        f8 m = ((i & I(0x7fffff)) | I(0x3f800000)).AsSingle();
        f8 p = mad(mad(mad(mad(mad(F(-.026457367f), m, F(.25573808f)), m, F(-1.0379165f)), m, F(2.3021655f)), m, F(-3.0995288f)), m, F(3.0485523f));
        return (p * (m - F(1)) + Vector256.ConvertToSingle((i >>> 23) - I(127))) * .693147181f;
    }
    [MethodImpl(ONCE)] static float log_2(float x) => ln(F(x)).ToScalar() * 1.44269504f;
    [MethodImpl(INLINE)] static float root(float x) => Vector256.Sqrt(F(x)).ToScalar();
    [MethodImpl(ONCE)] static int within(int x, int a, int z) => x > z ? z : x < a ? a : x;

    // Two blocks: all memory for the work goes back at the end, the other one is the result. Zeroed, 64-byte aligned.
    static byte* work, result;
    [MethodImpl(ONCE)] static float* row(nint n) { byte* p = work; work += n * 4 + 63 & ~63; return (float*)p; }
    public static byte* kept(int bytes) { byte* p = result; result += bytes + 63 & ~63; return p; }

    // Of n numbers, each `step` behind the last: the value that `share` of all stay below
    [MethodImpl(ONCE)]
    static float share_of(float* x, int n, int step, float share)
    {
        int* bin = (int*)row(4096);
        float top = 0;
        int i, left;
        float* p = x;
        for (i = n; i > 0; i--, p += step) top = max1(top, *p);
        if (top <= 0) return 0;
        for (i = n; i > 0; i--, x += step) bin[whole(max1(*x / top * 4095, 0))]++;
        for (left = whole(share * n), i = 0; i < 4095 && left >= bin[i]; i++) left -= bin[i];
        return (i + .5f) / 4096 * top;
    }
    // .. how far they lie from their mean
    [MethodImpl(ONCE)]
    static float spread_of(float* x, int n, int step, float* mean)
    {
        double s = 0, q = 0;
        for (int i = n; i > 0; i--, x += step) { double v = *x; s += v; q += v * v; }
        s /= n;
        *mean = (float)s;
        return root(max1(0, (float)(q / n - s * s)));
    }
    // .. and what brings them to one
    [MethodImpl(INLINE)] static float unit(float* x, int n, int step, float least, float* mean) => 1 / (spread_of(x, n, step, mean) + least);
    // Measures them by the number that `share` of them stay below; what is above `top` is cut off.
    [MethodImpl(ONCE)]
    static void measure(float* x, int n, float share, float top)
    {
        float unit = 1 / (share_of(x, n, STEP, share) + 1e-6f);
        for (; n > 0; n--, x += STEP) *x = min1(top, *x * unit);
    }
    // Brings the values between two places, `low` and `high` of the way from the smallest to the largest, to 0..1
    [MethodImpl(ONCE)]
    static void even_out(float* x, int n, int step, float low, float high, float least)
    {
        float a = 1e9f;
        int i;
        float* p = x;
        for (i = n; i > 0; i--, p += step) a = min1(a, *p);
        for (p = x, i = n; i > 0; i--, p += step) *p -= a;
        a = share_of(x, n, step, low);
        float unit = 1 / max1(share_of(x, n, step, high) - a, least);
        for (; n > 0; n--, x += step) *x = max1(0, min1(1, (*x - a) * unit));
    }

    // ---- 1. the picture of the sound --------------------------------------------------------------------------------
    // Fourier transform of n samples, eight at once. wave = one turn of the cosine; the sine is the same a quarter later.
    [MethodImpl(INLINE)] static void fft(f8* re, f8* im, int n, float* wave)
    {
        for (int half = n / 2, step = 1; half != 0; half /= 2, step *= 2)
            for (int j = 0; j < half; j++)
            {
                f8 c = F(wave[j * step]), s = F(wave[j * step + 3 * n / 4 & n - 1]);
                for (int i = j; i < n; i += 2 * half)
                {
                    f8 x = re[i] - re[i + half], y = im[i] - im[i + half];
                    re[i] += re[i + half]; im[i] += im[i + half];
                    re[i + half] = x * c + y * s; im[i + half] = y * c - x * s;
                }
            }
    }

    [MethodImpl(ONCE)] static void loud(int* to, f8 x) => Avx.Store(to, Avx.ConvertToVector256Int32(vmin(ln(x + F(1)) * FINE, F(65535))));

    // Sixteen steps of the picture. Each of the eight lanes carries two windows, one as the real and one as the imaginary part.
    static void sixteen(void* ctx, int part)
    {
        Work* q = (Work*)ctx;
        int n = q->n, thin = q->thin, t0 = part * 16, many = 17 * q->rate / thin / 100 + n, i, b, w;
        long from = (long)t0 * q->rate / 100;
        f8* re = stackalloc f8[2 * n + many / 8 + 4], im;                   // the two parts, 16 whole numbers, all samples that are needed
        re = (f8*)((nint)re + 31 & ~31); im = re + n;
        int* v = (int*)(im + n);
        float* mono = (float*)v + 16;
        for (i = 0; i < many; i++)
        {
            float x = 0;
            for (long f = from + (i - n / 2) * thin, end = f + thin; f < end; f++) if (f >= 0 && f < q->frames) x += q->pcm[2 * f] + q->pcm[2 * f + 1] * q->right;
            x *= .5f / thin;
            mono[i] = x > -8 && x < 8 ? x : 0;                              // also what is no number at all
        }
        for (w = 0; w < 16; w++)
        {
            float* x = mono + ((long)(t0 + w) * q->rate / 100 - from) / thin, to = (float*)((w & 1) != 0 ? im : re) + w / 2;
            for (i = 0; i < n; i++) to[8 * i] = x[i] * (.5f - .5f * q->wave[i]);
        }
        fft(re, im, n, q->wave);
        for (b = 0; b < BANDS; b++)
        {
            int k = q->edge[b], z = q->edge[b + 1];
            f8 even = f8.Zero, odd = even, size = F(q->gain * 31.25f / 2 * 2048 / n / (z - k));
            for (; k < z; k++)                                              // the two windows apart: even and odd part of the spectrum
            {
                int j = q->place[n - k];
                i = q->place[k];
                f8 ar = re[i] + re[j], ai = im[i] - im[j], br = im[i] + im[j], bi = re[j] - re[i];
                even += Vector256.Sqrt(ar * ar + ai * ai); odd += Vector256.Sqrt(br * br + bi * bi);
            }
            loud(v, even * size); loud(v + 8, odd * size);
            for (i = 0; i < 16 && t0 + i < q->steps; i++) q->pic[(nint)(t0 + i) * BANDS + b] = (ushort)v[(i & 1) * 8 + (i >> 1)];
        }
    }

    // The energy of n samples, left and right together; what is no number, or far too large for a sound, does not count
    [MethodImpl(ONCE)]
    static float energy(float* p, int n, float right)
    {
        float s = 0;
        for (; n > 0; n--, p += 2) { float x = p[0] + p[1] * right; if (x > -16 && x < 16) s += x * x; }
        return s;
    }

    static void picture(Work* q)
    {
        int rate = q->rate, hop = rate / 100, n = (int)(q->frames / hop / 8), i, k;
        // How loud is the song where it is loud? Pieces of 10 ms, every eighth: 90 % are softer than this. Left and right are heard together;
        // where one of them is upside down, that would be silence: then their difference.
        float* power = null;
        float all = -1;
        for (k = 1; k > -2; k -= 2)
        {
            float* p = row(n);
            float sum = 0;
            for (i = 0; i < n; i++) { float e = energy(q->pcm + (long)i * 16 * hop, hop, k); sum += e; p[i] = root(e / (4 * hop)); }
            if (sum > all) { all = sum; power = p; q->right = k; }
        }
        q->gain = min1(300, .27f / (share_of(power, n, 1, .9f) + 1e-9f));   // a soft master is heard as if it were as loud as others

        q->thin = rate < 88200 ? 1 : rate / 44100;
        for (n = 512; n < 2048 && n * 22 < rate;) n *= 2;                   // 1024 samples up to 22 kHz, then 2048
        q->n = n;
        q->place = (int*)row(n); q->wave = row(n); q->pic = (ushort*)row((nint)q->steps * BANDS / 2); q->edge = (int*)row(BANDS + 1);
        for (k = 0; k < n; k++)
        {
            q->wave[k] = sine((uint)k * (uint)(0x100000000 / n) + 0x40000000);
            for (int bit = 1, r = k; bit < n; bit *= 2, r >>= 1) q->place[k] = 2 * q->place[k] + (r & 1);       // the transform leaves its results in another order: k read backwards
        }
        for (i = 0, k = 1; ; k = within(round(30 * power2(i * (9.0588937f / BANDS)) * n / (rate / q->thin)), k + 1, n / 2))     // 30 Hz to 16 kHz in even steps to the ear
        {
            q->edge[i] = k;
            if (++i > BANDS) break;
        }
        spare_for((q->steps + 15) / 16, &sixteen, q);
    }

    // The bands a .. z - 1 of step t, added up
    [MethodImpl(ONCE)]
    static int sum_of(Work* q, int t, int a, int z)
    {
        ushort* p = q->pic + (nint)t * BANDS;
        int v = 0;
        for (; a < z; a++) v += p[a];
        return v;
    }
    // How much louder is it in step t than 30 ms before? Only the bands a .. z - 1 that grew count.
    [MethodImpl(ONCE)]
    static int rise(Work* q, int t, int a, int z)
    {
        ushort* p = q->pic + (nint)t * BANDS;
        int v = 0;
        for (; a < z && t >= 3; a++) { int d = p[a] - p[a - 3 * BANDS]; if (d > 0) v += d; }
        return v;
    }

    // ---- 2. attacks -------------------------------------------------------------------------------------------------
    // Five groups of bands: how much louder than 30 ms ago, compared with what is usual within three seconds to either side.
    static void attacks(Work* q)
    {
        const int NEAR = 300;
        System.ReadOnlySpan<byte> from = [0, 6, 16, 34, 48, 64];
        int* o = q->o;
        int n = q->steps, t;
        float* p, x = q->step;                                              // [0] attack, [1] spread, [2] sum of all groups
        for (int c = 0; c < CURVES; c++)
        {
            long s = 0, sq = 0;
            int a = from[c], z = from[c + 1];
            for (t = 0; t < n; t++) o[t] = rise(q, t, a, z);
            for (t = -NEAR, p = x; t < n; t++)                              // mean and spread of steps t - 300 .. t + 300
            {
                int new_ = t + NEAR, old = t - NEAR - 1;
                long v;
                if (new_ < n) { v = o[new_]; s += v; sq += v * v; }
                if (old >= 0) { v = o[old]; s -= v; sq -= v * v; }
                if (t < 0) continue;
                double many = within(new_, 0, n - 1) - within(old, -1, n), m = s / many;
                p[0] = (float)(o[t] - m);
                p[1] = root(max1(0, (float)(sq / many - m * m)));
                p += STEP;
            }
            float least = max1(.25f * share_of(x + 1, n, STEP, .9f), .03f * FINE * (z - a));
            for (t = 0, p = x; t < n; t++, p += STEP) p[0] = min1(4, max1(-1.5f, p[0] / max1(p[1], least)));
            x[-STEP] = p[0] = -1.5f;
            for (t = 0, p = x; t < n; t++, p += STEP)                       // the largest of three: a step early or late does not matter
            {
                float v = max1(p[0], max1(p[-STEP], p[STEP]));
                p[2] += v;
                q->curve[t * CURVES + c] = (sbyte)round(v * 24);
            }
        }
        for (t = 0, p = x; t < n; t++, p += STEP) o[t] = round(p[2] * 64);
    }

    // ---- 3. the beats -----------------------------------------------------------------------------------------------
    // All lengths of a beat from 28 to 109 steps (214 to 55 a minute) at every step: the best sum of attacks of a row of beats
    // that ends here with this length. The length may change from beat to beat, but that costs.
    const int LEAST = 28, MOST = 109, LENGTHS = MOST - LEAST + 1;
    static int beat_path(Work* q, float* beat)                              // their steps
    {
        int* w = (int*)row(LENGTHS * 128), cost = (int*)row(LENGTHS), taste = (int*)row(LENGTHS);
        int n = q->steps, best = -2000000000, bt = 0, bp = 0, count = 0, j, p;
        byte* back = (byte*)row((nint)n * LENGTHS / 4 + 1);
        for (j = 0; j < LENGTHS; j++)
        {
            float u = 1 / (2f * (j + LEAST) + 1), l = log_2(50f / (j + LEAST));
            cost[j] = round(400 * 64 * 2 * u * (1 + u * u / 3));            // 400 ln((p + 1) / p)
            taste[j] = round(64 * (-3 - 4 * l * l));
        }
        for (int t = 0; t < n; t++)
        {
            int* v = w + (t & 127) * LENGTHS;
            byte* g = back + (nint)t * LENGTHS;
            for (j = 0; j < LENGTHS; j++)
            {
                p = j + LEAST;
                v[j] = q->o[t];
                if (t >= p) v[j] += w[(t - p & 127) * LENGTHS + j] + round(.3 * q->o[t - p + (p + 1) / 2]) + taste[j];
                if (t >= n - p && v[j] > best) { best = v[j]; bt = t; bp = j; }
                g[j] = (byte)j;
            }
            for (j = 1; j < LENGTHS; j++) if ((p = v[j - 1] - cost[j - 1]) > v[j]) { v[j] = p; g[j] = g[j - 1]; }
            for (j = LENGTHS - 2; j >= 0; j--) if ((p = v[j + 1] - cost[j]) > v[j]) { v[j] = p; g[j] = g[j + 1]; }
        }
        for (; bt >= 0; bt -= LEAST + bp)
        {
            if (count > 0) bp = back[(nint)bt * LENGTHS + bp];
            beat[count++] = bt;
        }
        for (j = 0, p = count - 1; j < p; j++, p--) { float s = beat[j]; beat[j] = beat[p]; beat[p] = s; }
        return count;
    }

    // ---- 4. one steady grid? ----------------------------------------------------------------------------------------
    // Music made with machines has one exact tempo. The attack curve is turned with the frequency of half notes, beats, eighths
    // and sixteenths in pieces of 5 s; only the exact tempo lets all pieces point the same way.
    const int PIECE = 512, SETS = 4;
    struct Wave { public float re, im; }

    [MethodImpl(INLINE)] static double part(double x) { x -= cut64(x); return x < 0 ? x + 1 : x; }
    [MethodImpl(INLINE)] static void turn(Wave* w, double turns)              // e^(-2 pi i turns)
    {
        uint p = (uint)cut64(-part(turns) * 4294967296.0);
        w->re = sine(p + 0x40000000); w->im = sine(p);
    }
    [MethodImpl(INLINE)] static void times(Wave* a, Wave* b)
    {
        float re = a->re * b->re - a->im * b->im;
        a->im = a->re * b->im + a->im * b->re; a->re = re;
    }
    [MethodImpl(ONCE)] static float size(Wave* a) => root(a->re * a->re + a->im * a->im);

    // Tries f + j * step for j = -reach .. reach (all near f, or the pieces blur) and keeps what is better than the best so far.
    static void comb(Work* q, double f, double step, int reach, Wave* w)
    {
        System.ReadOnlySpan<float> weight = [.4f, 1, .9f, .7f];
        int n = q->steps, pieces = (n + PIECE - 1) / PIECE, i, k, t;
        Wave s, r, d;
        float mean = 0, mul;
        for (t = 0; t < n; t++) mean += (float)q->o[t] / n;
        for (i = 0; i < pieces; i++) for (k = 0, mul = .5f; k < SETS; k++, mul *= 2)
        {
            s.re = s.im = r.im = 0; r.re = 1;
            turn(&d, f * mul);
            for (t = i * PIECE; t < n && t < (i + 1) * PIECE; t++) { float v = q->o[t] - mean; s.re += v * r.re; s.im += v * r.im; times(&r, &d); }
            w[i * SETS + k] = s;
        }
        for (int j = -reach; j <= reach; j++)
        {
            float all = 0;
            for (k = 0, mul = .5f; k < SETS; k++, mul *= 2)
            {
                s.re = s.im = 0;
                for (i = 0; i < pieces; i++)
                {
                    turn(&d, (f + j * step) * mul * i * PIECE);
                    times(&d, w + i * SETS + k);
                    s.re += d.re; s.im += d.im;
                }
                all += weight[k] * size(&s);
            }
            if (all > q->top) { q->top = all; q->freq = f + j * step; }
        }
    }

    static void steady(Work* q)                                             // freq is about right
    {
        int n = q->steps, k, peak = 0;
        Wave* w = (Wave*)row((n / PIECE + 1) * SETS * 2);
        float top = -1;
        float* fold = row(128), flat = row(128);
        double from = q->freq, step = .25 / n;
        q->top = -1;
        for (k = -8; k <= 8; k++) comb(q, from * (1 + k * .0025), step, cut(.00125 * from / step) + 1, w);      // 2 % to either side, then finer
        for (step = .02 / n; step > .001 / n; step /= 10) { q->top = -1; comb(q, q->freq, step, 14, w); }
        double whole = round(q->freq * 6000) / 6000.0, off = (whole - q->freq) * n;
        if (off < .08 && off > -.08) q->freq = whole;                       // people like whole numbers: less than a twelfth of a beat away at the end of the song
        // all beats on top of each other, in 128 parts: the highest place
        for (k = 0; k < n; k++) if (q->o[k] > 0) fold[cut(part(k * q->freq) * 128)] += q->o[k];
        for (k = 0; k < 128; k++)
        {
            for (int j = -3; j <= 3; j++) flat[k] += fold[k + j & 127] * (4 - (j < 0 ? -j : j));
            if (flat[k] > top) { top = flat[k]; peak = k; }
        }
        float a = flat[peak - 1 & 127], z = flat[peak + 1 & 127];
        q->phase = part((peak + .5 + .5 * (a - z) / (a - 2 * top + z - 1e-9)) / 128);
    }

    // ---- 5. ten numbers for every beat, and what they say about the one ---------------------------------------------
    const int SIDES = 3;
    static System.ReadOnlySpan<sbyte> weight => [                           // [2 * SIDES + 1][NUMBERS], in 1/20
        -1,  2,  2,  0, -3,  7, -5,  1,  3,  1,   -5, -2,  0, -1, -2, -7,  2, -7, -3,  1,   -2, -1, -2,  2, -2,  3, -7,  4,  2, -2,
        10,  0,  1, -2, 15, -5, 14,  2, -2, -3,
        -4,  3,  1,  0, -9,  8,-11,  1, -1,  7,   -3, -1,  1, -1, -3, -7,  3, -9, -1, -6,    2, -2, -2,  1,  1,  3, -4,  7,  3,  1];

    static void groups(Work* q)
    {
        System.ReadOnlySpan<byte> e = [0, 8, 17, 29, 36, 41, 46, 53, 60];
        int n = q->steps, t;
        float mean;
        for (int g = 0; g < EIGHT; g++)
        {
            int a = e[g], z = e[g + 1];
            float u = 1f / (FINE * (z - a));
            float* x = q->step + g, p = x;
            for (t = 0; t < n; t++, p += STEP) { p[LOUD] = sum_of(q, t, a, z) * u; p[RISE] = rise(q, t, a, z) * u; }
            u = unit(x + LOUD, n, STEP, .05f, &mean);
            for (t = 0, p = x; t < n; t++, p += STEP) p[LOUD] = (p[LOUD] - mean) * u;
            measure(x, n, .98f, 1.5f);
        }
    }

    // The mean of every band over steps a .. z - 1, and its colour: how far each band stands out of its neighbours.
    [MethodImpl(ONCE)]
    static void average(Work* q, int a, int z, float* to)
    {
        int b, t;
        float* mean = to + MEAN;
        for (b = 0; b < BANDS; b += 8)
        {
            f8 sum = f8.Zero;
            for (t = a; t < z; t++) sum += Vector256.ConvertToSingle(Avx2.ConvertToVector256Int32(q->pic + (nint)t * BANDS + b));
            store(mean + b, sum * (1f / FINE / (z - a)));
        }
        for (b = 0; b < COLOURS; b++)
        {
            float s = 0;
            for (t = b - 2; t <= b + 2; t++) s += mean[5 + within(t, 0, COLOURS - 1)];
            to[TONE + b] = mean[5 + b] - s / 5;
        }
    }
    // Rows of m numbers: how far the mean of the k rows from row i on lies from the mean of the k rows before it, squared. Less where rows are missing.
    [MethodImpl(ONCE)]
    static float change(float* x, int m, int n, int i, int k)
    {
        int a = i < k ? i : k, z = n - i < k ? n - i : k;
        float all = 0;
        for (x += i * ROW; m > 0; m--, x++)
        {
            float d = 0;
            for (int l = -a; l < z; l++) { float v = x[l * ROW]; d += l < 0 ? v / a : -v / z; }
            all += d * d;
        }
        return all * (a < z ? a : z) / k;
    }

    // The ten numbers of every beat
    static void numbers(Work* q)
    {
        int n = q->beats, steps = q->steps, i, g, t;
        float* sum = row(3);
        for (i = 0; i < n; i++)
        {
            float* p = q->row + i * ROW;
            float at = p[AT], len = p[LONG];
            int t0 = within(round(at), 0, steps - 1), t1 = within(round(at + len), t0 + 1, steps),      // the first beat may lie a moment before the file
                half = within(round(at + len / 2), t0 + 1, t1), fourth = within(round(at + len / 4), t0 + 1, t1);
            average(q, t0, t1, p);
            for (g = 0; g < NUMBERS; g++) p[NUM + g] = 0;
            for (g = 0; g < EIGHT; g++)
            {
                float top = 0, v = 0;
                float* x = q->step + g;
                for (t = t0 - 4; t <= t0 + 4; t++) if (t >= 0 && t < steps) top = max1(top, x[t * STEP + RISE]);
                p[NUM + (g < 2 ? 0 : g < 3 ? 1 : g < 6 ? 2 : 3)] += top;
                int z = g < 2 ? half : fourth;
                for (t = t0; t < z; t++) v += x[t * STEP + LOUD];
                if (g < 2) p[NUM + 4] += v / 2 / (z - t0); else p[NUM + 5] += v / 6 / (z - t0);
            }
        }
        for (i = 1; i < n; i++)
        {
            float* p = q->row + i * ROW;
            for (int w = 1, k = NUM + 6; w <= 4; w *= 2, k++)               // w beats before, w beats after: another colour?
            {
                sum[0] = sum[1] = sum[2] = 0;                               // the products: before with before, with after, after with after
                for (int b = TONE; b < TONE + COLOURS; b++)
                {
                    float before = 0, after = 0;
                    for (int j = -w; j < w; j++) if (i + j >= 0 && i + j < n) if (j < 0) before += p[j * ROW + b]; else after += p[j * ROW + b];
                    sum[0] += before * before; sum[1] += before * after; sum[2] += after * after;
                }
                p[k] = 1 - sum[1] / root(sum[0] * sum[2] + 1e-6f);
            }
            p[NUM + 9] = root(change(q->row + MEAN, BANDS, n, i, 4) / BANDS);
        }
    }

    static sbyte* curve(Work* q, float t) => q->curve + within(round(t), 0, q->steps - 1) * CURVES;
    // What a soft beginning without drums says about the one counts less: chords come early or late there, drums do not. KNOW: 0..1 for every beat.
    static void drums_know(Work* q)
    {
        const int NEAR = 8;
        int n = q->beats, i, j;
        float* p, x = q->row, hit = row(n);
        for (i = 0, p = x; i < n; i++, p += ROW) { sbyte* v = curve(q, p[AT]); hit[i] = max1(0, v[0] + v[1] + v[2] + v[3] + v[4]); }
        for (i = 0, p = x; i < n; i++, p += ROW) for (j = i < NEAR ? 0 : i - NEAR; j <= i + NEAR && j < n; j++) p[KNOW] += hit[j];
        float full = 1 / (.6f * share_of(x + KNOW, n, ROW, .75f) + 1e-6f);
        for (i = 0, p = x; i < n; i++, p += ROW)
        {
            p[KNOW] = min1(1, p[KNOW] * full);
            p[ODDS] *= p[KNOW] * min1(1, 64f / n);                          // a loop that repeats a hundred times is one witness, not a hundred
        }
    }

    // Songs change on the one. Adds to the odds how far the change between the 8 beats before and the 8 after stands out from the
    // beats around; altogether not more than 20, for a fill that comes back every 8 bars is one witness, not twenty.
    static void turning_points(Work* q)
    {
        int n = q->beats, i;
        float middle, all = 1e-9f;
        float* p, x = q->row, extra = row(n);
        for (i = 1; i < n; i++) x[i * ROW + NEWS] = root(change(x + MEAN, BANDS, n, i, 8) / BANDS);
        float spread = 8 * unit(x + NEWS, n, ROW, .02f, &middle), sum = 0;
        for (i = 0, p = x + NEWS; i < n; i++, p += ROW)
        {
            float near = 0;
            for (int j = -3; j <= 3; j++) if (j != 0) near = max1(near, p[j * ROW]);
            sum += extra[i] = min1(4, max1(0, p[0] - near) * spread);
        }
        all = min1(1, 20 / (sum + all));
        for (i = 0, p = x; i < n; i++, p += ROW) p[ODDS] += extra[i] * all;
    }

    // The way through the bars. States: beat 1..3 of three, 1..4 of four. The ones earn what the odds say; a bar of another length
    // costs. Gives back how many beats are in bars of three.
    static int bar_path(Work* q, byte* place)
    {
        const int STATES = 7, NO = 127;
        System.ReadOnlySpan<sbyte> cost = [                                 // [state][state before]
            24, 24, 0, 24, 24, 24, 16,   0, 24, NO, NO, NO, NO, NO,   NO, 0, 24, NO, NO, NO, NO,
            24, 24, 16, 24, 24, 24, 0,   NO, NO, NO, 0, 24, NO, NO,   NO, NO, NO, NO, 0, 24, NO,   NO, NO, NO, NO, NO, 0, 24];
        int n = q->beats, s, r, i, three = 0;
        float* v = row(2 * STATES), w = v + STATES;
        byte* from = (byte*)row(n * 2 + 2);
        v[0] = v[1] = v[2] = -3;
        for (i = 0; i < n; i++)
        {
            for (s = 0; s < STATES; s++) w[s] = v[s];
            w[0] += q->row[i * ROW + ODDS]; w[3] += q->row[i * ROW + ODDS];
            for (s = 0; s < STATES; s++)
            {
                v[s] = -1e18f;
                for (r = 0; r < STATES; r++)
                {
                    int c = cost[s * STATES + r];
                    if (c != NO && w[r] - c > v[s]) { v[s] = w[r] - c; from[i * STATES + s] = (byte)r; }
                }
            }
        }
        for (s = 0, r = 1; r < STATES; r++) if (v[r] > v[s]) s = r;
        while (--i >= 0)
        {
            s = from[i * STATES + s];
            place[i] = (byte)(s < 3 ? s : s - 3);
            if (s < 3) three++; else q->row[i * ROW + FOUR] = 1;
        }
        return three;
    }

    // The bars of the path on top of each other: is the first beat really the one, or the second, the third, the fourth? For each beat of the
    // bar: the odds, attacks on its four sixteenths (without the low end), how much the colour changes there within 1, 2, 4 beats, the loudness.
    // Returns how far the best of the four is ahead of the second.
    const int TELLS = 9;
    static System.ReadOnlySpan<sbyte> bar_of => [                           // [4][TELLS], in 1/16
        10, -5, -10, -15, 0, 17, 21, -13, 13,   -3, -5, -4, 7, 3, -16, -8, 4, -8,   0, 5, 12, 0, -1, 2, -22, 12, 12,   -7, 4, 1, 8, -3, -3, 9, -3, -17];
    static float turn_bars(Work* q, byte* place)
    {
        int n = q->beats, by = 0, i, j;
        float* fold = row(4 * TELLS), many = row(4), p;
        float best = -1e9f, second = best;
        for (i = 0; i < 4; i++) many[i] = 1e-6f;
        for (i = 0, p = q->row; i < n; i++, p += ROW) if (p[FOUR] != 0)
            {
                float* f = fold + place[i] * TELLS;
                float w = p[KNOW];
                many[place[i]] += w;
                f[0] += p[ODDS] * max1(1, n / 64f) * w;
                for (j = 0; j < 4; j++)
                {
                    sbyte* v = curve(q, p[AT] + j * .25f * p[LONG]);
                    f[1 + j] += (v[1] + v[2] + v[3] + v[4]) * w / 96;
                    f[5 + j] += p[NUM + 6 + j] * w;
                }
            }
        for (i = 0; i < 4; i++)
        {
            float v = i != 0 ? 0 : .8f;                                     // in doubt as it is
            for (j = 0; j < 4 * TELLS; j++) { int k = i + j / TELLS & 3; v += bar_of[j] * fold[k * TELLS + j % TELLS] / many[k] / 16; }
            if (v > best) { second = best; best = v; by = i; } else if (v > second) second = v;
        }
        for (i = 0, p = q->row; i < n; i++, p += ROW) if (p[FOUR] != 0) place[i] = (byte)(place[i] - by & 3);
        return min1(6, best - second);
    }

    // ---- 6. which of the candidates? --------------------------------------------------------------------------------
    // The path and the grid may both lie beside what a listener would clap: half a beat off, twice or half as fast. Each way of
    // counting gets some numbers: what the attacks do on the beat and between, whether beats take turns, how fast it is, how
    // clear the ones are.
    const int FEATS = 43, SIGNS = 6;
    static System.ReadOnlySpan<sbyte> pick => [                             // in 1/32
        9, -9, -10, 19, 0,   -11, -12, 9, -2, 9,   -15, -15, 26, 21, -34,   -24,       // five curves: on the beat, half way, at the quarters; at the thirds
        31, 19, -10, 6,   48, -59,                                          // taking turns: snare against kick, all, bass, hats; tempo, its square
        81, 73, 38, 33, -85, 32, 86, -21, 22, 4,   23, 10, 19, 4, 89,       // the ten numbers; how clear the ones are
        2, 10,   15, 22, -14, -25];                                         // the grid, the grid moved by a quarter; how the low end falls after the beat, after the half

    static float judge(Work* q, int kind)
    {
        System.ReadOnlySpan<byte> at = [0, 12, 6, 18, 8, 16], share = [10, 10, 5, 5, 1, 1];         // in 1/24 of a beat, in 1/240
        int steps = q->steps, n = q->beats, k = n < 16 ? n & ~1 : 16, i, j, c;
        float* f = q->f, sum = row(8), usual = sum + 4, p;
        for (i = 0; i < FEATS; i++) f[i] = 0;
        for (i = 0, p = q->row; i < n; i++, p += ROW)
        {
            p[LONG] = i < n - 1 ? p[ROW + AT] - p[AT] : p[LONG - ROW];      // the last is as long as the one before
            for (j = 0; j < 6; j++)
            {
                sbyte* v = curve(q, p[AT] + at[j] / 24f * p[LONG]);
                for (c = 0; c < CURVES; c++) f[j > 3 ? 15 : (j > 1 ? 2 : j) * CURVES + c] += v[c] * (share[j] / 240f) / n;
                if (j > 0) continue;
                p[IS] = (v[1] + v[2] + v[3]) / 72f - v[0] / 16f; p[IS + 1] = (v[0] + v[1] + v[2] + v[3] + v[4]) / 120f; p[IS + 2] = v[0] / 24f; p[IS + 3] = v[4] / 24f;
                for (c = 0; c < 4; c++) usual[c] += p[IS + c] / n;
            }
        }
        for (i = 0, p = q->row; i < n; i++, p += ROW) for (j = 0; j < 4; j++)            // do they take turns? kick against snare, everything, bass, hats
        {
            float u = p[IS + j] - usual[j];
            if ((i & 1) != 0) u = -u;
            p[TURN + j] = u;
            sum[j] += i < k ? u : u - p[TURN + j - k * ROW];
            if (i >= k - 1) f[16 + j] += max1(sum[j], -sum[j]) / k / (n - k + 1);
        }
        float l = log_2(50 * (n - 1) / (p[AT - ROW] - q->row[AT]));
        f[20] = l; f[21] = l * l;
        numbers(q);
        for (i = 0, p = q->row; i < n; i++, p += ROW) p[ODDS] = -1.55f;
        for (k = 0; k < NUMBERS; k++)                                       // what do the ten numbers say?
        {
            float u = unit(q->row + NUM + k, n, ROW, .05f, f + 22 + k);
            for (i = 0, p = q->row; i < n; i++, p += ROW)
            {
                float v = (p[NUM + k] = min1(3, max1(-3, (p[NUM + k] - f[22 + k]) * u))) / 20;      // from now on measured by what is usual in this song
                for (j = -SIDES; j <= SIDES; j++) if (i - j >= 0 && i - j < n) p[ODDS - j * ROW] += v * weight[(j + SIDES) * NUMBERS + k];
            }
        }
        for (k = 3; k < 5; k++) f[27 + 2 * k] = (f[26 + 2 * k] = clearest(q, k, n / k + 1, &l)) - l;    // how far do the ones stand out, with bars of three (32, 33), of four (34, 35)?
        f[37] = kind >= 5 ? 1 : 0; f[38] = kind >= 10 ? 1 : 0;
        for (i = 0, p = q->row; i < n; i++, p += ROW)
        {
            if (p[ODDS] > 0) f[36] += 1f / n;
            for (c = 0; c < 2; c++)                                         // a kick dies away at once, a note of the bass stays: how much does the low end fall, after the beat and after the half?
            {
                int a = round(p[AT] + c * p[LONG] / 2) + 4, z = round(p[AT] + (c * .5f + .4f) * p[LONG]);
                if (a >= 0 && z < steps) for (j = 0; j < 2; j++) f[39 + 2 * c + j] += (q->step[a * STEP + LOUD + j] - q->step[z * STEP + LOUD + j]) / n;
            }
        }
        l = 0;
        for (i = 0; i < FEATS; i++) l += f[i] * pick[i] / 32;
        return l;
    }
    // Adds up the odds of every m-th beat (divided by `by`), and gives back the largest of the m sums and the second.
    [MethodImpl(ONCE)]
    static float clearest(Work* q, int m, float by, float* second)
    {
        float* s = row(4);
        float a = -1e9f, z = a;
        int i;
        for (i = 0; i < q->beats; i++) s[i % m] += q->row[i * ROW + ODDS] / by;
        for (i = 0; i < m; i++) if (s[i] > a) { z = a; a = s[i]; } else if (s[i] > z) z = s[i];
        *second = z;
        return a;
    }

    // The ways of counting that are compared: as found, off the beat, twice as fast, half as fast (two ways), a quarter off (two ways)
    static void recount(Work* q, int way, float* from, int n, float* to)
    {
        int m = 0;
        float len;
        for (int i = 0; i < n; i++)
        {
            len = i < n - 1 ? from[i + 1] - from[i] : 0;
            if (way == 0 || way == 2 || way == 3 + (i & 1)) to[m++ * ROW] = from[i];
            if (len > 0 && way != 0 && (way < 3 || way > 4)) to[m++ * ROW] = from[i] + len * (way < 3 ? .5f : way == 5 ? .25f : .75f);
        }
        len = 2 * to[0] - to[ROW];
        if (m >= 4 && len > -2) { to -= ROW; to[0] = len; m++; }            // a song may begin with a beat
        q->row = to; q->beats = m;
    }

    // ---- 7. parts: where does the song change, and what is each part? -------------------------------------------------
    const int LONGEST_PART = 40;

    // How good is a part of so many bars? People write 8 and 16.
    [MethodImpl(INLINE)] static float taste(int bars) => bars == 8 || bars == 16 ? 0 : bars == 4 ? -.7f : bars == 12 ? -.5f : bars == 24 ? -.3f : bars == 32 ? -.2f : (bars & 1) == 0 ? -1.2f : bars > 3 ? -1.8f : -2.5f;

    static void parts(Work* q, Heard* h)
    {
        System.ReadOnlySpan<byte> e = [0, 4, 8, 12, 18, 24, 31, 34, 37, 39, 42, 46, 50, 55, 60];
        int n = h->bars, i, j, b, g, many;
        if (n < 2) return;
        float* x = row((n + 1) * ROW), p, dev = row(COLOURS), mid = row(COLOURS);
        float scale, top = 1e-9f, most = -1;
        // 1. every bar in numbers: loudness and attacks of 14 groups of bands, colour
        for (i = 0, p = x; i < n; i++, p += ROW)
        {
            float end = i < n - 1 ? h->bar[i + 1] : 2 * h->bar[i] - h->bar[i - 1];
            int a = within(round(h->bar[i] * 100), 0, q->steps - 2), z = within(round(end * 100), a + 1, q->steps);
            average(q, a, z, p);
            for (g = 0; g < GROUPS; g++)
            {
                int up = 0, lo = e[g], hi = e[g + 1], w = hi - lo;
                float v = 0;
                for (b = lo; b < hi; b++) v += p[MEAN + b] / w;
                for (int t = a < 3 ? 3 : a; t < z; t++) { int d = sum_of(q, t, lo, hi) - sum_of(q, t - 3, lo, hi); if (d > 0) up += d; }
                float r = (float)up / (w * FINE) / (z - a);
                p[G_LOUD + g] = v; p[G_RISE + g] = r;
                p[BODY] += v / GROUPS;
                if (g < 3) p[BASS] += v / 3;
                if (g > 3) p[HITS] += r / (GROUPS - 4);
                if (g > 6) p[HISS] += (v - 6 * r) / (GROUPS - 7);
            }
        }
        // A build-up is a hiss that swells (loud, but without attacks) and breaks off at the drop: snap = how far it rose and fell
        for (b = 4; b < n; b++)
        {
            p = x + b * ROW;
            float before = 0, after = (p[HISS] + p[HISS + (b + 1 < n ? ROW : 0)]) / 2;
            many = 0;
            for (i = b < 8 ? -b : -8; i <= -4; i++) { before += p[i * ROW + HISS]; many++; }
            p[SNAP] = max1(0, p[HISS - ROW] - max1(before / many, after));
        }
        // what happens again and again is no build-up: take off what the fifth strongest has (more in long mixes)
        float usual = share_of(x + SNAP, n, ROW, 1 - 1 / 32f - 5f / n);
        for (i = 0, p = x; i < n; i++, p += ROW) p[SNAP] = min1(1.5f, max1(0, p[SNAP] - usual));
        // 2. how much is different after a bar line, compared with the bar lines around it (until 3., BEST holds how much is different)
        for (int set = 0; set < 3; set++)
        {
            float* from = x + G_LOUD + 16 * set;                            // G_LOUD, G_RISE, TONE
            even_out(x + set, n, ROW, .05f, .95f, 1e-6f);                   // BASS, BODY, HITS
            many = set < 2 ? GROUPS : COLOURS;
            usual = 0;
            for (j = 0; j < many; j++) { dev[j] = spread_of(from + j, n, ROW, mid + j); usual += dev[j] / many; }
            for (i = 0, p = from; i < n; i++, p += ROW) for (j = 0; j < many; j++) p[j] = (p[j] - mid[j]) / (dev[j] + .3f * usual + 1e-3f) / root(many);
            for (b = 1; b < n; b++) x[b * ROW + ONE] = change(from, many, n, b, 2) + change(from, many, n, b, 4);
            scale = unit(x + ROW + ONE, n - 1, ROW, 1e-9f, mid);
            for (i = 1, p = x + ROW; i < n; i++, p += ROW) p[BEST] += p[ONE] * scale;
        }
        for (b = 1; b < n; b++)
        {
            float s = 0;
            many = 0;
            for (i = b - 3; i <= b + 3; i++) if (i > 0 && i < n && i != b) { s += x[i * ROW + BEST]; many++; }
            if (many != 0) x[b * ROW + NEW] = x[b * ROW + BEST] - s / many;
        }
        scale = unit(x + ROW + NEW, n - 1, ROW, 1e-6f, mid);
        // 3. the best way to cut: great news at the cuts, lengths that people write
        for (j = 1, p = x + ROW; j <= n; j++, p += ROW)
        {
            p[BEST] = -1e18f;
            for (int l = 1; l <= j && l <= LONGEST_PART; l++)
            {
                float v = p[BEST - l * ROW] + (j == n ? 0 : p[NEW] * scale + 1.5f * p[SNAP] + taste(l));
                if (v > p[BEST]) { p[BEST] = v; p[LAST] = l; }
            }
        }
        Part* o = (Part*)kept((n + 2) * sizeof(Part)) + n + 1;              // from the last one back; an empty one before the first and after the last
        for (j = n; j != 0; j = o->bar) { o--; h->parts++; o->bars = whole(x[j * ROW + LAST]); o->bar = j - o->bars; }
        h->part = o;
        // 4. what is each part?
        for (i = 0; i < h->parts; i++, o++)
        {
            float middle = (o->bars - 1) * .5f, s = 0, v = 1e-9f;
            for (b = 0; b < o->bars; b++)
            {
                p = x + (o->bar + b) * ROW;
                o->low += p[BASS] / o->bars;
                o->power += (.5f * p[BASS] + .3f * p[BODY] + .2f * p[HITS]) / o->bars;
                s += (b - middle) * (p[BODY] + p[HITS]) / 2; v += (b - middle) * (b - middle);
            }
            o->climb = s / v * o->bars;
            top = max1(top, o->power);
        }
        for (i = 0, o = h->part; i < h->parts; i++, o++)
        {
            float w = o->power, after = o[1].power, snap = x[o->bar * ROW + SNAP], next = x[o[1].bar * ROW + SNAP];
            int kind = w > .8f * top ? FULL : w < .5f * top || o->low < .35f ? CALM : MIDDLE;
            o->better = w - o[-1].power;
            if ((kind != FULL && after > w + .15f && o->climb > .15f) || (next > .6f && after > .7f * top && next > snap)) kind = BUILD;
            else if (i != 0 && w > .7f * top && (snap > .6f || (w > o[-1].power + .12f && o->low > o[-1].low + .15f))) kind = DROP;
            o->kind = kind;
            float good = kind == DROP ? 1 + w + o->low - o[-1].low + snap / 2 : o->bars > 2 ? w : 0;
            if (good > most) { most = good; h->best = i; }
        }
    }

    // ---- 8. levels ----------------------------------------------------------------------------------------------------
    // Kick or snare? A kick is low and crack together, a snare is body and crack together: every such peak is a stroke. What hits
    // on the one is a kick for the most part, what hits on two and four a snare, what hits on the odd sixteenths neither. How each
    // kind sounds in this song (eight groups of bands over 40 ms, and how much the low end grows) then tells for every stroke
    // where it belongs.
    const int MARKS = EIGHT + 1, COUNT = 12, FAR = 13, KIND = 16, SPREAD = 3 * KIND, SOUND = 4 * KIND;
    static void strokes(Work* q, Heard* h)
    {
        int n = q->steps, sixteenths = h->metre * 4, t, j, k;
        float* s = row(5 * KIND), p, x = q->step, a;                        // kick, snare, neither: how each sounds, how many there are, how far this stroke is away; spread; this stroke
        for (k = 0; k < 3; k++) s[k * KIND + COUNT] = 1e-9f;
        for (t = 4; t < n - 4; t++)
        {
            p = x + t * STEP;
            float crack = p[RISE + 6] + p[RISE + 7];
            p[KICK] = root((p[RISE] + p[RISE + 1]) * crack); p[KICK + 1] = root(p[RISE + 2] * crack);
            p[LOW] = p[LOUD] + p[LOUD + 1];
        }
        for (k = KICK; k < KICK + 2; k++) measure(x + k, n, .99f, 1);
        for (t = 0; t < n; t++) x[t * STEP + HIT] = max1(x[t * STEP + KICK], x[t * STEP + KICK + 1]);
        for (int pass = 0; pass < 3; pass++)                                // the averages, how far strokes lie from them, and then all strokes
        {
            int i = 0;
            for (t = 4; t < n - 4; t++)
            {
                p = x + t * STEP;
                float v = p[HIT];
                int o = v > .2f ? 0 : -1;
                for (j = -4; j <= 4; j++) { float w = p[j * STEP + HIT]; if (w > v || (w == v && j < 0)) o = -1; }
                if (o < 0) { if (pass == 2) p[KICK] = p[KICK + 1] = 0; continue; }
                for (k = 0; k < EIGHT; k++) { a = p + LOUD + k; s[SOUND + k] = (a[0] + a[STEP] + a[2 * STEP] + a[3 * STEP]) / 4; }
                a = p + LOW;
                float grown = s[SOUND + EIGHT] = (a[STEP] + a[2 * STEP] + a[3 * STEP] + a[4 * STEP]) / 4 - (a[-4 * STEP] + a[-3 * STEP]) / 2;
                if (pass < 2)
                {
                    float at = t * .01f - .007f;
                    while (i < h->beats - 1 && h->beat[i + 1] <= at) i++;
                    if (i >= h->beats - 1 || at < h->beat[i]) continue;
                    at = (at - h->beat[i]) / (h->beat[i + 1] - h->beat[i]) * 4;
                    int near = round(at), place = (h->place[i] * 4 + near) % sixteenths;
                    o = place == 0 ? 0 : (place & 1) != 0 ? 2 : place == 4 || place == sixteenths - 4 ? 1 : -1;
                    if (at - near > .25f || near - at > .25f || o < 0) continue;
                    a = s + o * KIND;
                    if (pass == 0) a[COUNT]++;
                    for (k = 0; k < MARKS; k++)
                    {
                        float d = s[SOUND + k] - a[k];
                        if (pass == 0) a[k] += s[SOUND + k]; else s[SPREAD + k] += d * d;
                    }
                    continue;
                }
                for (j = 0; j < 3; j++)
                {
                    a = s + j * KIND;
                    a[FAR] = 0;
                    for (k = 0; k < MARKS; k++) { float d = s[SOUND + k] - a[k]; a[FAR] += d * d * s[SPREAD + k]; }
                    if (a[FAR] < s[o * KIND + FAR]) o = j;
                }
                if (h->sure == NOTHING) o = p[KICK] < p[KICK + 1] ? 1 : 0;  // without a beat nobody knows what sounds how
                p[KICK + 1] = o == 1 && v > .3f ? v : 0;
                float least = .6f * s[EIGHT];
                p[KICK] = o == 0 || (o == 1 && grown > least && s[KIND + EIGHT] > least) ? v : 0;       // a kick under every clap
            }
            bool wrong = pass == 0;
            for (k = MARKS; k-- > 0;)
            {
                a = s + k;
                if (pass == 0) for (j = 0; j < 3; j++) a[j * KIND] /= s[j * KIND + COUNT];
                if (pass == 1) a[SPREAD] = 1 / (a[SPREAD] / (s[COUNT] + s[KIND + COUNT] + s[2 * KIND + COUNT]) + .03f);
                if (k == EIGHT && !(a[KIND] > 1.3f * a[0] + .1f)) wrong = false;                        // counted from the wrong beat
                if (wrong) { float v = a[0]; a[0] = a[KIND]; a[KIND] = v; }
            }
        }
        for (k = KICK; k < KICK + 2; k++)                                   // the usual stroke of this song is a full one
        {
            float many = 0;
            for (t = 0; t < n; t++) if (x[t * STEP + k] > 0) many++;
            measure(x + k, n, 1 - many / 2 / n, 1);
        }
    }

    // Loud or soft between the quiet and the loud places of this song: bass, body, air, kick, snare, what sings. Each is there at
    // once and rings for 80 or 90 ms; only what sings rises and falls slowly, or the drums would show in it.
    static void levels(Work* q, Heard* h)
    {
        System.ReadOnlySpan<byte> from = [0, 17, 57, 0, 0, 30], to = [10, 29, 64, 0, 0, 50];
        int n = q->steps, t;
        byte* level = h->level;
        strokes(q, h);
        for (int k = 0; k < 6; k++)
        {
            int a = from[k], z = to[k];
            float v = 0;
            float* x = q->step + (z != 0 ? SING : KICK + k - 3), p;
            if (z != 0)
            {
                for (t = 0; t < n; t++) x[t * STEP] = sum_of(q, t, a, z);
                even_out(x, n, STEP, .08f, .97f, .1f * FINE * (z - a));
            }
            for (t = 0, p = x; t < n; t++, p += STEP)
            {
                float w = p[0];
                if (z != 0) w *= w;
                v = k == 5 ? v + (w - v) * (w > v ? .19f : .0975f) : max1(v * (k == 2 ? .8825f : .8947f), w);
                *level++ = (byte)whole(v * 255 + .5f);
            }
        }
    }

    // How likely are the beats right, and the bars? The last number of each row is set so that .5 is the point from which we dare:
    // beats that are right with 60 %, bars with 70 %.
    static System.ReadOnlySpan<short> trust => [                            // in 1/100
        // attacks on over between, rows of the same length, ahead of the same beat moved, the one over the off beats, the bar ahead of the bar turned, four in a bar
        214, 384, 43, 42, 0, 0, -558,
        0, 239, 55, 0, 72, -263, -233];

    static void hear(Work* q, Heard* h)
    {
        int steps = q->steps, i, j, m = 0, won = 0, most = (steps / 26 + 8) * 2;    // beats, twice as fast as the fastest
        h->steps = steps;
        h->level = kept(6 * steps);
        if (steps < 200) return;
        q->curve = (sbyte*)row(steps * CURVES / 4 + 1); q->o = (int*)row(steps); q->step = row((steps + 2) * STEP) + STEP; q->f = row(FEATS + SIGNS);
        attacks(q);
        groups(q);
        float* path = row(most), grid = row(most), rows = row((most + 8) * ROW) + 4 * ROW, p, f = q->f, sign = f + FEATS;
        int n = beat_path(q, path);
        if (n < 4) return;
        for (i = 0; i < n - 1; i++) grid[i] = path[i + 1] - path[i];
        float middle = share_of(grid, n - 1, 1, .5f);                       // the usual length of a beat
        float same = 0, top = -1e9f;
        double sum = 0, many = 0;
        for (i = 0; i < n - 1; i++) { float d = grid[i]; if (d < 1.1f * middle && d > .9f * middle) { sum += d; many++; } }
        q->freq = many / sum;
        steady(q);
        double freq = q->freq, phase = q->phase;
        int by = n > 32 ? 16 : n / 2;                                       // rows of 16 beats: how many of them last exactly as long as the grid says?
        for (i = 0; i + by < n; i++) { double d = path[i + by] - path[i] - by / freq; if (d < 2.1 && d > -2.1) same += 1 / (float)(n - by); }
        for (; (m + phase) / freq < steps - 1; m++) grid[m] = (float)((m + phase) / freq);
        float* score = row(12);
        for (j = 0; ; j++)
        {
            if (j == 12 && top < -1e8f) return;
            int k = j == 12 ? won : j;                                      // at the end the best once more
            if (j < 12) score[j] = -1e9f;
            if (k < 5) recount(q, k, path, n, rows); else recount(q, k - 5, grid, m, rows);
            p = q->row;
            i = q->beats;
            if (i < 4) continue;
            float len = (p[(i - 1) * ROW] - p[0]) / (i - 1);
            if (len >= 26 && len <= 150)
            {
                float v = judge(q, k);
                if (j == 12) break;
                if (k < 5 && same > .45f) v--;                              // where there is an exact grid, the path has to be clearly better
                score[k] = v;
                if (v > top) { top = v; won = k; }
            }
        }
        n = q->beats;
        p = q->row;
        drums_know(q);
        turning_points(q);
        h->place = kept(n); h->beat = (float*)kept(n * 4); h->bar = (float*)kept(n * 4);
        h->metre = bar_path(q, h->place) * 2 > n ? 3 : 4;
        float ahead = turn_bars(q, h->place), one = 0;
        h->beats = n;
        int way = won < 5 ? 0 : 5;
        if (way != 0) h->steady = 1;
        for (i = 0; i < n; i++, p += ROW)                                   // the steps of the path are whole ones: smoothed a little
        {
            float x = h->steady == 0 && i != 0 && i < n - 1 ? (p[AT - ROW] + 2 * p[AT] + p[AT + ROW]) / 4 : p[AT];
            x = h->beat[i] = x * .01f - (h->steady != 0 ? .007f : .009f);
            if (h->place[i] == 0) { h->bar[h->bars++] = x; one += p[ODDS] / 8; }
            else if (2 * h->place[i] != h->metre) one -= p[ODDS] / 16;
        }
        // how sure? A few signs, weighed together
        System.ReadOnlySpan<byte> kin = [0, 0, 1, 2, 2, 0, 0];              // ways of counting (see recount) with the same length of a beat
        for (i = 0; i < CURVES; i++) sign[0] += (f[i] - (f[5 + i] + f[10 + i]) / 2) / CURVES;
        sign[1] = same; sign[2] = 4; sign[3] = max1(-4, min1(4, one));
        for (i = way; i < (way != 0 ? 12 : 5); i++) if (i != won && kin[i - way] == kin[won - way]) sign[2] = min1(sign[2], top - score[i]);
        if (h->metre == 4) { sign[4] = ahead; sign[5] = 1; }
        float* sure = &h->beat_sure;                                        // beat_sure, bar_sure
        for (j = 0; j < 2 && n >= 16; j++)                                  // a few beats prove nothing
        {
            float v = trust[j * (SIGNS + 1) + SIGNS] / 100f;
            for (i = 0; i < SIGNS; i++) v += trust[j * (SIGNS + 1) + i] / 100f * sign[i];
            sure[j] = 1 / (1 + exp1(-v));
        }
        sure[1] = min1(sure[0], sure[1]);
        h->sure = sure[0] < .5f ? NOTHING : sure[1] < .5f ? BEATS : SURE;
        parts(q, h);
        levels(q, h);
    }

    // The picture has steps of 10 ms. All beats of a steady grid on top of each other show in steps of 2.5 ms where the attack
    // lies: seconds from the beats to it.
    static float late(Work* q, Heard* h)
    {
        const int SIDE = 24, REACH = 8, MANY = 2 * SIDE + 3, MOST_BEATS = 1000;
        int hop = q->rate / 400, n = h->beats, skip = n / MOST_BEATS + 1, many = 0, at = 0, i, j;
        float* e = row((n / skip + 1) * MANY), fold = row(MANY), p = e;
        float best = -1e9f, sum = 1e-9f, off = 0;
        for (i = 0; i < n; i += skip)
        {
            long from = cut64(h->beat[i] * (double)q->rate + .5) - (SIDE + 2) * hop;
            if (from < 0 || from + MANY * hop > q->frames) continue;
            for (j = 0; j < MANY; j++) *p++ = root(energy(q->pcm + 2 * (from + j * hop), hop, q->right) / hop);
            many++;
        }
        float quiet = 1 / (share_of(e, many * MANY, 1, .9f) * .05f + 1e-7f);
        for (p = e; --many >= 0; p += MANY) for (j = MANY - 1; j > 1; j--)
            fold[j] += max1(0, min1(2, log_2(1 + p[j] * quiet) - log_2(1 + p[j - 2] * quiet)));
        fold += SIDE + 2;
        for (j = -REACH; j <= REACH; j++)
        {
            p = fold + j;
            float v = p[-2] + 2 * p[-1] + 3 * p[0] + 2 * p[1] + p[2];
            if (v > best) { best = v; at = j; }
        }
        best = share_of(fold - SIDE - 2, MANY, 1, .5f);
        for (j = at - 2; j <= at + 2; j++) { float v = max1(0, fold[j] - best); sum += v; off += v * j; }
        return off / sum * hop / q->rate;
    }

    // give() it back; null = nothing to hear, or no memory. `bytes`: so much stands at the beginning of the block, the first of it is Heard.
    const int WORK = 448, RESULT = 9;                                       // bytes a step. Counted: at most 398 and 7.6, and .6 MB once, for that 4096 steps more
    [MethodImpl(ONCE)] public static Heard* listen(float* pcm, long frames, int rate, int bytes)
    {
        nint n = (nint)(frames * 100 / rate) + 4096;
        byte* all = (byte*)take(n * WORK);
        Heard* h = (Heard*)take(n * RESULT);
        if (all == null || h == null) { give(all); give(h); return null; }
        work = all; result = (byte*)h;
        kept(bytes);
        Work* q = (Work*)row(64);
        q->pcm = pcm; q->frames = frames; q->rate = rate; q->steps = (int)(frames * 100 / rate) + 1;
        picture(q);
        hear(q, h);
        if (h->steady != 0)
        {
            float by = late(q, h);
            for (int i = 0; i < h->beats; i++) h->beat[i] += by;
            for (int i = 0; i < h->bars; i++) h->bar[i] += by;
        }
#if TEST
        used = (float)(work - all) / n; used_result = (float)(result - (byte*)h) / n;
#endif
        give(all);
        return h;
    }
#if TEST
    public static float used, used_result;                                  // bytes a step
#endif
}
