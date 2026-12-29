// scene_mirrors.c - 820 small mirrors hang in the air over black water, and on the last beat of every bar they are in the
// next figure: a burst, a ring, a cube, a knot, a ball, and into the ball we fly. A song has five others.
//
//   frame()   where every mirror is, how it is lit; then, on all cores, all of them as discs with a glow, and once more upside down
//   rows()    smoke in the sky, the water with everything in it
#include "stage.h"

enum { BARS = 4, MIRRORS = 820, FIGURES = 5, FOIL = 156, SAMPLES = 1 << 19, STRIP = 8, PAPER = 998 };
#define FALL 13.7f                                              // how fast a stroke dies away, a bar
static const float MID = 1.2122f, WATER = -.42f;
static float hue[12][4] = { {1,.16f,.50f}, {1,.40f,.12f}, {1,.64f,.18f}, {1,.84f,.40f}, {.10f,.92f,.90f}, {.16f,.64f,1}, {.56f,.28f,1},    // round about
    {1,.22f,.34f}, {1,.74f,.20f}, {.22f,.90f,1}, {.60f,.34f,1}, {1,.56f,.10f} };                                                          // the foil
static float smoke[4][4] = { {.30f,.08f,1}, {1,.06f,.46f}, {.50f,.04f,.90f}, {.50f,.04f,.90f} };       // red and blue may change places (engine_turned): no yellow then

typedef struct { float x, y, d, r, far, c[3]; } Disc;           // on the picture: where, how far away, radius, how far it glows, colour
static struct {
    float eye[3], right[3], up[3], ahead[3], c0[3], cx[3], cy[3], foc, mx, my, yaw, pitch, cr, sr;
    float kick, snare, beat;
    int w, h, line, cols, rows;
} S;
static struct {
    float p[FIGURES][MIRRORS][3], n[FIGURES][MIRRORS][3], foil[FOIL][5];
    float cloud[3][64 * 48 + 8];
} *T;
static Disc over_[MIRRORS], under_[MIRRORS];
typedef struct { float *r, *g, *b, *z; } Sheet;
static _Alignas(64) float ink[8][SAMPLES];
static Sheet above, below;

VEC float scatter(int i) { float x = i * .61803398875f; return x - floor1(x); }

// ------------------------------------------------------------------------------------------------ what the song decides
// Everything from -1 to 1, 0 in the built-in show: first what was heard in the song (OWN_BASS ..), then luck of the act.
//   much bass    large mirrors, the camera low          many strokes   more rays, faster turns
//   much melody  it tips over further                   quiet and loud parts far apart   they fly out wide
enum { TWIST = 5, LINE, ROW, WISHES };                          // how twisted a body is; above 0: they set out one after the other along the line; which figures
static float own_[WISHES];

// ------------------------------------------------------------------------------------------------ the figures
// A song has five of these, one for every bar: the last one closed all round, the others so many steps further in the list each.
//   RING   A from the middle, THICK, so many mirrors ROUND it; FLAT: the ring is a band, HALVES: with so many half turns
//   TUBE   the same round a closed line, A + B cos(Q u) from the middle and 1.4 B sin(Q u) deep, P times round
//   BODY   |x|^e + |y|^e + |z|^e = 1, e = E/10; 0: a cube. BALL, BURST. All three: BIG more, then so much HIGHer, WIDEr with the height, twisted (SCREW)
// Lengths in 1/100. Only what is one clear solid from every side: 820 mirrors on a thin line look like something else in every other picture.
enum { RING, TUBE, BODY, BALL, BURST, KINDS = 11 };             // a prime number: whatever the step, five different ones
enum { A = 1, THICK, ROUND, B, P, Q, FLAT, HALVES,      BIG = 1, E, HIGH, WIDE, SCREW };
static const signed char form[KINDS + 1][9] = {
    { BODY, -26, 80, 0, -45 },                  // a pyramid
    { RING, 100, 44, 14, 0, 0, 0, 85, 1 },      // a band with one side
    { BODY, -42, 80, 70, 0, 100 },              // a twisted pillar
    { BURST },
    { BODY, -20 },                              // a cube
    { BALL, 2 },                                // a ball
    { BODY, 32, 10 },                           // eight sides
    { BODY, 45, 10, -40 },                      // .. flat
    { BODY, 10, 10, 60 },                       // .. tall
    { BALL, 20, 0, -60 },                       // a lens
    { RING, 112, 34, 14 },                      // a ring
    { TUBE, 80, 17, 7, 40, 2, 3 },              // a knot, only in the built-in show
};

