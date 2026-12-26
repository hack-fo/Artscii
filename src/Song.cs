// Song.cs - somebody's own song in place of the built-in music: plays it, and says at every moment where in the bar it is and
// how loud. What there is to know about it comes from Listen.cs.
//
// analyse() works in its own thread while the show goes on with the old music. It looks at the song as it is in the file; the
// sound card gets it at another rate afterwards (Main.cs, song_load). So the show is the same on every computer.
//   The song does not begin at its first second but at a good place: eight bars before its first strong drop. That is second 0
// and bar 0 of at(); after the end it goes on with the beginning of the file, up to the good place. Where bars or drops are not
// sure it begins at its first second. One bar of the show always has four beats.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

unsafe struct Song
{
    const int LEVELS = 6;                                                   // low, mid, high, kick, snare, lead
    public static volatile Song* own;                                       // null = the built-in music

    public Heard heard;                                                     // first: Listen.listen() makes the block in which all of this stands
    public float* pcm;                                                      // as the sound card gets it
    public long frames, start;                                              // where the show begins, in frames
    public int rate;
    float* number;                                                          // of every beat: bars since the first one
    double from, zero, turn;                                                // where the show begins, in seconds; number of bar 0 of the show; bars of a whole round

    static float smaller(float a, float b) => a < b ? a : b;
    [MethodImpl(MethodImplOptions.NoInlining)]
    static int down(double x) { int i = Sse2.ConvertToInt32WithTruncation(Vector128.CreateScalarUnsafe(x)); return i > x ? i - 1 : i; }       // rounds down

    // Bars since the first one, at second t of the file. Not known: four seconds a bar.
    [MethodImpl(MethodImplOptions.NoInlining)]
    static double bar_at(Song* s, double t)
    {
        Heard* h = &s->heard;
        int a = 0, z = h->beats - 1;                                        // the beat before t: halve until found; outside of all beats the nearest two go on
        if (z < 1) return t * .25;
        while (z - a > 1) { int m = (a + z) / 2; if (h->beat[m] <= t) a = m; else z = m; }
        return s->number[a] + ((double)s->number[z] - s->number[a]) * (t - h->beat[a]) / ((double)h->beat[z] - h->beat[a]);
    }

    // From what listen() heard to the bars of the show. null = no memory. The samples may go when it is done.
    public static Song* analyse(float* pcm, long frames, int rate)
    {
        Song* s = (Song*)Listen.listen(pcm, frames, rate, sizeof(Song));
        if (s == null) return null;
        Heard* h = &s->heard;
        float* number = s->number = (float*)Listen.kept(h->beats * 4);

        // Four beats are a bar. Where the bars are sure, a bar line falls on every one, also after a bar that is shorter or longer
        int first = 0, bar = 0, i, z;
        bool sure = h->sure == Listen.SURE;
        while (first < h->beats && h->place[first] != 0) first++;
        if (first == h->beats) first = 0;
        for (i = 0; i < h->beats; i++) number[i] = (i - first) * .25f;
        if (sure && h->metre == 4) for (int a = first; a < h->beats; a = z, bar++)
        {
            for (z = a + 1; z < h->beats && h->place[z] != 0;) z++;
            for (i = a; i < z; i++) number[i] = bar + (float)(i - a) / (z < h->beats ? z - a : 4);
        }

        // Eight bars before the first of the good drops
        if (sure && h->parts != 0)
        {
            Part* best = h->part + h->best, p = h->part;
            while (p < best && (p->kind != Listen.DROP || p->power < .85f * best->power || p->better < .6f * best->better)) p++;
            if (p->kind == Listen.DROP && p->bar > 8) s->from = h->bar[p->bar - 8];
        }
        s->zero = s->from > 0 ? bar_at(s, s->from) : down(bar_at(s, 0) + .1);       // a song that begins with a part of a bar begins inside of bar 0
        // After the last second the file begins again. The bars go on counting upwards there, by whole phrases
        s->turn = (down(bar_at(s, (double)frames / rate) - bar_at(s, 0)) + 8) / 8 * 8;
        return s;
    }
    // Only with everything in place, and in one step: from here on this song plays, with these samples.
    public static void play(Song* s, float* pcm, long frames, int rate)
    {
        s->pcm = pcm; s->frames = frames; s->rate = rate; s->start = (long)(s->from * rate + .5);
        own = s;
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
        in_file = t + s->from;
        bar = -s->zero;
        if (in_file >= length) { in_file -= length; bar += s->turn; }
        bar += bar_at(s, in_file);
        if (bar < 0) bar = 0;
        b->t = (float)t; b->bar = (float)bar; b->k = (float)(t / length);
        b->beat = (float)(bar * 4 - down(bar * 4));
        double x = in_file * 100 - .3;                                      // the picture of the sound hears an attack a little before it comes
        int steps = s->heard.steps, i = down(x), i0 = i < 0 ? 0 : i >= steps ? steps - 1 : i, i1 = i0 + 1 < steps ? i0 + 1 : i0;
        float f = (float)(x - i);
        float* v = &b->low;                                                 // low, mid, high, kick, snare, lead stand one after the other
        for (int k = 0; k < LEVELS; k++)
        {
            byte* l = s->heard.level + k * steps;
            v[k] = (l[i0] + (l[i1] - l[i0]) * f) * (1 / 255f);
        }
        b->all = smaller(1, .35f * b->low + .25f * b->mid + .2f * b->high + .15f * b->lead + .25f * (b->kick > b->snare ? b->kick : b->snare));
    }
}
