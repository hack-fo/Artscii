// Main.cs - the show: which scene when, the clock of the music, the picture rate in the corner, the test switches.
// Knows nothing about Windows or Linux; those are Windows.cs and Linux.cs. Follows main.c of the C version.
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using System.Threading;

#pragma warning disable CS0414              // a few switches only mean something on Windows

static unsafe partial class Demo
{
    static int hud, want_window, want_gdi, want_mute, threads, song_rate, width, height;
    static int quit, paused, sound_order;
    static byte* own_song;                          // a file given on the command line
    static Scene* scene_list;
    static int scene_count;
    static float* step_ms;                          // engine: milliseconds of the last picture: scene, choosing, setting

    static double floor_(double x) { double n = (long)x; return n > x ? n - 1 : n; }
    static double wrap(double x, double len) => len > 0 ? x - floor_(x / len) * len : x;
    static double abs_(double x) => x < 0 ? -x : x;

    // ---- small text ---------------------------------------------------------------------------------------------
    static byte* put(byte* p, byte* s) { while (*s != 0) *p++ = *s++; *p = 0; return p; }
    static byte* put(byte* p, System.ReadOnlySpan<byte> s) => put(p, Text(s));

    static byte* num(byte* p, double v, int digits, int decimals)       // right-aligned to `digits` before the point
    {
        byte* t = stackalloc byte[24];
        int n = 0, unit = decimals == 2 ? 100 : decimals != 0 ? 10 : 1;
        if (v < 0) v = 0;
        if (v > 1e8) v = 1e8;
        long u = (long)(v * unit + .5);
        for (int d = decimals; d > 0; d--) { t[n++] = (byte)('0' + u % 10); u /= 10; }
        if (decimals != 0) t[n++] = (byte)'.';
        int point = n;
        do { t[n++] = (byte)('0' + u % 10); u /= 10; } while (u != 0);
        while (n - point < digits) t[n++] = (byte)' ';
        while (n != 0) *p++ = t[--n];
        *p = 0;
        return p;
    }

    static bool same(byte* a, System.ReadOnlySpan<byte> s) { byte* b = Text(s); while (*a != 0 && *a == *b) { a++; b++; } return *a == *b; }

    static double number(byte** s)
    {
        double v = 0, unit = 1;
        bool point = false;
        for (byte* p = *s; ; p++)
        {
            if (*p == '.' && !point) { point = true; continue; }
            if (*p < '0' || *p > '9') { *s = p; return v; }
            if (point) v += (*p - '0') * (unit *= .1); else v = v * 10 + *p - '0';
        }
    }

    // ---- which scene --------------------------------------------------------------------------------------------
    static Scene* scene_at(double bar, float* k, int* index, double* start)
    {
        double all = 0, at = 0;
        for (int j = 0; j < scene_count; j++) all += scene_list[j].bars;
        double x = wrap(bar, all);
        int i = 0;
        while (i < scene_count - 1 && x >= at + scene_list[i].bars) at += scene_list[i++].bars;
        *k = (float)((x - at) / scene_list[i].bars);
        *index = i;
        *start = bar - (x - at);
        return scene_list + i;
    }

    static double bar_at(double t) { Beat b; music_at(t, &b); return b.bar; }

    static double time_of(double bar)                                   // the bars only ever grow: halve until found
    {
        double a = 0, b = music_length();
        while (b - a > 1e-4) { double m = (a + b) / 2; if (bar_at(m) < bar) a = m; else b = m; }
        return b;
    }

    static double jump(double t, int by)                                // where the scene before or after this one starts
    {
        float k; int i; double start, len = music_length();
        t = wrap(t, len);
        Scene* s = scene_at(bar_at(t), &k, &i, &start);
        if (by > 0) start += s->bars;
        else if (k * s->bars < 1) scene_at(start - .5, &k, &i, &start); // right after the start: the one before
        if (start < 0) scene_at(bar_at(len - .01), &k, &i, &start);
        return start >= bar_at(len - .01) ? 0 : time_of(start);
    }

    // ---- clock --------------------------------------------------------------------------------------------------
    // song second = shift + now(). Every report of the sound card moves `shift` a little; only a real jump is taken at
    // once. Written by the sound thread, read by the drawing thread; a double is written in one piece on this processor.
    static double shift, frozen;
    static int running;

