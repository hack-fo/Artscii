// Music.cs - what there is to hear: the listener's own song (Song.cs), or else one drum & bass track, 174 beats a minute,
// 88 bars, made by arithmetic only: no samples, no library.
//
// Everything runs in blocks of 32 frames. A note starts at the beginning of a block (at most 0.7 ms early or late),
// so the length of the song and the place of every note are whole numbers, and each pass of the code gives the same bits.
// For the same bits on every machine: 32-bit floats, only + - * / and conversions, no fused multiply-add, no reordering.
// (.NET's compiler never does either by itself.)  docs/MUSIC.md explains score and sounds.
using System.Runtime.CompilerServices;
using static Demo;

#pragma warning disable CS0649              // Drum comes out of a table

static unsafe partial class Demo
{
    static void music_init(int rate) => Track.init(rate);
    public static float music_length() { Song* o = Song.own; return o != null ? Song.length(o) : Track.length(); }
    [MethodImpl(INLINE)] public static bool song_sure() { Song* o = Song.own; return o != null && o->heard.sure == Listen.SURE && o->heard.metre == 4; }     // beats, bars and parts of somebody's song are known
    public static void music_at(double t, Beat* b) { Song* o = Song.own; if (o != null) Song.at(o, t, b); else Track.at(t, b); }
    static void music_render(float* stereo, long first, long frames)
    {
        Song* o = Song.own;
        if (o != null) Song.render(o, stereo, first, frames); else Track.render(stereo, first, frames);
    }
}

static unsafe class Track
{
    const int N = 32, BARS = 88, SLOTS = BARS / 2, STEPS = BARS * 16;       // a slot is two bars, a pattern of 32 sixteenths

    // ---------------------------------------------------------------- the score
    const int KICK = 0, SNARE = 1, GHOST = 2, HAT = 3, OPEN = 4, RIM = 5, CRASH = 6, BASS = 7, GROWL = 8, HOOK = 9, ARP = 10, LEVEL = 11, TRACKS = 12;

