#if !WINDOWS
// Linux.cs - threads, memory, files, a plain X11 window, sound through ALSA. Enough to test on; Windows.cs is the real one.
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Threading;

#pragma warning disable CS0649              // structs that others fill in

static unsafe partial class Demo
{
    const string C = "libc", X = "libX11", XE = "libXext";
    [DllImport(C), Direct] static extern nint write(int fd, void* p, nint n);
    [DllImport(C), Direct] static extern nint read(int fd, void* p, nint n);
    [DllImport(C), Direct] static extern int open(byte* path, int flags, int mode);
    [DllImport(C), Direct] static extern int close(int fd);
    [DllImport(C), Direct] static extern void* mmap(void* at, nint n, int prot, int flags, int fd, nint offset);
    [DllImport(C), Direct] static extern int munmap(void* at, nint n);
    [DllImport(C), Direct] static extern nint lseek(int fd, nint offset, int from);
    [DllImport(C), Direct] static extern void* dlopen(byte* file, int how);
    [DllImport(C), Direct] static extern void* dlsym(void* lib, byte* name);
    [DllImport(C), Direct] static extern void _exit(int code);
    [DllImport(C), Direct] static extern int madvise(void* at, nint n, int advice);
    [DllImport(C), Direct] static extern int clock_gettime(int clock, long* t);
    [DllImport(C), Direct] static extern nint syscall(nint n, int* p, nint op, nint v, void* timeout, void* p2, nint v3);
    [DllImport(C), Direct] static extern int pthread_create(nint* id, void* attributes, delegate* unmanaged<void*, uint> fn, void* arg);
    [DllImport(C), Direct] static extern int sched_getaffinity(int pid, nint size, void* set);
    [DllImport(C), Direct] static extern int usleep(uint us);
    [DllImport(C), Direct] static extern int setpriority(int kind, int who, int priority);
    [DllImport(C), Direct] static extern int shmget(int key, nint size, int flags);
    [DllImport(C), Direct] static extern void* shmat(int id, void* at, int flags);
    [DllImport(C), Direct] static extern int shmdt(void* at);
    [DllImport(C), Direct] static extern int shmctl(int id, int command, void* buffer);

    // ---- memory: two big stretches of addresses, real memory comes when it is touched ----------------------------
    static nint STRETCH => (nint)4 << 30;
    static byte* part0, part1;
    static nint used0, used1;
    static int part;

    public static void* mem(nint bytes)                                     // zeroed, 64-byte aligned, never freed
    {
        if (part0 == null)
        {
            part0 = (byte*)mmap(null, STRETCH * 2, 3, 0x4022, -1, 0);       // private, anonymous, no reserve
            part1 = part0 + STRETCH;
        }
        byte* p = part == 0 ? part0 + used0 : part1 + used1;
        bytes = (bytes + 63) & ~63;
        if (part == 0) used0 += bytes; else used1 += bytes;
        return p;
    }
    [MethodImpl(INLINE)] static void mem_part(int p)
    {
        part = p;
        if (p == 1 && used1 > 0) { madvise(part1, used1, 4); used1 = 0; }   // "don't need": reads as zeros again
    }

    // Large pieces that go back to the system. The length stands in front.
    public static void* take(nint bytes)
    {
#if TEST
        if (guard != 0) return take_guarded(bytes);
#endif
        byte* p = (byte*)mmap(null, bytes + 64, 3, 0x22, -1, 0);
        if ((nint)p == -1) return null;
        *(nint*)p = bytes + 64;
        return p + 64;
    }
    public static void give(void* p)
    {
#if TEST
        if (guard != 0) { give_guarded(p); return; }
#endif
        if (p != null) munmap((byte*)p - 64, *(nint*)((byte*)p - 64));
    }

    public static double now() { long* t = stackalloc long[2]; clock_gettime(1, t); return t[0] + t[1] * 1e-9; }

