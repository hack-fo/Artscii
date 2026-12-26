// world.c - unpacks the map (made by tools/pack_world.py) and builds what the scenes need from it.
#include "world.h"
#include "vec.h"

extern const uint8_t world_bin[];
static World W;

// ---- the decoder ----------------------------------------------------------------------------------------------------
// Adaptive bits: every kind of question has its own little memory of how it was answered so far. Two memories, a quick
// one and a slow one, and the mean of both is the guess. The arithmetic decoder narrows [lo, hi] and never carries.
typedef struct { uint16_t a, b; } Bit;
typedef Bit Ctx[256];
static const uint8_t *in;
static uint32_t lo, hi, x32;

static int raw(uint32_t p) {
    uint32_t mid = lo + (uint32_t)((uint64_t)(hi - lo) * p >> 16);
    int y = x32 <= mid;
    if (y) hi = mid; else lo = mid + 1;
    while (!((lo ^ hi) >> 24)) { lo <<= 8; hi = hi << 8 | 255; x32 = x32 << 8 | *in++; }
    return y;
}
static int bit(Bit *c) {
    uint32_t p = (c->a + c->b) >> 1;
    int y = raw(p < 48 ? 48 : p > 65488 ? 65488 : p);
    if (y) { c->a += (65535 - c->a) >> 4; c->b += (65535 - c->b) >> 7; }
    else   { c->a -= c->a >> 4; c->b -= c->b >> 7; }
    return y;
}
// a number: first how many bits it has, then the bits; the first four of them are learnt as well
static int num(Bit *c) {
    int n = 0, v = 1;
    while (bit(c + n)) n++;
    for (int i = n; i--;) v = v * 2 + bit(c + (n - 1 - i < 4 ? 16 + n * 16 + (v & 15) : 15));
    return v - 1;
}
static int snum(Bit *c) { int v = num(c); return v && bit(c + 14) ? -v : v; }
static int tree(Bit *c, int bits) { int q = 1; for (int i = bits; i--;) q = q * 2 + bit(c + 16 + q); return q - (1 << bits); }

static Ctx *fresh(int n) {
    Ctx *c = mem(n * sizeof(Ctx));
    for (int i = 0; i < n * 256; i++) ((Bit *)c)[i] = (Bit){ 32768, 32768 };
    return c;
}

// ---- terrain: the CDF 9/7 wavelet ---------------------------------------------------------------------------------------
static void unlift(float *a, int n) {                                       // smooth half first, details behind it
    static const float c[4] = { -1.586134342f, -.05298011854f, .8829110762f, .4435068522f };
    float t[1024];
    int m = (n + 1) / 2;
    for (int i = 0; i < m; i++) t[2 * i] = a[i] * (1 / 1.149604398f);
    for (int i = m; i < n; i++) t[2 * (i - m) + 1] = a[i] * 1.149604398f;
    for (int q = 4; q--;)
        for (int i = 1 - q % 2; i < n; i += 2) t[i] -= c[q] * (t[i ? i - 1 : 1] + t[i + 1 < n ? i + 1 : n - 2]);
    for (int i = 0; i < n; i++) a[i] = t[i];
}
static float *wavelet(int w, int h, float step) {
    Ctx *c = fresh(8);
    int *q = mem((size_t)(w + 2) * (h + 1) * 4) , p = w + 2;                // with a rim of zeros
    float *a = mem((size_t)w * h * 4), t[1024];
    q += p + 1;
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
        int *s = q + j * p + i;                                             // the neighbours tell how rough it is here
        #define A(k) (s[k] < 0 ? -s[k] : s[k])
        int m = 2 * (A(-1) + A(-p)) + A(-p - 1) + A(-p + 1), o = q[j / 2 * p + i / 2];
        if (i + j > 16) m += o < 0 ? -o : o;
        int v = *s = snum(c[m < 4 ? m : m < 6 ? 4 : m < 10 ? 5 : m < 20 ? 6 : 7]);
        a[j * w + i] = (v < 0 ? v > -3 ? v + .04f : v : v > 0 && v < 3 ? v - .04f : v) * step;
    }
    int hh[12] = { h }, ww[12] = { w }, n = 0;
    while (hh[n] > 8 && ww[n] > 8) { hh[n + 1] = (hh[n] + 1) / 2; ww[n + 1] = (ww[n] + 1) / 2; n++; }
    while (n--) {
        for (int j = 0; j < hh[n]; j++) unlift(a + j * w, ww[n]);
        for (int i = 0; i < ww[n]; i++) {
            for (int j = 0; j < hh[n]; j++) t[j] = a[j * w + i];
            unlift(t, hh[n]);
            for (int j = 0; j < hh[n]; j++) a[j * w + i] = t[j];
        }
    }
    return a;
}

// ---- the islands: coarse heights and a yes-or-no map of the land -----------------------------------------------------------
enum { IW = 525, IH = 775, TG = 448 };
static float *isle_h, *isle_m, *town_h;
static float between(const float *a, int w, int h, float x, float y) {
    x = max1(0, min1(x, w - 1.001f)); y = max1(0, min1(y, h - 1.001f));
    int i = (int)x, j = (int)y;
    const float *p = a + j * w + i;
    x -= i; y -= j;
    return mix1(mix1(p[0], p[1], x), mix1(p[w], p[w + 1], x), y);
}
static void islands(float step) {
    Ctx *c = fresh(4);
    uint8_t *q = (uint8_t *)mem((IW + 4) * (IH + 2)) + 2 * (IW + 4) + 2;
    int p = IW + 4;
    for (int j = 0; j < IH; j++) for (int i = 0; i < IW; i++) {
        static const int near[10][2] = { {0,-1}, {0,-2}, {-1,-2}, {-1,-1}, {-1,0}, {-1,1}, {-1,2}, {-2,-1}, {-2,0}, {-2,1} };
        int k = 0;
        for (int n = 0; n < 10; n++) k = k * 2 + q[(j + near[n][0]) * p + i + near[n][1]];
        q[j * p + i] = (uint8_t)bit(c[0] + k);
    }
    isle_h = wavelet(IW, IH, step);
    isle_m = mem(IW * IH * 4);                                              // softened, so that a coast is no staircase
    for (int j = 1; j < IH - 1; j++) for (int i = 1; i < IW - 1; i++) {
        const uint8_t *s = q + j * p + i;
        isle_m[j * IW + i] = (4 * s[0] + 2 * (s[-1] + s[1] + s[-p] + s[p]) + s[-p - 1] + s[-p + 1] + s[p - 1] + s[p + 1]) / 16.f;
    }
}
static float isle_land(float x, float y) { return between(isle_m, IW, IH, (x + 49326) / 160, (y + 75373) / 160) - .5f; }
static float isle_at(float x, float y) {
    float m = smooth1(-.3f, .3f, isle_land(x, y));
    return mix1(-9, max1(between(isle_h, IW, IH, (x + 49326) / 160, (y + 75373) / 160), 3), m);
}