    // Patterns of 32 sixteenths. Drums: how hard (1-9). Bass and growl: see below. '.' = nothing new, '-' = note off.
    static byte* pat { [MethodImpl(INLINE)] get => Text(
        // kick
        /* a */ "9.........9.....9.........9....."u8 +
        /* b */ "9.........9.....9..7......9..6.."u8 +
        /* c */ "8...8...8...8...8...8...8...8..."u8 +
        /* d */ "9.....8.........9.....8...8....."u8 +      // half time
        /* e */ "9.........9.....9..8..8........."u8 +      // before a fill
        // snare
        /* f */ "....9.......9.......9.......9..."u8 +
        /* g */ "........9...............9......."u8 +      // half time
        /* h */ "4...4...4...4...5...5...5...5..."u8 +      // rolls
        /* i */ "5.5.5.5.6.6.6.6.6666777788899..."u8 +
        /* j */ "....9.......9.......9..9..9.9.99"u8 +      // fill
        // ghost notes
        /* k */ ".......3.2.....3.......3.2....23"u8 +
        /* l */ "..2....4.2.....4.2.....3.2.4..34"u8 +
        // hats
        /* m */ "4.7.4.7.4.7.4.7.4.7.4.7.4.7.4.75"u8 +
        /* n */ "52735273527352735273527352735275"u8 +
        /* o */ "..3...3...3...3...3...3...3...3."u8 +
        // open hat, ride
        /* p */ "..7...7.8.7...7...7...7.8.7...7."u8 +
        /* q */ "6.7.6.7.8.7.6.7.6.7.6.7.8.7.6.7."u8 +
        // rim
        /* r */ "...5..4....5..3....5..4..5...3.."u8 +
        /* s */ "...4..................4........."u8 +
        // crash
        /* t */ "9..............................."u8 +
        // bass: half tones above the root of the chord, 7 = fifth, c = octave
        /* u */ "0.......-.0...0.0.....0.-.0...7."u8 +
        /* v */ "0.....0.-.0...c.0..0..0.-.0.7.c."u8 +
        /* w */ "0..............................."u8 +
        /* x */ "0.........-.0.0.0.........0.c.7."u8 +
        /* y */ "0..0..0.-.0..0..0..0..0.0.-.c.7."u8 +
        // growl: which vowel to begin with (1-5)
        /* z */ "........1.-3..-...........4.-.2."u8 +
        /* A */ "......2.-.....4.....1..3..-5.3.1"u8 +
        /* B */ "1.....3...5...-.2...4...1.3.5.4."u8 +
        // hook, one line for each chord: a = C4, b = C#4 ... m = C5
        /* C */ "h..c..h.j...k.j.h..c..f.c......."u8 +
        /* D */ "j..a..j.m...o.m.j..f..h.f......."u8 +
        /* E */ "h..d..h.j...k.j.h..d..f.d......."u8 +
        /* F */ "g..c..g.j...k.m.k..j..g.j......."u8 +
        /* G */ "h..c..h.j...k.j.h..c..f.o..m..k."u8 +
        /* H */ "j..a..j.m...o.m.j..f..h.m..o..m."u8 +
        /* I */ "h..d..h.j...k.j.h..d..f.k..j..h."u8 +
        /* J */ "g..c..g.j...k.m.o..m..j.o..p..s."u8 +
        // arpeggio: which note of the chord, 4-7 = an octave higher
        /* K */ "02134253021342530213425302134256"u8 +
        // level of everything (echo and room ring on)
        /* L */ "5..............................."u8 +
        /* M */ "6..............................."u8 +
        /* N */ "6...............6...........0..."u8 +      // the last beat before a drop is empty
        /* O */ "8..............................."u8 +
        /* P */ "9..............................."u8); }
    static byte* order { [MethodImpl(INLINE)] get => Text(                                             // [TRACKS][SLOTS]
    //   intro   drop 1      brk drop 2          out
    //   0   8   16  24  32  40  48  56  64  72  80
        "....ccc.aabaaabebabe..c.abaebbbedd..bbbeaa.."u8 +      // kick
        "......hifffjfffjfffj..hifffjfffjgghifffjff.."u8 +
        "........kkkkkkkkllll....llllllllk...llllkk.."u8 +
        "..oommm.mmmmmmmmnnnn....nnnnnnnnmm..nnnnmmoo"u8 +
        "..........pppppppppp....ppppqqqq....qqqqp..."u8 +
        "ss......rrrrrrrrrrrr....rrrrrrrrss..rrrrrrss"u8 +
        "........t...t...t.t.t...t.t.t.t.t...t.t.t..."u8 +
        "wwwwwww.uuuuuuuvvvvvww..yyyyvvvvxx..vvyywwww"u8 +
        "........zzAzz.z.zzzA....AAABz.zABB..z.zA...."u8 +
        "....CDE....FCDEFGHIJCDE.....GHIJ..I.IHGJC.E."u8 +
        "KKKKKKKK........KKKKKKKK..........KKKKKKKKKK"u8 +
        "L..M...NO.......P...L..NO...P...O.MNP...O.ML"u8); }
    static byte* chords { [MethodImpl(INLINE)] get => Text("01230123012301230123012301230123002321030123"u8); }
    static sbyte* root => Table<sbyte>([31, 29, 27, 26]);             // G1 F1 Eb1 D1, as MIDI notes
    static sbyte* tones { [MethodImpl(INLINE)] get => Table<sbyte>([55, 58, 62, 69, 53, 57, 60, 67, 51, 58, 62, 67, 54, 57, 60, 66]); }      // four chords of four
    // Slow moves: where a control stands at the end of every slot (0-9). It goes there in a straight line; only when the
    // slot begins with a crash it is there at once.
    const int PAD = 0, PADCUT = 1, LEADCUT = 2, BASSVOL = 3, BASSCUT = 4, RISE = 5;
    static byte* moves { [MethodImpl(INLINE)] get => Text(
        "45666678222222223333777822223333556744445554"u8 +
        "11223457333333334444345733334444335755554321"u8 +
        "22221247555566677788345755557788346888996543"u8 +
        "55557775999999999999666499999999999999998765"u8 +
        "11111123445544565566112355666677334567784321"u8 +
        "00000259000000000003025900000003004900000000"u8); }
    // Drum voices: a tone that falls, a second tone, noise. A hit of the score starts one or more of them.
    struct Drum
    {
        public float hz, sweep, sweep_ms, tone, hold_ms, tone_ms, ratio, second;    // falls from hz+sweep to hz; second tone = hz*ratio
        public float noise, noise_ms, metal, lo, hi, drive, pan, room, wide;        // noise between lo and hi, metal 0..1, drive, -1..1, to the room, left differs from right
    }
    static float* kit => Table<float>([
        //  hz sweep  ms  tone hold  ms  ratio 2nd | noise  ms metal  lo     hi   drive pan  room   wide
          50, 330,  15, 1,    45,  55, 0,    0,     0,    1, 0,   100,  9000, 1.6f, 0,    .00f, 0,    // 0 kick: body
         170,1400,   3,  .60f, 2,   9, 0,    0,    .80f,  5, 0,  2000, 14000, 1.2f, 0,    .02f, 0,    // 1 kick: click
         196, 120,  12,  .85f, 8,  58, 1.71f,.35f, .10f, 60, 0,   300,  5000, 1.8f, 0,    .10f, 0,    // 2 snare: body
         400, 0,     5,  0,    1,   1, 0,    0,    1.00f, 62, 0,   750,  7000, 2.2f, 0,    .10f, .20f,    // 3 snare: crack
         400, 0,     5,  0,    1,   1, 0,    0,    .50f,140, .1f,2200, 12000, 1.2f, 0,    .35f, .50f,    // 4 snare: tail
         220, 60,   10,  .30f, 2,  30, 1.6f, .3f,  .45f, 35, 0,  1200,  8000, 1.2f,-.15f, .15f, .30f,    // 5 ghost
         400, 0,     5,  0,    1,   1, 0,    0,    .55f, 17, .4f,7500, 17000, 1.0f, .25f, .02f, .30f,    // 6 hat
         400, 0,     5,  0,    1,   1, 0,    0,    .40f, 75, .5f,6500, 16000, 1.0f,-.2f,  .05f, .45f,    // 7 open hat, ride
         830, 200,   4,  .40f, 1,  16, 1.47f,.6f,  .12f, 10, 0,  2000,  9000, 1.0f,-.45f, .25f, 0,    // 8 rim
         400, 0,     5,  0,    1,   1, 0,    0,    .60f,600, .4f,3500, 15000, 1.0f, .1f,  .30f, .55f,    // 9 crash
          34,  60, 110,  .80f, 60,330, 0,    0,    .10f,250, 0,   100,  1500, 1.4f, 0,    .20f, 0]);    // 10 boom under the crash
    const int DRUMS = 11;

