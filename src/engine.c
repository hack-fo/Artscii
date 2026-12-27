// engine.c - light into letters. A scene gives 3 x 5 samples of light for every letter cell; this file makes the picture of it.
//
//   1  scene->rows()      the light, one row of cells at a time, on all cores
//   2  letters_choose()   a letter, an ink and a ground colour for every cell (letters.asm)
//   3  the glow           what is really bright is blurred over the cells, twice: tight and wide
//   4  letters_set()      the letters sharp at full resolution, with the glow in and between them (letters.asm)
//
// Only the last step touches every pixel of the screen. The first two run right after each other on the same row, while it is in the cache.
#include "demo.h"
#include "vec.h"
#include "letters.h"
#include "glyphs.h"
#include "text.h"

enum { SX = 3, SY = 5, LETTERS = 95, NEAR = 5, FAR = 17, BORDER = 24 };

// Letters from dark to bright in twenty steps, one line for each M_... of demo.h: grass looks like grass and glass like glass.
static const char family[8][LEVELS + 1] = {
    " ....::++==x%%%OO#@@", " ....::++===EEEE#HB@", " ''',~;/|<vv%YVX#&WM", " ....-~~++==xxx$$XX#",
    " ....::++**xxooOO0@@", " ...,~:;;***xxooXXX#", " ....::!!||[[]III##H", " ``````..---::::+++=" };

int engine_turned;
const char engine_orders[] = "rgb brg grb bgr gbr";           // for each engine_turned: what red, green and blue of the scene are shown as
float engine_light = 1;
float step_ms[3];                                               // scene, choosing letters, setting letters: milliseconds of the last picture

static Field field;
static int width, height, cw, ch, cols, rows, line, plane;      // cell in pixels; cells; cells of a row in memory, of one colour in memory
static uint8_t *atlas;                                          // the pictures of the letters: ALPHABET x ch x cw
static float *miss, *curve, *grain;
static int32_t *ramps, *letter, *turns;
static uint8_t *shape;
static float *told, *held, *greys, *ink, *paper, *lum, *near, *far;     // ink ...: one r, one g and one b row for every row of cells
static float near_x[NEAR], far_x[FAR], near_y[NEAR], far_y[FAR]; // blur, measured from the corner between two cells
static int16_t *down, *dither;
static unsigned char drawn[sizeof outlines];                    // the outlines with places instead of steps
static Line sign_line[SIGN_MAX + 1];                            // the words in the corner
static int sign_lines;
static float inked[2][ALPHABET];                                // how much of its cell a letter covers; how much of the light of a full cell it gives
static float *shine;                                            // the glow at the corners of the cells: one r, one g and one b row for every line between two rows

