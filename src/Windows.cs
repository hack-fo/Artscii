#if WINDOWS
// Windows.cs - Windows 10 and 11: window, picture on the screen, threads, sound. Follows platform_win.c of the C version.
//
// Three threads besides the workers of Pool.cs: one owns the window (it must answer Windows at any time, also while
// somebody drags the window), one draws, one feeds the sound card. They talk through a few plain numbers. A fourth one
// comes for a moment when there is a song to read.
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Threading;

#pragma warning disable CS0649                                              // structs that Windows fills in

static unsafe partial class Demo
{
    const string K = "kernel32", U = "user32", G = "gdi32", O = "ole32", SY = "api-ms-win-core-synch-l1-2-0";
    static nint window;
    static int sizing, dirty, full, new_screen;

    // ---- memory, time, threads -----------------------------------------------------------------------------------
    [DllImport(K), Direct] static extern void* VirtualAlloc(void* at, nint bytes, uint kind, uint protect);
    [DllImport(K), Direct] static extern int VirtualFree(void* at, nint bytes, uint kind);
    [DllImport(K), Direct] static extern int QueryPerformanceCounter(long* t);
    [DllImport(K), Direct] static extern int QueryPerformanceFrequency(long* f);
    [DllImport(K), Direct] static extern nint CreateThread(void* security, nint stack, delegate* unmanaged<void*, uint> fn, void* arg, uint flags, uint* id);
    [DllImport(K), Direct] static extern nint GetCurrentThread();
    [DllImport(K), Direct] static extern uint GetCurrentThreadId();
    [DllImport(K), Direct] static extern int SetThreadPriority(nint thread, int priority);
    [DllImport(K), Direct] static extern int CloseHandle(nint h);
    [DllImport(K), Direct] static extern uint WaitForSingleObject(nint h, uint ms);
    [DllImport(K), Direct] static extern void GetSystemInfo(int* info);
    [DllImport(K), Direct] static extern int IsProcessorFeaturePresent(uint feature);
    [DllImport(K), Direct] static extern long GetEnabledXStateFeatures();
    [DllImport(K), Direct] static extern void RtlCaptureContext(void* registers);
    [DllImport(K), Direct] static extern void RtlRestoreContext(void* registers, void* exception);
    [DllImport(K), Direct] static extern void Sleep(uint ms);
    [DllImport(K), Direct] static extern void ExitProcess(uint code);
    [DllImport(K), Direct] static extern uint SetThreadExecutionState(uint flags);
    [DllImport(SY), Direct] static extern int WaitOnAddress(int* p, int* seen, nint size, uint ms);
    [DllImport(SY), Direct] static extern void WakeByAddressAll(int* p);

    // Two pieces of address space, far larger than needed; Windows only gives memory for what is really taken.
    // Part 1 belongs to the drawing thread while it sets up the engine for a new size; whoever else asks gets part 0.
    static nint ROOM => (nint)4 << 30;
    static byte* part0, part1;
    static long used0, used1;
    static uint sets_up;                                                    // the thread that gets part 1

    public static void* mem(nint bytes)                                     // zeroed, 64-byte aligned, never freed
    {
        if (part0 == null) { part0 = (byte*)VirtualAlloc(null, ROOM * 2, 0x2000, 4); part1 = part0 + ROOM; }
        bool one = GetCurrentThreadId() == sets_up;
        bytes = (bytes + 63) & ~63;
        nint at = (nint)(one ? Interlocked.Add(ref used1, bytes) : Interlocked.Add(ref used0, bytes)) - bytes;
        byte* p = (one ? part1 : part0) + at;
        if (at + bytes > ROOM || VirtualAlloc(p, bytes, 0x1000, 4) == null) { say(Text("Not enough memory."u8)); ExitProcess(1); }
        return p;
    }
    [MethodImpl(INLINE)] static void mem_part(int p)
    {
        sets_up = p != 0 ? GetCurrentThreadId() : 0;
        if (p != 0 && used1 != 0) { VirtualFree(part1, (nint)used1, 0x4000); used1 = 0; }
    }
    // Large pieces that go back to the system.
    [MethodImpl(ONCE)] public static void* take(nint bytes) => VirtualAlloc(null, bytes, 0x3000, 4);
    [MethodImpl(ONCE)] public static void give(void* p) { if (p != null) VirtualFree(p, 0, 0x8000); }

    static double tick;
    public static double now()
    {
        long t;
        if (tick == 0) { QueryPerformanceFrequency(&t); tick = 1.0 / t; }
        QueryPerformanceCounter(&t);
        return t * tick;
    }
    static int cores() { Pad room; int* s = (int*)&room; GetSystemInfo(s); return s[8]; }

    [MethodImpl(ONCE)] static void sys_thread(delegate* unmanaged<void*, uint> fn, void* arg) => CloseHandle(CreateThread(null, 0, fn, arg, 0, null));
    [MethodImpl(ONCE)] static void sys_sleep_on(ref int p, int seen) { fixed (int* q = &p) WaitOnAddress(q, &seen, 4, 0xffffffff); }
    static void sys_wake(ref int p) { fixed (int* q = &p) WakeByAddressAll(q); }