// ---- lines: coast, streets, piers -------------------------------------------------------------------------------------------
typedef struct { short *p; int *start, n; uint8_t *kind; } Lines;           // points of line i: start[i] .. start[i + 1] - 1
static Lines lines(int kinds, int guided) {
    Ctx *c = fresh(4 + 8 + 2 * 8 * 3);                                      // n, length, first point (2), kind (8), steps
    Lines l = { mem(4 * 12000), mem(4 * 4000), num(c[0]), mem(4000) };
    int at[2] = { 0, 0 }, k = 0, n = 0;
    for (int i = 0; i < l.n; i++) {
        if (kinds) k = tree(c[4 + k], 3);
        l.kind[i] = (uint8_t)k;
        l.start[i] = n;
        for (int d = 0; d < 2; d++) l.p[2 * n + d] = (short)(at[d] += snum(c[2 + d]));
        n++;
        int v[2] = { 0, 0 }, m = 0;
        for (int left = num(c[1]) + 1; left--; n++) {
            for (int d = 0; d < 2; d++) {
                int s = snum(c[12 + (d * 8 + m) * 3 + (guided ? v[d] ? 1 + (v[d] < 0) : 0 : 0)]);
                v[d] = s;
                l.p[2 * n + d] = (short)(at[d] += s);
            }
            m = (v[0] < 0 ? -v[0] : v[0]) + (v[1] < 0 ? -v[1] : v[1]);
            m = m ? 32 - __builtin_clz((unsigned)m) : 0;
            if (m > 7) m = 7;
        }
    }
    l.start[l.n] = n;
    return l;
}

// ---- drawing distances into the ground maps -----------------------------------------------------------------------------------
static float *sea[TLEVELS], *street[TLEVELS], *shine[TLEVELS], *wall[TLEVELS];

// Smallest distance to the line a-b for all dots around it. side: with a sign, land to the left of the line.
static void stamp(float **map, int k, const float *a, const float *b, float half, float reach, int side) {
    float cell = (float)(TCELL << k), r = half + reach * cell, dx = b[0] - a[0], dy = b[1] - a[1], L = sqrt1(dx * dx + dy * dy);
    if (L < .01f) { dx = 1; L = 1; }                                        // a point: any direction will do
    dx /= L; dy /= L;
    int i0 = (int)floor1((min1(a[0], b[0]) - r) / cell) + TN / 2, i1 = (int)floor1((max1(a[0], b[0]) + r) / cell) + TN / 2 + 1;
    int j0 = (int)floor1((min1(a[1], b[1]) - r) / cell) + TN / 2, j1 = (int)floor1((max1(a[1], b[1]) + r) / cell) + TN / 2 + 1;
    if (i0 < 0) i0 = 0;
    if (j0 < 0) j0 = 0;
    if (i1 > TN - 1) i1 = TN - 1;
    if (j1 > TN - 1) j1 = TN - 1;
    i0 &= ~7;
    for (int j = j0; j <= j1; j++) {
        float y = (j - TN / 2) * cell - a[1];
        for (int i = i0; i <= i1; i += 8) {
            float *m = map[k] + j * TN + i;
            f8 x = steps8((i - TN / 2) * cell - a[0], cell), s = x * dx + y * dy, q = y * dx - x * dy;      // along the line, left of it
            f8 o = s - vmin(vmax(s, F(0)), F(L)), old = _mm256_load_ps(m);
            f8 d = vsqrt(q * q + o * o);
            if (side) {
                // Both lines of a corner are equally near to what lies in front of it; the one that it lies more
                // beside than behind knows the right side, so being behind counts as a little farther away.
                f8 far = d + vabs(o) * .01f;
                old = sel(lt(far, vabs(old)), _mm256_or_ps(far, _mm256_and_ps(q, F(-0.f))), old);
            } else old = vmax(old, half - d);
            _mm256_store_ps(m, old);
        }
    }
}
// The dots that no line came near take the side of their nearest neighbour, and the distance grows. (A dot that a line
// did come near is never touched: exactly on a corner the distance is 0 and has no side.)
static void spread(float *m, float cell) {
    #define FROM(p) { float v = m[p], a = max1(v, -v) + cell, b = max1(m[at], -m[at]); if (b > 5.2f * cell && a < b) m[at] = v < 0 ? -a : a; }
    for (int pass = 0; pass < 2; pass++)
        for (int n = 0; n < TN * TN; n++) {
            int at = pass ? TN * TN - 1 - n : n, s = pass ? 1 : -1, i = at % TN, j = at / TN;
            if (i + s >= 0 && i + s < TN) FROM(at + s)
            if (j + s >= 0 && j + s < TN) FROM(at + s * TN)
        }
}
static float *filled(float v) { float *m = mem(TN * TN * 4); for (int i = 0; i < TN * TN; i++) m[i] = v; return m; }

