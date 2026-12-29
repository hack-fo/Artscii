// main.c - the show: which scene when, the clock of the music, the picture rate in the corner, the test switches.
// Knows nothing about Windows or Linux; those are platform_win.c and platform_linux.c.
#include "app.h"
#include "text.h"
#include "song.h"
#include "director.h"
#include <immintrin.h>

int hud, want_window, want_gdi, want_mute, threads, song_rate = 48000;
volatile int quit, paused, sound_order;
char *own_song;
static int width, height;

static double floor_(double x) { double n = (double)(long long)x; return n > x ? n - 1 : n; }
static double abs_(double x) { return x < 0 ? -x : x; }

// ---- small text -------------------------------------------------------------------------------------------------
static char *put(char *p, const char *s) { while (*s) *p++ = *s++; *p = 0; return p; }

static char *num(char *p, double v, int digits, int decimals) {     // right-aligned to `digits` before the point
    char t[24];
    int n = 0, unit = 1;
    for (int d = 0; d < decimals; d++) unit *= 10;
    if (v < 0) v = 0;
    if (v > 1e8) v = 1e8;
    unsigned u = (unsigned)(v * unit + .5);
    for (int d = decimals; d > 0; d--) { t[n++] = '0' + u % 10; u /= 10; }
    if (decimals) t[n++] = '.';
    int point = n;
    do { t[n++] = '0' + u % 10; u /= 10; } while (u);
    while (n - point < digits) t[n++] = ' ';
    while (n) *p++ = t[--n];
    *p = 0;
    return p;
}

static int same(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return *a == *b; }

static double number(const char **s) {
    double v = 0, unit = 1;
    int point = 0;
    for (const char *p = *s; ; p++) {
        if (*p == '.' && !point) { point = 1; continue; }
        if (*p < '0' || *p > '9') { *s = p; return v; }
        if (point) v += (*p - '0') * (unit *= .1); else v = v * 10 + *p - '0';
    }
}

// ---- a plan file: docs/PLAN.md -----------------------------------------------------------------------------------
#ifdef EXTRAS
#define SCENES "title cube knot tunnel tower whirl mirrors trip torshavn auto"
#else
#define SCENES "title cube knot tunnel tower whirl mirrors auto"         // as in scene_list, and one more
#endif

static const char *blank(const char *p) {       // on to the next word of the line, or to its end
    while (*p <= ' ' && *p != '\n') p++;                                // \r, too, and the three signs that some editors put first: they are below 0
    if (*p == '#') while (*p != '\n') p++;
    return p;
}

static int which(const char **s, const char *list) {                    // the number of the word in the list, and behind it; if it is not there, `s` stays
    for (int n = 0; ; n++) {
        const char *p = *s;
        while (*list > ' ' && *p == *list) p++, list++;
        if (*list <= ' ') { *s = blank(p); return n; }
        while (*list > ' ') list++;
        if (!*list++) return n + 1;
    }
}

static float value(const char **s) {            // seconds are below 0
    float v = (float)number(s);
    if (**s == 's') v = -v, ++*s;
    *s = blank(*s);
    return v;
}

static __attribute__((cold, noinline)) int plan_read(const char *p, size_t bytes) {     // then stands a \n
    static char message[400];
    int line = 0;
    if (!p) { say("Cannot read the plan.\n"); return 0; }
    const char *const end = p + bytes;
    for (int wrong = 0; !wrong; p++) {
        if (p > end) return 1;
        line++;
        p = blank(p);
        if (*p == '\n') continue;
        Act *l = plan_line + plan_lines++;
        const int k = which(&p, SCENES);
        const Scene *s = l->scene = scene_list[k];
        wrong = k > scene_count || plan_lines == PLAN_MOST;
        if (*p == '+' && s && p[-1] > ' ') {
            p++;
            const double from = number(&p);
            l->from = (float)from;
            wrong |= p[-1] <= '.' || from >= s->bars || from != (int)from;        // no number there, or no whole one
            p = blank(p);
        }
        if (*p == '*') p = blank(p + 1);
        else if (*p >= '0' && *p <= '9') {
            const int bars = (int)(l->bars = value(&p));
            wrong |= !bars || (unsigned)(bars + 9999) > 2 * 9999;
        }
        if (s && *p != '\n') l->turned = which(&p, engine_orders);
        wrong |= *p != '\n';
    }
    put(num(put(message, "Plan, line "), line, 0, 0), " is wrong.\nSCENE+BAR LENGTH COLOURS # comment\nSCENE: " SCENES "\n"
        "LENGTH: 1 to 9999 bars, 1s = second, * = up to the next part\nCOLOURS: rgb brg grb bgr gbr\n");
    say(message);
    return 0;
}

