// Show.cs - what plays when. Main.cs goes through the plan bar by bar and begins again after the last act.
//
// The own track has 88 bars: intro, 8 build-up, 16 drop, 40 break, 48 second drop, 64 half time, 72 finale, 80 ending.
// The plan has 88 bars as well, so picture and music go round together.
using System.Runtime.CompilerServices;

#pragma warning disable CS0649              // Act comes out of a table
struct Act { public byte scene, from, bars, turned; }           // from: the bar of the scene where the act begins; turned: other colours, see engine_turned

static unsafe partial class Demo
{
    const int TITLE = 0, CUBE = 1, KNOT = 2, TUNNEL = 3, TOWER = 4, WHIRL = 5, MIRRORS = 6, SCENES = 7;
    static Scene* scene_list;
    static Act* plan;
    static int acts;

    static void scenes()
    {
        scene_list = (Scene*)mem(SCENES * sizeof(Scene));
        // One line each: number, name, bars, frame, rows
        add(TITLE, "title"u8, SceneTitle.BARS, &SceneTitle.frame, &stage_rows);
        add(CUBE, "cube"u8, SceneCube.BARS, &SceneCube.frame, &stage_rows);
        add(KNOT, "knot"u8, SceneKnot.BARS, &SceneKnot.knot, &stage_rows);
        add(TUNNEL, "tunnel"u8, SceneKnot.BARS, &SceneKnot.tunnel, &stage_rows);
        add(TOWER, "tower"u8, SceneTower.BARS, &SceneTower.frame, &stage_rows);
        add(WHIRL, "whirl"u8, SceneWhirl.BARS, &SceneWhirl.frame, &stage_rows);
        add(MIRRORS, "mirrors"u8, SceneMirrors.BARS, &SceneMirrors.frame, &SceneMirrors.rows);
        // and here what they do once, at the start of the program
        stage_init();
        SceneWhirl.init();
        SceneMirrors.init();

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
        acts = table.Length / sizeof(Act);
        plan = (Act*)mem(table.Length);
        for (int i = 0; i < table.Length; i++) ((byte*)plan)[i] = table[i];
        if (text_title->n > 0) { plan[0].bars = plan[1].from = 3; plan[1].bars = 13; }
    }
    [MethodImpl(INLINE)] static void add(int no, System.ReadOnlySpan<byte> name, float bars, delegate*<Beat*, int, int, float, void> frame, delegate*<Beat*, Field*, int, int, void> rows)
    {
        Scene* s = scene_list + no;
        s->name = Text(name); s->bars = bars; s->frame = frame; s->rows = rows;
    }
}