    // ---------------------------------------------------------------- arithmetic
    static int rate, blocks;                                                // blocks in one round of the song
    static float per_hz;                                                    // hertz -> phase step

    static float clip(float x)                                              // soft clipping, 1 at 3
    {
        if (x > 3) return 1;
        if (x < -3) return -1;
        return x * (27 + x * x) / (27 + 9 * x * x);
    }
    static float knee(float x)                                              // straight up to .65, then bending over to 1
    {
        float a = x < 0 ? -x : x;
        if (a <= .65f) return x;
        a = .65f + .35f * clip((a - .65f) * (1 / .35f));
        return x < 0 ? -a : a;
    }
    static float decay(float ms) => power2(-1442.695f / (ms * rate));       // factor per frame, 1/e after ms
    [MethodImpl(ONCE)] static uint step_of(float hz) => (uint)whole(hz * per_hz);
    static float pitch(float note) => 440 * power2((note - 69) * (1 / 12f));

    // A saw tooth without the hard edge (which would fold back as wrong notes). d = 2 * step / 2^32.
    static float saw(uint phase, float d)
    {
        float s = (int)phase * (1 / 2147483648f), x;
        if (s + 1 < d) { x = (s + 1) / d; return s - (x + x - x * x - 1); }
        if (1 - s < d) { x = (s - 1) / d; return s - (x * x + x + x + 1); }
        return s;
    }

    struct Cuts { public Cut a, b, c, d, e, f; }  struct Pair { public float l, r; } [System.Runtime.InteropServices.StructLayout(System.Runtime.InteropServices.LayoutKind.Sequential, Size = 8 * N)] struct Block { public float v; }
    static void cut(Cut* c, float hz, float k, int kind) => cut_at(c, step_of(hz), k, kind);
    [MethodImpl(ONCE)] static float once(Mem* m, Cut* c, float x) => filter(m, c, x);
    [MethodImpl(ONCE)] static float two(Mem* m, Cut* c, float x) => once(m + 1, c + 1, once(m, c, x));
    static float hiss_of(ref uint seed)                                     // white noise
    {
        seed = seed * 1664525 + 1013904223;
        return (int)seed * (1 / 2147483648f);
    }

    // A stack of saws: number 0, 3, 6.. in the middle, 1, 4, 7.. left, 2, 5, 8.. right.
    struct Stack { public fixed uint p[12], step[12]; public fixed float d[12], gain[12]; }
    static void tune(Stack* v, nint i, float hz, float gain)
    {
        v->step[i] = step_of(hz); v->d[i] = v->step[i] * (1 / 1073741824f); v->gain[i] = gain;
    }
    static void saws(Stack* v, int n, float* y)                             // one frame, left and right
    {
        float l = 0, r = 0;
        for (nint i = 0, side = 0; i < n; i++, side = side == 2 ? 0 : side + 1)
        {
            float x = saw(v->p[i], v->d[i]) * v->gain[i];
            v->p[i] += v->step[i];
            if (side != 2) l += x;
            if (side != 1) r += x;
        }
        y[0] = l; y[1] = r;
    }

    // ---------------------------------------------------------------- everything that sounds, and its memory
    const int BELLS = 4, LINES = 8;
    struct Hit { public uint p, q, seed; public int age; public float fall, tone, noise, vel; public fixed float f[4], g[4]; }     // f, g: two filters each
    struct Bell { public uint p, q, dp, dq; public float level, pan; }
    struct Bass { public Stack v; public uint p; public int on; public float note, want, level, open; public fixed float f[2 * 4 * 2]; }
    struct Growl { public uint p, q; public int on, from, to; public float note, level, t; public fixed float f[2 * 3 * 2]; }
    struct Hook { public Stack v; public int on; public float note, want, level, open; public fixed float f[2 * 2 * 2]; }
    struct Pad { public Stack v; public fixed float f[2 * 2 * 2]; }
    struct State
    {
        public int block;                                                   // the block to come
        public fixed int next[TRACKS];                                      // the next sixteenth of every track
        public fixed byte hit[DRUMS * 64];                                  // of Hit
        public int kick_age, snare_age;                                     // frames since the last one
        public float duck;                                                  // side chain: how far the drums push the rest down
        public float all, want;                                             // level of everything
        public Bass bass; public Growl growl; public Hook hook; public Pad pad;
        public fixed byte bell[BELLS * 24];                                 // of Bell
        public int bells;
        public fixed float rise[2 * 2], echo_f[2 * 2 * 2], room_f[2];
        public uint rise_seed;
        public fixed float damp[LINES];
        public fixed float lean[2], late[2 * N];                            // the constant part, taken out; the block that the limiter still holds
        public float gain, need;
        public int at;                                                      // frames since the start, for the places in echo and room
    }
    static State* s;
    static float* echo, room;                                               // delay lines: two of echo_len, eight of room_len each
    static int echo_len;
    static int* room_len, room_at;                                          // room_at: where in `room` the line begins
    static float* room_keep;