    // This thread: numbers near zero count as zero, they are slow otherwise. C# has no word for that switch. But Windows can
    // write down all registers of a thread and set them again, and the switch is one of them. Setting them also brings the
    // thread back to where they were written down, so the way through here goes twice past the first call.
    [MethodImpl(ONCE)]
    static void fast_floats()
    {
        Path room; byte* registers = (byte*)((nint)(&room) + 15 & ~15);     // 1232 bytes
        int passes = 0;
        RtlCaptureContext(registers);
        if (Interlocked.Add(ref passes, 1) > 1) return;
        *(uint*)(registers + 0x34) |= 0x8040;                               // MXCSR: results near zero, and inputs near zero
        *(uint*)(registers + 0x118) |= 0x8040;                              // it stands there twice
        RtlRestoreContext(registers, null);
    }

    // ---- text and files ------------------------------------------------------------------------------------------
    [DllImport(K), Direct] static extern nint GetStdHandle(int which);
    [DllImport(K), Direct] static extern int AttachConsole(int process);
    [DllImport(K), Direct] static extern nint CreateFileW(char* path, uint access, uint share, void* security, uint how, uint flags, nint template);
    [DllImport(K), Direct] static extern int GetFileSizeEx(nint f, long* bytes);
    [DllImport(K), Direct] static extern int ReadFile(nint f, void* data, uint bytes, uint* done, void* overlapped);
    [DllImport(K), Direct] static extern int WriteFile(nint f, void* data, uint bytes, uint* done, void* overlapped);
    [DllImport(K), Direct] static extern char* GetCommandLineW();
    [DllImport(K), Direct] static extern int MultiByteToWideChar(uint page, uint flags, byte* s, int n, char* to, int room);
    [DllImport(K), Direct] static extern int WideCharToMultiByte(uint page, uint flags, char* s, int n, byte* to, int room, byte* unknown, int* used);
    [DllImport(U), Direct] static extern int MessageBoxA(nint owner, byte* text, byte* title, uint kind);

    static void say(byte* s)
    {
        uint n = 0;
        while (s[n] != 0) n++;
        nint f = GetStdHandle(-11);                                         // sent to a file or another program
        if (f == 0 && AttachConsole(-1) != 0)                               // typed into a console window
        {
            Pad room; char* con = (char*)&room;
            MultiByteToWideChar(65001, 0, Text("CONOUT$"u8), -1, con, 8);
            f = CreateFileW(con, 0xC0000000, 3, null, 3, 0, 0);
        }
        if (f == 0 || f == -1 || WriteFile(f, s, n, &n, null) == 0) MessageBoxA(window, s, Text("artscii"u8), 0);   // started with a double click
    }

    const int PATH = 2048;                                                  // letters of a path at most
    struct Path { public fixed char at[PATH]; }
    [MethodImpl(INLINE)] static nint file_open(byte* path, uint access, uint share, uint how)
    {
        Path room; char* wide = (char*)&room;
        return MultiByteToWideChar(65001, 0, path, -1, wide, PATH) != 0 ? CreateFileW(wide, access, share, null, how, 0, 0) : -1;
    }
    static int file_save(byte* path, void* data, nint bytes)
    {
        uint n = 0;
        nint f = file_open(path, 0x40000000, 0, 2);
        bool ok = f != -1 && WriteFile(f, data, (uint)bytes, &n, null) != 0 && n == (uint)bytes;
        CloseHandle(f);
        if (!ok) say(Text("Could not write the file.\n"u8));
        return ok ? 0 : 1;
    }
    static byte* file_load(byte* path, nint* bytes)                         // give() it back; some 0 follow the file; null = there is none
    {
        long size = 0;
        uint n = 0;
        byte* all = null;
        nint f = file_open(path, 0x80000000, 1, 3);
        if (f == -1) return null;
        if (GetFileSizeEx(f, &size) != 0 && size < 0x7fffff00) all = (byte*)take((nint)size + Decode.PAD);
        if (all != null && (ReadFile(f, all, (uint)size, &n, null) == 0 || n != size)) { give(all); all = null; }
        CloseHandle(f);
        *bytes = (nint)size;
        return all;
    }

#if SONG
    [DllImport(K), Direct] static extern uint GetModuleFileNameW(nint module, char* path, uint room);
    static byte* beside(byte* name)                                         // the path of a file in the folder of this program
    {
        Path room; char* wide = (char*)&room;
        byte* path = (byte*)mem(5 * PATH), end = path;
        GetModuleFileNameW(0, wide, PATH);
        WideCharToMultiByte(65001, 0, wide, -1, path, 3 * PATH, null, null);
        for (byte* p = path; *p != 0; p++) if (*p == '\\') end = p + 1;
        put(end, name);
        return path;
    }
#endif