// ---- which scene ------------------------------------------------------------------------------------------------
// The bars of the show are counted through: the music begins again after its last second, the show goes on.
static double bar_at(double t) { Beat b; music_at(t, &b); return b.bar; }
static double round_(void) { return floor_(bar_at(music_length() - .01) + 1); }     // how many bars the music has

static const Act *act_at(double bar, double *start) {
    double all = 0, at;
    for (int i = 0; i < show_acts; i++) all += show_plan[i].bars;
    at = floor_(bar / all) * all;
    const Act *p = show_plan;
    while (p < show_plan + show_acts - 1 && bar >= at + p->bars) at += (p++)->bars;
    *start = at;
    return p;
}

static double time_of(double bar) {
    const double n = floor_(bar / round_());
    return n * music_length() + second_of(own, bar - n * round_());
}

static double jump(double t, int by) {                                  // where the act before or after this one starts
    double start, len = music_length(), n = floor_(t / len), bar = n * round_() + bar_at(t - n * len);
    const Act *p = act_at(bar, &start);
    if (by > 0) start += p->bars;
    else if (bar - start < 1) act_at(start - .5, &start);              // right after the start: the one before
    return start < 0 ? 0 : time_of(start);
}

// ---- clock ------------------------------------------------------------------------------------------------------
// song second = shift + now(). Every report of the sound card moves `shift` a little; only a real jump is taken at once.
// Written by the sound thread, read by the drawing thread; a double is written in one piece on this processor.
static volatile double shift, frozen;
static volatile int running;

void clock_set(double song, int run) { frozen = song; shift = song - now(); running = run; }
void clock_heard(double song, double when) {
    double off = song - when - shift;
    shift += abs_(off) > .06 ? off : off * .015;
}
double clock_at(double when) { return running ? shift + when : frozen; }

void show_key(int key) {
    double t = clock_at(now());
    if (key == 'F') { hud ^= 1; return; }
    if (key == ' ') paused ^= 1;
    if (key == '<') t = jump(t, -1);
    if (key == '>') t = jump(t, 1);
    clock_set(t, 0);                                                    // the sound thread lets it run again
    sound_order++;
}

// ---- pace -------------------------------------------------------------------------------------------------------
// The screen shows pictures at an even beat, but the thread that draws wakes up a little early or late. Moving the
// scene by the time of waking up would show as trembling, so the time of a picture advances in whole refreshes and is
// only pulled gently towards the real clock.
#define KEEP 256
static float gap[KEEP], draw[KEEP];             // seconds between the last pictures, milliseconds to compute them
static int pictures;

double show_pace(double woke, double period) {
    static double last, shown, doubt;
    double passed = woke - last;
    last = woke;
    if (passed > .5) passed = period;                                   // the very first one, or it was paused
    gap[pictures % KEEP] = (float)passed;
    double steps = floor_(passed / period + .5);
    // does this screen really work in whole refreshes? One with a variable rate, or none at all, does not
    doubt += (abs_(passed / period - steps) - doubt) * .05;
    if (doubt > .2) return shown = woke;
    shown += (steps < 1 ? 1 : steps) * period;
    double off = woke - shown;
    return shown = abs_(off) > 1.5 * period ? woke : shown + off * .08;
}