// ------------------------------------------------------------------------------------------------ the letters
// Draws letter c (33 = '!') w x h pixels large into cover[0..1]. Horizontal strokes are moved on to whole pixels, or small letters look soft.
COLD void draw_letter(int c, int w, int h, float *cover) {
    const unsigned char *p = drawn;
    for (int k = 33; k < c; k++) for (int n = *p++; n--; ) p += 1 + 2 * *p;
    for (int i = 0; i < w * h; i++) cover[i] = 0;
    const float to_x = w / 61.65f, foot = h * .8f, to_y = h / (c >= 130 && c < 135 ? 123 : 102.4f);        // Á Í Ó Ú Ý lower, for the accent has to fit

    // The heights where the outline runs level, from the top down; each goes to the nearest line of pixels.
    float level[24], to[24];
    int levels = 0;
    const unsigned char *q = p;
    for (int n = *q++; n--; ) {
        int m = *q++;
        for (int i = 0; i < m; i++) {
            if (q[2 * i + 1] != q[2 * ((i + 1) % m) + 1]) continue;
            float y = foot - (q[2 * i + 1] - 25) * to_y;
            int at = levels;
            for (int k = 0; k < levels; k++) if (level[k] >= y - .02f) { at = k; break; }
            if (at < levels && level[at] < y + .02f) continue;
            if (levels == 24) break;
            for (int k = levels++; k > at; k--) level[k] = level[k - 1];
            level[at] = y;
        }
        q += 2 * m;
    }
    for (int k = 0; k < levels; k++) {
        to[k] = floor1(level[k] + .5f);
        if (k && level[k] - level[k - 1] > h * .04f) to[k] = max1(to[k], to[k - 1] + max1(1, floor1(level[k] - level[k - 1] + .4f)));       // no stroke gets lost
        else if (k) to[k] = to[k - 1];
    }

    for (int n = *p++; n--; ) {
        int m = *p++;
        float X[256], Y[256];
        for (int i = 0; i < m; i++) {
            float y = foot - (p[2 * i + 1] - 25) * to_y;
            int k = 0;
            while (k < levels && level[k] < y) k++;
            if (!levels) ;
            else if (k == 0) y += to[0] - level[0];
            else if (k == levels) y += to[k - 1] - level[k - 1];
            else y = mix1(to[k - 1], to[k], (y - level[k - 1]) / (level[k] - level[k - 1]));
            X[i] = (p[2 * i] >> 1) * to_x; Y[i] = y;
        }
        // Points off the curve are the handles of parabolas; between two handles lies a point of the curve.
        int start = 0;
        while (!(p[2 * start] & 1)) start++;
        float x0 = X[start], y0 = Y[start], hx = 0, hy = 0;
        int handle = 0;
        for (int i = 1; i <= m; i++) {
            int j = (start + i) % m, on = p[2 * j] & 1;
            float x1 = X[j], y1 = Y[j], ex = x1, ey = y1;
            if (!on && !handle) { hx = x1; hy = y1; handle = 1; continue; }
            if (!on) ex = (hx + x1) / 2, ey = (hy + y1) / 2;
            float ax = x0, ay = y0;
            for (int s = 1; s <= 8; s++) {                      // eight straight pieces; a straight line is one piece
                float u = s / 8.f, bx = ex, by = ey;
                if (handle) bx = mix1(mix1(x0, hx, u), mix1(hx, ex, u), u), by = mix1(mix1(y0, hy, u), mix1(hy, ey, u), u);
                // 16 scan lines a pixel: everything to the right of the edge is inside (going down) or outside (going up).
                float sign = by > ay ? 1 / 16.f : -1 / 16.f, t0 = min1(ay, by), t1 = max1(ay, by);
                for (int l = (int)(max1(t0, 0) * 16 + .5f); l < h * 16 && (l + .5f) / 16 < t1; l++) {
                    float yy = (l + .5f) / 16;
                    if (yy < t0) continue;
                    float x = max1(0, min1(w, ax + (bx - ax) * (yy - ay) / (by - ay)));
                    float *row = cover + (l >> 4) * w;
                    int c0 = (int)x;
                    if (c0 < w) row[c0] += sign * (1 - (x - c0));
                    if (c0 + 1 < w) row[c0 + 1] += sign * (x - c0);
                }
                ax = bx; ay = by;
                if (!handle) break;
            }
            x0 = ex; y0 = ey;
            handle = !on;
            if (!on) hx = x1, hy = y1;
        }
        p += 2 * m;
    }
    for (int y = 0; y < h; y++) {
        float sum = 0;
        for (int x = 0; x < w; x++) sum += cover[y * w + x], cover[y * w + x] = min1(1, sum < 0 ? -sum : sum);
    }
}

// How much light a screen gives for a colour, both 0..1: a third-degree curve, nowhere more than .003 off the one of the sRGB standard.
#define real(c) ((c) * (c) * ((c) * .3f + .7f))