// The built-in show must not change by a hair: these are calls, so that no compiler makes one constant out of two.
ONCE float one_of(float many) { return 1.f / many; }
ONCE float angle(int many) { return one_of(many) * TAU; }
ONCE float half_way(int k) { return (k + .5f) * (1.f / 11); }

static void swing(float *v, float t) { const float c = cos1(t), s = sin1(t), x = v[0]; v[0] = x * c - v[2] * s; v[2] = v[2] * c + x * s; }

COLD void figure(const signed char *o, int j, float *p, float *n) {
    const int N = MIRRORS, kind = *o;
    float L[9];
    for (int k = 0; k < 9; k++) L[k] = o[k] * .01;
    if (kind <= TUBE) {
        const float a = TAU * (j + .5f) / N, h = a * o[HALVES] * .5f, v = j % o[ROUND] * angle(o[ROUND]), f = 1 - L[FLAT], deep = o[B] * -.014025f;
        float c[3] = { cos1(v), 0, sin1(v) * f }, m[3] = { cos1(v) * f, 0, sin1(v) }, at[3][3], t[3];        // the edge, and which way it looks
        swing(c, h); swing(m, h);
        if (kind == RING) {
            const float r = L[A] + L[THICK] * c[0];
            n[0] = m[0] * cos1(a); n[1] = m[0] * sin1(a); n[2] = m[2];
            p[0] = r * cos1(a); p[1] = r * sin1(a); p[2] = L[THICK] * c[2];
            return;
        }
        for (int k = 0; k < 3; k++) {
            const float u = a + (k - 1) * .01f, r = L[A] + L[B] * cos1(o[Q] * u), w = o[P] * u;
            at[k][0] = r * cos1(w) * 1.02f; at[k][1] = r * sin1(w) * 1.02f; at[k][2] = deep * sin1(o[Q] * u);
        }
        for (int k = 0; k < 3; k++) t[k] = at[2][k] - at[0][k];
        float l = 1 / sqrt1(t[0] * t[0] + t[1] * t[1] + t[2] * t[2]), l2 = 1 / sqrt1(t[0] * t[0] + t[1] * t[1] + 1e-12f);
        float x[3] = { t[1] * l2, -t[0] * l2, 0 }, y[3];        // across it; and across both
        for (int k = 0; k < 3; k++) t[k] *= l;
        for (int k = 0; k < 3; k++) y[k] = t[(k + 1) % 3] * x[(k + 2) % 3] - t[(k + 2) % 3] * x[(k + 1) % 3];
        for (int k = 0; k < 3; k++) n[k] = x[k] * m[0] + y[k] * m[2], p[k] = at[1][k] + L[THICK] * (x[k] * c[0] + y[k] * c[2]);
    } else {
        const float e = L[E] * 10;
        float s, y;
        if (kind == BODY) {                                     // 11 x 11 on every side
            const int m = 11, side = j % 6, at = j / 6 % (m * m), x = side / 2;
            n[x] = 1 - 2 * (side & 1); n[(x + 1) % 3] = n[(x + 2) % 3] = 0;
            p[x] = n[x]; p[(x + 1) % 3] = half_way(at % m) * 2 - 1; p[(x + 2) % 3] = half_way(at / m) * 2 - 1;
        } else {                                                // evenly all round; the rays hang a little
            const int rays = kind == BALL ? N : (int)(46 + 18 * own_[OWN_BUSY]), k = j % rays;
            const float half = kind == BALL ? .5f : 0, r = kind == BALL ? 1 : .25f + 1.25f * pow1((j / rays + .5f) * one_of(N / (float)rays), .8f);
            n[1] = 1 - (k + .5f) * (2.f / rays); s = sqrt1(1 - n[1] * n[1]);
            n[0] = cos1((k + half) * 2.39996323f) * s; n[2] = sin1((k + half) * 2.39996323f) * s;
            for (int i = 0; i < 3; i++) p[i] = n[i] * r;
            if (kind == BURST) p[1] -= .16f * pow1(r, 2.2f);
        }
        s = 1;
        if (e) {
            s = 0;
            for (int k = 0; k < 3; k++) {
                const float to = p[k] < 0 ? -1 : 1;
                y = p[k] * to; y /= 1 + (1 - y) / (e * e);      // evenly on it, not on the cube
                s += pow1(y, e); n[k] = pow1(y, e - 1) * to; p[k] = y * to;
            }
            s = pow1(s, -1 / e);
        }
        s *= 1 + L[BIG]; y = p[1] * s;
        const float w = (1 + L[WIDE] * y) * s, t = y * (L[SCREW] + .7f * own_[TWIST]);
        p[0] *= w; p[1] = y * (1 + L[HIGH]); p[2] *= w;
        swing(p, t), swing(n, t);
    }
}

