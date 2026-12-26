// Light that has no surface: lamps, trails, beams, fireworks. And round things: people.
#pragma once
#include "scene.h"
struct Stroke { V a, b, ca, cb; float w; float lim; };    // w: width in metres; lim: never thinner than this many picture points
static std::vector<Stroke> strokes;
#ifdef SHEET
static bool FREE = false;                                 // strokes that are not part of the town: the bend does not touch them
static bool toscreen(V p, float &x, float &y, float &d, bool bent = true) { if (bent && !FREE) { p.y += 0; if (!roll(p)) return false; } return project(eye(p) - cam.p, x, y, d); }
#else
static bool toscreen(V p, float &x, float &y, float &d, bool bent = true) { if (bent) { p.y += 0; if (!roll(p)) return false; } return project(eye(p) - cam.p, x, y, d); }
#endif
static void drawstroke(const Stroke &s, int depth = 0) {
    V a = s.a, b = s.b; float x0, y0, d0, x1, y1, d1; bool o0 = toscreen(a, x0, y0, d0), o1 = toscreen(b, x1, y1, d1);
    float l = len(b - a), dm = std::min(d0, d1);
    if (depth < 7 && ((!o0 || !o1) ? l > 1.5f : (l > dm * (cam.tm > 1.35f ? .16f : .5f) || (B.on > .5f && l > 60)))) { V m = (a + b) * .5f, cm = (s.ca + s.cb) * .5f; drawstroke({a, m, s.ca, cm, s.w, s.lim}, depth + 1); drawstroke({m, b, cm, s.cb, s.w, s.lim}, depth + 1); return; }
    if (!o0 || !o1 || dm < .3f) return; float w = s.w * cam.foc / dm, k = 1; if (w < s.lim) { k = std::max(s.lim > 2 ? .72f : .30f, w / s.lim); w = s.lim; } if (w > 60) return; float r = w * .5f + .8f;
    int X0 = std::max(0, (int)(std::min(x0, x1) - r)), X1 = std::min(W - 1, (int)(std::max(x0, x1) + r)), Y0 = std::max(0, (int)(std::min(y0, y1) - r)), Y1 = std::min(H - 1, (int)(std::max(y0, y1) + r)); if (X0 > X1 || Y0 > Y1) return;
    float dx = x1 - x0, dy = y1 - y0, q = dx * dx + dy * dy, iq = q > 1e-6f ? 1 / q : 0;
    for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++) {
        float u = x + .5f - x0, v = y + .5f - y0, t = sat((u * dx + v * dy) * iq), ex = u - dx * t, ey = v - dy * t, e = sqrtf(ex * ex + ey * ey), c = sat((w * .5f + .8f - e) / 1.6f + .0f); if (c <= 0) continue; float d = d0 + (d1 - d0) * t; int i = y * W + x; if (d > Z[i] + .5f + d * .004f) continue;
        if (cam.flip) { if (eye(mix(a, b, t)).y > WL) continue; } V g = mix(s.ca, s.cb, t) * (c * c * k); float *o = &C[i * 3]; o[0] += g.x; o[1] += g.y; o[2] += g.z; if (g.x + g.y + g.z > .12f && ID[i] <= SKY + 0) MAT[i] = M_FX; else if (g.x + g.y + g.z > .5f) MAT[i] = M_FX;
    }
}
static void glowdot(V p, V c, float rm, float rmin, float rmax, float bias, bool mark = true) {   // a soft round light, rm metres across
    float x, y, d; if (!toscreen(p, x, y, d) || d < .4f) return; if (cam.flip && eye(p).y > WL) return; float r = rm * cam.foc / d, k = 1; if (r < rmin) { k = std::max(.25f, r / rmin); r = rmin; } r = std::min(r, rmax);
    int ix = (int)x, iy = (int)y; if (x < -r || y < -r || x > W + r || y > H + r) return; int cx = std::min(W - 1, std::max(0, ix)), cy = std::min(H - 1, std::max(0, iy)); if (d > Z[cy * W + cx] + bias) return; float R = r * 2.2f, i2 = 1 / (r * r); int X0 = std::max(0, (int)(x - R)), X1 = std::min(W - 1, (int)(x + R)), Y0 = std::max(0, (int)(y - R)), Y1 = std::min(H - 1, (int)(y + R));
    for (int v = Y0; v <= Y1; v++) for (int u = X0; u <= X1; u++) { float ex = u + .5f - x, ey = v + .5f - y, g = k * expf(-(ex * ex + ey * ey) * i2 * 1.4f); if (g < .01f) continue; int i = v * W + u; C[i * 3] += c.x * g; C[i * 3 + 1] += c.y * g; C[i * 3 + 2] += c.z * g; if (mark && g > .5f) MAT[i] = M_LIGHT; }
}
static void streetlights() {
    if (!LP || L[LAMP] <= 0) return; static const V tint[3] = {{1.f, .60f, .24f}, {.86f, .94f, 1.f}, {1.f, .76f, .46f}};
#ifdef SHEET
    for (int i = 0; i < NLP; i++) { const float *q = LP + 5 * i; V p = {q[0], q[1], q[2]}; if (L[LITR] > 0) { float a = awake(p.x, p.z); if (a <= 0) continue; } if (!onsheet(p.x, p.z)) continue; p.y += hop(p.x, p.z); V e = p; if (!roll(e)) continue; e = eye(e); if (!seen(e, 1)) continue; float d = len(e - cam.p); if (d > 9000) continue; glowdot(p, tint[(int)q[4]] * (L[LAMP] * q[3] * 1.25f / (1 + d * .00035f)), .32f * sqrtf(q[3]), .72f, 14, 2.5f); }
#else
    for (int i = 0; i < NLP; i++) { const float *q = LP + 5 * i; V p = {q[0], q[1], q[2]}; if (L[LITR] > 0) { float a = awake(p.x, p.z); if (a <= 0) continue; } p.y += hop(p.x, p.z); V e = p; if (!roll(e)) continue; e = eye(e); if (!seen(e, 1)) continue; float d = len(e - cam.p); if (d > 9000) continue; glowdot(p, tint[(int)q[4]] * (L[LAMP] * q[3] * 1.25f / (1 + d * .00035f)), .32f * sqrtf(q[3]), .72f, 14, 2.5f); }
#endif
}
// a searchlight or laser: brightest where it starts
static void beam(V a, V b, V c, float w0, float w1, float fall, int n) { for (int i = 0; i < n; i++) { float t0 = (float)i / n, t1 = (float)(i + 1) / n; strokes.push_back({mix(a, b, t0), mix(a, b, t1), c * powf(1 - t0, fall), c * powf(1 - t1, fall), mixf(w0, w1, (t0 + t1) * .5f), .9f}); } }

