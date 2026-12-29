// Director.cs - the show for somebody's own song, and the strokes of the drums. How: docs/DIRECTOR.md. Once for every song:
//
//   strokes_of()   every stroke of kick and snare
//   plan_of()      1  where the scene changes: the best way through the borders of the parts that Listen.cs found
//                  2  how strong every act is
//                  3  which scene, how fast, in which colours
//   by_hand()      instead of 1 to 3, or of the show of the own track: the lines of a plan file (docs/PLAN.md)
// Before every picture: direct() takes the show of the song that plays, act_on() says where in its scene the picture is.
using System.Runtime.CompilerServices;
using static Engine;

struct Act
{
    public float from, bars;                    // the bar of the scene where the act begins; how many bars of music it lasts
    public float pace, age;                     // with every bar of music the scene goes on by `pace` bars, a stroke of the drums ages by `age`: slow scenes, quick drums. All of them 1 in the own track
    public int scene, turned;                   // other colours, see engine_turned
}
struct Stroke { public float bar; public int @is; }             // two bits each for the kick (1, 2), the snare (4, 8), any of them (16, 32); the first of the two = hard, the second = soft
struct Border { public float at, worth, best; public int part, from; }         // where the scene may change: second; ..; the best sum up to here, and where the act before began
struct Place { public float at, bar, power; public int part; }  // an act: second, bar, how strong, the part it begins with

unsafe struct Show                              // all that is made for one song, in one block; its rows stand behind it
{
    public Act* plan; public Stroke* stroke; public Border* cut; public Place* on;
    public int first, acts, strokes, bars;      // the acts before `first` are only material for by_hand(); bars of the music: after so many it begins again
    public int opening, soft;                   // not heard yet; no beat: the scenes come out of the dark and go back into it
    public int number;                          // of the song; 0: the own track
    public fixed float heard[2 * Demo.OWN_LUCK];     // what was heard in it, 0..1, see Demo.cs: in the first 30 s, for the first act, for the show begins before the rest is known; and in all of it
    public float end;                           // the last sound; 0: the own track
}

static unsafe partial class Demo
{
    const int CUTS = 4096, ACTS = 1024, MOST = 1 << 16, FULL = 1 << 16, PLAN_MOST = 1000;       // borders, acts of plan_of(), strokes, all acts: enough for hours; lines of a plan file
    const float DESIGN = .7273f;                // bars a second of the music the scenes were made for

    // ---------------------------------------------------------------- the strokes
    // Own track, and songs whose bars are sure: a stroke is looked for on every sixteenth; it is there when the level jumps up.
    // The own track says exactly what it plays. In a song that is only listened to, hats and voices look like snares now and
    // then, and a cymbal drowns the kick: whatever hits on two and four is the snare, whatever hits on the one is the kick, and
    // other kicks have to be a quarter away from the last.
    // Only the beat is sure, or the song is in 3/4: strokes are looked for everywhere. No beat, or not heard yet: the same, but all of them are soft.
    // A whole bar without a kick, or without a snare: soft ones on their places, so that nothing on the stage ever stands still.
    const int SOFT = 4;                         // bit 0: kick, 1: snare; times SOFT: half as hard

