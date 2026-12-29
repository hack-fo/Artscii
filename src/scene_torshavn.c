// scene_torshavn.c - a flight over the real Tórshavn, from the lighthouse through the harbour and up over the roofs.
//
// A computer has drawn the town in green wire. From the lighthouse a light goes out, a step further on every beat,
// and wherever it has been the town is real. Everything here is computed for the few samples per letter only:
//   hills   once per picture a table in polar coordinates round the lens: 1024 directions x 224 distances, and in it
//           the steepest slope seen so far. A ray meets the ground where that first exceeds its own slope: found in 4 to 8 steps.
//   houses  flat pieces with exact edges, near ones first, so that hidden samples cost next to nothing.
//   ground  one map with four bytes per dot: coast, streets, lamp light, walls (world.h).
//   water   what stands near the shore is drawn once more, upside down, through a lens that the waves bend.
#include "world.h"
#include "vec.h"

enum { DIRS = 1024, PITCH = DIRS + 16, RINGS = 224, MAXVIS = 12000, MAXFLAT = 24000, MAXROWS = 512, MAXDOT = 16000, BAND = 5, LINE = 1024 };
static const World *W;

// ---- the lens ------------------------------------------------------------------------------------------------------------
// A sample looks along f + X r + Y u, X from -wide to wide, Y from -tall to tall.
static struct { float p[3], r[3], u[3], f[3], wide, tall, px; } eye;

