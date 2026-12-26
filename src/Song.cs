// Song.cs - somebody's own song: where are the beats, the bars, the drops? docs/MUSIC.md explains the way it is found.
//
// 1. Five bands, 200 times a second: how loud, and how suddenly louder (attacks).
// 2. Beats a minute: the tempo between 120 and 180 whose beats, eighths and sixteenths fit the attacks best,
//    first in pieces of the song, then along the whole of it.
// 3. The beat: where in the beat period kick and snare fall.
// 4. The bar and the phrase of eight bars: snares belong on two and four, kicks on one, and songs change on phrases.
// 5. Drops: bars where it gets louder and stays loud. The show begins eight bars before the strongest.
//
// analyse() works in its own thread while the show goes on with the old music. The samples (left, right, left, right,
// about -1..1) stay where they are until the next call. The song does not begin at its first second but at a good place:
// that is second 0 and bar 0 of at(); after the end it goes on with the beginning of the file, up to the good place.
// The five bands lie side by side in one register, and so do eight tempos: every one gets the bits it would get alone.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

[SkipLocalsInit]
unsafe struct Song
{
    const int BANDS = 5, LEVELS = 6;                                        // bass, body, middle, crack, air | low, mid, high, kick, snare, lead
    public static volatile Song* own;                                       // null = the built-in music

    public float* pcm;
    public long frames, start;                                              // where the show begins, in frames
    public int rate, hop, count, bars_to_start, turn;                       // samples a step, steps, bar of the show = bar of the song - bars_to_start
    public double bar0, bar;                                                // second of bar 0 in the file, seconds a bar
    public byte* level;                                                     // [LEVELS][count]
#if TEST
    public double bpm, raw_bpm; public int bars, phrase, drop;
#endif

    // The three songs the films were made for are known exactly: length, tempo, second of bar 0, bar of the main drop.
    static System.ReadOnlySpan<double> known => [197.972, 137, .0013, 64, 236.426, 134, .2258, 32, 309.497, 175, .0020, 64];

    static float larger(float a, float b) => a > b ? a : b;
    static float smaller(float a, float b) => a < b ? a : b;
    static float root(float x) => Vector256.Sqrt(F(x)).ToScalar();
    [MethodImpl(MethodImplOptions.NoInlining)]
    static int down(double x) { int i = Sse2.ConvertToInt32WithTruncation(Vector128.CreateScalarUnsafe(x)); return i > x ? i - 1 : i; }       // rounds down
    static float log_2(float x)                                             // right to 0.0001
    {
        int i = *(int*)&x, e = (i >> 23) - 127;
        i = i & 0x7fffff | 0x3f800000;
        x = *(float*)&i;
        return e - 2.5198295f + x * (4.0863836f + x * (-2.1341352f + x * (.6497118f - x * .0821307f)));
    }
    static float* room(int n) => (float*)mem((nint)n * 4);
    static float share_of(float* x, int n, float share)                     // the value that `share` of all stay below
    {
        int* bin = stackalloc int[4096];
        float top = 0;
        int i, left;
        for (i = 0; i < 4096; i++) bin[i] = 0;
        for (i = 0; i < n; i++) top = larger(top, x[i]);
        if (top <= 0) return 0;
        for (i = 0; i < n; i++) bin[whole(x[i] / top * 4095)]++;
        for (i = 0, left = whole(share * n); i < 4095 && left >= bin[i]; i++) left -= bin[i];
        return (i + .5f) / 4096 * top;
    }
    static float mean(float* x, int n, double a, double b)                  // steps a..b
    {
        int i = down(a > 0 ? a : 0), j = down(b), k;
        float sum = 0;
        if (j > n) j = n;
        for (k = i; k < j; k++) sum += x[k];
        return j > i ? sum / (j - i) : 0;
    }
    static float most(float* x, int n, double at)                           // the largest within two steps
    {
        float m = 0;
        for (int i = down(at) - 2, k = 0; k < 5; k++, i++) if (i >= 0 && i < n) m = larger(m, x[i]);
        return m;
    }

    // ---- how well does a frequency (turns per step) fit? --------------------------------------------------------------
    const int PIECE = 4096, SHORT = 1024, SETS = 4;
    static System.ReadOnlySpan<float> times => [.5f, 1, 2, 4];              // half notes, beats, eighths, sixteenths
    static System.ReadOnlySpan<float> weight => [.4f, 1, .9f, .7f];