    // ---- threads -------------------------------------------------------------------------------------------------
    static void sys_thread(delegate* unmanaged<void*, uint> fn, void* arg) { nint id; pthread_create(&id, null, fn, arg); }
    static void sys_sleep_on(ref int p, int seen) { fixed (int* q = &p) syscall(202, q, 128, seen, null, null, 0); }
    static void sys_wake(ref int p) { fixed (int* q = &p) syscall(202, q, 129, 0x7fffffff, null, null, 0); }
    static void fast_floats() { }                                           // no way to reach that switch from C# here
    static int cores()
    {
        byte* set = stackalloc byte[128];
        int n = 0, got = sched_getaffinity(0, 128, set) >= 0 ? 128 : 0;
        for (int i = 0; i < got * 8; i++) n += set[i / 8] >> i % 8 & 1;
        return n > 0 ? n : 1;
    }

    // ---- files ---------------------------------------------------------------------------------------------------
    static void say(byte* s) { nint n = 0; while (s[n] != 0) n++; write(1, s, n); }
    static int file_save(byte* path, void* data, nint bytes)
    {
        int f = open(path, 0x241, 0x1a4);                                   // write, create, empty it; rw-r--r--
        if (f < 0) { say(Text("Could not write the file.\n"u8)); return 1; }
        for (nint k; bytes > 0 && (k = write(f, data, bytes)) > 0;) { data = (byte*)data + k; bytes -= k; }
        close(f);
        return bytes == 0 ? 0 : 1;
    }

    static byte* file_load(byte* path, nint* bytes)                         // give() it back; some 0 follow the file; null = there is none
    {
        int f = open(path, 0, 0);
        nint size = f < 0 ? -1 : lseek(f, 0, 2), at = 0, n;
        byte* all = size < 0 ? null : (byte*)take(size + Decode.PAD);
        lseek(f, 0, 0);
        for (; all != null && at < size; at += n) if ((n = read(f, all + at, size - at)) <= 0) { give(all); all = null; }
        close(f);
        *bytes = size;
        return all;
    }

#if SONG
    [DllImport(C), Direct] static extern nint readlink(byte* path, byte* to, nint room);
    static byte* beside(byte* name)                                         // the path of a file in the folder of this program
    {
        byte* path = (byte*)mem(8192), p = path + readlink(Text("/proc/self/exe"u8), path, 4096);
        while (p > path && p[-1] != '/') p--;
        put(p, name);
        return path;
    }
#endif

    // ---- a song --------------------------------------------------------------------------------------------------
    static int card_rate() => 48000;                                        // what nearly every sound card under Linux runs at
    static int loading;
    [UnmanagedCallersOnly]
    static uint song_thread(void* path)
    {
        fast_floats();
        setpriority(0, 0, 5);                                               // this thread alone: the picture goes first
        if (!song_load((byte*)path)) say(no_song);
        Volatile.Write(ref loading, 0);
        return 0;
    }

    // ---- sound ---------------------------------------------------------------------------------------------------
    // ALSA, looked for only when it is needed: without it the show runs silently.
    static void** alsa;                                                     // its functions, in the order of the names below; room for them comes from run()
    [UnmanagedCallersOnly] static void quiet(byte* file, int line, byte* where, int no, byte* text) { }      // no card is no error

    static void* sound_open()
    {
        void* card = null;
        if (want_mute != 0) return null;
        if (alsa[0] == null)
        {
            void* lib = dlopen(Text("libasound.so.2"u8), 2);
            if (lib == null) { want_mute = 1; return null; }
            byte* name = Text("snd_pcm_open\0snd_pcm_close\0snd_pcm_drop\0snd_pcm_prepare\0snd_pcm_set_params\0snd_pcm_delay\0snd_pcm_recover\0snd_pcm_writei\0snd_lib_error_set_handler\0"u8);
            for (int i = 0; i < 9; i++) { alsa[i] = dlsym(lib, name); while (*name++ != 0) ; }
            ((delegate* unmanaged<delegate* unmanaged<byte*, int, byte*, int, byte*, void>, int>)alsa[8])(&quiet);
        }
        if (((delegate* unmanaged<void**, byte*, int, int, int>)alsa[0])(&card, Text("default"u8), 0, 0) < 0) return null;
        // 14 = 32-bit float, 3 = left right left right; a quarter of a second ahead
        if (((delegate* unmanaged<void*, int, int, uint, uint, int, uint, int>)alsa[4])(card, 14, 3, 2, (uint)song_rate, 1, 250000) >= 0) return card;
        ((delegate* unmanaged<void*, int>)alsa[1])(card);
        return null;
    }