    const int SUB = DRUMS, REESE = 12, GROWLS = 13, LEAD = 14, PADS = 15, RING = 16, WIND = 17;
    static float* volume => Table<float>([
    //  kick  click snare crack tail  ghost hat   open  rim   crash boom  sub   reese growl hook  pad   bells wind
        1.0f, .55f, .75f, .95f, .90f, .75f,1.10f, .95f, .60f, .90f, .60f, .46f, .24f, .30f, .36f, .12f, .15f, .25f]);
    static float* send => Table<float>([                             // to echo, to room (the drums have theirs in kit)
        0, 0, 0, 0, 0, .07f, .22f, .14f, 0, .30f, .40f, .30f, 0, .20f]);

    // The block in the making: drums and music, left and right in turn; what goes to echo and room; the side chain.
    static float* drum, music, to_room, to_echo, duck, done;
    static void put(nint part, nint i, nint c, float x)
    {
        x *= volume[part];
        music[2 * i + c] += x;
        to_echo[i] += x * send[2 * (part - SUB)];
        to_room[i] += x * send[2 * (part - SUB) + 1];
    }

    // ---------------------------------------------------------------- the score in time
    static int step_start(int step) => (int)((long)step * blocks / STEPS);
    static int late_by(nint track, int step)                                 // odd sixteenths come 1/8 of a step late: swing
        => (step & 1) != 0 && (track == GHOST || track == HAT || track == RIM || track == ARP) ? blocks / (STEPS * 8) : 0;
    [MethodImpl(INLINE)] static bool empty(nint track, int step) => order[track * SLOTS + (step >> 5)] == '.';
    static int cell(nint track, int step)
    {
        int c = order[track * SLOTS + (step >> 5)];
        return c == '.' ? '.' : pat[(c <= 'Z' ? c - 'A' + 26 : c - 'a') * 32 + (step & 31)];
    }
    [MethodImpl(INLINE)] static float level_at(int block)                                        // level of everything at this place, 0..1
    {
        for (int c, step = (int)((long)block * STEPS / blocks); step >= 0; step--)
            if ((c = cell(LEVEL, step)) != '.') return (c - '0') * (1 / 9f);
        return 0;
    }
    static float move(int row, int block)                                   // 0..1
    {
        float x = (float)block * SLOTS / blocks;
        int i = whole(x), to = moves[row * SLOTS + i] - '0', from = empty(CRASH, i << 5) ? moves[row * SLOTS + (i != 0 ? i - 1 : SLOTS - 1)] - '0' : to;
        return (from + (to - from) * (x - i)) * (1 / 9f);
    }

    // ---------------------------------------------------------------- notes begin
    static void strike(int voice, float vel)
    {
        Hit* h = (Hit*)s->hit + voice;
        Drum* d = (Drum*)kit + voice;
        h->p = h->q = 0; h->seed = 77777u * (uint)(voice + 1); h->age = 0;
        h->fall = d->sweep; h->tone = d->tone; h->noise = d->noise; h->vel = vel;
    }
    static void start(nint track, int step)
    {
        int c = cell(track, step), chord = chords[step >> 5] - '0';
        if (empty(track, step))                                             // an empty slot ends the note
        {
            if (track == BASS) s->bass.on = 0;
            if (track == GROWL) s->growl.on = 0;
            if (track == HOOK) s->hook.on = 0;
        }
        if (c == '.') return;
        float vel = (c - '0') * (1 / 9f);
        switch (track)
        {
            case KICK: strike(0, vel); strike(1, vel); s->kick_age = 0; break;
            case SNARE: strike(2, vel); strike(3, vel); strike(4, vel); if (c > '6') s->snare_age = 0; break;
            case GHOST: strike(5, vel); break;
            case HAT: strike(6, vel); break;
            case OPEN: strike(7, vel); break;
            case RIM: strike(8, vel); break;
            case CRASH: strike(9, vel); strike(10, vel); break;
            case BASS:
                s->bass.on = c != '-' ? 1 : 0;
                if (c != '-') { s->bass.want = root[chord] + (c == 'c' ? 12 : c - '0'); s->bass.open = 1; }
                break;
            case GROWL:
                s->growl.on = c != '-' ? 1 : 0;
                if (c == '-') break;
                s->growl.from = c - '1'; s->growl.to = (c - '1' + 2) % 5; s->growl.t = 0;
                s->growl.note = root[chord] + 24;
                break;
            case HOOK:
                s->hook.on = 1; s->hook.want = 60 + c - 'a'; s->hook.open = 1;
                if (s->hook.level < .01f) s->hook.note = s->hook.want;
                break;
            case LEVEL: s->want = vel; break;
            case ARP:
                nint i = s->bells++ & (BELLS - 1);
                Bell* b = (Bell*)s->bell + i;
                float hz = pitch(tones[chord * 4 + (c - '0' & 3)] + (c > '3' ? 24 : 12));
                b->dp = step_of(hz); b->dq = step_of(hz * 2.76f);
                b->p = b->q = 0; b->level = (step & 3) == 0 ? 1 : .6f; b->pan = (i & 1) != 0 ? .8f : .2f;
                break;
        }
    }