    static uint turn_of(double turns) => (uint)(long)(-(turns - (long)turns) * 4294967296.0);
    // e^(-2 pi i f k) times x[k], all added up: for eight frequencies f at once
    static void waves(float* x, int n, double* f, float* re, float* im)
    {
        float* c = stackalloc float[8], s = stackalloc float[8];
        for (int k = 0; k < 8; k++) { uint p = turn_of(f[k]); c[k] = sine(p + 0x40000000); s[k] = sine(p); }
        f8 dr = load(c), di = load(s), wr = F(1), wi = f8.Zero, sr = wi, si = wi;
        for (int i = 0; i < n; i++)
        {
            f8 v = F(x[i]), t = wr * dr - wi * di;
            sr += v * wr; si += v * wi;
            wi = wr * di + wi * dr; wr = t;
        }
        store(re, sr); store(im, si);
    }
    // The beats per step. First every piece of 20 s says on its own how much it likes a tempo.
    static double tempo(float* x, int n, double per_minute)                 // per_minute: 1 beat a minute in beats per step
    {
        double best = 0, f = 174 * per_minute;                              // silence has no tempo
        int pieces = (n + PIECE - 1) / PIECE, step = 1 + pieces / 48, i, j, k;
        double* turns = stackalloc double[8];
        float* re = stackalloc float[8 * 48], im = stackalloc float[8 * 48];
        for (j = 0; j <= 240; j += 2)                                       // two tempos, four kinds of notes
        {
            for (k = 0; k < 8; k++) turns[k] = (120 + (j + k / 4) * .25) * per_minute * times[k & 3];
            for (i = 0; i < pieces; i += step) waves(x + i * PIECE, i < pieces - 1 ? PIECE : n - i * PIECE, turns, re + i / step * 8, im + i / step * 8);
            for (int two = 0; two < 2 && j + two <= 240; two++)
            {
                double sum = 0;
                for (k = 0; k < SETS; k++) for (i = 0; i < pieces; i += step)
                {
                    int at = i / step * 8 + two * 4 + k;
                    sum += weight[k] * root(re[at] * re[at] + im[at] * im[at]);
                }
                if (sum > best) { best = sum; f = (120 + (j + two) * .25) * per_minute; }
            }
        }
        return f;
    }
    // Then short pieces of 5 s are laid end to end, and only the exact tempo keeps them all in step.
    // Tries f + j * step for j = -reach..reach, gives back the best, and how well it fits.
    static double exact(float* x, int n, double f, double step, int reach, double* fits)
    {
        int pieces = (n + SHORT - 1) / SHORT, i, k, j, best = 0;
        if (pieces > 1024) pieces = 1024;                                   // an hour and a half is enough
        float* re = stackalloc float[8 * 1024], im = stackalloc float[8 * 1024];
        double* turns = stackalloc double[8];
        for (k = 0; k < 8; k++) turns[k] = f * times[k & 3];
        for (i = 0; i < pieces; i++) waves(x + i * SHORT, n - i * SHORT < SHORT ? n - i * SHORT : SHORT, turns, re + 8 * i, im + 8 * i);
        for (*fits = 0, j = -reach; j <= reach; j++)
        {
            double sum = 0;
            for (k = 0; k < SETS; k++)
            {
                float sr = 0, si = 0;
                for (i = 0; i < pieces; i++)
                {
                    uint p = turn_of((f + j * step) * i * times[k] * SHORT);
                    float c = sine(p + 0x40000000), s = sine(p), r = re[8 * i + k], m = im[8 * i + k];
                    sr += r * c - m * s; si += r * s + m * c;
                }
                sum += weight[k] * root(sr * sr + si * si);
            }
            if (sum > *fits) { *fits = sum; best = j; }
        }
        return f + best * step;
    }