static float dot(const float *a, const float *b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
static void unit(float *a) { float k = 1 / sqrt1(dot(a, a) + 1e-20f); for (int i = 0; i < 3; i++) a[i] *= k; }
static void cross(float *o, const float *a, const float *b) {
    for (int i = 0; i < 3; i++) o[i] = a[(i + 1) % 3] * b[(i + 2) % 3] - a[(i + 2) % 3] * b[(i + 1) % 3];
}

// ---- the way: bar, place, what the lens looks at, how wide it sees ------------------------------------------------------------
static const float WAY[][8] = {
    { 0, 500, -240, 9, 387, -76, 16, .13f },                                // the lighthouse, through a long lens
    { 3, 456, -184, 12, 384, -78, 16, .20f },
    { 6, 378, -204, 18, 236, -80, 6, .44f },                                // past the port
    { 9, 262, -196, 12, 110, -70, 2, .52f },                                // down to the water
    { 12, 152, -170, 8, 72, -78, 1, .52f },
    { 14.5f, 75, -146, 8.5f, 48, -60, 2, .52f },                            // past Tinganes
    { 17, 0, -108, 13, -10, 0, 2, .52f },
    { 20, -95, -42, 25, -85, 100, 12, .52f },                               // the marina, and up
    { 23, -140, 50, 38, -50, 125, 12, .52f },
    { 26, -100, 165, 52, 10, 90, 0, .52f },                                 // round behind the church, over the roofs
    { 29, 10, 205, 60, 45, 60, -5, .52f },
    { 32, 120, 130, 66, 35, -60, -5, .54f } };
enum { KEYS = sizeof WAY / sizeof *WAY };
static float bend[KEYS][8];                                                 // second derivatives: a natural cubic spline has no kinks and no jerks

static void lay_way(void) {
    float d[KEYS] = { 0 };
    for (int c = 1; c < 8; c++) {
        for (int i = 1; i < KEYS - 1; i++) {                                // the usual three-band system, solved forwards ..
            float a = WAY[i][0] - WAY[i - 1][0], b = WAY[i + 1][0] - WAY[i][0], m = 2 * (a + b) - a * d[i - 1];
            d[i] = b / m;
            bend[i][c] = (6 * ((WAY[i + 1][c] - WAY[i][c]) / b - (WAY[i][c] - WAY[i - 1][c]) / a) - a * bend[i - 1][c]) / m;
        }
        for (int i = KEYS - 2; i > 0; i--) bend[i][c] -= d[i] * bend[i + 1][c];     // .. and backwards
    }
}
static void way(float bar, float *o) {
    int i = 0;
    while (i < KEYS - 2 && bar > WAY[i + 1][0]) i++;
    float h = WAY[i + 1][0] - WAY[i][0], b = (bar - WAY[i][0]) / h, a = 1 - b;
    for (int c = 1; c < 8; c++)
        o[c - 1] = a * WAY[i][c] + b * WAY[i + 1][c] + ((a * a * a - a) * bend[i][c] + (b * b * b - b) * bend[i + 1][c]) * h * h / 6;
}
// Where the lens is at this bar (tools/check_flight.py asks this as well).
void torshavn_eye(float bar, float aspect, float *p, float *r, float *u, float *f, float *wide, float *tall) {
    float a[7], b[7], c[7], up[3] = { 0, 0, 1 }, h = .5f;
    way(bar, a); way(bar - h, b); way(bar + h, c);
    for (int i = 0; i < 3; i++) { p[i] = a[i]; f[i] = a[i + 3] - a[i]; }
    unit(f);
    f[2] -= smooth1(3.5f, 8, bar) * (aspect > 1 ? .05f : .24f); unit(f);    // little sky, much town
    cross(r, f, up); unit(r);
    float pull = 0;                                                         // it leans into its turns, a little
    for (int i = 0; i < 2; i++) pull += (b[i] - 2 * a[i] + c[i]) / (h * h * 1.9f) * r[i];
    float lean = max1(-.30f, min1(.30f, pull * .030f)), s = sin1(lean), k = cos1(lean);
    cross(u, r, f);
    for (int i = 0; i < 3; i++) { float x = r[i], y = u[i]; r[i] = x * k - y * s; u[i] = y * k + x * s; }
    // upright or lying: the same picture area, only another cut
    *wide = a[6] * sqrt1(aspect / .5625f); *tall = *wide / aspect;
}

// ---- the light: what the music does -----------------------------------------------------------------------------------------
static struct { float x, y, now, first, last; } ring[2];                    // two places that send out rings, one on every beat of theirs
static struct { float x, y, z, reach, c[3]; } spot[8];
static struct { float x, y, r, side, seam, lamps, windows, wire, sky; } show;       // side 1: real inside the circle, -1: outside

static const float PINK[3] = { 1.f, .10f, .52f }, CYAN[3] = { .10f, .75f, 1.f }, VIOLET[3] = { .50f, .30f, 1.f };

static void light(const Beat *beat, float bar) {
    float n = floor1(bar * 4), in = bar * 4 - n;                            // whole beats, and the part of this one
    show.side = 1;
    if (bar < 6) {                                                          // the light grows round the lighthouse, a step on every beat
        #define REACH(q) ((q) < 0 ? 2 : (q) < 14 ? 4 + (q) * 2.2f : 35 + ((q) - 14) * 10.f)
        show.x = 387; show.y = -76; show.r = mix1(REACH(n - 1), REACH(n), 1 - exp1(-in * 7));
    } else if (bar < 20) { show.x = 387; show.y = -76; show.r = 125 + 3500 * pow1((bar - 6) / 2.4f, 1.8f); }        // and runs out over the town
    else if (bar < 24) { show.x = -77; show.y = 115; show.r = 3500 * pow1((bar - 20) / 1.4f, 1.8f); show.side = -1; }   // the machine takes it back,
    else if (bar < 30.5f) { show.x = 34; show.y = -4; show.r = 3500 * pow1((bar - 24) / 1.4f, 1.8f); }                  // but not for long
    else { show.x = 74; show.y = -66; show.r = 1400 * pow1(max1(0, (32 - bar) / 1.5f), 1.6f); }
    show.seam = .55f + .9f * exp1(-in * 5);
    show.sky = smooth1(150, 2200, show.r);
    if (show.side < 0) show.sky = 1 - show.sky;
    show.lamps = 1.1f + .9f * beat->snare; show.windows = 1.3f + 1.3f * beat->kick; show.wire = 1 + .7f * beat->kick;

    // Rings: one on every beat, first from the lighthouse, later from the water between the quays.
    ring[0].x = 387; ring[0].y = -76; ring[0].first = 0; ring[0].last = 24;
    ring[1].x = 40; ring[1].y = -150; ring[1].first = 25; ring[1].last = 122;
    ring[0].now = ring[1].now = bar * 4;
    // Coloured lamps that stand in the old town; the drums play on them.
    static const float S[7][4] = { { 74, -66, 22, 0 }, { 34, -4, 24, 1 }, { 112, 28, 16, 2 }, { -52, 34, 16, 1 }, { -77, 96, 50, 1 }, 
        { -186, 40, 16, 0 }, { -150, -40, 14, 2 } };
    float on = .7f + .9f * beat->kick + .5f * beat->low;
    for (int i = 0; i < 7; i++) {
        const float *c = S[i][3] == 0 ? PINK : S[i][3] == 1 ? VIOLET : CYAN;
        spot[i].x = S[i][0]; spot[i].y = S[i][1]; spot[i].z = S[i][2]; spot[i].reach = 75;
        for (int k = 0; k < 3; k++) spot[i].c[k] = c[k] * on;
    }
    spot[7].x = 387; spot[7].y = -76; spot[7].z = 24; spot[7].reach = 60;
    for (int k = 0; k < 3; k++) spot[7].c[k] = VIOLET[k] * (.8f + beat->kick);
}

// ---- the hills ------------------------------------------------------------------------------------------------------------------
static float *steep;                                                        // steep[ring][direction]
static struct { float c, s, most, per; float radius[RINGS]; int level[RINGS]; } polar;     // heading, half the angle covered, directions per radian

static void one_wedge(void *unused, int wedge) {
    (void)unused;
    enum { WEDGE = DIRS / 16 };
    int a0 = wedge * WEDGE;
    f8 c[WEDGE / 8], s[WEDGE / 8], top[WEDGE / 8];
    for (int i = 0; i < WEDGE / 8; i++) {
        f8 a = steps8((a0 + i * 8) / polar.per - polar.most, 1 / polar.per), x = vcos(a), y = vsin(a);
        c[i] = x * polar.c - y * polar.s; s[i] = x * polar.s + y * polar.c; top[i] = F(-1e9f);
    }
    for (int r = 0; r < RINGS; r++) {
        float R = polar.radius[r], cell = 1.f / (HCELL << polar.level[r]);
        const float *h = W->h[polar.level[r]];
        for (int i = 0; i < WEDGE / 8; i++) {
            f8 x = vmin(vmax((c[i] * R + eye.p[0]) * cell + HN / 2, F(0)), F(HN - 1.01f)),
                y = vmin(vmax((s[i] * R + eye.p[1]) * cell + HN / 2, F(0)), F(HN - 1.01f));
            f8 u = vfloor(x), v = vfloor(y);
            i8 at = _mm256_cvtps_epi32(v * HN + u);
            x -= u; y -= v;
            f8 q = vmix(vmix(_mm256_i32gather_ps(h, at, 4), _mm256_i32gather_ps(h + 1, at, 4), x),
                vmix(_mm256_i32gather_ps(h + HN, at, 4), _mm256_i32gather_ps(h + HN + 1, at, 4), x), y);
            top[i] = vmax(top[i], (q - eye.p[2]) * (1 / R));
            _mm256_store_ps(steep + r * PITCH + a0 + i * 8, top[i]);
        }
    }
}
static void hills(void) {
    float h = sqrt1(eye.f[0] * eye.f[0] + eye.f[1] * eye.f[1]) + 1e-9f;
    polar.c = eye.f[0] / h; polar.s = eye.f[1] / h; polar.most = 0;
    for (int i = 0; i < 9; i++) {                                           // how far to the side does the picture reach?
        float X = (i % 3 - 1) * eye.wide, Y = (i / 3 - 1) * eye.tall, d[2];
        for (int k = 0; k < 2; k++) d[k] = eye.f[k] + X * eye.r[k] + Y * eye.u[k];
        float a = atan1(d[1] * polar.c - d[0] * polar.s, d[0] * polar.c + d[1] * polar.s);
        polar.most = max1(polar.most, a < 0 ? -a : a);
    }
    float X = eye.r[2] / eye.f[2], Y = eye.u[2] / eye.f[2];                 // straight down is in the picture: all round
    if (eye.f[2] < 0 && X * X < eye.wide * eye.wide && Y * Y < eye.tall * eye.tall) polar.most = PI;
    polar.most = min1(PI, polar.most * 1.02f + .01f);
    polar.per = (DIRS - 1) / (2 * polar.most);
    float far = max1(max1(eye.p[0], -eye.p[0]), max1(eye.p[1], -eye.p[1]));
    for (int i = 0; i < RINGS; i++) {                                       // the finest grid that is fine enough, and wide enough
        float R = polar.radius[i];
        int k = 0;
        while (k < HLEVELS - 1 && (R * .03f > (HCELL << k) || far + R > (HCELL << k) * (HN / 2 - 2))) k++;
        polar.level[i] = k;
    }
    par_for(16, one_wedge, 0);
}

// The last ring that is still below the ray. start: a ring below it, step: how far to look, in halves.
VEC i8 last_below(i8 start, int step, i8 dir, f8 slope) {
    for (; step; step >>= 1) {
        i8 q = _mm256_add_epi32(start, I(step)), in = _mm256_min_epi32(q, I(RINGS - 1));
        f8 s = _mm256_i32gather_ps(steep, _mm256_add_epi32(_mm256_mullo_epi32(in, I(PITCH)), dir), 4);
        start = _mm256_blendv_epi8(start, in, _mm256_castps_si256(lt(s, slope)));
    }
    return start;
}
// Along these directions: how far to the ground (in lengths of d), or 1e9. z: something already stands there. ring: the answer of the row above.
VEC f8 to_ground(v3 d, f8 z, i8 *ring, int first) {
    f8 h = vsqrt(d.x * d.x + d.y * d.y) + 1e-9f, slope = d.z / h;
    f8 a = vatan2(d.y * polar.c - d.x * polar.s, d.x * polar.c + d.y * polar.s);
    i8 dir = _mm256_cvtps_epi32(vmin(vmax((a + polar.most) * polar.per, F(0)), F(DIRS - 1)));
    // Nothing on the way as far as the house that stands there (or the horizon)? Then one look is enough.
    i8 until = _mm256_min_epi32(_mm256_cvttps_epi32(vlog(vmax(vmin(z * h, F(60000)) * .5f, F(1))) * ((RINGS - 1) / 10.02f) + 2.f), I(RINGS - 1));
    f8 hit = _mm256_cmp_ps(_mm256_i32gather_ps(steep, _mm256_add_epi32(_mm256_mullo_epi32(until, I(PITCH)), dir), 4), slope, _CMP_GE_OQ);
    if (!any(hit)) { *ring = I(-1); return F(1e9f); }
    i8 at, low_ = _mm256_max_epi32(_mm256_sub_epi32(*ring, I(8)), I(-1));    // mostly it is one of the 8 rings before or after the last one
    int sure = 0;
    if (!first) {
        at = last_below(low_, 8, dir, slope);
        i8 doubt = _mm256_or_si256(_mm256_andnot_si256(_mm256_cmpeq_epi32(at, I(-1)), _mm256_cmpeq_epi32(at, low_)),
            _mm256_cmpeq_epi32(at, _mm256_add_epi32(low_, I(15))));
        sure = !any(both(hit, _mm256_castsi256_ps(doubt)));
    }
    if (!sure) at = last_below(I(-1), 128, dir, slope);
    *ring = at;
    i8 lo = _mm256_max_epi32(at, I(0)), hi = _mm256_min_epi32(_mm256_add_epi32(at, I(1)), I(RINGS - 1));
    f8 r0 = _mm256_i32gather_ps(polar.radius, lo, 4), r1 = _mm256_i32gather_ps(polar.radius, hi, 4);
    f8 s0 = _mm256_i32gather_ps(steep, _mm256_add_epi32(_mm256_mullo_epi32(lo, I(PITCH)), dir), 4),
        s1 = _mm256_i32gather_ps(steep, _mm256_add_epi32(_mm256_mullo_epi32(hi, I(PITCH)), dir), 4);
    f8 below = vmax(r0 * (slope - s0), F(0)), above = vmax(r1 * (s1 - slope), F(0));      // straight from ring to ring
    return sel(hit, (r0 + (r1 - r0) * below / (below + above + 1e-9f)) / h, F(1e9f));
}

// ---- the map under a point: coast, street (metres), lamp light, distance to a wall ------------------------------------------------
typedef struct { f8 coast, street, lamp, wall; } Map;
ONCE Map map_at(f8 x, f8 y, f8 dot) {
    f8 far = vmax(vabs(x), vabs(y));
    i8 k = I(0);
    for (int i = 0; i < TLEVELS - 1; i++) k = _mm256_sub_epi32(k, _mm256_castps_si256(either(gt(dot, F(6.f * (1 << i))),
        gt(far, F(1000.f * (1 << i))))));
    f8 cell = _mm256_cvtepi32_ps(_mm256_sllv_epi32(I(TCELL), k));
    x = vmin(vmax(x / cell + TN / 2, F(0)), F(TN - 1.01f)); y = vmin(vmax(y / cell + TN / 2, F(0)), F(TN - 1.01f));
    f8 u = vfloor(x), v = vfloor(y);
    i8 at = _mm256_add_epi32(_mm256_cvtps_epi32(v * TN + u), _mm256_mullo_epi32(k, I(TN * TN)));
    // all four bytes at once, in 16-bit halves; the weights add up to 256
    i8 wx = _mm256_cvtps_epi32((x - u) * 256.f), wy = _mm256_cvtps_epi32((y - v) * 256.f), w3 = _mm256_srli_epi32(_mm256_mullo_epi16(wx, wy), 8);
    i8 w1 = _mm256_sub_epi32(wx, w3), w2 = _mm256_sub_epi32(wy, w3), w0 = _mm256_sub_epi32(_mm256_sub_epi32(I(256), wx), w2);
    i8 even = I(0), odd = I(0), low = I(0x00ff00ff);
    const int *t = (const int *)W->tex[0];
    #define TAP(o, w) { i8 q = _mm256_i32gather_epi32(t + (o), at, 4), ww = _mm256_or_si256(w, _mm256_slli_epi32(w, 16)); \
        even = _mm256_add_epi16(even, _mm256_mullo_epi16(_mm256_and_si256(q, low), ww)); \
        odd = _mm256_add_epi16(odd, _mm256_mullo_epi16(_mm256_and_si256(_mm256_srli_epi32(q, 8), low), ww)); }
    TAP(0, w0) TAP(1, w1) TAP(TN, w2) TAP(TN + 1, w3)
    #define LOW(q) _mm256_cvtepi32_ps(_mm256_and_si256(q, I(0xffff)))
    #define HIGH(q) _mm256_cvtepi32_ps(_mm256_srli_epi32(q, 16))
    f8 lamp = HIGH(even) * (1 / 65280.f);
    return (Map){ (LOW(even) * (1 / 256.f) - 128.f) * cell * (1.f / TUNIT), (LOW(odd) * (1 / 256.f) - 128.f) * cell * (1.f / TUNIT),
        lamp * lamp * 3.f, HIGH(odd) * (1 / 1024.f) };
}

