// Demo.cs - what every part of the demo knows about the others. The C# side of demo.h and app.h of the C version.
//
// The whole program is one static class spread over the files, working on pointers: no objects, no arrays, nothing for
// a garbage collector to do. That makes it fast, keeps the pictures even, and lets it run on Mini.cs alone.
//
//   Main.cs      the show: which scene when, the clock, the test switches
//   Engine.cs    from light to letters                      Vec.cs    maths, eight numbers at a time
//   Scenes.cs    what there is to see                       Pool.cs   all cores at once
//   Music.cs     what there is to hear: the own track       Song.cs   ... or your song: beat, bars, drop
//   Decode.cs, Flac.cs, Mp3.cs   music files into samples   Tone.cs   the arithmetic of the music
//   Windows.cs / Linux.cs   window, sound, files, threads
// A call into the system normally tells the garbage collector first. The small build has none, so its calls go out [Direct].
#if FULL
global using Direct = System.Security.SuppressUnmanagedCodeSecurityAttribute;              // no effect, just a name
#else
global using Direct = System.Runtime.InteropServices.SuppressGCTransitionAttribute;
#endif
using System.Runtime.CompilerServices;

// Where the music is: t seconds, bar with fraction, beat 0..1 inside the beat, k 0..1 through the scene, levels 0..1.
struct Beat { public float t, bar, beat, k, low, mid, high, kick, snare, lead, all; }

// What a scene fills in. w = cols*sx, h = rows*sy samples; planes of floats, 64-byte aligned, a row is w rounded up
// to 16 floats long. Colours are linear light (may be above 1), z = distance (0 = nothing there).
// m = what it is made of (M_...), which only chooses the family of letters. Optional: every picture starts with 0.
unsafe struct Field
{
    public int cols, rows, sx, sy, w, h;
    public float* r, g, b, z, m;
    public int row_len => (w + 15) & ~15;
}

#pragma warning disable CS0649              // init stays empty while no scene has one
unsafe struct Scene
{
    public byte* name;                                              // text ends with a 0, as in C: Text("..."u8)
    public float bars;                                              // how long it plays
    public delegate*<void> init;                                    // once, at the start of the program
    public delegate*<Beat*, int, int, float, void> frame;           // once per picture: cols, rows, aspect
    public delegate*<Beat*, Field*, int, int, void> rows;           // sample rows y0..y1-1, called from many threads
}

static unsafe partial class Demo
{
    public const int M_ANY = 0, M_WALL = 1, M_ROOF = 2, M_WATER = 3, M_LAMP = 4, M_WIRE = 5, M_MIRROR = 6, M_SKY = 7;

    // "..."u8 is part of the program file and never moves, so its address may be kept
    public static byte* Text(System.ReadOnlySpan<byte> s) { fixed (byte* p = s) return p; }
    public static T* Table<T>(System.ReadOnlySpan<T> s) where T : unmanaged { fixed (T* p = s) return p; }
}