    [UnmanagedCallersOnly]
    static uint sound(void* _)
    {
        float* block = stackalloc float[480 * 2];
        while (Volatile.Read(ref quit) == 0)
        {
            void* card = sound_open();
            int seen = Volatile.Read(ref sound_order) - 1;
            long at = 0, late;
            double until = now() + 2;
            while (Volatile.Read(ref quit) == 0)
            {
                if (seen != Volatile.Read(ref sound_order))
                {
                    seen = Volatile.Read(ref sound_order);
                    double t = clock_at(now());
                    at = (long)(t * song_rate);
                    if (card != null) { ((delegate* unmanaged<void*, int>)alsa[2])(card); ((delegate* unmanaged<void*, int>)alsa[3])(card); }
                    if (seen != Volatile.Read(ref sound_order)) continue;       // a key meanwhile
                    clock_set(t, paused ^ 1);
                }
                if (card == null && now() > until) break;                   // no sound card: look again every two seconds
                if (card == null || Volatile.Read(ref paused) != 0) { usleep(10000); continue; }
                music_render(block, at, 480);
                nint n = ((delegate* unmanaged<void*, float*, nint, nint>)alsa[7])(card, block, 480);          // waits until there is room
                if (n < 0) { if (((delegate* unmanaged<void*, int, int, int>)alsa[6])(card, (int)n, 1) < 0) break; continue; }
                at += n;
                if (((delegate* unmanaged<void*, long*, int>)alsa[5])(card, &late) >= 0) clock_heard((double)(at - late) / song_rate, now());
            }
            if (card != null) { ((delegate* unmanaged<void*, int>)alsa[2])(card); ((delegate* unmanaged<void*, int>)alsa[1])(card); }
        }
        return 0;
    }

    // ---- window --------------------------------------------------------------------------------------------------
    [DllImport(X), Direct] static extern nint XOpenDisplay(byte* name);
    [DllImport(X), Direct] static extern byte* XDisplayString(nint d);
    [DllImport(X), Direct] static extern nint XDefaultRootWindow(nint d);
    [DllImport(X), Direct] static extern int XDefaultScreen(nint d);
    [DllImport(X), Direct] static extern int XDisplayWidth(nint d, int s);
    [DllImport(X), Direct] static extern int XDisplayHeight(nint d, int s);
    [DllImport(X), Direct] static extern nint XDefaultVisual(nint d, int s);
    [DllImport(X), Direct] static extern int XDefaultDepth(nint d, int s);
    [DllImport(X), Direct] static extern nint XDefaultGC(nint d, int s);
    [DllImport(X), Direct] static extern nint XCreateSimpleWindow(nint d, nint parent, int x, int y, int w, int h, int border, nint line, nint ground);
    [DllImport(X), Direct] static extern int XSelectInput(nint d, nint w, nint mask);
    [DllImport(X), Direct] static extern int XMapRaised(nint d, nint w);
    [DllImport(X), Direct] static extern int XMoveResizeWindow(nint d, nint w, int x, int y, int width, int height);
    [DllImport(X), Direct] static extern int XStoreName(nint d, nint w, byte* name);
    [DllImport(X), Direct] static extern nint XInternAtom(nint d, byte* name, int only);
    [DllImport(X), Direct] static extern int XSetWMProtocols(nint d, nint w, nint* atoms, int n);
    [DllImport(X), Direct] static extern int XChangeProperty(nint d, nint w, nint property, nint type, int format, int mode, void* data, int n);
    [DllImport(X), Direct] static extern int XSendEvent(nint d, nint w, int further, nint mask, void* e);
    [DllImport(X), Direct] static extern int XPending(nint d);
    [DllImport(X), Direct] static extern int XNextEvent(nint d, void* e);
    [DllImport(X), Direct] static extern nint XLookupKeysym(void* e, int index);
    [DllImport(X), Direct] static extern int XSync(nint d, int discard);
    [DllImport(X), Direct] static extern XImage* XCreateImage(nint d, nint visual, int depth, int format, int offset, void* data, int w, int h, int pad, int line);
    [DllImport(X), Direct] static extern int XPutImage(nint d, nint w, nint gc, XImage* i, int sx, int sy, int x, int y, int dx, int dy);
    [DllImport(XE), Direct] static extern int XShmQueryExtension(nint d);
    [DllImport(XE), Direct] static extern XImage* XShmCreateImage(nint d, nint visual, int depth, int format, void* data, Shm* info, int w, int h);
    [DllImport(XE), Direct] static extern int XShmAttach(nint d, Shm* info);
    [DllImport(XE), Direct] static extern int XShmDetach(nint d, Shm* info);
    [DllImport(XE), Direct] static extern int XShmPutImage(nint d, nint w, nint gc, XImage* i, int sx, int sy, int x, int y, int dx, int dy, int events);