// ---- colours -----------------------------------------------------------------------------------------------------------------------
VEC v3 paint3(const float *c) { return V1(c[0], c[1], c[2]); }
VEC v3 glow3(v3 c, v3 l, f8 k) { return V(mad(l.x, k, c.x), mad(l.y, k, c.y), mad(l.z, k, c.z)); }       // c + l k
// how much of a line of this width the dot sees
VEC f8 line_at(f8 x, f8 half, f8 dot) { return clamp01((half - vabs(x)) / dot + .5f); }
VEC f8 nearest(f8 x, f8 step) { return x - vround(x / step) * step; }

#define WIRE_COLOUR V1(.08f, 1.f, .70f)
VEC v3 sky(v3 d) {                                                          // purple, darker upwards, a last light over the horizon
    f8 e = vmax(d.z * inv_sqrt(dot3(d, d)), F(0)), k = vexp(e * -3.2f);
    return V(.018f + .075f * k, .008f + .018f * k, .058f + .150f * k);
}
VEC v3 grid_sky(v3 d) {                                                     // what the computer knows of the sky: 24 meridians and some parallels
    f8 q = inv_sqrt(dot3(d, d)), az = vatan2(d.y, d.x) * (24 / TAU), el = vasin(d.z * q) * (18 / PI), h = vsqrt(d.x * d.x + d.y * d.y) * q + 1e-4f;
    f8 a = vmax(line_at(nearest(az, F(1)), .010f / h, .016f / h), line_at(nearest(el, F(1)), F(.008f), F(.016f)));
    return mul3(WIRE_COLOUR, .016f + .11f * a);
}
// Spots and rings on a point. How much of the rings a thing takes is its own affair.
ONCE v3 spots(v3 P, v3 N) {
    v3 c = V1(0, 0, 0);
    for (int i = 0; i < 8; i++) {
        v3 l = V(spot[i].x - P.x, spot[i].y - P.y, spot[i].z - P.z);
        f8 q = dot3(l, l), k = clamp01(1.f - q / (spot[i].reach * spot[i].reach));
        if (!any(gt(k, F(0)))) continue;
        c = glow3(c, paint3(spot[i].c), k * k * (.25f + .75f * vmax(dot3(N, l) * inv_sqrt(q + 1.f), F(0))));
    }
    return c;
}
ONCE v3 rings(v3 P) {
    v3 c = V1(0, 0, 0);
    #define RING 62.f                                                       // metres from ring to ring: one beat of 0.345 s
    for (int i = 0; i < 2; i++) {
        if (ring[i].now < ring[i].first || ring[i].now > ring[i].last + 12) continue;
        // no loop over the rings: the distance says which beat has just come by here, and how far it is from here
        f8 x = P.x - ring[i].x, y = P.y - ring[i].y, r = vsqrt(x * x + y * y) * (1 / RING), q = ring[i].now - r, n = vround(q);
        f8 off = (q - n) * RING / (4.f + r * 2.2f), odd = lt(vfract(n * .5f), F(.25f));
        off = 1.f / (1.f + off * off);
        f8 k = keep(both(gt(n, F(ring[i].first - .5f)), lt(n, F(ring[i].last))), off * off * vexp(r * -.36f));
        c = add3(c, sel3(odd, mul3(paint3(CYAN), k * .75f), mul3(paint3(PINK), k * 1.2f)));
    }
    return c;
}

