// The drone's eye: exact fisheye lens, depth and object per pixel, painted afterwards.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#ifdef __AVX2__
#include <immintrin.h>
#endif
#include <vector>
struct V { float x, y, z; };
static inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V operator*(V a, float k) { return {a.x * k, a.y * k, a.z * k}; }
static inline V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static inline void operator+=(V &a, V b) { a.x += b.x; a.y += b.y; a.z += b.z; }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V cross(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline float len(V a) { return sqrtf(dot(a, a)); }
static inline V norm(V a) { return a * (1.f / (len(a) + 1e-12f)); }
static inline V mix(V a, V b, float t) { return a + (b - a) * t; }
static inline float clamp(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float sat(float x) { return clamp(x, 0, 1); }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
static inline float ss(float a, float b, float x) { float t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static inline float fract(float x) { return x - floorf(x); }
static inline uint32_t hu(uint32_t x) { x ^= x >> 16; x *= 0x7feb352dU; x ^= x >> 15; x *= 0x846ca68bU; x ^= x >> 16; return x; }
static inline float h1(int a, int b = 0, int c = 0) { return (hu((uint32_t)a * 73856093U ^ (uint32_t)b * 19349663U ^ (uint32_t)c * 83492791U ^ 0x9e3779b9U) >> 8) * (1.f / 16777216.f); }
static inline float noise2(float x, float y, int s = 0) {
    float fx = floorf(x), fy = floorf(y); int i = (int)fx, j = (int)fy; x -= fx; y -= fy; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y);
    return mixf(mixf(h1(i, j, s), h1(i + 1, j, s), x), mixf(h1(i, j + 1, s), h1(i + 1, j + 1, s), x), y);
}
static inline float fbm2(float x, float y, int s = 0, int o = 3) { float v = 0, a = .5f, n = 0; for (int i = 0; i < o; i++) { v += a * noise2(x, y, s + i); n += a; a *= .5f; x = x * 2.03f + 17.1f; y = y * 2.03f + 9.7f; } return v / n; }
static inline float noise3(V p, int s = 0) { float f = floorf(p.z); float w = p.z - f; w = w * w * (3 - 2 * w); int k = (int)f; return mixf(noise2(p.x, p.y, s + k * 131), noise2(p.x, p.y, s + k * 131 + 131), w); }

// ---------------------------------------------------------------- picture and lens
static int W = 0, H = 0, N = 0;
static std::vector<float> RX, RY, RZ, Z, C, C2; static std::vector<int> ID; static std::vector<uint8_t> MAT;
struct Cam { V p, r, u, f; float k, foc, cx, cy, far_, cosm, sinm, tm; bool flip; } cam;
enum { SKY = -1, GROUND = -2, WATER = -3, TUBE = -10, CAPS = -1000 };
static void size(int w, int h) {                          // room for the largest picture asked for is kept
    W = w; H = h; N = w * h; if (N + 32 <= (int)ID.size()) return;
    for (auto *v : {&RX, &RY, &RZ, &Z}) v->assign(N + 32, 0); C.assign(N * 3 + 96, 0); C2.assign(N * 3 + 96, 0); ID.assign(N + 32, SKY); MAT.assign(N + 32, 0);
}
static float WL = 0, SEA = 0;                                    // the water's level; for the reflection the world is turned over around it and seen from the same place
static inline V eye(V p) { return {p.x, cam.flip ? 2 * WL - p.y : p.y, p.z}; }
static inline V ray(int i) { return {RX[i], RY[i], RZ[i]}; }
// k = 0: an ordinary lens; k = 1: an action camera, and with a short focal length a tiny planet
static void lens(V p, const float *R, float foc, float k, float cx, float cy, bool flip) {
    cam = {p, {R[0], R[1], R[2]}, {R[3], R[4], R[5]}, {R[6], R[7], R[8]}, k, foc, cx, cy, 90000.f, 0, 0, 0, flip};
    float g = 1.f / (foc * (1 + k)); float low = 1;
    for (int y = 0; y < H; y++) {
        float qy = (cy - y - .5f) * g; float *rx = &RX[y * W], *ry = &RY[y * W], *rz = &RZ[y * W];
#pragma GCC ivdep
        for (int x = 0; x < W; x++) {
            float qx = (x + .5f - cx) * g, q2 = qx * qx + qy * qy, ca = 1.f / sqrtf(1 + q2), q = sqrtf(q2), s = q * k * ca, c = sqrtf(std::max(0.f, 1 - s * s)), sn = q * ca * c + ca * s, co = ca * c - q * ca * s, m = q > 1e-7f ? sn / q : 1.f + k;
            float a = qx * m, b = qy * m;
            rx[x] = a * cam.r.x + b * cam.u.x + co * cam.f.x; ry[x] = a * cam.r.y + b * cam.u.y + co * cam.f.y; rz[x] = a * cam.r.z + b * cam.u.z + co * cam.f.z;
        }
    }
    for (int i : {0, W - 1, (H - 1) * W, H * W - 1, (H / 2) * W, W / 2}) low = std::min(low, dot(ray(i), cam.f));
    cam.cosm = low; cam.tm = acosf(clamp(low, -1, 1)) + .03f; cam.sinm = sinf(cam.tm);
}
// q: seen from the lens. False if it is behind everything the lens can show.
static inline bool project(V q, float &sx, float &sy, float &d) {
    d = len(q); float den = cam.k * d + dot(q, cam.f); if (den < d * .02f + 1e-5f) return false;
    float s = cam.foc * (1 + cam.k) / den; sx = cam.cx + dot(q, cam.r) * s; sy = cam.cy - dot(q, cam.u) * s; return true;
}
static inline bool seen(V c, float r) {          // a ball, against the cone of view
    V q = c - cam.p; float d = len(q); if (d < r * 1.05f + .5f) return true; if (d - r > cam.far_) return false;
    float a = acosf(clamp(dot(q, cam.f) / d, -1, 1)); return a - asinf(std::min(1.f, r / d)) < cam.tm;
}
static inline float pix(float t) { return t / cam.foc; }                                                   // how wide one picture point is out there

// ---------------------------------------------------------------- the ground may bend, jump and roll up; every bend can be undone
#ifdef SHEET
struct Bend { float on, ox, oz, dx, dz, s0, R, amax; float jump, jr, jw, wob, wk, wph;
    float R1, q1, R2, q2, A, Lw, flat, shade, cy, jx, jz, jon, hs, tw; } B = {0, 0, 0, 0, -1, 0, 1e9f, 4.2f, 0, 0, 40, 0, .02f, 0};
static float ground(float x, float z);
static float SEG[128]; static int SEGN = 0;                  // the sheet cut into so many slices along its length, each lifted by so many metres
static float FT1 = 0, FT2 = 0;                               // how far round the last point asked for lies, on the small and on the big circle
static inline float along(float x, float z) { return (x - B.ox) * B.dx + (z - B.oz) * B.dz; }
static inline float across(float x, float z) { return -(x - B.ox) * B.dz + (z - B.oz) * B.dx; }
static inline bool onsheet(float x, float z, float m = 0) { return B.on < 1.5f || (fabsf(along(x, z)) <= B.A + m && fabsf(across(x, z)) <= B.Lw + m); }
#else
struct Bend { float on, ox, oz, dx, dz, s0, R, amax; float jump, jr, jw, wob, wk, wph; } B = {0, 0, 0, 0, -1, 0, 1e9f, 4.2f, 0, 0, 40, 0, .02f, 0};
#endif
static inline float hop(float x, float z) {
#ifdef SHEET
    float y = 0, ox = B.jon > .5f ? B.jx : B.ox, oz = B.jon > .5f ? B.jz : B.oz; if (B.jump != 0) { float d = sqrtf((x - ox) * (x - ox) + (z - oz) * (z - oz)), q = (d - B.jr) / B.jw; if (fabsf(q) < 3.2f) y += B.jump * expf(-q * q); }
    if (B.wob != 0) { float d = sqrtf((x - ox) * (x - ox) + (z - oz) * (z - oz)); y += B.wob * sinf(d * B.wk - B.wph) * ss(0, 60, d); }
    if (SEGN > 0) { float u = (along(x, z) / B.A * .5f + .5f) * SEGN - .5f; int i = (int)floorf(u); float f = ss(.36f, .64f, u - i); y += mixf(SEG[((i % SEGN) + SEGN) % SEGN], SEG[(((i + 1) % SEGN) + SEGN) % SEGN], f); }
    return y;
#else
    float y = 0; if (B.jump != 0) { float d = sqrtf((x - B.ox) * (x - B.ox) + (z - B.oz) * (z - B.oz)), q = (d - B.jr) / B.jw; if (fabsf(q) < 3.2f) y += B.jump * expf(-q * q); }
    if (B.wob != 0) { float d = sqrtf((x - B.ox) * (x - B.ox) + (z - B.oz) * (z - B.oz)); y += B.wob * sinf(d * B.wk - B.wph) * ss(0, 60, d); } return y;
#endif
}
#ifdef FOLD
// on = 2: a flap. The land goes straight on after the bend (a book that closes), and it is planed on the way: LEVEL takes the mean slope of the land away
static float LVW = 0, LVS = 50; static int LVN = 0; static float LVT[256];
static inline float level(float a) { if (LVW == 0 || LVN < 2 || a <= B.s0) return 0; float q = (a - B.s0) / LVS; int i = std::min((int)q, LVN - 2); return LVW * (LVT[i] + (LVT[i + 1] - LVT[i]) * std::min(1.f, q - i)); }
#elif defined(SHEET)
// A sheet cut out of the town, 2 A long and 2 Lw wide: rolled up across (R1, q1), and what comes of it bent round lengthwise (R2, q2): flat, a pipe, a doughnut.
// R > 0: the middle of the circle is above, the houses stand on the inside; R < 0: they stand on the outside.
static inline bool roll2(V &p) {
    if (!onsheet(p.x, p.z, 40)) return false; float a = along(p.x, p.z), l = across(p.x, p.z), h = p.y; if (B.flat > 0) h -= B.flat * ground(p.x, p.z) - .7f * B.flat; h *= B.hs; float Y = h, Lx = l, Ax = a, t1 = B.q1 * l + B.tw * a;
    if (B.q1 != 0) { float r = B.R1 - h; Y = B.R1 - r * cosf(t1); Lx = r * sinf(t1); } if (B.q2 != 0) { float r = B.R2 - Y, t = a * B.q2; Y = B.R2 - r * cosf(t); Ax = r * sinf(t); }
    p.x = B.ox + Ax * B.dx - Lx * B.dz; p.z = B.oz + Ax * B.dz + Lx * B.dx; p.y = B.cy + Y; return true;
}
static inline V unroll2(V p) {
    float a = along(p.x, p.z), l = across(p.x, p.z), Y = p.y - B.cy; FT1 = FT2 = 0;
    if (B.q2 != 0) { float s = B.R2 > 0 ? 1.f : -1.f, u = a * s, v = (B.R2 - Y) * s; FT2 = atan2f(u, v); Y = B.R2 - s * sqrtf(u * u + v * v); a = FT2 / B.q2; }
    if (B.q1 != 0) { float s = B.R1 > 0 ? 1.f : -1.f, u = l * s, v = (B.R1 - Y) * s; FT1 = atan2f(u, v); Y = B.R1 - s * sqrtf(u * u + v * v); float t = FT1 - B.tw * a; t -= 6.2831853f * floorf(t / 6.2831853f + .5f); l = t / B.q1; }
    p.x = B.ox + a * B.dx - l * B.dz; p.z = B.oz + a * B.dz + l * B.dx; p.y = Y / B.hs; if (B.flat > 0) p.y += B.flat * ground(p.x, p.z) - .7f * B.flat; return p;
}
// directions at the last point asked for: up from the sheet, along it, across it
static inline void frame2(V &ea, V &el, V &eu) {
    float c1 = cosf(FT1), s1 = sinf(FT1), c2 = cosf(FT2), s2 = sinf(FT2); auto w = [](float a, float l, float y) { return V{a * B.dx - l * B.dz, y, a * B.dz + l * B.dx}; };
    ea = w(c2, 0, s2); el = w(-s1 * s2, c1, s1 * c2); eu = w(-c1 * s2, -s1, c1 * c2);
}
static inline V outward(V n) { if (B.on < 1.5f) return n; V ea, el, eu; frame2(ea, el, eu); return ea * (n.x * B.dx + n.z * B.dz) + el * (-n.x * B.dz + n.z * B.dx) + eu * n.y; }     // from the sheet into the world
static inline V inward(V d) { if (B.on < 1.5f) return d; V ea, el, eu; frame2(ea, el, eu); float a = dot(d, ea), l = dot(d, el); return {a * B.dx - l * B.dz, dot(d, eu), a * B.dz + l * B.dx}; }
#endif
static inline bool roll(V &p) {
#ifdef SHEET
    if (B.on < .5f) return true; if (B.on > 1.5f) return roll2(p);
#else
    if (B.on < .5f) return true;
#endif
    float a = (p.x - B.ox) * B.dx + (p.z - B.oz) * B.dz, l = -(p.x - B.ox) * B.dz + (p.z - B.oz) * B.dx; if (a <= B.s0) return true;
#ifdef FOLD
    float q = (a - B.s0) / B.R;
    if (B.on > 1.5f) { p.y -= level(a); if (q > B.amax) { float s = (q - B.amax) * B.R, c = cosf(B.amax), n = sinf(B.amax), r = B.R - p.y; a = B.s0 + r * n + s * c; p.y = B.R - r * c + s * n; p.x = B.ox + a * B.dx - l * B.dz; p.z = B.oz + a * B.dz + l * B.dx; return true; } }
    if (q > B.amax) return false; float r = B.R - p.y; a = B.s0 + r * sinf(q); p.y = B.R - r * cosf(q); p.x = B.ox + a * B.dx - l * B.dz; p.z = B.oz + a * B.dz + l * B.dx; return true;
#else
    float q = (a - B.s0) / B.R; if (q > B.amax) return false; float r = B.R - p.y; a = B.s0 + r * sinf(q); p.y = B.R - r * cosf(q); p.x = B.ox + a * B.dx - l * B.dz; p.z = B.oz + a * B.dz + l * B.dx; return true;
#endif
}
static inline V unroll(V p) {
#ifdef SHEET
    if (B.on < .5f) return p; if (B.on > 1.5f) return unroll2(p);
#else
    if (B.on < .5f) return p;
#endif
#ifdef FOLD
    float a = (p.x - B.ox) * B.dx + (p.z - B.oz) * B.dz, l = -(p.x - B.ox) * B.dz + (p.z - B.oz) * B.dx, u = a - B.s0, v = B.R - p.y;
    if (B.on > 1.5f) {
        float y = u <= 0 ? p.y : 1e9f, o = a, c = cosf(B.amax), n = sinf(B.amax), X = u - B.R * n, Y = p.y - B.R + B.R * c, s = X * c + Y * n, h = -X * n + Y * c;
        if (s >= 0 && fabsf(h) < fabsf(y)) { y = h; o = B.s0 + B.amax * B.R + s; }
        float q = atan2f(u, v); if (q < 0) q += 6.2831853f; if (q <= B.amax && u * u + v * v > 0) { h = B.R - sqrtf(u * u + v * v); if (fabsf(h) < fabsf(y)) { y = h; o = B.s0 + q * B.R; } }
        if (o > B.s0) y += level(o);
        p.y = y; p.x = B.ox + o * B.dx - l * B.dz; p.z = B.oz + o * B.dz + l * B.dx; return p;
    }
    if (u <= 0 && v > 0) return p;
#else
    float a = (p.x - B.ox) * B.dx + (p.z - B.oz) * B.dz, l = -(p.x - B.ox) * B.dz + (p.z - B.oz) * B.dx, u = a - B.s0, v = B.R - p.y; if (u <= 0 && v > 0) return p;
#endif
    float q = atan2f(u, v); if (q < 0) q += 6.2831853f; float r = sqrtf(u * u + v * v); p.y = B.R - r; a = B.s0 + q * B.R; p.x = B.ox + a * B.dx - l * B.dz; p.z = B.oz + a * B.dz + l * B.dx; return p;
}

// ---------------------------------------------------------------- convex pieces, edges exact under any lens
typedef bool (*Keep)(V);          // may drop single points, e.g. ground that is really water
#ifdef __AVX2__
static void fill(const V *v, int n, int id, V nn, float dn, int x0, int x1, int y0, int y1, Keep keep) {
    V c = v[0]; for (int i = 1; i < n; i++) c += v[i];
    __m256 ex[6], ey[6], ez[6]; float sg = 0;
    for (int i = 0; i < n; i++) { V e = cross(v[i], v[(i + 1) % n]); if (!i || sg == 0) sg = dot(e, c); if (sg < 0) e = e * -1.f; ex[i] = _mm256_set1_ps(e.x); ey[i] = _mm256_set1_ps(e.y); ez[i] = _mm256_set1_ps(e.z); }
    __m256 nx = _mm256_set1_ps(nn.x), ny = _mm256_set1_ps(nn.y), nz = _mm256_set1_ps(nn.z), D = _mm256_set1_ps(dn), zero = _mm256_setzero_ps(); __m256i I = _mm256_set1_epi32(id);
    static const int32_t mk[16] = {-1, -1, -1, -1, -1, -1, -1, -1, 0, 0, 0, 0, 0, 0, 0, 0};
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x += 8) {
        int i = y * W + x; __m256 rx = _mm256_loadu_ps(&RX[i]), ry = _mm256_loadu_ps(&RY[i]), rz = _mm256_loadu_ps(&RZ[i]);
        int left = x1 - x + 1; __m256 m = left >= 8 ? _mm256_castsi256_ps(_mm256_set1_epi32(-1)) : _mm256_castsi256_ps(_mm256_loadu_si256((const __m256i *)(mk + 8 - left)));
        for (int e = 0; e < n; e++) m = _mm256_and_ps(m, _mm256_cmp_ps(_mm256_fmadd_ps(ex[e], rx, _mm256_fmadd_ps(ey[e], ry, _mm256_mul_ps(ez[e], rz))), zero, _CMP_GE_OQ));
        if (!_mm256_movemask_ps(m)) continue;
        __m256 t = _mm256_div_ps(D, _mm256_fmadd_ps(nx, rx, _mm256_fmadd_ps(ny, ry, _mm256_mul_ps(nz, rz)))), z = _mm256_loadu_ps(&Z[i]);
        m = _mm256_and_ps(m, _mm256_and_ps(_mm256_cmp_ps(t, z, _CMP_LT_OQ), _mm256_cmp_ps(t, _mm256_set1_ps(.02f), _CMP_GT_OQ))); int b = _mm256_movemask_ps(m); if (!b) continue;
        if (keep || cam.flip) {
            alignas(32) float T[8]; _mm256_store_ps(T, t);
            for (int j = 0; j < 8; j++) if (b >> j & 1) { V p = cam.p + ray(i + j) * T[j]; if ((cam.flip && p.y > WL - .12f) || (keep && !keep(p))) continue; Z[i + j] = T[j]; ID[i + j] = id; }
        } else { _mm256_storeu_ps(&Z[i], _mm256_blendv_ps(z, t, m)); _mm256_maskstore_epi32(&ID[i], _mm256_castps_si256(m), I); }
    }
}
#else                             // other processors (for example Apple's): the same, one pixel after the other
static void fill(const V *v, int n, int id, V nn, float dn, int x0, int x1, int y0, int y1, Keep keep) {
    V c = v[0], E[6]; for (int i = 1; i < n; i++) c += v[i];
    float sg = 0; for (int i = 0; i < n; i++) { V e = cross(v[i], v[(i + 1) % n]); if (!i || sg == 0) sg = dot(e, c); E[i] = sg < 0 ? e * -1.f : e; }
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
        int i = y * W + x; V r = {RX[i], RY[i], RZ[i]}; bool in = true; for (int e = 0; e < n && in; e++) in = dot(E[e], r) >= 0; if (!in) continue;
        float t = dn / dot(nn, r); if (!(t < Z[i] && t > .02f)) continue;
        if (keep || cam.flip) { V p = cam.p + ray(i) * t; if ((cam.flip && p.y > WL - .12f) || (keep && !keep(p))) continue; }
        Z[i] = t; ID[i] = id;
    }
}
#endif
static void chop(V a, V b, V c, int id, V nn, float dn, Keep keep, int depth) {
    V m = (a + b + c) * (1.f / 3); float r = std::max(len(a - m), std::max(len(b - m), len(c - m))), d = len(m);
    if (d > r) { float g = acosf(clamp(dot(m, cam.f) / d, -1, 1)); if (g - asinf(std::min(1.f, r / d)) > cam.tm) return; }
    if (d < r * 3.2f && depth < 9) { V p = (a + b) * .5f, q = (b + c) * .5f, s = (c + a) * .5f; chop(a, p, s, id, nn, dn, keep, depth + 1); chop(p, b, q, id, nn, dn, keep, depth + 1); chop(s, q, c, id, nn, dn, keep, depth + 1); chop(p, q, s, id, nn, dn, keep, depth + 1); return; }
    float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f, sx, sy, e; V t[3] = {a, b, c};
    for (V &q : t) { if (!project(q, sx, sy, e)) return; x0 = std::min(x0, sx); x1 = std::max(x1, sx); y0 = std::min(y0, sy); y1 = std::max(y1, sy); }
    float o = 1.5f + .06f * (x1 - x0 + y1 - y0); int X0 = std::max(0, (int)floorf(x0 - o)), X1 = std::min(W - 1, (int)ceilf(x1 + o)), Y0 = std::max(0, (int)floorf(y0 - o)), Y1 = std::min(H - 1, (int)ceilf(y1 + o));
    if (X0 <= X1 && Y0 <= Y1) fill(t, 3, id, nn, dn, X0, X1, Y0, Y1, keep);
}
// v: corners seen from the lens
static void piece(const V *v, int n, int id, bool cull, Keep keep = nullptr) {
    V nn = cross(v[1] - v[0], v[2] - v[0]); if (n > 3) nn = nn + cross(v[2] - v[0], v[3] - v[0]); float dn = dot(nn, v[0]);
    if (cam.flip) { if (cull && dn <= 0) return; } else if (cull && dn >= 0) return;
    float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f, sx, sy, d, dm = 1e9f, sz = 0; bool ok = true;
    for (int i = 0; i < n; i++) { if (!project(v[i], sx, sy, d)) { ok = false; break; } dm = std::min(dm, d); sz = std::max(sz, len(v[i] - v[0])); x0 = std::min(x0, sx); x1 = std::max(x1, sx); y0 = std::min(y0, sy); y1 = std::max(y1, sy); }
    if (!ok || sz > dm * .35f) { for (int i = 1; i + 1 < n; i++) chop(v[0], v[i], v[i + 1], id, nn, dn, keep, 0); return; }
    if (x1 < 0 || y1 < 0 || x0 > W || y0 > H) return;
    int X0 = std::max(0, (int)ceilf(x0 - .5f - .03f * (x1 - x0))), X1 = std::min(W - 1, (int)floorf(x1 - .5f + .03f * (x1 - x0))), Y0 = std::max(0, (int)ceilf(y0 - .5f - .03f * (y1 - y0))), Y1 = std::min(H - 1, (int)floorf(y1 - .5f + .03f * (y1 - y0)));
    if (X0 <= X1 && Y0 <= Y1) fill(v, n, id, nn, dn, X0, X1, Y0, Y1, keep);
}

