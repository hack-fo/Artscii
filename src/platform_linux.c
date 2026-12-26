// platform_linux.c - the second system: an X11 window and ALSA sound, both looked for only when they are needed.
// Without them (a server, a container) the test switches --shot, --bench and --wav still work.
#define _GNU_SOURCE
#include "app.h"
#include "decode.h"
#include "song.h"
#include <dlfcn.h>
#include <fcntl.h>
#include <linux/futex.h>
#include <pthread.h>
#include <sched.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/shm.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

// ---- memory, time, threads --------------------------------------------------------------------------------------
// Two pieces of address space, far larger than needed; real memory only comes with the first write.
// Part 1 belongs to the drawing thread while it sets up the engine for a new size; whoever else asks gets part 0.
#define ROOM ((size_t)4 << 30)
static struct { char *base; size_t used; } part[2];
static _Thread_local int sets_up;

void *mem(size_t bytes) {
    int i = sets_up;
    if (!part[i].base) part[i].base = mmap(0, ROOM, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    bytes = (bytes + 63) & ~(size_t)63;
    size_t at = __atomic_fetch_add(&part[i].used, bytes, __ATOMIC_RELAXED);
    if (part[i].base == MAP_FAILED || at + bytes > ROOM) { say("Not enough memory.\n"); _exit(1); }
    return part[i].base + at;
}
void mem_part(int i) {
    sets_up = i;
    if (i && part[i].used) { madvise(part[i].base, part[i].used, MADV_DONTNEED); part[i].used = 0; }
}

double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec * 1e-9; }
int cores(void) { cpu_set_t s; return sched_getaffinity(0, sizeof s, &s) ? 1 : CPU_COUNT(&s); }

void sys_sleep_on(volatile int *p, int seen) { syscall(SYS_futex, p, FUTEX_WAIT_PRIVATE, seen, 0, 0, 0); }
void sys_wake(volatile int *p) { syscall(SYS_futex, p, FUTEX_WAKE_PRIVATE, 1 << 30, 0, 0, 0); }

struct start { void (*fn)(void *); void *arg; };
static void *begin(void *p) { struct start s = *(struct start *)p; free(p); s.fn(s.arg); return 0; }
void sys_thread(void (*fn)(void *), void *arg) {
    pthread_t t;
    struct start *s = malloc(sizeof *s);
    s->fn = fn; s->arg = arg;
    if (!pthread_create(&t, 0, begin, s)) pthread_detach(t);
}
static void nap(double s) { if (s > 0) { struct timespec t = { (time_t)s, (long)((s - (time_t)s) * 1e9) }; nanosleep(&t, 0); } }

// ---- files ------------------------------------------------------------------------------------------------------
void say(const char *text) { if (write(1, text, strlen(text)) < 0) return; }

int file_save(const char *path, const void *data, size_t bytes) {
    int f = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    const char *p = data;
    while (f >= 0 && bytes) { ssize_t n = write(f, p, bytes); if (n <= 0) break; p += n; bytes -= (size_t)n; }
    if (f >= 0) close(f);
    if (f < 0 || bytes) { say("Could not write the file.\n"); return 0; }
    return 1;
}

void *take(size_t bytes) { return calloc(bytes, 1); }
void give(void *p) { free(p); }

void *file_load(const char *path, size_t *bytes) {
    int f = open(path, O_RDONLY);
    off_t size = f < 0 ? -1 : lseek(f, 0, SEEK_END), at = 0;
    char *all = size < 0 ? 0 : take((size_t)size + DECODE_PAD);
    for (ssize_t n; all && at < size; at += n) if ((n = pread(f, all + at, (size_t)(size - at), at)) <= 0) { give(all); all = 0; }
    if (f >= 0) close(f);
    *bytes = (size_t)size;
    return all;
}

enum { CARD = 48000 };                                                  // what nearly every sound card under Linux runs at
static float *song[2];                                                  // this one and the one before
int song_load(const char *path) {
    float *s = 0;
    long frames;
    size_t bytes;
    int rate = 0;
    void *file = file_load(path, &bytes);
    int ok = file && decode(file, bytes, &s, &frames, &rate) && frames > rate;      // shorter than a second is no song
    give(file);
    if (ok && rate != CARD) {
        float *same = resample(s, &frames, rate, CARD);
        if (same) { give(s); s = same; rate = CARD; }
    }
    if (!ok) { give(s); return 0; }
    song_analyse(s, frames, rate);
    song[1] = song[0];
    song[0] = s;
    return rate;
}

// ---- sound ------------------------------------------------------------------------------------------------------
static struct {
    int  (*open)(void **, const char *, int, int), (*close)(void *), (*drop)(void *), (*prepare)(void *);
    int  (*set_params)(void *, int, int, unsigned, unsigned, int, unsigned), (*delay)(void *, long *), (*recover)(void *, int, int);
    long (*writei)(void *, const void *, unsigned long);
} pcm;

static void quiet(const char *file, int line, const char *in, int no, const char *text, ...) { (void)file; (void)line; (void)in; (void)no; (void)text; }

