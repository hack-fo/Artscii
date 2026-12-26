// The flight engine: the real town and islands, seen through a fisheye lens. setup_engine.py compiles it three times:
//   (nothing)  as most films use it      -DFOLD  the town can fold shut like a book      -DSHEET  a piece of the town can be rolled up into a pipe or a doughnut
#include "folk.h"
#include "type.h"
static std::vector<float> MIR; static int REFLECT = 1;
#include "demo.h"
#ifdef SHEET
#include "quads.h"
#endif

static inline float rim(const Set &S, int f, V p, float px) {      // how close to an edge of its piece
    const float *v = S.v + 15 * f; int n = S.n[f]; float b = 1e9f; for (int i = 0; i < n; i++) { V a = {v[3 * i], v[3 * i + 1], v[3 * i + 2]}; int j = (i + 1) % n; V e = V{v[3 * j], v[3 * j + 1], v[3 * j + 2]} - a, q = p - a; float t = sat(dot(q, e) / (dot(e, e) + 1e-9f)); b = std::min(b, len(q - e * t)); } return sat(1.3f - b / std::max(px, .03f));
}
static void paint() {
    HEMI = {L[AR], L[AG], L[AB]}; MOOND = norm({L[MX], L[MY], L[MZ]}); MOONC = {L[MR], L[MG], L[MB]}; SKYF = {0, 0, 0}; for (int i = 0; i < NLT; i++) { SKYF += V{LT[i][3], LT[i][4], LT[i][5]} * .020f; HEMI += V{LT[i][3], LT[i][4], LT[i][5]} * .02f; }
    V wire = {L[WIR], L[WIG], L[WIB]}, cont = {L[COR], L[COG], L[COB]}, shc = {L[SHCR], L[SHCG], L[SHCB]}, rimc = {L[RMR], L[RMG], L[RMB]};
    for (int i = 0; i < N; i++) {
        V r = ray(i), d = r; if (cam.flip) d.y = -d.y; float t = Z[i]; int id = ID[i]; V c; uint8_t mat = M_SKY;
        if (id == SKY) { c = sky(d, !cam.flip); float a = c.y; mat = d.y > .02f && L[AUR] > 0 && a > .10f ? M_AURORA : M_SKY; if (L[WIRE] > 0) c = c * (1 - .15f * L[WIRE]); C[i * 3] = c.x; C[i * 3 + 1] = c.y; C[i * 3 + 2] = c.z; MAT[i] = mat; continue; }
        V Q = eye(cam.p + r * t), P = unroll(Q); float px = pix(t) * (.55f + .45f / std::max(.12f, fabsf(d.y) + .25f)), p1 = pix(t); V n = {0, 1, 0}, glow = {0, 0, 0}; float edge = 0, lam = 1;
        if (id == GROUND) { P.y -= hop(P.x, P.z); const Layer *l = land(P.x, P.z); if (l && l->lake && at(*l, l->lake, P.x, P.z) > 0) { id = WATER; mat = M_WATER; P.y = l->level; c = paint_water(P, d, t, px, i, REFLECT && !cam.flip && B.on < .5f && fabsf(WL - l->level) < .5f ? &MIR : nullptr); } else { c = paint_ground(P, n, px, mat, l); if (l && l->glow && L[LAMP] > 0) { float g = at(*l, l->glow, P.x, P.z); glow = V{1.f, .66f, .30f} * (g * .42f * L[LAMP] * awake(P.x, P.z)); if (g > .6f) mat = M_LIGHT; } } }
#ifdef SHEET
        else if (id == WATER) { mat = M_WATER; c = paint_water(P, B.on > 1.5f ? inward(d) : B.on > .5f ? norm(P - unroll(cam.p)) : d, t, px, i, REFLECT && !cam.flip && B.on < .5f && fabsf(WL - SEA) < .5f ? &MIR : nullptr); }
#else
        else if (id == WATER) { mat = M_WATER; c = paint_water(P, B.on > .5f ? norm(P - unroll(cam.p)) : d, t, px, i, REFLECT && !cam.flip && B.on < .5f && fabsf(WL - SEA) < .5f ? &MIR : nullptr); }
#endif
        else if (id <= CAPS) { const Caps &k = caps[CAPS - id]; V q = Q - k.a, ba = k.b - k.a; float s = sat(dot(q, ba) / (dot(ba, ba) + 1e-9f)); n = norm(q - ba * s); c = k.col; mat = M_FOLK; if (k.kind == 3) { glow = c * k.glow; mat = M_LIGHT; } if (k.kind >= 5) { float e = std::max(0.f, -dot(n, d)); glow = c * (k.glow * (.55f + .45f * e)); c = {0, 0, 0}; mat = k.kind == 5 ? M_LIGHT : M_FX; } if (k.kind == 4) { float w = fract(s * 3 + .1f); if (w < .33f) c = c * .35f; } float e = 1 - fabsf(dot(n, d)); glow += rimc * (e * e * .9f) * (k.kind == 3 || k.kind >= 5 ? 0.f : 1.f); lam = .8f; P = Q; }
        else { int s = id >> 24, f = id & 0xffffff; const Set &S = sets[s]; if (s == 0) { P.y -= hop(P.x, P.z); if (L[EQ] > 0 || L[RISE] > 0) { int b = owner[f]; float g = grow(b); if (g != 1) { float base = S.ball[4 * b + 1] - S.ball[4 * b + 3] * .5f; P.y = base + (P.y - base) / g; } } } V p = s ? back(S, P) : P; c = paint_face(S, s, f, p, n, p1, mat, glow); if (L[WIRE] > 0) { const float *a = S.a + 24 * f; edge = rim(S, f, p, p1 * 1.1f * std::max(1.f, L[WTH])) * (.10f + .90f * ss(2.5f, 9.f, std::max(a[16], a[17]) / (p1 + 1e-6f))); } }
        if (L[CALM] > 0 && id != WATER && (id == GROUND || id > CAPS)) {      // far away: dark roofs, glowing streets, a window here and there
            float f = L[CALM] * ss(.40f, 1.3f, p1);
            if (f > 0) {
                if (id == GROUND) { if (mat == M_ROAD) { lam = 1 + 3.4f * f; c = mix(c, V{.11f, .10f, .09f}, f); } else { lam = 1 - .95f * f; c = c * (1 - .55f * f); } }
                else { int s = id >> 24, b = s == 0 ? owner[id & 0xffffff] : 0; float r = h1(b, 71); lam = 1 - .95f * f; c = mix(c, V{.040f, .050f, .095f} * (.5f + .9f * h1(b, 72)), f * .92f); glow = glow * mixf(1.f, s ? 1.f : r < .30f ? 1.9f : .10f, f); if (f > .5f && mat == M_LIGHT && r >= .34f && s == 0) mat = M_ROOF; }
            }
        }
        if (id != WATER) { V e = light(P, n, lam); if (L[DOTS] > 0) { V b = norm(V{L[DOTX], L[DOTY], L[DOTZ]} - P); e += dots(P, p1) * (.25f + .75f * std::max(0.f, dot(n, b))); glow += dots(P, p1) * .05f; } c = c * e + glow; }
        if (L[CONT] > 0 && (id == GROUND)) { float y = P.y / L[CONTD] - L[CONTPH], q = fabsf(fract(y) - .5f) * 2, w = px / L[CONTD] * (1 - n.y * n.y + .06f) * 2.2f + .05f; float k = ss(1 - std::min(.8f, w * 1.6f), 1.f, q); c += cont * (k * L[CONT] * (.35f + .65f * ss(0, .3f, 1 - n.y + .15f))); if (k > .5f) mat = M_WIRE; }
        if (L[WIRE] > 0) {
            float dx = P.x - L[WX], dz = P.z - L[WZ], D = sqrtf(dx * dx + dz * dz), w = L[WIRE]; if (L[WRAD] > 0) w *= ss(L[WRAD] - 2, L[WRAD] + 2, D);
            if (w > 0) { float g = px < .25f ? 4.f : px < .8f ? 10.f : px < 3 ? 40.f : px < 12 ? 160.f : 640.f, l = 0; if (id == GROUND) { l = std::max(cover(fract(P.x / g + .5f) * g - g * .5f, px * .55f * std::max(1.f, L[WTH]), px), cover(fract(P.z / g + .5f) * g - g * .5f, px * .55f * std::max(1.f, L[WTH]), px)); float h = g * .25f; l = std::max(l * .55f, cover(fract(P.y / h + .5f) * h - h * .5f, px * .7f * (1.05f - n.y) + .02f, px)); } else if (id == WATER) { float g2 = g * 2; l = .42f * std::max(cover(fract(P.z / g2 + .5f) * g2 - g, px * .5f * std::max(1.f, L[WTH]), px), cover(fract(P.x / g2 + .5f) * g2 - g, px * .5f * std::max(1.f, L[WTH]), px)); } else if (id <= CAPS) l = .25f + .75f * (1 - fabsf(dot(n, d))); else l = edge; float near_ = expf(-t * .00035f), made = 1; if (L[WFAR] > 0) { near_ *= 1.f / (1 + powf(p1 / L[WFAR], 1.6f)); l *= near_ * 1.15f > .05f ? 1.f : .4f; } if (L[WBAND] > 0) { float e = (L[WBAND] - D) / 40; made = e < 0 ? 0 : 1 + 3.5f * expf(-e * 1.6f); } V q = wire * ((l * (1.15f * near_ + (L[WFAR] > 0 ? .035f : .12f)) + .012f) * made); if (glow.x + glow.y + glow.z > .6f && id > CAPS && id != GROUND) q += wire * .35f; c = mix(c, q, w); mat = w > .5f ? M_WIRE : mat; }
        }
        if (L[SHA] > 0) { float dx = P.x - L[SX], dz = P.z - L[SZ], D = sqrtf(dx * dx + dz * dz), q = (D - L[SHR]) / L[SHW]; if (q < 1.6f) { float k = q > 0 ? expf(-q * q * 4) : expf(q * .8f) * .35f + .65f * expf(-q * q * 3); c += shc * (k * L[SHA] * (.25f + .75f * std::max(0.f, 1 - n.y * .5f))); } }
#ifdef SHEET
        if (B.on > 1.5f && L[SEAM] > 0) { float q = 1; if (B.q1 != 0) q = ss(0, L[SEAM], B.Lw - fabsf(across(P.x, P.z))); if (B.q2 != 0) q = std::min(q, ss(0, L[SEAM], B.A - fabsf(along(P.x, P.z)))); c = c * q; }
        if (B.on > 1.5f && B.shade > 0) { unroll2(Q); V u = outward({0, 1, 0}); c = c * mixf(1, .10f + .95f * ss(-.35f, .75f, dot(u, MOOND)), B.shade); }
#endif
        c = fog(c, d, t); C[i * 3] = c.x; C[i * 3 + 1] = c.y; C[i * 3 + 2] = c.z; MAT[i] = mat;
    }
}
// lamps hanging in the air, thousands if need be: x y z radius r g b glow. They are there in the water, too
static std::vector<float> GLOB;
static void globes() {
    for (size_t i = 0; i + 8 <= GLOB.size(); i += 8) { const float *q = &GLOB[i]; if (q[7] <= 0) continue; V p = {q[0], q[1], q[2]}; float d = len(eye(p) - cam.p), r = std::max(fabsf(q[3]), (q[3] < 0 ? 1.7f : .62f) * d / cam.foc); caps.push_back({p, p, r, r, {q[4], q[5], q[6]}, q[7], q[3] < 0 ? 6.f : 5.f}); }
}
// whatever shines behind the lamps is held back close to them, so that what they write can be read
static float GDARK = 0; static int GROOM = 13;
static void quiet() {
    if (GDARK <= 0 || GLOB.empty()) return; static std::vector<uint8_t> a, b; a.assign(N, 0); b.assign(N, 0); int r = GROOM;
    for (int i = 0; i < N; i++) if (ID[i] <= CAPS && caps[CAPS - ID[i]].kind == 5 && caps[CAPS - ID[i]].glow > .9f) a[i] = 1;
    for (int y = 0; y < H; y++) { int last = -999; uint8_t *p = &a[y * W], *q = &b[y * W]; for (int x = 0; x < W; x++) { if (p[x]) last = x; if (x - last <= r) q[x] = 1; } last = 99999; for (int x = W - 1; x >= 0; x--) { if (p[x]) last = x; if (last - x <= r) q[x] = 1; } }
    for (int x = 0; x < W; x++) { int last = -999; for (int y = 0; y < H; y++) { if (b[y * W + x]) last = y; if (y - last <= r) a[y * W + x] |= 2; } last = 99999; for (int y = H - 1; y >= 0; y--) { if (b[y * W + x]) last = y; if (last - y <= r) a[y * W + x] |= 2; } }
    for (int i = 0; i < N; i++) if (a[i] == 2) { C[i * 3] *= 1 - GDARK; C[i * 3 + 1] *= 1 - GDARK; C[i * 3 + 2] *= 1 - GDARK; }
}
struct Extra { const float *shells; int ns; const float *lines; int nl; const float *people; int np; float beat; };
static void geometry(const Extra &x) {
    std::fill(Z.begin(), Z.begin() + N, 1e9f); std::fill(ID.begin(), ID.begin() + N, (int)SKY); lands(); things(); caps.clear(); size_t m = strokes.size(); (void)m; if (x.np) folk(x.people, x.np, x.beat); globes(); for (int i = 0; i < (int)caps.size(); i++) limb(caps[i], CAPS - i); if (B.on < .5f && !cam.flip) sea();
}
static void lights(const Extra &x) {
    streetlights(); for (int i = 0; i < x.ns; i++) shell(x.shells + SHELL * i); for (int i = 0; i < x.nl; i++) { const float *q = x.lines + 14 * i; strokes.push_back({{q[0], q[1], q[2]}, {q[3], q[4], q[5]}, {q[6], q[7], q[8]}, {q[9], q[10], q[11]}, q[12], q[13]}); }
#ifdef SHEET
    FREE = B.on > 1.5f; for (auto &s : strokes) drawstroke(s); FREE = false;
#else
    for (auto &s : strokes) drawstroke(s);
#endif
    if (!cam.flip) quiet();
}
extern "C" {
int nlook() { return NLOOK; }
const char *looknames() { return
#define X(n) #n " "
    LOOKS(X)
#undef X
    ; }
void add_layer(const float *h, const float *sdf, int n, int m, float x0, float z0, float c, int water) { layer(h, sdf, n, m, x0, z0, c, water ? WATER : GROUND); }
void clear_layers() { layers.clear(); }
void extras(int l, const float *glow, const float *lake, float level) { layers[l].glow = glow; layers[l].lake = lake; layers[l].level = level; }
void sealevel(float y) { SEA = y; }
void set_globes(const float *p, int n, float dark, int room) { GLOB.assign(p, p + (size_t)n * 8); GDARK = dark; GROOM = room; }
void dot_colours(const float *c, int n) { DOTK = std::max(1, std::min(8, n)); memcpy(DOTC, c, (size_t)DOTK * 12); }
void hole(int l, float x0, float x1, float z0, float z1) { layers[l].hx0 = x0; layers[l].hx1 = x1; layers[l].hz0 = z0; layers[l].hz1 = z1; }
void set_town(const uint8_t *kind, const uint8_t *lamp, int g, const float *lp, int nlp) { KIND = kind; LAMPS = lamp; KG = g; LP = lp; NLP = nlp; }
void set_things(int s, const float *v, const int *n, const float *a, const int *st, const float *ball, int nb, int nf, int dance, float far_) { sets[s] = {v, n, a, st, ball, nb, nf, {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0}, false, far_}; if (s == 0) { EQN = dance; owner.assign(nf, 0); for (int b = 0; b < nb; b++) for (int f = st[b]; f < st[b + 1]; f++) owner[f] = b; } }
void move_things(int s, const float *m) { memcpy(sets[s].M, m, 48); sets[s].moved = true; }
void drop_things(int s) { sets[s].v = nullptr; }
#ifdef SHEET
void set_bend(const float *b) { memcpy(&B, b, sizeof(B)); if (B.hs == 0) B.hs = 1; }
int bend_size() { return sizeof(B) / 4; }
void set_slices(const float *h, int n) { SEGN = std::min(n, 128); memcpy(SEG, h, SEGN * 4); }
#else
void set_bend(const float *b) { memcpy(&B, b, sizeof(B)); }
#endif
#ifdef FOLD
void set_level(float w, const float *t, int n, float step) { LVW = w; LVN = std::min(256, n); LVS = step; memcpy(LVT, t, (size_t)LVN * 4); }
#endif
void set_detail(float d, float f) { DETAIL = d; FAR_ = f; }
float height(float x, float z) { return ground(x, z); }
void type_init(int cw, int ch, int sx, int sy, const float *atlas, int ng, const int *ramps, int levels) { type_setup(cw, ch, sx, sy, atlas, ng, ramps, levels); }
void forget() { T.fresh = true; }
// one moment, as light: the picture is left in C
void moment(const float *c, const float *look, const float *spec, const float *lt, int nlt, const float *shells, int ns, const float *lines, int nl, const float *people, int np, int w, int h, int reflect, float wl) {
    memcpy(L, look, sizeof(L)); memcpy(SPEC, spec, sizeof(SPEC)); NLT = std::min(nlt, 16); memcpy(LT, lt, NLT * 8 * 4); WL = wl; Extra x = {shells, ns, lines, nl, people, np, L[BEAT]}; REFLECT = reflect; V p = {c[0], c[1], c[2]};
    size(w, h); if (reflect && B.on < .5f && c[1] > wl) {
        size(w / 2, h / 2); lens(p, c + 3, c[12] * .5f, c[13], c[14] * .5f, c[15] * .5f, true); strokes.clear(); geometry(x); paint(); lights(x); MIR.resize((size_t)N * 4); for (int i = 0; i < N; i++) { MIR[i * 4] = C[i * 3]; MIR[i * 4 + 1] = C[i * 3 + 1]; MIR[i * 4 + 2] = C[i * 3 + 2]; MIR[i * 4 + 3] = 1; } size(w, h);
    }
    lens(p, c + 3, c[12], c[13], c[14], c[15], false); strokes.clear(); geometry(x); paint(); lights(x);
}
float *light_buffer() { return C.data(); }
float *depth_buffer() { return Z.data(); }
uint8_t *mat_buffer() { return MAT.data(); }
// motion blur: every point is smeared the way the drone moved since the camera c
void blur(const float *c, float amount, float most) {
    V p0 = {c[0], c[1], c[2]}, r = {c[3], c[4], c[5]}, u = {c[6], c[7], c[8]}, f = {c[9], c[10], c[11]}; float foc = c[12], k = c[13], cx = c[14], cy = c[15]; memcpy(C2.data(), C.data(), (size_t)N * 12);
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        int i = y * W + x; float t = std::min(Z[i], 1e5f); V q = cam.p + ray(i) * t - p0; float dl = len(q), den = k * dl + dot(q, f); if (den < dl * .08f) continue; float s = foc * (1 + k) / den, vx = (x + .5f - cx - dot(q, r) * s) * amount, vy = (y + .5f - cy + dot(q, u) * s) * amount, l = sqrtf(vx * vx + vy * vy); if (l < .8f) continue; if (l > most) { vx *= most / l; vy *= most / l; l = most; }
        int n = std::min(15, 3 + (int)(l * .45f)); float a = 0, b = 0, g = 0; for (int j = 0; j < n; j++) { float e = (j + .5f) / n - .5f; int X = (int)(x + .5f + vx * e), Y = (int)(y + .5f + vy * e); X = X < 0 ? 0 : X >= W ? W - 1 : X; Y = Y < 0 ? 0 : Y >= H ? H - 1 : Y; const float *o = &C2[((size_t)Y * W + X) * 3]; a += std::min(o[0], 5.f); g += std::min(o[1], 5.f); b += std::min(o[2], 5.f); }
        float *o = &C[(size_t)i * 3], w = 1.f / n; o[0] = a * w; o[1] = g * w; o[2] = b * w;
    }
}
// what happens to the picture on its way from the drone: tear static split zoom roll seed grey flash r g b spin
void post(const float *q) {
    float tear = q[0], stat = q[1], split = q[2], zoom = q[3], roll_ = q[4], grey = q[6], spin = q[11]; int sd = (int)q[5];
    if (zoom > .001f || fabsf(spin) > .001f) { memcpy(C2.data(), C.data(), N * 12); float cx = W * .5f, cy = H * .5f; int n = 9; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float u = x + .5f - cx, v = y + .5f - cy, r = 0, g = 0, b = 0; for (int k = 0; k < n; k++) { float f = (float)k / (n - 1), s = 1 - zoom * f, a = spin * (f - .5f), X = cx + (u - v * a) * s, Y = cy + (v + u * a) * s; int i = std::min(H - 1, std::max(0, (int)Y)) * W + std::min(W - 1, std::max(0, (int)X)); const float *o = &C2[i * 3]; r += std::min(o[0], 3.f); g += std::min(o[1], 3.f); b += std::min(o[2], 3.f); } float *o = &C[(y * W + x) * 3]; o[0] = r / n; o[1] = g / n; o[2] = b / n; } }
    if (tear > 0 || split > .3f || roll_ != 0) {
        memcpy(C2.data(), C.data(), N * 12); std::vector<uint8_t> m(MAT.begin(), MAT.begin() + N); int ro = (int)(roll_ * H);
        for (int y = 0; y < H; y++) { int yy = ((y + ro) % H + H) % H, band = y / 10; float a = 0; if (tear > 0) { float g = h1(band / 5, sd, 1); if (g < tear) a = (h1(band, sd, 2) - .5f) * W * .55f * tear + 14 * tear * sinf(y * .21f + sd); } int o = (int)a, s = (int)(split * (1 + (tear > 0 ? 2 * h1(band, sd, 3) : 0.f)));
            for (int x = 0; x < W; x++) { auto at_ = [&](int X) { X = X < 0 ? -X : X; X = X >= W ? 2 * W - 1 - X : X; return yy * W + std::min(W - 1, std::max(0, X)); }; int i = y * W + x; C[i * 3] = C2[at_(x + o + s) * 3]; C[i * 3 + 1] = C2[at_(x + o) * 3 + 1]; C[i * 3 + 2] = C2[at_(x + o - s) * 3 + 2]; MAT[i] = m[at_(x + o)]; } }
    }
    if (stat > 0) for (int y = 0; y < H; y += 2) { float l = h1(y / 2, sd, 7), k = stat * (l < stat ? 1.f : .35f); for (int x = 0; x < W; x += 3) { float v = h1(x / 3, y / 2, sd); v = v * v * v * 1.1f; for (int b = 0; b < 2; b++) for (int a = 0; a < 3 && x + a < W; a++) { int i = std::min(H - 1, y + b) * W + x + a; float *o = &C[i * 3]; o[0] += (v - o[0]) * k; o[1] += (v - o[1]) * k; o[2] += (v * 1.1f - o[2]) * k; if (k > .5f) MAT[i] = M_METAL; } } }
    if (grey > 0) for (int i = 0; i < N; i++) { float *o = &C[i * 3], l = o[0] * .3f + o[1] * .59f + o[2] * .11f; o[0] += (l - o[0]) * grey; o[1] += (l - o[1]) * grey; o[2] += (l - o[2]) * grey; }
    if (q[7] != 0) for (int i = 0; i < N; i++) { C[i * 3] += q[7] * q[8]; C[i * 3 + 1] += q[7] * q[9]; C[i * 3 + 2] += q[7] * q[10]; }
}
void letters(const float *s, uint8_t *out) { Style y; memcpy(&y, s, sizeof(y)); typeset(y); if (y.fine > .5f) press_fine(out, y.bloom); else press(out, y.bloom); }
void canvas(int w, int h) { size(w, h); }
// several moments in one picture: motion blur. add: 0 start, 1 more; take: back into the picture
static std::vector<float> SUM; static std::vector<uint8_t> SM; static float SW = 0;
void add_moment(int more, float w, int keep) { if (!more) { SUM.assign((size_t)N * 3, 0); SW = 0; } for (size_t i = 0; i < (size_t)N * 3; i++) SUM[i] += std::min(C[i], 6.f) * w; SW += w; if (keep) SM.assign(MAT.begin(), MAT.begin() + N); }
void take_moments() { float k = 1 / std::max(1e-6f, SW); for (size_t i = 0; i < (size_t)N * 3; i++) C[i] = SUM[i] * k; if (SM.size() == (size_t)N) std::copy(SM.begin(), SM.end(), MAT.begin()); }
}