// If the processor cannot fill every refresh of a very fast screen, every second one evenly looks smoother than
// a mixture of both.
int show_every(double period) {
    static int every = 1, calm;
    static float usual;
    float ms = draw[(pictures + KEEP - 1) % KEEP], full = (float)(period * 1000);
    usual += (ms - usual) * .05f;
    if (usual > full * every * .95f) { if (every < 4) every++; calm = 0; }
    else if (every > 1 && usual < full * (every - 1) * .8f) { if (++calm > 200) { every--; calm = 0; } }
    else calm = 0;
    return every;
}

// ---- picture rate -----------------------------------------------------------------------------------------------
static void letters(uint32_t *bgra, int pitch, int line, const char *s) {
    int dot = (width < height ? width : height) / 450, n = 0, accent;
    if (dot < 1) dot = 1;
    while (s[n]) n++;
    int wide = (n * 6 + 1) * dot;
    if (wide > width || (line + 1) * 8 * dot > height) return;
    for (int y = 0; y < 8 * dot; y++) {
        uint32_t *row = bgra + (size_t)(line * 8 * dot + y) * pitch;
        int v = y / dot - 1;
        for (int x = 0; x < wide; x++) {
            int u = x / dot - 1;
            row[x] = u >= 0 && u % 6 < 5 && v >= 0 && v < 6 && text_dots(s[u / 6] - ' ', &accent) >> (29 - v * 5 - u % 6) & 1 ? 0xffffc0ff : 0xff000000;
        }
    }
}

static void rate_display(uint32_t *bgra, int pitch, const char *scene) {
    // what stands there changes only four times a second, otherwise nobody can read it
    static char text[3][64];
    static double next;
    double t = now(), sum = 0, worst = 0, ms = 0, most = 0;
    if (t > next) {
        next = t + .25;
        int n = 0, have = pictures < KEEP ? pictures : KEEP;
        for (; n < have && sum < 4; n++) {                              // the last four seconds
            int i = (pictures - 1 - n) % KEEP;
            sum += gap[i]; ms += draw[i];
            if (gap[i] > worst) worst = gap[i];
            if (draw[i] > most) most = draw[i];
        }
        if (!n || sum <= 0) return;
        char *p = text[0];
        p = put(p, "RATE "); p = num(p, 1 / gap[(pictures - 1) % KEEP], 3, 1);
        p = put(p, "  AVERAGE ");  p = num(p, n / sum, 3, 1);
        p = put(p, "  WORST ");    p = num(p, 1 / worst, 3, 1);
        p = text[1];
        p = put(p, "MS   "); p = num(p, draw[(pictures - 1) % KEEP], 3, 1);
        p = put(p, "  AVERAGE ");  p = num(p, ms / n, 3, 1);
        p = put(p, "  WORST ");    p = num(p, most, 3, 1);
        p = put(text[2], scene);
    }
    for (int i = 0; i < 3; i++) if (text[i][0]) letters(bgra, pitch, i, text[i]);
}

// ---- drawing ----------------------------------------------------------------------------------------------------
void show_init(void) {
    if (text_title.n) show_title();
    for (int i = 0; i < scene_count; i++) if (scene_list[i]->init) scene_list[i]->init();
}

void show_size(int w, int h) {
    static int again;                                                   // the first time the engine also makes tables that it keeps
    mem_part(again);
    engine_init(width = w, height = h);
    mem_part(0);
    again = 1;
}

static const Scene *picture(double t, uint32_t *bgra, int pitch) {
    Beat b;
    direct();
    double start, len = music_length(), n = floor_(t / len), before = n * round_();
    music_at(t - n * len, &b);
    const Act *p = act_at(before + b.bar, &start);
    act_on(p, (float)(start - before), &b);
    engine_draw(&b, p->scene, bgra, pitch);
    return p->scene;
}

void show_draw(double t, uint32_t *bgra, int pitch) {
    static double last;                         // when the last picture was
    double from = now();
    waited = (float)(from - last); last = from;
    const Scene *s = picture(t, bgra, pitch);
    draw[pictures++ % KEEP] = (float)((now() - from) * 1000);
    if (hud) rate_display(bgra, pitch, s->name);
}

