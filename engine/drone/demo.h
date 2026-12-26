// What an Amiga did in 1992: bars, plasma, vectors, balls, twisters. Drawn as light, set in letters afterwards.
#pragma once
#include "scene.h"
static inline V pick(const float *pal, int n, float u) { u = fract(u) * n; int i = (int)u % n, j = (i + 1) % n; float f = u - floorf(u); f = f * f * (3 - 2 * f); return mix(V{pal[3 * i], pal[3 * i + 1], pal[3 * i + 2]}, V{pal[3 * j], pal[3 * j + 1], pal[3 * j + 2]}, f); }
static inline void put(int i, V c, uint8_t m) { C[i * 3] = c.x; C[i * 3 + 1] = c.y; C[i * 3 + 2] = c.z; MAT[i] = m; }
static inline void lay(int i, V c, float a, uint8_t m) { float *o = &C[i * 3]; o[0] += (c.x - o[0]) * a; o[1] += (c.y - o[1]) * a; o[2] += (c.z - o[2]) * a; if (a > .5f) MAT[i] = m; }
extern "C" {
void demo_clear(const float *a, const float *b) {          // from colour a at the top to b at the bottom
    for (int y = 0; y < H; y++) { float t = (y + .5f) / H; V c = mix(V{a[0], a[1], a[2]}, V{b[0], b[1], b[2]}, t); for (int x = 0; x < W; x++) { put(y * W + x, c, M_SKY); Z[y * W + x] = 1e9f; ID[y * W + x] = SKY; } }
}
// bars: y (0..1) half-height r g b shine; the later ones lie on top. tilt: slope of the bars
void demo_copper(const float *q, int n, float tilt, float alpha) {
    for (int k = 0; k < n; k++, q += 6) { float hh = q[1] * H; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float u = (y + .5f - q[0] * H - (x - W * .5f) * tilt) / hh; if (u <= -1 || u >= 1) { if (tilt == 0) break; continue; } float s = sqrtf(1 - u * u), g = powf(std::max(0.f, 1 - fabsf(u + .28f) * 2.1f), 3); lay(y * W + x, V{q[2], q[3], q[4]} * (.10f + .95f * s) + V{1, 1, 1} * (g * q[5]), alpha, M_METAL); } }
}
void demo_plasma(float t, const float *pal, int n, float scale, float cyc, float steps, float gain) {
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float u = (x - W * .5f) / W * scale, v = (y - H * .5f) / W * scale, a = u + 1.4f * sinf(t * .31f), b = v + 1.7f * cosf(t * .23f);
        float s = sinf(u * 1.7f + t) + sinf((v * 1.3f + t * .8f)) + sinf((u + v) * .9f - t * .6f) + sinf(sqrtf(a * a + b * b + .5f) * 2.1f - t * 1.3f); s = s * .125f + .5f + cyc; if (steps > 0) s = floorf(s * steps) / steps; put(y * W + x, pick(pal, n, s) * gain, M_FX);
    }
}
// a picture turned and zoomed, repeated for ever, every other copy mirrored
void demo_roto(const float *tex, int tw, int th, float cx, float cy, float ang, float zoom, float gain, float bend, float t) {
    float c = cosf(ang) / zoom, s = sinf(ang) / zoom; for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float X = x + .5f - W * .5f, Y = y + .5f - H * .5f; if (bend != 0) { X += bend * sinf(Y * .012f + t); Y += bend * sinf(X * .014f + t * 1.3f); } float u = cx * tw + X * c - Y * s, v = cy * th + X * s + Y * c; float iu = floorf(u / tw), iv = floorf(v / th); u -= iu * tw; v -= iv * th; if ((int)iu & 1) u = tw - 1 - u; if ((int)iv & 1) v = th - 1 - v; u = clamp(u, 0, tw - 1.001f); v = clamp(v, 0, th - 1.001f); int i = (int)u, j = (int)v; u -= i; v -= j;
        const float *q = tex + ((size_t)j * tw + i) * 3, *r = q + tw * 3 * (j + 1 < th ? 1 : 0); int o = i + 1 < tw ? 3 : 0; V p; float *e = &p.x; for (int k = 0; k < 3; k++) e[k] = ((q[k] * (1 - u) + q[k + o] * u) * (1 - v) + (r[k] * (1 - u) + r[k + o] * u) * v) * gain; put(y * W + x, p, M_FX);
    }
}
// flat pieces: corners n, mode (0 cover, 1 glass: add), strength, r g b, then eight corners x y in picture points
void demo_polys(const float *q, int n) {
    for (int k = 0; k < n; k++, q += 22) {
        int m = (int)q[0], mode = (int)q[1]; float al = q[2]; V c = {q[3], q[4], q[5]}; const float *p = q + 6; float x0 = 1e9f, x1 = -1e9f, y0 = 1e9f, y1 = -1e9f, ar = 0; for (int i = 0; i < m; i++) { x0 = std::min(x0, p[2 * i]); x1 = std::max(x1, p[2 * i]); y0 = std::min(y0, p[2 * i + 1]); y1 = std::max(y1, p[2 * i + 1]); int j = (i + 1) % m; ar += p[2 * i] * p[2 * j + 1] - p[2 * j] * p[2 * i + 1]; } if (fabsf(ar) < .5f) continue; float sg = ar > 0 ? 1 : -1;
        int X0 = std::max(0, (int)floorf(x0)), X1 = std::min(W - 1, (int)ceilf(x1)), Y0 = std::max(0, (int)floorf(y0)), Y1 = std::min(H - 1, (int)ceilf(y1)); float ea[8], eb[8], ec[8]; for (int i = 0; i < m; i++) { int j = (i + 1) % m; float dx = p[2 * j] - p[2 * i], dy = p[2 * j + 1] - p[2 * i + 1], l = sg / (sqrtf(dx * dx + dy * dy) + 1e-6f); ea[i] = -dy * l; eb[i] = dx * l; ec[i] = -(ea[i] * p[2 * i] + eb[i] * p[2 * i + 1]); }
        for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++) { float e = 1e9f; for (int i = 0; i < m; i++) e = std::min(e, ea[i] * (x + .5f) + eb[i] * (y + .5f) + ec[i]); float a = sat(e + .5f); if (a <= 0) continue; int i = y * W + x; if (mode == 1) { C[i * 3] += c.x * a * al; C[i * 3 + 1] += c.y * a * al; C[i * 3 + 2] += c.z * a * al; if (a > .5f) MAT[i] = M_FX; } else lay(i, c, a * al, M_WALL); }
    }
}
// round things: x y radius r g b kind(0 shaded ball, 1 flat disc, 2 ring) strength; the later ones in front
void demo_balls(const float *q, int n) {
    for (int k = 0; k < n; k++, q += 8) { float r = q[2]; V c = {q[3], q[4], q[5]}; int X0 = std::max(0, (int)(q[0] - r - 1)), X1 = std::min(W - 1, (int)(q[0] + r + 1)), Y0 = std::max(0, (int)(q[1] - r - 1)), Y1 = std::min(H - 1, (int)(q[1] + r + 1)); int kd = (int)q[6];
        for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++) { float u = (x + .5f - q[0]) / r, v = (y + .5f - q[1]) / r, d = sqrtf(u * u + v * v), a = sat((1 - d) * r + .5f) * q[7]; if (a <= 0) continue; V o = c; if (kd == 0) { float z = sqrtf(std::max(0.f, 1 - d * d)), l = std::max(0.f, -.45f * u - .60f * v + .66f * z), h = powf(std::max(0.f, -.30f * u - .42f * v + .86f * z), 26); o = c * (.10f + .95f * l) + V{1, 1, 1} * (h * .9f); } else if (kd == 2) a *= sat((d - .72f) * r); lay(y * W + x, o, a, kd ? M_FX : M_FOLK); } }
}
// the ball itself: red and white, turning, over a grid
void demo_boing(float cx, float cy, float r, float spin, float tilt, const float *ca, const float *cb, float glow, float nl, float nb) {
    float ct = cosf(tilt), st = sinf(tilt); int X0 = std::max(0, (int)(cx - r - 2)), X1 = std::min(W - 1, (int)(cx + r + 2)), Y0 = std::max(0, (int)(cy - r - 2)), Y1 = std::min(H - 1, (int)(cy + r + 2));
    for (int y = Y0; y <= Y1; y++) for (int x = X0; x <= X1; x++) { float u = (x + .5f - cx) / r, v = -(y + .5f - cy) / r, d2 = u * u + v * v, a = sat((1 - sqrtf(d2)) * r + .5f); if (a <= 0) continue; float z = sqrtf(std::max(0.f, 1 - d2)), X = u * ct + v * st, Y = -u * st + v * ct; float lon = atan2f(X, z) / 6.2831853f + spin, lat = asinf(clamp(Y, -1, 1)) / 3.14159265f + .5f; int k = ((int)floorf(lon * nl) + (int)floorf(lat * nb)) & 1; float l = .16f + .95f * std::max(0.f, -.38f * u + .48f * v + .78f * z), h = powf(std::max(0.f, -.26f * u + .36f * v + .90f * z), 40); V c = (k ? V{ca[0], ca[1], ca[2]} : V{cb[0], cb[1], cb[2]}) * l + V{1, 1, 1} * (h * .7f); lay(y * W + x, c * (1 + glow), a, k ? M_WALL : M_LIGHT); }
}
// a room of lines: back wall and floor
void demo_grid(float hz, float pitch_, float sx, const float *c, float w, float depth_, float roll) {
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float Y = (y + .5f) - hz * H, X = x + .5f - W * .5f, k; if (Y < 0) { float gx = fract((X + sx) / pitch_ + .5f) - .5f, gy = fract(Y / pitch_) - .0f; gy = std::min(gy, 1 - gy); k = std::max(sat((w * .5f + .5f) - fabsf(gx) * pitch_), sat((w * .5f + .5f) - gy * pitch_)); } else { float z = depth_ / (depth_ - Y * .72f), wx = (X) * 1.f, pz; (void)z; float q = 1 + Y / (H * depth_); wx = X / q + sx; pz = (1 - 1 / q) * H * depth_ * 1.6f + roll; float gx = fract(wx / pitch_ + .5f) - .5f, gz = fract(pz / pitch_); gz = std::min(gz, 1 - gz); float dz = 1.6f / (q * q); k = std::max(sat((w * .5f + .5f) - fabsf(gx) * pitch_ * q), sat((w * .5f + .5f) - gz * pitch_ / dz)); } if (k > 0) lay(y * W + x, V{c[0], c[1], c[2]}, k * c[3], M_WIRE); }
}
// a square column, twisting
void demo_twister(float cx, float half, float t, float twist, float wob, const float *col, float lines, float gain) {
    for (int y = 0; y < H; y++) { float v = (y + .5f) / H, a = t + twist * sinf(v * 2.6f + t * .7f) + v * wob, X = cx * W + .10f * W * sinf(v * 3.1f + t * .9f); float e[5]; for (int i = 0; i < 5; i++) e[i] = X + half * W * 1.414f * sinf(a + i * 1.5707963f);
        for (int i = 0; i < 4; i++) { float x0 = e[i], x1 = e[i + 1]; if (x1 <= x0) continue; float sh = (x1 - x0) / (half * W * 2); V c = V{col[3 * i], col[3 * i + 1], col[3 * i + 2]}; for (int x = std::max(0, (int)x0); x <= std::min(W - 1, (int)x1); x++) { float al = std::min(sat(x + 1 - x0), sat(x1 - x)); float u = (x + .5f - x0) / (x1 - x0); float k = (((int)floorf(u * 4) + (int)floorf(v * lines + t * .5f)) & 1) ? 1.f : .45f; float ed = std::min(u, 1 - u) * (x1 - x0) < 2.f ? 1.6f : 1.f; lay(y * W + x, c * ((.12f + .95f * sh * sh) * k * ed * gain), al, M_WALL); } } }
}
// bars hung line by line, each line keeps what the one above had
void demo_kefrens(float t, const float *pal, int n, float w, float amp, float gain) {
    std::vector<V> row(W, V{0, 0, 0}); std::vector<uint8_t> on(W, 0); for (int y = 0; y < H; y++) { float v = (float)y / H; float x = W * (.5f + amp * (.30f * sinf(t * 1.1f + v * 5.1f) + .22f * sinf(-t * 1.7f + v * 8.7f) * cosf(t * .6f + v * 2.3f))); V c = pick(pal, n, v * 1.3f + t * .05f); for (int i = std::max(0, (int)(x - w)); i <= std::min(W - 1, (int)(x + w)); i++) { float u = (i + .5f - x) / w; if (fabsf(u) >= 1) continue; float s = sqrtf(1 - u * u); row[i] = (c * (.08f + .95f * s) + V{1, 1, 1} * (powf(std::max(0.f, 1 - fabsf(u + .3f) * 2.4f), 3) * .6f)) * gain; on[i] = 1; } for (int i = 0; i < W; i++) if (on[i]) put(y * W + i, row[i], M_METAL); }
}
// two sets of rings lying over one another
void demo_rings(float x0, float y0, float x1, float y1, float w, const float *ca, const float *cb, float shift) {
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float a = sqrtf((x - x0 * W) * (x - x0 * W) + (y - y0 * H) * (y - y0 * H)), b = sqrtf((x - x1 * W) * (x - x1 * W) + (y - y1 * H) * (y - y1 * H)); auto s = [&](float d) { float f = fract(d / (2 * w) - shift); return sat((.25f - fabsf(f - .5f)) * 2 * w + .5f); }; float p = s(a), q = s(b), k = p + q - 2 * p * q; put(y * W + x, mix(V{ca[0], ca[1], ca[2]}, V{cb[0], cb[1], cb[2]}, k), M_FX); }
}
// flying down a tube. shape 0 round, 1 square
void demo_tunnel(float t, float cx, float cy, float turn, const float *pal, int n, float seg, float ring, int shape, float dark, float gain, float bendx, float bendy) {
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float u = (x + .5f - cx * W) / W, v = (y + .5f - cy * H) / W; float r = shape ? std::max(fabsf(u), fabsf(v) * .8f) : sqrtf(u * u + v * v); r += 1e-4f; float z = .22f / r; float bx = bendx * z * z * .010f, by = bendy * z * z * .010f; u += bx; v += by; r = (shape ? std::max(fabsf(u), fabsf(v) * .8f) : sqrtf(u * u + v * v)) + 1e-4f; z = .22f / r; float a = atan2f(v, u) / 6.2831853f + turn + .02f * z; float p = z * ring + t, s = a * seg; int k = ((int)floorf(p) + (int)floorf(s)) & 1; float ex = std::min(fract(p), 1 - fract(p)), ey = std::min(fract(s), 1 - fract(s)); float e = ss(.0f, .06f, std::min(ex, ey)); V c = pick(pal, n, (floorf(p) + .01f) / n); float f = expf(-z * dark); put(y * W + x, c * ((k ? 1.f : .16f) * f * gain * (.35f + .65f * e)), k ? M_WALL : M_METAL); }
}
void demo_fire(float t, float h, float gain, float scale) {
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { float v = 1 - (y + .5f) / H, u = (x - W * .5f) / W; if (v > h * 1.8f) continue; float w = .10f * sinf(v * 9 - t * 3.f) * v; float n_ = fbm2((u + w) * 5.f * scale, v * 4.2f * scale - t * 2.4f, 5, 4), m = fbm2((u - w) * 11.f * scale, v * 8.f * scale - t * 4.1f, 9, 3); float q = (n_ * .72f + m * .28f) * 1.55f + .22f - v / h; if (q <= 0) continue; q = std::min(q, 1.1f); V c = V{sat(q * 2.2f), sat(q * 1.25f - .30f), sat(q * 1.1f - .85f)}; lay(y * W + x, c * (gain * (.35f + .75f * q)), sat(q * 5), M_FX); }
}
// light every so many lines, as a tube did
void demo_lines(float a) { for (int y = 0; y < H; y++) if ((y >> 1) & 1) for (int x = 0; x < W * 3; x++) C[y * W * 3 + x] *= 1 - a; }
// ---------------------------------------------------------------- set in type, these are the classics
// the doughnut: turned by R, striped along both ways round
void demo_donut(const float *R, float cx, float cy, float size, float fat, const float *pal, int n, float ph, float seg, float ring, float gain, float amb) {
    V rx = {R[0], R[1], R[2]}, ry = {R[3], R[4], R[5]}, rz = {R[6], R[7], R[8]}, Ld = norm({-.45f, .62f, .64f}); float D = 4.2f;
    #define TOR(q) (sqrtf(((sqrtf((q).x * (q).x + (q).z * (q).z) - 1.f)) * ((sqrtf((q).x * (q).x + (q).z * (q).z) - 1.f)) + (q).y * (q).y) - fat)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float u = (x + .5f - cx * W) / (size * W), v = -(y + .5f - cy * H) / (size * W); if (u * u + v * v > 2.6f) continue; V o0 = {0, 0, D}, d0 = norm({u, v, -D}); V o = {dot(o0, rx), dot(o0, ry), dot(o0, rz)}, d = {dot(d0, rx), dot(d0, ry), dot(d0, rz)};
        float s = D - 1.9f; bool hit = false; for (int i = 0; i < 40; i++) { V q = o + d * s; float e = TOR(q); if (e < .004f) { hit = true; break; } s += e * .92f; if (s > D + 1.9f) break; } if (!hit) continue;
        V q = o + d * s; float r = sqrtf(q.x * q.x + q.z * q.z) + 1e-6f; V c0 = {q.x / r, 0, q.z / r}; V nn = norm(q - c0); V N_ = {rx.x * nn.x + ry.x * nn.y + rz.x * nn.z, rx.y * nn.x + ry.y * nn.y + rz.y * nn.z, rx.z * nn.x + ry.z * nn.y + rz.z * nn.z};
        float a = atan2f(q.z, q.x) / 6.2831853f, b = atan2f(nn.y, dot(nn, c0)) / 6.2831853f; float l = std::max(0.f, dot(N_, Ld)), h = powf(std::max(0.f, dot(N_, norm(Ld + V{0, 0, 1}))), 34), f = 1 - std::max(0.f, N_.z); float w = fract(a * seg + b * ring + ph); float k = ss(0, .10f, w) * ss(1.f, .90f, w) * (w < .5f ? 1.f : .30f) ; V c = pick(pal, n, (floorf(a * seg + b * ring + ph) + .01f) / n);
        put(y * W + x, c * ((amb + 1.05f * l) * k * gain) + V{1, 1, 1} * (h * .9f * gain) + c * (f * f * .55f * gain), l > .55f ? M_LIGHT : M_WALL); Z[y * W + x] = 1; }
    #undef TOR
}
// into the Mandelbrot set (or, with julia > 0, one of its relatives)
void demo_fractal(double x0, double y0, double span, float rot, int most, const float *pal, int n, float shift, float bands, float gain, float julia, float cr, float ci) {
    double c = cosf(rot), s = sinf(rot), k = span / W; for (int y = 0; y < H; y += 2) for (int x = 0; x < W; x += 2) {
        double u = (x + 1 - W * .5) * k, v = (y + 1 - H * .5) * k, a = x0 + u * c - v * s, b = y0 + u * s + v * c, zr = 0, zi = 0, pr = a, pi = b; if (julia > 0) { zr = a; zi = b; pr = cr; pi = ci; } int i = 0; double r2 = 0; for (; i < most; i++) { double t = zr * zr - zi * zi + pr; zi = 2 * zr * zi + pi; zr = t; r2 = zr * zr + zi * zi; if (r2 > 64) break; }
        V o = {0, 0, 0}; uint8_t m = M_SKY; if (i < most) { float e = i + 1 - log2f(.5f * log2f((float)r2)) ; float w = e * bands - shift; o = pick(pal, n, w) * (gain * (.35f + .65f * ss(.0f, .35f, fract(w * n)))); m = M_FX; }
        for (int j = 0; j < 2; j++) for (int q = 0; q < 2; q++) if (y + j < H && x + q < W) put((y + j) * W + x + q, o, m); }
}
// a tower of the town's own houses, wrung like a cloth. pulse: how bright the windows are
void demo_tower(float t, float cx, float half, float twist, float wob, float scroll, float sway, float pulse, float seed) {
    static const V wall[4] = {{.62f, .045f, .030f}, {.60f, .62f, .66f}, {.62f, .34f, .035f}, {.035f, .10f, .22f}}; float pw = 1.5f;
    for (int y = 0; y < H; y++) { float v = (y + .5f) / H, a = t + twist * sinf(v * 2.4f + t * .5f) + (v - .5f) * wob, X = cx * W + sway * W * sinf(v * 3.1f + t * .8f); float e[5]; for (int i = 0; i < 5; i++) e[i] = X + half * W * 1.414f * sinf(a + i * 1.5707963f);
        float st = v * 9.f + scroll, fl = floorf(st), fy = st - fl; int block = (int)floorf(fl / 4); bool eave = fl - block * 4 < .5f && fy < .30f;
        for (int i = 0; i < 4; i++) { float x0 = e[i], x1 = e[i + 1]; if (x1 <= x0) continue; float sh = (x1 - x0) / (half * W * 2), lit = .10f + .95f * sh * sh; V base = wall[(int)(h1(block, (int)seed, 3) * 4 + i * (block & 1 ? 1 : 0)) & 3];
            for (int x = std::max(0, (int)x0); x <= std::min(W - 1, (int)x1); x++) { float al = std::min(sat(x + 1 - x0), sat(x1 - x)), u = (x + .5f - x0) / (x1 - x0), gu = u * 4, cu = floorf(gu), fu = gu - cu; float px = pw * 4 / std::max(1.f, x1 - x0), py = pw * 9.f / H; float fr_ = cover(fu - .5f, .36f, px) * cover(fy - .55f, .38f, py), pn = cover(fu - .5f, .25f, px) * cover(fy - .55f, .28f, py), bar = std::max(cover(fu - .5f, .03f, px), cover(fy - .48f, .025f, py)); V c = base * (lit * (.80f + .20f * cover(fract(st * 7) - .5f, .36f, py * 7)) * 1.6f); uint8_t m = M_WALL;
                if (eave) { c = V{.09f, .34f, .035f} * (lit * 1.5f); m = M_GRASS; } else { c = mix(c, V{.85f, .85f, .82f} * lit, fr_ * .9f); float r = h1((int)fl * 5 + (int)cu + i * 31, (int)seed, 7); V g = r < .72f ? V{1.f, .66f, .26f} : hue(r * 9.f); float on = r > .28f ? 1.f : .06f; c = mix(c, g * (on * pulse * (.45f + .55f * sh)), pn * (1 - .8f * bar)); if (pn > .5f && on > .5f) m = M_LIGHT; }
                float ed = std::min(u, 1 - u) * (x1 - x0) < 2.f ? 1.35f : 1.f; lay(y * W + x, c * ed, al, m); } } }
}
// rain of signs: every sign is a little pattern of its own, so that every letter is a different one
void demo_rain(float t, const float *col, float gain, float speed, int cw, int ch, float dens) {
    int nx = W / cw, ny = H / ch, sx = std::max(1, cw / 3), sy = std::max(1, ch / 5); for (int i = 0; i < nx; i++) { for (int k = 0; k < 3; k++) { float r = h1(i, k, 1); if (r > dens) continue; float v = speed * (.55f + .9f * h1(i, k, 2)), len_ = 12 + 26 * h1(i, k, 3), p = fmodf(t * v + h1(i, k, 4) * 400, ny + len_ + 14); int head = (int)p;
        for (int j = std::max(0, head - (int)len_); j <= std::min(ny - 1, head); j++) { float a = (float)(head - j) / len_, e = powf(1 - a, 1.7f) * gain; int s = (int)(h1(i, j, 9) * 997) + (h1(i, j, 10) < .25f ? (int)(t * 7) : 0); V c = V{col[0], col[1], col[2]} * e; if (j == head) c = V{.8f, 1.1f, 1.f} * (gain * 1.5f);
            for (int y = 0; y < ch; y++) for (int x = 0; x < cw; x++) { int bx = x / sx, by = y / sy; if (bx > 2 || by > 4) continue; bool on = by == 0 || by == 4 ? h1(s, by * 3 + bx, 5) < .45f : h1(s, by * 3 + bx, 5) < .62f; float *o = &C[((j * ch + y) * W + i * cw + x) * 3]; if (on) { o[0] += c.x; o[1] += c.y; o[2] += c.z; MAT[(j * ch + y) * W + i * cw + x] = M_FX; } } } } }
}
// a cube with a picture on every side
void demo_box(const float *tex, int tw, int th, const float *R, float cx, float cy, float size, float gain, const float *edge, float ew) {
    V rx = {R[0], R[1], R[2]}, ry = {R[3], R[4], R[5]}, rz = {R[6], R[7], R[8]}, Ld = norm({-.35f, .55f, .76f}); float D = 4.6f; int side = std::min(tw, th), ox = (tw - side) / 2, oy = (th - side) / 2;
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float u = (x + .5f - cx * W) / (size * W), v = -(y + .5f - cy * H) / (size * W); if (u * u + v * v > 4.6f) continue; V o0 = {0, 0, D}, d0 = norm({u, v, -D}); V o = {dot(o0, rx), dot(o0, ry), dot(o0, rz)}, d = {dot(d0, rx), dot(d0, ry), dot(d0, rz)}; float t0 = -1e9f, t1 = 1e9f; int ax = 0; const float *O = &o.x, *Q = &d.x; for (int k = 0; k < 3; k++) { float iv = 1 / (fabsf(Q[k]) < 1e-6f ? 1e-6f : Q[k]), a = (-1 - O[k]) * iv, b = (1 - O[k]) * iv; if (a > b) std::swap(a, b); if (a > t0) { t0 = a; ax = k; } t1 = std::min(t1, b); } if (t0 > t1) continue;
        V p = o + d * t0; const float *P = &p.x; float a = P[(ax + 1) % 3], b = P[(ax + 2) % 3], sg = P[ax] > 0 ? 1.f : -1.f; if (ax == 0) { float w = a; a = b; b = w; } if (ax == 1) { float w = a; a = b; b = w; } V nl = {0, 0, 0}; (&nl.x)[ax] = sg; V N_ = {rx.x * nl.x + ry.x * nl.y + rz.x * nl.z, rx.y * nl.x + ry.y * nl.y + rz.y * nl.z, rx.z * nl.x + ry.z * nl.y + rz.z * nl.z}; float l = .50f + .65f * std::max(0.f, dot(N_, Ld));
        float U = clamp((a * sg * .5f + .5f) * side, 0, side - 1.001f), Vv = clamp((.5f - b * .5f) * side, 0, side - 1.001f); int i = (int)U, j = (int)Vv; U -= i; Vv -= j; const float *q = tex + ((size_t)(j + oy) * tw + i + ox) * 3, *r = q + (j + 1 < side ? tw * 3 : 0); int s3 = i + 1 < side ? 3 : 0; V c; for (int k = 0; k < 3; k++) (&c.x)[k] = ((q[k] * (1 - U) + q[k + s3] * U) * (1 - Vv) + (r[k] * (1 - U) + r[k + s3] * U) * Vv) * gain * l; float m = std::max(fabsf(a), fabsf(b)); float e = ss(1 - ew, 1 - ew * .5f, m); c = mix(c, V{edge[0], edge[1], edge[2]} * (.6f + .6f * l), e); put(y * W + x, c, e > .5f ? M_LIGHT : M_FX); Z[y * W + x] = 1; }
}
// everything that is there already, darker
void demo_dim(float k) { for (size_t i = 0; i < (size_t)N * 3; i++) C[i] *= k; }
}