    // ---- loudness of the bands -----------------------------------------------------------------------------------------
    // All five at once, through a low pass and then a high pass, Tone.cs side by side.
    static void listen(float* pcm, int n, int hop, int rate, float** band)
    {
        System.ReadOnlySpan<short> from = [25, 160, 300, 1800, 8500], to = [120, 480, 2800, 8000, 16000];
        float* c = stackalloc float[32], loud = stackalloc float[8];
        float hz = 4294967296f / rate;
        for (int k = 0; k < 8; k++)
        {
            Cut low, high;
            int b = k < BANDS ? k : 0;                                      // three places are left over
            cut_at(&low, (uint)(long)(to[b] * hz), 1.2f, LOW); cut_at(&high, (uint)(long)(from[b] * hz), 1.2f, HIGH);
            c[k] = low.g; c[8 + k] = low.h; c[16 + k] = high.g; c[24 + k] = high.h;
        }
        f8 g = load(c), h = load(c + 8), gk = g + F(1.2f), g2 = load(c + 16), h2 = load(c + 24), gk2 = g2 + F(1.2f), a = f8.Zero, b_ = a, a2 = a, b2 = a;
        for (int i = 0; i < n; i++)
        {
            f8 sum = f8.Zero;
            for (float* p = pcm + 2 * i * (long)hop, end = p + 2 * hop; p < end; p += 2)
            {
                f8 x = F((p[0] + p[1]) * .5f + 1e-12f), hi = (x - gk * a - b_) * h, bp = g * hi + a, lo = g * bp + b_;
                a = bp + g * hi; b_ = lo + g * bp;
                hi = (lo - gk2 * a2 - b2) * h2; bp = g2 * hi + a2; lo = g2 * bp + b2;
                a2 = bp + g2 * hi; b2 = lo + g2 * bp;
                sum += hi * hi;
            }
            store(loud, sum);
            for (int b = 0; b < BANDS; b++) band[b][i] = root(loud[b] / hop);
        }
    }