static void coast(Lines l) {
    for (int k = 0; k < TLEVELS; k++) {
        sea[k] = filled(1e9f);
        for (int i = 0; i < l.n; i++) for (int j = l.start[i]; j < l.start[i + 1] - 1; j++) {
            short *p = l.p + 2 * j;
            stamp(sea, k, (float[]){ p[0], p[1] }, (float[]){ p[2], p[3] }, 0, 5, 1);
        }
        spread(sea[k], (float)(TCELL << k));
        for (int j = 0; j < TN; j++) for (int i = 0; i < TN; i++) {         // beyond the town: the coarse islands
            float x = (float)((i - TN / 2) * (TCELL << k)), y = (float)((j - TN / 2) * (TCELL << k));
            if (max1(max1(x, -x), max1(y, -y)) > 3900) sea[k][j * TN + i] = isle_land(x, y) * 400;
        }
    }
}
float shore_at(float x, float y) {
    int k = 0;
    while (k < TLEVELS - 1 && max1(max1(x, -x), max1(y, -y)) > (TCELL << k) * (TN / 2 - 2)) k++;
    return between(sea[k], TN, TN, x / (TCELL << k) + TN / 2, y / (TCELL << k) + TN / 2);
}

static void heights(void) {
    float *all = mem(HLEVELS * HN * HN * 4);
    for (int k = 0; k < HLEVELS; k++) {
        float *h = all + k * HN * HN, cell = (float)(HCELL << k);
        W.h[k] = h;
        for (int j = 0; j < HN; j++) for (int i = 0; i < HN; i++) {
            float x = (i - HN / 2) * cell, y = (j - HN / 2) * cell, *o = h + j * HN + i;
            int a = (i - HN / 2) * 2 + HN / 2, b = (j - HN / 2) * 2 + HN / 2;
            if (k && a > 0 && b > 0 && a < HN - 1 && b < HN - 1) {          // the mean of the finer grid
                const float *f = W.h[k - 1] + b * HN + a;
                *o = (4 * f[0] + 2 * (f[-1] + f[1] + f[-HN] + f[HN]) + f[-HN - 1] + f[-HN + 1] + f[HN - 1] + f[HN + 1]) / 16;
                continue;
            }
            *o = isle_at(x, y);
            int u = i - HN / 2 + 223, v = j - HN / 2 + 214;                 // the town's own grid begins at (-3568, -3424)
            if (k || u < 0 || v < 0 || u >= TG || v >= TG) continue;
            int rim = u < v ? u : v;
            if (TG - 1 - u < rim) rim = TG - 1 - u;
            if (TG - 1 - v < rim) rim = TG - 1 - v;
            *o = mix1(*o, shore_at(x, y) > -30 ? max1(town_h[v * TG + u], 1.6f) : -6, min1(rim / 12.f, 1));
        }
    }
}
float ground_at(float x, float y) {
    if (shore_at(x, y) < 0) return 0;
    int k = 0;
    while (k < HLEVELS - 1 && max1(max1(x, -x), max1(y, -y)) > (HCELL << k) * (HN / 2 - 2)) k++;
    return max1(0, between(W.h[k], HN, HN, x / (HCELL << k) + HN / 2, y / (HCELL << k) + HN / 2));
}

// ---- streets, and the lamps along them: every 27 metres or so, left and right in turn, never two in one square of 13 m ----------
static Lamp *lamp;
static void lamp_at(float x, float y, float high, float e) {
    static uint8_t *seen;
    if (!seen) seen = mem(700 * 700);
    int i = (int)(x / 13 + 350), j = (int)(y / 13 + 350);
    if (i < 0 || j < 0 || i >= 700 || j >= 700 || seen[j * 700 + i]++ || shore_at(x, y) < .6f) return;
    lamp[W.lamps++] = (Lamp){ x, y, ground_at(x, y) + high, e };
    for (int k = 0; k < TLEVELS; k++) {                                     // its light on the ground
        float cell = (float)(TCELL << k), R = high * 1.05f, wide = max1(R, cell * .8f), g = 1.1f * e * (R / wide) * (R / wide);
        int n = (int)(48 / cell) + 1, u = (int)floor1(x / cell + .5f) + TN / 2, v = (int)floor1(y / cell + .5f) + TN / 2;
        if (u < n + 8 || v < n || u >= TN - n - 8 || v >= TN - n) continue;
        for (int b = v - n; b <= v + n; b++) for (int a = (u - n) & ~7; a <= u + n; a += 8) {
            float dy = (b - TN / 2) * cell - y;
            f8 dx = steps8((a - TN / 2) * cell - x, cell), q = (dx * dx + dy * dy) / (wide * wide) + 1.f;
            f8 *m = (f8 *)(shine[k] + b * TN + a);
            *m += vmax(g / (q * vsqrt(q)) - .02f, F(0));
        }
    }
}
static const float WIDE[6] = { 9, 8, 7, 6, 5, 2 }, EVERY[6] = { 30, 28, 27, 27, 34, 0 };
static void streets(Lines l) {
    lamp = mem(9000 * sizeof(Lamp));
    W.lamp = lamp;
    for (int k = 0; k < TLEVELS; k++) { street[k] = filled(-1e9f); shine[k] = filled(0); }
    for (int i = 0; i < l.n; i++) {
        int c = l.kind[i];
        float every = EVERY[c], next = every / 2, side = 1;
        for (int j = l.start[i]; j < l.start[i + 1] - 1; j++) {
            float a[2] = { l.p[2 * j], l.p[2 * j + 1] }, b[2] = { l.p[2 * j + 2], l.p[2 * j + 3] };
            for (int k = 0; k < TLEVELS; k++) stamp(street, k, a, b, WIDE[c] / 2, 4.5f, 0);
            if (!every) continue;
            float dx = b[0] - a[0], dy = b[1] - a[1], L = sqrt1(dx * dx + dy * dy);
            for (dx /= L, dy /= L; next < L; next += every, side = -side) {
                float o = side * (WIDE[c] / 2 + .8f);
                lamp_at(a[0] + dx * next - dy * o, a[1] + dy * next + dx * o, c ? 5.6f : 7.5f, c < 2 ? 1.25f : 1);
            }
            next -= L;
        }
    }
}