    struct XImage { public int width, height, xoffset, format; public void* data; public int order, unit, bit, pad, depth, bytes_per_line; }
    struct Shm { public nint seg; public int id; public void* at; public int read_only; }

    static nint x_display, x_window;
    static int x_screen;
    static bool x_shared;                                                   // shared memory: only with a screen on this machine
    static XImage* x_image;
    static Shm* x_shm;

    static nint atom(System.ReadOnlySpan<byte> name) => XInternAtom(x_display, Text(name), 0);

    static void x_size(int w, int h)
    {
        nint visual = XDefaultVisual(x_display, x_screen);
        int depth = XDefaultDepth(x_display, x_screen);
        if (x_image != null && x_shared) { XShmDetach(x_display, x_shm); XSync(x_display, 0); shmdt(x_shm->at); }
        else if (x_image != null) give(x_image->data);
        if (x_shared)
        {
            x_image = XShmCreateImage(x_display, visual, depth, 2, null, x_shm, w, h);
            x_shm->id = shmget(0, x_image->bytes_per_line * (nint)h, 0x380);
            x_image->data = x_shm->at = shmat(x_shm->id, null, 0);
            XShmAttach(x_display, x_shm);
            XSync(x_display, 0);
            shmctl(x_shm->id, 0, null);                                     // goes away with the last user
        }
        else x_image = XCreateImage(x_display, visual, depth, 2, 0, take((nint)w * h * 4), w, h, 32, 0);
        show_size(w, h);
    }

    static void x_full(int on)
    {
        nint* e = stackalloc nint[24];                                      // XEvent, 192 bytes; here a message for the window manager
        for (int i = 0; i < 24; i++) e[i] = 0;
        *(int*)e = 33; e[4] = x_window; e[5] = atom("_NET_WM_STATE"u8); *(int*)(e + 6) = 32;
        e[7] = on; e[8] = atom("_NET_WM_STATE_FULLSCREEN"u8);
        XSendEvent(x_display, XDefaultRootWindow(x_display), 0, 3 << 19, e);
        int sw = XDisplayWidth(x_display, x_screen), sh = XDisplayHeight(x_display, x_screen), h = sh * 4 / 5;      // the window: 9 to 16, like a phone
        if (on != 0) XMoveResizeWindow(x_display, x_window, 0, 0, sw, sh);
        else XMoveResizeWindow(x_display, x_window, (sw - h * 9 / 16) / 2, sh / 10, h * 9 / 16, h);
    }