    // ---- a song while the show goes on ---------------------------------------------------------------------------
    // The show goes on with the music it has until the first minute of the new song is ready.
    static int loading;
    [UnmanagedCallersOnly]
    static uint song_thread(void* path)
    {
        fast_floats();
        SetThreadPriority(GetCurrentThread(), -1);                          // the picture goes first
        bool ok = song_load((byte*)path);
        if (ok) { Sleep(500); give(song_before); }                          // the sound thread may just have been reading it
        Volatile.Write(ref loading, 0);                                     // before the message: the show does not wait for somebody to read it
        if (!ok) MessageBoxA(window, no_song, Text("artscii"u8), 0x40);
        return 0;
    }
    [MethodImpl(ONCE)] static void load_soon(byte* path) { if (Interlocked.Exchange(ref loading, 1) == 0) sys_thread(&song_thread, path); }

    // ---- COM: an object is a pointer to a table of functions, a method is its number in that table ----------------
    static void** table(void* o) => *(void***)o;
    [MethodImpl(ONCE)] static void drop(ref void* o) { if (o != null) call(o, 2); o = null; }
    [MethodImpl(ONCE)] static bool ask(void* o, int method, int kind, out void* p)             // methods like QueryInterface(iid, &p)
    {
        void* q = null;
        int r = call(o, method, Text(iids) + kind * 16, &q);
        p = q;
        return r >= 0;
    }
    // Always with three arguments: a function that wants fewer does not look at the others. One copy, called: 98 bytes packed less.
    [MethodImpl(ONCE)]
    static int call(void* o, int method, void* a = null, void* b = null, void* c = null) => ((delegate* unmanaged[SuppressGCTransition]<void*, void*, void*, void*, int>)table(o)[method])(o, a, b, c);

    const int MMDeviceEnumerator = 0, IMMDeviceEnumerator = 1, IAudioClient = 2, IAudioRenderClient = 3, IAudioClock = 4, IAudioStreamVolume = 5,
        IDXGIDevice = 6, IDXGIFactory2 = 7, IDXGISwapChain2 = 8, ID3D11Texture2D = 9;
    static System.ReadOnlySpan<byte> iids => [
        0x95, 0x03, 0xde, 0xbc, 0x2f, 0xe5, 0x7c, 0x46, 0x8e, 0x3d, 0xc4, 0x57, 0x92, 0x91, 0x69, 0x2e,
        0xd2, 0x64, 0x56, 0xa9, 0x14, 0x96, 0x35, 0x4f, 0xa7, 0x46, 0xde, 0x8d, 0xb6, 0x36, 0x17, 0xe6,
        0x4c, 0xad, 0xb9, 0x1c, 0xfa, 0xdb, 0x32, 0x4c, 0xb1, 0x78, 0xc2, 0xf5, 0x68, 0xa7, 0x03, 0xb2,
        0xfc, 0xac, 0x94, 0xf2, 0x46, 0x31, 0x83, 0x44, 0xa7, 0xbf, 0xad, 0xdc, 0xa7, 0xc2, 0x60, 0xe2,
        0x4f, 0x31, 0x63, 0xcd, 0xba, 0x3f, 0x1b, 0x4a, 0x81, 0x2c, 0xef, 0x96, 0x35, 0x87, 0x28, 0xe7,
        0x87, 0x48, 0x01, 0x93, 0x2d, 0x24, 0x68, 0x40, 0x8a, 0x15, 0xcf, 0x5e, 0x93, 0xb9, 0x0f, 0xe3,
        0xfa, 0x77, 0xec, 0x54, 0x77, 0x13, 0xe6, 0x44, 0x8c, 0x32, 0x88, 0xfd, 0x5f, 0x44, 0xc8, 0x4c,
        0x1c, 0x3a, 0xc8, 0x50, 0x72, 0xe0, 0x48, 0x4c, 0x87, 0xb0, 0x36, 0x30, 0xfa, 0x36, 0xa6, 0xd0,
        0xc4, 0x2a, 0xbe, 0xa8, 0x9f, 0x19, 0x46, 0x49, 0xb3, 0x31, 0x79, 0x59, 0x9f, 0xb9, 0x8d, 0xe7,
        0xf2, 0xaa, 0x15, 0x6f, 0x08, 0xd2, 0x89, 0x4e, 0x9a, 0xb4, 0x48, 0x95, 0x35, 0xd3, 0x4f, 0x9c];

    // ---- sound ---------------------------------------------------------------------------------------------------
    // WASAPI, shared with all other programs. The buffer of the sound card itself holds half a second, so there is no
    // need for one of our own, and a hiccup of the machine is not heard. Windows converts to the rate of the card.
    [DllImport(O), Direct] static extern int CoInitializeEx(void* zero, uint how);
    [DllImport(O), Direct] static extern int CoCreateInstance(byte* kind, void* outer, uint where, byte* iid, void** o);
    [DllImport(O), Direct] static extern void CoTaskMemFree(void* p);
    static void* devices, card, writer, heard, volume;
    static char* card_id;
    static uint card_frames;
    static int silent;                                                      // after `quit`: the sound has faded out