// ---- things ---------------------------------------------------------------------------------------------------------------
enum { WHITE, BLACK, RED, STONE, YELLOW, TURF, SLATE, GREEN, RUST, PALE, CREAM, GREY, BLUE, OLIVE, SAND, ORANGE,
       NAVY, GOLD, COPPER, DARK, WINE, OCHRE, WARM, ICY, WOOD, SHIPGREEN, DEEPRED, INK };
const float world_colour[32][4] = {
    { .80f, .80f, .78f }, { .045f, .042f, .045f }, { .50f, .045f, .040f }, { .30f, .28f, .25f }, { .78f, .42f, .08f }, { .115f, .175f,
        .045f }, { .085f, .095f, .115f }, { .05f, .27f, .17f },
    { .42f, .10f, .06f }, { .42f, .44f, .46f }, { .72f, .62f, .34f }, { .36f, .40f, .44f }, { .12f, .22f, .38f }, { .20f, .32f, .22f },
        { .62f, .55f, .48f }, { .55f, .28f, .12f },
    { .06f, .14f, .42f }, { .72f, .48f, .14f }, { .36f, .13f, .07f }, { .10f, .12f, .16f }, { .52f, .10f, .07f }, { .85f, .62f, .15f }, { 1.f,
        .82f, .50f }, { .95f, .92f, .80f },
    { .30f, .27f, .23f }, { .30f, .34f, .32f }, { .62f, .035f, .03f }, { .05f, .07f, .10f }, { .55f, .56f, .58f }, { 1.f, .86f, .55f },
        { .10f, .22f, .44f }, { .7f, .7f, .4f } };
// How often each colour turns up. The house's own number picks.
static const uint8_t WALLS[16] = { WHITE, WHITE, WHITE, WHITE, WHITE, BLACK, BLACK, RED, RED, CREAM, GREY, GREY, BLUE, OLIVE, SAND, ORANGE };
static const uint8_t ROOFS[16] = { BLACK, BLACK, BLACK, BLACK, SLATE, SLATE, SLATE, SLATE, TURF, TURF, GREEN, GREEN, RUST, RUST, PALE, PALE };
static const uint8_t HALLS[8] = { WHITE, WHITE, WHITE, PALE, PALE, GREY, RED, CREAM };
// Tinganes and the row of houses on the quay: walls, lowest metre, roof, height of the eaves and of the ridge in decimetres.
// The numbers are those of TINGANES in tools/pack_world.py.
static const uint8_t OLD[31][5] = {
    { RED, WHITE, SLATE, 92, 142 }, { RED, WHITE, TURF, 66, 104 }, { RED, STONE, TURF, 62, 100 }, { RED, RED, TURF, 30, 40 }, { WHITE, WHITE,
        TURF, 50, 86 }, { WHITE, WHITE, TURF, 46, 82 },
    { RED, STONE, GREEN, 56, 92 }, { STONE, STONE, TURF, 54, 86 }, { RED, STONE, TURF, 74, 106 }, { BLACK, STONE, TURF, 50, 82 }, { BLACK,
        STONE, TURF, 52, 90 }, { BLACK, STONE, TURF, 54, 94 },
    { RED, STONE, TURF, 60, 100 }, { BLACK, STONE, TURF, 56, 94 }, { BLACK, STONE, TURF, 56, 98 }, { YELLOW, STONE, SLATE, 76, 116 }, { WHITE,
        STONE, SLATE, 64, 100 }, { WHITE, STONE, SLATE, 74, 104 },
    { WHITE, STONE, BLACK, 70, 100 }, { OCHRE, STONE, SLATE, 90, 126 }, { RED, STONE, SLATE, 80, 120 }, { BLUE, STONE, BLACK, 90, 130 },
        { WINE, STONE, SLATE, 86, 128 }, { OCHRE, STONE, BLACK, 92, 132 },
    { WHITE, STONE, SLATE, 100, 136 }, { OLIVE, STONE, BLACK, 90, 126 }, { RED, STONE, BLACK, 80, 114 },
    { WHITE, WHITE, SLATE, 70, 145 }, { COPPER, STONE, COPPER, 60, 60 }, { WHITE, STONE, TURF, 90, 90 }, { DARK, STONE, TURF, 70, 70 } };

enum { MAXPIECE = 76000, MAXTHING = 12000 };
static Piece *piece;
static Thing *thing;