    // ---------------------------------------------------------------- one block of 32 frames
    static float side(int age, float ms, float depth)                       // 1 = untouched; drops at the hit, comes back in a curve
    {
        float x = age / (ms * .001f * rate);
        return x >= 1 ? 1 : 1 - depth * (1 - x) * (1 - x);
    }
    [MethodImpl(ONCE)]
    static float glide(ref float v, float want, float speed)                // goes a part of the way, says where it was
    {
        float old = v;
        v += (want - old) * speed;
        return old;
    }
    [MethodImpl(ONCE)] static float between(float a, float b, nint i) => a + (b - a) * i * (1f / N);

    [MethodImpl(INLINE)] static void drums(int block)
    {
        // "Metal" is six square waves that do not fit together; their phase follows from the time alone.
        short* clang = Table<short>([411, 609, 739, 1045, 1267, 1601]);
        Block block_; float* metal = &block_.v;
        Cuts cuts; Cut* f = &cuts.a;
        nint i, k;
        for (i = 0; i < N; i++) metal[i] = 0;
        for (k = 0; k < 6; k++)
        {
            uint d = step_of(clang[k]), p = d * ((uint)block * N);
            for (i = 0; i < N; i++, p += d) metal[i] += (int)p < 0 ? -.3f : .3f;
        }
        for (k = 0; k < DRUMS; k++)
        {
            Drum* d = (Drum*)kit + k;
            Hit* h = (Hit*)s->hit + k;
            if (h->tone + h->noise < 1e-4f) continue;
            float fallen = decay(d->sweep_ms), tone = decay(d->tone_ms), hiss = decay(d->noise_ms), hold = d->hold_ms * .001f * rate;
            float up = k == 2 ? 1 + .8f * move(RISE, block) : 1;            // the snare climbs in a roll
            float vel = h->vel * volume[k], left = (1 - d->pan) * vel, right = (1 + d->pan) * vel;
            cut(f, d->lo, 1, HIGH); cut(f + 1, d->hi, 1, LOW);
            for (i = 0; i < N; i++)
            {
                float hz = d->hz * up + h->fall, x = h->tone * (sine(h->p) + d->second * sine(h->q)), n, apart = 0;
                h->p += step_of(hz); h->q += step_of(hz * d->ratio); h->fall *= fallen;
                if (h->age++ > hold) h->tone *= tone;
                n = hiss_of(ref h->seed);
                n += d->metal * (metal[i] - n);
                x = clip((x + h->noise * two((Mem*)h->f, f, n)) * d->drive);
                if (d->wide > 0) apart = h->noise * two((Mem*)h->g, f, hiss_of(ref h->seed)) * d->drive * d->wide * vel;
                h->noise *= hiss;
                drum[2 * i] += x * left + apart; drum[2 * i + 1] += x * right - apart; to_room[i] += x * vel * d->room;
            }
            if (h->tone < 1e-4f) h->tone = 0;                               // numbers near zero would be slow
            if (h->noise < 1e-4f) h->noise = 0;
        }
    }

    // A pure sine below, above it saws that beat against each other, through two wandering notches and a low pass.
    [MethodImpl(INLINE)] static void bass(int block, float place)
    {
        float* apart = Table<float>([2, 2.017f, 1.985f, 4.01f]);
        Bass* b = &s->bass;
        if (b->on == 0 && b->level < 1e-3f) return;
        glide(ref b->note, b->want, .3f);
        b->open *= decay(130 / (float)N);
        Pair pair; float* y = &pair.l;
        Cuts cuts; Cut* f = &cuts.a;
        float hz = pitch(b->note), l0 = glide(ref b->level, b->on, .15f), deep = move(BASSVOL, block);
        float wave = sine((uint)whole(place * (65536 / 16f)) << 16);        // once round in a bar
        for (nint k = 0; k < 4; k++) tune(&b->v, k, hz * apart[k], k < 3 ? 1 : .5f);
        cut(f, 115, 1, HIGH); cut(f + 1, 620 * power2(1.5f * wave), 1.3f, NOTCH); cut(f + 2, 2200 * power2(-1.2f * wave), 1.3f, NOTCH);
        cut(f + 3, 240 * power2(4.4f * move(BASSCUT, block) + 1.6f * b->open), .8f, LOW);
        for (nint i = 0; i < N; i++)
        {
            float g = between(l0, b->level, i) * duck[i] * deep, low = clip(1.3f * sine(b->p)) * g;
            b->p += step_of(hz);
            saws(&b->v, 4, y);
            for (nint c = 0; c < 2; c++)
            {
                Mem* m = (Mem*)b->f + 4 * c;
                put(SUB, i, c, low);
                float x = clip(2 * once(m + 1, f + 1, clip(1.4f * once(m, f, y[c]))));
                put(REESE, i, c, clip(2 * two(m + 2, f + 2, x)) * g);
            }
        }
    }