// ---------------------------------------------------------------- limbs: round, thick at one end or both
struct Caps { V a, b; float ra, rb; V col; float glow, kind; };
static std::vector<Caps> caps;
static void limb(const Caps &c, int id) {
    V a = eye(c.a) - cam.p, b = eye(c.b) - cam.p; float x0, y0, x1, y1, d0, d1; if (!project(a, x0, y0, d0) || !project(b, x1, y1, d1)) return; float r = std::max(c.ra, c.rb), dm = std::min(d0, d1); if (dm < r * 1.2f) return;
    float o = r * cam.foc * (1 + cam.k) / (dm - r) * 1.05f + 1; int X0 = std::max(0, (int)(std::min(x0, x1) - o)), X1 = std::min(W - 1, (int)(std::max(x0, x1) + o)), Y0 = std::max(0, (int)(std::min(y0, y1) - o)), Y1 = std::min(H - 1, (int)(std::max(y0, y1) + o));
    V ba = b - a; float bb = dot(ba, ba) + 1e-9f, ab = dot(a, ba);
    for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++) {
        int i = y * W + x; V q = ray(i); float qb = dot(q, ba), qa = dot(q, a), den = bb - qb * qb, s = den > 1e-9f ? sat((qa * qb - ab) / den) : 0; V m = a + ba * s; float t = dot(q, m); V e = q * t - m; float rr = mixf(c.ra, c.rb, s), g = rr * rr - dot(e, e);
        if (g <= 0) continue; t -= sqrtf(g); if (t > .05f && t < Z[i]) { if (cam.flip && cam.p.y + q.y * t > WL) continue; Z[i] = t; ID[i] = id; }
    }
}