// What does not depend on the size of the window.
COLD void tables(void) {
    for (unsigned char *p = drawn, *end = p + sizeof drawn; p < end; ) for (int n = *p = outlines[p - drawn], m; p++, n--; ) {
        m = *p = outlines[p - drawn];
        for (int x = 0, y = 0; m--; ) { x = (x & 254) + outlines[++p - drawn]; *p = (unsigned char)x; y += outlines[++p - drawn]; *p = (unsigned char)y; }
    }

    curve = mem(3 * CURVE * sizeof(float));
    for (int i = 0; i < CURVE; i++) {
        float x = (i + .5f) / (CURVE / 2); x *= x;
        curve[i] = pow1(1 - exp1(-2.1f * x), .72f);             // brightness of an even area
        curve[CURVE + i] = .8f * (1 - exp1(-2.1f * x));         // brightness of a thin line in a dark cell
        curve[2 * CURVE + i] = min1(1, pow1(.13f / x, .75f));   // how much of a bright sky goes from the ground into the letters
    }

    // How much each letter covers of each of the 15 parts of its cell, and what it costs if light and letter disagree there.
    float cover[24 * 40], part[15];
    miss = mem(ALPHABET * 96 * sizeof(float));
    for (int g = 0; g < LETTERS; g++) {
        if (g) draw_letter(32 + g, 24, 40, cover);
        for (int j = 0; j < 15; j++) part[j] = 0;
        for (int i = 0; g && i < 24 * 40; i++) part[i / 24 / 8 * 3 + i % 24 / 8] += cover[i] / 64;
        for (int bits = 0; bits < 32; bits++) for (int k = 0; k < 3; k++) {
            float sum = 0;
            for (int j = 0; j < 5; j++) {
                float c = min1(1, part[k * 5 + j] / .72f);
                sum += bits >> j & 1 ? (1 - c) * (1 - c) : 1.25f * c * c;
            }
            miss[g * 96 + k * 32 + bits] = sum;
        }
    }
    shape = mem(32768 + 32);                                    // the asm reads four bytes at a time
    for (int hi = 1; hi < 32 * 32 * 32; hi++) {
        float best = 1e9f;
        for (int g = 1; g < LETTERS; g++) {
            const float *e = miss + g * 96;
            if (g >= '0' - 32 && g <= '9' - 32) continue;       // a 3 in an outline looks like a misprint
            float cost = e[hi & 31] + e[32 + (hi >> 5 & 31)] + e[64 + (hi >> 10)];
            if (cost < best) best = cost, shape[hi] = (uint8_t)g;
        }
    }

    ramps = mem(8 * LEVELS * sizeof *ramps);
    for (int i = 0; i < 8 * LEVELS; i++) ramps[i] = family[i / LEVELS][i % LEVELS] - 32;
}

// Half a bell curve over the cells, weight in all; from the corner between two cells: 0 is the cell next to it.
COLD void bell(float *w, int n, float wide, float weight) {
    float sum = 0;
    for (int i = 0; i < n; i++) w[i] = exp1(-.5f * i * i / (wide * wide)), sum += i ? 2 * w[i] : w[i];
    for (int i = 0; i < n; i++) w[i] = (w[i] + (i + 1 < n ? w[i + 1] : 0)) * .5f * weight / sum;
}

static int fresh;                                               // the next picture has nothing to do with the last one