    struct WaveFormat { public ushort kind, channels; public int rate, bytes; public ushort block, bits, extra; }

    static void* cards() { void* o = null; CoCreateInstance(Text(iids), null, 23, Text(iids) + 16, &o); return o; }
    [MethodImpl(ONCE)]
    static void* usual_card(void* all)
    {
        void* d = null;
        if (all != null) ((delegate* unmanaged[SuppressGCTransition]<void*, int, int, void**, int>)table(all)[4])(all, 0, 1, &d);        // GetDefaultAudioEndpoint
        return d;
    }
    static void* client(void* d)
    {
        void* c = null;
        if (d != null) ((delegate* unmanaged[SuppressGCTransition]<void*, byte*, uint, void*, void**, int>)table(d)[3])(d, Text(iids) + IAudioClient * 16, 23, null, &c);     // Activate
        return c;
    }

    static int card_rate()                                                  // at which rate does it run? With objects of its own: the sound may be playing. 0 = not known
    {
        int rate = 0;
        CoInitializeEx(null, 0);
        void* all = cards(), d = usual_card(all), c = client(d);
        WaveFormat* mix = null;
        if (c != null && call(c, 8, &mix) >= 0) { rate = mix->rate; CoTaskMemFree(mix); }                      // GetMixFormat
        drop(ref c); drop(ref d); drop(ref all);
        return rate;
    }

    static void sound_close() { drop(ref writer); drop(ref heard); drop(ref volume); drop(ref card); CoTaskMemFree(card_id); card_id = null; }

    static bool sound_open()
    {
        if (want_mute != 0) return false;
        if (devices == null) devices = cards();
        void* d = usual_card(devices);
        if (d == null) return false;
        char* id = null;
        call(d, 5, &id);                                                    // GetId
        card_id = id;
        card = client(d);
        drop(ref d);
        WaveFormat f;
        f.kind = 3; f.channels = 2; f.rate = song_rate; f.bytes = song_rate * 8; f.block = 8; f.bits = 32; f.extra = 0;     // floats
        uint n;
        // shared; convert the rate, and well; half a second
        if (card != null && ((delegate* unmanaged[SuppressGCTransition]<void*, uint, uint, long, long, WaveFormat*, void*, int>)table(card)[3])(card, 0, 0x88000000, 5000000, 0, &f, null) >= 0
            && call(card, 4, &n) >= 0 && ask(card, 14, IAudioRenderClient, out writer) && ask(card, 14, IAudioClock, out heard) && ask(card, 14, IAudioStreamVolume, out volume))
        {
            card_frames = n;
            return true;
        }
        sound_close();
        return false;
    }

    static void loud(float from, float to, int steps)                       // no clicks, and a soft end
    {
        double two; float* both = (float*)&two;
        for (int i = 1; i <= steps; i++)
        {
            both[0] = both[1] = from + (to - from) * i / steps;
            call(volume, 6, (void*)2, both);
            Sleep(15);
        }
    }

    // Plays until something is wrong with the card: it was pulled out, another one became the usual one, the song has another rate.
    [MethodImpl(INLINE)]
    static void play()
    {
        int seen = Volatile.Read(ref sound_order) - 1, rate = Volatile.Read(ref song_rate);
        bool playing = false;
        long first = 0, written = 0;
        double look = now() + 1;
        ulong unit = 1, at, when;
        call(heard, 3, &unit);
        while (Volatile.Read(ref quit) == 0 && rate == Volatile.Read(ref song_rate))
        {
            if (seen != Volatile.Read(ref sound_order))
            {
                if (playing) loud(1, 0, 4);
                call(card, 11);                                             // Stop
                call(card, 12);                                             // Reset: its clock is at 0 again
                seen = Volatile.Read(ref sound_order);
                double t = clock_at(now());
                first = (long)(t * rate);
                written = 0;
                playing = false;
                if (Volatile.Read(ref paused) != 0) { clock_set(t, 0); continue; }
            }
            if (Volatile.Read(ref paused) != 0) { Sleep(10); continue; }
            uint waiting;
            if (call(card, 6, &waiting) < 0) return;                        // GetCurrentPadding
            // before the start all that fits: loud() takes a moment, and the card must not run dry meanwhile
            for (int i = 0; (i < 10 || !playing) && card_frames - waiting >= 480; i++, waiting += 480, written += 480)
            {
                float* p;
                if (call(writer, 3, (void*)480, &p) < 0) return;
                music_render(p, first + written, 480);
                call(writer, 4, (void*)480);
            }
            if (!playing)
            {
                double t = clock_at(now());
                call(card, 10);                                             // Start
                if (seen != Volatile.Read(ref sound_order)) continue;       // a key meanwhile: what the card has is from the old place
                clock_set(t, 1);
                loud(0, 1, 4);
                playing = true;
            }
            if (call(heard, 4, &at, &when) >= 0 && at != 0) clock_heard((double)first / rate + (double)at / unit, when * 1e-7);
            if (now() > look)
            {
                char* id = null, a, b = card_id;
                void* d = usual_card(devices);
                if (d != null) call(d, 5, &id);
                drop(ref d);
                a = id;
                if (a != null) while (*a != 0 && *a == *b) { a++; b++; }
                bool other = a != null && *a != *b;
                CoTaskMemFree(id);
                if (other) return;
                look = now() + 1;
            }
            Sleep(10);
        }
        if (playing) loud(1, 0, quit != 0 ? 20 : 4);
    }

