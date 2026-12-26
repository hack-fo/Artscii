#if !WINDOWS
// Linux.cs - threads, memory, files, and a plain X11 window without sound. Enough to test on; Windows.cs is the real one.
using System.Runtime.InteropServices;

#pragma warning disable CS0649              // structs that others fill in

static unsafe partial class Demo
{
    const string C = "libc", X = "libX11", XE = "libXext";
    [DllImport(C), Direct] static extern nint write(int fd, void* p, nint n);
    [DllImport(C), Direct] static extern nint read(int fd, void* p, nint n);
    [DllImport(C), Direct] static extern int open(byte* path, int flags, int mode);
    [DllImport(C), Direct] static extern int close(int fd);
    [DllImport(C), Direct] static extern void* mmap(void* at, nint n, int prot, int flags, int fd, nint offset);
    [DllImport(C), Direct] static extern int madvise(void* at, nint n, int advice);
    [DllImport(C), Direct] static extern int clock_gettime(int clock, long* t);
    [DllImport(C), Direct] static extern nint syscall(nint n, int* p, nint op, nint v, void* timeout, void* p2, nint v3);
    [DllImport(C), Direct] static extern int pthread_create(nint* id, void* attributes, delegate* unmanaged<void*, uint> fn, void* arg);
    [DllImport(C), Direct] static extern int sched_getaffinity(int pid, nint size, void* set);
    [DllImport(C), Direct] static extern int usleep(uint us);
    [DllImport(C), Direct] static extern int shmget(int key, nint size, int flags);
    [DllImport(C), Direct] static extern void* shmat(int id, void* at, int flags);
    [DllImport(C), Direct] static extern int shmdt(void* at);
    [DllImport(C), Direct] static extern int shmctl(int id, int command, void* buffer);

    // ---- memory: two big stretches of addresses, real memory comes when it is touched ----------------------------
    const nint STRETCH = 0x3fff0000;
    static byte* part0, part1;
    static nint used0, used1;
    static int part;

    static void* mem(nint bytes)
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
    static void mem_part(int p)
    {
        part = p;
        if (p == 1 && used1 > 0) { madvise(part1, used1, 4); used1 = 0; }   // "don't need": reads as zeros again
    }

    static double now() { long* t = stackalloc long[2]; clock_gettime(1, t); return t[0] + t[1] * 1e-9; }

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

    // ---- window --------------------------------------------------------------------------------------------------
    [DllImport(X), Direct] static extern nint XOpenDisplay(byte* name);
    [DllImport(X), Direct] static extern nint XDefaultRootWindow(nint d);
    [DllImport(X), Direct] static extern int XDefaultScreen(nint d);
    [DllImport(X), Direct] static extern int XDisplayWidth(nint d, int s);
    [DllImport(X), Direct] static extern int XDisplayHeight(nint d, int s);
    [DllImport(X), Direct] static extern nint XDefaultVisual(nint d, int s);
    [DllImport(X), Direct] static extern int XDefaultDepth(nint d, int s);
    [DllImport(X), Direct] static extern nint XDefaultGC(nint d, int s);
    [DllImport(X), Direct] static extern nint XCreateWindow(nint d, nint parent, int x, int y, int w, int h, int border, int depth, uint kind, nint visual, nint mask, void* attributes);
    [DllImport(X), Direct] static extern int XDestroyWindow(nint d, nint w);
    [DllImport(X), Direct] static extern int XMapRaised(nint d, nint w);
    [DllImport(X), Direct] static extern int XStoreName(nint d, nint w, byte* name);
    [DllImport(X), Direct] static extern nint XInternAtom(nint d, byte* name, int only);
    [DllImport(X), Direct] static extern int XSetWMProtocols(nint d, nint w, nint* atoms, int n);
    [DllImport(X), Direct] static extern int XSetInputFocus(nint d, nint w, int revert, nint t);
    [DllImport(X), Direct] static extern int XPending(nint d);
    [DllImport(X), Direct] static extern int XNextEvent(nint d, void* e);
    [DllImport(X), Direct] static extern nint XLookupKeysym(void* e, int index);
    [DllImport(X), Direct] static extern int XSync(nint d, int discard);
    [DllImport(XE), Direct] static extern XImage* XShmCreateImage(nint d, nint visual, int depth, int format, void* data, Shm* info, int w, int h);
    [DllImport(XE), Direct] static extern int XShmAttach(nint d, Shm* info);
    [DllImport(XE), Direct] static extern int XShmDetach(nint d, Shm* info);
    [DllImport(XE), Direct] static extern int XShmPutImage(nint d, nint w, nint gc, XImage* i, int sx, int sy, int x, int y, int dx, int dy, int events);