    static void clock_set(double song, int run) { frozen = song; shift = song - now(); Volatile.Write(ref running, run); }
    static void clock_heard(double song, double when)
    {
        double off = song - when - shift;
        shift += abs_(off) > .06 ? off : off * .03;
    }
    static double clock_at(double when) => Volatile.Read(ref running) != 0 ? shift + when : frozen;

    static void show_key(int key)
    {
        double t = clock_at(now());
        if (key == 'F') { hud ^= 1; return; }
        if (key == ' ') paused ^= 1;
        if (key == '<') t = jump(t, -1);
        if (key == '>') t = jump(t, 1);
        clock_set(t, 0);                                                // the sound thread lets it run again
        Interlocked.Add(ref sound_order, 1);
    }

    // ---- a song from a file -------------------------------------------------------------------------------------
    static int card_rate;                           // what the sound card runs at, 0 = not known yet
    static float* song, song_before;                // the samples of this one and the one before
    static byte* no_song => Text("Cannot play this file. FLAC up to 24 bits, MP3 or WAV.\n"u8);

    static int song_load(byte* path)                // decodes, looks for the beat; returns the rate, 0 = cannot read it
    {
        float* s = null;
        long frames = 0;
        nint bytes;
        int rate = 0;
        byte* file = file_load(path, &bytes);
        bool ok = file != null && Decode.decode(file, bytes, &s, &frames, &rate) && frames > rate;      // shorter than a second is no song
        give(file);
        if (ok && card_rate != 0 && card_rate != rate)              // then the system has nothing left to convert
        {
            float* same = Decode.resample(s, &frames, rate, card_rate);
            if (same != null) { give(s); s = same; rate = card_rate; }
        }
        if (!ok) { give(s); return 0; }
        Song.analyse(s, frames, rate);
        song_before = song;
        song = s;
        return rate;
    }

    // ---- pace ---------------------------------------------------------------------------------------------------
    // The screen shows pictures at an even beat, but the thread that draws wakes up a little early or late. Moving the
    // scene by the time of waking up would show as trembling, so the time of a picture advances in whole refreshes and
    // is only pulled gently towards the real clock.
    const int KEEP = 256;
    static float* gap, draw;                        // seconds between the last pictures, milliseconds to compute them
    static int pictures;
    static double pace_last, pace_shown, pace_doubt;

    static double show_pace(double woke, double period)
    {
        double passed = pace_last == 0 ? period : woke - pace_last;
        pace_last = woke;
        if (passed > .5) passed = period;               // it was paused
        gap[pictures % KEEP] = (float)passed;
        double steps = floor_(passed / period + .5);
        // does this screen really work in whole refreshes? One with a variable rate, or none at all, does not
        pace_doubt += (abs_(passed / period - steps) - pace_doubt) * .05;
        if (pace_doubt > .2) return pace_shown = woke;
        pace_shown += (steps < 1 ? 1 : steps) * period;
        double off = woke - pace_shown;
        pace_shown = abs_(off) > 1.5 * period ? woke : pace_shown + off * .08;
        return pace_shown;
    }

    // If the processor cannot fill every refresh of a very fast screen, every second one evenly looks smoother than
    // a mixture of both.
    static int every, every_calm;
    static float every_usual;
    static int show_every(double period)
    {
        if (every == 0) every = 1;
        float ms = draw[(pictures + KEEP - 1) % KEEP], full = (float)(period * 1000);
        every_usual += (ms - every_usual) * .05f;
        if (every_usual > full * every * .95f) { if (every < 4) every++; every_calm = 0; }
        else if (every > 1 && every_usual < full * (every - 1) * .8f) { if (++every_calm > 200) { every--; every_calm = 0; } }
        else every_calm = 0;
        return every;
    }