// 1 where the light has been, 0 where it has not; seam: the edge of it
VEC f8 lit_up(v3 P, f8 dot, f8 *seam) {
    f8 x = P.x - show.x, y = P.y - show.y, r = vsqrt(x * x + y * y) - show.r, w = vmax(F(.5f), dot * 1.3f), q = r / w;
    *seam = vexp(-.5f * q * q) * show.seam;
    return lt(r * show.side, F(0));
}
static int lit_at(float x, float y) { x -= show.x; y -= show.y; return (x * x + y * y < show.r * show.r) == (show.side > 0); }
VEC f8 fade(f8 t) { return 1.4f / (1.f + t * (1 / 200.f)); }                 // the wire gets thinner with distance

// ---- pieces of houses ------------------------------------------------------------------------------------------------------------------
// edges a X + b Y + c >= 0 inside, 1 / distance = w[0] X + w[1] Y + w[2]
typedef struct { float e[5][3], w[3], x0, x1, y0, y1; const Piece *p; } Flat;
typedef struct { float x, y, t, size, c[3]; int kind; } Dot;                // lamps, and houses that are too far away to have edges
enum { LAMP, FAR_HOUSE, STREAK };                                           // STREAK: a lamp in the water
typedef struct {
    Flat *flat;
    int *order, *room, *in_row, flats, seen, mirror;                        // things from near to far, and where their pieces go
    int row_start[MAXROWS + 1];                                             // which pieces a row of letters needs
    float *ball[4];                                                         // balls round the things that are asked, and their numbers
    int *id, balls;
} Pass;
static Pass direct, upside;                                                 // the world, and the part of it near the water, turned over at z = 0
static Dot *dots;
static int dotted, *dot_row, dot_start[MAXROWS + 1], cell_rows;
static float paint[32][4];                                                  // the colours of the map, stronger
#define WAVES .045f                                                         // how far the waves throw a mirrored thing about, at distance 1

static void project(void *pass, int part) {
    const Pass *a = pass;
    const float up = a->mirror ? -1 : 1;
    for (int n = part * 32; n < part * 32 + 32 && n < a->seen; n++) {
        const Thing *t = W->thing + a->order[n];
        for (int i = 0; i < t->count; i++) {
            const Piece *p = W->piece + t->first + i;
            Flat *o = a->flat + a->room[n] + i;
            float N[3] = { p->n[0], p->n[1], p->n[2] * up }, back = p->n[3] - dot(N, eye.p), q[5][3], m = 1e9f;
            o->p = 0;
            if (back > -.01f) continue;                                     // it looks away from us
            int c = p->corners;
            o->x0 = o->y0 = 1e9f; o->x1 = o->y1 = -1e9f;
            for (int k = 0; k < c; k++) {
                float d[3] = { p->v[k][0] - eye.p[0], p->v[k][1] - eye.p[1], p->v[k][2] * up - eye.p[2] };
                q[k][0] = dot(d, eye.r); q[k][1] = dot(d, eye.u); q[k][2] = dot(d, eye.f);
                m = min1(m, q[k][2]);
                float z = 1 / max1(q[k][2], .1f), x = q[k][0] * z, y = q[k][1] * z;
                o->x0 = min1(o->x0, x); o->x1 = max1(o->x1, x); o->y0 = min1(o->y0, y); o->y1 = max1(o->y1, y);
            }
            if (m < .3f) { o->x0 = o->y0 = -9; o->x1 = o->y1 = 9; }         // partly behind the lens: the edges alone decide
            if (o->x1 < -eye.wide || o->x0 > eye.wide || o->y1 < -eye.tall || o->y0 > eye.tall) continue;
            for (int k = 0; k < 5; k++) {
                const float *a = q[k < c ? k : 0], *b = q[k < c ? (k + 1) % c : 1];     // turned over, the corners run the other way
                float x = a[1] * b[2] - a[2] * b[1], y = a[2] * b[0] - a[0] * b[2], z = a[0] * b[1] - a[1] * b[0],
                    s = up / sqrt1(x * x + y * y + 1e-12f);
                o->e[k][0] = x * s; o->e[k][1] = y * s; o->e[k][2] = z * s;
            }
            o->w[0] = dot(N, eye.r) / back; o->w[1] = dot(N, eye.u) / back; o->w[2] = dot(N, eye.f) / back;
            o->p = p;
        }
    }
}

static void add_dot(float x, float y, float z, float size, const float *c, float k, int kind) {
    float d[3] = { x - eye.p[0], y - eye.p[1], z - eye.p[2] }, t = dot(d, eye.f);
    if (t < 1 || dotted == MAXDOT) return;
    float X = dot(d, eye.r) / t, Y = dot(d, eye.u) / t;
    if (X < -eye.wide || X > eye.wide || Y < -eye.tall || Y > eye.tall) return;
    dots[dotted++] = (Dot){ X, Y, t, size / t, { c[0] * k, c[1] * k, c[2] * k }, kind };
}

