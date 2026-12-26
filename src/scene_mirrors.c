// scene_mirrors.c - 820 small mirrors hang in the air over black water, a town across it: a burst, and on the last beat of every bar
// they are in the next figure: a ring, a cube, a knot, a ball, and into the ball we fly.
//
//   frame()   where every mirror is, how it is lit; then, on all cores, all of them as discs with a glow, and once more upside down
//   rows()    smoke in the sky, houses with their windows (one ray a sample, from block to block), the water with everything in it
#include "stage.h"

enum { BARS = 4, MIRRORS = 820, FIGURES = 5, FOIL = 156, SAMPLES = 1 << 19, STRIP = 8, PAPER = 998, HALF = 32, BLOCKS = 2 * HALF };
#define FALL 13.7f                                              // how fast a stroke dies away, a bar
static const float MID = 1.2122f, WATER = -.42f, SHORE = 7.25f, BLOCK = 1.35f, IN = .13f, TALL = 1.30f;
static const float hue[7][4] = { {1,.16f,.50f}, {1,.40f,.12f}, {1,.64f,.18f}, {1,.84f,.40f}, {.10f,.92f,.90f}, {.16f,.64f,1}, {.56f,.28f,1} };
static const float foil[5][3] = { {1,.22f,.34f}, {1,.74f,.20f}, {.22f,.90f,1}, {.60f,.34f,1}, {1,.56f,.10f} };
static const float neon[4][4] = { {1,.18f,.38f}, {1,.64f,.18f}, {.14f,.80f,1}, {.52f,.28f,1} };
static const float smoke[4][4] = { {.30f,.08f,1}, {1,.06f,.46f}, {.04f,.46f,1}, {.04f,.46f,1} };

typedef struct { float x, y, d, r, far, c[3]; } Disc;           // on the picture: where, how far away, radius, how far it glows, colour
static struct {
    float eye[3], right[3], up[3], ahead[3], c0[3], cx[3], cy[3], foc, mx, my, yaw, pitch, cr, sr;
    float kick, snare, beat, top;
    int w, h, line, cols, rows;
} S;
static struct {
    float p[FIGURES][MIRRORS][3], n[FIGURES][MIRRORS][3], foil[FOIL][5];
    float tall[BLOCKS * BLOCKS + 8], high[BLOCKS * BLOCKS + 8], who[BLOCKS * BLOCKS + 8], band[BLOCKS * BLOCKS];
    float cloud[3][64 * 32 + 8];
} *T;
static Disc over_[MIRRORS], under_[MIRRORS];
typedef struct { float *r, *g, *b, *z; } Sheet;
static _Alignas(64) float ink[8][SAMPLES];
static Sheet above, below;

// The noise of the film, bit for bit, so that it is the same town and the same smoke: sin() of a large number, the digits far behind the point.
COLD float digits(double a, double b, double c) {
    double x = a * 12.9898 + b * 78.233 + c * 37.719, n = (double)(long)(x * .15915494309189535 + (x < 0 ? -.5 : .5));
    x -= n * 6.283185307179586;
    double s = 0, t = x;
    for (int i = 1; i < 26; i += 2) s += t, t *= -x * x / ((i + 1) * (i + 2));
    s *= 43758.5453;
    n = (double)(long)s;
    return (float)(s - (n > s ? n - 1 : n));
}
VEC float scatter(int i) { float x = i * .61803398875f; return x - floor1(x); }

