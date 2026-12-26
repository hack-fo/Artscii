// What there is to see: ground, houses, water, sky.
#pragma once
#include "core.h"
#ifdef SHEET
#define LOOKS(X) X(MX) X(MY) X(MZ) X(MR) X(MG) X(MB) X(AR) X(AG) X(AB) X(GR) X(GG) X(GB) X(LAMP) X(WIN) X(WINP) X(FOG) X(FR) X(FG) X(FB) X(FLOOD) X(EXPO) X(SATUR) X(HUE) X(TIME) X(WAVE) X(REFL) \
    X(AUR) X(AU1R) X(AU1G) X(AU1B) X(AU2R) X(AU2G) X(AU2B) X(AUPH) X(AUY) X(STARS) X(ZR) X(ZG) X(ZB) X(HR) X(HG) X(HB) X(WIRE) X(WIR) X(WIG) X(WIB) X(WX) X(WZ) X(WRAD) X(WBAND) X(SHR) X(SHA) X(SHW) X(SHCR) X(SHCG) X(SHCB) X(SX) X(SZ) \
    X(LITR) X(LITX) X(LITZ) X(PULSE) X(RISE) X(BEAT) X(CONT) X(CONTD) X(CONTPH) X(COR) X(COG) X(COB) X(EQ) X(FACET) X(HOURS) X(MINUTES) X(DARK) X(LEDP) X(PARTY) X(TURN) X(MOON) X(MIST) X(MISTY) X(TINT) X(SEAR) X(SEAG) X(SEAB) X(GLASS) X(GRASS) X(RMR) X(RMG) X(RMB) X(FOLK) X(BANDS) X(CALM) X(GLINT) X(DOTS) X(DOTPH) X(DOTX) X(DOTY) X(DOTZ) X(DOTN) X(DOTR) X(WTH) X(WFAR) X(SEAM) X(NOGRID)
#else
#define LOOKS(X) X(MX) X(MY) X(MZ) X(MR) X(MG) X(MB) X(AR) X(AG) X(AB) X(GR) X(GG) X(GB) X(LAMP) X(WIN) X(WINP) X(FOG) X(FR) X(FG) X(FB) X(FLOOD) X(EXPO) X(SATUR) X(HUE) X(TIME) X(WAVE) X(REFL) \
    X(AUR) X(AU1R) X(AU1G) X(AU1B) X(AU2R) X(AU2G) X(AU2B) X(AUPH) X(AUY) X(STARS) X(ZR) X(ZG) X(ZB) X(HR) X(HG) X(HB) X(WIRE) X(WIR) X(WIG) X(WIB) X(WX) X(WZ) X(WRAD) X(WBAND) X(SHR) X(SHA) X(SHW) X(SHCR) X(SHCG) X(SHCB) X(SX) X(SZ) \
    X(LITR) X(LITX) X(LITZ) X(PULSE) X(RISE) X(BEAT) X(CONT) X(CONTD) X(CONTPH) X(COR) X(COG) X(COB) X(EQ) X(FACET) X(HOURS) X(MINUTES) X(DARK) X(LEDP) X(PARTY) X(TURN) X(MOON) X(MIST) X(MISTY) X(TINT) X(SEAR) X(SEAG) X(SEAB) X(GLASS) X(GRASS) X(RMR) X(RMG) X(RMB) X(FOLK) X(BANDS) X(CALM) X(GLINT) X(DOTS) X(DOTPH) X(DOTX) X(DOTY) X(DOTZ) X(DOTN) X(DOTR) X(WTH) X(WFAR) X(SPARE)
#endif
enum {
#define X(n) n,
    LOOKS(X)
#undef X
    NLOOK
};
static float L[NLOOK]; static float SPEC[32]; static float LT[16][8]; static int NLT = 0;          // LT: x y z r g b reach
enum { M_SKY, M_GRASS, M_ROCK, M_ROAD, M_WATER, M_WALL, M_ROOF, M_LIGHT, M_METAL, M_FOLK, M_AURORA, M_FX, M_WIRE, NMAT };

static inline float cover(float x, float half, float s) { return clamp((half - fabsf(x)) / s + .5f, 0, 1) * std::min(1.f, 2 * half / s); }