static void things(Pass *a) {
    // Four planes hold the picture; what lies outside of one of them is not seen. Near ones first, by a counting sort.
    float side[4][3];
    for (int i = 0; i < 3; i++) {
        side[0][i] = eye.f[i] * eye.wide + eye.r[i]; side[1][i] = eye.f[i] * eye.wide - eye.r[i];
        side[2][i] = eye.f[i] * eye.tall + eye.u[i]; side[3][i] = eye.f[i] * eye.tall - eye.u[i];
    }
    for (int i = 0; i < 4; i++) unit(side[i]);
    static float key[MAXVIS]; static int found[MAXVIS];
    int n = 0, count[257] = { 0 };
    for (int i = 0; i < a->balls; i += 8) {
        f8 x = _mm256_load_ps(a->ball[0] + i) - eye.p[0], y = _mm256_load_ps(a->ball[1] + i) - eye.p[1],
            z = _mm256_load_ps(a->ball[2] + i) - eye.p[2], r = _mm256_load_ps(a->ball[3] + i);
        f8 in = gt(x * eye.f[0] + y * eye.f[1] + z * eye.f[2], -r);
        for (int s = 0; s < 4; s++) in = both(in, gt(x * side[s][0] + y * side[s][1] + z * side[s][2], -r));
        int m = any(in);
        if (!m) continue;
        f8 d = vsqrt(x * x + y * y + z * z);
        for (; m; m &= m - 1) {
            int k = __builtin_ctz(m), id = a->id[i + k];
            const Thing *t = W->thing + id;
            if (i + k >= a->balls) break;
            if (t->r < d[k] * eye.px * 1.4f) {                              // smaller than a letter's dot: one dot, in the colour of wall and roof
                if (t->kind == JETTY || a->mirror) continue;
                float c[3], lamp = hash1(id, 3) < .30f ? 1.f : .10f;
                static const float wire[3] = { .02f, .25f, .17f };
                for (int e = 0; e < 3; e++)
                    c[e] = !lit_at(t->x, t->y) ? wire[e] * 280 / (200 + d[k])
                         : (paint[t->wall][e] + paint[t->roof][e]) * (.02f + 40 / (d[k] + 300)) + world_colour[22][e] * lamp * .16f * show.windows;
                add_dot(t->x, t->y, t->z, t->r * .8f, c, 1, FAR_HOUSE);
                continue;
            }
            float q = min1(255, 20 * (vlog(F(d[k] + 1))[0]));
            found[n] = id; key[n++] = q; count[(int)q + 1]++;
        }
    }
    for (int i = 0; i < 256; i++) count[i + 1] += count[i];
    for (int i = 0; i < n; i++) a->order[count[(int)key[i]]++] = found[i];
    a->seen = a->flats = 0;
    for (int i = 0; i < n && a->flats < MAXFLAT - 200; i++) { a->room[a->seen++] = a->flats; a->flats += W->thing[a->order[i]].count; }
    par_for((a->seen + 31) / 32, project, a);

    // Which row of letters needs which piece: count, add up, write down. The order stays from near to far.
    #define ROW(v) (int)max1(0, min1((float)cell_rows - 1, (1 - (v) / eye.tall) * .5f * cell_rows))
    int *start = a->row_start, total = 0;
    float more = a->mirror ? WAVES : 0;
    for (int i = 0; i <= cell_rows; i++) start[i] = 0;
    for (int pass = 0; pass < 2; pass++) {
        for (int i = 0; i < a->flats; i++) {
            const Flat *o = a->flat + i;
            if (!o->p) continue;
            for (int r = ROW(o->y1 + more), e = ROW(o->y0 - more); r <= e; r++) { if (pass) a->in_row[start[r]++] = i; else start[r]++, total++; }
        }
        if (!pass) {
            for (int r = 0, sum = 0; r <= cell_rows; r++) { int c = start[r]; start[r] = sum; sum += c; }
            if (total > 8 * MAXFLAT) { for (int r = 0; r <= cell_rows; r++) start[r] = 0; return; }
        }
    }
    for (int r = cell_rows; r > 0; r--) start[r] = start[r - 1];
    start[0] = 0;
}
static uint8_t *near_sea;                                                   // lamps that have a mirror image
static void lamps(void) {
    static const float warm[3] = { 1.f, .62f, .24f }, cold[3] = { .86f, .80f, 1.f };
    for (int i = 0; i < W->lamps; i++) {
        const Lamp *l = W->lamp + i;
        float x = l->x - eye.p[0], y = l->y - eye.p[1], d = x * x + y * y;
        if (x * eye.f[0] + y * eye.f[1] < -50 || d > 2.5e7f) continue;
        if (!lit_at(l->x, l->y)) continue;                                  // the wire town has no lamps
        const float *c = l->e > 1.1f ? cold : warm;
        add_dot(l->x, l->y, l->z, .32f, c, show.lamps * (1.5f + 60000 / (d + 40000)), LAMP);
        if (near_sea[i] && d < 1e6f) add_dot(l->x, l->y, -l->z, .5f, c, show.lamps * .9f, STREAK);
    }
    for (int i = 0; i <= cell_rows; i++) dot_start[i] = 0;
    for (int pass = 0; pass < 2; pass++) {
        for (int i = 0; i < dotted; i++) {
            float s = dots[i].kind == STREAK ? WAVES : max1(dots[i].size, eye.px) * 1.6f;
            for (int r = ROW(dots[i].y + s), e = ROW(dots[i].y - s); r <= e; r++) if (pass) dot_row[dot_start[r]++] = i; else dot_start[r]++;
        }
        if (!pass) for (int r = 0, sum = 0; r <= cell_rows; r++) { int c = dot_start[r]; dot_start[r] = sum; sum += c; }
    }
    for (int r = cell_rows; r > 0; r--) dot_start[r] = dot_start[r - 1];
    dot_start[0] = 0;
}

// ---- once per picture -------------------------------------------------------------------------------------------------------------------
static void init(void) {
    W = world();
    lay_way();
    steep = mem(PITCH * RINGS * 4);
    for (int i = 0; i < RINGS; i++) polar.radius[i] = 2 * exp1(i * (10.02f / (RINGS - 1)));
    dots = mem(MAXDOT * sizeof(Dot)); dot_row = mem(4 * MAXDOT * 4); near_sea = mem(W->lamps);
    for (int i = 0; i < W->lamps; i++) near_sea[i] = shore_at(W->lamp[i].x, W->lamp[i].y) < 40;
    for (int k = 0; k < 2; k++) {
        Pass *a = k ? &upside : &direct;
        a->mirror = k;
        a->flat = mem(MAXFLAT * sizeof(Flat)); a->order = mem(MAXVIS * 4); a->room = mem(MAXVIS * 4); a->in_row = mem(8 * MAXFLAT * 4);
        a->id = mem((W->things + 8) * 4);
        for (int c = 0; c < 4; c++) a->ball[c] = mem((W->things + 8) * 4);
        for (int i = 0; i < W->things; i++) {
            const Thing *t = W->thing + i;
            if (k && (t->kind == JETTY || shore_at(t->x, t->y) > 45)) continue;     // too far inland for a mirror image
            a->ball[0][a->balls] = t->x; a->ball[1][a->balls] = t->y; a->ball[2][a->balls] = k ? -t->z : t->z; a->ball[3][a->balls] = t->r;
            a->id[a->balls++] = i;
        }
    }
    for (int i = 0; i < 32; i++) {
        const float *c = world_colour[i];
        float g = (c[0] + c[1] + c[2]) / 3;
        // black houses are a little blue at night
        for (int k = 0; k < 3; k++) paint[i][k] = max1(.004f, g + (c[k] - g) * 1.5f) + (g < .12f ? .02f + .02f * k : 0);
    }
}
static void frame(const Beat *beat, int cols, int rows, float aspect) {
    float bar = beat->k * 32;
    torshavn_eye(bar, aspect, eye.p, eye.r, eye.u, eye.f, &eye.wide, &eye.tall);
    eye.px = 2 * eye.wide / (cols * 3); cell_rows = rows < MAXROWS ? rows : MAXROWS;
    light(beat, bar);
    hills();
    dotted = 0;
    things(&direct); things(&upside);
    lamps();
}

// ---- per sample ----------------------------------------------------------------------------------------------------------------------------
#define NIGHT V1(.55f, .45f, 1.10f)                                          // what comes from the sky, everywhere
#define MOON V1(1.15f, .98f, 1.70f)
static const float MOONWARD[3] = { -.42f, -.62f, .66f };