// ------------------------------------------------------------------------------------------------ the five figures
COLD void figure(int f, int j, float *p, float *n) {
    const int N = MIRRORS;
    const float gold = (j + .5f) * 2.39996323f, a = TAU * (j + .5f) / N;
    float s = 1;
    if (f == 4) {                                               // a ball
        n[1] = 1 - 2 * (j + .5f) / N; s = sqrt1(1 - n[1] * n[1]);
        n[0] = cos1(gold) * s; n[2] = sin1(gold) * s;
        for (int k = 0; k < 3; k++) p[k] = n[k] * 1.02f;
    } else if (f == 0) {                                        // a burst of 46 rays, that hang a little
        int k = j % 46;
        n[1] = 1 - 2 * (k + .5f) / 46; s = sqrt1(1 - n[1] * n[1]);
        n[0] = cos1(k * 2.39996323f) * s; n[2] = sin1(k * 2.39996323f) * s;
        float r = .25f + 1.25f * pow1((j / 46 + .5f) / (N / 46.f), .8f);
        for (int i = 0; i < 3; i++) p[i] = n[i] * r;
        p[1] -= .16f * pow1(r, 2.2f);
    } else if (f == 1) {                                        // a ring, 14 mirrors round it
        float v = TAU * (j % 14) / 14, c = cos1(v), r = 1.12f + .34f * c;
        n[0] = c * cos1(a); n[1] = c * sin1(a); n[2] = sin1(v);
        p[0] = r * cos1(a); p[1] = r * sin1(a); p[2] = .34f * n[2];
    } else if (f == 2) {                                        // a cube, 11 x 11 on every side
        int m = 11, side = j % 6, w = j / 6 % (m * m), x = side / 2;
        n[x] = 1 - 2 * (side & 1);
        p[x] = n[x] * .80f; p[(x + 1) % 3] = ((w % m + .5f) / m * 2 - 1) * .80f; p[(x + 2) % 3] = ((w / m + .5f) / m * 2 - 1) * .80f;
    } else {                                                    // a knot, 7 round it
        float at[3][3], t[3], v = TAU * (j % 7) / 7;
        for (int k = 0; k < 3; k++) {
            float u = a + (k - 1) * .01f, r = .80f + .40f * cos1(3 * u);
            at[k][0] = r * cos1(2 * u) * 1.02f; at[k][1] = r * sin1(2 * u) * 1.02f; at[k][2] = -.561f * sin1(3 * u);
        }
        for (int k = 0; k < 3; k++) t[k] = at[2][k] - at[0][k];
        float l = 1 / sqrt1(t[0] * t[0] + t[1] * t[1] + t[2] * t[2]), l2 = 1 / sqrt1(t[0] * t[0] + t[1] * t[1] + 1e-12f);
        float x[3] = { t[1] * l2, -t[0] * l2, 0 }, y[3];        // across it; and across both
        for (int k = 0; k < 3; k++) t[k] *= l;
        for (int k = 0; k < 3; k++) y[k] = t[(k + 1) % 3] * x[(k + 2) % 3] - t[(k + 2) % 3] * x[(k + 1) % 3];
        for (int k = 0; k < 3; k++) n[k] = x[k] * cos1(v) + y[k] * sin1(v), p[k] = at[1][k] + .17f * n[k];
    }
}