    // A tone bent by another one (FM), then the mouth: three filters that glide from vowel to vowel.
    [MethodImpl(INLINE)] static void growl()
    {
        float* vowel = Table<float>([320, 700, 460, 900, 780, 1250, 480, 1900, 300, 2500]);       // u o a e i
        float* mouth = Table<float>([.25f, .30f, .60f]);
        Growl* w = &s->growl;
        if (w->on == 0 && w->level < 1e-3f) return;
        float l0 = glide(ref w->level, w->on, .2f), hz = pitch(w->note), t = w->t += N / (.17f * rate);
        if (t > 1) t = 1;
        float a1 = vowel[2 * w->from], a2 = vowel[2 * w->from + 1], f1 = a1 + (vowel[2 * w->to] - a1) * t, f2 = a2 + (vowel[2 * w->to + 1] - a2) * t;
        float bend = 20000 + 50000 * sine((uint)whole(t * 16384) << 16);    // how far the second tone bends the first, in 1/65536 turns
        uint dp = step_of(hz * (1 + .15f * (1 - t) * (1 - t))), dq = step_of(hz * .5f);
        Cuts cuts; Cut* f = &cuts.a;
        cut(f, f1, .22f, BAND); cut(f + 1, f2, .18f, BAND); cut(f + 2, 2900, .3f, BAND);
        cut(f + 3, f1 * 1.05f, .22f, BAND); cut(f + 4, f2 * .94f, .18f, BAND); cut(f + 5, 3300, .3f, BAND);
        for (nint i = 0; i < N; i++)
        {
            float x = sine(w->p + ((uint)whole(bend * sine(w->q)) << 16)) + .5f * saw(w->p, dp * (1 / 1073741824f));
            w->p += dp; w->q += dq;
            x = clip(2.2f * x);
            for (nint c = 0; c < 2; c++)
            {
                float y = .25f * x;
                for (nint k = 0; k < 3; k++) y += mouth[k] * once((Mem*)w->f + 3 * c + k, f + 3 * c + k, x);
                put(GROWLS, i, c, clip(2.2f * y) * between(l0, w->level, i) * duck[i]);
            }
        }
    }

    // Six saws side by side, and six more an octave higher.
    static void hook(int block)
    {
        float* wide = Table<float>([1, 1.0024f, .9975f, 1.0061f, 1.0098f, .9907f]);
        Hook* h = &s->hook;
        if (h->on == 0 && h->level < 1e-3f) return;
        glide(ref h->note, h->want, .12f);                                  // slides quickly into the note
        h->open *= decay(180 / (float)N);
        Pair pair; float* y = &pair.l;
        Cuts cuts; Cut* f = &cuts.a;
        float hz = pitch(h->note), l0 = glide(ref h->level, h->on != 0 ? .55f + .45f * h->open : 0, .12f);
        for (nint k = 0; k < 12; k++) tune(&h->v, k, hz * (k < 6 ? wide[k] : 2 * wide[k - 6]), k < 6 ? 1 : .8f);
        cut(f, 360, 1, HIGH); cut(f + 1, 300 * power2(5 * move(LEADCUT, block) + 1.2f * h->open), .7f, LOW);
        for (nint i = 0; i < N; i++)
        {
            saws(&h->v, 12, y);
            for (nint c = 0; c < 2; c++)
                put(LEAD, i, c, clip(.4f * two((Mem*)h->f + 2 * c, f, y[c])) * between(l0, h->level, i) * (.3f + .7f * duck[i]));
        }
    }

    // The chord, three saws for every note.
    static void pad(int block)
    {
        float* wide = Table<float>([1, 1.0043f, .9958f]);
        int chord = chords[(int)((long)block * SLOTS / blocks)] - '0';
        float level = move(PAD, block);
        Pair pair; float* y = &pair.l;
        Cuts cuts; Cut* f = &cuts.a;
        for (nint k = 0; k < 12; k++) tune(&s->pad.v, k, pitch(tones[4 * chord + k / 3]) * wide[k % 3], k % 3 != 0 ? 1 : .6f);
        cut(f, 180, 1, HIGH); cut(f + 1, 200 * power2(6 * move(PADCUT, block)), .8f, LOW);
        for (nint i = 0; i < N; i++)
        {
            saws(&s->pad.v, 12, y);
            for (nint c = 0; c < 2; c++) put(PADS, i, c, two((Mem*)s->pad.f + 2 * c, f, y[c]) * level * level * (.2f + .8f * duck[i]));
        }
    }

