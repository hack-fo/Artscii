// Test.cs - are the decoders and the music right, how fast are they, and does a broken file do any harm?
//
//   ./build.sh test                                            Linux; builds out/test/artscii with this file inside. Then:
//   out/test/artscii --test track                              the own track against the check sums in docs/MUSIC.md
//   out/test/artscii --test song FILE                          tempo, first beat, phrases, drop, and a check sum over all levels
//   out/test/artscii --test decode TIMES FILE [OUT.f32 [RATE]] processor time of all cores together; the samples into a file
//   out/test/artscii --test broken SECONDS FIRST FILE..        broken copies of the files. The input ends 64 bytes before a page
//                                                              that may not be touched, the output right before one: the first
//                                                              wrong byte ends the test. FIRST = number of the first round
#if TEST && !WINDOWS
using System.Runtime.InteropServices;

static unsafe partial class Demo
{
    static class Test
    {
        [DllImport("libc"), Direct] static extern int clock_gettime(int clock, long* t);
        static double busy() { long* t = stackalloc long[2]; clock_gettime(2, t); return t[0] * 1e3 + t[1] * 1e-6; }       // milliseconds of all threads

        static byte* text, end;
        static void word(System.ReadOnlySpan<byte> s) => end = put(end, s);
        static void word(double v, int decimals)                            // any number of places, and below zero
        {
            if (v < 0) { word("-"u8); v = -v; }
            double unit = 1;
            for (int i = 0; i < decimals; i++) unit *= 10;
            long all = (long)(v * unit + .5), one = (long)unit;
            end = num(end, all / one, 0, 0);
            if (decimals > 0) word("."u8);
            for (all %= one; one > 1; all %= one) { one /= 10; *end++ = (byte)('0' + all / one); }
            *end = 0;
        }
        static void hex(uint v) { for (int i = 28; i >= 0; i -= 4) *end++ = "0123456789abcdef"u8[(int)(v >> i & 15)]; *end = 0; }
        static void line() { word("\n"u8); say(text); end = text; }

        static uint sum_of(uint* p, long n) { uint sum = 2166136261; for (long i = 0; i < n; i++) sum = (sum ^ p[i]) * 16777619; return sum; }

        static int track()
        {
            System.ReadOnlySpan<uint> right = [0x32153be0, 0x36905e34, 0xf206893e, 0x3b147800, 0xd4f53ce5, 0x64fc825b, 0xedbc3d89, 0x9a33baf6, 0x3882afef, 0x47ebc5e1, 0xcf853c36,
                                               0xeac9b45d, 0x64c4da87, 0x0acf7979, 0x370bf4bc, 0xf21449b6, 0x88427b88, 0x4ef3c099, 0x190ff5d9, 0x591e0cbe, 0xeeddaaf6, 0x1d480559];
            int wrong = 0;
            for (int half = 0; half < 2; half++)
            {
                int rate = half == 0 ? 48000 : 44100;
                music_init(rate);
                long all = (long)(music_length() * rate + .5f);
                float* f = (float*)take((nint)all * 8);
                double t = busy();
                music_render(f, 0, all);
                t = busy() - t;
                for (int i = 0; i < 11; i++)
                {
                    long a = all * i / 11, b = all * (i + 1) / 11;
                    uint sum = sum_of((uint*)f + 2 * a, 2 * (b - a));
                    word("bars "u8); word(i * 8, 0); word(": "u8); hex(sum); word(sum == right[half * 11 + i] ? "  the same"u8 : "  DIFFERENT"u8); line();
                    if (sum != right[half * 11 + i]) wrong++;
                }
                word(all, 0); word(" frames in "u8); word(t, 0); word(" ms"u8); line();
                give(f);
            }
            music_init(48000);
            for (int i = 0; i < 12; i++)
            {
                Beat b;
                music_at(i * 10.37, &b);
                word(i * 10.37, 2); word("  "u8); word(b.bar, 4); word(" "u8); word(b.beat, 4);
                for (int k = 0; k < 7; k++) { word(" "u8); word((&b.low)[k], 4); }
                line();
            }
            return wrong;
        }

        static int analysis(byte* file)
        {
            card_rate = 0;
            nint bytes;
            float* s;
            long frames;
            int rate;
            byte* all = file_load(file, &bytes);
            if (all == null || !Decode.decode(all, bytes, &s, &frames, &rate)) { say(no_song); return 1; }
            double t = busy();
            Song.analyse(s, frames, rate);
            t = busy() - t;
            Song* o = Song.own;
            if (o == null) { say(no_song); return 1; }
            word(o->bpm, 3); word(" beats a minute (measured "u8); word(o->raw_bpm, 6); word("), bar 0 at "u8); word(o->bar0, 6); word(" s, phrase "u8); word(o->phrase, 0);
            word(", drop at bar "u8); word(o->drop, 0); word(", start "u8); word(o->start, 0); word(", turn "u8); word(o->turn, 0);
            word(", levels "u8); hex(sum_of((uint*)o->level, 6 * (long)o->count / 4)); word(", "u8); word(t, 0); word(" ms"u8); line();
            return 0;
        }

