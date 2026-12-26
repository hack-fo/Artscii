"""The coast at Gásadalur, where the stream falls over the edge into the sea; the rock stands a little higher and steeper here than on the map."""
import math

import numpy as np
from numba import njit

from . import drone as D
from . import wild as W
from .ctrip_fx import _fr, _h, _ray, _sat, _ss
from .kernels import JIT_OPTS
from .tunnel import _tex

F, L = D.F, D.lib
X0, X1, Z0, Z1, CELL = -36100., -34700., -10950., -9450., 2.
LIPX, LIPZ = -35402., -10176.                                  # where the water goes over the edge
KEEP = {}


def _max(a, n):
    """The highest within n cells, along both ways."""
    for ax in (0, 1):
        k = 1
        b = a.copy()
        while k <= n:
            b = np.maximum(b, np.maximum(np.roll(b, k, ax), np.roll(b, -k, ax)))
            k *= 2
        a = b
    return a


def _blur(a, n):
    k = np.hanning(2 * n + 3)[1:-1]
    k /= k.sum()
    for ax in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, n, "edge"), k, "valid"), ax, a)
    return a


def heights():
    """The coast, finer than the map, and what is wall there (0..1)."""
    if "h" in KEEP:
        return KEEP["h"], KEEP["wall"]
    p = F.PLACES["vagar"]
    h = F.L_("vagar_h")
    X, Z = X0 + (np.arange(int((X1 - X0) / CELL)) + .5) * CELL, Z0 + (np.arange(int((Z1 - Z0) / CELL)) + .5) * CELL
    u, v = (X - p["x0"]) / p["cell"] - .5, (Z - p["z0"]) / p["cell"] - .5
    i, j = u.astype(int), v.astype(int)
    a, b = (u - i)[None], (v - j)[:, None]
    g = lambda dj, di: h[np.ix_(j + dj, i + di)]
    base = ((g(0, 0) * (1 - a) + g(0, 1) * a) * (1 - b) + (g(1, 0) * (1 - a) + g(1, 1) * a) * b).astype(np.float32)
    top = _blur(_max(np.minimum(base, 150.), 20), 14)          # how high the land stands just behind the edge
    q = np.clip(base / np.maximum(top, 8.), 0, 1.2)
    s = np.clip((q - .20) / .17, 0, 1)
    s = s * s * (3 - 2 * s)
    x, z = np.meshgrid(X, Z)
    rough = (W.soft(x * .055, z * .055, 3) - .5) * 14 + (W.soft(x * .16, z * .16, 4) - .5) * 7
    beds = np.sin(top * .0 + base * .42) * 1.6
    wall = np.clip((s - .02) / .1, 0, 1) * np.clip((.98 - s) / .1, 0, 1)
    new = np.where(base > 1.5, np.maximum(base, top * 1.32 * s + (rough + beds) * np.clip(s * 4, 0, 1) * np.clip((1.05 - s) * 3, .15, 1)), base)
    rim = np.minimum(np.minimum(x - X0, X1 - x), np.minimum(z - Z0, Z1 - z))
    w = np.clip(rim / 140., 0, 1)
    w = w * w * (3 - 2 * w)
    w = w * np.clip((190. - base) / 40., 0, 1)                 # the mountains stay as they are
    new = base + (np.maximum(new, base) - base) * w
    new[w <= 0] -= 3.
    # a bed for the stream, and a notch in the edge
    d = np.abs(x - LIPX - 10 * np.sin((z - LIPZ) * .02))
    new -= np.where(z < LIPZ + 14, 4.5 * np.exp(-(d / 7.) ** 2) * (new > 60), 0)
    gx, gz = np.gradient(new, CELL)[1], np.gradient(new, CELL)[0]
    steep = np.clip((np.hypot(gx, gz) - 1.1) / .8, 0, 1) * (new > 2)
    KEEP["h"], KEEP["wall"] = new.astype(np.float32), _blur(steep, 1).astype(np.float32)
    return KEEP["h"], KEEP["wall"]


def lip():
    """How high the edge is where the water goes over."""
    h, _ = heights()
    j, i = int((LIPZ - Z0) / CELL), int((LIPX - X0) / CELL)
    return float(h[j - 6:j + 4, i - 2:i + 3].max())


def isles():
    """Vágar with the teeth of Tindhólmur, the gate, and the coast of Gásadalur."""
    W.teeth()
    h, _ = heights()
    L.add_layer(F.hold(h, np.float32), None, h.shape[0], h.shape[1], X0, Z0, CELL, 0)


W.OWN["isles_"] = isles