__attribute__((cold)) void engine_init(int w, int h) {
    if (!curve) tables();
    width = w; height = h;
    // About 90 letters across the shorter side: large enough to read on a phone. Always a multiple of four pixels wide.
    int shorter = w < h ? w : h;
    cw = (shorter / 90 + 2) / 4 * 4;
    if (cw < 4) cw = 4;
    ch = (cw * 5 + 1) / 3;
    cols = (w + cw - 1) / cw;                                   // the last ones may stick out: the picture always reaches the edge
    rows = (h + ch - 1) / ch;

    int fw = cols * SX, stride = (fw + 15) & ~15;
    size_t size = (size_t)stride * rows * SY + 64;              // letters_choose reads whole groups of eight cells, a little past the end
    float *f = mem(5 * size * sizeof(float));
    field = (Field){ cols, rows, SX, SY, fw, rows * SY, f, f + size, f + 2 * size, f + 3 * size, f + 4 * size };

    line = ((cols + 7) & ~7) + 2 * BORDER;                      // dark cells left and right: the blur needs no special case at the edge
    plane = line * (rows + 2 * FAR);                            // and dark rows above and below
    float *p = mem((size_t)plane * 4 * 6 * sizeof(float));
    near = p + FAR * line * 3 + BORDER; far = near + 3 * plane;
    ink = far + 3 * plane; paper = ink + 3 * line * rows; lum = paper + 3 * line * rows;
    told = lum + 3 * line * rows; held = told + line * rows; grain = held + line * rows; greys = grain + line * rows;
    letter = mem((size_t)line * rows * sizeof *letter);
    shine = mem((size_t)line * (rows + 1) * 3 * sizeof(float));
    for (int i = 0; i < line * rows; i++) grain[i] = (hash1(i % line, i / line) - .5f) * .06f;
    turns = mem((size_t)line * 4 * sizeof *turns);              // who may change: one half of the cells, the other half, everybody, nobody
    for (int i = 0; i < line; i++) turns[i] = -(i / 3 & 1), turns[line + i] = ~turns[i], turns[2 * line + i] = -1;

    bell(near_x, NEAR, 1.01f, 1); bell(far_x, FAR, 4.35f, 1);
    bell(near_y, NEAR, .61f, .75f * .85f * .55f * 1.9f); bell(far_y, FAR, 2.61f, 1.15f * .85f * .55f * 1.9f);     // cells are taller than wide

    atlas = mem((size_t)ALPHABET * cw * ch);
    float *cover = mem((size_t)cw * ch * sizeof(float));
    for (int g = 1; g < ALPHABET; g++) {
        draw_letter(32 + g, cw, ch, cover);
        inked[0][g] = inked[1][g] = 0;
        // The edge of a letter is blended after the tone curve; this bends it back to what it is when blended before.
        for (int i = 0; i < cw * ch; i++) {
            const float c = cover[i] * 2.f / (1 + cover[i]);
            atlas[g * cw * ch + i] = (uint8_t)(255 * c + .5f); inked[0][g] += c / (cw * ch); inked[1][g] += real(c) / (cw * ch);
        }
    }

    down = mem((size_t)ch * 32);
    for (int y = 0; y < ch; y++) for (int j = 0; j < 16; j++) down[y * 16 + j] = (int16_t)((y + .5f) / ch * 32767);
    // The last bit of every colour is a pattern, not a step: no bands in the glow. Black stays black.
    static const uint8_t bayer[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
    dither = mem(4 * 32);
    for (int i = 0; i < 64; i++) dither[i] = (int16_t)(8 + bayer[i / 16 * 4 + i % 16 / 4] * 7);
    sign_lines = text_lines(&text_sign, (float)(w / cw), 1, 0, sign_line);
    fresh = 1;
}

// ------------------------------------------------------------------------------------------------ one picture
typedef struct { const Beat *beat; const Scene *scene; uint32_t *out; int pitch, tick, all; float *cost; } Job;

// The words of --sign: ordinary letters in the lower right corner, small and quiet, on black.
static void sign(int y) {
    static const float quiet[3] = { .45f, .25f, .68f };
    const int l = y - height / ch + sign_lines;                 // the last whole row is the last line
    if (l < 0 || l >= sign_lines) return;
    for (int i = sign_line[l].to, x = width / cw; x && i-- > sign_line[l].from; ) {
        letter[y * line + --x] = text_sign.letter[i];
        for (int k = 0; k < 3; k++) ink[(3 * y + k) * line + x] = quiet[k], paper[(3 * y + k) * line + x] = 0;
    }
}

static void light_and_choose(void *ctx, int y) {
    const Job *j = ctx;
    const int stride = row_len(&field);
    double t0 = now();
    for (int i = 0; i < stride * SY; i += 8) _mm256_store_ps(field.m + y * SY * stride + i, F(0));
    Field f = field;
    for (int k = 0; k < 3; k++) (&f.r)[k] = (&field.r)[('r' - engine_orders[engine_turned * 4 + k]) >> 3];      // r 0, g 1, b 2
    j->scene->rows(j->beat, &f, y * SY, y * SY + SY);
    double t1 = now();

    const int at = y * SY * stride, cells = y * line;
    if (fresh) for (int i = 0; i < line; i++) letter[cells + i] = 0, held[cells + i] = -9;
    Choose c = { field.r + at, field.g + at, field.b + at, field.z + at, field.m + at, stride * 4, (cols + 7) & ~7,
                 letter + cells, told + cells, held + cells, ink + 3 * cells, paper + 3 * cells, lum + 3 * cells, line * 4,
                 grain + cells, turns + (j->all ? 2 : j->tick < 0 ? 3 : (y / 2 + j->tick) & 1) * line, curve, ramps, shape, miss };
    letters_choose(&c);
    sign(y);

    // The glow, across: from here on it is known at the corners of the cells.
    for (int k = 0; k < 3; k++) {
        float tmp[line], *in = tmp + BORDER, *a = near + (3 * y + k) * line, *b = far + (3 * y + k) * line;
        for (int i = 0; i < line; i++) tmp[i] = i >= BORDER && i < BORDER + cols ? lum[3 * cells + k * line + i - BORDER] : 0;
        for (int x = 0; x <= cols; x += 8) {
            f8 n = F(0), f = F(0);
            for (int i = 0; i < FAR; i++) {
                f8 two = _mm256_loadu_ps(in + x + i) + _mm256_loadu_ps(in + x - 1 - i);
                f = mad(two, F(far_x[i]), f);
                if (i < NEAR) n = mad(two, F(near_x[i]), n);
            }
            _mm256_storeu_ps(a + x, n);
            _mm256_storeu_ps(b + x, f);
        }
    }
    double t2 = now();
    j->cost[2 * y] = (float)(t1 - t0); j->cost[2 * y + 1] = (float)(t2 - t1);
}

// The tone curve: linear light 0..infinity to the 255 steps of the screen, times 128.
static float dim, brake;                                        // see hold(): engine_light times the brake
VEC f8 tone(f8 t) { t = t * dim; return vmin(t * mad(t, F(.0625f), F(1)) / (t + 1.f), F(1)) * (254.5f * 128); }

// ---- never more than three flashes a second, whatever a scene does and whatever song plays
// The picture is cut into 4 x 7 fields, and once more into 8 x 14. A flash: within 1/15 s a quarter of the large ones, or of the small ones,
// more gain a tenth of full light than lose as much. Three in the last second: until the first of them is a second old, the light is held
// just below the next one.
enum { SMALL = 112, FIELDS = SMALL + 28, FLASHES = 3 };         // the small ones, then the large ones
#define RISE .10f
#define SURE .0125f                                             // more than fields_() is off, against the pixels on the screen: .008 at most in a large field, .012 in a small one, one time in 10,000 more

static void glow_down(void *ctx, int y) {                       // the glow on the line above row y
    (void)ctx;
    for (int k = 0; k < 3; k++) for (int x = 0; x <= cols; x += 8) {
        f8 s = F(0);
        for (int i = 0; i < 11; i++) {                          // far_y is nearly nothing after that
            long up = (3 * (y - 1 - i) + k) * line + x, dn = (3 * (y + i) + k) * line + x;
            s = mad(_mm256_loadu_ps(far + up) + _mm256_loadu_ps(far + dn), F(far_y[i]), s);
            if (i < NEAR) s = mad(_mm256_loadu_ps(near + up) + _mm256_loadu_ps(near + dn), F(near_y[i]), s);
        }
        _mm256_storeu_ps(shine + (3 * y + k) * line + x, s);
    }
}

VEC float sum8(f8 a) { __m128 b = _mm_add_ps(_mm256_castps256_ps128(a), _mm256_extractf128_ps(a, 1)); b = _mm_hadd_ps(b, b); return _mm_cvtss_f32(_mm_hadd_ps(b, b)); }
static float fields_(float *v) {                                // light of the fields, 0..1, as the screen will show them with this `dim`; and of all together
    for (int y = 0; y < rows; y++) for (int x = 0; x < cols; x += 8) {      // of the cells
        const i8 g = _mm256_loadu_si256((i8 *)(letter + y * line + x));
        const f8 full = _mm256_i32gather_ps(inked[0], g, 4), thin = _mm256_i32gather_ps(inked[1], g, 4);
        f8 grey = F(0);
        for (int k = 0; k < 3; k++) {
            const long at = (3 * y + k) * line + x;
            const float *up = shine + at, *dn = up + 3 * line;
            f8 glow = (_mm256_loadu_ps(up) + _mm256_loadu_ps(up + 1) + _mm256_loadu_ps(dn) + _mm256_loadu_ps(dn + 1)) * .25f;
            f8 lo = _mm256_loadu_ps(paper + at) * 1.9f + glow, a = tone(lo) * (1 / 32640.f), b = tone(lo + _mm256_loadu_ps(ink + at) * 1.9f + glow) * (1 / 32640.f);
            const f8 cover = mad(full - thin, 2.f * a / (a + b + 1e-9f), thin);    // the edges of a letter: how much they give depends on the ground
            a = real(a); b = real(b);
            grey = mad(mad(b - a, cover, a), F(k == 0 ? .2126f : k == 1 ? .7152f : .0722f), grey);
        }
        _mm256_storeu_ps(greys + y * line + x, grey);
    }
    const float w = width / (8.f * cw), h = height / (14.f * ch);   // size of a small field in cells
    float all = 0;
    for (int f = 0; f < FIELDS; f++) {
        if (f < SMALL) {
            const float x0 = f % 8 * w, x1 = x0 + w, y0 = f / 8 * h, y1 = y0 + h;
            f8 sum = F(0);
            for (int y = (int)y0; y < y1 - .01f; y++) for (int x = (int)x0 & ~7; x < x1; x += 8) {
                const f8 i = steps8(x, 1), part = vmax(vmin(i + 1.f, F(x1)) - vmax(i, F(x0)), F(0)) * (min1(y + 1, y1) - max1(y, y0));    // of a cell in this field
                sum = mad(_mm256_loadu_ps(greys + y * line + x), part, sum);
            }
            v[f] = sum8(sum) / (w * h);
        } else {                                                // a large one is four small ones
            const float *a = v + (f - SMALL) / 4 * 16 + f % 4 * 2;
            v[f] = (a[0] + a[1] + a[8] + a[9]) / 4;
        }
        all += v[f];
    }
    return all;
}

float waited;                                                   // seconds since the last picture, by the clock of the computer; 0: test switches, as many as in the music
#define RISES(f) (up[f] < 2 && v[f] - lo[f] >= RISE - SURE && (up[f] < 1 || v[f] > hi[f]))
static void hold(float t) {
    static float when[2 * (FLASHES + FIELDS)];                  // three flashes of the small fields, three of the large ones; then when a field last rose or fell by a tenth
    static float lo[FIELDS], hi[FIELDS];                        // what a field was since then
    static signed char up[FIELDS];                              // 2: it rose. 1: perhaps; on the screen it may be a little less, and can still do it. -1: perhaps it fell
    static float was, before;                                   // second and light of the last picture
    float *const rose = when + 2 * FLASHES, *const fell = rose + FIELDS, v[FIELDS], light, since = t - was, real = waited;
    int flash;                                                  // 1: this picture is one in the small fields. 2: in the large ones
    if (!brake) brake = 1, since = -9;                          // the first picture of all: nothing was before
    dim = engine_light * brake;
    if (since == 0) return;                                     // paused
    if (real == 0) real = since < 0 || since > 1 ? .015f : since;
    if (since < 0 || since - real > .05f) {                     // a key, another song, the music begins again: what was a moment ago still is
        for (int i = 0; i < 2 * (FLASHES + FIELDS); i++) when[i] += since - real;
        since = real;
    }
    was = t;
    const int fast = since < .0145f;                            // more than 69 pictures a second: more chances to go over the limit
    float step = 1;
    // The light comes back slowly, or that would be a flash itself: by a tenth in 1/18 s, on every screen.
    for (brake = min1(1, brake * (1 + 1.8f * min1(since, .05f))); ; brake *= step) {
        int over = flash = 0;
        dim = engine_light * brake;
        light = fields_(v);
        for (int k = 0; k < 2; k++) {
            const int from = k * SMALL, quarter = k ? 7 : 28, to = from + 4 * quarter;
            const float *last = when + k * FLASHES;
            int fallen = 0, most = 0;                           // fields that lost light since the last flash, or perhaps lost again what it gave them
            for (int f = from; f < to; f++) fallen += fell[f] > last[FLASHES - 1] || (up[f] < 0 && rose[f] > last[FLASHES - 1] - .07f);
            const int same = t - last[FLASHES - 1] < .065f && fallen < quarter;    // the last flash is still coming up; longer than `ago`, or it would count twice
            for (float ago = .008f; ago < .07f; ago += .0185f) {    // what falls at the same time counts against it
                int n = 0;
                for (int f = from; f < to; f++) {
                    n += RISES(f) || t - rose[f] < ago;
                    n -= hi[f] - v[f] >= RISE + SURE && (!(up[f] & 1) || t - fell[f] < ago);
                }
                if (n > most) most = n;
            }
            if (same) continue;
            if (most >= quarter) flash |= 1 << k;
            if (t - last[0] < 1.06f && most >= quarter - quarter / 7 + fast) over = 1;    // three already: that was the last one for now
        }
        if (over && !(brake < .3f && light <= before)) {        // a black picture is worse than a flash
            if (step == 1) step = fast ? .774f : .9f;           // .774: five of the small steps at once
            continue;
        }
        if (step > .8f) break;
        brake /= step; step = .95f;                             // back again, and down in small steps
    }
    before = light;
    for (int k = 0; k < 2; k++) if (flash >> k & 1) {
        float *last = when + k * FLASHES;
        last[0] = last[1], last[1] = last[2], last[2] = t;
        // The next pictures come so soon that they still see this flash: what is gone again does not make another one
        if (fast) for (int f = k * SMALL; f < (k ? FIELDS : SMALL); f++) if (up[f] < 0) rose[f] = fell[f] = -9;
    }
    for (int f = 0; f < FIELDS; f++) {
        if (RISES(f)) {
            up[f] = 1; rose[f] = t; hi[f] = v[f];
            if (v[f] - lo[f] >= RISE + SURE) up[f] = 2, lo[f] = v[f];
        } else if (up[f] >= 0 && hi[f] - v[f] >= RISE - SURE) {
            if (up[f] == 1) fell[f] = -9; else fell[f] = t, lo[f] = v[f];
            up[f] = -1;
        }
        lo[f] = min1(lo[f], v[f]); hi[f] = max1(hi[f], v[f]);
    }
}

static void set_row(void *ctx, int y) {
    const Job *j = ctx;
    // For every cell: ground and letter colour at its four corners after the tone curve, as start and step of a line of pixels, above
    // (16 numbers: ground b g r 0, letter - ground b g r 0, step of the ground, step of letter - ground), and how all that changes to the lower edge.
    int16_t light[(cols + 1) * 32] __attribute__((aligned(64)));
    const uint8_t *face[cols + 1];
    const f8 step = F(1.f / cw);
    for (int x = 0; x < cols; x++) {
        const float *p = paper + 3 * y * line + x, *i = ink + 3 * y * line + x;
        const f8 ground = _mm256_setr_ps(p[2 * line], p[line], p[0], 0, p[2 * line], p[line], p[0], 0) * 1.9f;
        const f8 both_ = ground + _mm256_setr_ps(i[2 * line], i[line], i[0], 0, i[2 * line], i[line], i[0], 0) * 1.9f;
        i8 edge[2];
        for (int e = 0; e < 2; e++) {
            const float *r = shine + 3 * (y + e) * line + x, *g = r + line, *b = g + line;      // the glow along the upper and the lower edge of the row
            f8 glow = _mm256_setr_ps(b[0], g[0], r[0], 0, b[1], g[1], r[1], 0);     // left corner, right corner
            f8 lo = tone(ground + glow), hi = tone(both_ + glow + glow) - lo;
            f8 l0 = _mm256_permute2f128_ps(lo, lo, 0x00), l1 = (_mm256_permute2f128_ps(lo, lo, 0x11) - l0) * step;
            f8 h0 = _mm256_permute2f128_ps(hi, hi, 0x00), h1 = (_mm256_permute2f128_ps(hi, hi, 0x11) - h0) * step;
            l0 = mad(l1, F(.5f), l0); h0 = mad(h1, F(.5f), h0);
            edge[e] = _mm256_packs_epi32(_mm256_cvtps_epi32(_mm256_blend_ps(l0, l1, 0xf0)), _mm256_cvtps_epi32(_mm256_blend_ps(h0, h1, 0xf0)));
        }
        _mm256_store_si256((i8 *)(light + x * 32), edge[0]);
        _mm256_store_si256((i8 *)(light + x * 32 + 16), _mm256_sub_epi16(edge[1], edge[0]));
        face[x] = atlas + letter[y * line + x] * cw * ch;
    }

    int whole = width / cw, over = width - whole * cw, lines = height - y * ch < ch ? height - y * ch : ch;
    uint32_t *out = j->out + (size_t)y * ch * j->pitch;
    Set s = { out, (int64_t)j->pitch * 4, whole, cw / 4, lines, light, face, down, dither, y * ch };
    letters_set(&s);
    if (over) {                                                 // the last cell sticks out of the picture
        uint32_t cell[cw * ch];
        s.out = cell; s.pitch = cw * 4; s.cells = 1; s.light = light + whole * 32; s.letter = face + whole;
        letters_set(&s);
        for (int l = 0; l < lines; l++) for (int x = 0; x < over; x++) out[l * j->pitch + whole * cw + x] = cell[l * cw + x];
    }
}

void engine_draw(const Beat *beat, const Scene *scene, uint32_t *bgra, int pitch) {
    static const Scene *last;
    static float then;
    static int tick;
    // Letters may change thirty times a second, one half of the cells and then the other, however fast the screen is: that keeps the picture calm.
    int now_ = (int)(beat->t * 30);
    if (scene != last || beat->t < then || beat->t > then + .3f) fresh = 1;
    float cost[2 * rows];
    Job j = { beat, scene, bgra, pitch, now_ == tick ? -1 : now_ & 1, fresh, cost };
    last = scene; then = beat->t; tick = now_;

    double t0 = now();
    scene->frame(beat, cols, rows, (float)(cols * cw) / (rows * ch));
    double t1 = now();
    par_for(rows, light_and_choose, &j);
    par_for(rows + 1, glow_down, 0);
    hold(beat->t);
    double t2 = now();
    par_for(rows, set_row, &j);
    double t3 = now();
    fresh = 0;

    float a = 0, b = 1e-9f;                                     // both halves of the first pass ran on all cores: share its time between them
    for (int y = 0; y < rows; y++) a += cost[2 * y], b += cost[2 * y + 1];
    step_ms[0] = (float)((t1 - t0) + (t2 - t1) * a / (a + b)) * 1000;
    step_ms[1] = (float)(t2 - t1) * b / (a + b) * 1000;
    step_ms[2] = (float)(t3 - t2) * 1000;
}