static void *sound_open(void) {
    static const char *const names[] = { "snd_pcm_open", "snd_pcm_close", "snd_pcm_drop", "snd_pcm_prepare", "snd_pcm_set_params", "snd_pcm_delay", "snd_pcm_recover", "snd_pcm_writei" };
    static void *lib;
    void *card = 0;
    if (want_mute) return 0;
    if (!lib) {
        if (!(lib = dlopen("libasound.so.2", RTLD_NOW))) return 0;
        for (int i = 0; i < 8; i++) if (!(((void **)&pcm)[i] = dlsym(lib, names[i]))) { want_mute = 1; return 0; }
        int (*tell)(void (*)(const char *, int, const char *, int, const char *, ...)) = (int (*)(void (*)(const char *, int, const char *, int, const char *, ...)))dlsym(lib, "snd_lib_error_set_handler");
        if (tell) tell(quiet);                                          // no card is no error: the show runs without one
    }
    if (pcm.open(&card, "default", 0, 0) < 0) return 0;
    // 14 = 32-bit float, 3 = left right left right; a quarter of a second ahead
    if (pcm.set_params(card, 14, 3, 2, (unsigned)song_rate, 1, 250000) < 0) { pcm.close(card); return 0; }
    return card;
}

static void sound(void *unused) {
    static float block[480 * 2];
    (void)unused;
    fast_floats();
    while (!quit) {
        void *card = sound_open();
        int seen = sound_order - 1, rate = song_rate;
        long at = 0, late;
        double until = now() + 2;
        while (!quit && rate == song_rate) {
            if (seen != sound_order) {
                seen = sound_order;
                double t = clock_at(now());
                at = (long)(t * rate);
                if (card) { pcm.drop(card); pcm.prepare(card); }
                clock_set(t, !paused);
            }
            if (!card && now() > until) break;                          // no sound card: look again every two seconds
            if (!card || paused) { nap(.01); continue; }
            music_render(block, at, 480);
            long n = pcm.writei(card, block, 480);                      // waits until there is room
            if (n < 0) { if (pcm.recover(card, (int)n, 1) < 0) break; continue; }
            at += n;
            if (pcm.delay(card, &late) >= 0) clock_heard((double)(at - late) / rate, now());
        }
        if (card) { pcm.drop(card); pcm.close(card); }
    }
}

// ---- window -----------------------------------------------------------------------------------------------------
#if __has_include(<X11/Xlib.h>) && __has_include(<X11/extensions/XShm.h>)
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/extensions/XShm.h>
#include <X11/keysym.h>

// every function under its own name, but taken from the library at run time
#define X_FUNCTIONS(F) F(XOpenDisplay) F(XCreateSimpleWindow) F(XSelectInput) F(XMapRaised) F(XPending) F(XNextEvent) F(XInternAtom) \
    F(XSetWMProtocols) F(XChangeProperty) F(XSendEvent) F(XLookupKeysym) F(XCreateGC) F(XStoreName) F(XMoveResizeWindow) F(XSync) \
    F(XCreateImage) F(XPutImage)
#define E_FUNCTIONS(F) F(XShmQueryExtension) F(XShmCreateImage) F(XShmAttach) F(XShmDetach) F(XShmPutImage)
#define DECLARE(f) static __typeof__(f) *p_##f;
#define LOAD(f) ok &= !!(p_##f = (__typeof__(p_##f))dlsym(lib, #f));
X_FUNCTIONS(DECLARE) E_FUNCTIONS(DECLARE)

static Display *dpy;
static Window win;
static GC gc;
static XImage *image;
static XShmSegmentInfo shm = { .shmid = -1 };
static int use_shm;

static int x_load(void) {
    int ok = 1;
    void *lib = dlopen("libX11.so.6", RTLD_NOW);
    if (!lib) return 0;
    X_FUNCTIONS(LOAD)
    if (!ok || !(dpy = p_XOpenDisplay(0))) return 0;
    lib = dlopen("libXext.so.6", RTLD_NOW);                             // shared memory: only with a screen on this machine
    if (lib && DisplayString(dpy)[0] == ':') { E_FUNCTIONS(LOAD) use_shm = ok && p_XShmQueryExtension(dpy); }
    return 1;
}

static void x_size(int w, int h) {
    Visual *v = DefaultVisual(dpy, DefaultScreen(dpy));
    int depth = DefaultDepth(dpy, DefaultScreen(dpy));
    if (image && shm.shmid >= 0) { p_XShmDetach(dpy, &shm); p_XSync(dpy, 0); shmdt(shm.shmaddr); }
    else if (image) free(image->data);
    shm.shmid = -1;
    image = 0;
    if (use_shm && (image = p_XShmCreateImage(dpy, v, (unsigned)depth, ZPixmap, 0, &shm, (unsigned)w, (unsigned)h))) {
        shm.shmid = shmget(IPC_PRIVATE, (size_t)image->bytes_per_line * h, IPC_CREAT | 0600);
        shm.shmaddr = image->data = shmat(shm.shmid, 0, 0);
        p_XShmAttach(dpy, &shm);
        p_XSync(dpy, 0);
        shmctl(shm.shmid, IPC_RMID, 0);                                 // disappears with the last user
    } else image = p_XCreateImage(dpy, v, (unsigned)depth, ZPixmap, 0, malloc((size_t)w * h * 4), (unsigned)w, (unsigned)h, 32, 0);
    show_size(w, h);
}