static Piece *add(const float (*v)[3], int n, int made, int colour) {       // u, len, foot: from the first edge, which is the lower one
    Piece *p = piece + W.pieces++;
    float *m = p->n;
    for (int i = 0; i < 5; i++) for (int d = 0; d < 3; d++) p->v[i][d] = v[i < n ? i : n - 1][d];
    for (int i = 1; i < n - 1; i++) for (int d = 0; d < 3; d++) {
        int a = (d + 1) % 3, b = (d + 2) % 3;
        m[d] += (v[i][a] - v[0][a]) * (v[i + 1][b] - v[0][b]) - (v[i][b] - v[0][b]) * (v[i + 1][a] - v[0][a]);
    }
    float L = 1 / sqrt1(m[0] * m[0] + m[1] * m[1] + m[2] * m[2] + 1e-12f), dx = v[1][0] - v[0][0], dy = v[1][1] - v[0][1],
        l = sqrt1(dx * dx + dy * dy) + 1e-6f;
    for (int d = 0; d < 3; d++) { m[d] *= L; m[3] += m[d] * v[0][d]; }
    p->u[0] = dx / l; p->u[1] = dy / l; p->o = v[0][0] * p->u[0] + v[0][1] * p->u[1];
    p->len = l; p->foot = v[0][2]; p->corners = (uint8_t)n; p->made = (uint8_t)made; p->colour = (uint8_t)colour;
    return p;
}
static Thing *begin(int kind) { Thing *t = thing + W.things++; t->first = W.pieces; t->kind = (uint8_t)kind; return t; }
static Thing *end(void) {                                                   // the ball around it
    Thing *t = thing + W.things - 1;
    float a[3] = { 1e9f, 1e9f, 1e9f }, b[3] = { -1e9f, -1e9f, -1e9f };
    t->count = W.pieces - t->first;
    for (int i = t->first; i < W.pieces; i++) for (int k = 0; k < piece[i].corners; k++)
        for (int d = 0; d < 3; d++) { a[d] = min1(a[d], piece[i].v[k][d]); b[d] = max1(b[d], piece[i].v[k][d]); }
    t->x = (a[0] + b[0]) / 2; t->y = (a[1] + b[1]) / 2; t->z = (a[2] + b[2]) / 2;
    t->r = .5f * sqrt1((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]) + (b[2] - a[2]) * (b[2] - a[2]));
    return t;
}

// An upright body over a rectangle: middle, direction, half length, half width, from z0 to z1. top: how much of the
// rectangle is left at the top. ridge > z1: a gable roof along its length.
typedef struct { float x, y, c, s, l, w, z0, z1, ridge, top; } Body;
static Piece *corner(const Body *b, int made, int colour, int i, int gable) {
    static const float sx[5] = { -1, 1, 1, -1, -1 }, sy[5] = { -1, -1, 1, 1, -1 };
    float v[5][3];
    for (int k = 0; k < 4; k++) {
        int j = k == 1 || k == 2 ? i + 1 : i;
        float t = k > 1 ? b->top : 1, p = sx[j] * b->l * t, q = sy[j] * b->w * t;
        v[k][0] = b->x + b->c * p - b->s * q; v[k][1] = b->y + b->s * p + b->c * q; v[k][2] = k > 1 ? b->z1 : b->z0;
    }
    if (gable) {                                                            // the fifth corner is the end of the ridge
        for (int d = 0; d < 3; d++) v[4][d] = v[3][d];
        for (int d = 0; d < 2; d++) v[3][d] = (v[2][d] + v[4][d]) / 2;
        v[3][2] = b->ridge;
    }
    return add(v, gable ? 5 : 4, made, colour);
}
static void body(const Body *b, int made, int colour, int below, int roof, float seed, int lit) {
    int gable = b->ridge > b->z1 + .1f, first = W.pieces;
    for (int i = 0; i < 4; i++) corner(b, made, colour, i, gable && i & 1);
    if (gable) {
        const Piece *p = piece + first;                                     // sides 0 and 2 are the long ones; the gables know the ridge
        for (int k = 0; k < 2; k++) {
            const Piece *q = p + 2 * k, *g = p + 1 + 2 * k, *o = p + 3 - 2 * k;
            float v[4][3];
            for (int d = 0; d < 3; d++) { v[0][d] = q->v[3][d]; v[1][d] = q->v[2][d]; v[2][d] = g->v[3][d]; v[3][d] = o->v[3][d]; }
            add(v, 4, ROOF, roof);
        }
    } else {
        float v[4][3];
        for (int k = 0; k < 4; k++) for (int d = 0; d < 3; d++) v[k][d] = piece[first + k].v[3][d];
        add(v, 4, made == WALL ? FLAT : PLAIN, roof);
    }
    for (int i = first; i < W.pieces; i++) {
        Piece *p = piece + i;
        p->seed = seed; p->lit = (uint8_t)lit; p->below = (uint8_t)below; p->tall = b->z1 - b->z0;
    }
}
static void block(float x, float y, float z0, float z1, float l, float w, float angle, int made, int colour, int below, int roof, float seed,
    int lit) {
    body(&(Body){ x, y, cos1(angle), sin1(angle), l, w, z0, z1, 0, 1 }, made, colour, below, roof, seed, lit);
}

// a ship's side: seven corners seen from above, narrower at the water
static void hull(float x, float y, float angle, float L, float w, float high, int colour, int stripe, float seed, int lit) {
    static const float P[7] = { -.5f, .30f, .42f, .5f, .42f, .30f, -.5f }, Q[7] = { -.46f, -.5f, -.30f, 0, .30f, .5f, .46f };
    float c = cos1(angle), s = sin1(angle), top[7][3], v[5][3];
    for (int i = 0; i < 7; i++) {
        top[i][0] = x + L * P[i] * c - w * Q[i] * s; top[i][1] = y + L * P[i] * s + w * Q[i] * c; top[i][2] = high * (1 + max1(0, P[i]) * .3f);
    }
    for (int i = 0; i < 7; i++) {
        const float *a = top[i], *b = top[(i + 1) % 7];
        for (int d = 0; d < 2; d++) { v[0][d] = x * (1 - d) + y * d; v[1][d] = v[0][d]; v[0][d] += (a[d] - v[0][d]) * .9f;
            v[1][d] += (b[d] - v[1][d]) * .9f; v[2][d] = b[d]; v[3][d] = a[d]; }
        v[0][2] = v[1][2] = -.4f; v[2][2] = b[2]; v[3][2] = a[2];
        Piece *p = add(v, 4, HULL, colour);
        p->below = (uint8_t)stripe; p->tall = high; p->seed = seed; p->lit = (uint8_t)lit;
    }
    static const uint8_t deck[3][4] = { { 0, 1, 5, 6 }, { 1, 2, 4, 5 }, { 2, 3, 4, 4 } };
    for (int k = 0; k < 3; k++) { for (int i = 0; i < 4; i++) for (int d = 0; d < 3; d++) v[i][d] = top[deck[k][i]][d];
        add(v, k < 2 ? 4 : 3, PLAIN, SHIPGREEN); }
}