    static void strokes_of(Show* w, Song* own)
    {
        Heard* h = own != null ? &own->heard : null;
        float length = own != null ? Song.length(own) : Track.length();
        Beat was, x;
        level_at(own, length - .01, &x);
        w->bars = 1 + whole(own != null ? (float)Song.bar_of(own, length - .01) : x.bar);
        bool sure = own == null || h->sure != Listen.NOTHING, grid = own == null || (h->sure == Listen.SURE && h->metre == 4);
        int steps = own == null ? w->bars * 16 : grid ? h->beats * 4 - 4 : h->steps;
        Pad pad; float* last = (float*)&pad, real = last + 4, hit_ = last + 8;          // bars: the last one kept of each kind, the one before that of `any`; the last that was no made-up one
        for (int i = 0; i < 6; i++) last[i] = -9;
        for (int i = 0; i < steps; i++)
        {
            float t = i * .01f, high = 0;
            if (own == null) t = i * (length / steps);
            else if (grid) { float* b = h->beat + i / 4; t = b[0] + (b[1] - b[0]) * (i & 3) * .25f; }
            float bar = own != null ? (float)Song.bar_of(own, t) : i / 16f;
            if (grid) bar = floor1(bar * 16 + .5f) / 16;
            int at = whole(bar * 16), hits = 0, o = 0;
            level_at(own, t - .020f, &was);
            hit_[0] = hit_[1] = 0;
            for (int j = 0; j < (grid ? 5 : 1); j++)
            {
                level_at(own, t - .006f + j * .012f, &x);
                for (int k = 0; k < 2; k++) hit_[k] = max1(hit_[k], (&x.kick)[k]);
                if (j < 3) high = x.high - was.high;
            }
            for (int k = 0; k < 2; k++) if (hit_[k] > (own != null ? .45f : .28f) && hit_[k] > (&was.kick)[k] * 1.4f) hits |= (hit_[k] < .45f || !sure ? SOFT : 1) << k;
            if (own != null && grid)
            {
                float loud = max1(hit_[0], hit_[1]);
                hits = (at & 7) == 4 ? loud > .35f ? 2 : 0 : (at & 15) != 0 ? hits & 1 & ~at : loud > .3f || high > .15f ? 1 : 0;
            }
            for (int k = 0; k < 2; k++)
            {
                if ((hits & (1 | SOFT) << k) != 0) real[k] = bar;
                else if (sure && bar - real[k] > 1.01f && (at & (k != 0 ? 7 : 15)) == 4 * k) hits |= SOFT << k;
            }
            for (int k = 0; k < 3; k++)                         // a roll counts as eighths
            {
                if ((hits & (1 | SOFT) * (k + 1)) == 0 || bar - last[k] < (own != null && grid && k == 0 && (at & 3) != 0 ? .24f : .1f)) continue;
                // In a roll the light of every stroke is soft, or the whole picture flashes more than three times a second.
                bool roll = k == 2 && bar - last[3] < .3f;
                if (k == 2) last[3] = last[2];
                last[k] = bar;
                o |= ((hits & (k + 1)) != 0 && !roll ? 1 : 2) << 2 * k;
            }
            if (o != 0 && w->strokes < MOST) { Stroke* s = w->stroke + w->strokes++; s->bar = bar; s->@is = o; }
        }
    }
    static void level_at(Song* s, double t, Beat* x) { if (s != null) Song.levels(s, t, &x->low); else Track.at(t, x); }

    // ---------------------------------------------------------------- what belongs to the song alone
    struct Colours { public fixed float all[36]; }
    static Colours colours;
    public static float* tint => (float*)at(ref colours);       // the six colours of the show, see Stage.cs, three numbers each
    public static float* sides => tint + 18;                    // and those of the sides of a cube
    public static int made;                                     // another number: the answers of vary() have changed, tables have to be made anew
    static uint asked;                                          // what the answers belong to
    public static int luck;                                     // number of the song, 0: the own track
    static int again;                                           // how often the scene was there before
    static float* known;                                        // what was heard in it

    public static float vary(int what, float from, float to, float usual) =>
        luck != 0 ? mix1(from, to, what < OWN_LUCK ? known[what] : hash1(luck, what + (what < OWN_ACT ? 0 : 128 * again))) : usual;

    // `all` answers for one scene. t: from, to and as in the own track, in parts of `part`. The first numbers of `what` are as they are, up to `heard_`;
    // from there on `song` more, from `act` on `more` more.
    public static void wishes(float* to, sbyte* t, int all, float part, int heard_, int song, int act, int more)
    {
        for (int i = 0; i < all; i++, t += 3) to[i] = vary(i < heard_ ? i : i + (i < act ? song : more), t[0] * part, t[1] * part, t[2] * part);
    }

    static void hear(float* to, Heard* h)
    {
        Pad pad = default; float* sum = (float*)&pad;
        float all = 1e-3f, hits = 0, soft = 0, even = 0;
        int steps = h->steps;
        for (int i = 1; i < steps; i++)
        {
            float now_ = 0;
            for (int k = 0; k < 6; k++)
            {
                byte* l = h->level + k * steps + i;
                sum[k] += l[0];
                if (k < 3) now_ += l[0]; else if (k < 5 && l[0] > 90 && l[-1] <= 90) hits++;
            }
            all += now_;
            soft += (now_ - soft) * .01f;
            float x = soft - all / i;                           // against the average up to here
            even += max1(x, -x);
        }
        // half of 136 songs are below the first number; the second one spreads them evenly over 0..1
        short* half = Table<short>([370, 110, 270, 54, 32, 40, 220, 30, 314, 65]);
        sum[1] = sum[2]; sum[2] = hits * all / steps; sum[3] = even; sum[4] = sum[5];
        for (int i = 0; i < 5; i++) to[i] = 1 / (1 + pow1(half[2 * i] * .001f / max1(sum[i] / all, 1e-4f), half[2 * i + 1] * .1f));
    }

