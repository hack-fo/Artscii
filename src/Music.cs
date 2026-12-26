// Music.cs - what there is to hear. For now a test rhythm of one bar, to prove that the sound card gets what it should
// and that picture and sound run together. The music of the C version takes its place.
static unsafe partial class Demo
{
    const float BPM = 174, ROUND = 16 * 4 * 60 / BPM;                   // seconds of 16 bars
    static int rate;

    static void music_init(int r) { rate = r; }
    static float music_length() => ROUND;

    // how long ago the last of these sixteenths was, in seconds
    static float since(float sixteenth, int hits)
    {
        int i = (int)sixteenth;
        for (int back = 0; back < 16; back++)
            if ((hits >> ((i - back) & 15) & 1) != 0) return (sixteenth - i + back) * (15 / BPM);
        return 9;
    }
    const int KICKS = 1 | 1 << 10, SNARES = 1 << 4 | 1 << 12;

    static void music_at(double t, Beat* b)
    {
        double bar = t * BPM / 240, beat = bar * 4;
        float s = (float)((bar - floor_(bar)) * 16);
        b->t = (float)t; b->bar = (float)bar; b->beat = (float)(beat - floor_(beat)); b->k = 0;
        b->kick = exp1(since(s, KICKS) * -9); b->snare = exp1(since(s, SNARES) * -8);
        b->low = max1(b->kick, .5f); b->mid = b->snare; b->high = exp1(since(s, 0x5555) * -30);
        b->lead = 0; b->all = max1(b->kick, b->snare);
    }

    static uint dice = 1;
    static void music_render(float* stereo, long first, long frames)
    {
        for (long i = 0; i < frames; i++)
        {
            double t = wrap((double)(first + i) / rate, ROUND), bar = t * BPM / 240;
            float s = (float)((bar - floor_(bar)) * 16), k = since(s, KICKS), n = since(s, SNARES), h = since(s, 0x5555);
            dice = dice * 1664525 + 1013904223;
            float noise = (int)dice * (1 / 2147483648f);
            float kick = sin1(TAU * (45 * k + 5.5f * (1 - exp1(-32 * k)))) * exp1(-7 * k);
            float snare = (noise * .5f + sin1(TAU * 190 * n) * .5f) * exp1(-14 * n);
            float bass = sin1(TAU * (float)wrap(t * 43.65, 1)) * .35f * (1 - exp1(-12 * k));
            float v = kick * .7f + snare * .5f + noise * exp1(-60 * h) * .12f + bass;
            stereo[i * 2] = stereo[i * 2 + 1] = v * .8f;
        }
    }
}
