"""Pixel work for say3: pieces of graffiti, neon tubes, shards, bolts and snow, painted on the finished picture (3 x 1920 x 1080, order G B R)."""
import math

import numpy as np
from numba import njit

J = dict(fastmath=True, cache=True, nogil=True)


@njit(**J)
def _put(v):
    return 255 if v > 255 else 0 if v < 0 else int(v)


@njit(**J)
def field(P, y0, H, W, dist, when, w0, w1, reach):
    """Distance to the centre lines of one letter (points P: x, y, length so far 0..1, 1 where a stroke starts), and when the hand gets there."""
    n = len(P)
    X0, X1 = max(0, int(P[:, 0].min() - reach)), min(W, int(P[:, 0].max() + reach))
    Y0, Y1 = max(0, int(P[:, 1].min() - y0 - reach)), min(H, int(P[:, 1].max() - y0 + reach))
    for y in range(Y0, Y1):
        for x in range(X0, X1):
            best, at = 1e9, 0.
            for i in range(1, n):
                if P[i, 3] > .5:
                    continue
                ax, ay = P[i - 1, 0], P[i - 1, 1]
                dx, dy = P[i, 0] - ax, P[i, 1] - ay
                u, v = x + .5 - ax, y + y0 + .5 - ay
                l2 = dx * dx + dy * dy
                t = min(1., max(0., (u * dx + v * dy) / l2)) if l2 > 1e-6 else 0.
                e = (u - dx * t) ** 2 + (v - dy * t) ** 2
                if e < best:
                    best, at = e, P[i - 1, 2] + (P[i, 2] - P[i - 1, 2]) * t
            best = math.sqrt(best)
            if best < dist[y, x]:
                dist[y, x], when[y, x] = best, w0 + (w1 - w0) * at


@njit(**J)
def blit(out, rgb, al, y0, cx, cy, z, zx, dx, dy, gain, white, shift, when, u, noise, thr, hot):
    """A finished piece (rgb with its alpha multiplied in) on the picture: scaled about cx, cy (zx: across), moved, rows torn aside, only as far as it is written (when <= u), worn away where noise < thr. hot: colour of what was just written or is just going."""
    C, h, w = rgb.shape
    H, W = out.shape[1:]
    Y0, Y1 = int(max(0., cy + dy + (y0 - cy) * z)), int(min(float(H), cy + dy + (y0 + h - cy) * z + 1))
    for Y in range(Y0, Y1):
        v = (Y + .5 - cy - dy) / z + cy - y0 - .5
        j = int(math.floor(v))
        if j < 0 or j >= h - 1:
            continue
        fy, s = v - j, shift[Y]
        for X in range(W):
            q = (X + .5 - cx - dx - s) / zx + cx - .5
            i = int(math.floor(q))
            if i < 0 or i >= w - 1:
                continue
            fx = q - i
            a = (al[j, i] * (1 - fx) + al[j, i + 1] * fx) * (1 - fy) + (al[j + 1, i] * (1 - fx) + al[j + 1, i + 1] * fx) * fy
            if a < .004:
                continue
            k, heat = 1., 0.
            if u < 1.5:
                t = u - when[j, i]
                if t <= 0:
                    continue
                k, heat = min(1., t * 40), math.exp(-t * 9)
            if thr > 0:
                t = noise[j, i] - thr
                if t <= 0:
                    continue
                heat = max(heat, math.exp(-t * 16))
            a *= k
            j1, i1 = j + 1 if fy > .5 else j, i + 1 if fx > .5 else i
            top = max(rgb[0, j1, i1], rgb[1, j1, i1], rgb[2, j1, i1]) / 255
            pale = white * min(1., top * top * 1.6)                # the dark outline stays dark in a flash
            for c in range(3):
                p = ((rgb[c, j, i] * (1 - fx) + rgb[c, j, i + 1] * fx) * (1 - fy) + (rgb[c, j + 1, i] * (1 - fx) + rgb[c, j + 1, i + 1] * fx) * fy) * k * gain
                if p < 255 * a:
                    p += (255 * a - p) * pale
                out[c, Y, X] = _put(out[c, Y, X] * (1 - a) + p + 255 * hot[c] * heat * a)