static float dice(void) { static float n; return hash1(n += 1, 77); }       // a random number, the same in every run

static void boats(Lines l) {                                                // on both sides of every pier, close together
    for (int i = 0; i < l.n; i++) {
        const short *p = l.p + 2 * l.start[i];
        float ax = p[0], ay = p[1], dx = p[2] - ax, dy = p[3] - ay, L = sqrt1(dx * dx + dy * dy), w = l.kind[i];
        dx /= L; dy /= L;
        float a = atan1(dy, dx);
        begin(JETTY); block(ax + dx * L / 2, ay + dy * L / 2, -.4f, .9f, L / 2, w / 2, a, PLAIN, WOOD, 0, SLATE, 0, 0); end();
        for (float side = -1; side < 2; side += 2) for (float s = 3; s < L - 2.5f;) {
            float bw = 2.3f + 1.1f * dice(), bl = bw * (2.6f + .9f * dice()), o = side * (w / 2 + bl / 2 + .5f),
                x = ax + dx * (s + bw / 2) - dy * o, y = ay + dy * (s + bw / 2) + dx * o, r = dice();
            s += bw + .5f + .5f * dice();
            if (dice() > .86f || shore_at(x, y) > -2) continue;
            static const uint8_t PAINT[8] = { WHITE, WHITE, WHITE, PALE, WHITE, BLUE, RED, INK };
            float high = .55f + .06f * bl, t = a + side * PI / 2, c = cos1(t), n = sin1(t);
            begin(BOAT);
            hull(x, y, t, bl, bw, high, PAINT[(int)(r * 8)], r < .5f ? BLUE : WINE, r, 0);
            block(x + c * bl * .04f, y + n * bl * .04f, high, high + .9f + .05f * bl, bl * .17f, bw * .3f, t, CABINS, WHITE, INK, PALE, r, 64);
            if (dice() < .34f) block(x + c * bl * .05f, y + n * bl * .05f, high, high + bl * 1.15f, .09f, .09f, t, PLAIN, PALE, 0, PALE, r, 0);
            end();
        }
    }
}
static void trawler(float x, float y, float angle, float L, float w, int colour) {
    float c = cos1(angle), s = sin1(angle);
    #define AT(k) x + c * L * (k), y + s * L * (k)
    begin(SHIP); hull(x, y, angle, L, w, 4.6f, colour, DEEPRED, .6f, 90);
    block(AT(-.22f), 4.6f, 10.1f, L * .13f, w * .38f, angle, CABINS, WHITE, WARM, 28, .2f, 230);
    block(AT(-.20f), 10.1f, 13.1f, L * .08f, w * .32f, angle, CABINS, WHITE, ICY, 28, .4f, 242);
    block(AT(-.30f), 10, 15, 1.6f, 1.6f, angle, PLAIN, ORANGE, 0, INK, 0, 100);
    for (float k = .1f; k < .4f; k += .2f) block(AT(k), 4.6f, 16.6f, .35f, .35f, angle, PLAIN, 31, 0, 31, 0, 100);
    end();
}
static void ferry(float x, float y, float angle, float L, float w) {
    static const float D[4][5] = { { -.46f, .33f, 11, 17, .48f }, { -.44f, .27f, 17, 22.6f, .46f }, { -.36f, .24f, 22.6f, 28, .42f }, { .10f,
        .25f, 28, 31.4f, .50f } };
    float c = cos1(angle), s = sin1(angle);
    begin(SHIP); hull(x, y, angle, L, w, 11, WHITE, NAVY, .11f, 90);
    for (int i = 0; i < 4; i++) block(AT((D[i][0] + D[i][1]) / 2), D[i][2], D[i][3], L * (D[i][1] - D[i][0]) / 2, w * D[i][4], angle, CABINS,
        WHITE, WARM, SHIPGREEN, .1f * i, 220);
    block(AT(-.24f), 28, 37.5f, 7, 4.2f, angle, PLAIN, NAVY, 0, INK, 0, 128);
    block(AT(.16f), 31.4f, 40.4f, .5f, .5f, angle, PLAIN, WHITE, 0, WHITE, 0, 128);
    end();
}
// Skansin: a round tower, white and red, with a gallery and a lantern
static void lighthouse(float x, float y, float h, float r) {
    enum { SIDES = 12 };
    static const float R[9][2] = { { 0, 1.f }, { .34f, .93f }, { .62f, .86f }, { .76f, .82f }, { .77f, 1.28f }, { .80f, 1.28f }, { .80f,
        .62f }, { .92f, .62f }, { .92f, .80f } };
    static const uint8_t C[9] = { WHITE, DEEPRED, WHITE, WHITE, WHITE, PALE, 29, DEEPRED, DEEPRED };
    float z = ground_at(x, y);
    begin(LIGHTHOUSE);
    for (int k = 0; k < 9; k++) for (int i = 0; i < SIDES; i++) {
        float v[4][3], a = i * TAU / SIDES, b = (i + 1) * TAU / SIDES, p = R[k][1] * r, q = k < 8 ? R[k + 1][1] * r : 0;
        for (int e = 0; e < 4; e++) { float t = e == 1 || e == 2 ? b : a, g = e < 2 ? p : q; v[e][0] = x + g * cos1(t);
            v[e][1] = y + g * sin1(t); v[e][2] = z + h * (e < 2 ? R[k][0] : k < 8 ? R[k + 1][0] : 1.02f); }
        if (k == 7) continue;                                               // the little step under the cap: nobody sees it
        Piece *s = add(v, k < 8 ? 4 : 3, k == 6 ? GLOW : PLAIN, C[k]);
        s->lit = 255;
    }
    end();
}