    [UnmanagedCallersOnly]
    static uint sound(void* _)
    {
        CoInitializeEx(null, 0);
        fast_floats();
        SetThreadPriority(GetCurrentThread(), 2);
        while (Volatile.Read(ref quit) == 0)
        {
            if (sound_open()) { play(); sound_close(); continue; }
            // no sound card: the clock runs without one; look again every two seconds
            for (int i = 0, seen = sound_order - 1; i < 200 && Volatile.Read(ref quit) == 0; i++)
            {
                if (seen != Volatile.Read(ref sound_order)) { seen = sound_order; clock_set(clock_at(now()), paused ^ 1); }
                Sleep(10);
            }
        }
        Volatile.Write(ref silent, 1);
        return 0;
    }

    // ---- picture on the screen -----------------------------------------------------------------------------------
    // The processor writes straight into a texture that the driver hands out, the graphics card copies it into the next
    // picture of the swap chain, and the screen shows that at its next refresh. That is one copy, done by the card
    // itself, no tearing, and an even beat at 60, 120 or 144 Hz. In full screen Windows then shows our picture directly.
    // (SetDIBitsToDevice, the plain old way, copies twice with the processor and waits for the desktop instead of the
    // screen. It stays as the way out if there is no Direct3D at all, and for comparison with --gdi.)
    [DllImport("d3d11"), Direct] static extern int D3D11CreateDevice(void* adapter, int kind, nint software, uint flags, void* levels, uint n, uint sdk, void** device, void* level, void** context);
    [DllImport("dwmapi"), Direct] static extern int DwmFlush();
    [DllImport(G), Direct] static extern int SetDIBitsToDevice(nint dc, int x, int y, int w, int h, int sx, int sy, int first, int lines, void* dots, void* info, uint use);
    [DllImport(G), Direct] static extern int StretchDIBits(nint dc, int x, int y, int w, int h, int sx, int sy, int sw, int sh, void* dots, void* info, uint use, uint how);
    static void* device, context, chain, texture;
    static nint ready;
    static uint* plain;                                                     // the picture when Windows has to copy it
    const int AHEAD = 2, WAITABLE = 64;

    struct SwapChain { public int w, h, format, stereo, samples, quality, usage, buffers, scaling, effect, alpha, flags; }
    struct Texture { public int w, h, mips, slices, format, samples, quality, usage, bind, cpu, misc; }
    struct Mapped { public void* data; public int pitch, depth; }

    [MethodImpl(ONCE)] static void screen_close()
    {
        drop(ref texture);
        if (ready != 0) CloseHandle(ready);
        ready = 0;
        drop(ref chain); drop(ref context); drop(ref device);
    }

    static bool screen_open(int w, int h)
    {
        void* o = null, c = null;
        for (int kind = 1; kind <= 5 && o == null; kind += 4) D3D11CreateDevice(null, kind, 0, 0, null, 0, 7, &o, null, &c);     // the card, or Windows itself
        device = o; context = c;
        if (o == null) return false;
        SwapChain s = default;
        s.w = w; s.h = h; s.format = 87; s.samples = 1; s.usage = 0x20; s.buffers = AHEAD + 1; s.effect = 4; s.alpha = 3; s.flags = WAITABLE;
        if (ask(device, 0, IDXGIDevice, out void* d))
        {
            void* a = null;
            if (call(d, 7, &a) >= 0 && ask(a, 6, IDXGIFactory2, out void* f))
            {
                if (((delegate* unmanaged[SuppressGCTransition]<void*, void*, nint, SwapChain*, void*, void*, void**, int>)table(f)[15])(f, o, window, &s, null, null, &c) >= 0)
                {
                    chain = c;
                    call(f, 8, (void*)window, (void*)3);           // Alt+Enter is ours
                    if (ask(chain, 0, IDXGISwapChain2, out void* two))      // wine has no such thing
                    {
                        call(two, 31, (void*)AHEAD);            // one picture in reserve for a slow moment
                        ready = ((delegate* unmanaged[SuppressGCTransition]<void*, nint>)table(two)[33])(two);
                        drop(ref two);
                    }
                }
                drop(ref f);
            }
            drop(ref a); drop(ref d);
        }
        if (chain == null) screen_close();
        return chain != null;
    }