// ---- test switches ------------------------------------------------------------------------------------------------
#ifndef TITLE                                   // what build.sh was told
#define TITLE ""
#endif
#ifndef SIGN
#define SIGN ""
#endif
#ifndef PLAN
#define PLAN ""
#endif

static char report[8192];
// --bench: every act of the show for as long as it is, as fast as it goes. "least" is the number to compare on a busy machine.
static int bench(double seconds) {
    direct();
    uint32_t *bgra = mem((size_t)width * height * 4);
    char *p = report;
    double bar = 0, all = 0, all_sum = 0, all_worst = 0;
    int all_n = 0;
    for (int i = 0; i < show_acts; i++) all += show_plan[i].bars;
    p = num(p, width, 0, 0); p = put(p, " x "); p = num(p, height, 0, 0); p = put(p, ", "); p = num(p, threads, 0, 0);
    p = put(p, " threads. Milliseconds for one picture:\n");
    p = put(p, "  bar              least average   worst |  scene  choose     set | pictures/s\n");
    for (int i = 0; i < show_acts; bar += show_plan[i++].bars) {
        if (!show_plan[i].bars) continue;
        double sum = 0, least = 1e9, worst = 0, step[3] = { 0, 0, 0 };
        double from = time_of(bar), secs = time_of(bar + show_plan[i].bars) - from, until = now() + seconds * show_plan[i].bars / all;
        int n = 0;
        for (double t = 0; now() < until || n < 8; n++) {
            double q = now();
            picture(from + t, bgra, width);
            q = (now() - q) * 1000;
            t += 1 / 60.;
            if (t > secs - .02) t = 0;                                  // the act is over: from its start again
            if (n < 3) continue;                                        // the first ones fill the caches
            sum += q;
            if (q < least) least = q;
            if (q > worst) worst = q;
            for (int j = 0; j < 3; j++) step[j] += step_ms[j];
        }
        n -= 3;
        p = num(p, bar, 5, 0); p = put(p, "  ");
        char *line = p;
        p = put(p, show_plan[i].scene->name);
        while (p - line < 9) *p++ = ' ';
        p = num(p, least, 5, 2); p = num(p, sum / n, 5, 2); p = num(p, worst, 5, 2);
        p = put(p, " |");
        for (int j = 0; j < 3; j++) p = num(p, step[j] / n, 5, 2);
        p = put(p, " |"); p = num(p, 1000 * n / sum, 7, 1);
        p = put(p, "\n");
        all_sum += sum; all_n += n;
        if (worst > all_worst) all_worst = worst;
        if (p - report > 7800) break;
    }
    p = put(p, "all: average "); p = num(p, all_sum / all_n, 0, 2);
    p = put(p, ", worst ");      p = num(p, all_worst, 0, 2);
    p = put(p, ", ");            p = num(p, 1000 * all_n / all_sum, 0, 1);
    put(p, " pictures a second\n");
    say(report);
    return 0;
}

static int shot(double t, const char *file) {
    size_t bytes = (size_t)width * height * 4;
    uint32_t *all = mem(bytes + 64), *bgra = all + 16;                  // the 54 bytes of the header end right before
    // the engine may remember earlier pictures (glow, trails): run up to the moment
    for (int i = 20; i >= 0; i--) picture(t - i / 60. < 0 ? 0 : t - i / 60., bgra, width);
    unsigned char *h = (unsigned char *)bgra - 54;
    uint32_t head[13] = { (uint32_t)bytes + 54, 0, 54, 40, (uint32_t)width, (uint32_t)-height, 1 | 32 << 16, 0, (uint32_t)bytes, 2835, 2835, 0, 0 };
    h[0] = 'B'; h[1] = 'M';
    for (int i = 0; i < 52; i++) h[2 + i] = (unsigned char)(head[i / 4] >> i % 4 * 8);
    return file_save(file, h, bytes + 54) ? 0 : 1;
}