    // ---- picture rate -------------------------------------------------------------------------------------------
    // Letters of 3 x 5 dots, 15 bits each: digits, A to Z, point.
    static System.ReadOnlySpan<ushort> dots => [
        0x7b6f, 0x2c97, 0x73e7, 0x72cf, 0x5bc9, 0x79cf, 0x79ef, 0x7292, 0x7bef, 0x7bcf,
        0x2bed, 0x6bae, 0x3923, 0x6b6e, 0x79a7, 0x79a4, 0x396b, 0x5bed, 0x7497, 0x126a, 0x5bad, 0x4927, 0x5fed,
        0x6b6d, 0x2b6a, 0x6ba4, 0x2b73, 0x6bad, 0x388e, 0x7492, 0x5b6f, 0x5b6a, 0x5bfd, 0x5aad, 0x5a92, 0x72a7, 0x0002];

    static void letters(uint* bgra, int pitch, int line, byte* s)
    {
        int dot = (width < height ? width : height) / 300, n = 0;
        if (dot < 1) dot = 1;
        while (s[n] != 0) n++;
        int wide = (n * 4 + 1) * dot;
        if (wide > width || (line + 1) * 7 * dot > height) return;
        for (int y = 0; y < 7 * dot; y++)
        {
            uint* row = bgra + (nint)(line * 7 * dot + y) * pitch;
            int v = y / dot - 1;
            for (int x = 0; x < wide; x++)
            {
                int u = x / dot - 1, c = u < 0 ? ' ' : s[u / 4], on = 0;
                int g = c >= '0' && c <= '9' ? c - '0' : c >= 'A' && c <= 'Z' ? c - 'A' + 10 : c >= 'a' && c <= 'z' ? c - 'a' + 10 : c == '.' ? 36 : -1;
                if (g >= 0 && u >= 0 && u % 4 < 3 && v >= 0 && v < 5) on = dots[g] >> (14 - v * 3 - u % 4) & 1;
                row[x] = on != 0 ? 0xffffc0ff : 0xff000000;
            }
        }
    }

    static byte* hud_text;                          // three lines of 64
    static double hud_next;
    static void rate_display(uint* bgra, int pitch, byte* scene)
    {
        // what stands there changes only four times a second, otherwise nobody can read it
        double t = now(), sum = 0, worst = 0, ms = 0, most = 0;
        if (t > hud_next)
        {
            hud_next = t + .25;
            int n = 0, have = pictures < KEEP ? pictures : KEEP;
            for (; n < have && sum < 4; n++)                            // the last four seconds
            {
                int i = (pictures - 1 - n) % KEEP;
                sum += gap[i]; ms += draw[i];
                if (gap[i] > worst) worst = gap[i];
                if (draw[i] > most) most = draw[i];
            }
            if (n == 0 || sum <= 0) return;
            byte* p = hud_text;
            p = put(p, "RATE "u8); p = num(p, 1 / gap[(pictures - 1) % KEEP], 3, 1);
            p = put(p, "  AVERAGE "u8); p = num(p, n / sum, 3, 1);
            p = put(p, "  WORST "u8); num(p, 1 / worst, 3, 1);
            p = hud_text + 64;
            p = put(p, "MS   "u8); p = num(p, draw[(pictures - 1) % KEEP], 3, 1);
            p = put(p, "  AVERAGE "u8); p = num(p, ms / n, 3, 1);
            p = put(p, "  WORST "u8); num(p, most, 3, 1);
            put(hud_text + 128, scene);
        }
        for (int i = 0; i < 3; i++) if (hud_text[i * 64] != 0) letters(bgra, pitch, i, hud_text + i * 64);
    }

    // ---- drawing ------------------------------------------------------------------------------------------------
    static void show_init()
    {
        step_ms = (float*)mem(3 * 4);
        gap = (float*)mem(KEEP * 4);
        draw = (float*)mem(KEEP * 4);
        hud_text = (byte*)mem(3 * 64);
        scenes();
        for (int i = 0; i < scene_count; i++) if (scene_list[i].init != null) scene_list[i].init();
    }

    static void show_size(int w, int h)
    {
        mem_part(1);
        engine_init(width = w, height = h);
        mem_part(0);
    }

    static Scene* picture(double t, uint* bgra, int pitch)
    {
        Beat b;
        int i; double start;
        music_at(wrap(t, music_length()), &b);
        Scene* s = scene_at(b.bar, &b.k, &i, &start);
        engine_draw(&b, s, bgra, pitch);
        return s;
    }

