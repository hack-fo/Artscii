// From light to letters.
#pragma once
#include "scene.h"
struct Type { int cw, ch, sx, sy, gx, gy, ng, nr; const float *atlas; std::vector<float> cov, nrm, mean; std::vector<int> ramp; std::vector<float> seen; std::vector<int> glyph; std::vector<float> ink, paper, lum, b1, b2, tmp, pic, mul; bool fresh = true; } T;
static void type_setup(int cw, int ch, int sx, int sy, const float *atlas, int ng, const int *ramps, int levels) {
    T.cw = cw; T.ch = ch; T.sx = sx; T.sy = sy; T.gx = 1080 / cw; T.gy = 1920 / ch; T.ng = ng; T.nr = levels; T.atlas = atlas; int S = sx * sy; T.cov.assign((size_t)ng * S, 0); T.nrm.assign((size_t)ng * S, 0); T.mean.assign(ng, 0); T.ramp.assign(ramps, ramps + NMAT * levels * 3);
    for (int g = 0; g < ng; g++) {
        for (int y = 0; y < ch; y++) for (int x = 0; x < cw; x++) { int o = (y * sy / ch) * sx + x * sx / cw; T.cov[(size_t)g * S + o] += atlas[((size_t)g * ch + y) * cw + x] * (float)(sx * sy) / (cw * ch); }
        float m = 0, v = 0; for (int i = 0; i < S; i++) m += T.cov[(size_t)g * S + i]; m /= S; for (int i = 0; i < S; i++) { float d = T.cov[(size_t)g * S + i] - m; v += d * d; } T.mean[g] = m; v = v > 1e-6f ? 1 / sqrtf(v) : 0; for (int i = 0; i < S; i++) T.nrm[(size_t)g * S + i] = (T.cov[(size_t)g * S + i] - m) * v;
    }
    int n = T.gx * T.gy; T.glyph.assign(n, 0); T.seen.assign(n * 2, 0); for (auto *v : {&T.ink, &T.paper, &T.lum, &T.b1, &T.b2, &T.tmp}) v->assign(n * 3 + 8, 0); T.pic.assign((size_t)T.gx * sx * T.gy * sy * 3 + 64, 0); T.mul.assign(n * 3 + 8, 0); T.fresh = true;
}
static inline float tone(float x) { x = std::max(0.f, x); return x * (2.51f * x + .03f) / (x * (2.43f * x + .59f) + .14f); }
struct Style { float expo, satur, hue, shape, paper, lift, calm, gamma, pal, bloom, punch, fine; };
static float GAM[4097]; static float gamlast = 0;
static const float GAIN[NMAT] = {1.75f, 1.9f, 1.9f, 1.8f, 1.8f, 1.8f, 1.8f, 1.6f, 1.8f, 1.8f, 1.7f, 1.7f, 2.1f};
static const float PAPER[NMAT] = {2.00f, 1.25f, 1.25f, 1.40f, 1.70f, 1.45f, 1.35f, 1.55f, 1.35f, 1.35f, 1.75f, 2.20f, 1.30f};      // sky grass rock road water wall roof light metal folk aurora fx wire
// S: samples across a character are W / gx
static void typeset(const Style &s) {
    if (gamlast != s.gamma) { for (int i = 0; i <= 4096; i++) GAM[i] = powf(i / 4096.f, 1 / s.gamma); gamlast = s.gamma; }
    int sx = T.sx, sy = T.sy, S = sx * sy; float ch = cosf(s.hue * 6.2831853f), sh = sinf(s.hue * 6.2831853f), k = (1 - ch) / 3, q = sh * .57735f, m0 = ch + k, m1 = k - q, m2 = k + q; std::vector<float> P(S * 3), Lm(S); auto enc = [&](float x) { x = tone(x) * 4096; return GAM[x >= 4096 ? 4096 : (int)x]; };
    for (int gy = 0; gy < T.gy; gy++) for (int gx = 0; gx < T.gx; gx++) {
        int o = gy * T.gx + gx, vote[NMAT] = {0}; float lo = 9, hi = 0, tot = 0, mr = 0, mg = 0, mb = 0, hr = 0, hg = 0, hb = 0;
        for (int y = 0; y < sy; y++) for (int x = 0; x < sx; x++) {
            int i = (gy * sy + y) * W + gx * sx + x, j = y * sx + x; float r = C[i * 3] * s.expo, g = C[i * 3 + 1] * s.expo, b = C[i * 3 + 2] * s.expo; hr += r; hg += g; hb += b;
            if (s.hue != 0) { float a = m0 * r + m1 * g + m2 * b, c = m2 * r + m0 * g + m1 * b, d = m1 * r + m2 * g + m0 * b; r = a; g = c; b = d; }
            if (s.satur != 1) { float a = r * .3f + g * .59f + b * .11f; r = a + (r - a) * s.satur; g = a + (g - a) * s.satur; b = a + (b - a) * s.satur; }
            float big = std::max(r, std::max(g, b)); if (big > 1.2f) { float w = std::min(.75f, (big - 1.2f) * .10f); r += (big - r) * w; g += (big - g) * w; b += (big - b) * w; }      // very bright turns white
            r = enc(r); g = enc(g); b = enc(b); P[j * 3] = r; P[j * 3 + 1] = g; P[j * 3 + 2] = b; { float *q_ = &T.pic[(size_t)i * 3]; q_[0] = r; q_[1] = g; q_[2] = b; } float l = r * .30f + g * .55f + b * .15f; l = .8f * l + .2f * std::max(r, std::max(g, b)); Lm[j] = l; lo = std::min(lo, l); hi = std::max(hi, l); tot += l; mr += r; mg += g; mb += b; vote[MAT[i]]++;
        }
        tot /= S; mr /= S; mg /= S; mb /= S; int mat = 0, best = -1; for (int i = 0; i < NMAT; i++) { int v = vote[i] * (i == M_LIGHT || i == M_FX || i == M_FOLK ? 3 : i == M_SKY ? 1 : 2); if (v > best) { best = v; mat = i; } }
        float var = 0; for (int j = 0; j < S; j++) { Lm[j] -= tot; var += Lm[j] * Lm[j]; } float sd = sqrtf(var / S), con = ss(.030f, .10f, sd) * s.shape; int g = 0, was = T.glyph[o]; float dens = tot; dens = sat(dens * 1.10f + .02f);
        const int *ramp = &T.ramp[mat * T.nr * 3]; int alt = hu(gx * 7919 + gy * 104729) % 3; float pt = T.seen[o * 2]; if (!T.fresh && fabsf(dens - pt) < .035f * s.calm) dens = pt; T.seen[o * 2] = dens; int want = ramp[(int)clamp(dens * T.nr, 0, T.nr - 1) * 3 + alt]; float dw = T.mean[want];
        if (hi < .035f || mat == M_SKY) g = 0; else if (con < .02f) g = want; else {
            float iv = 1 / sqrtf(var + 1e-9f), top = -9; float target = mixf(dw, sat((tot - lo) / (hi - lo + .02f)) * .62f, con);
            for (int c = 0; c < T.ng; c++) { const float *a = &T.nrm[(size_t)c * S]; float r = 0; for (int j = 0; j < S; j++) r += a[j] * Lm[j]; r *= iv; float v = con * r - 1.1f * fabsf(T.mean[c] - target) - (1 - con) * (c == want ? 0.f : .55f); if (c == was && !T.fresh) v += .10f * s.calm; if (v > top) { top = v; g = c; } }
        }
        {   // the letter only shifts light within its cell: what the strokes gain, the paper gives up
            float cov = T.mean[g], pp = std::min(1.f, s.paper * PAPER[mat]), top = GAIN[mat] * s.punch; top = std::min(top, std::max(1.05f, 1.22f / (tot + .30f * (hi - tot) + .001f))); float gn = cov > .004f ? std::min(top, (1 - pp * (1 - cov)) / cov) : 1.f, pa = cov < .98f ? (1 - gn * cov) / (1 - cov) : 1.f; T.mul[o * 3] = pa; T.mul[o * 3 + 1] = gn - pa; T.mul[o * 3 + 2] = s.lift * sat(.25f + tot * 3); if (g == 0) { T.mul[o * 3] = 1; T.mul[o * 3 + 1] = 0; }
        }
        // colours: the best paper and ink for the letter that was chosen
        const float *a = &T.cov[(size_t)g * S]; float am = T.mean[g], aa = 0, rr = 0, rg = 0, rb = 0; for (int j = 0; j < S; j++) { float d = a[j] - am; aa += d * d; rr += d * P[j * 3]; rg += d * P[j * 3 + 1]; rb += d * P[j * 3 + 2]; }
        float reg = .06f * S * .1f, kr = rr / (aa + reg), kg = rg / (aa + reg), kb = rb / (aa + reg); float pr = std::max(0.f, mr - am * kr), pg = std::max(0.f, mg - am * kg), pb = std::max(0.f, mb - am * kb); float pq = std::min(.88f, s.paper * PAPER[mat]), pk = mixf(pq, std::max(pq, .62f), con); pr = std::min(pr, mr) * pk; pg = std::min(pg, mg) * pk; pb = std::min(pb, mb) * pk;
        float den = std::max(am, .16f); float ir = (mr - pr) / den, ig = (mg - pg) / den, ib = (mb - pb) / den; float big = std::max(ir, std::max(ig, ib)), cap = 1.06f; if (big > cap) { float over = big - cap, w = cap / big; ir *= w; ig *= w; ib *= w; float m = std::min(1.f, over * .5f); pr += (mr - pr) * m * .55f; pg += (mg - pg) * m * .55f; pb += (mb - pb) * m * .55f; }
        if (g == 0) { pr = mr; pg = mg; pb = mb; ir = ig = ib = 0; } else { float li = s.lift * sat(tot * 4); ir += li; ig += li; ib += li; }
        if (s.pal > 0) { auto z = [&](float v) { return mixf(v, floorf(v * 15.f + .5f) / 15.f, s.pal); }; ir = z(ir); ig = z(ig); ib = z(ib); pr = z(pr); pg = z(pg); pb = z(pb); }
        T.glyph[o] = g; float *I = &T.ink[o * 3], *Q = &T.paper[o * 3], *l = &T.lum[o * 3]; I[0] = ir - pr; I[1] = ig - pg; I[2] = ib - pb; Q[0] = pr; Q[1] = pg; Q[2] = pb; float w = 1.f / S; hr *= w; hg *= w; hb *= w; float hot = std::max(hr, std::max(hg, hb)), f = hot > .35f ? (hot - .35f) / hot : 0; f = std::min(f, 3.f / (hot + 1e-6f)); l[0] = hr * f; l[1] = hg * f; l[2] = hb * f;
    }
    T.fresh = false;
}
static void smear(const std::vector<float> &src, std::vector<float> &dst, float sgx, float sgy) {
    int nx = T.gx, ny = T.gy; auto pass = [&](const float *s, float *d, int n, int m, int st, int sm, float sg) { int r = std::min(24, (int)(sg * 2.6f) + 1); float w[25], t = 0; for (int i = 0; i <= r; i++) { w[i] = expf(-.5f * i * i / (sg * sg)); t += w[i] * (i ? 2 : 1); } for (int i = 0; i <= r; i++) w[i] /= t; for (int j = 0; j < m; j++) for (int i = 0; i < n; i++) for (int c = 0; c < 3; c++) { float v = 0; for (int e = -r; e <= r; e++) { int a = i + e; if (a < 0 || a >= n) continue; v += w[abs(e)] * s[(size_t)(j * sm + a * st) * 3 + c]; } d[(size_t)(j * sm + i * st) * 3 + c] = v; } };
    pass(src.data(), T.tmp.data(), nx, ny, 1, nx, sgx); pass(T.tmp.data(), dst.data(), ny, nx, nx, 1, sgy);
}
static void press(uint8_t *out, float bloom) {
    float asp = (float)T.cw / T.ch; smear(T.lum, T.b1, 1.5f, 1.5f * asp); smear(T.lum, T.b2, 6.f * 8 / T.cw, 6.f * 8 / T.cw * asp); int cw = T.cw, ch = T.ch, nx = T.gx, ny = T.gy; std::vector<float> row(1080 * 3);
    for (int gy = 0; gy < ny; gy++) for (int y = 0; y < ch; y++) {
        float fy = (y + .5f) / ch - .5f + gy; int j = (int)floorf(fy); float v = fy - j; int j0 = clamp(j, 0, ny - 1), j1 = clamp(j + 1, 0, ny - 1); uint8_t *o = out + (size_t)(gy * ch + y) * 1080 * 3;
        for (int gx = 0; gx < nx; gx++) { int c = gy * nx + gx; const float *A = T.atlas + ((size_t)T.glyph[c] * ch + y) * cw, *I = &T.ink[c * 3], *Q = &T.paper[c * 3];
            for (int x = 0; x < cw; x++) { float fx = (x + .5f) / cw - .5f + gx; int i = (int)floorf(fx); float u = fx - i; int i0 = clamp(i, 0, nx - 1), i1 = clamp(i + 1, 0, nx - 1); float a = A[x];
                for (int p = 0; p < 3; p++) { auto g = [&](const std::vector<float> &B_) { return (B_[(j0 * nx + i0) * 3 + p] * (1 - u) + B_[(j0 * nx + i1) * 3 + p] * u) * (1 - v) + (B_[(j1 * nx + i0) * 3 + p] * (1 - u) + B_[(j1 * nx + i1) * 3 + p] * u) * v; }; float l = (g(T.b1) * .22f + g(T.b2) * .20f) * bloom; l = l / (1 + l) * .85f; float q = Q[p] + a * I[p]; q = q < 0 ? 0 : q > 1 ? 1 : q; q = q + l * (1 - q); *o++ = (uint8_t)(q * 255 + .5f); } } }
    }
}
// the picture itself, seen through its letters
static void press_fine(uint8_t *out, float bloom) {
    float asp = (float)T.cw / T.ch; smear(T.lum, T.b1, 1.5f * 8 / T.cw, 1.5f * 8 / T.cw * asp); smear(T.lum, T.b2, 6.f * 8 / T.cw, 6.f * 8 / T.cw * asp); int cw = T.cw, ch = T.ch, nx = T.gx, ny = T.gy, w = nx * T.sx, h = ny * T.sy; const float kx = (float)T.sx / cw, ky = (float)T.sy / ch;
    static std::vector<float> two, row, gl, g2; two.resize(w * 3 + 16); row.resize(1080 * 3 + 16); gl.resize(1080 * 3 + 16); g2.resize(nx * 3 + 8); static std::vector<int> x0; static std::vector<float> xf; static std::vector<int> c0; static std::vector<float> cf; if (x0.size() != 1080 || c0.empty() || c0[1079] != (int)std::min(nx - 1.f, std::max(0.f, (1079 + .5f) / cw - .5f))) { x0.resize(1080); xf.resize(1080); c0.resize(1080); cf.resize(1080); }
    for (int x = 0; x < 1080; x++) { float f = clamp((x + .5f) * kx - .5f, 0, w - 1.001f); x0[x] = (int)f; xf[x] = f - x0[x]; f = clamp((x + .5f) / cw - .5f, 0, nx - 1.001f); c0[x] = (int)f; cf[x] = f - c0[x]; }
    for (int y = 0; y < ny * ch; y++) {
        float f = clamp((y + .5f) * ky - .5f, 0, h - 1.001f); int j = (int)f; f -= j; const float *a = &T.pic[(size_t)j * w * 3], *b = a + w * 3; for (int i = 0; i < w * 3; i++) two[i] = a[i] + (b[i] - a[i]) * f;
        for (int x = 0; x < 1080; x++) { const float *q = &two[x0[x] * 3]; float u = xf[x]; row[x * 3] = q[0] + (q[3] - q[0]) * u; row[x * 3 + 1] = q[1] + (q[4] - q[1]) * u; row[x * 3 + 2] = q[2] + (q[5] - q[2]) * u; }
        f = clamp((y + .5f) / ch - .5f, 0, ny - 1.001f); j = (int)f; f -= j; const float *p0 = &T.b1[(size_t)j * nx * 3], *p1 = &T.b2[(size_t)j * nx * 3]; for (int i = 0; i < nx * 3; i++) g2[i] = ((p0[i] + (p0[i + nx * 3] - p0[i]) * f) * .22f + (p1[i] + (p1[i + nx * 3] - p1[i]) * f) * .20f) * bloom;
        for (int x = 0; x < 1080; x++) { const float *q = &g2[c0[x] * 3]; float u = cf[x]; for (int c = 0; c < 3; c++) { float l = q[c] + (q[c + 3] - q[c]) * u; gl[x * 3 + c] = l / (1 + l) * .85f; } }
        int gy = y / ch, yy = y - gy * ch; uint8_t *o = out + (size_t)y * 1080 * 3;
        for (int gx = 0; gx < nx; gx++) { int c = gy * nx + gx; const float *A = T.atlas + ((size_t)T.glyph[c] * ch + yy) * cw; float pa = T.mul[c * 3], ga = T.mul[c * 3 + 1], li = T.mul[c * 3 + 2]; const float *R = &row[gx * cw * 3], *Q = &gl[gx * cw * 3]; for (int x = 0; x < cw; x++) for (int k = 0; k < 3; k++) { float q = R[x * 3 + k] * (pa + A[x] * ga) + li * A[x]; q = q > 1 ? 1 : q; q += Q[x * 3 + k] * (1 - q); *o++ = (uint8_t)(q * 255 + .5f); } }
    }
}