// ---------------------------------------------------------------- fireworks: x y z age kind size r g b r2 g2 b2 number seed power fromx fromz ground
static const int SHELL = 18;
static void shell(const float *q) {
    V o = {q[0], q[1], q[2]}, c1 = {q[6], q[7], q[8]}, c2 = {q[9], q[10], q[11]}; float t = q[3], R = q[5], pw = q[14]; int kind = (int)q[4], n = (int)q[12], sd = (int)q[13];
    if (t < 0) {                                           // still climbing
        if (t < -1.6f) return; V g = {q[15], q[17], q[16]}; auto at_ = [&](float s) { float u = sat(1 + s / 1.6f), e = 1 - (1 - u) * (1 - u); V p = mix(g, o, e); p.x += 1.2f * sinf(s * 21 + sd); return p; };
        for (int i = 0; i < 9; i++) { float a = t - i * .035f, b = a - .035f, k = 1 - i / 9.f; strokes.push_back({at_(a), at_(b), V{1.f, .74f, .36f} * (1.5f * k * k), V{1.f, .55f, .2f} * (1.1f * k * k), .55f, .8f}); } return;
    }
    static const float LIFE[8] = {2.1f, 2.6f, 4.6f, 2.0f, 3.2f, 2.6f, 1.6f, 3.6f}; float life = LIFE[kind & 7]; if (t > life) return;
    float kd = kind == 2 || kind == 7 ? 1.5f : 2.5f, gr = kind == 2 || kind == 7 ? 7.5f : 4.2f; auto pos = [&](V d, float s) { s = std::max(0.f, s); float e = 1 - expf(-kd * s); V p = o + d * (R * e); p.y -= gr * (s - e / kd) * 1.6f; return p; };
    V up = norm({h1(sd, 1) - .5f, .8f, h1(sd, 2) - .5f}), sx = norm(cross(up, {0, 0, 1})), sy = cross(sx, up);
    for (int i = 0; i < n; i++) {
        float a = h1(sd, i, 1), b = h1(sd, i, 2), r = h1(sd, i, 3); V d; float sp = 1;
        if (kind == 3) { float w = 6.2831853f * (i + .5f * a) / n; d = sx * cosf(w) + sy * sinf(w); sp = .98f + .04f * r; if (i % 3 == 0) sp *= .62f; }
        else if (kind == 6) { float w = 6.2831853f * a; d = norm({cosf(w) * .32f * b, 1, sinf(w) * .32f * b}); sp = .5f + .8f * r; }
        else { float z = 1 - 2 * (i + .5f) / n, w = i * 2.39996f + sd, e = sqrtf(std::max(0.f, 1 - z * z)); d = {e * cosf(w), z, e * sinf(w)}; d = norm(d + V{a - .5f, b - .5f, r - .5f} * .16f); sp = kind == 5 ? .35f + .75f * r : kind == 0 && i % 4 == 0 ? .55f : .92f + .14f * r; }
        d = d * sp; float u = t / (life * (.82f + .18f * a)); if (u >= 1) continue; float br = pw * (kind == 2 || kind == 7 ? powf(1 - u, .8f) : powf(1 - u, .65f)) * (1 + 2.2f * expf(-t * 7)); V c = mix(c1, c2, ss(.38f, .52f, u)); if (kind == 0 && i % 4 == 0) c = c2;
        if (u > .62f || kind == 5 || kind == 7) { float tw = h1(sd + i, (int)(t * 26)); br *= kind == 5 || kind == 7 ? (tw > .55f ? 1.9f : .16f) : mixf(1, tw > .5f ? 1.7f : .2f, ss(.62f, .85f, u)); }
        float tail = kind == 1 ? .42f : kind == 2 ? .85f : kind == 7 ? .5f : kind == 4 ? .55f : kind == 6 ? .20f : .10f; int m = kind == 2 ? 7 : kind == 1 || kind == 7 || kind == 4 ? 4 : 2; float w = kind == 4 ? 2.2f : 1.05f; V p0 = pos(d, t);
        for (int j = 0; j < m; j++) { float s1 = t - tail * (j + 1) / m; if (s1 < 0) s1 = 0; V p1 = pos(d, s1); float k0 = 1 - (float)j / m, k1 = 1 - (float)(j + 1) / m; V tc = kind == 2 ? mix(c, {1.f, .45f, .10f}, 1 - k0) : c; strokes.push_back({p0, p1, tc * (br * k0 * k0 * 1.25f), tc * (br * k1 * k1 * 1.25f), w, L[CALM] > 0 ? 2.1f : .85f}); p0 = p1; if (s1 <= 0) break; }
    }
}