    // The bells of the arpeggio, and the wind that rises before a drop.
    static void bells_and_wind(int block)
    {
        float fade = decay(150), rise = move(RISE, block);
        for (nint k = 0; k < BELLS; k++)
        {
            Bell* b = (Bell*)s->bell + k;
            float l = b->level;
            if (l < 1e-3f) continue;
            for (nint i = 0; i < N; i++, l *= fade)
            {
                float x = l * sine(b->p + ((uint)whole(l * 9000 * sine(b->q)) << 16));
                b->p += b->dp; b->q += b->dq;
                put(RING, i, 0, x * (1 - b->pan)); put(RING, i, 1, x * b->pan);
            }
            b->level = l;
        }
        if (rise < .01f) return;
        Cut band;
        cut(&band, 300 * power2(5 * rise), .5f, BAND);
        for (nint i = 0; i < 2 * N; i++) put(WIND, i >> 1, i & 1, once((Mem*)s->rise + (i & 1), &band, hiss_of(ref s->rise_seed)) * rise * rise);
    }

    // Echo: three sixteenths, left and right in turn. Room: eight delay lines that feed each other.
    [MethodImpl(INLINE)] static void space(float all0)
    {
        Cuts cuts; Cut* f = &cuts.a;
        Block block_; float* v = &block_.v;
        cut(f, 3800, 1.2f, LOW); cut(f + 1, 350, 1.2f, HIGH); cut(f + 2, 300, 1.2f, HIGH);
        for (nint i = 0; i < N; i++, s->at++)
        {
            float g = between(all0, s->all, i) * .85f, l, r, x, sum = 0;
            int e = s->at % echo_len, k;
            drum[2 * i] *= g; drum[2 * i + 1] *= g; music[2 * i] *= g; music[2 * i + 1] *= g;
            l = two((Mem*)s->echo_f, f, echo[e]);
            r = two((Mem*)s->echo_f + 2, f, echo[echo_len + e]);
            echo[e] = to_echo[i] * g + .48f * r + 1e-15f;                   // the tiny number keeps the tail away from the slow range near zero
            echo[echo_len + e] = .48f * l + 1e-15f;
            music[2 * i] += l; music[2 * i + 1] += r;
            x = once((Mem*)s->room_f, f + 2, to_room[i] * g + .25f * (l + r));
            for (k = 0; k < LINES; k++)
            {
                s->damp[k] += (room[room_at[k] + s->at % room_len[k]] - s->damp[k]) * .42f;
                v[k] = s->damp[k] * room_keep[k];
                sum += v[k];
            }
            sum *= -2f / LINES;
            for (k = 0; k < LINES; k++)
            {
                room[room_at[k] + s->at % room_len[k]] = v[k] + sum + ((k & 1) != 0 ? -x : x) + 1e-15f;
                drum[2 * i + (k >> 2)] += (k & 1) != 0 ? -v[k] : v[k];
            }
        }
    }

    static void make_block()
    {
        nint i, k; int b = s->block;
        for (i = 0; i < 2 * N; i++) drum[i] = music[i] = 0;
        for (i = 0; i < N; i++) to_room[i] = to_echo[i] = 0;
        for (k = 0; k < TRACKS; k++)                                        // at most one new note per track and block
            if (s->next[k] < STEPS && b >= step_start(s->next[k]) + late_by(k, s->next[k])) start(k, s->next[k]++);

        float duck0 = s->duck, all0 = glide(ref s->all, s->want, .2f);
        s->duck = side(s->kick_age, 160, .95f) * side(s->snare_age, 120, .6f);
        s->kick_age += N; s->snare_age += N;
        for (i = 0; i < N; i++) duck[i] = between(duck0, s->duck, i);
        drums(b);
        bass(b, (float)b * STEPS / blocks);
        growl();
        hook(b);
        pad(b);
        bells_and_wind(b);
        space(all0);

        // Everything together: the drums and the whole are clipped softly, then a limiter that sees one block ahead.
        Block block_; float* mix = &block_.v;
        float peak = 0, from = s->gain, next, to = s->gain + (1 - s->gain) * .012f;      // it lets go slowly
        for (i = 0; i < 2 * N; i++)
        {
            float x = knee(drum[i]) + music[i];
            s->lean[i & 1] += (x - s->lean[i & 1]) * .0007f;
            x = mix[i] = knee(x - s->lean[i & 1]);
            if (x < 0) x = -x;
            if (x > peak) peak = x;
        }
        next = peak > .78f ? .78f / peak : 1;                               // what the new block needs
        if (to > s->need) to = s->need;
        if (to > next) to = next;
        for (i = 0; i < 2 * N; i++) { done[i] = s->late[i] * between(from, to, (i >> 1) + 1); s->late[i] = mix[i]; }
        s->gain = to; s->need = next;

        if (++s->block == blocks) { s->block = 0; for (k = 0; k < TRACKS; k++) s->next[k] = 0; }     // round again, tails go on
    }

    // ---------------------------------------------------------------- what the others call
    static long at_frame;                                                   // the frame render() expects next