// A house, a boat, the lighthouse: P is on piece p, edge = distance to its nearest edge in dots.
ONCE v3 surface(const Piece *p, v3 P, f8 t, f8 dot, f8 edge, f8 *made) {
    f8 seam, on = lit_up(P, dot, &seam);
    v3 N = paint3(p->n), c = V1(0, 0, 0), ring_ = rings(P);
    int m = any(on), lights = p->made == GLOW;
    *made = F(M_WALL);
    if (m) {                                                                // the real thing
        v3 body = paint3(paint[p->colour]), shine = V1(0, 0, 0);
        f8 x = P.x * p->u[0] + P.y * p->u[1] - p->o, y = P.z - p->foot;
        float sun = max1(0, p->n[0] * MOONWARD[0] + p->n[1] * MOONWARD[1] + p->n[2] * MOONWARD[2]);
        v3 l = add3(glow3(NIGHT, MOON, F(sun)), spots(P, N));
        if (p->made <= FLAT) {
            Map g = map_at(P.x + p->n[0] * 1.3f, P.y + p->n[1] * 1.3f, dot);
            f8 up = vmax(y - 1.5f, F(0));
            l = glow3(l, V1(1.f, .60f, .26f), g.lamp * show.lamps * .9f / (1.f + up * up * .035f));
        }
        if (p->made == WALL || p->made == CABINS) {                         // rows of windows; far away their mean
            int ship = p->made == CABINS;
            float high = ship ? min1(2.8f, p->tall) : 2.75f, low = ship ? 0 : p->old ? .95f : .45f,
                wide = ship ? (p->tall < 2.2f ? p->len : 2.5f) : p->len > 26 ? 3.3f : 2.7f;
            int across = (int)max1(1, (p->len - .5f) / wide + .5f);
            wide = p->len / across;
            f8 below = lt(y, F(ship ? -1.f : p->old ? 1.7f : .8f));
            body = sel3(below, paint3(paint[p->below]), body);
            f8 i = vfloor(x / wide), j = vfloor((y - low) / high), fx = x - (i + .5f) * wide, fy = y - low - (j + .55f) * high;
            float hw = ship && p->tall < 2.2f ? p->len * .42f : min1(.55f, wide * .3f), hh = ship && p->tall < 2.2f ? p->tall * .26f : .66f;
            f8 far = smooth(F(.7f), F(1.8f), dot), pane = line_at(fx, F(hw), dot) * line_at(fy, F(hh), dot);
            pane = vmix(pane, F(4 * hw * hh / (wide * high)), far);
            pane = keep(both(gt(j, F(-1)), lt((j + .9f) * high + low, F(p->tall))), pane);
            f8 who = hash(i + p->seed * 977.f, j + p->seed * 577.f), share = F(p->lit / 255.f),
                burns = vmix(keep(lt(who, share), F(1)), share * .8f, far);
            v3 w = sel3(lt(vfract(who * 7.f), F(.72f)), V1(1.f, .62f, .24f), sel3(lt(vfract(who * 7.f), F(.86f)), V1(.60f, .72f, 1.f),
                V1(1.f, .22f, .60f)));
            shine = mul3(w, pane * burns * show.windows);
            body = mul3(body, 1.f - .85f * pane);
            *made = sel(gt(pane * burns, F(.3f)), F(M_LAMP), *made);
        } else if (p->made == ROOF || p->made == FLAT) {
            *made = F(M_ROOF);
            if (p->made == FLAT) body = mul3(body, 1.f - .45f * line_at(nearest(x, F(4.2f)), F(.12f), vmax(dot, F(.1f))));
            else body = mul3(body, .82f + .30f * keep(gt(vfract(x * .55f), F(.5f)), F(smooth1(1.6f, .5f, dot[0]))));
        } else if (p->made == GLOW) { shine = mul3(body, F(1.6f + 1.4f * show.wire)); *made = F(M_LAMP); }
        else if (p->made == CLOCK) {                                        // the face of the church clock, always a little before midnight
            f8 cx = x - p->len * .5f, cy = y - 3.6f, r = vsqrt(cx * cx + cy * cy), in = clamp01((2.f - r) / dot + .5f);
            f8 hand = vmax(line_at(cx + .18f * cy, F(.12f), dot) * keep(both(gt(cy, F(0)), lt(r, F(1.6f))), F(1)),
                line_at(cx + .5f * cy, F(.16f), dot) * keep(both(gt(cy, F(0)), lt(r, F(1.1f))), F(1)));
            shine = mul3(V1(1.f, .88f, .60f), in * (1.f - hand) * 1.1f);
        } else if (p->made == HULL) {
            f8 k = y / p->tall;
            body = sel3(both(gt(k, F(.62f)), lt(k, F(.82f))), paint3(paint[p->below]), body);
        }
        // floodlight
        if (p->lit && p->made >= PLAIN && p->made != CABINS && p->made != GLOW) shine = glow3(shine, body, F(p->lit * (.42f / 255)));
        // Near things are bright and coloured, far ones small dark shapes with a light here and there.
        f8 near = vexp(t * (-1 / 420.f));
        c = V(body.x * l.x, body.y * l.y, body.z * l.z);
        f8 grey = (c.x + c.y + c.z) * (1.f - near);
        c = V(mad(c.x, near, grey * .045f), mad(c.y, near, grey * .035f), mad(c.z, near, grey * .115f));
        c = add3(glow3(c, shine, .35f + .65f * near), mul3(ring_, .20f + .9f * clamp01(1.4f - edge)));
        if (p->made == FLAT) c = glow3(c, V1(.30f, .24f, .62f), clamp01(1.5f - edge) * near);     // the rim of a flat roof
    }
    if (m != 255) {                                                         // the wire: edges, and hardly anything else
        int boat = p->made == HULL || p->made == CABINS;                    // they lie close together: thin lines, not too bright
        f8 k = clamp01(1.45f + (boat ? 0 : 60.f) / (t + 30.f) - edge) * fade(t) * (show.wire * (boat ? .4f : 1));
        if (lights) k = F(1.2f);
        v3 w = add3(mul3(WIRE_COLOUR, .012f + k * .95f), mul3(ring_, .04f + .7f * k));
        c = sel3(on, c, w);
        *made = sel(on, *made, F(M_WIRE));
    }
    return glow3(c, paint3(PINK), seam);
}

// The ground, the streets, the quay.
VEC v3 earth(v3 P, f8 t, f8 dot, Map g, f8 quay, f8 slope, f8 *made) {
    f8 seam, on = lit_up(P, dot, &seam);
    v3 c = V1(0, 0, 0), ring_ = rings(P);
    int m = any(on);
    f8 street = clamp01(g.street / dot + .5f) / (1.f + dot * .06f), close = clamp01(g.wall * .25f);
    if (m) {
        // Dark blue ground, lilac streets, and round every lamp its pool of light: yellow-green on the grass.
        f8 rough = noise(P.x * .13f, P.y * .13f), pool = g.lamp * show.lamps, paved = vmax(street, smooth(F(16), F(8), g.coast));
        c = mix3(V1(.012f, .012f, .080f), V1(.095f, .072f, .215f), vmax(street, paved * .4f));
        c = mul3(c, .55f + .9f * rough);
        c = glow3(c, mix3(V1(.22f, .19f, .015f), V1(.21f, .15f, .23f), paved), pool * (.7f + .4f * rough));
        c = glow3(c, spots(P, V1(0, 0, 1)), F(.13f));
        c = mul3(c, .30f + .70f * close);                                   // dark along the walls
        c = add3(c, mul3(ring_, .04f + .85f * street));                     // the beat runs through the streets
        c = mul3(c, .40f + .60f * vexp(t * (-1 / 700.f)));
        c = sel3(quay, V1(.016f, .012f, .050f), c);
    }
    if (m != 255) {
        // height lines and a grid; the further away the wider
        f8 step = sel(lt(dot, F(.35f)), F(8), sel(lt(dot, F(1.2f)), F(20), sel(lt(dot, F(5)), F(80), F(320)))), up = step * .25f;
        f8 half = dot * .6f, high = line_at(nearest(P.z, up), dot * slope * .6f + .02f, vmax(dot * slope, F(.05f)));
        f8 grid = vmax(line_at(nearest(P.x, step), half, dot), line_at(nearest(P.y, step), half, dot));
        f8 k = vmax(vmax(high * clamp01(slope * 6.f), grid * .55f), street * .22f);
        k = sel(quay, F(.10f), vmax(k, clamp01(1.4f - vabs(g.coast) / dot)));     // the edge of the quay
        v3 w = add3(mul3(WIRE_COLOUR, .008f + k * .75f * fade(t) * show.wire), mul3(ring_, .16f + .9f * k));
        c = sel3(on, c, w);
        *made = sel(on, F(M_ANY), F(M_WIRE));
    } else *made = F(M_ANY);
    return glow3(c, paint3(PINK), seam);
}

