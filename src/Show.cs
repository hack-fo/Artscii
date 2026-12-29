// Show.cs - what plays when. Main.cs goes through the plan bar by bar and begins again after the last act.
//
// The own track has 88 bars: intro, 8 build-up, 16 drop, 40 break, 48 second drop, 64 half time, 72 finale, 80 ending.
// The plan has 88 bars as well, so picture and music go round together.
using System.Runtime.CompilerServices;

static unsafe partial class Demo
{
    const int TITLE = 0, CUBE = 1, KNOT = 2, TUNNEL = 3, TOWER = 4, WHIRL = 5, MIRRORS = 6, SCENES = 7;
    static Scene* scene_list;

    // Before anything else: a song may ask for them while the window opens. false = something is wrong with the plan file
    [MethodImpl(INLINE)] static bool scenes(byte* plan, nint bytes)
    {
        scene_list = (Scene*)mem(SCENES * sizeof(Scene));
        // One line each: number, bars, frame, rows. The names stand in plan_words, Main.cs
        add(TITLE, SceneTitle.BARS, &SceneTitle.frame, &stage_rows);
        add(CUBE, SceneCube.BARS, &SceneCube.frame, &stage_rows);
        add(KNOT, SceneKnot.BARS, &SceneKnot.knot, &stage_rows);
        add(TUNNEL, SceneKnot.BARS, &SceneKnot.tunnel, &stage_rows);
        add(TOWER, SceneTower.BARS, &SceneTower.frame, &stage_rows);
        add(WHIRL, SceneWhirl.BARS, &SceneWhirl.frame, &stage_rows);
        add(MIRRORS, SceneMirrors.BARS, &SceneMirrors.frame, &SceneMirrors.rows);
        byte* name = plan_words + NAMES;
        for (int i = 0; i < SCENES; i++) { scene_list[i].name = name; while (*name++ > ' ') ; }
        if (!plan_read(plan, bytes)) return false;
        show = built_in = direct_song(null);
        return true;
    }
    static void composed(Show* w)                               // the plan of the own track
    {
        System.ReadOnlySpan<byte> table = [                     // scene, from which bar of it, how many bars, colours changed
            TITLE, 0, 0, 0,                                     // only with --title
            CUBE, 0, 16, 0,                                     // 16: wound up to nothing, and with the drop comes
            KNOT, 0, 4, 0,
            TUNNEL, 0, 4, 0,
            WHIRL, 0, 8, 0,
            TOWER, 0, 8, 0,
            KNOT, 0, 4, 1,                                      // 40: the break
            TUNNEL, 0, 4, 1,                                    // 44: its black end is the silence before the second drop
            WHIRL, 0, 8, 1,                                     // 48: the second drop
            MIRRORS, 0, 4, 0,
            MIRRORS, 0, 4, 2,
            TOWER, 0, 8, 2,                                     // 64: half time; at the end the fall into the dark
            CUBE, 16, 16, 0];                                   // 72: back with the finale, taken apart, solved
        for (int i = 0; i < table.Length; i += 4)
        {
            Act* p = w->plan + w->acts++;
            p->scene = table[i]; p->from = table[i + 1]; p->bars = table[i + 2]; p->turned = table[i + 3];
            p->pace = p->age = 1;
        }
        if (text_title->n > 0) { w->plan[0].bars = w->plan[1].from = 3; w->plan[1].bars = 13; }
    }
    [MethodImpl(INLINE)] static void add(int no, float bars, delegate*<Beat*, int, int, float, void> frame, delegate*<Beat*, Field*, int, int, void> rows)
    {
        Scene* s = scene_list + no;
        s->bars = bars; s->frame = frame; s->rows = rows;
    }
}