static void houses(void) {
    Ctx *c = fresh(12 + 3 + 2 + 20 + 8 + 2 + 8), *more = fresh(4);           // how many, y, width, length, height, wings; x, angle, yes or no, special
    Bit *w_ = c[15], *l_ = c[17], *top_ = c[37], *parts_ = c[45], *wing_ = c[47];
    enum { N = 230 };
    uint8_t *count = (uint8_t *)mem((N + 2) * (N + 2)) + N + 3, *angle = (uint8_t *)mem((N + 2) * (N + 2)) + N + 3;
    int last = 0, P = N + 2;
    for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) {               // squares of 32 m
        int at = j * P + i, a = count[at - P] + count[at - 1] + count[at - P - 1] + count[at - P + 1], n = num(c[a < 11 ? a : 11]);
        int guess = count[at - 1] ? angle[at - 1] : count[at - P] ? angle[at - P] : last, py = 0;
        count[at] = (uint8_t)n;
        for (int k = 0; k < n; k++) {
            py += num(c[11 + (n < 3 ? n : 3)]);
            float x = (float)(i * 32 - 3584 + tree(more[0], 5)), y = (float)(j * 32 - 3584 + py);
            guess = last = (tree(more[1], 6) + guess) & 63;
            int flat = bit(more[2]), w = num(w_ + flat * 256) + 2, g = w >> (1 + flat);
            int l = w + num(l_ + (flat * 10 + (g < 9 ? g : 9)) * 256), top = num(top_ + (flat * 4 + ((w >> 2) < 3 ? w >> 2 : 3)) * 256), special = 0;
            if (j > 107 && j < 117 && i > 107 && i < 117) special = num(more[3]);
            else if (bit(more[2] + 1)) special = num(more[3]);
            float t = last * (PI / 64), s1 = hash1(x, y), s2 = hash1(y, x + 5), s3 = hash1(x + 9, y + 3), low = 1e9f, high = 0, ridge, eave;
            Body b = { x, y, cos1(t), sin1(t), l * .5f, w * .5f, 0, 0, 0, 1 };
            for (int e = 0; e < 4; e++) {
                float u = e & 1 ? b.l : -b.l, v = e & 2 ? b.w : -b.w, z = ground_at(x + u * b.c - v * b.s, y + u * b.s + v * b.c);
                low = min1(low, z); high = max1(high, z);
            }
            // colours and the pitch of the roof come out of the house's own numbers; only the famous ones are written down
            int old = x > -60 && x < 70 && y > -60 && y < 130, wallc = WALLS[(int)(s1 * 16)], below = s3 < .4f ? STONE : 28,
                roof = ROOFS[(int)(s2 * 16)], lit = flat ? 115 : 158;
            if (old) { wallc = s1 < .74f ? BLACK : s1 < .9f ? RED : ORANGE; below = STONE; roof = s2 < .72f ? TURF : SLATE; }
            ridge = top + 4.f; eave = ridge;
            if (flat) { wallc = HALLS[(int)(s1 * 8)]; roof = s1 < .7f ? DARK : PALE; }
            else if (!top) { eave = 2.3f; ridge = 3.2f; }
            else eave = max1(2.6f, ridge - w * .5f * (old ? .92f : .55f + .35f * s2));
            if (special) { const uint8_t *o = OLD[special - 1]; wallc = o[0]; below = o[1]; roof = o[2]; eave = o[3] * .1f;
                ridge = o[4] * .1f; old = 1; }
            float mid = (low + high) / 2;
            b.z0 = low - .6f; b.z1 = mid + eave; b.ridge = ridge > eave ? mid + ridge : 0;
            Thing *h = begin(special ? SPECIAL : HOUSE);
            h->wall = (uint8_t)wallc; h->roof = (uint8_t)roof; h->lit = (uint8_t)lit;
            #define DRESS for (int q = thing[W.things - 1].first; q < W.pieces; q++) { piece[q].foot = mid; piece[q].tall = eave; \
                piece[q].old = (uint8_t)old; }
            body(&b, WALL, wallc, below, roof, s1, lit); DRESS
            if (!flat && l * w > 60 && s3 < .5f && b.ridge > 0 && x * x + y * y < 1e6f) {   // a chimney, near the harbour
                float o = b.l * (s2 < .5f ? .44f : -.4f);
                block(x + b.c * o, y + b.s * o, b.ridge - .8f, b.ridge + 1.1f, .45f, .45f, t, PLAIN, s1 < .5f ? DARK : STONE, 0, INK, s1, 0);
            }
            if (special == 28) {                                            // the cathedral: its tower stands at the end towards the harbour
                float o = b.l - 2.6f; if (b.c > 0) o = -o;
                float tx = x + b.c * o, ty = y + b.s * o, tz = mid;
                end(); h = begin(SPECIAL); h->wall = WHITE; h->roof = DARK;
                block(tx, ty, tz, tz + 18.2f, 3.1f, 3.1f, t, PLAIN, WHITE, 0, DARK, .3f, 255);
                block(tx, ty, tz + 18.2f, tz + 24.6f, 2.6f, 2.6f, t, CLOCK, WHITE, GOLD, DARK, .5f, 255);
                body(&(Body){ tx, ty, b.c, b.s, 2.7f, 2.7f, tz + 24.6f, tz + 26.8f, 0, .37f }, PLAIN, DARK, 0, DARK, 0, 150);
                body(&(Body){ tx, ty, b.c, b.s, 1.f, 1.f, tz + 26.8f, tz + 31.2f, 0, .02f }, PLAIN, DARK, 0, DARK, 0, 150);
                block(tx, ty, tz + 31, tz + 34.f, .12f, .12f, t, PLAIN, GOLD, 0, GOLD, 0, 255);
            }
            if (special == 29) body(&(Body){ x, y, b.c, b.s, b.l * .68f, b.w * .72f, b.z1 - .5f, b.z1 + 32, 0, .01f }, PLAIN, COPPER, 0,
                COPPER, 0, 140);     // the western church: a copper pyramid
            end();
            for (int parts = num(parts_ + flat * 256); parts--;) {          // wings, along the axes of the main part
                Bit *q = wing_ + flat * 4 * 256;
                float pu = (float)snum(q), pv = (float)snum(q + 256);
                Body v = b;
                v.l = (num(q + 512) + 1) * .5f; v.w = (num(q + 768) + 1) * .5f; v.x = x + b.c * pu - b.s * pv; v.y = y + b.s * pu + b.c * pv;
                if (v.w > v.l) { float z = v.l; v.l = v.w; v.w = z; v.c = -b.s; v.s = b.c; }
                if (v.ridge > 0) v.ridge = min1(b.ridge, v.z1 + max1(.4f, v.w * (b.ridge - b.z1) / b.w)) - .05f;
                h = begin(special ? SPECIAL : WING); h->wall = (uint8_t)wallc; h->roof = (uint8_t)roof; h->lit = (uint8_t)lit;
                body(&v, WALL, wallc, below, roof, s1 + .07f * parts, lit); DRESS
                end();
            }
        }
        angle[at] = (uint8_t)last;
    }
}