// ---------------------------------------------------------------- ground
struct Layer { const float *h, *sdf; int n, m; float x0, z0, c; int lv, id; float hx0, hx1, hz0, hz1; std::vector<std::vector<float>> mip; std::vector<std::vector<float>> lo, hi; std::vector<int> mn, mm; float rockh; const float *glow = nullptr, *lake = nullptr; float level = 0; };
static std::vector<Layer> layers;
static inline float bil(const float *h, int n, int m, float u, float v) {          // u along a row
    u = clamp(u, 0, m - 1.001f); v = clamp(v, 0, n - 1.001f); int i = (int)u, j = (int)v; u -= i; v -= j; const float *q = h + (size_t)j * m + i; return (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[m] * (1 - u) + q[m + 1] * u) * v;
}
static inline float at(const Layer &l, const float *a, float x, float z) { return bil(a, l.n, l.m, (x - l.x0) / l.c - .5f, (z - l.z0) / l.c - .5f); }
static inline bool in(const Layer &l, float x, float z, float o = 0) { return x > l.x0 + o && z > l.z0 + o && x < l.x0 + l.m * l.c - o && z < l.z0 + l.n * l.c - o; }
static const Layer *land(float x, float z) { const Layer *b = nullptr; for (auto &l : layers) if (l.id == GROUND && in(l, x, z, l.c * 2) && (!b || l.c < b->c)) b = &l; return b; }
static float ground(float x, float z) { const Layer *l = land(x, z); return l ? at(*l, l->h, x, z) : 0; }
static void layer(const float *h, const float *sdf, int n, int m, float x0, float z0, float c, int id) {
    Layer l; l.h = h; l.sdf = sdf; l.n = n; l.m = m; l.x0 = x0; l.z0 = z0; l.c = c; l.id = id; l.hx0 = l.hx1 = l.hz0 = l.hz1 = 0; l.lv = 0;
    l.mip.push_back(std::vector<float>(h, h + (size_t)n * m)); l.mn.push_back(n); l.mm.push_back(m);
    while (std::min(l.mn.back(), l.mm.back()) > 66 && l.lv < 9) {
        int a = l.mn.back(), b = l.mm.back(), p = (a + 1) / 2, q = (b + 1) / 2; const auto &s = l.mip.back(); std::vector<float> d((size_t)p * q); static const float w[3] = {.25f, .5f, .25f};
        for (int j = 0; j < p; j++) for (int i = 0; i < q; i++) { float v = 0; for (int e = -1; e < 2; e++) for (int f = -1; f < 2; f++) v += w[e + 1] * w[f + 1] * s[(size_t)std::min(a - 1, std::max(0, 2 * j + e)) * b + std::min(b - 1, std::max(0, 2 * i + f))]; float mid = s[(size_t)std::min(a - 1, 2 * j) * b + std::min(b - 1, 2 * i)]; if (!sdf && id == GROUND) v = mid <= 0 ? std::min(v, -1.5f) : std::max(v, .8f); d[(size_t)j * q + i] = v; }
        l.mip.push_back(d); l.mn.push_back(p); l.mm.push_back(q); l.lv++;
    }
    for (int k = 0; k <= l.lv; k++) {
        int a = l.mn[k], b = l.mm[k], p = (a + 31) / 32, q = (b + 31) / 32; std::vector<float> lo(p * q, 1e9f), hi(p * q, -1e9f);
        for (int j = 0; j < a; j++) for (int i = 0; i < b; i++) { float v = l.mip[k][(size_t)j * b + i]; for (int e = 0; e < 2; e++) for (int f = 0; f < 2; f++) { int t = (j - e) / 32, u = (i - f) / 32; if (j - e < 0 || i - f < 0) continue; lo[t * q + u] = std::min(lo[t * q + u], v); hi[t * q + u] = std::max(hi[t * q + u], v); } }
        l.lo.push_back(lo); l.hi.push_back(hi);
    }
    layers.push_back(std::move(l));
}
static bool dry(V p) { p = unroll(eye(p)); const Layer *l = land(p.x, p.z); return !l || !l->sdf || at(*l, l->sdf, p.x, p.z) > 0; }
#ifdef SHEET
static bool incut(V p) { p = unroll(eye(p)); return onsheet(p.x, p.z); }
static bool drycut(V p) { p = unroll(eye(p)); if (!onsheet(p.x, p.z)) return false; const Layer *l = land(p.x, p.z); return !l || !l->sdf || at(*l, l->sdf, p.x, p.z) > 0; }
#endif
static float FAR_ = 60000, DETAIL = 1.f;
static void tile(const Layer &l, int k, int tx, int tz) {
    int n = l.mn[k], m = l.mm[k], q = (m + 31) / 32; if (tz * 32 >= n - 1 || tx * 32 >= m - 1) return;
    float st = l.c * (1 << k), X = l.x0 + l.c * .5f + tx * 32 * st, Zz = l.z0 + l.c * .5f + tz * 32 * st, lo = l.lo[k][tz * q + tx], hi = l.hi[k][tz * q + tx], half = 16 * st;
    V c = {X + half, (lo + hi) * .5f, Zz + half}; float r = sqrtf(2 * half * half + (hi - lo) * (hi - lo) * .25f) + fabsf(B.jump) + fabsf(B.wob) + st; bool bent = B.on > .5f;
    if (!bent) { V e = eye(c); if (!seen(e, r)) return; }
#ifdef SHEET
    bool cut = false; if (B.on > 1.5f) { float a = along(c.x, c.z), q = across(c.x, c.z), hr = half * 1.4143f; if (fabsf(a) > B.A + hr || fabsf(q) > B.Lw + hr) return; cut = fabsf(a) > B.A - hr || fabsf(q) > B.Lw - hr; }
    V e = c; if (B.on > 1.5f && cut) { float a = clamp(along(c.x, c.z), -B.A, B.A), q = clamp(across(c.x, c.z), -B.Lw, B.Lw); e.x = B.ox + a * B.dx - q * B.dz; e.z = B.oz + a * B.dz + q * B.dx; } if (bent) roll(e); e = eye(e); float d = std::max(0.f, len(e - cam.p) - r * .7f); if (d > FAR_) return;
#else
    V e = c; if (bent) roll(e); e = eye(e); float d = std::max(0.f, len(e - cam.p) - r * .7f); if (d > FAR_) return;
#endif
    if (k > 0 && d < half * 2 * 1.55f * DETAIL) { for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) tile(l, k - 1, tx * 2 + i, tz * 2 + j); return; }
    static V P[35 * 35]; static float sx[35 * 35], sy[35 * 35], sd[35 * 35]; static bool ok[35 * 35]; int a = std::min(33, n - tz * 32), b = std::min(33, m - tx * 32); const float *h = l.mip[k].data(); bool hop_ = B.jump != 0 || B.wob != 0;
    for (int j = 0; j < a; j++) for (int i = 0; i < b; i++) {
        int o = j * 35 + i; V p = {X + i * st, h[(size_t)(tz * 32 + j) * m + tx * 32 + i], Zz + j * st}; if (l.sdf) sd[o] = at(l, l.sdf, p.x, p.z); if (hop_) p.y += hop(p.x, p.z); bool g = roll(p); p = eye(p) - cam.p; P[o] = p; float dd; ok[o] = g && project(p, sx[o], sy[o], dd); if (!g) sy[o] = -1e9f;
    }
    bool hole = l.hx1 > l.hx0 && X + 2 * half > l.hx0 && X < l.hx1 && Zz + 2 * half > l.hz0 && Zz < l.hz1;
    for (int j = 0; j + 1 < a; j++) for (int i = 0; i + 1 < b; i++) {
        int o = j * 35 + i, q0 = o, q1 = o + 1, q2 = o + 36, q3 = o + 35; if (sy[q0] < -1e8f || sy[q1] < -1e8f || sy[q2] < -1e8f || sy[q3] < -1e8f) continue;
        if (hole) { float x = X + (i + .5f) * st, z = Zz + (j + .5f) * st; if (x > l.hx0 && x < l.hx1 && z > l.hz0 && z < l.hz1) continue; }
#ifdef SHEET
        Keep keep = nullptr; if (l.sdf) { float s0 = std::min(std::min(sd[q0], sd[q1]), std::min(sd[q2], sd[q3])), s1 = std::max(std::max(sd[q0], sd[q1]), std::max(sd[q2], sd[q3])); if (s1 < -st * .8f) continue; if (s0 < st * .5f) keep = dry; } if (cut) keep = keep ? drycut : incut;
#else
        Keep keep = nullptr; if (l.sdf) { float s0 = std::min(std::min(sd[q0], sd[q1]), std::min(sd[q2], sd[q3])), s1 = std::max(std::max(sd[q0], sd[q1]), std::max(sd[q2], sd[q3])); if (s1 < -st * .8f) continue; if (s0 < st * .5f) keep = dry; }
#endif
        if (ok[q0] && ok[q1] && ok[q2] && ok[q3]) {
            float x0 = std::min(std::min(sx[q0], sx[q1]), std::min(sx[q2], sx[q3])), x1 = std::max(std::max(sx[q0], sx[q1]), std::max(sx[q2], sx[q3])), y0 = std::min(std::min(sy[q0], sy[q1]), std::min(sy[q2], sy[q3])), y1 = std::max(std::max(sy[q0], sy[q1]), std::max(sy[q2], sy[q3]));
            if (x1 < 0 || y1 < 0 || x0 > W || y0 > H || ceilf(x0 - .5f) > floorf(x1 - .5f) || ceilf(y0 - .5f) > floorf(y1 - .5f)) continue;
        }
        V t0[3] = {P[q0], P[q3], P[q1]}, t1[3] = {P[q1], P[q3], P[q2]}; piece(t0, 3, l.id, false, keep); piece(t1, 3, l.id, false, keep);
    }
    if (k > 0 || true) {                               // aprons, so that no gap shows between fine and coarse
        float dr = st * 1.2f; V dn = {0, cam.flip ? dr : -dr, 0}; if (bent || l.id == WATER) return;
        for (int s = 0; s < 4; s++) for (int i = 0; i + 1 < (s < 2 ? b : a); i++) { int o0 = s == 0 ? i : s == 1 ? (a - 1) * 35 + i : s == 2 ? i * 35 : i * 35 + b - 1, o1 = s < 2 ? o0 + 1 : o0 + 35; if (l.sdf && std::min(sd[o0], sd[o1]) < 2) continue; if (hole) { V w = {X, 0, Zz}; (void)w; continue; } if (!ok[o0] || !ok[o1]) continue; V t[4] = {P[o0], P[o1], P[o1] + dn, P[o0] + dn}; piece(t, 4, l.id, false); }
    }
}
static void lands() { for (auto &l : layers) { if (l.id == WATER && B.on < .5f) continue; int k = l.lv, a = (l.mn[k] + 31) / 32, b = (l.mm[k] + 31) / 32; for (int j = 0; j < a; j++) for (int i = 0; i < b; i++) tile(l, k, i, j); } }
static void sea() {                                      // a level sheet of water
    float o = SEA - cam.p.y; if (B.on > .5f) return;
    for (int i = 0; i < N; i++) { float t = o / RY[i]; if (t > 0 && t < Z[i] && t < 120000) { Z[i] = t; ID[i] = WATER; } }
}