    static void show_draw(double t, uint* bgra, int pitch)
    {
        double from = now();
        Scene* s = picture(t, bgra, pitch);
        draw[pictures++ % KEEP] = (float)((now() - from) * 1000);
        if (hud != 0) rate_display(bgra, pitch, s->name);
    }

    // ---- test switches ------------------------------------------------------------------------------------------
    // --bench: every scene for the same time, as fast as it goes. "least" is the number to compare on a busy machine.
    static int bench(double seconds)
    {
        uint* bgra = (uint*)mem((nint)width * height * 4);
        byte* report = (byte*)mem(8192), p = report;
        double bar = 0;
        p = num(p, width, 0, 0); p = put(p, " x "u8); p = num(p, height, 0, 0); p = put(p, ", "u8); p = num(p, threads, 0, 0);
        p = put(p, " threads. Milliseconds for one picture:\n"u8);
        p = put(p, "                   least average   worst |  scene  choose     set | pictures/s\n"u8);
        double all_sum = 0, all_worst = 0; int all_n = 0;
        double* step = stackalloc double[3];
#if FULL                                                                        // the small build has nothing that could be measured
        long made = System.GC.GetTotalAllocatedBytes(true); int cleaned = System.GC.CollectionCount(0);
#endif
        for (int i = 0; i < scene_count; bar += scene_list[i++].bars)
        {
            double sum = 0, least = 1e9, worst = 0;
            step[0] = step[1] = step[2] = 0;
            double from = time_of(bar), secs = time_of(bar + scene_list[i].bars) - from, until = now() + seconds / scene_count;
            int n = 0;
            for (double t = 0; now() < until || n < 8; n++)
            {
                double q = now();
                picture(from + t, bgra, width);
                q = (now() - q) * 1000;
                t += 1 / 60.0;
                if (t > secs - .02) t = 0;                              // the scene is over: from its start again
                if (n < 3) continue;                                    // the first ones fill the caches
                sum += q;
                if (q < least) least = q;
                if (q > worst) worst = q;
                for (int j = 0; j < 3; j++) step[j] += step_ms[j];
            }
            n -= 3;
            byte* line = p;
            p = put(p, scene_list[i].name);
            while (p - line < 16) *p++ = (byte)' ';
            p = num(p, least, 5, 2); p = num(p, sum / n, 5, 2); p = num(p, worst, 5, 2);
            p = put(p, " |"u8);
            for (int j = 0; j < 3; j++) p = num(p, step[j] / n, 5, 2);
            p = put(p, " |"u8); p = num(p, 1000 * n / sum, 7, 1);
            p = put(p, "\n"u8);
            all_sum += sum; all_n += n;
            if (worst > all_worst) all_worst = worst;
            if (p - report > 7800) break;
        }
        p = put(p, "all: average "u8); p = num(p, all_sum / all_n, 0, 2);
        p = put(p, ", worst "u8); p = num(p, all_worst, 0, 2);
        p = put(p, ", "u8); p = num(p, 1000 * all_n / all_sum, 0, 1);
        p = put(p, " pictures a second\n"u8);
#if FULL
        made = System.GC.GetTotalAllocatedBytes(true) - made; cleaned = System.GC.CollectionCount(0) - cleaned;
        p = num(p, all_n, 0, 0); p = put(p, " pictures: "u8); p = num(p, made, 0, 0); p = put(p, " bytes of objects made, "u8);
        p = num(p, cleaned, 0, 0); put(p, " garbage collections\n"u8);
#endif
        say(report);
        return 0;
    }

    static int shot(double t, byte* file)
    {
        uint bytes = (uint)(width * height * 4);
        uint* bgra = (uint*)mem((nint)bytes + 64) + 16;                 // the 54 bytes of the header end right before
        // the engine may remember earlier pictures (glow, trails): run up to the moment
        for (int i = 20; i >= 0; i--) picture(t - i / 60.0 < 0 ? 0 : t - i / 60.0, bgra, width);
        byte* h = (byte*)bgra - 54;
        uint* head = stackalloc uint[13] { bytes + 54, 0, 54, 40, (uint)width, (uint)-height, 1 | 32 << 16, 0, bytes, 2835, 2835, 0, 0 };
        h[0] = (byte)'B'; h[1] = (byte)'M';
        for (int i = 0; i < 52; i++) h[2 + i] = ((byte*)head)[i];
        return file_save(file, h, (nint)bytes + 54);
    }