// wave: how it throws the mirror image about; glance: how much of a mirror it is
VEC v3 water(v3 P, v3 d, f8 t, f8 dot, f8 coast, float time, f8 *made, f8 *wave_, f8 *glance_) {
    f8 seam, on = lit_up(P, dot, &seam);
    v3 c = V1(0, 0, 0), ring_ = rings(P);
    int m = any(on);
    f8 down = vmax(-d.z * inv_sqrt(dot3(d, d)), F(.02f)), glance = vexp(down * -3.5f);       // the flatter, the more of a mirror
    // waves lie across the line of sight, and further away one sees only the long ones
    f8 fx = P.x * eye.r[0] + P.y * eye.r[1], fy = P.x * eye.r[1] - P.y * eye.r[0], k1 = 1.f / (1.f + dot * .5f);
    f8 wave = (noise(fx * .09f + time * .3f, fy * .30f - time * .5f) - .5f) * (.4f + .6f * k1) + (noise(fx * .35f - time * .4f,
        fy * 1.1f + time * .8f) - .5f) * k1 * k1;
    *wave_ = wave; *glance_ = glance;
    if (m) {
        c = mix3(V1(.014f, .020f, .125f), V1(.050f, .035f, .185f), clamp01(glance + wave * .8f));
        c = glow3(c, V1(.09f, .12f, .55f), clamp01(wave * 3.f - .40f) * (.60f + glance));
        c = glow3(c, spots(V(P.x, P.y, P.z), V1(0, 0, 1)), .08f + .35f * clamp01(wave * 2.f));
        c = add3(c, mul3(ring_, clamp01(.55f + wave * 1.6f) * (.50f + .60f * smooth(F(10), F(60), t))));
        c = glow3(c, V1(.22f, .24f, .40f), clamp01(1.f - vabs(coast + 1.2f) / vmax(dot, F(.8f))) * .5f);    // a bright line where it meets the land
    }
    if (m != 255) {
        f8 step = sel(lt(dot, F(.35f)), F(16), sel(lt(dot, F(1.2f)), F(40), F(160))), half = dot * .5f;
        f8 k = vmax(line_at(nearest(P.x, step), half, dot), line_at(nearest(P.y, step), half, dot));
        k = vmax(k, clamp01(1.3f - vabs(coast) / dot));                  // the coast itself
        v3 w = add3(mul3(WIRE_COLOUR, .006f + k * .55f * fade(t) * show.wire), mul3(ring_, .30f + .9f * k));
        c = sel3(on, c, w);
    }
    *made = sel(on, F(M_WATER), F(M_WIRE));
    return glow3(c, paint3(PINK), seam);
}