    static int run()
    {
        x_display = XOpenDisplay(null);
        if (x_display == 0) { say(Text("No window here (it needs X11). --shot, --bench and --wav work without one.\n"u8)); return 1; }
        x_screen = XDefaultScreen(x_display);
        x_shared = *XDisplayString(x_display) == ':' && XShmQueryExtension(x_display) != 0;
        x_shm = (Shm*)mem(sizeof(Shm));
        alsa = (void**)mem(9 * 8);                                          // not in the sound thread: while x_size() works, mem() gives room that does not last
        int w = XDisplayWidth(x_display, x_screen), h = XDisplayHeight(x_display, x_screen), full = want_window ^ 1, have_w = 0, have_h = 0;
        bool dirty = true;
        x_window = XCreateSimpleWindow(x_display, XDefaultRootWindow(x_display), 0, 0, w, h, 0, 0, 0);
        XSelectInput(x_display, x_window, 1 | 1 << 15 | 1 << 17);           // keys, uncovered, change of size
        nint gone = atom("WM_DELETE_WINDOW"u8), whole = atom("_NET_WM_STATE_FULLSCREEN"u8);
        XSetWMProtocols(x_display, x_window, &gone, 1);
        if (full != 0) XChangeProperty(x_display, x_window, atom("_NET_WM_STATE"u8), 4, 32, 0, &whole, 1);
        XStoreName(x_display, x_window, Text("artscii   (W full screen   F picture rate   space pause   < > scenes   Esc end)"u8));
        XMapRaised(x_display, x_window);
        x_full(full);
        show_init();
        if (own_song != null)
        {
            loading = 1;
            sys_thread(&song_thread, own_song);
            while (Volatile.Read(ref loading) != 0 && Song.own == null) usleep(5000);       // begin with it
        }
        sys_thread(&sound, null);
        int* e = stackalloc int[48];                                        // XEvent, 192 bytes
        double next = now();
        const double period = 1 / 60.0;                                     // X11 does not tell the rate of the screen
        while (quit == 0)
        {
            while (XPending(x_display) > 0)
            {
                XNextEvent(x_display, e);
                dirty = true;
                if (e[0] == 22) { w = e[14]; h = e[15]; }
                if (e[0] == 33 && *(nint*)(e + 14) == gone) quit = 1;
                if (e[0] != 2) continue;
                nint key = XLookupKeysym(e, 0);
                if (key == 0xff1b) quit = 1;
                if (key == 'w') x_full(full ^= 1);
                if (key == 'f' || key == ' ') show_key(key == 'f' ? 'F' : ' ');
                if (key == 0xff51 || key == 0xff53) show_key(key == 0xff51 ? '<' : '>');
            }
            if (paused != 0 && !dirty) { usleep(20000); next = now(); continue; }
            dirty = false;
            if (w != have_w || h != have_h) x_size(have_w = w, have_h = h);
            double t = now();
            if (t < next) { usleep((uint)((next - t) * 1e6)); t = now(); }
            next = t - next > .1 ? t : next + period;
            show_draw(clock_at(show_pace(t, period)), (uint*)x_image->data, x_image->bytes_per_line / 4);
            nint gc = XDefaultGC(x_display, x_screen);
            if (x_shared) XShmPutImage(x_display, x_window, gc, x_image, 0, 0, 0, 0, w, h, 0);
            else XPutImage(x_display, x_window, gc, x_image, 0, 0, 0, 0, w, h);
            XSync(x_display, 0);
        }
        return 0;
    }

    static int Main()
    {
        byte* text = (byte*)mem(65536);
        byte** argv = (byte**)mem(1024 * 8);
        int f = open(Text("/proc/self/cmdline"u8), 0, 0), argc = 0;
        nint n = read(f, text, 65535);
        close(f);
        for (nint i = 0; i < n && argc < 1000; i++) if (i == 0 || text[i - 1] == 0) argv[argc++] = text + i;
        int end = app_main(argc, argv);
        if (end < 0) { end = run(); usleep(50000); }                        // let the sound card fall silent
        _exit(end);                                                         // the threads end with the program
        return 0;
    }
}
#endif