        static int decode(int times, byte* file, byte* save, int to)
        {
            nint bytes;
            float* s = null;
            long frames = 0;
            int rate = 0;
            double best = 1e9;
            byte* all = file_load(file, &bytes);
            if (all == null) return 2;
            for (int i = 0; i < times; i++)
            {
                give(s); s = null;
                double t = busy();
                bool ok = Decode.decode(all, bytes, &s, &frames, &rate);
                t = busy() - t;
                if (t < best) best = t;
                if (!ok) { word("ok 0"u8); line(); return 1; }
            }
            word("ok 1 rate "u8); word(rate, 0); word(" frames "u8); word(frames, 0); word("  best "u8); word(best, 1); word(" ms"u8);
            if (to != 0)
            {
                double t = busy();
                float* two = Decode.resample(s, &frames, rate, to);
                word(", resampled in "u8); word(busy() - t, 1); word(" ms, frames "u8); word(frames, 0);
                give(s); s = two;
            }
            line();
            return save != null ? file_save(save, s, (nint)frames * 8) : 0;
        }

        // ---- broken files: take() with a page behind that may not be touched
        static ulong seed;
        static nint any(nint n) { seed = seed * 6364136223846793005 + 1442695040888963407; return (nint)((seed >> 33) % (ulong)(n > 0 ? n : 1)); }
        static int broken(double seconds, long first, int files, byte** names)
        {
            byte** f = stackalloc byte*[files];
            nint* size = stackalloc nint[files];
            for (int i = 0; i < files; i++) if ((f[i] = file_load(names[i], size + i)) == null) return 2;
            guard = 1;
            long round = first, played = 0;
            double sum = 0;
            for (double until = now() + seconds; now() < until; round++)
            {
                seed = (ulong)round * 0x9E3779B97F4A7C15 + 1; any(1);
                int k = (int)any(files);
                nint most = size[k] < 60000 ? size[k] : 60000, from = any(4) != 0 ? 0 : any(size[k] - most), n = any(2) != 0 ? most : any(most), cut = any(n), gone = any(3) != 0 ? 0 : any(n - cut < 3000 ? n - cut : 3000);
                byte* p = (byte*)take(n - gone + Decode.PAD);
                for (nint i = 0; i < cut; i++) p[i] = f[k][from + i];
                for (nint i = cut; i < n - gone; i++) p[i] = f[k][from + gone + i];
                n -= gone;
                for (int i = (int)any(30); n > 0 && i > 0; i--) p[any(any(3) != 0 ? n : n < 200 ? n : 200)] ^= (byte)(1 << (int)any(8));
                if (any(2) != 0) for (nint i = 0; i + 20 < n; i++) if (p[i] == 0xff && p[i + 1] >> 1 == 0x7c && any(3) != 0)      // a FLAC frame: another head, whose checksum is right again
                {
                    p[i + 2 + any(4)] ^= (byte)(1 << (int)any(8));
                    int h = 5 + (p[i + 4] > 0xbf ? 1 : 0) + (p[i + 4] > 0xdf ? 1 : 0) + (p[i + 2] >> 4 == 6 ? 1 : 0) + (p[i + 2] >> 4 == 7 ? 2 : 0);
                    uint c = 0;
                    for (int j = 0; j < h; j++) { c ^= p[i + j]; for (int b = 0; b < 8; b++) c = c << 1 ^ ((c & 128) != 0 ? 0x107u : 0); }
                    p[i + h] = (byte)c;
                }
                float* pcm = null;
                long frames = 0;
                int rate = 0;
                if (Decode.decode(p, n, &pcm, &frames, &rate))
                {
                    played++;
                    float* other = any(20) != 0 ? null : Decode.resample(pcm, &frames, rate, any(2) != 0 ? 48000 : 44100), q = other != null ? other : pcm;
                    for (long i = 0; i < 2 * frames; i++) sum += q[i];
                    give(other); give(pcm);
                }
                give(p);
                if (sum - sum != 0) { word("A SAMPLE THAT IS NO NUMBER in round "u8); word(round, 0); line(); return 4; }
                if (guard != 1) { word("MEMORY NOT GIVEN BACK in round "u8); word(round, 0); line(); return 4; }
            }
            word(round - first, 0); word(" broken files, "u8); word(played, 0); word(" of them still played, no harm done"u8); line();
            return 0;
        }

        public static int run(int argc, byte** argv)
        {
            end = text = (byte*)mem(4096);
            byte* v = argc > 1 ? argv[1] : Text("1"u8);
            if (same(argv[0], "track"u8)) return track();
            if (same(argv[0], "song"u8) && argc > 1) return analysis(argv[1]);
            if (same(argv[0], "decode"u8) && argc > 2) { byte* r = argc > 4 ? argv[4] : Text("0"u8); return decode((int)number(&v), argv[2], argc > 3 ? argv[3] : null, (int)number(&r)); }
            if (same(argv[0], "broken"u8) && argc > 3) { byte* r = argv[2]; return broken(number(&v), (long)number(&r), argc - 3, argv + 3); }
            return 1;
        }
    }

    // take() and give() for broken(): the last byte stands right before a page that may not be touched. Another page before
    // the first one says how large it all is.
    static int guard;                                                       // 0 = the usual ones, else 1 + pieces that are out
    [DllImport("libc"), Direct] static extern int mprotect(void* at, nint n, int prot);
    static void* take_guarded(nint bytes)
    {
        nint all = (bytes + 4095 & ~4095) + 8192;
        if (bytes > 64 << 20) return null;
        byte* p = (byte*)mmap(null, all, 3, 0x22, -1, 0);
        *(nint*)p = all;
        mprotect(p + all - 4096, 4096, 0);
        guard++;
        return p + all - 4096 - bytes;
    }
    static void give_guarded(void* p)
    {
        if (p == null) return;
        byte* start = (byte*)((nint)p & ~4095) - 4096;
        guard--;
        munmap(start, *(nint*)start);
    }
}
#endif