@njit(**J)
def neon(out, dist, when, tex, noise, y0, u, power, tube, r, thr):
    """The tubes: the middle of every stroke, white hot inside, with a shine that shows in the signs around it."""
    h, w = dist.shape
    for y in range(h):
        Y = y + y0
        for x in range(w):
            d = dist[y, x]
            if d > r * 11 or when[y, x] > u or (thr > 0 and noise[y, x] < thr):
                continue
            g = .50 + .80 * tex[Y, x]
            glow = (.42 * math.exp(-max(0., d - r) / (r * .9)) + .13 * math.exp(-max(0., d - r) / (r * 3.6))) * g
            fresh = math.exp(-(u - when[y, x]) * 12) if u < 1.6 else 0.
            core, wall = max(0., min(1., r * .56 - d + .5)), max(0., min(1., r - d + .5))
            for c in range(3):
                p = out[c, Y, x] + 255 * (power * tube[c] + .8 * fresh) * glow
                p = p * (1 - wall) + min(255., 255 * (tube[c] * (.35 + .75 * power) + .5 * fresh)) * wall
                p = p * (1 - core) + min(255., 255 * ((.30 + .75 * power) * (.72 + .28 * tube[c]) + fresh)) * core
                out[c, Y, x] = _put(p)


@njit(**J)
def caps(out, q):
    """Lines of light, added: x0, y0, x1, y1, half width, reach of the glow, how strong that is, g, b, r."""
    H, W = out.shape[1:]
    for k in range(len(q)):
        x0, y0, x1, y1, r, far, soft = q[k, 0], q[k, 1], q[k, 2], q[k, 3], q[k, 4], q[k, 5], q[k, 6]
        R = r + far * 3 + 1
        dx, dy = x1 - x0, y1 - y0
        l2 = dx * dx + dy * dy
        for y in range(max(0, int(min(y0, y1) - R)), min(H, int(max(y0, y1) + R) + 1)):
            xa, xb = min(x0, x1) - R, max(x0, x1) + R
            if abs(dy) > 2 * R:                                  # only the part of the row that is near the line
                m, s = x0 + (y - y0) * dx / dy, R * math.sqrt(1 + (dx / dy) ** 2) + 2
                xa, xb = max(m - s, xa), min(m + s, xb)
            for x in range(max(0, int(xa)), min(W, int(xb) + 1)):
                u, v = x + .5 - x0, y + .5 - y0
                t = min(1., max(0., (u * dx + v * dy) / l2)) if l2 > 1e-6 else 0.
                d = math.sqrt((u - dx * t) ** 2 + (v - dy * t) ** 2)
                g = max(0., min(1., r + .5 - d)) + (soft * math.exp(-max(0., d - r) / far) if far > 0 else 0.)
                if g > .006:
                    for c in range(3):
                        out[c, y, x] = _put(out[c, y, x] + 255 * q[k, 7 + c] * g)


@njit(**J)
def shards(out, rgb, al, lab, y0, S, gain):
    """Broken pieces: S rows x, y (middle), dx, dy, cos, sin, size, light, reach."""
    h, w = al.shape
    H, W = out.shape[1:]
    for k in range(len(S)):
        mx, my, dx, dy, c, s, z, l, R = S[k, 0], S[k, 1], S[k, 2], S[k, 3], S[k, 4], S[k, 5], S[k, 6], S[k, 7], S[k, 8]
        if l <= .01:
            continue
        r = R * z
        for Y in range(max(0, int(my + dy - r)), min(H, int(my + dy + r) + 1)):
            for X in range(max(0, int(mx + dx - r)), min(W, int(mx + dx + r) + 1)):
                p, q = (X - mx - dx) / z, (Y - my - dy) / z
                i, j = int(mx + p * c + q * s), int(my - p * s + q * c) - y0
                if i < 0 or j < 0 or i >= w or j >= h or lab[j, i] != k:
                    continue
                a = al[j, i] * l
                if a > .02:
                    for n in range(3):
                        out[n, Y, X] = _put(out[n, Y, X] * (1 - a) + rgb[n, j, i] * gain * l)