    struct XImage { public int width, height, xoffset, format; public void* data; public int order, unit, bit, pad, depth, bytes_per_line; }
    struct Shm { public nint seg; public int id; public void* at; public int read_only; }

    static nint x_display, x_window, x_gone;
    static XImage* x_image;
    static Shm x_shm;

    static void x_open(int full)
    {
        int s = XDefaultScreen(x_display), sw = XDisplayWidth(x_display, s), sh = XDisplayHeight(x_display, s), w = sw, h = sh;
        if (full == 0) { h = sh * 8 / 10; w = h * 9 / 16; }
        int* attributes = stackalloc int[28];                               // XSetWindowAttributes, 112 bytes
        for (int i = 0; i < 28; i++) attributes[i] = 0;
        *(nint*)(attributes + 18) = 1 | 1 << 17;                            // event mask: keys, change of size
        attributes[22] = full;                                              // override redirect: without the window manager
        x_window = XCreateWindow(x_display, XDefaultRootWindow(x_display), full != 0 ? 0 : (sw - w) / 2, full != 0 ? 0 : (sh - h) / 2, w, h, 0, 0, 1, 0, 0x2 | 0x800 | 0x200, attributes);
        XStoreName(x_display, x_window, Text("artscii"u8));
        fixed (nint* gone = &x_gone) { *gone = XInternAtom(x_display, Text("WM_DELETE_WINDOW"u8), 0); XSetWMProtocols(x_display, x_window, gone, 1); }
        XMapRaised(x_display, x_window);
        XSync(x_display, 0);
        if (full != 0) XSetInputFocus(x_display, x_window, 1, 0);
        x_size(w, h);
    }

    static void x_size(int w, int h)
    {
        fixed (Shm* shm = &x_shm)
        {
            if (x_image != null) { XShmDetach(x_display, shm); shmdt(shm->at); }
            int s = XDefaultScreen(x_display);
            x_image = XShmCreateImage(x_display, XDefaultVisual(x_display, s), XDefaultDepth(x_display, s), 2, null, shm, w, h);
            shm->id = shmget(0, x_image->bytes_per_line * (nint)h, 0x3ff);
            x_image->data = shm->at = shmat(shm->id, null, 0);
            XShmAttach(x_display, shm);
            XSync(x_display, 0);
            shmctl(shm->id, 0, null);                                       // goes away with the last user
        }
        show_size(w, h);
    }

    static int run()
    {
        x_display = XOpenDisplay(null);
        if (x_display == 0) { say(Text("No display. Try --shot or --bench.\n"u8)); return 1; }
        int full = want_window == 0 ? 1 : 0, order = 0;
        x_open(full);
        clock_set(0, 1);
        int* e = stackalloc int[48];                                        // XEvent, 192 bytes
        double next = now();
        const double period = 1 / 60.0;                                     // X11 does not tell the rate of the screen
        while (quit == 0)
        {
            while (XPending(x_display) > 0)
            {
                XNextEvent(x_display, e);
                if (e[0] == 2)
                {
                    nint key = XLookupKeysym(e, 0);
                    if (key == 0xff1b) quit = 1;
                    else if (key == 'f') show_key('F');
                    else if (key == ' ') show_key(' ');
                    else if (key == 0xff51) show_key('<');
                    else if (key == 0xff53) show_key('>');
                    else if (key == 'w') { XDestroyWindow(x_display, x_window); full ^= 1; x_open(full); }
                }
                else if (e[0] == 22 && (e[14] != width || e[15] != height)) x_size(e[14], e[15]);
                else if (e[0] == 33 && *(nint*)(e + 14) == x_gone) quit = 1;
            }
            if (order != sound_order) { order = sound_order; clock_set(clock_at(now()), paused ^ 1); }
            double woke = now();
            if (woke < next) { usleep((uint)((next - woke) * 1e6)); woke = now(); }
            next = woke > next + period ? woke + period : next + period;
            show_draw(clock_at(show_pace(woke, period)), (uint*)x_image->data, x_image->bytes_per_line / 4);
            XShmPutImage(x_display, x_window, XDefaultGC(x_display, XDefaultScreen(x_display)), x_image, 0, 0, 0, 0, width, height, 0);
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
        return end >= 0 ? end : run();
    }
}
#endif
