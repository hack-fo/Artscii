// Main.cs - the show: which scene when, the clock of the music, the picture rate in the corner, the test switches.
// Knows nothing about Windows or Linux; those are Windows.cs and Linux.cs. Follows main.c of the C version.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using System.Threading;
using static Engine;

#pragma warning disable CS0414              // a few switches only mean something on Windows

static unsafe partial class Demo
{
    static int hud, want_window, want_gdi, want_mute, threads, width, height;
    public static int song_rate;                    // what the sound card gets
    static int quit, paused, sound_order;
    static byte* own_song;                          // a file given on the command line

    static double floor_(double x) { double n = (long)x; return n > x ? n - 1 : n; }
    [MethodImpl(INLINE)] static double abs_(double x) => x < 0 ? -x : x;

    // ---- small text ---------------------------------------------------------------------------------------------
    static byte* put(byte* p, byte* s) { while (*s != 0) *p++ = *s++; *p = 0; return p; }
    static byte* put(byte* p, System.ReadOnlySpan<byte> s) => put(p, Text(s));
    static byte* word(byte* p, byte* s) { while (*s > ' ') *p++ = *s++; *p = 0; return p; }        // only the first word

    static byte* num(byte* p, double v, int digits, int decimals)       // right-aligned to `digits` before the point
    {
        Pad room; byte* t = (byte*)&room;
        int n = 0, unit = 1;
        for (int d = 0; d < decimals; d++) unit *= 10;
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

    // ---- a plan file: docs/PLAN.md --------------------------------------------------------------------------------
    // Shown when a line is wrong. The words of the scenes and of the colours are also what a line is compared with
    public static byte* plan_words => Text(" is wrong.\nSCENE+BAR LENGTH COLOURS # comment\nSCENE: title cube knot tunnel tower whirl mirrors auto\nLENGTH: 1 to 9999 bars, 1s = second, * = up to the next part\nCOLOURS: rgb brg grb bgr gbr\n"u8);
    public const int NAMES = 53, COLOURS = 171;                                // where they begin: in the order of Show.cs; for every engine_turned what red, green and blue are shown as

    static byte* blank(byte* p)                                         // on to the next word of the line, or to its end
    {
        while (*p != '\n' && (sbyte)*p <= ' ') p++;                     // \r, too, and the three signs that some editors put first: they are below 0
        if (*p == '#') while (*p != '\n') p++;
        return p;
    }
    static int which(byte** s, int list)                                // the number of the word in the list, and behind it; if it is not there, `s` stays
    {
        byte* l = plan_words + list;
        for (int n = 0; ; n++)
        {
            byte* p = *s;
            while (*l > ' ' && *p == *l) { p++; l++; }
            if (*l <= ' ') { *s = blank(p); return n; }
            while (*l > ' ') l++;
            if (*l++ != ' ') return n + 1;
        }
    }
    [MethodImpl(INLINE)] static float value(byte** s)                                        // seconds are below 0
    {
        float v = (float)number(s);
        if (**s == 's') { v = -v; ++*s; }
        *s = blank(*s);
        return v;
    }
    static bool plan_read(byte* p, nint bytes)                          // behind the last one stands a \n
    {
        plan_line = (Act*)mem((PLAN_MOST + 1) * sizeof(Act));
        int line = 0;
        byte* end = p + bytes;
        if (p == null) { say(Text("Cannot read the plan.\n"u8)); return false; }
        for (bool wrong = false; !wrong; p++)
        {
            if (p > end) return true;
            line++;
            p = blank(p);
            if (*p == '\n') continue;
            Act* l = plan_line + plan_lines++;
            int scene = l->scene = which(&p, NAMES);
            l[1].scene = SCENES;                                        // behind the last line: go on by yourself
            wrong = scene > SCENES || plan_lines == PLAN_MOST;
            if (*p == '+' && scene < SCENES && (sbyte)p[-1] > ' ')
            {
                p++;
                double from = number(&p);
                l->from = (float)from;
                wrong |= p[-1] <= '.' || from >= scene_list[scene].bars || from != (int)from;                  // no number there, or no whole one
                p = blank(p);
            }
            if (*p == '*') p = blank(p + 1);
            else if (*p >= '0' && *p <= '9')
            {
                int bars = whole(l->bars = value(&p));
                wrong |= bars == 0 || (uint)(bars + 9999) > 2 * 9999;
            }
            if (scene < SCENES && *p != '\n') l->turned = which(&p, COLOURS);
            wrong |= *p != '\n';
        }
        Room room; p = put((byte*)&room, "Plan, line "u8);
        put(num(p, line, 0, 0), plan_words);
        say((byte*)&room);
        return false;
    }

    // ---- which scene --------------------------------------------------------------------------------------------
    // The bars of the show are counted through: the music begins again after its last second, the show goes on.
    static double bar_at(double t) { Beat b; music_at(t, &b); return b.bar; }
    static double round_() => floor_(bar_at(music_length() - .01) + 1);         // how many bars the music has

    static Act* act_at(double bar, double* start)
    {
        double all = 0;
        Act* p = show->plan, last = p + show->acts - 1;
        for (Act* q = p; q <= last; q++) all += q->bars;
        double at = floor_(bar / all) * all;
        while (p < last && bar >= at + p->bars) at += p++->bars;
        *start = at;
        return p;
    }

    [MethodImpl(INLINE)] static double time_of(double bar)
    {
        double all = round_(), n = floor_(bar / all);
        return n * music_length() + second_of(Song.own, bar - n * all);
    }

    static double jump(double t, int by)                                // where the act before or after this one starts
    {
        double start, len = music_length(), n = floor_(t / len), bar = n * round_() + bar_at(t - n * len);
        Act* p = act_at(bar, &start);
        if (by > 0) start += p->bars;
        else if (bar - start < 1) act_at(start - .5, &start);           // right after the start: the one before
        return start < 0 ? 0 : time_of(start);
    }

    // ---- clock --------------------------------------------------------------------------------------------------
    // song second = shift + now(). Every report of the sound card moves `shift` a little; only a real jump is taken at
    // once. Written by the sound thread, read by the drawing thread; a double is written in one piece on this processor.
    static double shift, frozen;
    static int running;

    static void clock_set(double song, int run) { frozen = song; shift = song - now(); Volatile.Write(ref running, run); }
    [MethodImpl(INLINE)]
    static void clock_heard(double song, double when)
    {
        double off = song - when - shift;
        shift += abs_(off) > .06 ? off : off * .015;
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
        sound_again();
    }
    public static void sound_again() => Interlocked.Add(ref sound_order, 1);
    public static void from_the_start() { paused = 0; clock_set(0, 0); }

    // ---- a song from a file -------------------------------------------------------------------------------------
    // It plays as soon as its first minute is decoded; when all of it has been heard, the show made for it takes over.
    static float* song_before, now_playing;         // the samples of the song before: whoever called song_load() may give them back half a second later
    static byte* no_song => Text("Cannot play this file. FLAC up to 24 bits, MP3 or WAV.\n"u8);

    static void begun(float* pcm, long frames, int rate)
    {
        song_rate = card_rate();
        if (song_rate == 0) song_rate = rate;
        if (frames >= rate) Song.hear(pcm, frames, rate, false);        // shorter than a second is no song
    }
    [MethodImpl(INLINE)] static bool song_load(byte* path)                                   // returns when it is heard, too. false = cannot play it
    {
        float* pcm = null;
        long frames = 0;
        nint bytes;
        int rate = 0;
        byte* file = file_load(path, &bytes);
        Decode.begun = &begun;
        if (file != null && Decode.decode(file, bytes, &pcm, &frames, &rate) && frames >= rate) Song.hear(pcm, frames, rate, true);
        give(file);
        if (Song.own == null || Song.own->pcm != pcm) { give(pcm); return false; }      // no such file, or no memory
        song_before = now_playing; now_playing = pcm;
        return true;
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
    static void letters(uint* bgra, int pitch, int line, byte* s)
    {
        int dot = (width < height ? width : height) / 450, n = 0, accent;
        if (dot < 1) dot = 1;
        while (s[n] != 0) n++;
        int wide = (n * 6 + 1) * dot;
        if (wide > width || (line + 1) * 8 * dot > height) return;
        for (int y = 0; y < 8 * dot; y++)
        {
            uint* row = bgra + (nint)(line * 8 * dot + y) * pitch;
            int v = y / dot - 1;
            for (int x = 0; x < wide; x++)
            {
                int u = x / dot - 1;
                row[x] = u >= 0 && u % 6 < 5 && v >= 0 && v < 6 && (text_dots(s[u / 6] - ' ', &accent) >> (29 - v * 5 - u % 6) & 1) != 0 ? 0xffffc0ff : 0xff000000;
            }
        }
    }

    static byte* hud_text;                          // three lines of 64
    static double hud_next;
    [MethodImpl(INLINE)] static void rate_display(uint* bgra, int pitch, byte* scene)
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
            word(hud_text + 128, scene);
        }
        for (int i = 0; i < 3; i++) if (hud_text[i * 64] != 0) letters(bgra, pitch, i, hud_text + i * 64);
    }