    static bool screen_size(int w, int h)
    {
        if (device == null) { sets_up = GetCurrentThreadId(); plain = (uint*)mem((nint)w * h * 4); sets_up = 0; return true; }
        drop(ref texture);
        if (((delegate* unmanaged[SuppressGCTransition]<void*, uint, int, int, int, uint, int>)table(chain)[13])(chain, 0, w, h, 0, WAITABLE) < 0) return false;
        Texture t = default;
        t.w = w; t.h = h; t.mips = t.slices = 1; t.format = 87; t.samples = 1; t.usage = 2; t.bind = 8; t.cpu = 0x10000;    // written anew every time
        void* o = null;
        int r = call(device, 5, &t, null, &o);
        texture = o;
        return r >= 0;
    }

    // Draws the picture for second t and hands it over; false = the graphics card is gone (new driver, laptop switched cards).
    static bool screen_show(double t, int w, int h, int every)
    {
        if (device == null)
        {
            Pad room = default; int* info = (int*)&room, r = info + 11;
            info[0] = 40; info[1] = w; info[2] = -h; info[3] = 1 | 32 << 16;
            show_draw(t, plain, w);
            nint dc = GetDC(window);
            GetClientRect(window, r);
            if (r[2] == w && r[3] == h) SetDIBitsToDevice(dc, 0, 0, w, h, 0, 0, 0, h, plain, info, 0);
            else StretchDIBits(dc, 0, 0, r[2], r[3], 0, 0, w, h, plain, info, 0, 0xCC0020);
            ReleaseDC(window, dc);
            while (every-- != 0) DwmFlush();
            return true;
        }
        Mapped m;
        if (((delegate* unmanaged[SuppressGCTransition]<void*, void*, uint, int, uint, Mapped*, int>)table(context)[14])(context, texture, 0, 4, 0, &m) < 0) return false;
        show_draw(t, (uint*)m.data, m.pitch / 4);
        call(context, 15, texture);
        void* next = null;
        if (call(chain, 9, null, Text(iids) + ID3D11Texture2D * 16, &next) < 0) return false;
        call(context, 47, next, texture);
        drop(ref next);
        int shown = call(chain, 8, (void*)every);
        if (shown == 0x087a0001) Sleep(20);                                 // nobody can see it
        return shown >= 0;
    }

    static double refresh()                                                 // seconds between two pictures of this screen
    {
        Pad room = default; int* m = (int*)&room, d = m + 18;
        m[0] = 72;                                                          // MONITORINFOEXA: the name of the screen at 40
        ((short*)d)[18] = 156;                                              // DEVMODEA: its own size, the picture rate at 120
        GetMonitorInfoA(MonitorFromWindow(window, 2), m);
        EnumDisplaySettingsA((byte*)(m + 10), -1, d);
        return 1.0 / (d[30] > 20 ? d[30] : 60);
    }

    [UnmanagedCallersOnly]
    static uint draw_thread(void* _)
    {
        int w = 0, h = 0, failed = want_gdi != 0 ? 9 : 0, hasty = 0;
        double period = 1 / 60.0, last = 0;
        nint screen = 0;
        Pad room; int* r = (int*)&room;
        fast_floats();
        show_init();
        while (Volatile.Read(ref loading) != 0 && Song.own == null && Volatile.Read(ref quit) == 0) Sleep(5);        // started with a song: begin with it
        sys_thread(&sound, null);
        while (Volatile.Read(ref silent) == 0)
        {
            nint s = MonitorFromWindow(window, 2);
            GetClientRect(window, r);
            if (IsIconic(window) != 0 || r[2] < 32 || r[3] < 32 || (Volatile.Read(ref paused) != 0 && dirty == 0)) { Sleep(20); continue; }
            dirty = 0;
            if (s != screen || new_screen != 0) { screen = s; new_screen = 0; period = refresh(); }
            if (device == null && failed < 5) { w = 0; if (!screen_open(r[2], r[3])) { failed++; continue; } }
            if ((r[2] != w || r[3] != h) && (Volatile.Read(ref sizing) == 0 || w == 0))     // while somebody pulls at the edge the old size is stretched
            {
                show_size(w = r[2], h = r[3]);
                if (!screen_size(w, h)) { screen_close(); failed++; w = 0; continue; }
            }
            if (ready != 0) WaitForSingleObject(ready, 200);                // until the screen can take another picture
            // A screen that is asleep never makes us wait. Only after many hasty pictures, though: one or two are normal
            // after a slow moment, and Sleep() may take 15 milliseconds.
            if (now() - last < period * .4) { if (hasty < 20) hasty++; } else if (hasty > 0) hasty--;
            if (hasty > 10) Sleep(8);
            last = now();
            int each = show_every(period);
            double t = clock_at(show_pace(last, period * each) + period * each * (device != null ? AHEAD : 1));
            if (screen_show(t, w, h, each)) { if (device != null) failed = 0; }
            else { screen_close(); failed++; w = 0; Sleep(300); }           // take everything new; after five times the plain way
        }
        screen_close();
        PostMessageA(window, WM_APP, 0, 0);
        return 0;
    }