    // The six colours of the own track and the sides of its cube, in the order of Stage.cs. A song has six others, from a wheel of eight that glow:
    // 0 turquoise, 1 ice, 2 blue, 3 violet, 4 pink, 5 ruby, 6 fire, 7 gold, 0 again. PINK, which covers half the picture, and VIOLET, which lies in the
    // dark, are neighbours between ice and ruby: a whole ground in gold or green is mud. The other four come from the other side of the wheel and
    // stand out. The order of an act says which of the two is PINK and which goes where: 0 for quiet ones, 1 for loud ones, 2 for what comes back,
    // 3 and 4 only by hand.
    static float* usual => Table<float>([.16f, .80f, 1.25f, 1.25f, .80f, .16f, 1.30f, .22f, .72f, .50f, .26f, 1.35f, .10f, 1.10f, .62f, 1.35f, .40f, .10f,
        1.25f, .20f, .66f, 1.15f, .30f, .06f, .98f, .98f, 1.10f, 1.20f, .86f, .10f, .10f, .62f, 1.30f, .10f, 1.02f, .42f]);

    const int MINE = OWN_LUCK + 80;                             // numbers for vary(): colours 0 to 5 and 26 to 37, cast 8 to 15 and 25; the room has 16 to 24

    static void colour(float* to, float at, float light)        // where on the wheel
    {
        at -= 8 * floor1(at / 8);
        int i = whole(at);
        sbyte* a = Table<sbyte>([8, 73, 86, 13, 57, 107, 20, 34, 116, 50, 21, 116, 110, 14, 64, 112, 9, 39, 112, 29, 3, 108, 62, 3, 8, 73, 86]) + 3 * i;
        float t = at - i;
        if (i == 5 || i == 7) t = t > .5f ? 1 : 0;              // between ruby and fire lies salmon, between gold and turquoise olive: not those
        for (int k = 0; k < 3; k++) to[k] = mix1(a[k], a[k + 3], t) * light * (1 / 80f);
    }

    static void colours_of(int set)
    {
        const int MID = 6, APART = 7, WHO = 8, TURN = 9, SIDE = 10, WIDE = 11, LIGHT = 26;
        for (int i = 0; i < 36; i++) tint[i] = usual[i];
        if (luck == 0) return;
        Pad pad; float* v = (float*)&pad;
        wishes(v, Table<sbyte>([                                // in tenths
            35, 45, 0,  35, 45, 0,  0, 0, 0,  0, 0, 0,  35, 45, 0,  35, 45, 0,       // where each of the six lies, off its place
            19, 41, 0,  6, 11, 0,                               // the middle between PINK and VIOLET, how far they are from it
            0, 60, 0,  0, 60, 0,  15, 37, 0,                    // the order; first side and first colour of the cube
            4, 14, 0]), 12, .1f, 0, MINE + 32, MID, MINE - MID);        // how far the others are apart
        int who = whole(v[WHO]) + set;
        for (int i = 0; i < 6; i++)
        {
            float* to = sides + (i + whole(v[TURN])) % 6 * 3;
            colour(tint + 3 * i, v[MID] + v[i] + (i / 2 == 1 ? ((who + i) & 1) != 0 ? v[APART] : -v[APART] : ((i + who) % 3 - 1) * v[WIDE]),
                vary(MINE + LIGHT + i, i == 3 ? .5f : .8f, i == 3 ? .8f : 1.1f, 0));
            colour(to, v[SIDE] + 1.6f * i, (i & 1) != 0 ? 1 : .6f);
            if (i == 5) for (int k = 0; k < 3; k++) to[k] = k < 2 ? 1.05f : 1.4f;       // nearly white: a cold one, or it was grey where it is dim
        }
    }