static void rows(const Beat *beat, Field *o, int y0, int y1) {
    const int pitch = row_len(o), w = o->w;
    const float sx = 2 * eye.wide / w, sy = 2 * eye.tall / o->h;
    #define PUT(m, c, t, made) { \
        _mm256_store_ps(R + x, sel(m, (c).x, _mm256_load_ps(R + x))); _mm256_store_ps(G + x, sel(m, (c).y, _mm256_load_ps(G + x))); \
        _mm256_store_ps(B + x, sel(m, (c).z, _mm256_load_ps(B + x))); _mm256_store_ps(Z + x, sel(m, t, _mm256_load_ps(Z + x))); \
        _mm256_store_ps(M + x, sel(m, made, _mm256_load_ps(M + x))); }
    #define ROWS(y) float *R = o->r + (size_t)(y) * pitch, *G = o->g + (size_t)(y) * pitch, *B = o->b + (size_t)(y) * pitch, \
        *Z = o->z + (size_t)(y) * pitch, *M = o->m + (size_t)(y) * pitch; (void)R; (void)G; (void)B; (void)M; (void)Z
    #define RAY(X, Y) V(mad(X, F(eye.r[0]), F(eye.f[0] + (Y) * eye.u[0])), mad(X, F(eye.r[1]), F(eye.f[1] + (Y) * eye.u[1])), \
        mad(X, F(eye.r[2]), F(eye.f[2] + (Y) * eye.u[2])))
    for (int y = y0; y < y1; y++) { ROWS(y); for (int x = 0; x < pitch; x += 8) _mm256_store_ps(Z + x, F(1e9f)); }

    int row = y0 / o->sy;
    const v3 at = paint3(eye.p);
    // 1. the pieces, near ones first
    if (row < cell_rows) for (int n = direct.row_start[row]; n < direct.row_start[row + 1]; n++) {
        const Flat *q = direct.flat + direct.in_row[n];
        for (int y = y0; y < y1; y++) {
            float Y = eye.tall - (y + .5f) * sy, l = max1(q->x0, -eye.wide), r = min1(q->x1, eye.wide);
            if (Y > q->y1 || Y < q->y0) continue;
            for (int k = 0; k < 5; k++) {                                   // where the row enters and leaves
                float a = q->e[k][0], c = -(q->e[k][1] * Y + q->e[k][2]);
                if (a > 1e-7f) l = max1(l, c / a); else if (a < -1e-7f) r = min1(r, c / a); else if (c > 0) l = 1e9f;
            }
            int a = (int)((l + eye.wide) / sx + .5f), b = (int)((r + eye.wide) / sx - .5f + 1) - 1;       // first and last sample inside
            if (a < 0) a = 0;
            if (b > w - 1) b = w - 1;
            if (l > r || a > b) continue;
            ROWS(y);
            for (int x = a & ~7; x <= b; x += 8) {
                f8 i = steps8((float)x, 1), X = i * sx + (sx * .5f - eye.wide), t = 1.f / mad(X, F(q->w[0]), F(q->w[1] * Y + q->w[2]));
                f8 m = both(both(gt(i, F(a - .5f)), lt(i, F(b + .5f))), both(lt(t, _mm256_load_ps(Z + x)), gt(t, F(0))));
                if (!any(m)) continue;
                f8 edge = F(1e9f), made;
                for (int k = 0; k < 5; k++) edge = vmin(edge, mad(X, F(q->e[k][0]), F(q->e[k][1] * Y + q->e[k][2])));
                v3 c = surface(q->p, along(at, RAY(X, Y), t), t, t * eye.px, edge * (1 / eye.px), &made);
                PUT(m, c, t, made)
            }
        }
    }
    // 2. ground, sea and sky behind them; for the water also what the mirror needs
    _Alignas(32) float depth[BAND][LINE], bendx[BAND][LINE], bendy[BAND][LINE], shiny[BAND][LINE];
    int mirror = y1 - y0 <= BAND && pitch <= LINE && row < cell_rows && upside.row_start[row + 1] > upside.row_start[row], anywhere = 0;
    if (mirror) for (int y = 0; y < y1 - y0; y++) for (int x = 0; x < pitch; x += 8) _mm256_store_ps(depth[y] + x, F(0));
    i8 ring[LINE / 8];
    for (int y = y0; y < y1; y++) {
        ROWS(y);
        float Y = eye.tall - (y + .5f) * sy;
        for (int x = 0; x < w; x += 8) {
            v3 d = RAY(steps8((x + .5f) * sx - eye.wide, sx), Y);
            f8 z = _mm256_load_ps(Z + x), land = to_ground(d, z, ring + x / 8 % (LINE / 8), y == y0 || pitch > LINE),
                sea = sel(lt(d.z, F(-1e-5f)), -eye.p[2] / d.z, F(1e9f)), made;
            f8 t = vmin(land, sea), open = both(lt(t, z), lt(t, F(9e4f)));
            f8 none = both(gt(z, F(9e8f)), _mm256_cmp_ps(t, F(9e4f), _CMP_GE_OQ));
            if (any(none)) {
                v3 c = show.sky < 1 ? mix3(grid_sky(d), sky(d), F(show.sky)) : sky(d);
                PUT(none, c, z, F(M_SKY))
            }
            if (!any(open)) continue;
            // a dot on level ground is longer than high
            f8 long_ = vsqrt(dot3(d, d)), dot = t * eye.px, flat_ = dot / vmax(vabs(d.z) / long_, F(.12f));
            v3 P = along(at, d, t);
            Map g = map_at(P.x, P.y, dot * 1.5f);
            // The ground runs on under the water a little. Where that is hit, the ray goes on to the sea, or to the wall of the quay.
            f8 town = lt(vmax(vabs(P.x), vabs(P.y)), F(3900)), dry = both(lt(land, sea),
                either(gt(g.coast, F(0)), but(lt(F(0), F(1)), town))), quay = F(0);
            f8 on = but(both(open, lt(land, sea)), dry);
            if (any(on)) {
                t = sel(on, sea, t); dot = t * eye.px;
                P = along(at, d, t);
                Map h = map_at(P.x, P.y, dot * 1.5f);
                quay = both(on, gt(h.coast, F(0)));
                g.coast = sel(on, h.coast, g.coast); g.street = sel(on, F(-99), g.street); g.lamp = sel(on, h.lamp, g.lamp);
                dry = either(dry, quay);
            }
            f8 mean = vsqrt(dot * flat_);
            f8 ground = both(open, dry), wet = but(open, dry);
            if (any(ground)) { v3 c = earth(P, t, mean, g, quay, F(.12f) + smooth(F(400), F(1500), t) * .25f, &made); PUT(ground, c, t, made) }
            if (any(wet)) {
                f8 wave, glance;
                v3 c = water(P, d, t, mean, g.coast, beat->t, &made, &wave, &glance);
                PUT(wet, c, t, made)
                if (mirror) {
                    f8 k = keep(wet, F(1)), dist = 1.f / (1.f + t * .004f);
                    _mm256_store_ps(depth[y - y0] + x, keep(wet, F(1e9f)));
                    _mm256_store_ps(bendx[y - y0] + x, wave * k * (WAVES * .35f) * dist);
                    _mm256_store_ps(bendy[y - y0] + x, wave * k * (WAVES * 1.9f) * dist);
                    _mm256_store_ps(shiny[y - y0] + x, glance * k);
                    anywhere |= any(wet);
                }
            }
        }
    }
    // 3. the houses and ships in the water: every sample looks a little beside itself, as the wave there tells it
    if (anywhere) for (int n = upside.row_start[row]; n < upside.row_start[row + 1]; n++) {
        const Flat *q = upside.flat + upside.in_row[n];
        int a = (int)max1(0, (q->x0 - WAVES * .35f + eye.wide) / sx) & ~7, b = (int)min1((float)w - 1, (q->x1 + WAVES * .35f + eye.wide) / sx);
        for (int y = y0; y < y1; y++) {
            ROWS(y);
            for (int x = a; x <= b; x += 8) {
                f8 z = _mm256_load_ps(depth[y - y0] + x), m = gt(z, F(9e8f));       // water that has not found its image yet
                if (!any(m)) continue;
                f8 X = steps8((x + .5f) * sx - eye.wide, sx) + _mm256_load_ps(bendx[y - y0] + x),
                    Y = F(eye.tall - (y + .5f) * sy) + _mm256_load_ps(bendy[y - y0] + x), edge = F(1e9f), made;
                for (int k = 0; k < 5; k++) edge = vmin(edge, mad(X, F(q->e[k][0]), mad(Y, F(q->e[k][1]), F(q->e[k][2]))));
                f8 t = 1.f / mad(X, F(q->w[0]), mad(Y, F(q->w[1]), F(q->w[2])));
                m = both(m, both(gt(edge, F(0)), gt(t, F(0))));
                if (!any(m)) continue;
                v3 P = along(at, V(mad(X, F(eye.r[0]), mad(Y, F(eye.u[0]), F(eye.f[0]))),
                    mad(X, F(eye.r[1]), mad(Y, F(eye.u[1]), F(eye.f[1]))), mad(X, F(eye.r[2]), mad(Y, F(eye.u[2]), F(eye.f[2])))), t);
                P.z = -P.z;
                v3 c = surface(q->p, P, t, t * eye.px, edge * (1 / eye.px), &made);
                f8 k = keep(m, _mm256_load_ps(shiny[y - y0] + x) * .85f);
                _mm256_store_ps(depth[y - y0] + x, sel(m, t, z));
                #define BLEND(C, v) _mm256_store_ps(C + x, vmix(_mm256_load_ps(C + x), v, k));
                BLEND(R, c.x) BLEND(G, c.y) BLEND(B, c.z)
            }
        }
    }
    // 4. lamps, and houses too far away to have edges
    if (row < cell_rows) for (int n = dot_start[row]; n < dot_start[row + 1]; n++) {
        const Dot *q = dots + dot_row[n];
        if (q->kind == STREAK) {                                            // each bit of water shows the lamp if its wave throws the look there
            float cx = (q->x + eye.wide) / sx - .5f, wide = max1(q->size, .8f * sx), high = max1(q->size, .012f);
            if (anywhere) for (int y = y0; y < y1; y++) for (int x = (int)max1(0, cx - 8); x < w && x < cx + 8; x++) {
                if (depth[y - y0][x] <= 0) continue;
                float X = (x + .5f) * sx - eye.wide + bendx[y - y0][x] - q->x, Y = eye.tall - (y + .5f) * sy + bendy[y - y0][x] - q->y;
                float v = (1 - (X < 0 ? -X : X) / wide) * (1 - (Y < 0 ? -Y : Y) / high);
                if (X > wide || X < -wide || Y > high || Y < -high) continue;
                ROWS(y);
                R[x] += q->c[0] * v; G[x] += q->c[1] * v; B[x] += q->c[2] * v;
            }
            continue;
        }
        float cx = (q->x + eye.wide) / sx - .5f, cy = (eye.tall - q->y) / sy - .5f, s = min1(2.4f, max1(q->size / sx, .55f)),
            k = min1(1, q->size / sx / .55f + (q->kind == LAMP ? .35f : 0));
        int a = (int)max1(0, cx - s - .5f), b = (int)min1((float)w - 1, cx + s + .5f);
        for (int y = y0; y < y1; y++) {
            ROWS(y);
            for (int x = a; x <= b; x++) {
                float v = k * max1(0, min1(1, s + .5f - sqrt1((x - cx) * (x - cx) + (y - cy) * (y - cy))));
                if (q->t > Z[x] * 1.01f + 1 || v <= 0) continue;
                float old = q->kind == LAMP ? 1 : 1 - v;
                R[x] = R[x] * old + q->c[0] * v; G[x] = G[x] * old + q->c[1] * v; B[x] = B[x] * old + q->c[2] * v;
                if (v > .4f) M[x] = M_LAMP;
            }
        }
    }
    // 5. what lies behind nothing is nothing; the letters want real distances
    for (int y = y0; y < y1; y++) { ROWS(y); for (int x = 0; x < pitch; x += 8) { f8 z = _mm256_load_ps(Z + x);
        _mm256_store_ps(Z + x, keep(lt(z, F(9e8f)), z)); } }
}

const Scene scene_torshavn = { "torshavn", 32, init, frame, rows };