static int wav(const char *file) {
    long frames = (long)(music_length() * song_rate + .5), step = 4800;
    float *f = mem(step * 2 * sizeof *f);
    uint32_t bytes = (uint32_t)frames * 4, *h = mem(bytes + 44);
    int16_t *out = (int16_t *)(h + 11);
    h[0] = 0x46464952; h[1] = bytes + 36; h[2] = 0x45564157;            // RIFF .. WAVE
    h[3] = 0x20746d66; h[4] = 16; h[5] = 1 | 2 << 16; h[6] = (uint32_t)song_rate; h[7] = (uint32_t)song_rate * 4; h[8] = 4 | 16 << 16;
    h[9] = 0x61746164; h[10] = bytes;
    for (long at = 0; at < frames; at += step) {
        long n = frames - at < step ? frames - at : step;
        music_render(f, at, n);
        for (long i = 0; i < n * 2; i++) {
            float v = f[i] * 32767;
            *out++ = (int16_t)_mm_cvtss_si32(_mm_set_ss(v > 32767 ? 32767 : v < -32767 ? -32767 : v));
        }
    }
    return file_save(file, h, bytes + 44) ? 0 : 1;
}

// --listen: what the program hears in the song, as JSON. Beats, first beats of the bars and beginnings of the parts in seconds,
// drops (the strongest first), how sure it is of beats and bars (.5 and more: it builds on them), milliseconds it took.
static char *list(char *p, const char *name, int n) {
    const Heard *h = own ? song_heard(own) : 0;
    p = put(p, name); p = put(p, "\": [");
    for (int i = 0, k = 0; i < n; i++) {
        const int j = *name != 'd' ? i : i ? i - (i <= h->best) : h->best;      // the best one, then the others
        if (*name == 'd' && h->part[j].kind != PART_DROP) continue;
        if (k++) p = put(p, ", ");
        p = num(p, name[1] == 'e' ? h->beat[j] : *name == 'b' ? h->bar[j] : h->bar[h->part[j].bar], 0, 3);
    }
    return put(p, "], \"");
}
static int heard(void) {
    static const Heard nothing;
    const Heard *h = own && song_heard(own) ? song_heard(own) : &nothing;
    char *text = mem((size_t)(h->beats + h->bars + 2 * h->parts) * 12 + 256), *p = put(text, "{\"");
    p = list(p, "beats", h->beats); p = list(p, "bars", h->bars); p = list(p, "parts", h->parts); p = list(p, "drops", h->parts);
    p = put(p, "sure\": {\"beat\": "); p = num(p, h->beat_sure, 0, 3); p = put(p, ", \"bar\": "); p = num(p, h->bar_sure, 0, 3);
    p = put(p, "}, \"ms\": "); p = num(p, song_ms, 0, 1); put(p, "}\n");
    say(text);
    return 0;
}

// --acts: the show of this music as a plan file, with the second where every line begins.
static int acts(void) {
    direct();
    char *text = mem((size_t)show_acts * 80 + 64), *p = put(text, "");
    double bar = 0;
    for (const Act *a = show_plan; a < show_plan + show_acts; bar += a++->bars) {
        char *line = p;
        if (!a->bars) continue;
        p = put(p, a->scene->name);
        if (a->from >= 1) p = num(put(p, "+"), floor_(a->from), 0, 0);
        while (p - line < 12) *p++ = ' ';
        const double from = bar ? time_of(bar) : 0, last = time_of(bar + a->bars) - from;
        if (a->bars < 1) p = put(num(p, last < 1 ? 1 : last, 4, 1), "s");               // a plan file has no shorter ones
        else p = num(p, a->bars, 4, a->bars == (int)a->bars ? 0 : 2);
        while (p - line < 20) *p++ = ' ';
        for (int k = 0; k < 3; k++) *p++ = engine_orders[4 * a->turned + k];
        p = put(p, "   # "); p = num(p, from, 4, 1); p = put(p, "\n");
    }
    say(text);
    return 0;
}

