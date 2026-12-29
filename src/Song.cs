// Song.cs - somebody's own song in place of the built-in music: plays it, and says at every moment where in the bar it is and
// how loud. What there is to know about it comes from Listen.cs, its show from Director.cs.
//
// song_load() of Main.cs does it all, in a thread of its own, while the show goes on. As soon as the first minute is decoded the
// song plays: hear(.., false) hears its first 30 s, and only loudness and attacks move the picture. When the rest is decoded,
// hear(.., true) hears the whole song, and the show made for it takes over.
//   The samples stay as they are in the file, at its own rate. Only render() changes the rate, for the sound card: what is heard
// in a song, and so its show, is the same on every computer.
//   Second 0 of at() is the first second of the song. One bar of the show always has four beats: in 3/4 the beats are right and
// the bar lines run across those of the song. Without a sure beat a bar is four seconds. After the last second the file begins again.
using System.Runtime.CompilerServices;
using System.Runtime.Intrinsics;
using System.Runtime.Intrinsics.X86;
using static Demo;

unsafe struct Song
{
    const int LEVELS = 6;                                                   // low, mid, high, kick, snare, lead
    const double PACE = .25;
    public static volatile Song* own;                                       // null = the built-in music
    public static float ms;                                                 // milliseconds listen() took

    public Heard heard;                                                     // first: Listen.listen() makes the block in which all of this stands
    public float* pcm;
    public long frames;
    public int rate;                                                        // of the file
    public uint mark;                                                       // a number that belongs to this song
    public Show* show;                                                      // what direct_song() made for it
    Decode.Rate* card;                                                      // from its rate to the one of the sound card
    float* number;                                                          // of every beat: bars since the first one
    double zero, turn;                                                      // number of bar 0 of the show; bars of a whole round

    [MethodImpl(MethodImplOptions.NoInlining)]
    static int down(double x) { int i = Sse2.ConvertToInt32WithTruncation(Vector128.CreateScalarUnsafe(x)); return i > x ? i - 1 : i; }       // rounds down

    // Bars since the first one, at second t of the file. No beat, or not known yet: four seconds a bar, slower than any song.
    [MethodImpl(MethodImplOptions.NoInlining)]
    static double bar_at(Song* s, double t)
    {
        Heard* h = &s->heard;
        int a = 0, z = h->beats - 1;                                        // the beat before t: halve until found; outside of all beats the nearest two go on
        if (h->sure == Listen.NOTHING || z < 1) return t * PACE;
        while (z - a > 1) { int m = (a + z) / 2; if (h->beat[m] <= t) a = m; else z = m; }
        return s->number[a] + ((double)s->number[z] - s->number[a]) * (t - h->beat[a]) / ((double)h->beat[z] - h->beat[a]);
    }

    // Only with everything in place, and in one step: from here on this song plays. The two before may still be in use just now (every
    // file comes twice), the one before that is not.
    static Song* old1, old2, old3;
    [MethodImpl(MethodImplOptions.AggressiveInlining)] static void publish(Song* s)
    {
        own = s;
        if (old3 != null) { give(old3->card); give(old3->show); give(old3); }
        old3 = old2; old2 = old1; old1 = s;
    }

#if TEST
    public static void none() { for (int i = 0; i < 4; i++) publish(null); }        // gives all songs back
#endif