COLD void make(void) {                                          // on one thread, when vary() has other answers than before
    for (int i = 0; i < WISHES; i++) own_[i] = vary(i < 5 ? i : OWN_ACT + 43 + i, -1, 1, 0);
    const int row = (int)(13.5f + 13.4f * own_[ROW]), last = 4 + row % 3, step = 2 + row / 3, kinds = own_[LINE] ? KINDS : 13;     // 13: then the second last is the knot
    for (int f = 0; f < FIGURES; f++) for (int j = 0; j < MIRRORS; j++)
        figure(form[(last + (FIGURES - 1 - f) * step) % kinds], j, T->p[f][j], T->n[f][j]);
    // Four of the six colours of the show. The smoke takes its green from none of them: the sky must not be green or brown.
    if (own_[LINE]) for (int i = 0; i < 12; i++) for (int k = 0; k < 3; k++) {
        hue[i][k] = tint[2 + i / 3][k];
        if (k != 1) smoke[i / 3][k] = hue[i][k] * .5f + k * .2f;
    }
}

COLD void init(void) {
    T = mem(sizeof *T);
    for (int j = 0; j < FOIL; j++) for (int k = 0; k < 5; k++) T->foil[j][k] = hash1(j, k + 60);
    static const int round_[3] = { 19, 41, 11 };     // the clouds come round again after so many
    for (int k = 0; k < 3; k++) for (int i = 0; i < 64 * 48; i++) T->cloud[k][i] = hash1(i % 64 % round_[k], i / 64 + 100 * k);
    above = (Sheet){ ink[0], ink[1], ink[2], ink[3] }; below = (Sheet){ ink[4], ink[5], ink[6], ink[7] };
}

// ------------------------------------------------------------------------------------------------ the camera
static const float key[6][6] = { // bar, round it, up, away, where it looks, how it leans
    {0,-.6f,.02f,4.0f,.85f,.08f}, {1,.1f,.10f,4.4f,.88f,0}, {2,.8f,.04f,3.9f,.92f,-.05f}, {3,1.5f,.12f,4.2f,.90f,.04f}, {3.75f,2.0f,.04f,3.7f,1.0f,0}, {4,2.15f,0,1.3f,1.12f,.20f} };

static float slope(int i, int k) {                              // smooth through the keys, still where it turns back
    if (i < 1 || i > 3) return 0;
    float h0 = key[i][0] - key[i - 1][0], h1 = key[i + 1][0] - key[i][0], a = (key[i][k] - key[i - 1][k]) / h0, b = (key[i + 1][k] - key[i][k]) / h1;
    return a * b < 0 ? 0 : (a * h1 + b * h0) / (h0 + h1);
}
static float wander(float t, float seed) { return (sin1(t + seed * 1.7f) + .6f * sin1(t * 2.3f + seed * 4.1f) + .3f * sin1(t * 4.9f + seed * 2.9f)) / 1.6f; }