// ---------------------------------------------------------------- houses, ships and things
struct Set { const float *v; const int *n; const float *a; const int *st; const float *ball; int nb, nf; float M[12]; bool moved; float far_; };
static std::vector<Set> sets(16);
static inline V put(const Set &s, V p) { if (!s.moved) return p; const float *m = s.M; return {m[0] * p.x + m[1] * p.y + m[2] * p.z + m[3], m[4] * p.x + m[5] * p.y + m[6] * p.z + m[7], m[8] * p.x + m[9] * p.y + m[10] * p.z + m[11]}; }
static inline V back(const Set &s, V p) { if (!s.moved) return p; const float *m = s.M; p = p - V{m[3], m[7], m[11]}; float k = 1.f / (m[0] * m[0] + m[4] * m[4] + m[8] * m[8]); return {(m[0] * p.x + m[4] * p.y + m[8] * p.z) * k, (m[1] * p.x + m[5] * p.y + m[9] * p.z) * k, (m[2] * p.x + m[6] * p.y + m[10] * p.z) * k}; }
static inline V turned(const Set &s, V n) { if (!s.moved) return n; const float *m = s.M; return norm({m[0] * n.x + m[1] * n.y + m[2] * n.z, m[4] * n.x + m[5] * n.y + m[6] * n.z, m[8] * n.x + m[9] * n.y + m[10] * n.z}); }
static int EQN = 0;                                       // how many blocks of set 0 may dance to the music
static inline float grow(int b) { if (b >= EQN) return 1; float g = 1; if (L[RISE] > 0) { float u = (L[RISE] - h1(b, 8)) * 5.f; if (u <= 0) return .015f; g = u < 1 ? .015f + .985f * (1 - (1 - u) * (1 - u)) * (1 + .5f * sinf(u * 3.14159f) * (1 - u)) : 1.f; } if (L[EQ] > 0) g *= 1 + L[EQ] * (SPEC[(int)(h1(b, 5) * 26)] * 3.2f - .35f); return g; }
static void things() {
    for (int s = 0; s < (int)sets.size(); s++) {
        const Set &S = sets[s]; if (!S.v) continue;
        for (int b = 0; b < S.nb; b++) {
            const float *q = S.ball + 4 * b; V c = put(S, {q[0], q[1], q[2]}); float r = q[3] * (S.moved ? sqrtf(S.M[0] * S.M[0] + S.M[4] * S.M[4] + S.M[8] * S.M[8]) : 1), up = s == 0 ? hop(c.x, c.z) : 0, g = s == 0 ? grow(b) : 1, base = c.y - r * .5f; if (r <= 0) continue;
#ifdef SHEET
            V w = c; w.y += up; if (s == 0 && B.on > 1.5f && !onsheet(c.x, c.z)) continue; if (!roll(w)) continue; w = eye(w); float d = len(w - cam.p); if (d > S.far_ || r / (d + 1) * cam.foc < .35f || !seen(w, r * std::max(1.f, g) * 1.1f)) continue;
#else
            V w = c; w.y += up; if (!roll(w)) continue; w = eye(w); float d = len(w - cam.p); if (d > S.far_ || r / (d + 1) * cam.foc < .35f || !seen(w, r * std::max(1.f, g) * 1.1f)) continue;
#endif
            for (int f = S.st[b]; f < S.st[b + 1]; f++) {
                V v[5]; int n = S.n[f]; bool good = true; const float *p = S.v + 15 * f;
                for (int i = 0; i < n; i++) { V e = put(S, {p[3 * i], p[3 * i + 1], p[3 * i + 2]}); if (g != 1) e.y = base + (e.y - base) * g; e.y += up; good &= roll(e); v[i] = eye(e) - cam.p; }
                if (good) piece(v, n, s << 24 | f, true);
            }
        }
    }
}
static std::vector<int> owner;                            // which block a face of set 0 belongs to