COLD void init(void) {
    T = mem(sizeof *T);
    for (int f = 0; f < FIGURES; f++) for (int j = 0; j < MIRRORS; j++) figure(f, j, T->p[f][j], T->n[f][j]);
    for (int j = 0; j < FOIL; j++) for (int k = 0; k < 5; k++) T->foil[j][k] = hash1(j, k + 60);
    for (int i = 0; i < BLOCKS * BLOCKS; i++) {                 // the town: a few towers over many houses, none of them in the harbour
        int x = i % BLOCKS - HALF, z = i / BLOCKS - HALF;
        float r = sqrt1((x + .5f) * (x + .5f) + (z + .5f) * (z + .5f)) * BLOCK, q = digits(x, z, 1), q2 = q * q;
        T->tall[i] = r < 7.6f ? 0 : (.35f + q + 3.4f * q2 * q2 * q2 * q) * TALL * (.55f + .45f * smooth1(7.6f, 11.1f, r)) * (1 - .55f * smooth1(9, 20, r));
        T->who[i] = digits(x, z, 2);
        T->band[i] = digits(x, z, 5);
    }
    static const int round_[3] = { 19, 41, 11 }, seed[3] = { 5, 6, 8 };     // the clouds come round again after so many
    for (int k = 0; k < 3; k++) for (int i = 0; i < 64 * 32; i++) T->cloud[k][i] = digits(i % 64 % round_[k], i / 64 - 16, seed[k]);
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
    S.yaw = v[1] + .022f * wander(t * .55f, 1); S.pitch = v[2] + .010f * wander(t * .6f, 2);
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
        const float *c = foil[(int)(r1 * 97) % 5];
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
    turn *= .55f;
    const float t = .42f * sin1(beat * PI / 8 + .6f), ca = cos1(turn), sa = sin1(turn), ct = cos1(t), st = sin1(t);
    const float size = (1 + .10f * S.kick + .16f * near) * ease1(in / .9f), cy = cos1(S.yaw), sy = sin1(S.yaw);
    const float sun[3] = { cy * -.42f - sy * .66f, .62f, sy * -.42f + cy * .66f };
    for (int j = 0; j < MIRRORS; j++) {
        float p[3], n[3], late = scatter(j), tw = late * TAU, l = 0;
        for (int k = 0; k < 3; k++) p[k] = T->p[0][j][k], n[k] = T->n[0][j][k];
        for (int i = 0; i < FIGURES - 1; i++) {
            float u = (step[i] - late * .40f) * (1 / .594f);
            if (u <= 0) break;
            u = min1(u, 1);
            float e = u * u * (3 - 2 * u), s = sin1(tw * 5), out = 1 + .55f * sin1(PI * u) * (.4f + .6f * s * s);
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
        over_[j] = disc(p[0], p[1], p[2], .030f);
        under_[j] = disc(p[0], 2 * WATER - p[1], p[2], .030f);
        for (int k = 0; k < 3; k++) over_[j].c[k] = under_[j].c[k] = mix1(hue[c < 0 ? c + 7 : c][k], hue[(c < 0 ? c + 7 : c + 1) % 7][k], f) * e + white * (k == 2 ? 1.1f : 1.05f);
    }

    // The houses dance a little, each to its own part of the music.
    const float level[5] = { q->low, q->mid, q->lead, q->high, q->high };
    S.top = 0;
    for (int i = 0; i < BLOCKS * BLOCKS; i++) {
        float a = T->band[i] * 4, v;
        int k = (int)a;
        v = mix1(level[k], level[k + 1 > 4 ? 4 : k + 1], a - k);
        T->high[i] = T->tall[i] * (1 + .35f * (v * v * .6f - .25f)) + (T->tall[i] > 0 ? 0 : -9);
        S.top = max1(S.top, T->high[i]);
    }
    par_for(2 * ((S.h + STRIP - 1) / STRIP), strips, 0);
    scraps(beat);
}

// ------------------------------------------------------------------------------------------------ the sky and the town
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

// The first house on the way: which side of it (0 none, 1 and 2 walls, 3 the roof), how far, which block.
typedef struct { f8 face, t; i8 no; f8 x, z, top; } House;
ONCE House walk(v3 o, v3 d, f8 far) {
    const f8 tiny = F(1e-6f);
    f8 dx = sel(lt(vabs(d.x), tiny), tiny, d.x), dz = sel(lt(vabs(d.z), tiny), tiny, d.z), ix = 1.f / dx, iz = 1.f / dz;
    // no houses in the harbour: start at its edge
    f8 aa = d.x * d.x + d.z * d.z, bb = o.x * d.x + o.z * d.z, cc = o.x * o.x + o.z * o.z - 6.6f * 6.6f;
    f8 t = vmax(F(0), (vsqrt(bb * bb - aa * cc) - bb) / vmax(aa, tiny));
    f8 x = vfloor(mad(d.x, t, o.x) * (1 / BLOCK)), z = vfloor(mad(d.z, t, o.z) * (1 / BLOCK)), right = gt(dx, F(0)), back = gt(dz, F(0));
    f8 sx = sel(right, F(1), F(-1)), sz = sel(back, F(1), F(-1));
    f8 tx = ((x + keep(right, F(1))) * BLOCK - o.x) * ix, tz = ((z + keep(back, F(1))) * BLOCK - o.z) * iz, ax = BLOCK * vabs(ix), az = BLOCK * vabs(iz);
    f8 on = lt(t, far), high = F(WATER + S.top);
    House h = { F(0), far, I(0), x, z, F(0) };
    for (int n = 0; n < 60; n++) {
        on = both(on, lt(vmax(vabs(x + .5f), vabs(z + .5f)), F(HALF)));
        on = both(on, either(lt(d.y, F(0)), lt(mad(d.y, t, o.y), high)));
        if (!any(on)) break;
        i8 no = _mm256_and_si256(_mm256_cvtps_epi32((z + HALF) * BLOCKS + (x + HALF)), _mm256_castps_si256(on));
        f8 top = _mm256_i32gather_ps(T->high, no, 4) + WATER;
        f8 u0 = (x * BLOCK + IN - o.x) * ix, u1 = ((x + 1.f) * BLOCK - IN - o.x) * ix, v0 = (z * BLOCK + IN - o.z) * iz, v1 = ((z + 1.f) * BLOCK - IN - o.z) * iz;
        f8 ua = vmin(u0, u1), ub = vmax(u0, u1), va = vmin(v0, v1), vb = vmax(v0, v1), a = vmax(ua, va), b = vmin(ub, vb);
        f8 in = both(both(on, lt(a, b)), gt(b, F(.05f)));
        f8 wall = both(both(in, gt(a, F(.05f))), lt(mad(d.y, a, o.y), top));
        f8 w = (top - o.y) / d.y, roof = both(both(but(in, wall), lt(d.y, F(0))), both(lt(vmax(a, F(.05f)), w), lt(w, b)));
        f8 hit_ = either(wall, roof), th = sel(roof, w, a);
        if (any(hit_)) {
            f8 ok = both(hit_, lt(th, far));
            h.face = sel(ok, sel(roof, F(3), sel(gt(ua, va), F(1), F(2))), h.face);
            h.t = sel(ok, th, h.t); h.x = sel(ok, x, h.x); h.z = sel(ok, z, h.z); h.top = sel(ok, top, h.top);
            h.no = _mm256_blendv_epi8(h.no, no, _mm256_castps_si256(ok));
            on = but(on, hit_);
        }
        f8 left = lt(tx, tz);
        t = sel(left, tx, tz);
        x = sel(left, x + sx, x); z = sel(left, z, z + sz);
        tx = sel(left, tx + ax, tx); tz = sel(left, tz, tz + az);
        on = both(on, lt(t, far));
    }
    return h;
}

// The colour of a wall with its windows, or of a roof. fine: samples per unit out there.
ONCE v3 house(const House *h, v3 p, f8 fine_) {
    f8 who = _mm256_i32gather_ps(T->who, h->no, 4), up = p.y - WATER, rel = up / vmax(h->top - WATER, F(.1f)), one = lt(h->face, F(1.5f)), roof = gt(h->face, F(2.5f)), edge = h->top - p.y;
    f8 base = (.60f + .9f * (1.f - rel)) * sel(one, F(1), sel(roof, F(.55f), F(.66f))), w = .10f * vexp(up * -3.f);
    v3 c = V(base * .026f + w, base * .013f + w * .26f, base * .060f + w * .52f);               // light from the street climbs the walls
    f8 wu = .105f + .05f * who, wv = .125f + .05f * hash(h->x + 7.f * h->z, h->z), u = sel(one, p.z, p.x) / wu, v = edge / wv, ju = vfloor(u), jv = vfloor(v);
    u = u - ju; v = v - jv;
    f8 r = hash(ju + h->x * 31.f, jv + h->z * 17.f + h->face * 97.f), r2 = hash(ju * 3.f + h->x, jv * 5.f + h->z + 500.f), on = .50f * (.6f + .9f * who);
    f8 fine = clamp01((fine_ * wu - 1.3f) * (1 / 1.6f)), pane = both(both(gt(u, F(.20f)), lt(u, F(.84f))), both(gt(v, F(.22f)), lt(v, F(.80f))));
    f8 q = .55f + .75f * r2;
    q = sel(gt(r2, F(.80f)), q * (.35f + 1.7f * sel(gt(r2, F(.90f)), F(S.kick), F(S.snare))), q);          // some rooms have a party
    q = keep(both(pane, lt(r, on)), fine * q) + on * .30f * (1.f - fine);                       // too far away to tell them apart: a calm glow
    q = but(keep(gt(edge, F(.03f)), q), roof);
    f8 cold = gt(vfract(r2 * 7.f), F(.74f));
    c = V(c.x + q * sel(cold, F(.14f), F(1.10f)), c.y + q * sel(cold, F(.74f), F(.64f)), c.z + q * sel(cold, F(1.15f), F(.18f)));
    // a line of light along the roof
    f8 a = p.x * (1 / BLOCK), b = p.z * (1 / BLOCK);
    a = a - vfloor(a); b = b - vfloor(b);
    f8 rand_ = sel(roof, vmin(vmin(a, 1.f - a), vmin(b, 1.f - b)) * BLOCK - IN, edge), px = 1.f / vmax(fine_, F(1));
    f8 beat = sel(gt(who, F(.76f)), F(S.kick), F(S.snare));
    q = sel(roof, .45f + .7f * beat, (.65f + .9f * beat) * vmin(vmax(1.4f - h->t * .05f, F(.3f)), F(1)));
    q = keep(both(gt(who, F(.52f)), lt(rand_, vmax(sel(roof, F(.03f), F(.045f)), px * 1.2f))), q);
    v3 n = pick3(neon, _mm256_cvttps_epi32(vfract(who * 97.f) * 3.999f));
    return V(c.x + q * n.x, c.y + q * n.y, c.z + q * n.z);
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
    v3 e = V(d.x - q * a, vmax(d.y - q, F(.012f)), d.z - q * b), c = mul3(V1(.050f, .018f, .110f), vexp(e.y * -3.f) * 1.1f);
    House h = walk(V(p.x, F(WATER + .001f), p.z), e, F(30));
    f8 hit_ = gt(h.face, F(0));
    if (any(hit_)) c = sel3(hit_, far_off(house(&h, along(V(p.x, F(WATER), p.z), e, h.t), S.foc / (t + h.t)), vexp(h.t * -.055f)), c);
    f8 l = vsqrt(dot3(d, d)), steep = -d.y / l;
    c = mul3(c, .62f * (.55f + .45f * smooth(F(0), F(.5f), 1.f - steep)));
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
            f8 a = steps8(x, 1), z = F(0), m = F(M_SKY);
            v3 d = V(mad(a, F(S.cx[0]), F(S.c0[0] + S.cy[0] * y)), mad(a, F(S.cx[1]), F(S.c0[1] + S.cy[1] * y)), mad(a, F(S.cx[2]), F(S.c0[2] + S.cy[2] * y))), c = V1(0, 0, 0);
            f8 lamp = _mm256_load_ps(above.z + i), solid = lt(lamp, F(999));
            if (any(solid) != 255) {
                f8 dn = lt(d.y, F(-1e-5f)), ground = sel(dn, (WATER - S.eye[1]) / vmin(d.y, F(-1e-5f)), F(1e9f)), far = vmin(ground, F(34));
                v3 p = along(eye, d, far);
                f8 r = p.x * p.x + p.z * p.z, down = lt(ground, F(34)), wet = both(down, lt(r, F(SHORE * SHORE)));
                House h = { F(0), far, I(0), a, a, a };
                if (any(wet) != 255) h = walk(eye, d, sel(wet, F(0), far));
                f8 stone = gt(h.face, F(0)), street = but(but(down, wet), stone), sky = but(but(but(lt(F(0), F(1)), wet), stone), street);
                if (any(sky)) {                                 // one colour for every cell
                    f8 g = vfloor((a + .01f) * (1 / 3.f)) + .5f, X = g * 3.f - S.mx, Y = F(S.my - gy * 5), u = S.cr * X + S.sr * Y, v = S.cr * Y - S.sr * X;
                    f8 el = vatan2(v, vsqrt(u * u + S.foc * S.foc)) - S.pitch, az = S.yaw + vatan2(u, F(S.foc));
                    f8 q = (.92f + 2.f * vexp(vabs(el + .06f) * -3.4f)) * (1.f - .22f * smooth(F(.1f), F(1.2f), el)) * (1 + .20f * S.kick) * (1.f + .13f * vsin(az * 3.f + 1.7f * vsin(el * 2.3f + .4f)));
                    v3 s = haze(az, el, smooth(F(.30f), F(.92f), vmax(F(edge < 0 ? -edge : edge), .9f * vabs(g * (2.f / S.cols) - 1.f))));
                    f8 k = F(.40f * (.85f + .30f * S.kick + .25f * S.snare));
                    c = V(.017f * q + s.x * k, .008f * q + s.y * k, .042f * q + s.z * k);
                }
                if (any(either(stone, street))) {
                    p = along(eye, d, h.t);
                    v3 s = house(&h, p, S.foc / vmax(h.t, F(.1f)));
                    // the quay: a row of lamps; behind it streets
                    f8 q = vatan2(p.z, p.x) * (SHORE / .30f), k = sel(lt(vabs(vfract(q) - .5f), F(.16f)), F(1.6f), F(.28f));
                    v3 way = sel3(lt(r, F((SHORE + .16f) * (SHORE + .16f))), V(1.10f * k, .64f * k, .18f * k), V1(.08f, .021f, .042f));
                    s = far_off(sel3(stone, s, way), vexp(h.t * -.055f));
                    c = sel3(either(stone, street), mul3(s, F(1.25f)), c);
                    z = sel(either(stone, street), h.t, z); m = sel(either(stone, street), F(M_MIRROR), m);
                }
                if (any(wet)) {
                    f8 k = vexp(far * -.055f);
                    p = along(eye, d, far);
                    c = sel3(wet, mul3(far_off(water(p, d, far, a, F(y)), k), F(1.25f)), c);
                    m = sel(wet, F(M_WIRE), m);
                }
            }
            f8 lr = _mm256_load_ps(above.r + i), lg = _mm256_load_ps(above.g + i), lb = _mm256_load_ps(above.b + i);
            c = V(sel(solid, lr, c.x + lr), sel(solid, lg, c.y + lg), sel(solid, lb, c.z + lb));
            // foil has no distance: plain coloured paper. A mirror before the town keeps the upright letters of the houses, else it has round ones.
            z = sel(solid, keep(lt(lamp, F(PAPER - 1)), lamp), z); m = sel(both(lt(lamp, F(PAPER - 1)), gt(vabs(m - M_MIRROR), F(.5f))), F(M_LAMP), m);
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