static void x_full(int on) {
    Window root = DefaultRootWindow(dpy);
    Screen *s = DefaultScreenOfDisplay(dpy);
    XEvent e = { .xclient = { .type = ClientMessage, .window = win, .format = 32, .message_type = p_XInternAtom(dpy, "_NET_WM_STATE", 0) } };
    e.xclient.data.l[0] = on;
    e.xclient.data.l[1] = (long)p_XInternAtom(dpy, "_NET_WM_STATE_FULLSCREEN", 0);
    p_XSendEvent(dpy, root, 0, SubstructureNotifyMask | SubstructureRedirectMask, &e);
    int h = s->height * 4 / 5;                                          // the window: 9 to 16, like a phone
    if (on) p_XMoveResizeWindow(dpy, win, 0, 0, (unsigned)s->width, (unsigned)s->height);
    else p_XMoveResizeWindow(dpy, win, (s->width - h * 9 / 16) / 2, s->height / 10, (unsigned)(h * 9 / 16), (unsigned)h);
}

static int window(void) {
    if (!x_load()) return 0;
    Screen *s = DefaultScreenOfDisplay(dpy);
    int w = s->width, h = s->height, full = !want_window, dirty = 1, have_w = 0, have_h = 0;
    win = p_XCreateSimpleWindow(dpy, s->root, 0, 0, (unsigned)w, (unsigned)h, 0, 0, 0);
    p_XSelectInput(dpy, win, KeyPressMask | StructureNotifyMask | ExposureMask);
    Atom gone = p_XInternAtom(dpy, "WM_DELETE_WINDOW", 0), fs = p_XInternAtom(dpy, "_NET_WM_STATE_FULLSCREEN", 0);
    p_XSetWMProtocols(dpy, win, &gone, 1);
    if (full) p_XChangeProperty(dpy, win, p_XInternAtom(dpy, "_NET_WM_STATE", 0), 4, 32, PropModeReplace, (unsigned char *)&fs, 1);
    p_XStoreName(dpy, win, "artscii   (W full screen   F picture rate   space pause   < > scenes   Esc end)");
    gc = p_XCreateGC(dpy, win, 0, 0);
    p_XMapRaised(dpy, win);
    x_full(full);
    show_init();
    if (own_song) {
        int r = song_load(own_song);
        if (r) song_rate = r; else say(NO_SONG);
    }
    sys_thread(sound, 0);
    // X11 has no simple way to ask for the refresh of the screen, so: 60 a second by the clock
    double period = 1 / 60., next = now();
    while (!quit) {
        while (p_XPending(dpy)) {
            XEvent e;
            p_XNextEvent(dpy, &e);
            if (e.type == ConfigureNotify) { w = e.xconfigure.width; h = e.xconfigure.height; }
            if (e.type == ClientMessage && (Atom)e.xclient.data.l[0] == gone) quit = 1;
            if (e.type != KeyPress) { dirty = 1; continue; }
            KeySym k = p_XLookupKeysym(&e.xkey, 0);
            if (k == XK_Escape) quit = 1;
            if (k == XK_w) x_full(full ^= 1);
            if (k == XK_f || k == XK_space) show_key(k == XK_f ? 'F' : ' ');
            if (k == XK_Left || k == XK_Right) show_key(k == XK_Left ? '<' : '>');
            dirty = 1;
        }
        if (paused && !dirty) { nap(.02); next = now(); continue; }
        dirty = 0;
        if (w != have_w || h != have_h) x_size(have_w = w, have_h = h);
        double t = now();
        if (t < next) { nap(next - t); t = now(); }
        next = t - next > .1 ? t : next + period;
        show_draw(clock_at(show_pace(t, period)), (uint32_t *)image->data, image->bytes_per_line / 4);
        if (shm.shmid >= 0) p_XShmPutImage(dpy, win, gc, image, 0, 0, 0, 0, (unsigned)w, (unsigned)h, 0);
        else p_XPutImage(dpy, win, gc, image, 0, 0, 0, 0, (unsigned)w, (unsigned)h);
        p_XSync(dpy, 0);
    }
    return 1;
}
#else
static int window(void) { return 0; }
#endif

int main(int argc, char **argv) {
    if (!__builtin_cpu_supports("avx2") || !__builtin_cpu_supports("fma")) { say("This demo needs a processor with AVX2.\n"); return 1; }
    int code = app_main(argc, argv);
    if (code >= 0) _exit(code);                                         // the threads end with the program
    music_init(song_rate);
    if (!window()) { say("No window here (it needs X11). --shot, --bench and --wav work without one.\n"); return 1; }
    nap(.05);                                                           // let the sound card fall silent
    _exit(0);
}