    // ---- window --------------------------------------------------------------------------------------------------
    [DllImport(U), Direct] static extern nint GetDC(nint w);
    [DllImport(U), Direct] static extern int ReleaseDC(nint w, nint dc);
    [DllImport(U), Direct] static extern int GetClientRect(nint w, int* r);
    [DllImport(U), Direct] static extern int IsIconic(nint w);
    [DllImport(U), Direct] static extern nint MonitorFromWindow(nint w, uint how);
    [DllImport(U), Direct] static extern int GetMonitorInfoA(nint m, int* info);
    [DllImport(U), Direct] static extern int EnumDisplaySettingsA(byte* screen, int mode, int* d);
    [DllImport(U), Direct] static extern int PostMessageA(nint w, uint msg, nint a, nint b);
    [DllImport(U), Direct] static extern nint DefWindowProcA(nint w, uint msg, nint a, nint b);
    [DllImport(U), Direct] static extern int GetWindowPlacement(nint w, int* p);
    [DllImport(U), Direct] static extern int SetWindowPlacement(nint w, int* p);
    [DllImport(U), Direct] static extern nint SetWindowLongPtrA(nint w, int index, nint v);
    [DllImport(U), Direct] static extern int SetWindowPos(nint w, nint after, int x, int y, int cx, int cy, uint flags);
    [DllImport(U), Direct] static extern nint SetCursor(nint c);
    [DllImport(U), Direct] static extern nint LoadCursorA(nint module, nint name);
    [DllImport(U), Direct] static extern nint LoadIconA(nint module, nint name);
    [DllImport(K), Direct] static extern nint GetModuleHandleA(byte* name);
    [DllImport(U), Direct] static extern nint SetTimer(nint w, nint id, uint ms, void* fn);
    [DllImport(U), Direct] static extern int SetProcessDpiAwarenessContext(nint how);
    [DllImport(U), Direct] static extern ushort RegisterClassA(WindowClass* c);
    [DllImport(U), Direct] static extern int GetCursorPos(int* p);
    [DllImport(U), Direct] static extern nint CreateWindowExA(uint ex, byte* kind, byte* title, uint style, int x, int y, int w, int h, nint parent, nint menu, nint module, void* arg);
    [DllImport(U), Direct] static extern int ShowWindow(nint w, int how);
    [DllImport(U), Direct] static extern int SetForegroundWindow(nint w);
    [DllImport(U), Direct] static extern int GetMessageA(nint* m, nint w, uint from, uint to);
    [DllImport(U), Direct] static extern nint DispatchMessageA(nint* m);
    [DllImport(K), Direct] static extern void* GlobalLock(nint piece);
    [DllImport(K), Direct] static extern nint GlobalFree(nint piece);
    const int WM_CLOSE = 0x10, WM_APP = 0x8000;

    struct WindowClass { public uint style; public delegate* unmanaged<nint, uint, nint, nint, nint> proc; public int extra, extra2; public nint module, icon, cursor, brush; public byte* menu, name; }

    static int* before;                                                     // WINDOWPLACEMENT, 44 bytes: where the window was
    static void full_screen(int on)
    {
        Pad room; int* m = (int*)&room;
        m[0] = 40;                                                          // MONITORINFO: size, the whole screen
        GetMonitorInfoA(MonitorFromWindow(window, 2), m);
        bool have = before != null;
        if (on != 0 && full == 0 && have) GetWindowPlacement(window, before);
        full = on;
        SetWindowLongPtrA(window, -16, (nint)(on != 0 ? 0x90000000 : 0x10CF0000));                  // popup or overlapped, visible
        if (on != 0) SetWindowPos(window, 0, m[1], m[2], m[3] - m[1], m[4] - m[2], 0x20);
        else if (have) { SetWindowPlacement(window, before); SetWindowPos(window, 0, 0, 0, 0, 0, 0x27); }
        else                                                                // the first time: 9 to 16, like a phone
        {
            int h = (m[4] - m[2]) * 5 / 6, w = h * 9 / 16;
            SetWindowPos(window, 0, (m[1] + m[3] - w) / 2, (m[2] + m[4] - h) / 2, w, h, 0x20);
            before = (int*)mem(44);
            before[0] = 44;
        }
    }