@njit(**JIT_OPTS)
def k_pour(a, m, z, cam, wall, x0, z0, c, t, power, head, tail, wide, long, speed, near):
    """Every wall of the coast pours: letters of light run down the rock. power: how strong; near: only within so many metres of the lens."""
    H, W_ = m.shape
    n1, n0 = wall.shape
    for y in range(H):
        for x in range(W_):
            d = z[y, x]
            if d > near or d < .5:
                continue
            dx, dy, dz = _ray(x, y, cam)
            X, Y, Z = cam[0] + dx * d, cam[1] + dy * d, cam[2] + dz * d
            i, j = int((X - x0) / c), int((Z - z0) / c)
            if i < 0 or j < 0 or i >= n0 or j >= n1 or Y < 1.:
                continue
            w = wall[j, i]
            if w < .05:
                continue
            s = (X * .8 - Z * .6 + 1.2 * math.sin(Y * .07)) / wide
            k = math.floor(s)
            e = abs(_fr(s) - .5) * 2
            h1, h2 = _h(k, 1., 3.), _h(k, 2., 5.)
            f = _fr((Y + t * speed * (.7 + .6 * h1)) / long + h2)       # 0 at the head, 1 at the end of its tail
            g = _ss(1., .35, e) * w * power * _ss(near, near * .6, d)
            b = math.exp(-f * 4.) * g
            q = _ss(.09, .0, f) * g
            for ch in range(3):
                a[y, x, ch] += tail[ch] * b + head[ch] * q
            if b + q > .25:
                m[y, x] = 11


@njit(**JIT_OPTS)
def k_falls(a, m, z, cam, tex, x0, zf, top, foot, w0, w1, t, power, col, core, mist, stop):
    """The waterfall itself: a curtain of light in front of the rock. stop: 0 it falls, 1 it hangs still (t does the rest)."""
    H, W_ = m.shape
    for y in range(H):
        for x in range(W_):
            dx, dy, dz = _ray(x, y, cam)
            if abs(dz) < 1e-5:
                continue
            q = 0.
            d = (zf - cam[2]) / dz
            if d > .5:
                Y = cam[1] + dy * d
                if foot - 2. < Y < top:
                    u = (top - Y) / (top - foot)                  # 0 at the edge, 1 in the sea
                    d2 = (zf + 16. * math.sqrt(max(u, 0.)) - cam[2]) / dz        # it is thrown outwards
                    X = cam[0] + dx * d2
                    w = w0 + (w1 - w0) * u
                    e = (X - x0) / w
                    if abs(e) < 1.3 and d2 < z[y, x] + 14.:
                        n = .55 * _tex(tex, X * .045, Y * .0065 + t * .55) + .45 * _tex(tex, X * .11 + .3, Y * .014 + t * 1.1)
                        n = _ss(.22, .62, n)
                        q = _ss(1.25, .45, abs(e)) * (.25 + 1.3 * n) * power
                        g = _ss(.6, 0., abs(e)) * n
                        for ch in range(3):
                            a[y, x, ch] += q * (col[ch] + core[ch] * g)
                        if q > .3:
                            m[y, x] = 11
            # the mist where it meets the sea
            if mist > 0:
                px, py, pz = x0 - cam[0], foot + 5. - cam[1], zf + 18. - cam[2]
                l = px * dx + py * dy + pz * dz
                if 0 < l < z[y, x] + 25.:
                    r2 = (px - dx * l) ** 2 + ((py - dy * l) * 1.7) ** 2 + (pz - dz * l) ** 2
                    g = math.exp(-r2 / (w1 * w1 * 5.)) * mist * (.6 + .8 * _tex(tex, dx * 3. + t * .05, dy * 3. - t * .10))
                    for ch in range(3):
                        a[y, x, ch] += g * col[ch]


@njit(**JIT_OPTS)
def k_far(a, z, d0, d1, f):
    """What is far away stands back: the lines there lie so close that they would run into one another."""
    H, W_ = z.shape
    for y in range(H):
        for x in range(W_):
            d = z[y, x]
            if d0 < d < 60000.:
                g = 1 - (1 - f) * _ss(d0, d1, d)
                for ch in range(3):
                    a[y, x, ch] *= g