// ---------------------------------------------------------------- light
static const uint8_t *KIND = nullptr, *LAMPS = nullptr; static int KG = 0; static const float *LP = nullptr; static int NLP = 0;
static V HEMI, MOONC, MOOND, SKYF;                        // set up once per picture
static inline V lampat(float x, float z) {
    if (!LAMPS) return {0, 0, 0}; int g = KG / 2; float u = (x + KG / 2) * .5f - .5f, v = (z + KG / 2) * .5f - .5f; if (u < 0 || v < 0 || u >= g - 1 || v >= g - 1) return {0, 0, 0};
    int i = (int)u, j = (int)v; u -= i; v -= j; const uint8_t *q = LAMPS + ((size_t)j * g + i) * 3; float r[3]; for (int c = 0; c < 3; c++) { float a = (q[c] * (1 - u) + q[c + 3] * u) * (1 - v) + (q[c + 3 * g] * (1 - u) + q[c + 3 * g + 3] * u) * v; a *= 1.f / 255; r[c] = a * a * 3; } return {r[0], r[1], r[2]};
}
static inline V hue(float h) { return {.5f + .5f * cosf(6.2832f * h), .5f + .5f * cosf(6.2832f * (h - .3333f)), .5f + .5f * cosf(6.2832f * (h - .6667f))}; }
static inline V light(V P, V n, float lamps) {            // everything that falls on a point
#ifdef SHEET
    V m = outward(n); float up = m.y * .5f + .5f, d = std::max(0.f, dot(m, MOOND)); V e = V{L[GR], L[GG], L[GB]} * (1 - up) + V{L[AR], L[AG], L[AB]} * up + MOONC * d;
#else
    float up = n.y * .5f + .5f, d = std::max(0.f, dot(n, MOOND)); V e = V{L[GR], L[GG], L[GB]} * (1 - up) + V{L[AR], L[AG], L[AB]} * up + MOONC * d;
#endif
    for (int i = 0; i < NLT; i++) { V l = V{LT[i][0], LT[i][1], LT[i][2]} - P; float q = dot(l, l), r2 = LT[i][6] * LT[i][6], w = r2 / (r2 + q); if (w < .004f) continue; float c = dot(n, l) / sqrtf(q + 1e-6f); w *= .22f + .78f * std::max(0.f, c); e += V{LT[i][3], LT[i][4], LT[i][5]} * w; }
    if (lamps > 0) { float a = std::max(0.f, P.y - ground(P.x, P.z) - 1.5f); e += lampat(P.x + n.x * 1.3f, P.z + n.z * 1.3f) * (L[LAMP] * lamps * (n.y > .5f ? 1.f : .8f) / (1 + a * a * .035f)); }
    return e;
}
static float DOTC[8][3] = {{1, .8f, .5f}};
static int DOTK = 1;
static V dots(V P, float px) {                              // what a mirror ball over the town throws on it
    if (L[DOTS] <= 0) return {0, 0, 0}; V l = P - V{L[DOTX], L[DOTY], L[DOTZ]}; float r2 = dot(l, l), r = sqrtf(r2) + 1e-4f; l = l * (1 / r); float n = std::max(4.f, L[DOTN]), la = asinf(clamp(l.y, -1, 1)) / 3.14159f * n, j = floorf(la), lat = (j + .5f) * 3.14159f / n, m = std::max(3.f, floorf(2 * n * cosf(lat) + .5f)), lo = (atan2f(l.x, l.z) / 6.2831853f + L[DOTPH]) * m, i = floorf(lo);
    i -= m * floorf(i / m); float u = (fract(lo) - .5f) * 6.2831853f / m * cosf(lat) * r, v = (la - j - .5f) * 3.14159f / n * r, w = 3.14159f / n * r, sz = w * (.20f + .16f * h1((int)i, (int)j, 91)), d = sqrtf(u * u + v * v), s = ss(sz + px * .8f, sz * .55f, d) * std::min(1.f, sz / (px + 1e-4f)); if (h1((int)i, (int)j, 92) < .22f || s <= 0) return {0, 0, 0};
    const float *c = DOTC[(int)(h1((int)i, (int)j, 93) * DOTK) % DOTK]; float f = L[DOTR] * L[DOTR] / (L[DOTR] * L[DOTR] + r2); V q = P - eye(cam.p); f *= ss(sz * .8f, sz * 5.f, len(q)); return V{c[0], c[1], c[2]} * (s * L[DOTS] * f);
}
static V aurora(V d) {                                       // curtains: a bright lower hem, rays above it, gaps between
    if (d.y < .02f || L[AUR] <= 0) return {0, 0, 0};
    V s = {0, 0, 0}; float h = sqrtf(d.x * d.x + d.z * d.z + 1e-6f), az = atan2f(d.x, -d.z), el = d.y / h, sa = d.x / h, ca = -d.z / h, zen = ss(3.2f, 1.6f, el);
    for (int k = 0; k < 3; k++) {
        float ph = L[AUPH] * (.6f + .2f * k), w = .17f * sinf(az * (2 + k) + ph + k * 2.1f) + .085f * sinf(az * (5 + k) - ph * 1.6f + k) + .030f * sinf(az * 11 + ph * 2.7f + k * 4), b = L[AUY] + .34f * k + w; float q = el - b; if (q < -.035f) continue;
        float there = ss(.30f, .66f, noise3({sa * 1.7f + 5, ca * 1.7f + 9, ph * .25f}, 50 + k)); if (there <= 0) continue; float R = 13.f + 5 * k, rays = .25f + .75f * noise3({sa * R + 40, ca * R + 40, ph * .9f}, 40 + k) * (.55f + .45f * noise3({sa * R * 3.1f + 99, ca * R * 3.1f + 99, ph * 1.7f}, 45 + k)) * 1.5f;
        float a = q < 0 ? 1 + q / .035f : .35f * expf(-q * (2.2f + .8f * k)) + .75f * expf(-q * 9); a *= rays * there * zen * (1.1f - .22f * k); s += mix(V{L[AU1R], L[AU1G], L[AU1B]}, V{L[AU2R], L[AU2G], L[AU2B]}, sat(q * 2.1f)) * a;
    }
    return s * L[AUR];
}
static V sky(V d, bool fine) {
    float e = std::max(0.f, d.y); V c = mix(V{L[HR], L[HG], L[HB]}, V{L[ZR], L[ZG], L[ZB]}, 1 - expf(-e * 3.4f)); c += SKYF * (expf(-e * 2.2f)); c += aurora(d);
    if (fine && L[STARS] > 0 && d.y > .03f) { float az = atan2f(d.x, -d.z), u = az * 95, v = asinf(clamp(d.y, -1, 1)) * 95; int i = (int)floorf(u), j = (int)floorf(v); float r = h1(i, j, 3); if (r < .012f) { float x = u - i - .5f - .3f * (h1(i, j, 4) - .5f), y = v - j - .5f - .3f * (h1(i, j, 5) - .5f), q = x * x + y * y; c += V{.8f, .88f, 1.f} * (L[STARS] * (1.2f - 60 * r) * ss(.05f, 0, q) * (.7f + .3f * sinf(L[TIME] * 3 + i * 7 + j))); } }
#ifdef SHEET
    if (fine && L[WIRE] > 0 && L[WBAND] >= 0 && L[NOGRID] < 1) { float az = atan2f(d.x, -d.z) / 6.2831853f * 24, v = asinf(clamp(d.y, -1, 1)) / 1.5707963f * 9, h = sqrtf(std::max(1e-4f, 1 - d.y * d.y)), a = std::max(cover(fract(az + .5f) - .5f, .012f / h, .020f / h), cover(fract(v + .5f) - .5f, .010f, .018f)); c += V{L[WIR], L[WIG], L[WIB]} * (L[WIRE] * (1 - L[NOGRID]) * (.10f * a + .035f) * (.6f + .8f * (1 - e))); }
#else
    if (fine && L[WIRE] > 0 && L[WBAND] >= 0) { float az = atan2f(d.x, -d.z) / 6.2831853f * 24, v = asinf(clamp(d.y, -1, 1)) / 1.5707963f * 9, h = sqrtf(std::max(1e-4f, 1 - d.y * d.y)), a = std::max(cover(fract(az + .5f) - .5f, .012f / h, .020f / h), cover(fract(v + .5f) - .5f, .010f, .018f)); c += V{L[WIR], L[WIG], L[WIB]} * (L[WIRE] * (.10f * a + .035f) * (.6f + .8f * (1 - e))); }
#endif
    if (L[MOON] > 0) { float q = dot(d, MOOND); if (q > .9985f) { float m = ss(.9985f, .9990f, q); c += V{1.f, .95f, .82f} * (1.6f * m * (.8f + .3f * noise2(d.x * 90, d.y * 90, 9)) * L[MOON]); } c += V{.30f, .33f, .42f} * (L[MOON] * .5f * powf(std::max(0.f, q), 240)); }
    return c;
}
static inline V fog(V c, V d, float t) {
    float f = 1 - expf(-t * .001f * L[FOG]); V h = V{L[FR], L[FG], L[FB]} + SKYF * .45f; c = mix(c, h, f);
    if (L[MIST] > 0) { float y0 = cam.p.y, y1 = y0 + d.y * t, a = L[MISTY]; float in_ = d.y > 1e-4f || d.y < -1e-4f ? fabsf((expf(-std::max(0.f, y0) / a) - expf(-std::max(0.f, y1) / a)) * a / d.y) : t * expf(-y0 / a); f = 1 - expf(-in_ * .001f * L[MIST]); c = mix(c, h * 1.35f, f); }
    return c;
}