COLD void camera_(float b) {
    int i = 0;
    while (i < 4 && b >= key[i + 1][0]) i++;
    float v[6], h = key[i + 1][0] - key[i][0], u = min1(1, (b - key[i][0]) / h), t = b * 1.3714f;
    for (int k = 1; k < 6; k++) {
        float p = key[i][k], q = key[i + 1][k], u2 = u * u, u3 = u2 * u;
        v[k] = i == 4 ? p + (q - p) * u3 : (2 * u3 - 3 * u2 + 1) * p + (u3 - 2 * u2 + u) * h * slope(i, k) + (3 * u2 - 2 * u3) * q + (u3 - u2) * h * slope(i + 1, k);
    }
    S.yaw = v[1] + .022f * wander(t * .55f, 1); S.pitch = v[2] + .010f * wander(t * .6f, 2) - .25f * own_[OWN_BASS];
    float roll = v[5] + .008f * wander(t * .7f, 3), cy = cos1(S.yaw), sy = sin1(S.yaw), cp = cos1(S.pitch), sp = sin1(S.pitch), wide = smooth1(2.3f, 3.4f, v[3]);
    float r[3] = { cy, 0, sy }, up[3] = { sp * sy, cp, -sp * cy };
    S.cr = cos1(roll); S.sr = sin1(roll);
    S.foc = (S.w < S.h ? S.w * 1.3056f : S.h * 1.12f) * (1 + .14f * wide);
    S.mx = S.w * .5f; S.my = S.h * (.485f + .045f * wide);
    for (int k = 0; k < 3; k++) {
        S.ahead[k] = k == 0 ? sy * cp : k == 1 ? -sp : -cy * cp;
        S.eye[k] = -S.ahead[k] * v[3] + (k == 1 ? v[4] * 1.136f : 0);
        S.right[k] = r[k] * S.cr - up[k] * S.sr; S.up[k] = up[k] * S.cr + r[k] * S.sr;
        S.cx[k] = S.right[k] / S.foc; S.cy[k] = -S.up[k] / S.foc;
        S.c0[k] = S.ahead[k] + S.cx[k] * (.5f - S.mx) + S.cy[k] * (.5f - S.my);
    }
}

ONCE Disc disc(float x, float y, float z, float size) {
    float q[3] = { x - S.eye[0], y - S.eye[1], z - S.eye[2] }, d = 0, a = 0, b = 0;
    for (int k = 0; k < 3; k++) d += q[k] * S.ahead[k], a += q[k] * S.right[k], b += q[k] * S.up[k];
    if (d < .3f) return (Disc){ .d = 1e9f, .y = -1e6f };
    float f = S.foc / d, r = max1(1.1f, size * f);
    return (Disc){ .x = S.mx + a * f - .5f, .y = S.my - b * f - .5f, .d = d, .r = r, .far = 2.5f * r };
}

// ------------------------------------------------------------------------------------------------ discs, a strip of rows at a time
static void strip(const Disc *list, Sheet s, int y0, int y1) {
    for (long i = (long)y0 * S.line; i < (long)y1 * S.line; i += 8) {
        _mm256_store_ps(s.r + i, F(0)); _mm256_store_ps(s.g + i, F(0)); _mm256_store_ps(s.b + i, F(0)); _mm256_store_ps(s.z + i, F(1000));
    }
    for (int glow = 0; glow < 2; glow++) for (int j = 0; j < MIRRORS; j++) {
        const Disc *o = list + j;
        const float far = glow ? o->far : o->r;
        if (o->y + far < y0 || o->y - far >= y1 || o->x + far < 0 || o->x - far >= S.w) continue;
        int xa = (int)max1(0, o->x - far) & ~7, xb = (int)min1(S.w - 1, o->x + far), ya = (int)max1(y0, o->y - far), yb = (int)min1(y1 - 1, o->y + far);
        const f8 r2 = F(o->r * o->r), one = F(1 / (o->r * o->r)), d = F(o->d), wide = F(1 / (o->far - o->r)), f2 = F(o->far * o->far);
        for (int y = ya; y <= yb; y++) for (int x = xa; x <= xb; x += 8) {
            const long i = (long)y * S.line + x;
            f8 a = steps8(x - o->x, 1), q = a * a + (y - o->y) * (y - o->y), z = _mm256_load_ps(s.z + i), k, m;
            if (!glow) {
                m = both(lt(q, r2), lt(d, z));
                if (!any(m)) continue;
                k = 1.61f - .746f * q * one;
                _mm256_store_ps(s.z + i, sel(m, d, z));
                _mm256_store_ps(s.r + i, sel(m, k * o->c[0], _mm256_load_ps(s.r + i)));
                _mm256_store_ps(s.g + i, sel(m, k * o->c[1], _mm256_load_ps(s.g + i)));
                _mm256_store_ps(s.b + i, sel(m, k * o->c[2], _mm256_load_ps(s.b + i)));
                continue;
            }
            m = both(both(lt(q, f2), gt(q, r2)), lt(d, z + .25f));
            if (!any(m)) continue;
            k = 1.f - (vsqrt(q) - o->r) * wide;
            k = keep(m, k * k * sel(lt(z, F(999)), F(.21f), F(.42f)));
            _mm256_store_ps(s.r + i, mad(k, F(o->c[0]), _mm256_load_ps(s.r + i)));
            _mm256_store_ps(s.g + i, mad(k, F(o->c[1]), _mm256_load_ps(s.g + i)));
            _mm256_store_ps(s.b + i, mad(k, F(o->c[2]), _mm256_load_ps(s.b + i)));
        }
    }
}
static void strips(void *ctx, int i) {
    (void)ctx;
    const int n = (S.h + STRIP - 1) / STRIP, y0 = i % n * STRIP;
    strip(i < n ? over_ : under_, i < n ? above : below, y0, y0 + STRIP < S.h ? y0 + STRIP : S.h);
}