@njit(**JIT_OPTS)
def k_sea(a, m, z, cam, t, power, col, far, run, ux, uz, col2):
    """The crests of the waves as lines of light. run: how much of the sea is drawn out into long lines along the way we fly (ux, uz)."""
    H, W_ = m.shape
    for y in range(H):
        for x in range(W_):
            d = z[y, x]
            if m[y, x] != 4 or d > max(far, 1300. * run):
                continue
            dx, dy, dz = _ray(x, y, cam)
            X, Z = cam[0] + dx * d, cam[2] + dz * d
            foot = d / cam[12] / max(.02, abs(dy))
            g = 0.
            if d < far:
                for k in range(2):
                    l = 58. if k == 0 else 23.
                    f = (X * (.42 if k == 0 else -.26) + Z * (.91 if k == 0 else .97)) / l + .30 * math.sin(X * .031 + t * .7) + .24 * math.sin(X * .067 - Z * .021 - t * .9) - t * (.42 if k == 0 else .7)
                    e = abs(_fr(f) - .5) * l
                    w = (1.5 if k == 0 else .7) + .55 * foot
                    n = _ss(-.35, .75, math.sin(X * .037 - t * .5 + math.floor(f) * 2.4) + .6 * math.sin(X * .013 + Z * .019 + t * .3))
                    g += (1. if k == 0 else .45) * n * math.exp(-(e / w) ** 2) * min(1., (2.2 if k == 0 else 1.1) / w)
                g *= _ss(far, far * .25, d) * _ss(3., 14., d) * power * (1 - .8 * run)
            r = 0.
            if run > 0:
                p, q = Z * ux - X * uz, X * ux + Z * uz
                p += 2.4 * math.sin(q * .009 + t * .8) + 1.1 * math.sin(q * .023 - t * 1.1)
                i = math.floor(p / 7.5)
                e = abs(_fr(p / 7.5) - .5) * 7.5
                h = _h(i, 5., 2.)
                w = .16 + .55 * d / cam[12]
                s = _fr(q / (150. + 160. * h) + h * 7.)
                r = math.exp(-(e / w) ** 2) * min(1., .34 / w) * (.22 + 1.5 * _ss(0., .10, s) * _ss(.50, .30, s)) * run * power * _ss(1300., 200., d)
                odd = 1. if int(i) % 3 == 0 else 0.
                for ch in range(3):
                    a[y, x, ch] += (col2[ch] * (1 - odd) + col[ch] * odd) * r
            for ch in range(3):
                a[y, x, ch] += col[ch] * g
            if g + r > .3:
                m[y, x] = 12


@njit(inline="always", fastmath=True)
def _vn(u, n, seed):
    """Smooth noise round a circle: u in turns, n cells."""
    x = _fr(u) * n
    i = int(x)
    f = x - i
    f = f * f * (3 - 2 * f)
    return _h(i % n, seed, 3.) * (1 - f) + _h((i + 1) % n, seed, 3.) * f


@njit(**JIT_OPTS)
def k_break(a, m, cx, cy, hole, t, power, col, white, drops, seed):
    """The lens breaks through the surface: the water tears open from the middle, with a crown of foam at its edge. hole: how wide it is open (1: about the width of the picture)."""
    H, W = m.shape
    for y in range(H):
        for x in range(W):
            dx, dy = (x + .5 - cx) / W, (y + .5 - cy) / W
            r = math.sqrt(dx * dx + dy * dy) + 1e-4
            an = math.atan2(dy, dx) / (2 * math.pi) + .5
            R = hole * (.74 + .30 * _vn(an, 9, seed) + .26 * _vn(an, 34, seed + 1.) + .16 * _vn(an, 90, seed + 2.))
            e = r - R
            w = _ss(-.008, .022, e)
            if w > 0:                                           # still under water: it streams away from us
                g = 0.
                for k in range(3):
                    n = 90 + 50 * k
                    i = math.floor(an * n)
                    u = abs(_fr(an * n) - .5) * 2
                    h, h2 = _h(i, k + 3., 3.), _h(i, k + 3., 7.)
                    f = _fr(math.log(r) * .55 - t * (2.2 + 1.8 * h) + h2)
                    if h2 > .35:
                        g += _ss(.9, .2, u) * _ss(.0, .25, f) * _ss(.75, .3, f) * _sat(r * 3.2)
                for c in range(3):
                    a[y, x, c] = a[y, x, c] * (1 - w) + w * power * (col[c] * (g * 1.1 + .16 + .4 * math.exp(-r * 3.)))
                if w > .5:
                    m[y, x] = 11 if g > .3 else 4
            wide = .016 + .055 * hole
            f = math.exp(-(e / wide) ** 2) if e > 0 else math.exp(-(e / (wide * 2.2)) ** 2) * (.35 + .65 * _vn(an, 140, seed + 5.))
            f *= power * _ss(1.5, .9, hole)
            if drops > 0 and w < 1:                              # what flies on through the air
                for k in range(3):
                    n = 60 + 44 * k
                    i = math.floor(an * n)
                    u = abs(_fr(an * n) - .5) * 2
                    h, h2 = _h(i, k + 21., 3.), _h(i, k + 21., 7.)
                    q = _fr(math.log(r) * .8 - t * (1.5 + 1.6 * h) + h2)
                    if h2 > .52:
                        f += (1 - w) * drops * _ss(.8, .25, u) * _ss(.0, .06, q) * _ss(.26, .10, q) * _sat(r * 2.6 - .18)
            if f > .004:
                for c in range(3):
                    a[y, x, c] += white[c] * f
                if f > .3:
                    m[y, x] = 11