    static int wav(byte* file)
    {
        long frames = (long)(music_length() * song_rate + .5), step = 4800;
        float* f = (float*)mem((nint)step * 8);
        uint bytes = (uint)frames * 4;
        uint* h = (uint*)mem((nint)bytes + 44);
        short* s = (short*)(h + 11);
        h[0] = 0x46464952; h[1] = bytes + 36; h[2] = 0x45564157;        // RIFF .. WAVE
        h[3] = 0x20746d66; h[4] = 16; h[5] = 1 | 2 << 16; h[6] = (uint)song_rate; h[7] = (uint)song_rate * 4; h[8] = 4 | 16 << 16;
        h[9] = 0x61746164; h[10] = bytes;
        for (long at = 0; at < frames; at += step)
        {
            long n = frames - at < step ? frames - at : step;
            music_render(f, at, n);
            for (long i = 0; i < n * 2; i++) *s++ = (short)Sse.ConvertToInt32(Vector128.CreateScalarUnsafe(max1(-32767, min1(32767, f[i] * 32767))));
        }
        return file_save(file, h, (nint)bytes + 44);
    }

    // The switches. Returns the exit code, or -1 = none that ends here: open the window.
    static int app_main(int argc, byte** argv)
    {
        byte* shot_file = null, wav_file = null;
        double shot_t = 0, bench_s = 0;
        int w = 1080, h = 1920;
        for (int i = 1; i < argc; i++)
        {
#if TEST
            if (same(argv[i], "--test"u8)) break;
#endif
            byte* a = argv[i], v = i + 1 < argc ? argv[i + 1] : Text(""u8);
            if (same(a, "--shot"u8) && i + 2 < argc) { shot_t = number(&v); shot_file = argv[i + 2]; i += 2; }
            else if (same(a, "--bench"u8)) { bench_s = number(&v); if (bench_s > 0) i++; else bench_s = 10; }
            else if (same(a, "--wav"u8) && *v != 0) { wav_file = v; i++; }
            else if (same(a, "--size"u8) && *v != 0) { w = (int)number(&v); if (*v != 0) v++; h = (int)number(&v); i++; }
            else if (same(a, "--threads"u8) && *v != 0) { threads = (int)number(&v); i++; }
            else if (same(a, "--window"u8)) want_window = 1;
            else if (same(a, "--gdi"u8)) want_gdi = 1;
            else if (same(a, "--mute"u8)) want_mute = 1;
            else if (same(a, "--rate"u8)) hud = 1;
            else if (a[0] != '-' || a[1] != '-') own_song = a;
            else
            {
                say(Text("""
                    artscii [song]            the show, full screen, with the song you give it (FLAC, MP3, WAV) or its own
                      --window                in a window
                      --rate                  with the picture rate (key F)
                      --mute                  without sound
                      --threads N             number of threads
                      --shot SECOND FILE.bmp  one picture into a file
                      --bench [SECONDS]       how fast is it here?
                      --wav FILE.wav          the music into a file
                      --size WxH              size for --shot and --bench
                    Keys: Esc end, F picture rate, W window or full screen, space pause, left and right other scenes

                    """u8));
                return 1;
            }
        }
        if (w < 64 || h < 64 || w > 8192 || h > 8192) { w = 1080; h = 1920; }
        if (threads < 1) threads = cores();
        if (threads > 32) threads = 32;                                 // more only stand in each other's way
        pool_init(threads);
        fast_floats();
        song_rate = 48000;
        music_init(song_rate);
#if TEST
        if (argc > 2 && same(argv[1], "--test"u8)) return Test.run(argc - 2, argv + 2);
#endif
        if (wav_file == null && shot_file == null && bench_s == 0) return -1;
        if (own_song != null && (song_rate = song_load(own_song)) == 0) { say(no_song); return 1; }
        if (wav_file != null) return wav(wav_file);
        show_init();
        show_size(w, h);
        return shot_file != null ? shot(shot_t, shot_file) : bench(bench_s);
    }
}