// Scraps of foil, tumbling down through the picture: broad when they face us, a line when they do not, a glint now and then.
COLD void scraps(float beat) {
    const float ph = beat * .10f;
    for (int j = 0; j < FOIL; j++) {
        const float *o = T->foil[j], r0 = o[3], r1 = o[4];
        float y = o[1] * 5.2f - ph * (.55f + .7f * r0);
        y = y - 5.2f * floor1(y / 5.2f) - .8f;
        Disc d = disc(o[0] * 8 - 4 + .16f * sin1(ph * 2.6f + r1 * 40), y, o[2] * 6.2f - 3.2f, 0);
        if (d.d < .45f || d.d > 1e6f) continue;
        float turn = ph * (5 + 7 * r1) + r0 * 60, f = cos1(turn), k = S.foc / d.d, size = (.030f + .022f * r0) * k, w = max1(.25f, min1(1.05f, 2.4f / d.d));
        float thin = max1(.6f, size * 1.35f * (f < 0 ? -f : f)), glint = max1(0, cos1(turn + 1.1f)), e = w * (.35f + .75f * (f < 0 ? -f : f));
        glint = pow1(glint, 24) * 1.3f * w;
        float ca = cos1(r1 * 40 + turn * .13f), sa = sin1(r1 * 40 + turn * .13f);
        const float *c = hue[7 + (int)(r1 * 97) % 5];
        int h = (int)min1(24, max1(size, thin) * .75f + 1);
        for (int yy = (int)d.y - h; yy <= (int)d.y + h + 1; yy++) for (int xx = (int)d.x - h; xx <= (int)d.x + h + 1; xx++) {
            if (xx < 0 || yy < 0 || xx >= S.w || yy >= S.h) continue;
            long i = (long)yy * S.line + xx;
            float a = xx - d.x, b = yy - d.y, u = ca * a + sa * b, v = ca * b - sa * a;
            if (u > max1(.5f, size * .5f) || -u > max1(.5f, size * .5f) || v > max1(.5f, thin * .5f) || -v > max1(.5f, thin * .5f) || d.d >= above.z[i]) continue;
            above.r[i] = c[0] * e + glint; above.g[i] = c[1] * e + glint; above.b[i] = c[2] * e + glint; above.z[i] = PAPER;
        }
    }
}