// ---- walls darken the ground beside them ----------------------------------------------------------------------------------------
static void feet(void) {
    for (int k = 0; k < TLEVELS; k++) wall[k] = filled(-1e9f);
    for (int i = 0; i < W.things; i++) {
        if (thing[i].kind > SPECIAL) continue;
        const Piece *a = piece + thing[i].first, *b = a + 1;                // sides 0 and 1: a long and a short one
        float w = b->len * .5f, p[2] = { a->v[0][0] + b->u[0] * w, a->v[0][1] + b->u[1] * w }, q[2] = { a->v[1][0] + b->u[0] * w,
            a->v[1][1] + b->u[1] * w };
        for (int e = 0; e < 2; e++) { float in_ = min1(w, a->len / 2); p[e] += a->u[e] * in_; q[e] -= a->u[e] * in_; }
        for (int k = 0; k < 2; k++) stamp(wall, k, p, q, w, 2.5f, 0);
    }
}

// ---- who stands where: things by the cell in which their middle lies --------------------------------------------------------------
static void cells(void) {
    int *start = mem((GN * GN + 2) * 4);
    uint16_t *in_cell = mem(MAXTHING * 2);
    #define SIDE(v) (int)max1(0, min1(GN - 1, (v) / GCELL + GN / 2))
    #define CELL(t) (SIDE((t).y) * GN + SIDE((t).x))
    for (int i = 0; i < W.things; i++) start[CELL(thing[i]) + 2]++;
    for (int i = 2; i < GN * GN + 2; i++) start[i] += start[i - 1];
    for (int i = 0; i < W.things; i++) in_cell[start[CELL(thing[i]) + 1]++] = (uint16_t)i;      // this moves start[c + 1] from the first to behind the last
    W.cell = start; W.in_cell = in_cell;
}

// ---- in the end the maps are packed, four bytes to a dot --------------------------------------------------------------------------
static void pack(void) {
    uint32_t *all = mem(TLEVELS * TN * TN * 4);
    for (int k = 0; k < TLEVELS; k++) {
        uint32_t *t = all + k * TN * TN;
        W.tex[k] = t;
        float u = (float)TUNIT / (TCELL << k);
        for (int i = 0; i < TN * TN; i++) {
            #define BYTE(v) (uint32_t)(int)max1(0, min1(255, (v) + .5f))
            t[i] = BYTE(128 + sea[k][i] * u) | BYTE(128 + street[k][i] * u) << 8 | BYTE(255 * sqrt1(shine[k][i] * (1 / 3.f))) << 16 | BYTE(-4 * wall[k][i]) << 24;
        }
    }
}

// x and y by hand from the map; z: the height of the thing itself
static Place place[] = {
    { "lighthouse", 387, -76, 0 }, { "church", -77.5f, 115.5f, 0 }, { "tinganes", 74, -66, 0 }, { "tip of tinganes", 122, -118, 0 },
        { "east harbour", 78, 40, 0 }, { "west harbour", -110, -40, 0 },
    { "old town", 34, -4, 0 }, { "ferry", 255, -335, 0 }, { "nolsoy", 6300, -1100, 0 } };
const Place *place_named(const char *name) {
    for (int i = 0; i < W.places; i++) {
        const char *a = place[i].name, *b = name;
        while (*a && *a == *b) a++, b++;
        if (*a == *b) return place + i;
    }
    return place;
}

const World *world(void) {
    if (W.pieces) return &W;
    double t = now();
    in = world_bin; lo = 0; hi = ~0u;
    for (int i = 0; i < 4; i++) x32 = x32 << 8 | *in++;
    Bit *head = fresh(1)[0];
    float s0 = num(head) * .1f, s1 = num(head) * .1f;
    piece = mem(MAXPIECE * sizeof(Piece)); thing = mem(MAXTHING * sizeof(Thing));
    W.piece = piece; W.thing = thing;
    town_h = wavelet(TG, TG, s0);
    islands(s1);
    coast(lines(0, 1));
    heights();
    streets(lines(1, 0));
    Lines piers = lines(1, 0);
    houses();
    feet();
    boats(piers);
    ferry(255, -335, -113 * (PI / 180), 165, 28);
    trawler(-112, -210, -54 * (PI / 180), 58, 11, INK); trawler(-62, -282, -56 * (PI / 180), 74, 13, INK);
    trawler(25, -470, -100 * (PI / 180), 46, 9.5f, WINE);
    lighthouse(387, -76, 13.6f, 1.75f);
    cells();
    pack();
    W.place = place; W.places = sizeof place / sizeof *place;
    for (int i = 0; i < W.places; i++) place[i].z = ground_at(place[i].x, place[i].y);
    W.unpacked = (float)(now() - t);
    return &W;
}