    // ---- the whole analysis ---------------------------------------------------------------------------------------------
    public static void analyse(float* pcm, long frames, int rate)
    {
        if (pcm == null || rate < 8000 || frames < rate) { own = null; return; }
        Song* s = (Song*)mem(sizeof(Song));
        int hop = rate / 200, n = (int)(frames / hop), i, k, b, o;
        float** band = stackalloc float*[BANDS], rise = stackalloc float*[BANDS], drum = stackalloc float*[2];
        float* quiet = stackalloc float[BANDS], on = room(n), hits = room(n);
        s->pcm = pcm; s->frames = frames; s->rate = rate; s->hop = hop; s->count = n;

        // 1. loudness of the bands, and their attacks: how many times louder than two steps before
        for (b = 0; b < BANDS; b++) { band[b] = room(n); rise[b] = room(n); }
        listen(pcm, n, hop, rate, band);
        for (b = 0; b < BANDS; b++)
        {
            quiet[b] = share_of(band[b], n, .9f) * .05f + 1e-7f;
            for (i = 2; i < n; i++) rise[b][i] = larger(0, log_2(1 + band[b][i] / quiet[b]) - log_2(1 + band[b][i - 2] / quiet[b]));
        }
        for (k = 0; k < 2; k++)                                             // a kick is low and crack together, a snare is body and crack together
        {
            drum[k] = room(n);
            for (i = 0; i < n; i++) drum[k][i] = root(rise[k][i] * rise[3][i]);
            float top1 = 1 / (share_of(drum[k], n, .993f) + 1e-9f);
            for (i = 0; i < n; i++) drum[k][i] = smaller(1.5f, drum[k][i] * top1);
        }
        float crack = 1 / (share_of(rise[3], n, .993f) + 1e-9f), air = .5f / (share_of(rise[4], n, .993f) + 1e-9f), slow = 0;
        for (i = 0; i < n; i++)
        {
            float x = hits[i] = smaller(1.5f, rise[3][i] * crack) + smaller(.7f, rise[4][i] * air) + .5f * drum[0][i];
            slow += (x - slow) * .01f;                                      // away with what is always there
            on[i] = x - slow;
        }

        // 2. tempo. Whole numbers are what people choose: take one if it fits (nearly) as well, or else a half
        double steps = (double)rate / hop, minute = 1 / (60 * steps), f = tempo(on, n, minute), step, fits = 0, also;
        for (step = .02; step > .0002; step *= .2) f = exact(on, n, f, step * minute, 14, &fits);
        double bpm = f / minute, near = down(bpm + .5), half = down(bpm) + .5;
#if TEST
        s->raw_bpm = bpm;
#endif
        exact(on, n, half * minute, 0, 0, &also);
        if (also > .99 * fits) bpm = half;
        exact(on, n, near * minute, 0, 0, &also);
        if (also > .98 * fits) bpm = near;
        double beat = 60 / bpm * steps;                                     // steps a beat

        // 3. the beat: all beats of the song on top of each other, in 128 parts
        float* fold = stackalloc float[128];
        float best = 0;
        int at = 0;
        for (k = 0; k < 128; k++) fold[k] = 0;
        for (i = 0; i < n; i++)
        {
            double x = i / beat; x -= down(x);
            x *= 128; k = down(x); float g = (float)(x - k), v = hits[i];
            fold[k & 127] += v * (1 - g); fold[k + 1 & 127] += v * g;
        }
        float @base = share_of(fold, 128, .5f);
        for (k = 0; k < 128; k++)
        {
            float v = 0;
            for (i = -3; i <= 3; i++) v += fold[k + i & 127] * (4 - (i < 0 ? -i : i));
            if (v > best) { best = v; at = k; }
        }
        float sum = 0, off = 0;                                             // the middle of the peak, finer than a step
        for (i = -5; i <= 5; i++) { float v = larger(0, fold[at + i & 127] - @base); sum += v; off += v * i; }
        double first = (at + off / (sum + 1e-9f)) / 128 * beat + .05;

        // 4. which beat is the one, and which bars begin a phrase of eight?
        // deep, under = bass of every beat, power = how full it is, news = how different the next four beats are from the last four
        int beats = down((n - 1 - first) / beat), one = 0, phrase = 0;
        float* deep = room(beats + 64), under = room(beats + 64), power = room(beats + 64), news = room(beats + 64);
        float* comb = stackalloc float[32], low = stackalloc float[4], energy = stackalloc float[4], snare = stackalloc float[4], mid = stackalloc float[4], full = stackalloc float[BANDS];
        float top = -1e9f, all = 1e-9f;
        for (k = 0; k < BANDS; k++) full[k] = share_of(band[k], n, .9f) + 1e-9f;
        for (b = 0; b < beats; b++)
        {
            double a = first + b * beat;
            deep[b] = log_2(1 + mean(band[0], n, a, a + beat) / quiet[0]);
            under[b] = smaller(1.3f, mean(band[0], n, a, a + beat) / full[0]);
            power[b] = .5f * under[b] + .25f * smaller(1.3f, mean(band[2], n, a, a + beat) / full[2])
                     + .25f * smaller(1.3f, mean(band[4], n, a, a + beat) / full[4]);
            if (b >= 4 && b + 4 < beats) for (k = 0; k < BANDS; k++)
            {
                float x = log_2(1 + mean(band[k], n, a, a + 4 * beat) / quiet[k]) - log_2(1 + mean(band[k], n, a - 4 * beat, a) / quiet[k]);
                news[b] += x * x;
            }
            all += news[b];
        }
        for (o = 0; o < 32; o++) for (comb[o] = 0, b = o; b < beats; b += 32) comb[o] += news[b];
        for (o = 0; o < 4; o++)
        {
            low[o] = energy[o] = snare[o] = mid[o] = 1e-9f;
            for (b = o; b < beats; b += 4)
            {
                double a = first + b * beat;
                low[o] += most(rise[0], n, a); energy[o] += deep[b]; mid[o] += most(rise[2], n, a);
                snare[o] += root(most(rise[1], n, a) * most(rise[3], n, a));
            }
        }
        float low4 = low[0] + low[1] + low[2] + low[3], energy4 = energy[0] + energy[1] + energy[2] + energy[3];
        float snare4 = snare[0] + snare[1] + snare[2] + snare[3], mid4 = mid[0] + mid[1] + mid[2] + mid[3];
        for (o = 0; o < 4; o++)
        {
            // Learned from ten songs: the one has the deep attack and the most bass, two (and four) the snare, three is
            // the emptiest; and what changes in the song changes every 32 beats, on a one.
            int p = o;
            for (b = o; b < 32; b += 4) if (comb[b] > comb[p]) p = b;
            float score = 5.2f * low[o] / low4 + 30 * energy[o] / energy4 + 1.8f * log_2(comb[p] / all * 32 + 1e-3f)
                        + 4 * (1.7f * snare[o + 1 & 3] + .65f * snare[o + 3 & 3] - 1.4f * snare[o + 2 & 3]) / snare4 - 9.6f * mid[o + 2 & 3] / mid4;
            if (score > top) { top = score; one = o; phrase = p >> 2; }
        }
        s->bar = 240 / bpm;
        s->bar0 = (first + one * beat) / steps;
        int bars = (beats - one) / 4;
        float* drive = room(bars + 32), jump = room(bars + 32);
        for (b = 0; b < bars; b++) drive[b] = mean(power, beats, one + 4 * b, one + 4 * b + 4);

        // 5. drops: from here on it is louder than before and stays so, and the bass comes in (a snare roll is loud, too, but
        // has none). The first of the good ones is where it begins
        float best_jump = 0;
        int drop = 0;
        for (b = 2; b < bars - 8; b++)
        {
            float before = mean(drive, bars, b - 4, b), after = mean(drive, bars, b, b + 8), later = mean(drive, bars, b + 8, b + 16);
            float deeper = mean(under, beats, one + 4 * b, one + 4 * b + 8) - mean(under, beats, one + 4 * b - 8, one + 4 * b);
            jump[b] = after + .4f * later - before + .5f * (mean(drive, bars, b, b + 2) - drive[b - 1]) + .9f * deeper + (b % 8 == phrase ? .08f : 0);
            if (jump[b] > best_jump) best_jump = jump[b];
        }
        for (b = 2; b < bars - 8 && drop == 0; b++)
        {
            if (jump[b] < .72f * best_jump) continue;
            for (drop = b, k = b + 1; k < b + 8 && k < bars - 8; k++) if (jump[k] > jump[drop]) drop = k;     // the best one near
        }
        // One of the three songs? Then length, tempo and beat fit (another file of it may begin up to 60 ms earlier or later).
        for (k = 0; k < known.Length; k += 4)
        {
            double beat_s = 60 / known[k + 1], late = (s->bar0 - known[k + 2]) / beat_s;
            late = (late - down(late + .5)) * beat_s;
            float longer = n / (float)steps - (float)known[k];
            if (longer > .4f || longer < -.4f || bpm - known[k + 1] > .05 || known[k + 1] - bpm > .05 || late > .06 || late < -.06) continue;
            s->bar = 240 / known[k + 1];
            s->bar0 = known[k + 2] + (late > .008 || late < -.008 ? late : 0);
            drop = (int)known[k + 3];
        }
        s->bars_to_start = drop > 8 ? drop - 8 : 0;
        s->start = (long)((s->bar0 + s->bars_to_start * s->bar) * rate);
        if (s->start < 0) s->start = 0;
        // After the last second the file begins again. The bars go on counting upwards there, by whole phrases.
        int in_file = down(((double)frames / rate - s->bar0) / s->bar) + 1 + down(s->bar0 / s->bar + 1);
        s->turn = (in_file + 7) / 8 * 8;

        // 6. Kick or snare? The hits on the one are kicks for the most part, those on two and four snares, those on the odd
        // sixteenths neither. What each kind sounds like in this song (five bands over 40 ms, and how much the bass grows)
        // then tells for every hit where it belongs.
        const int KINDS = 3, MARKS = BANDS + 1;
        float* kind = stackalloc float[KINDS * MARKS], spread = stackalloc float[MARKS], count = stackalloc float[KINDS], sound = stackalloc float[MARKS], far = stackalloc float[KINDS];
        byte* hit = (byte*)mem(KINDS * n);
        for (o = 0; o < KINDS; o++) { count[o] = 1e-9f; for (k = 0; k < MARKS; k++) kind[o * MARKS + k] = spread[k] = 0; }
        for (int pass = 0; pass < 3; pass++)                                // the averages, how far hits lie from them, and then all hits
        {
            for (i = 6; i < n - 10; i++)
            {
                float v = larger(drum[0][i], drum[1][i]);
                for (k = i - 4; k <= i + 4 && v > .3f; k++) if (larger(drum[0][k], drum[1][k]) > v) v = 0;
                if (v <= .3f) continue;
                for (k = 0; k < BANDS; k++) sound[k] = log_2(1 + mean(band[k], n, i, i + 8) / quiet[k]);
                sound[BANDS] = log_2(1 + mean(band[0], n, i + 2, i + 10) / quiet[0]) - log_2(1 + mean(band[0], n, i - 6, i - 1) / quiet[0]);
                double x = ((i + .5 - first) / beat - one) * 4;
                int near16 = down(x + .5), q = near16 & 15;
                q = q == 0 ? 0 : q == 4 || q == 12 ? 1 : (q & 1) != 0 ? 2 : -1;
                if (pass < 2)
                {
                    if (x - near16 > .25 || near16 - x > .25 || q < 0) continue;
                    if (pass == 0) count[q]++;
                    for (k = 0; k < MARKS; k++)
                    {
                        float d = sound[k] - kind[q * MARKS + k];
                        if (pass == 0) kind[q * MARKS + k] += sound[k]; else spread[k] += d * d;
                    }
                    continue;
                }
                for (q = o = 0; o < KINDS; o++)
                {
                    far[o] = 0;
                    for (k = 0; k < MARKS; k++) { float d = sound[k] - kind[o * MARKS + k]; far[o] += d * d * spread[k]; }
                    if (far[o] < far[q]) q = o;
                }
                hit[q * n + i] = (byte)whole(smaller(1, v) * 255);
            }
            for (k = 0; k < MARKS; k++)
                if (pass == 0) for (o = 0; o < KINDS; o++) kind[o * MARKS + k] /= count[o];
                else if (pass == 1) spread[k] = 1 / (spread[k] / (count[0] + count[1] + count[2]) + .03f);
        }

        // 7. levels: up at once, down slowly
        System.ReadOnlySpan<byte> fall = [90, 90, 80, 90, 110, 0], of = [0, 1, 4, 0, 0, 2];      // milliseconds, which band
        s->level = (byte*)mem(LEVELS * n);
        for (k = 0; k < LEVELS; k++)
        {
            float* x = band[of[k]];
            float floor = share_of(x, n, .08f), high = share_of(x, n, .97f) + 1e-9f, v = 0, keep = power2(-1442.695f / ((fall[k] + 1) * (float)steps));
            for (i = 0; i < n; i++)
            {
                float y = k != 0 ? x[i] : mean(x, n, i - 2, i + 3);         // one wave of the bass is longer than a step
                y = k == 3 || k == 4 ? hit[(k - 3) * n + i] / 255f : smaller(1, larger(0, (y - floor) / (high - floor)));
                if (k == 5) v += (y - v) * (y > v ? .1f : .05f);            // the melody: not the drums in between
                else v = larger(v * keep, y);
                s->level[k * n + i] = (byte)whole(v * 255 + .5f);
            }
        }
#if TEST
        s->bpm = bpm; s->bars = bars; s->phrase = phrase; s->drop = drop;
#endif
        own = s;                                                            // only now, with everything in place: from here on this song plays
    }