    // ---------------------------------------------------------------- the plan
    const int CALM = 0, MIDDLE = 1, BUILD = 2, STRONG = 3;      // how strong an act is
    // For every scene: how well it fits a calm act, one in the middle, a build-up, a strong one; and what a song that likes it has much of: OWN_...
    // Title and tunnel: never by themselves.
    static System.ReadOnlySpan<byte> kinds => "\0\0\0\0\0"u8 + "00182"u8 + "14270"u8 + "\0\0\0\0\0"u8 + "46361"u8 + "45362"u8 + "84714"u8;

    static float seconds;                                       // of a bar, in this act

    // A scene fills its act; but it is at most as fast as in the own track, times `quick`: with too little time it stops before its end.
    static void act(Show* w, int scene, float from, float to, float bars, float room, int turned, float quick)
    {
        float usual = DESIGN * seconds;
        Act* p = w->plan + w->acts++;
        p->from = from; p->bars = bars; p->scene = scene; p->turned = turned;
        p->pace = min1((to - from) / max1(room, .01f), quick * usual); p->age = max1(p->pace, usual);
    }

    // What a song begins with is known before the song is, from its number alone: the opening and the plan begin with the same scene in
    // the same colours. One of tower, whirlpool, mirrors, whatever the song likes best; a song that begins loud gets no mirrors but the knot.
    static int number_;                                         // of the song, see Song.mark; the last bit: it begins loud
    static float like(int scene) => hash1(number_, MINE + 7 + scene);       // as in vary(), which only knows the song that plays
    static int first_scene()
    {
        int best = (number_ & 1) != 0 ? KNOT : MIRRORS;
        for (int i = TOWER; i < MIRRORS; i++) if (like(i) > like(best)) best = i;
        return best;
    }
    static int first_set() => number_ & 1;

    static void opening(Show* w)                                // over and over, until the plan is ready
    {
        int s = first_scene();
        w->opening = 1; w->end = 1e9f; seconds = 4;
        if (text_title->n > 0) act(w, TITLE, 0, 3, 1, 1, first_set(), 9);
        act(w, s, 0, scene_list[s].bars * .992f, 8, 8, first_set(), .55f);
    }

