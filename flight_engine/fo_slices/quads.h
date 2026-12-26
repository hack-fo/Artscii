// Flat things that stand in the world as they are: the sides of a computer, its keys, and a screen with a living picture on it.
#pragma once
#include "scene.h"
static const int QUAD = 20;                                  // corner O, sides U and V, kind, colour, colour of the edges, how wide they are, gain, a, b
static V texel(const float *tex, int tw, int th, float u, float v) {
    u = clamp(u * tw - .5f, 0, tw - 1.001f); v = clamp(v * th - .5f, 0, th - 1.001f); int i = (int)u, j = (int)v; u -= i; v -= j; const float *q = tex + ((size_t)j * tw + i) * 3, *r = q + tw * 3; V c; for (int k = 0; k < 3; k++) (&c.x)[k] = (q[k] * (1 - u) + q[k + 3] * u) * (1 - v) + (r[k] * (1 - u) + r[k + 3] * u) * v; return c;
}
// what a point of such a side looks like: s and v from 0 to 1, px: a picture point in metres
static V side(const float *q, float s, float v, float px, float lu, float lv, float face, const float *tex, int tw, int th, uint8_t &mat, float &solid) {
    int kind = (int)q[9]; V c = {q[10], q[11], q[12]}, e = {q[13], q[14], q[15]}; float ew = q[16], gain = q[17]; float x = s * lu, y = v * lv, dx = std::min(x, lu - x), dy = std::min(y, lv - y); mat = M_WALL; solid = 1; c = c * face;
    if (kind == 1) {                                          // the glass: round corners, a picture, darker towards the rim
        float cr = .10f * std::min(lu, lv), ax = std::max(0.f, cr - dx), ay = std::max(0.f, cr - dy), in = cr - sqrtf(ax * ax + ay * ay); if (dx > cr && dy > cr) in = std::min(dx, dy); float a = sat(in / px + .5f); float X = s * 2 - 1, Y = v * 2 - 1, k = 1 + q[18] * (X * X + Y * Y) - q[18] * .5f; V p = tex ? texel(tex, tw, th, (X * k * .5f + .5f), 1 - (Y * k * .5f + .5f)) : V{0, 0, 0}; float vig = 1 - q[19] * powf(std::max(fabsf(X), fabsf(Y)), 6);
        p = p * (gain * vig); float rim = expf(-std::max(0.f, in) / std::max(ew, 1e-3f)); p += e * (rim * a); mat = M_FX; c = p * a + V{q[10], q[11], q[12]} * (1 - a); return c;
    }
    float edge = std::max(cover(dx - ew * .5f, ew * .5f, px), cover(dy - ew * .5f, ew * .5f, px)); float add = 0;
    if (kind == 2) {                                          // keys: a columns, b rows; those the music presses light up
        int nx = (int)q[18], ny = (int)q[19]; float u = s * nx, w = v * ny; int i = (int)u, j = (int)w; float fx = (u - i - .5f) * lu / nx, fy = (w - j - .5f) * lv / ny, hx = lu / nx * .40f, hy = lv / ny * .38f; float in = cover(fx, hx, px) * cover(fy, hy, px), core = cover(fx, hx - ew * 1.1f, px) * cover(fy, hy - ew * 1.1f, px); int b = (int)((i + .5f) / nx * 26); float lv_ = SPEC[b] * 1.25f; float on = lv_ > (j + .35f) / ny ? 1.f : 0.f; add = std::max(0.f, in - core) * .9f; c = mix(c * .5f, c * 1.5f, in); c += e * (on * core * gain); if (on * core > .4f) mat = M_LIGHT; }
    else if (kind == 3) {                                     // a drive: a slot, a lever, a lamp
        float sl = cover(y - lv * .62f, lv * .05f, px) * cover(x - lu * .46f, lu * .38f, px); c = mix(c, V{0, 0, 0}, sl); add = std::max(add, cover(y - lv * .62f, lv * .05f + ew * .35f, px) * cover(x - lu * .46f, lu * .38f + ew * .35f, px) - sl); float d = sqrtf((x - lu * .12f) * (x - lu * .12f) + (y - lv * .26f) * (y - lv * .26f)), l = sat((lv * .10f - d) / px + .5f); c += V{1.3f, .10f, .05f} * (l * gain); if (l > .5f && gain > .3f) mat = M_LIGHT; }
    else if (kind == 4) { float w = cover(fract(y / (lv / q[18])) - .5f, .22f, px / (lv / q[18])) * cover(x - lu * .5f, lu * .42f, px); c = mix(c, c * .15f, w); add = w * .20f; }
    c += e * (std::max(edge, add)); if (edge > .5f) mat = M_WIRE; return c;
}
extern "C" void world_quads(const float *q, int n, const float *tex, int tw, int th, float amb, float sway) {
    for (int k = 0; k < n; k++, q += QUAD) {
        V O = {q[0], q[1], q[2]}, U = {q[3], q[4], q[5]}, W_ = {q[6], q[7], q[8]}, nn = norm(cross(U, W_)); float lu = len(U), lv = len(W_), iu = 1 / (lu * lu), iv = 1 / (lv * lv), dn = dot(O - cam.p, nn); float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f; bool ok = true;
        for (int a = 0; a < 25; a++) { V p = O + U * ((a % 5) * .25f) + W_ * ((a / 5) * .25f) - cam.p; float x, y, d; if (!project(p, x, y, d) || d < std::max(lu, lv) * .12f) { ok = false; break; } x0 = std::min(x0, x); x1 = std::max(x1, x); y0 = std::min(y0, y); y1 = std::max(y1, y); }
        if (!ok) { x0 = y0 = 0; x1 = W; y1 = H; } float o = 3 + .03f * (x1 - x0 + y1 - y0); int X0 = std::max(0, (int)(x0 - o)), X1 = std::min(W - 1, (int)(x1 + o)), Y0 = std::max(0, (int)(y0 - o)), Y1 = std::min(H - 1, (int)(y1 + o));
        float face = amb + (1 - amb) * std::max(0.f, dot(dn < 0 ? nn : nn * -1.f, MOOND)); if (nn.y > .7f) face = std::max(face, amb * 1.6f);
        for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++) {
            int i = y * W + x; V r = ray(i); float den = dot(r, nn); if (fabsf(den) < 1e-5f) continue; float t = dn / den; if (t < .02f || t > Z[i]) continue; V p = cam.p + r * t - O; float s = dot(p, U) * iu, v = dot(p, W_) * iv; if (s < 0 || s > 1 || v < 0 || v > 1) continue;
            uint8_t m; float solid, px = pix(t) * std::min(4.f, .5f + .5f / std::max(.12f, fabsf(den))); V c = side(q, s, v, px, lu, lv, face, tex, tw, th, m, solid); C[i * 3] = c.x; C[i * 3 + 1] = c.y; C[i * 3 + 2] = c.z; MAT[i] = m; Z[i] = t; ID[i] = SKY - 5;
        }
        if (sway > 0 && (q[9] == 1 || q[9] == 2)) for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {          // and in the water
            int i = y * W + x; if (ID[i] != WATER) continue; V r = ray(i), p0 = cam.p + r * Z[i]; float wv = noise2(p0.x * .10f + L[TIME] * .8f, p0.z * .35f - L[TIME] * 1.1f, 77) - .5f, wu = noise2(p0.x * .22f - L[TIME], p0.z * .16f + L[TIME] * .9f, 78) - .5f; V d = norm({r.x + wu * .10f, -r.y + wv * .16f, r.z}); float den = dot(d, nn); if (fabsf(den) < 1e-5f) continue; float t = dot(O - p0, nn) / den; if (t < 0) continue; V p = p0 + d * t - O; float s = dot(p, U) * iu, v = dot(p, W_) * iv; if (s < 0 || s > 1 || v < 0 || v > 1) continue;
            uint8_t m; float solid; V c = side(q, s, v, pix(Z[i] + t) * 2, lu, lv, face, tex, tw, th, m, solid) * (sway * (.25f + .75f * powf(1 - std::max(0.f, -r.y), 3))); C[i * 3] += c.x; C[i * 3 + 1] += c.y; C[i * 3 + 2] += c.z; }
    }
}