int app_main(int argc, char **argv) {
    const char *title = TITLE, *sign = SIGN, *plan = PLAN "\n";
    size_t bytes = sizeof PLAN - 1;                                     // of the plan
    const char *shot_file = 0, *wav_file = 0;
    double shot_t = 0, bench_s = 0;
    int w = 1080, h = 1920, listen_only = 0, acts_only = 0;
    for (int i = 1; i < argc; i++) {
        const char *a = argv[i], *v = i + 1 < argc ? argv[i + 1] : "";
        if (same(a, "--shot") && i + 2 < argc) { shot_t = number(&v); shot_file = argv[i + 2]; i += 2; }
        else if (same(a, "--bench")) { bench_s = number(&v); if (bench_s > 0) i++; else bench_s = 10; }
        else if (same(a, "--wav") && *v) { wav_file = v; i++; }
        else if (same(a, "--listen") && *v) { own_song = argv[++i]; listen_only = 1; }
        else if (same(a, "--acts")) acts_only = 1;
        else if (same(a, "--size") && *v) { w = (int)number(&v); if (*v) v++; h = (int)number(&v); i++; }
        else if (same(a, "--threads") && *v) { threads = (int)number(&v); i++; }
        else if (same(a, "--window")) want_window = 1;
        else if (same(a, "--gdi")) want_gdi = 1;
        else if (same(a, "--mute")) want_mute = 1;
        else if (same(a, "--rate")) hud = 1;
        else if (same(a, "--title")) { title = v; i++; }
        else if (same(a, "--sign")) { sign = v; i++; }
        else if (same(a, "--plan")) {
            char *file = 0;
            plan = "\n"; bytes = 0;                                     // --plan "": none, although one is built in
            if (*v && (plan = file = file_load(v, &bytes))) file[bytes] = '\n';
            i++;
        }
        else if (a[0] == '-' && a[1] == '-') {
            say("artscii [song]            the show, full screen, with the song you give it or with its own\n"
                "  --window                in a window\n"
                "  --rate                  with the picture rate (key F)\n"
                "  --title TEXT            first the text in large letters, | ends a line\n"
                "  --sign TEXT             the text small in the lower right corner\n"
                "  --plan FILE             your own show\n"
                "  --mute                  without sound\n"
                "  --threads N             number of threads\n"
                "  --shot SECOND FILE.bmp  one picture into a file\n"
                "  --bench [SECONDS]       how fast is it here?\n"
                "  --wav FILE.wav          the music into a file\n"
                "  --listen SONG           what the program hears in the song, as JSON\n"
                "  --acts                  the show as a plan file\n"
                "  --size WxH              size for --shot and --bench\n"
                "Keys: Esc end, F picture rate, W window or full screen, space pause, left and right other scenes\n");
            return 1;
        }
        else own_song = argv[i];
    }
    if (!plan_read(plan, bytes)) return 1;
#ifdef SONG                                     // the song of this build, if it lies beside the program
    if (!own_song) {
        char *path = beside(SONG);
        void *file = file_load(path, &bytes);
        if (file) own_song = path;
        give(file);
    }
#endif
    text_read(&text_title, 1, title);
    text_read(&text_sign, 0, sign);
    if (threads < 1) threads = cores();
    if (threads > 32) threads = 32;                                     // more only stand in each other's way
    pool_init(threads);
    fast_floats();
    if (!shot_file && !wav_file && !bench_s && !listen_only && !acts_only) return -1;
    if (w < 64 || h < 64 || w > 8192 || h > 8192) { w = 1080; h = 1920; }
    music_init(song_rate);
    if (own_song && !song_load(own_song)) { say(NO_SONG); return 1; }
    if (listen_only) return heard();
    if (wav_file) return wav(wav_file);
    show_init();
    if (acts_only) return acts();
    show_size(w, h);
    return shot_file ? shot(shot_t, shot_file) : bench(bench_s);
}