    static void plan_of(Show* w, Song* own)
    {
        Heard* h = &own->heard;
        Part* part = h->part;
        Border* cut = w->cut, c;
        Place* on = w->on;
        int high = h->best, parts = h->parts, n = 1, m = 0, best = -9, i, a, k, steps = h->steps;
        byte* level = h->level;
        // The cube turns by the bars of the music: they have to be sure, even, and neither very short nor very long
        float one = h->sure == Listen.SURE && h->steady != 0 ? h->bar[1] - h->bar[0] : 0, length = Song.length(own);
        bool cube = one > .92f && one < 2.8f, soft = h->sure == Listen.NOTHING;
        w->soft = soft ? 1 : 0;

        // Some songs have long acts, some short ones: a song with many strokes rather short ones
        float* much = w->heard + OWN_LUCK;
        float slow = .65f + .35f * (1 - much[OWN_BUSY]) + .6f * hash1(number_, MINE + 25);

        // 1. Changes come only where a part begins: best of all with a drop, or where it gets much louder or softer. Where a part goes on
        // for very long also after 8, 16 .. bars of it. All ways to choose are weighed: what the borders are worth, less what it costs that
        // an act is much longer or shorter than it should be (20 s when it is loud, 30 s when it is quiet). Less than 8 s is never enough.
        for (i = steps; --i > 0 && level[i] + level[i + steps] + level[i + 2 * steps] < 12;) ;
        w->end = min1(length, max1(i * .01f + .5f, length - 3));
        for (int p = 0; p < parts; p++) for (int b = 0; b < part[p].bars; b += 8)
        {
            float at = h->bar[part[p].bar + b], jump = part[p].better;
            if (at < 8 || n == CUTS - 1) continue;
            c = cut + n++;
            c->at = at; c->part = p;
            c->worth = b != 0 ? -.6f : 4.5f * max1(jump, -jump) - .35f + (part[p].kind == Listen.DROP ? .8f : 0) + (p == high ? 2 : 0);
        }
        cut[n].at = w->end; cut[n].part = parts;
        for (int j = 1; j <= n; j++)
        {
            c = cut + j;
            c->best = -1e9f;
            for (i = 0; i < j; i++)
            {
                float long_ = c->at - cut[i].at, x = long_ / ((30 - 10 * part[cut[i].part].power) * slow), v = cut[i].best + c->worth - 1.3f * (x + 1 / x - 2);
                if (i != 0 && long_ < 8) v = -1e9f;
                if (cube && cut[i].part == high && cut[i].worth > 0 && long_ > one * 16.1f) v -= 6;         // the cube has 16 bars after the drop
                if (v > c->best) { c->best = v; c->from = i; }
            }
        }
        for (i = n; i != 0; i = cut[i].from) m++;
        if (m > ACTS) m = ACTS;                                 // hours and hours
        for (i = n, a = m; a >= 0; i = cut[i].from, a--)
        {
            float most = 0, bar = 0;
            on[a].at = cut[i].at; on[a].part = cut[i].part;
            // Bars that are not sure: the moment close by where the loudness changes most, half a second before against half a second after; if there is a beat, the beat next to it
            if (a != 0 && a < m && h->sure != Listen.SURE) for (int s = whole(cut[i].at * 100) - 200, e = s + 400; s < e && s + 50 <= steps; s++)
            {
                int sum = 0;
                for (k = 0; k < 3; k++) for (int j = 0; j < 50; j++) sum += level[k * steps + s + j] - level[k * steps + s - 1 - j];
                if (sum < 0) sum = -sum;
                if (sum > most) { most = sum; on[a].at = s * .01f; }
            }
            if (a != 0) bar = (float)Song.bar_of(own, on[a].at);
            on[a].bar = soft ? bar : floor1(bar * 4 + .5f) / 4;
        }

        // 2. How strong is every act, on average over its parts?
        float top = .01f;
        for (a = 0; a < m; a++)
        {
            float sum = 0, many = 1e-3f;
            int p = on[a].part;
            do
            {
                sum += (part[p].bars + 1e-3f) * part[p].power; many += part[p].bars;
                if (p == high) best = a;
            } while (++p < on[a + 1].part);
            on[a].power = sum / many;
            top = max1(top, on[a].power);
        }

        // 3. The scenes. The one that fits best, with some luck that belongs to the song, and not one that was just there.
        Pad pad; int* last = (int*)&pad, had = last + 16;       // act and set where a scene was last seen
        for (i = 0; i < 32; i++) last[i] = -9;
        for (a = 0; a < m; a++)
        {
            float power = on[a].power, long_ = on[a + 1].at - on[a].at, bar = on[a].bar, room = on[a + 1].bar - bar, most = -1e9f;
            int pick = 0;
            seconds = long_ / max1(room, .01f);
            if (a == 0 && text_title->n > 0)                    // first the words, four seconds and up to the next bar
            {
                float words = min1(floor1(3.5f / seconds) + 1, room);
                act(w, TITLE, 0, 3, words, words, first_set(), 9);
                bar += words; room -= words;
            }
            float bars = (a + 1 < m ? on[a + 1].bar : w->bars) - bar;
            int role = part[on[a].part].kind == Listen.DROP || power > .8f * top ? STRONG : a + 1 < m && part[on[a + 1].part].kind == Listen.DROP ? BUILD : power > .5f * top ? MIDDLE : CALM;
            for (i = CUBE; i < SCENES; i++)
            {
                int ago = a - last[i];
                float v = (kinds[i * 5 + role] - '0') * .35f + 1.2f * hash1(number_ + a, i) - 10f / (ago * ago * ago);
                if (kinds[i * 5] != 0) v += 4.5f * like(i) + 1.5f * much[kinds[i * 5 + 4] - '0'];
                if (i == CUBE) v -= !cube || room > 16.1f || a + 1 == best || a + 2 == best ? 99 : ago < 5 ? 3 : 0;
                if (v > most) { most = v; pick = i; }
            }
            // The high point is the cube's: it turns through the bars before, and with the drop it is back
            bool before = a + 1 == best && role != STRONG;
            if (cube && room < 16.1f && (a == best || (before && on[a + 2].bar - on[a + 1].bar < 16.1f))) pick = CUBE;
            if (a == 0) pick = first_scene();
            int turned = a != 0 ? role == STRONG || pick == CUBE ? 1 : 0 : first_set();
            if (last[pick] == a - 1) turned = had[pick]; else if (turned == had[pick]) turned = 2;
            had[pick] = turned; last[pick] = a;
            if (pick == CUBE) act(w, CUBE, before ? 16 - room : 16, before ? 16 : 16 + room, bars, room, turned, 9);        // bar for bar
            else if (pick == KNOT && long_ > 15 && !soft)       // it swallows the camera, and on we go inside
            {
                float half = floor1(room * .5f + .5f);
                act(w, KNOT, 0, 4, half, half, turned, 9); act(w, TUNNEL, 0, 3.96f, bars - half, room - half, turned, 9);
            }
            else act(w, pick, 0, pick == KNOT ? 4 : scene_list[pick].bars * .992f, bars, room, turned, .55f + .45f * (role == STRONG ? 1 : power));
        }
    }