@njit(**J)
def stamp(out, x, y, g, s, col, light, S, half):
    """Small signs at any place of the picture, added. g, s: which one, which size."""
    H, W = out.shape[1:]
    n = 2 * half
    for k in range(len(x)):
        if light[k] < .02:
            continue
        X, Y = int(math.floor(x[k])) - half, int(math.floor(y[k])) - half
        if X < -n or Y < -n or X >= W or Y >= H:
            continue
        for j in range(max(0, -Y), min(n, H - Y)):
            for i in range(max(0, -X), min(n, W - X)):
                a = S[g[k], s[k], j, i] * light[k]
                if a > .01:
                    for c in range(3):
                        out[c, Y + j, X + i] = _put(out[c, Y + j, X + i] + 255 * col[k, c] * a)


@njit(**J)
def plate(out, y0, y1, keep, soft):
    """Darker behind small type, with a soft upper and lower edge."""
    H, W = out.shape[1:]
    for y in range(max(0, y0), min(H, y1)):
        k = 1 - (1 - keep) * min(1., min(y - y0, y1 - y) / soft)
        for x in range(W):
            for c in range(3):
                out[c, y, x] = int(out[c, y, x] * k)


@njit(**J)
def mix(out, m, x0, y0, col, light, alpha):
    """Small type (m: 0..1) in one colour."""
    H, W = out.shape[1:]
    h, w = m.shape
    for j in range(max(0, -y0), min(h, H - y0)):
        for i in range(max(0, -x0), min(w, W - x0)):
            a = m[j, i] * alpha
            if a > .01:
                for c in range(3):
                    out[c, y0 + j, x0 + i] = _put(out[c, y0 + j, x0 + i] * (1 - a) + 255 * col[c] * light * a)


@njit(**J)
def bar(out, x0, x1, y0, y1, tex, col, light, t):
    """The mark in the list: a bar of light made of signs, with a gleam running through it."""
    H, W = out.shape[1:]
    for y in range(max(0, y0), min(H, y1)):
        e = min(1., min(y - y0, y1 - 1 - y) / 4.)
        for x in range(max(0, x0), min(W, x1)):
            a = min(1., .10 + min(x - x0, x1 - x) / 46.) * light
            g = (.55 + .50 * tex[y, x]) * (1.45 - .45 * e)
            run = .30 * max(0., 1 - abs(((x - x0) / 700. - t) % 1. - .5) * 9)
            for c in range(3):
                out[c, y, x] = _put(out[c, y, x] * (1 - .94 * a) + 255 * a * (col[c] * g + run))


@njit(**J)
def run_down(m):
    """How far below the last upper rim every point of the mask lies."""
    h, w = m.shape
    o = np.zeros((h, w), np.float32)
    for x in range(w):
        k = 1e4
        for y in range(h):
            k = k + 1 if m[y, x] > .5 else 0.
            o[y, x] = k
    return o


@njit(**J)
def nearest(h, w, y0, P, lab, gap):
    """Which of the points P is nearest, and how much nearer than the next one."""
    for y in range(h):
        for x in range(w):
            a, b, n = 1e12, 1e12, 0
            for k in range(len(P)):
                d = (x - P[k, 0]) ** 2 + ((y + y0 - P[k, 1]) * 1.25) ** 2
                if d < a:
                    a, b, n = d, a, k
                elif d < b:
                    b = d
            lab[y, x], gap[y, x] = n, math.sqrt(b) - math.sqrt(a)


@njit(**J)
def cone(out, x, top, foot, wide, keep):
    """The dark body of the tree behind its lamps: boughs in tiers."""
    H, W = out.shape[1:]
    for y in range(max(0, int(top)), min(H, int(foot) + 1)):
        v = (y - top) / (foot - top)
        s = v * 6 - math.floor(v * 6)
        w = wide * v * (.80 + .28 * s)
        for X in range(max(0, int(x - w - 2)), min(W, int(x + w + 3))):
            a = min(1., max(0., w + 1 - abs(X + .5 - x)))
            k = 1 - (1 - keep) * a
            for c in range(3):
                out[c, y, X] = _put(out[c, y, X] * k + (26 if c == 1 else 12 if c == 2 else 6) * a)