COLD void frame(const Beat *q, int cols, int rows, float aspect) {
    (void)aspect;
    const float b = min1(q->k * BARS, BARS), beat = 352 + b * 4, in = b * 4;
    const Drums *d = stage_drums(q, BARS);
    S.cols = cols; S.rows = rows; S.w = cols * 3; S.h = rows * 5; S.line = (S.w + 15) & ~15;
    if (S.h > SAMPLES / S.line) S.h = SAMPLES / S.line;
    static int is = -1;
    if (is != made) is = made, make();
    camera_(b);
    S.kick = hit(&d->kick, b, FALL); S.snare = hit(&d->snare, b, FALL * .83f); S.beat = beat;

    // How far it has turned: steadily, faster after every kick and whenever a figure is there.
    float near = 0, turn = in, step[FIGURES];
    for (int i = 0; i < d->kick.n; i++) if (d->kick.at[i] >= 0) turn += .379f * (1 - exp1((d->kick.at[i] - b) * (4 / .758f)));
    for (int i = 0; i < FIGURES - 1; i++) {
        float x = in - (3 + 4 * i);
        if (x >= 0) near = exp1(-x / .55f), turn += 1.76f * (1 - near);
        step[i] = x + .98f;                                     // it sets out nearly a beat before
    }
    turn *= .55f + .2f * own_[OWN_BUSY];
    const float t = (.42f + .4f * own_[OWN_LEAD]) * sin1(beat * PI / 8 + .6f), ca = cos1(turn), sa = sin1(turn), ct = cos1(t), st = sin1(t);
    const float size = (1 + .10f * S.kick + .16f * near) * ease1(in / .9f), cy = cos1(S.yaw), sy = sin1(S.yaw);
    const float sun[3] = { cy * -.42f - sy * .66f, .62f, sy * -.42f + cy * .66f };
    const float wide = .030f + .006f * own_[OWN_BASS];
    for (int j = 0; j < MIRRORS; j++) {
        float p[3], n[3], tw = scatter(j) * TAU, late = own_[LINE] > 0 ? j * (1.f / MIRRORS) : scatter(j), l = 0;
        for (int k = 0; k < 3; k++) p[k] = T->p[0][j][k], n[k] = T->n[0][j][k];
        for (int i = 0; i < FIGURES - 1; i++) {
            float u = (step[i] - late * .40f) * (1 / .594f);
            if (u <= 0) break;
            u = min1(u, 1);
            float e = u * u * (3 - 2 * u), s = sin1(tw * 5), out = 1 + (.55f + .4f * own_[OWN_WIDE]) * sin1(PI * u) * (.4f + .6f * s * s);
            for (int k = 0; k < 3; k++) p[k] = mix1(p[k], T->p[i + 1][j][k], e) * out, n[k] = mix1(n[k], T->n[i + 1][j][k], e);
        }
        for (int k = 0; k < 3; k++) l += n[k] * n[k];
        l = 1 / sqrt1(l + 1e-9f);
        float y = ct * p[1] - st * p[2], z = st * p[1] + ct * p[2], x = p[0], ny = (ct * n[1] - st * n[2]) * l, nz = (st * n[1] + ct * n[2]) * l, nx = n[0] * l;
        p[0] = (ca * x - sa * z) * size; p[1] = y * size + MID; p[2] = (sa * x + ca * z) * size;
        n[0] = ca * nx - sa * nz; n[1] = ny; n[2] = sa * nx + ca * nz;

        // What it catches: all colours round about, white where the lamp stands, and now and then a flash.
        float g = max1(0, n[0] * sun[0] + n[1] * sun[1] + n[2] * sun[2]), h = (atan1(n[2], n[0]) * (1 / TAU) + .5f * n[1] + beat / 16) * 7, f = floor1(h), fl = max1(0, sin1(beat * 5.1f + tw * 11));
        int c = (int)f % 7;
        f = h - f; f = f * f * (3 - 2 * f);
        float g2 = g * g, g4 = g2 * g2, f3 = fl * fl * fl, f6 = f3 * f3, f12 = f6 * f6, white = g4 * g4 * g4 * g2 * 2.2f + f12 * f12 * 1.6f, e = .42f + .75f * g + .7f * near + .35f * S.snare;
        over_[j] = disc(p[0], p[1], p[2], wide);
        under_[j] = disc(p[0], 2 * WATER - p[1], p[2], wide);
        for (int k = 0; k < 3; k++) over_[j].c[k] = under_[j].c[k] = mix1(hue[c < 0 ? c + 7 : c][k], hue[(c < 0 ? c + 7 : c + 1) % 7][k], f) * e + white * (k == 2 ? 1.1f : 1.05f);
    }

    par_for(2 * ((S.h + STRIP - 1) / STRIP), strips, 0);
    scraps(beat);
}