    // ---------------------------------------------------------------- a show set by hand
    static Act* plan_line;                                      // read by plan_read(), Main.cs. scene SCENES = as it is without a plan; bars < 0 = seconds, 0 = up to the next part
    static int plan_lines;                                      // 0 = there is none

    static double bar_of(Song* s, double t) => s != null ? Song.bar_of(s, t) : t * (88 / Track.length());
    static double second_of(Song* s, double bar)                // the bars only ever grow: halve until found. No such bar: the last second
    {
        double a = 0, z = s != null ? Song.length(s) : Track.length();
        while (z - a > 1e-4) { double m = (a + z) / 2; if (bar_of(s, m) < bar) a = m; else z = m; }
        return z;
    }

    // The acts from bar `bar` on, over and over: what lies between two bars goes into the plan. The acts are those of the show that is there
    // without a plan, or the one with the number `only`. The answer: where the next part of that show begins; the tunnel is one part with the knot.
    static float copy(Show* w, int only, float bar, float at, float to)
    {
        for (int i = only; bar < to || (only == 0 && w->plan[i].scene == TUNNEL);)
        {
            Act* p = w->plan + i, next = w->plan + w->acts;
            float a = max1(at, bar), z = min1(to, bar + p->bars);
            if (a > at && z > a && a > to - 1.9f)               // too short to be seen: the act before goes on, slower
            {
                next--;
                next->pace *= next->bars / (next->bars + z - a);
                next->bars += z - a;
            }
            else if (z > a)
            {
                *next = *p;
                next->from += (a - bar) * p->pace; next->bars = z - a;
                w->acts++;
            }
            bar += p->bars;
            if (only == 0 && ++i == w->first) i = 0;
        }
        return bar;
    }

    // The lines of the plan, over and over, up to the end of the music. A scene goes bar by bar with the music; in an act that is longer
    // it goes slower, down to a seventh of that (as the director has it), or plays several times. The words of --title lie over what the plan begins with.
    static void by_hand(Show* w, Song* own)
    {
        float end = w->bars, words = w->plan->scene == TITLE ? w->plan->bars : 0, at = 0, to;
        double off = 0;
        if (own != null) seconds = Song.length(own) / end;
        w->first = w->acts;
        copy(w, 0, 0, 0, words);
        for (int i = 0; at < end; at = to)
        {
            Act* l = plan_line + i;
            float free = max1(at, words);
            if (++i >= plan_lines) i = plan_line->scene == SCENES ? 1 : 0;      // the first line only says where the others begin
            to = l->bars != 0 ? at + l->bars : copy(w, 0, 0, 1e9f, free + 1.9f);
            if (l->bars < 0)
            {
                double due = second_of(own, at) + off - l->bars;
                to = (float)bar_of(own, due);
                if (w->soft == 0) to = floor1(to * 4 + .5f) / 4;                // on the beat; what that moves counts for the next act, so that it does not add up
                off = due - second_of(own, to);
            }
            else off = 0;
            to = max1(to, at + .2f);                            // the last bar may last longer than the song: seconds stand still there
            if (to > end - .1f) to = end;                       // what is left is no act; --acts rounds the bars
            int only = 0;
            if (l->scene != SCENES)
            {
                float rest = scene_list[l->scene].bars - l->from, bars = to - at;
                int acts = w->acts;
                while (bars > 7 * rest) bars = floor1(bars * .5f + .5f);
                w->acts = only = FULL - 1;
                act(w, l->scene, l->from, l->from + min1(rest, bars), bars, bars, l->turned, 9);
                w->acts = acts;
            }
            copy(w, only, only != 0 ? at : 0, free, to);
        }
        w->plan += w->first; w->acts -= w->first;
    }