    public static void hear(float* pcm, long frames, int rate, bool all)
    {
        double began = now();
        Song* s = (Song*)Listen.listen(pcm, all || frames < 30L * rate ? frames : 30L * rate, rate, sizeof(Song));
        ms = (float)((now() - began) * 1000);
        Decode.Rate* card = Decode.rate_new(rate, song_rate);
        if (s == null || card == null) { give(s); give(card); return; }     // no memory: nothing changes
        s->pcm = pcm; s->frames = frames; s->rate = rate; s->card = card;
        Heard* h = &s->heard;
        int first = 0, bar = 0, i, z;
        if (!all)                                                           // of 30 seconds only the levels count
        {
            h->sure = h->parts = 0;
            for (i = 1; i <= LEVELS; i++) h->level[i * h->steps - 1] = 0;
        }

        // The number of the song, from its first 20 seconds: is each sixteenth of them louder than the one before? By more than a hair, and
        // without the highs, or the same song as MP3 often had another one. The last bit: does it begin loud?
        int part = (int)((frames < 20L * rate ? frames : 20L * rate) / 16);
        float low = 0, sum = 0, before = 0, top = 0, early = 0;
        s->mark = 1;
        for (i = 1; i <= 16 * part; i++)
        {
            low += (pcm[i * 2 - 2] - low) * .1f;
            sum += max1(low, -low);
            if (i % part != 0) continue;
            s->mark = s->mark * 2 + (sum > before * 1.02f ? 1u : 0);
            before = sum;
            top = max1(top, sum);
            if (i <= 2 * part) early = max1(early, sum);
            sum = 0;
        }
        s->mark = s->mark * 2 + (early > .5f * top ? 1u : 0);

        // Four beats are a bar. Where the bars are sure, a bar line falls on every one, also after a bar that is shorter or longer
        float* number = s->number = (float*)Listen.kept(h->beats * 4);
        while (first < h->beats && h->place[first] != 0) first++;
        if (first == h->beats) first = 0;
        for (i = 0; i < h->beats; i++) number[i] = (i - first) * .25f;
        if (h->sure == Listen.SURE && h->metre == 4) for (int a = first; a < h->beats; a = z, bar++)
        {
            for (z = a + 1; z < h->beats && h->place[z] != 0;) z++;
            for (i = a; i < z; i++) number[i] = bar + (float)(i - a) / (z < h->beats ? z - a : 4);
        }
        s->zero = down(bar_at(s, 0) + .1);                                  // a song that begins with a part of a bar begins inside of bar 0
        // After the last second the file begins again. The bars go on counting upwards there, by whole phrases
        s->turn = (down(bar_at(s, (double)frames / rate) - bar_at(s, 0)) + 8) / 8 * 8;
        s->show = direct_song(s);
        if (!all) from_the_start();                                                  // first the clock: the new song is never asked for a second of the old one
        publish(s);
        if (!all) sound_again();
    }

    // ---- what the others ask for -----------------------------------------------------------------------------------------
    public static float length(Song* s) => (float)s->frames / s->rate;

    static long expected = -1;
    static float fade = 1;
    public static void render(Song* s, float* stereo, long first, long frames)
    {
        if (first != expected) fade = 0;                                    // the beginning, or a jump: fade in over a third of a second
        expected = first + frames;
        Decode.rate_play(s->card, s->pcm, s->frames, first, stereo, frames);
        for (float up = 3f / song_rate; frames-- > 0; stereo += 2)
        {
            stereo[0] *= fade; stereo[1] *= fade;
            fade = min1(1, fade + up);
        }
    }

    [MethodImpl(MethodImplOptions.NoInlining)] public static double bar_of(Song* s, double second) { double bar = bar_at(s, second) - s->zero; return bar > 0 ? bar : 0; }        // second of the file -> bar of the show

    // second of the file -> the six levels there, 0..1. Between two steps of 10 ms. The picture of the sound hears an attack a little before it comes: .3 steps
    public static void levels(Song* s, double second, float* v)
    {
        double x = second * 100 - .3;
        int steps = s->heard.steps, i = down(x), i0 = i < 0 ? 0 : i >= steps ? steps - 1 : i, i1 = i0 + 1 < steps ? i0 + 1 : i0;
        float f = (float)(x - i);
        byte* l = s->heard.level;
        for (int k = 0; k < LEVELS; k++, l += steps) v[k] = (l[i0] + (l[i1] - l[i0]) * f) * (1 / 255f);
    }

    [MethodImpl(MethodImplOptions.AggressiveInlining)] public static void at(Song* s, double t, Beat* b)
    {
        double length = (double)s->frames / s->rate, bar;
        t -= down(t / length) * length;
        bar = bar_of(s, t);
        b->t = (float)t; b->bar = (float)bar; b->k = (float)(t / length);
        b->beat = (float)(bar * 4 - down(bar * 4));
        levels(s, t, &b->low);                                              // low, mid, high, kick, snare, lead stand one after the other
        b->all = min1(1, .35f * b->low + .25f * b->mid + .2f * b->high + .15f * b->lead + .25f * max1(b->kick, b->snare));
    }
}