    static void clear(float* p, nint n) { while (n-- > 0) p[n] = 0; }
    static void jump(int block)                                             // forget everything, begin at this block
    {
        clear((float*)s, sizeof(State) / 4);
        clear(echo, 2 * echo_len);
        clear(room, room_at[LINES]);
        s->block = block; s->gain = s->need = s->duck = 1; s->kick_age = s->snare_age = rate; s->want = level_at(block);
        for (nint k = 0; k < TRACKS; k++) while (s->next[k] < STEPS && step_start(s->next[k]) + late_by(k, s->next[k]) < block) s->next[k]++;
    }
    public static void init(int r)
    {
        short* primes = Table<short>([1129, 1327, 1543, 1777, 1987, 2239, 2521, 2843]);       // frames at 48000
        rate = r; per_hz = 4294967296f / r;
        blocks = (int)(((long)BARS * 240 * r + 174 * N / 2) / (174 * N));
        echo_len = (int)((long)3 * blocks * N / STEPS);
        s = (State*)mem(sizeof(State));
        drum = (float*)mem(9 * N * 4); music = drum + 2 * N; done = music + 2 * N; to_room = done + 2 * N; to_echo = to_room + N; duck = to_echo + N;
        echo = (float*)mem(2 * echo_len * 4);
        room_len = (int*)mem(LINES * 4); room_at = (int*)mem((LINES + 1) * 4); room_keep = (float*)mem(LINES * 4);
        for (nint k = 0; k < LINES; k++)
        {
            room_len[k] = (int)((long)primes[k] * r / 48000);
            room_at[k + 1] = room_at[k] + room_len[k];
            room_keep[k] = power2(-9.97f * room_len[k] / (1.5f * r));       // 60 dB down after 1.5 s
        }
        room = (float*)mem(room_at[LINES] * 4);
        jump(0); at_frame = 0;
    }
    [MethodImpl(INLINE)] public static float length() => (float)blocks * N / rate;

    public static void render(float* stereo, long first, long frames)       // frames `first`.. of the endless loop
    {
        long round = (long)blocks * N;
        if (first != at_frame)                                              // a jump: run up over two bars, so that echo and room are there
        {
            long b = first % round / N, a = b - 2 * blocks / BARS;
            jump(a < 0 ? 0 : (int)a);
            while (s->block < b) make_block();
            if (first % N != 0) make_block();
            at_frame = first;
        }
        for (; frames-- > 0; at_frame++)
        {
            nint i = (nint)(at_frame % N);
            if (i == 0) make_block();
            *stereo++ = done[2 * i]; *stereo++ = done[2 * i + 1];
        }
    }

    // Bar, beat and levels at second t, from the score alone: it needs no sound to have been made, any thread may ask.
    static float ring(int track, int block, float ms)                       // the last hit, dying away
    {
        int step = (int)((long)block * STEPS / blocks);
        for (nint i = 0; i < 17 && step >= 0; i++, step--)                   // one bar back is enough
        {
            int c = cell(track, step), age = block - step_start(step) - late_by(track, step);
            if (c != '.' && c != '-' && age >= 0)
                return (track < BASS ? (c - '0') * (1 / 9f) : 1) * power2(age * N * -1442.695f / (ms * rate));
        }
        return 0;
    }
    static bool held(int track, int block)                                  // is a note on?
    {
        int step = (int)((long)block * STEPS / blocks);
        for (nint i = 0; i < 65 && step >= 0; i++, step--)
        {
            if (empty(track, step)) return false;
            int c = cell(track, step);
            if (c != '.') return c != '-';
        }
        return false;
    }
    static float upto1(float x) => x < 0 ? 0 : x > 1 ? 1 : x;

    public static void at(double t, Beat* b)
    {
        double length = (double)blocks * N / rate, bar;
        t -= (double)(long)(t / length) * length; if (t < 0) t += length;
        int at = (int)(t * rate / N);
        if (at >= blocks) at = blocks - 1;
        bar = t / length * BARS;
        b->t = (float)t; b->bar = (float)bar; b->k = (float)(bar / BARS);
        b->beat = (float)(bar * 4 - (int)(bar * 4));
        float all = level_at(at), rise = move(RISE, at);
        float kick = ring(KICK, at, 90), snare = ring(SNARE, at, 110);
        float free = 1 - .8f * kick; if (free > 1 - .5f * snare) free = 1 - .5f * snare;      // what the side chain leaves
        float high = ring(HAT, at, 60), open = ring(OPEN, at, 110), crash = ring(CRASH, at, 500);
        b->kick = all * kick; b->snare = all * snare;
        b->low = all * upto1((held(BASS, at) ? free * move(BASSVOL, at) : 0) + .6f * kick);
        b->lead = all * (held(HOOK, at) ? ring(HOOK, at, 260) * .7f + .3f : .5f * ring(ARP, at, 120));
        b->mid = all * upto1((held(GROWL, at) ? .75f * free : 0) + .45f * b->lead + .5f * move(PAD, at) * free);
        b->high = all * upto1(.6f * high + .6f * open + .7f * snare + .5f * crash + rise);
        b->all = upto1(.35f * b->low + .25f * b->mid + .2f * b->high + .15f * b->lead + .25f * max1(b->kick, b->snare));
    }
}