// ------------------------------------------------------------------------------------------------ the sky and the water
VEC f8 cloud(int k, f8 x, f8 y, float period) {
    f8 i = vfloor(x), j = vfloor(y), u = x - i, v = y - j;
    u = u * u * (3.f - 2.f * u); v = v * v * (3.f - 2.f * v);
    f8 a = i - period * vfloor(i * (1 / period)), c = (i + 1.f) - period * vfloor((i + 1.f) * (1 / period));
    f8 row = (j + 16.f) * 64.f;
    i8 p = _mm256_cvtps_epi32(row + a), q = _mm256_cvtps_epi32(row + c);
    const float *t = T->cloud[k];
    return vmix(vmix(_mm256_i32gather_ps(t, p, 4), _mm256_i32gather_ps(t, q, 4), u), vmix(_mm256_i32gather_ps(t + 64, p, 4), _mm256_i32gather_ps(t + 64, q, 4), u), v);
}
// Coloured smoke that drifts along; thick at the edge of the picture (rim 1), black in the middle.
ONCE v3 haze(f8 az, f8 el, f8 rim) {
    const float ph = S.beat * .07f;
    f8 q = cloud(0, az * 3.0239f + ph * .5f, el * 3.3f - ph * .35f, 19) * .64f + cloud(1, az * 6.5254f - ph * .8f, el * 7.1f + ph * .4f, 41) * .36f;
    f8 a = .54f - .17f * rim, x = clamp01((q - a) / (.90f - .16f * rim - a));
    q = x * x * (3.f - 2.f * x) * (.10f + .90f * rim * rim);
    f8 w = vmax(cloud(2, az * 1.7507f - ph * .3f, el * 1.5f + ph * .2f, 11) * 2.2f - .1f, F(0)), n = keep(gt(w, F(1)), F(1));
    w = smooth(F(.25f), F(.75f), w - n);
    i8 c = _mm256_cvtps_epi32(n);
    return mul3(mix3(pick3(smoke, c), pick3(smoke, _mm256_add_epi32(c, I(1))), w), q);
}

VEC v3 far_off(v3 c, f8 k) {                                    // k: how much of it is still seen
    return V(vmix(F(.050f), c.x, k), vmix(F(.018f), c.y, k), vmix(F(.110f), c.z, k));
}

// Black water, and in it everything there is, broken by the ripples.
ONCE v3 water(v3 p, v3 d, f8 t, f8 x, f8 y) {
    const float w = S.beat * .34f;
    f8 a = .030f * vsin(p.x * 9.1f + w * 5) + .024f * vsin(p.z * 14.3f - w * 7 + p.x * 3.f) + .018f * vsin((p.x + p.z) * 23.f + w * 9);
    f8 b = .034f * vsin(p.z * 8.3f - w * 4) + .026f * vsin(p.x * 15.7f + w * 6 - p.z * 4.f);
    f8 q = 2.f * (d.x * a + d.y + d.z * b);
    v3 e = V(d.x - q * a, vmax(d.y - q, F(.012f)), d.z - q * b), c;
    f8 l = vsqrt(dot3(d, d)), steep = -d.y / l;
    c = mul3(V1(.050f, .018f, .110f), vexp(e.y * -3.f) * .68f * (.55f + .45f * smooth(F(0), F(.5f), 1.f - steep)));
    v3 s = haze(vatan2(e.x, -e.z), vasin(clamp01(e.y / l)), smooth(F(.30f), F(.92f), vabs(2.f * (y + .5f) * (1.f / S.h) - 1.f)));
    f8 k = F(.40f * (.80f + .25f * S.kick + .20f * S.snare)), fine = S.foc / t;
    c = V(c.x + s.x * k, c.y + s.y * k, c.z + s.z * k);
    // What hangs over it comes back in slices that slide to and fro, level with the horizon however the camera leans.
    a = (.036f * vsin(p.z * 13.f - w * 7 + p.x * .8f) + .020f * vsin(p.z * 29.f + w * 11)) * fine * 1.15f;
    b = .020f * vsin(p.z * 8.3f - w * 4 + p.x * 2.f) * fine * .8f;
    f8 u = vmin(vmax(vround(x + S.cr * a - S.sr * b), F(0)), F(S.w - 1)), v = vmin(vmax(vround(y - S.sr * a - S.cr * b), F(0)), F(S.h - 1));
    i8 at = _mm256_add_epi32(_mm256_mullo_epi32(_mm256_cvtps_epi32(v), I(S.line)), _mm256_cvtps_epi32(u));
    return V(mad(_mm256_i32gather_ps(below.r, at, 4), F(.70f), c.x), mad(_mm256_i32gather_ps(below.g, at, 4), F(.70f), c.y), mad(_mm256_i32gather_ps(below.b, at, 4), F(.70f), c.z));
}