    // null = no memory: then the show of the own track. own = null: that one
    public static Show* direct_song(Song* own)
    {
        Show* w = (Show*)take(sizeof(Show) + FULL * sizeof(Act) + CUTS * sizeof(Border) + (ACTS + 1) * sizeof(Place) + MOST * sizeof(Stroke));
        if (w == null) return null;
        w->plan = (Act*)(w + 1); w->cut = (Border*)(w->plan + FULL); w->on = (Place*)(w->cut + CUTS); w->stroke = (Stroke*)(w->on + ACTS + 1);
        strokes_of(w, own);
        seconds = 1;
        w->number = number_ = own != null ? (int)(own->mark & 0xffff) : 0;
        if (own == null) composed(w);
        else
        {
            // The first act looks as it began: with what was heard in the first 30 s alone, for how loud is loud is not the same in the whole song
            Song* now_ = Song.own;
            float* first = now_ != null && now_->show != null && now_->show->number == number_ ? now_->show->heard : w->heard + OWN_LUCK;
            hear(w->heard + OWN_LUCK, &own->heard);
            for (int i = 0; i < OWN_LUCK; i++) w->heard[i] = first[i];
            if (own->heard.parts != 0) plan_of(w, own); else opening(w);
        }
        if (plan_lines > 0) by_hand(w, own);
        return w;
    }

    // ---------------------------------------------------------------- for Main.cs
    public static Show* show, built_in;                             // the one that plays; the one of the own track
    static bool fresh_plan;                                     // the plan has just taken the place of the opening
    public static float act_start, act_pace, act_age;           // bar `act_start` of the music is bar 0 of the scene; pace, age: see Act
    static int act_scene;                                       // of the picture before
    static float act_bar, ahead, ahead_since;                   // bars of the scene: where it is, how far the opening was ahead of the plan; since which second

    static void direct()                                        // before every picture
    {
        Song* s = Song.own;
        Show* w = s != null && s->show != null ? s->show : built_in;
        if (w == show) return;
        fresh_plan = show->opening > w->opening;
        show = w;
    }

    [MethodImpl(INLINE)] static void act_on(Act* p, float from, Beat* b)             // the act that plays, and the bar of the music where it began: sets b->k, colours, light and what the drums need
    {
        float slip = 0, at_;
        int often = 0, first = 1;
        for (Act* a = show->plan; a < p; a++) if (a->bars != 0)
            {
                if (a->scene != TITLE) first = 0;               // twice in a row: the cube before and after the drop is the same one
                if (a->scene == p->scene && a[1].scene != p->scene) often++;
            }
        luck = show->number; again = often; known = show->heard + (first != 0 ? 0 : OWN_LUCK);
        uint asks = (uint)luck << 16 | (uint)(often * 16 + p->turned * 2 + first + 1);
        if (asked != asks)
        {
            asked = asks; made++;
            colours_of(p->turned);
        }
        engine_light = 1;
        if (show->end > 0)
        {
            at_ = p->from + (b->bar - from) * p->pace;
            float up = min1(b->t, show->end - b->t);
            if (show->soft != 0) up = min1(up, 5 * min1(b->bar - from, from + p->bars - b->bar));
            engine_light = smooth1(0, 1, up);
            // The opening goes over into the first act without a jump: what it was ahead is made up for little by little
            if (fresh_plan) { ahead = act_bar - at_; ahead_since = b->t; }
            if (p->scene != act_scene || b->t < ahead_since) ahead = 0;
            fresh_plan = false; act_scene = p->scene;
            slip = ahead * (1 - smooth1(0, 3 + 6 * max1(ahead, -ahead), b->t - ahead_since));
            act_bar = at_ + slip;
        }
        act_start = from - (p->from + slip) / p->pace; act_pace = p->pace; act_age = p->age;
        b->k = (p->from + slip + (b->bar - from) * p->pace) / scene_list[p->scene].bars;
        engine_turned = luck != 0 ? 0 : p->turned;              // in a song the order says which of its colours goes where
    }
}