// ---------------------------------------------------------------- what everything is made of
static V windowlight(float r, float pulse) { if (r < .52f) return V{1.f, .62f, .26f} * (.65f + r); if (r < .80f) return V{1.f, .80f, .50f} * (.5f + r * .7f); if (r < .88f) return V{.55f, .75f, 1.f} * .8f; return hue(r * 7.7f + floorf(L[BEAT]) * .25f) * (.35f + 1.1f * pulse); }
static inline float awake(float x, float z) { if (L[LITR] <= 0) return 1; float d = sqrtf((x - L[LITX]) * (x - L[LITX]) + (z - L[LITZ]) * (z - L[LITZ])); return d < L[LITR] ? 1 + 3.f * expf(-(L[LITR] - d) / 60) : 0; }
static V paint_face(const Set &S, int s, int f, V P, V &n, float px, uint8_t &mat, V &glow) {
    const float *a = S.a + 24 * f; V N = {a[0], a[1], a[2]}, o = {a[3], a[4], a[5]}, u = {a[6], a[7], a[8]}; int kind = (int)a[9]; V c = {a[10], a[11], a[12]}, c2 = {a[13], a[14], a[15]}; float ln = a[16], ht = a[17], sd = a[18], xa = a[19], ya = a[20], wa = a[21];
    V q = P - o; float x = dot(q, u), y = q.y; n = turned(S, N); glow = {0, 0, 0}; mat = M_WALL;
    switch (kind) {
    case 0: {                                             // a wall with windows
        float pl = wa > 0 ? 1.7f : .8f, on = awake(P.x, P.z); if (y < pl) c = c2; else c = c * (.86f + .14f * cover(fract(y * 2.2f) - .5f, .36f, px * 2.2f));
        float fh = 2.75f, pt = ln > 26 ? 3.3f : 2.7f; int nc = std::max(1, (int)roundf((ln - .5f) / pt)), nf = std::max(1, (int)((ht - pl * .55f + .9f) / fh)); if (ln < 2.2f) break; pt = ln / nc; float yy = y - pl * .55f; int fl = (int)floorf(yy / fh), co = (int)floorf(x / pt); bool attic = fl >= nf;
        if (fl < 0 || co < 0 || co >= nc) break; if (attic) { if (fabsf(x - ln * .5f) > ln * .22f || fl > nf) break; co = (int)floorf((x - ln * .5f) / pt + .5f); }
        float fx = attic ? x - ln * .5f - co * pt : x - (co + .5f) * pt, fy = yy - fl * fh - 1.45f, hw = std::min(.52f, pt * .3f), hh = attic ? .5f : .64f; float r = h1((int)(sd * 977), fl * 31 + co, 7), r2 = h1((int)(sd * 577), fl * 17 + co, 9), frame = cover(fx, hw + .13f, px) * cover(fy, hh + .13f, px), pane = cover(fx, hw, px) * cover(fy, hh, px); float lit = r < xa * L[WINP] ? 1.f : 0.f;
        float far_ = ss(.9f, 2.6f, px); float avg = (2 * hw / pt) * (2 * hh / fh); float bar = 1 - .8f * std::max(cover(fx, .035f, px), cover(fy - .18f, .035f, px)) * ss(.35f, .06f, px);
        frame = mixf(frame, avg * 1.4f, far_); pane = mixf(pane, avg, far_); lit = mixf(lit, xa * L[WINP] * (.5f + h1((int)(sd * 977), 3)), far_); r2 = mixf(r2, h1((int)(sd * 577), 4) * .8f, far_);
        c = mix(c, V{.72f, .72f, .70f}, frame * .9f); c = mix(c, V{.03f, .035f, .05f}, pane * bar); glow = windowlight(r2, L[PULSE]) * (pane * bar * lit * L[WIN] * on); if (pane * lit > .25f) mat = M_LIGHT; break; }
    case 1: { mat = M_ROOF; if (c.y > c.x * 1.3f && c.y < .2f) { mat = M_GRASS; c = c * (.65f + .8f * fbm2(P.x * 1.3f, P.z * 1.3f, 3, 2)); } else { float r = cover(fract(x * 1.1f) - .5f, .10f, px * 1.1f); c = c * (1 - .35f * r); } break; }
    case 2: { mat = c.y > c.x * 1.3f && c.y < .2f ? M_GRASS : M_ROOF; c = c * (.75f + .5f * noise2(P.x * .35f, P.z * .35f, 5)); break; }
    case 3: { mat = M_METAL; glow = c * (xa * L[FLOOD] * (.35f + .5f * (n.y * -.2f + .8f))); break; }
    case 4: { mat = M_LIGHT; glow = c * (1.6f * xa); break; }
    case 5: {                                              // a ship's side, rows of cabins
        mat = M_WALL; if (ln < 1.f || ht < .5f) break; float fh = std::min(2.8f, ht), pt = ht < 2.2f ? ln : 2.5f; float r = h1((int)(sd * 977), (int)floorf(x / pt), (int)floorf(y / fh)), fx = (fract(x / pt) - .5f) * pt, fy = (fract(y / fh) - .55f) * fh, hw = ht < 2.2f ? ln * .42f : .78f, hh = ht < 2.2f ? ht * .26f : .55f, pane = cover(fx, hw, px) * cover(fy, hh, px); float far_ = ss(.9f, 2.6f, px); pane = mixf(pane, (2 * hw / pt) * (2 * hh / fh), far_); float lit = mixf(r < xa ? 1.f : 0.f, xa, far_);
        c = mix(c, V{.03f, .04f, .06f}, pane); glow = c2 * (pane * lit * 1.35f * L[WIN]) + V{.9f, .92f, 1.f} * (.10f * L[FLOOD] * (ht > 2.2f ? 1.f : 0.f)); if (pane * lit > .3f) mat = M_LIGHT; break; }
    case 6: {                                              // the church clock
        mat = M_WALL; float r = 1.95f, cx = x - ln * .5f, cy = y - 3.9f, d = sqrtf(cx * cx + cy * cy); float disc = ss(r + px * .5f, r - px * .5f, d); glow = c * (.55f * L[FLOOD]); float rim = cover(d - r - .10f, .12f, px); c = mix(c, c2, rim); if (disc > 0) {
            float an = atan2f(cx, cy) / 6.2831853f; an = fract(an + 1); float h12 = fract(an * 12 + .5f) - .5f, tick = cover(h12 * d * .5236f, .10f, px) * ss(r * .74f, r * .76f, d) * ss(r * .96f, r * .94f, d); auto hand = [&](float turn, float l, float w) { float A = turn * 6.2831853f, sx = sinf(A), sy = cosf(A), al = cx * sx + cy * sy, ac = cx * sy - cy * sx; return al > -.25f && al < l ? cover(ac, w * (1 - .5f * al / l), px) : 0.f; };
            float ink = std::max(tick, std::max(hand(L[HOURS] / 12, r * .56f, .15f), hand(L[MINUTES] / 60, r * .84f, .10f))); c = mix(c, mix(V{.95f, .93f, .84f}, V{.02f, .02f, .03f}, ink), disc); glow = mix(glow, V{1.f, .92f, .72f} * (1.05f * L[FLOOD] * (1 - ink)), disc); if (disc > .5f) mat = M_LIGHT; } break; }
    case 7: { mat = M_ROCK; c = c * (.6f + .8f * fbm2((P.x + P.z) * .55f, P.y * 1.1f, 8, 2)); if (P.y < .7f + .25f * sinf(L[TIME] * 1.3f + (P.x + P.z) * .3f)) c = c * .35f; if (xa > 0 && fabsf(fract((P.x * u.x + P.z * u.z) / 4) - .5f) < .06f) c = c * .5f; break; }
    case 8: { mat = M_METAL; float k = y / std::max(ht, .1f); if (k > .62f && k < .80f) c = c2; if (xa > 0 && ln > 6) { float w = cover(fract(x / 3.2f) * 3.2f - 1.6f, .32f, px) * cover(y - ht * .45f, .32f, px); glow = V{1.f, .8f, .5f} * (w * 1.2f * L[WIN]); } break; }
    case 9: {                                              // a wall of lamps that shows the music
        mat = M_LIGHT; float gu = x / ln, gv = y / ht; int nx = (int)ya, ny = (int)wa; float ix = floorf(gu * nx), iy = floorf(gv * ny), fx = fract(gu * nx) - .5f, fy = fract(gv * ny) - .5f, dotm = ss(.52f, .30f, std::max(fabsf(fx), fabsf(fy))); if (px > ln / nx * .5f) dotm = .7f; float U = (ix + .5f) / nx * 2 - 1, Vv = (iy + .5f) / ny * 2 - 1; V g = {0, 0, 0}; int pt = (int)L[LEDP]; float t = L[BEAT], asp = ln / ht;
        if (pt == 0) { int b = (int)(fabsf(U) * 15.9f); float e = SPEC[b] * 1.15f, k = fabsf(Vv); if (k < e) g = hue(.92f - .35f * k + .1f * U + L[TURN]) * (.5f + 1.2f * k); }
        else if (pt == 1) { float r = sqrtf(U * U * asp * asp + Vv * Vv), w = fract(r * 1.6f - t * .5f); g = hue(r * .22f + L[TURN] + .55f) * (w < .42f ? 1.4f * (1 - w) : .03f); }
        else if (pt == 2) { float w = fract((U * asp + Vv * (fabsf(U) > .5f ? 1 : -1)) * 1.1f + t * .5f); g = hue(L[TURN] + (w < .5f ? 0 : .38f)) * (w < .5f ? 1.25f : .12f); }
        else if (pt == 3) { float r = h1((int)ix, (int)iy, (int)(t * 4)); g = hue(L[TURN] + .2f * r) * (r > .62f ? 1.5f : .05f); }
        else if (pt == 4) { float a = atan2f(Vv, U * asp), r = sqrtf(U * U * asp * asp + Vv * Vv), w = fract(a / 6.2832f * 10 + t * .25f + r * .7f); g = hue(L[TURN] + r * .3f) * (w < .5f ? 1.2f : .04f); }
        else if (pt == 5) g = V{1, 1, 1} * (.25f + 1.6f * L[PULSE]);
        else { float w = noise2(U * 3 * asp + t * .3f, Vv * 3 - t * .7f, 77); g = hue(w * .8f + L[TURN]) * ss(.35f, .7f, w) * 1.3f; }
        glow = g * dotm * (1.1f + .9f * L[PULSE]) * xa; c = {.02f, .02f, .025f}; break; }
    default: break;
    }
    return c;
}
static V paint_ground(V P, V &n, float px, uint8_t &mat, const Layer *l) {
    if (!l) { n = {0, 1, 0}; mat = M_ROCK; return {.05f, .06f, .05f}; }
    float e = std::max(l->c * .9f, px * .9f), hx = at(*l, l->h, P.x + e, P.z) - at(*l, l->h, P.x - e, P.z), hz = at(*l, l->h, P.x, P.z + e) - at(*l, l->h, P.x, P.z - e); n = norm({-hx, 2 * e, -hz}); int k = 0;
    if (KIND && l->sdf) { int i = (int)floorf(P.x + KG / 2), j = (int)floorf(P.z + KG / 2); if (i >= 0 && j >= 0 && i < KG && j < KG) k = KIND[(size_t)j * KG + i]; }
    float r = fbm2(P.x * .11f, P.z * .11f, 11, 3); static const V col[12] = {{.070f, .100f, .034f}, {.070f, .070f, .076f}, {.185f, .180f, .170f}, {.120f, .110f, .098f}, {.050f, .200f, .070f}, {.130f, .126f, .120f}, {.150f, .140f, .122f}, {.15f, .14f, .13f}, {.36f, .09f, .06f}, {.09f, .13f, .05f}, {.02f, .04f, .06f}, {.030f, .055f, .028f}};
    if (k) { V c = col[k]; mat = k == 4 || k == 9 || k == 11 ? M_GRASS : k == 3 ? M_ROCK : M_ROAD; if (k == 4) c = c * (fract((P.x + P.z) / 14) < .5f ? 1.f : .8f); if (k == 3) c = c * (.6f + 1.1f * fbm2(P.x * .5f, P.z * .5f, 13, 2)); return c * ((.82f + .36f * r) * (1 - L[DARK])); }
    // hillsides: grass where it is gentle, basalt in steps where it is steep
    float st = 1 - n.y, band = noise2(P.y / 13.f + 2.2f * fbm2(P.x * .004f, P.z * .004f, 21, 2), 3.7f, 22); float rock = sat((st - .16f + (band - .5f) * .30f) * 5.5f); V g = mix(V{.060f, .085f, .030f}, V{.115f, .100f, .045f}, r) * (.55f + .9f * L[GRASS]) , s = mix(V{.060f, .056f, .054f}, V{.150f, .140f, .130f}, sat(band * 1.3f - .1f + .35f * (r - .5f))); mat = rock > .5f ? M_ROCK : M_GRASS; return mix(g, s, rock);
}
static V paint_water(V P, V d, float t, float px, int i, const std::vector<float> *mir) {
    float a = L[WAVE], T_ = L[TIME], x = P.x, z = P.z, sx = 0, sz = 0; { float wx = x + 4.f * noise2(x * .045f, z * .045f + T_ * .10f, 31), wz = z + 4.f * noise2(x * .045f + 7, z * .045f - T_ * .08f, 32);
        static const float WV[9][3] = {{.31f, .165f, .030f}, {-.48f, .273f, .034f}, {1.02f, .45f, .038f}, {-.12f, .70f, .042f}, {.74f, 1.10f, .046f}, {-.95f, 1.70f, .048f}, {.18f, 2.70f, .050f}, {1.35f, 4.2f, .050f}, {-.60f, 6.6f, .045f}}; { float a1 = 1.3f * noise2(wx * .23f + T_ * .13f, wz * .23f, 33) - .6f, a2 = 1.3f * noise2(wx * .23f, wz * .23f + T_ * .11f, 34) - .6f; wx += a1 * 1.6f; wz += a2 * 1.6f; } float dk = std::max(.06f, -d.y), pw = px * std::min(6.f, .35f / dk + .5f);
        for (int j = 0; j < 9; j++) { float k = WV[j][1], q = k * pw; if (q > 3) break; float cx = sinf(WV[j][0]), cz = cosf(WV[j][0]), s = WV[j][2] * expf(-q * q * .30f) * cosf((wx * cx + wz * cz) * k - T_ * sqrtf(9.81f * k) + j * 1.7f); sx += cx * s; sz += cz * s; } }
    V n = norm({-sx * a * 1.25f, 1, -sz * a * 1.25f}); float c = std::max(.02f, -dot(n, d)), fr = .03f + .97f * powf(1 - c, 4.2f); V r = d - n * (2 * dot(n, d)); if (r.y < .01f) r.y = .01f; V s = sky(norm(r), false);
    if (mir) {                                             // the picture of the world upside down, shaken by the waves
        int px_ = i % W, py = i / W; float k = cam.foc * .30f; int mx = (int)clamp(px_ / 2 + n.x * k * .35f, 0, W / 2 - 1), my = (int)clamp(py / 2 + (n.x * d.x + n.z * d.z) * k * -1.1f + fabsf(n.z) * k * .25f, 0, H / 2 - 1); const float *q = mir->data() + 4 * ((size_t)my * (W / 2) + mx); if (q[3] > .5f) s = {q[0], q[1], q[2]};
    }
    V deep = V{L[SEAR], L[SEAG], L[SEAB]} * (.5f + dot(HEMI, V{.33f, .33f, .33f}) * 2.f); V q = mix(deep, s, sat(fr * 1.5f * L[REFL]) );
    V hv = norm(MOOND - d); float sp = powf(std::max(0.f, dot(n, hv)), 420); q += MOONC * (sp * 2.6f * L[MOON]); q += lampat(x, z) * (.05f * L[LAMP]);
    for (int j = 0; j < NLT; j++) { V l = norm(V{LT[j][0], LT[j][1], LT[j][2]} - P); hv = norm(l - d); sp = powf(std::max(0.f, dot(n, hv)), 90); q += V{LT[j][3], LT[j][4], LT[j][5]} * (sp * .7f); }
    if (L[GLINT] > 0) { float g = std::max(.9f, px * 2.6f), w = noise2(x / (g * 5) + T_ * .22f, z / (g * 2.2f) - T_ * .05f, 61), u = noise2(x / (g * 1.7f) - T_ * .35f, z / g + T_ * .15f, 62), k = ss(.52f, .80f, w) * ss(.45f, .85f, u) * ss(.06f, .40f, px); q += dots({x, P.y, z}, px) * .30f; q += (V{L[SEAR], L[SEAG], L[SEAB]} * 3.f + MOONC * .55f + SKYF * 2.f) * (k * L[GLINT]); }
    const Layer *ly = land(x, z); if (ly) { float lk = ly->lake ? at(*ly, ly->lake, x, z) : -1; float sh = lk > 0 ? lk : ly->sdf ? -at(*ly, ly->sdf, x, z) : clamp((P.y - .6f - at(*ly, ly->h, x, z)) * 2.2f, 0, 99); if (sh < 9) { float w = noise2(x * .22f, z * .22f + T_ * .3f, 35), k = ss(9, 0, sh) * ss(.52f, .86f, w + .22f * sinf(sh * 1.1f - T_ * 1.7f)); q += (V{.5f, .55f, .6f} * dot(HEMI, V{.6f, .6f, .6f}) + V{.02f, .025f, .03f}) * (k * (ly->sdf ? .5f : 1.6f)); } }
    return q;
}