    // ---- drawing ------------------------------------------------------------------------------------------------
    [MethodImpl(INLINE)] static void show_init()
    {
        gap = (float*)mem(KEEP * 4);
        draw = (float*)mem(KEEP * 4);
        hud_text = (byte*)mem(3 * 64);
        stage_init();
        SceneWhirl.init();
        SceneMirrors.init();
        engine_first();
    }

    [MethodImpl(INLINE)] static void show_size(int w, int h)
    {
        mem_part(1);
        engine_init(width = w, height = h);
        mem_part(0);
    }

    [MethodImpl(INLINE)] static Scene* picture(double t, uint* bgra, int pitch)
    {
        Beat b;
        direct();
        double start, len = music_length(), n = floor_(t / len), before = n * round_();
        music_at(t - n * len, &b);
        Act* p = act_at(before + b.bar, &start);
        act_on(p, (float)(start - before), &b);
        Scene* s = scene_list + p->scene;
        engine_draw(&b, s, bgra, pitch);
        return s;
    }

    static double drawn;                            // when the last picture was
    static void show_draw(double t, uint* bgra, int pitch)
    {
        double from = now();
        waited = (float)(from - drawn); drawn = from;
        Scene* s = picture(t, bgra, pitch);
        draw[pictures++ % KEEP] = (float)((now() - from) * 1000);
        if (hud != 0) rate_display(bgra, pitch, s->name);
    }

#if !SMALLEST
    // ---- test switches: not in the packed program ---------------------------------------------------------------
    // --bench: every scene for the same time, as fast as it goes. "least" is the number to compare on a busy machine.
    static int bench(double seconds)
    {
        uint* bgra = (uint*)mem((nint)width * height * 4);
        byte* report = (byte*)mem(8192), p = report;
        double bar = 0, all = 0;
        Act* plan = show->plan;
        int acts = show->acts;
        for (int i = 0; i < acts; i++) all += plan[i].bars;
        p = num(p, width, 0, 0); p = put(p, " x "u8); p = num(p, height, 0, 0); p = put(p, ", "u8); p = num(p, threads, 0, 0);
        p = put(p, " threads. Milliseconds for one picture:\n"u8);
        p = put(p, "  bar              least average   worst |  scene  choose     set | pictures/s\n"u8);
        double all_sum = 0, all_worst = 0; int all_n = 0;
        double* step = stackalloc double[3];
#if FULL                                                                        // the small build has nothing that could be measured
        long made = System.GC.GetTotalAllocatedBytes(true); int cleaned = System.GC.CollectionCount(0);
#endif
        for (int i = 0; i < acts; bar += plan[i++].bars)
        {
            Scene* s = scene_list + plan[i].scene;
            if (plan[i].bars == 0) continue;
            double sum = 0, least = 1e9, worst = 0;
            step[0] = step[1] = step[2] = 0;
            double from = time_of(bar), secs = time_of(bar + plan[i].bars) - from, until = now() + seconds * plan[i].bars / all;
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
            p = num(p, bar, 5, 0); p = put(p, "  "u8);
            byte* line = p;
            p = word(p, s->name);
            while (p - line < 9) *p++ = (byte)' ';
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

    // --listen: what the program hears in the song, as JSON. Beats, first beats of the bars and beginnings of the parts in seconds,
    // drops (the strongest first), how sure it is of beats and bars (.5 and more: it builds on them), milliseconds it took.
    static byte* list(byte* p, System.ReadOnlySpan<byte> name, int n)
    {
        Heard* h = &Song.own->heard;
        int kind = name[0], k = 0;
        p = put(p, name); p = put(p, "\": ["u8);
        for (int i = 0; i < n; i++)
        {
            int j = kind != 'd' ? i : i == 0 ? h->best : i <= h->best ? i - 1 : i;      // the best one, then the others
            if (kind == 'd' && h->part[j].kind != Listen.DROP) continue;
            if (k++ != 0) p = put(p, ", "u8);
            p = num(p, name[1] == 'e' ? h->beat[j] : kind == 'b' ? h->bar[j] : h->bar[h->part[j].bar], 0, 3);
        }
        return put(p, "], \""u8);
    }
    static int listened()
    {
        Heard* h = &Song.own->heard;
        byte* text = (byte*)mem((nint)(h->beats + h->bars + 2 * h->parts) * 12 + 256), p = put(text, "{\""u8);
        p = list(p, "beats"u8, h->beats); p = list(p, "bars"u8, h->bars); p = list(p, "parts"u8, h->parts); p = list(p, "drops"u8, h->parts);
        p = put(p, "sure\": {\"beat\": "u8); p = num(p, h->beat_sure, 0, 3); p = put(p, ", \"bar\": "u8); p = num(p, h->bar_sure, 0, 3);
        p = put(p, "}, \"ms\": "u8); p = num(p, Song.ms, 0, 1); put(p, "}\n"u8);
        say(text);
        return 0;
    }

    // --acts: the show of this music as a plan file, with the second where every line begins.
    static int acts()
    {
        direct();
        byte* text = (byte*)mem((nint)show->acts * 80 + 64), p = put(text, ""u8);
        double bar = 0;
        for (Act* a = show->plan, end = a + show->acts; a < end; bar += a++->bars)
        {
            byte* line = p;
            if (a->bars == 0) continue;
            p = word(p, scene_list[a->scene].name);
            if (a->from >= 1) p = num(put(p, "+"u8), floor_(a->from), 0, 0);
            while (p - line < 12) *p++ = (byte)' ';
            double from = bar != 0 ? time_of(bar) : 0, last = time_of(bar + a->bars) - from;
            if (a->bars < 1) p = put(num(p, last < 1 ? 1 : last, 4, 1), "s"u8);         // a plan file has no shorter ones
            else p = num(p, a->bars, 4, a->bars == whole(a->bars) ? 0 : 2);
            while (p - line < 20) *p++ = (byte)' ';
            for (int k = 0; k < 3; k++) *p++ = plan_words[COLOURS + 4 * a->turned + k];
            p = put(p, "   # "u8); p = num(p, from, 4, 1); p = put(p, "\n"u8);
        }
        say(text);
        return 0;
    }
#endif

    // The switches. Returns the exit code, or -1 = none that ends here: open the window.
    static int app_main(int argc, byte** argv)
    {
        byte* title = Text(TITLE_TEXT), sign = Text(SIGN_TEXT), plan = Text(PLAN_TEXT);
        nint bytes = PLAN_TEXT.Length - 1;                              // of the plan
#if !SMALLEST
        byte* shot_file = null, wav_file = null;
        double shot_t = 0, bench_s = 0;
        int w = 1080, h = 1920;
        bool listen_only = false, acts_only = false;
#endif
#if TEST
        int test = argc;
#endif
        for (int i = 1; i < argc; i++)
        {
#if TEST
            if (same(argv[i], "--test"u8)) { test = i + 1; break; }
#endif
            byte* a = argv[i], v = i + 1 < argc ? argv[i + 1] : Text(""u8);
#if !SMALLEST
            if (same(a, "--shot"u8) && i + 2 < argc) { shot_t = number(&v); shot_file = argv[i + 2]; i += 2; }
            else if (same(a, "--bench"u8)) { bench_s = number(&v); if (bench_s > 0) i++; else bench_s = 10; }
            else if (same(a, "--wav"u8) && *v != 0) { wav_file = v; i++; }
            else if (same(a, "--listen"u8) && *v != 0) { own_song = v; listen_only = true; i++; }
            else if (same(a, "--acts"u8)) acts_only = true;
            else if (same(a, "--size"u8) && *v != 0) { w = (int)number(&v); if (*v != 0) v++; h = (int)number(&v); i++; }
            else
#endif
            if (same(a, "--threads"u8) && *v != 0) { threads = (int)number(&v); i++; }
            else if (same(a, "--window"u8)) want_window = 1;
            else if (same(a, "--gdi"u8)) want_gdi = 1;
            else if (same(a, "--mute"u8)) want_mute = 1;
            else if (same(a, "--rate"u8)) hud = 1;
            else if (same(a, "--title"u8)) { title = v; i++; }
            else if (same(a, "--sign"u8)) { sign = v; i++; }
            else if (same(a, "--plan"u8))
            {
                bytes = 0;                                              // --plan "": none, although one is built in
                if (*v != 0)
                {
                    plan = file_load(v, &bytes);
                    if (plan != null) plan[bytes] = (byte)'\n';
                }
                else plan = Text("\n"u8);
                i++;
            }
            else if (a[0] != '-' || a[1] != '-') own_song = a;
            else
            {
                say(Text("""
                    artscii [song]            the show, full screen, with the song you give it (FLAC, MP3, WAV) or its own
                      --window                in a window
                      --rate                  with the picture rate (key F)
                      --title TEXT            first the text in large letters, | ends a line
                      --sign TEXT             the text small in the lower right corner
                      --plan FILE             your own show
                      --mute                  without sound
                      --threads N             number of threads
                      --gdi                   Windows: without Direct3D
                    Keys: Esc end, F picture rate, W window or full screen, space pause, left and right other scenes

                    """u8));
#if !SMALLEST
                say(Text("""
                      --shot SECOND FILE.bmp  one picture into a file
                      --bench [SECONDS]       how fast is it here?
                      --wav FILE.wav          the music into a file
                      --listen SONG           what the program hears in the song, as JSON
                      --acts                  the show as a plan file
                      --size WxH              size for --shot and --bench

                    """u8));
#endif
                return 1;
            }
        }
        text_read(text_title, TITLE_MAX, title);
        text_read(text_sign, SIGN_MAX, sign);
        if (threads < 1) threads = cores();
        if (threads > 32) threads = 32;                                 // more only stand in each other's way
        pool_init(threads);
        fast_floats();
        song_rate = 48000;
        music_init(song_rate);
        if (!scenes(plan, bytes)) return 1;
#if SONG                                                                        // the song of this build, if it lies beside the program
        if (own_song == null)
        {
            byte* path = beside(Text(SONG_TEXT)), file = file_load(path, &bytes);
            if (file != null) own_song = path;
            give(file);
        }
#endif
#if TEST
        if (test < argc) return Test.run(argc - test, argv + test);
#endif
#if !SMALLEST
        if (wav_file == null && shot_file == null && bench_s == 0 && !listen_only && !acts_only) return -1;
        if (w < 64 || h < 64 || w > 8192 || h > 8192) { w = 1080; h = 1920; }
        if (own_song != null && !song_load(own_song)) { say(no_song); return 1; }
        if (listen_only) return listened();
        if (wav_file != null) return wav(wav_file);
        if (acts_only) return acts();
        show_init();
        show_size(w, h);
        return shot_file != null ? shot(shot_t, shot_file) : bench(bench_s);
#else
        return -1;
#endif
    }
}
