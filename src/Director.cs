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

    [MethodImpl(INLINE)] static void strokes_of(Show* w, Song* own)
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

    // ---------------------------------------------------------------- the plan
    const int CALM = 0, MIDDLE = 1, BUILD = 2, STRONG = 3;      // how strong an act is
    // For every scene: how well it fits a calm act, one in the middle, a build-up, a strong one; and the order of the colours (engine_turned)
    // it takes in mood 1 and in mood 2; mood 0 is as it was painted. Title and tunnel: never by themselves.
    static System.ReadOnlySpan<byte> kinds => "\0\0\0\0\0\0"u8 + "001822"u8 + "142712"u8 + "\0\0\0\0\0\0"u8 + "463642"u8 + "453631"u8 + "847131"u8;
    static System.ReadOnlySpan<byte> moods => [1, 0, 0, 1, 1, 2, 0, 2, 2, 0, 2, 1, 0, 2, 1, 2];     // [8][2]: four for loud songs, four for quiet ones, in the same order: strong acts, the others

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
    // the same colours. One of tower, whirlpool, mirrors; a song that begins loud gets no mirrors.
    static int number_;                                         // of the song, see Song.mark
    static int first_scene() => TOWER + (number_ >> 1) % (3 - (number_ & 1));
    static int first_mood() => moods[(number_ >> 4 & 3) * 2 + 1];
    static int colours(int scene, int mood) => mood != 0 ? kinds[scene * 6 + 3 + mood] - '0' : 0;

    static void opening(Show* w)                                // over and over, until the plan is ready
    {
        int s = first_scene();
        w->opening = 1; w->end = 1e9f; seconds = 4;
        if (text_title->n > 0) act(w, TITLE, 0, 3, 1, 1, first_mood(), 9);
        act(w, s, 0, scene_list[s].bars * .992f, 8, 8, colours(s, first_mood()), .55f);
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
                float long_ = c->at - cut[i].at, x = long_ / (30 - 10 * part[cut[i].part].power), v = cut[i].best + c->worth - 1.3f * (x + 1 / x - 2);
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
        float all = 0, top = .01f;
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
            top = max1(top, on[a].power); all += on[a].power / m;
        }

        // 3. The scenes. The one that fits best, with some luck that belongs to the song, and not one that was just there.
        int pair = ((number_ >> 4 & 3) + (all < .55f || soft ? 4 : 0)) * 2;
        Pad pad; int* last = (int*)&pad, had = last + 16;       // act and colours where a scene was last seen
        for (i = 0; i < 32; i++) last[i] = -9;
        for (a = 0; a < m; a++)
        {
            float power = on[a].power, long_ = on[a + 1].at - on[a].at, bar = on[a].bar, room = on[a + 1].bar - bar, most = -1e9f;
            int pick = 0;
            seconds = long_ / max1(room, .01f);
            if (a == 0 && text_title->n > 0)                    // first the words, four seconds and up to the next bar
            {
                float words = min1(floor1(3.5f / seconds) + 1, room);
                act(w, TITLE, 0, 3, words, words, first_mood(), 9);
                bar += words; room -= words;
            }
            float bars = (a + 1 < m ? on[a + 1].bar : w->bars) - bar;
            int role = part[on[a].part].kind == Listen.DROP || power > .8f * top ? STRONG : a + 1 < m && part[on[a + 1].part].kind == Listen.DROP ? BUILD : power > .5f * top ? MIDDLE : CALM;
            for (i = CUBE; i < SCENES; i++)
            {
                int ago = a - last[i];
                float v = (kinds[i * 6 + role] - '0') * .35f + 1.2f * hash1(number_ + a, i) - 10f / (ago * ago * ago);
                if (i == CUBE) v -= !cube || room > 16.1f || a + 1 == best || a + 2 == best ? 99 : ago < 5 ? 3 : 0;
                if (v > most) { most = v; pick = i; }
            }
            // The high point is the cube's: it turns through the bars before, and with the drop it is back
            bool before = a + 1 == best && role != STRONG;
            if (cube && room < 16.1f && (a == best || (before && on[a + 2].bar - on[a + 1].bar < 16.1f))) pick = CUBE;
            if (a == 0) pick = first_scene();
            int mood = a != 0 ? moods[pair + (role != STRONG && pick != CUBE ? 1 : 0)] : first_mood();
            if (last[pick] == a - 1) mood = had[pick]; else if (mood == had[pick]) mood = moods[pair] + moods[pair + 1] - mood;
            had[pick] = mood; last[pick] = a;
            int turned = colours(pick, mood);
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
        number_ = own != null ? (int)(own->mark & 0xffff) : 0;
        if (own == null) composed(w); else if (own->heard.parts != 0) plan_of(w, own); else opening(w);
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
        engine_turned = p->turned;
    }
}