@njit(**JIT_OPTS)
def k_mirror(a, m, z, src, cam, t, power, ripple):
    """The sea mirrors what stands in the picture: walls, falling water, the lights in the sky. src: the picture as it was."""
    H, W_ = m.shape
    k, g0 = cam[13], cam[12] * (1 + cam[13])
    for y in range(H):
        for x in range(W_):
            if m[y, x] != 4:
                continue
            d = z[y, x]
            dx, dy, dz = _ray(x, y, cam)
            if dy > -2e-4 or d > 90000.:
                continue
            X, Z = cam[0] + dx * d, cam[2] + dz * d
            foot = d / cam[12] / max(.004, -dy)
            s = ripple / (1 + (foot / 5.) ** 2)
            b = ripple * .55 / (1 + (foot / 26.) ** 2)
            nx = s * (math.sin(X * .31 + Z * .17 + t * 2.3) + .7 * math.sin(X * -.47 + Z * .39 - t * 3.1)) + b * math.sin(X * .043 + Z * .071 + t * 1.2)
            nz = s * (math.sin(X * .23 - Z * .37 + t * 2.7) + .7 * math.sin(X * .59 + Z * .29 + t * 3.7)) + b * math.sin(X * -.061 + Z * .052 - t * 1.5)
            q = 2 * (dx * nx + dy + dz * nz)
            rx, ry, rz = dx - q * nx, dy - q, dz - q * nz
            if ry < .002:
                ry = .002
            l = 1 / math.sqrt(rx * rx + ry * ry + rz * rz)
            rx, ry, rz = rx * l, ry * l, rz * l
            st, ps, pd, u, v, got = max(1., d * .03), 0., -1., 0., 0., 0.
            for i in range(24):
                px, py, pz = X + rx * st - cam[0], ry * st - cam[1], Z + rz * st - cam[2]
                far = math.sqrt(px * px + py * py + pz * pz)
                den = k * far + px * cam[9] + py * cam[10] + pz * cam[11]
                if den < .03 * far:
                    break
                f = g0 / den
                u, v = cam[14] + (px * cam[3] + py * cam[4] + pz * cam[5]) * f, cam[15] - (px * cam[6] + py * cam[7] + pz * cam[8]) * f
                if u < 0 or v < 0 or u >= W_ or v >= H:
                    break
                e = far - z[int(v), int(u)]
                if e > 0 and m[int(v), int(u)] != 4:
                    sm = ps + (st - ps) * (-pd) / (e - pd) if i > 0 else st
                    px, py, pz = X + rx * sm - cam[0], ry * sm - cam[1], Z + rz * sm - cam[2]
                    far = math.sqrt(px * px + py * py + pz * pz)
                    den = k * far + px * cam[9] + py * cam[10] + pz * cam[11]
                    f = g0 / max(den, .03 * far)
                    u, v = cam[14] + (px * cam[3] + py * cam[4] + pz * cam[5]) * f, cam[15] - (px * cam[6] + py * cam[7] + pz * cam[8]) * f
                    got = 1.
                    break
                pd, ps = min(e, -1e-3), st
                st *= 1.55
            if got == 0:                                         # only sky up there
                den = k + rx * cam[9] + ry * cam[10] + rz * cam[11]
                if den < .05:
                    continue
                f = g0 / den
                u, v = cam[14] + (rx * cam[3] + ry * cam[4] + rz * cam[5]) * f, cam[15] - (rx * cam[6] + ry * cam[7] + rz * cam[8]) * f
                got = _ss(-60., 10., u) * _ss(W_ + 60., W_ - 10., u) * _ss(-260., 0., v)
            i, j = min(W_ - 1, max(0, int(u))), min(H - 1, max(0, int(v)))
            if m[j, i] == 4 and z[j, i] < 90000.:
                continue
            g = power * got * (.16 + .84 * (1 - min(1., -dy)) ** 3)
            for c in range(3):
                a[y, x, c] += min(1.6, src[j, i, c]) * g