static void rows(const Beat *beat, Field *o, int y0, int y1) {
    (void)beat;
    const int line = S.line;
    if (row_len(o) != line) return;
    const v3 eye = V1(S.eye[0], S.eye[1], S.eye[2]);
    for (int y = y0; y < y1 && y < S.h; y++) {
        const float gy = y / 5 + .5f, edge = 2 * gy / S.rows - 1;
        for (int x = 0; x < line; x += 8) {
            const long i = (long)y * line + x;
            f8 a = steps8(x, 1), z, m = F(M_SKY);
            v3 d = V(mad(a, F(S.cx[0]), F(S.c0[0] + S.cy[0] * y)), mad(a, F(S.cx[1]), F(S.c0[1] + S.cy[1] * y)), mad(a, F(S.cx[2]), F(S.c0[2] + S.cy[2] * y))), c = V1(0, 0, 0);
            f8 lamp = _mm256_load_ps(above.z + i), solid = lt(lamp, F(999));
            if (any(solid) != 255) {
                f8 dn = lt(d.y, F(-1e-5f)), ground = sel(dn, (WATER - S.eye[1]) / vmin(d.y, F(-1e-5f)), F(1e9f)), far = vmin(ground, F(34));
                f8 wet = lt(ground, F(34)), sky = gt(ground, F(33.9f));
                if (any(sky)) {                                 // one colour for every cell
                    f8 g = vfloor((a + .01f) * (1 / 3.f)) + .5f, X = g * 3.f - S.mx, Y = F(S.my - gy * 5), u = S.cr * X + S.sr * Y, v = S.cr * Y - S.sr * X;
                    f8 el = vatan2(v, vsqrt(u * u + S.foc * S.foc)) - S.pitch, az = S.yaw + vatan2(u, F(S.foc));
                    f8 q = (.92f + 2.f * vexp(vabs(el + .06f) * -3.4f)) * (1.f - .22f * smooth(F(.1f), F(1.2f), el)) * (1 + .20f * S.kick) * (1.f + .13f * vsin(az * 3.f + 1.7f * vsin(el * 2.3f + .4f)));
                    v3 s = haze(az, el, smooth(F(.30f), F(.92f), vmax(F(edge < 0 ? -edge : edge), .9f * vabs(g * (2.f / S.cols) - 1.f))));
                    f8 k = F(.40f * (.85f + .30f * S.kick + .25f * S.snare));
                    c = V(.017f * q + s.x * k, .008f * q + s.y * k, .042f * q + s.z * k);
                }
                if (any(wet)) {
                    f8 k = vexp(far * -.055f);
                    c = sel3(wet, mul3(far_off(water(along(eye, d, far), d, far, a, F(y)), k), F(1.25f)), c);
                    m = sel(wet, F(M_WIRE), m);
                }
            }
            f8 lr = _mm256_load_ps(above.r + i), lg = _mm256_load_ps(above.g + i), lb = _mm256_load_ps(above.b + i);
            c = V(sel(solid, lr, c.x + lr), sel(solid, lg, c.y + lg), sel(solid, lb, c.z + lb));
            // foil has no distance: plain coloured paper
            f8 lit = lt(lamp, F(PAPER - 1));
            z = keep(lit, lamp); m = sel(lit, F(M_LAMP), m);
            f8 grey = (c.x * .3f + c.y * .59f + c.z * .11f) * -.495f;                          // stronger colours than they are
            _mm256_store_ps(o->r + i, vmax(F(0), mad(c.x, F(1.495f), grey * .30f)));
            _mm256_store_ps(o->g + i, vmax(F(0), mad(c.y, F(1.495f), grey * .95f)));
            _mm256_store_ps(o->b + i, vmax(F(0), mad(c.z, F(1.495f), grey * 1.75f)));
            _mm256_store_ps(o->z + i, z);
            _mm256_store_ps(o->m + i, m);
        }
    }
}

const Scene scene_mirrors = { "mirrors", BARS, init, frame, rows };