    [UnmanagedCallersOnly]
    static nint on_message(nint w, uint msg, nint key, nint more)
    {
        dirty = 1;
        switch (msg)
        {
            case 0x100:                                                     // key down
                if ((more >> 30 & 1) != 0) return 0;                        // it is only being held
                if (key == 27) PostMessageA(w, WM_CLOSE, 0, 0);
                else if (key == 'W') full_screen(full ^ 1);
                else if (key == 'F' || key == ' ') show_key((int)key);
                else if (key == 0x25 || key == 0x27) show_key(key == 0x25 ? '<' : '>');
                return 0;
            case 0x104:                                                     // with Alt: Alt+Enter
                if (key == 13) { if ((more >> 30 & 1) == 0) full_screen(full ^ 1); return 0; }
                break;
            case 0x106: return 0;                                           // otherwise Alt+Enter beeps
            case 0x20:                                                      // which mouse pointer?
                if (full != 0 && (more & 0xffff) == 1) { SetCursor(0); return 1; }
                break;
            case 0x14: return 1;                                            // erase the background: not needed
            case 0x231: sizing = 1; break;                                  // somebody pulls at the window
            case 0x232: sizing = 0; break;
            case 0x7e: new_screen = 1; if (full != 0) full_screen(1); break;
            case 0x2e0:                                                     // moved to a screen with another scale
                if (full == 0) { int* r = (int*)more; SetWindowPos(w, 0, r[0], r[1], r[2] - r[0], r[3] - r[1], 0x14); }
                return 0;
            case 0x233:                                                     // a file was dropped on the window
                byte* files = (byte*)GlobalLock(key), path = (byte*)mem(5 * PATH);      // DROPFILES: five numbers, then the paths
                if (files == null) return 0;
                char* first = (char*)(files + *(uint*)files), wide = (char*)(path + 3 * PATH);
                if (((int*)files)[4] == 0) { MultiByteToWideChar(0, 0, (byte*)first, -1, wide, PATH); first = wide; }     // from a very old program
                if (WideCharToMultiByte(65001, 0, first, -1, path, 3 * PATH, null, null) != 0) load_soon(path);
                GlobalFree(key);
                return 0;
            case WM_CLOSE:                                                  // the drawing thread says when it is done
                Volatile.Write(ref quit, 1);
                SetTimer(w, 1, 2000, null);                                 // should it hang: end all the same
                return 0;
            case WM_APP: case 0x113: ExitProcess(0); break;
        }
        return DefWindowProcA(w, msg, key, more);
    }

    [MethodImpl(INLINE)] static void show_window()
    {
        Pad room; int* p = (int*)&room; nint* m = (nint*)&room + 1;
        dirty = new_screen = 1;
        SetProcessDpiAwarenessContext(-4);
        WindowClass c = default;
        c.proc = &on_message; c.icon = LoadIconA(GetModuleHandleA(null), 1); c.cursor = LoadCursorA(0, 32512); c.name = Text("artscii"u8);
        RegisterClassA(&c);
        GetCursorPos(p);                                                    // the screen with the mouse is the one people look at
        window = CreateWindowExA(0x10, c.name, Text("artscii   (W full screen   F picture rate   space pause   < > scenes   Esc end)"u8), 0x80000000, p[0], p[1], 1, 1, 0, 0, 0, null);         // 0x10: files may be dropped on it
        if (window == 0) ExitProcess(1);
        full_screen(want_window ^ 1);
        ShowWindow(window, 5);
        SetForegroundWindow(window);
        SetThreadExecutionState(0x80000002);                                // the screen stays on
        if (own_song != null) load_soon(own_song);
        sys_thread(&draw_thread, null);
        while (GetMessageA(m, 0, 0, 0) > 0) DispatchMessageA(m);
        ExitProcess(0);
    }

    // ---- start ---------------------------------------------------------------------------------------------------
    [MethodImpl(INLINE)] static bool good_processor()
    {
        if (IsProcessorFeaturePresent(40) != 0) return true;                // says it has AVX2
        // Windows 10 before 2020 does not know the question. If it knows "AVX" (39) but not this, the answer is no.
        return IsProcessorFeaturePresent(39) == 0 && (GetEnabledXStateFeatures() & 4) != 0;
    }

    static int Main()
    {
        if (!good_processor())
        {
            MessageBoxA(0, Text("This demo draws everything with the processor and needs one with AVX2 and FMA:\nIntel since 2013 (4th generation Core), AMD since 2017 (Ryzen).\n\nThe one in this computer does not have them."u8), Text("artscii"u8), 0x40);
            ExitProcess(1);
        }
        // the command line in pieces: at spaces, but not between quotation marks
        char* w = GetCommandLineW();
        byte* text = (byte*)mem(0x20000), p = text;
        byte** argv = (byte**)mem(1024 * 8);
        int argc = 0;
        WideCharToMultiByte(65001, 0, w, -1, text, 0x1ffff, null, null);
        while (argc < 1000)
        {
            while (*p == ' ' || *p == '\t') p++;
            if (*p == 0) break;
            byte* to = p;
            argv[argc++] = p;
            for (bool quoted = false; *p != 0 && (quoted || (*p != ' ' && *p != '\t')); p++)
                if (*p == '"') quoted = !quoted; else *to++ = *p;
            bool end = *p == 0;
            *to = 0;
            if (end) break;
            p++;
        }
        int code = app_main(argc, argv);
        if (code >= 0) ExitProcess((uint)code);
        show_window();
        return 0;
    }
}
#endif
