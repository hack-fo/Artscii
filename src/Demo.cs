// Demo.cs - what every part of the demo knows about the others. The C# side of demo.h and app.h of the C version.
//
// The whole program is one static class spread over the files, working on pointers: no objects, no arrays, nothing for
// a garbage collector to do. That makes it fast, keeps the pictures even, and lets it run on Mini.cs alone.
//
//   Main.cs      the clock, the test switches               Show.cs   which scene when
//   Engine.cs    from light to letters                      Vec.cs    maths, eight numbers at a time
//   Scene*.cs    what there is to see                       Stage.cs  solid things, light, shadow, room, camera
//   Text.cs      words in the picture, if asked for         Pool.cs   all cores at once
//   Music.cs     what there is to hear: the own track       Song.cs   ... or your song: beat, bars, drop
//   Listen.cs    what is in your song                       Director.cs  the show for it
//   Decode.cs, Flac.cs, Mp3.cs   music files into samples   Tone.cs   the arithmetic of the music
//   Windows.cs / Linux.cs   window, sound, files, threads
// A call into the system normally tells the garbage collector first. The small build has none, so its calls go out [Direct].
#if FULL
global using Direct = System.Security.SuppressUnmanagedCodeSecurityAttribute;              // no effect, just a name
#else
global using Direct = System.Runtime.InteropServices.SuppressGCTransitionAttribute;
#endif
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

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

unsafe struct Scene
{
    public byte* name;                                              // ends before a space: word()
    public float bars;                                              // how long it plays
    public delegate*<Beat*, int, int, float, void> frame;           // once per picture: cols, rows, aspect
    public delegate*<Beat*, Field*, int, int, void> rows;           // sample rows y0..y1-1, called from many threads
}

// Room for 64 numbers on the stack:  Pad pad; float* p = (float*)&pad;
// stackalloc does the same, but the compiler then adds a check to the function: 10 to 40 bytes more each, packed.
[StructLayout(LayoutKind.Sequential, Size = 256)] struct Pad { int _; }
[StructLayout(LayoutKind.Sequential, Size = 4000)] struct Room { int _; }           // the same for 1000 numbers
[StructLayout(LayoutKind.Sequential, Size = 16384)] struct Hall { int _; }          // and for 4096

static unsafe partial class Demo
{
    // What belongs to the song alone, and makes its show a demo of its own: Director.cs works it out, every scene asks for it with vary().
    // what < OWN_LUCK: heard in the song. From OWN_LUCK on: luck, the same in the whole show; from OWN_ACT on: other luck every time the scene comes back.
    // Every scene has numbers of its own from OWN_LUCK and OWN_ACT on, or two would vary alike. The own track: always `usual`, the show as it was composed.
    // much bass; much treble; many strokes; loud and soft parts far apart; much melody or voice
    public const int OWN_BASS = 0, OWN_BRIGHT = 1, OWN_BUSY = 2, OWN_WIDE = 3, OWN_LEAD = 4, OWN_LUCK = 8, OWN_ACT = 128;

    public const int M_ANY = 0, M_WALL = 1, M_ROOF = 2, M_WATER = 3, M_LAMP = 4, M_WIRE = 5, M_MIRROR = 6, M_SKY = 7;

    // "..."u8 is part of the program file and never moves, so its address may be kept
    public static byte* Text(System.ReadOnlySpan<byte> s) => Table(s);
    // our own static memory does not move either: no garbage collector
    [MethodImpl(MethodImplOptions.AggressiveInlining)]
    public static T* at<T>(ref T x) where T : unmanaged => (T*)Unsafe.AsPointer(ref x);
    public static T* Table<T>(System.ReadOnlySpan<T> s) where T : unmanaged => (T*)Unsafe.AsPointer(in s.GetPinnableReference());
}