    // ---- what Music.cs asks for ------------------------------------------------------------------------------------------
    public static float length(Song* s) => (float)s->frames / s->rate;

    static long expected = -1;
    static float fade = 1;
    public static void render(Song* s, float* stereo, long first, long frames)
    {
        long at = (first + s->start) % s->frames;
        if (first != expected) fade = 0;                                    // the beginning, or a jump: fade in over a third of a second
        expected = first + frames;
        float up = 3f / s->rate;
        for (; frames-- > 0; at++)
        {
            if (at >= s->frames) at = 0;
            *stereo++ = s->pcm[2 * at] * fade; *stereo++ = s->pcm[2 * at + 1] * fade;
            if (fade < 1) fade = smaller(1, fade + up);
        }
    }

    public static void at(Song* s, double t, Beat* b)
    {
        double length = (double)s->frames / s->rate, in_file, bar;
        t -= down(t / length) * length;
        in_file = t + (double)s->start / s->rate;
        bar = (in_file - s->bar0) / s->bar;
        if (in_file >= length) { in_file -= length; bar = (in_file - s->bar0) / s->bar + s->turn; }
        bar -= s->bars_to_start;
        if (bar < 0) bar = 0;
        b->t = (float)t; b->bar = (float)bar; b->k = (float)(t / length);
        b->beat = (float)(bar * 4 - down(bar * 4));
        double x = in_file * s->rate / s->hop - .5;
        int i = down(x), i0 = i < 0 ? 0 : i >= s->count ? s->count - 1 : i, i1 = i0 + 1 < s->count ? i0 + 1 : i0;
        float f = (float)(x - i);
        float* v = &b->low;                                                 // low, mid, high, kick, snare, lead stand one after the other
        for (int k = 0; k < LEVELS; k++)
        {
            byte* l = s->level + k * s->count;
            v[k] = (l[i0] + (l[i1] - l[i0]) * f) * (1 / 255f);
        }
        b->all = smaller(1, .35f * b->low + .25f * b->mid + .2f * b->high + .15f * b->lead + .25f * larger(b->kick, b->snare));
    }
}
