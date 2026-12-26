"""Two effects that happen to the letters themselves, after the picture has been set in type.

Shed: every letter lets go of the page, falls, piles up, dances to the drums and jumps home.
Inside: the lens dives into one letter, which is built from tiny trees, and into one of those, for ever."""
import math
import os
from functools import lru_cache

import numpy as np
from numba import njit
from PIL import Image, ImageFilter

from . import glyphs
from .ctl import BIG, CH, CW, GX, GY, H, W
from .kernels import JIT_OPTS, _h, _ss

PURE = os.environ.get('XMAS_PURE', '1') == '1'     # zooming into letters over clean black (0: the Christmas clips as they were sent)
TU, TV = (20, 18) if CW == 15 else (16, 15)      # a letter is TU x TV tiny pictures, each the shape of the whole one


# ---------------------------------------------------------------- shed

def loosen(glyph, ink, floor, seed=0, zoom=2, tall=400., goal=None):
    """Take the letters off the page and give each one a place in the heap.

    goal: the page they get up as, if it is another one.
    Returns old home (x, y), new home, rest, character before and after, colour before and after, four random numbers,
    height in the heap (0 bottom, 1 top)."""
    def cells(glyph, ink):
        glyph, ink = glyph[:GY // zoom, :GX // zoom], ink[:GY // zoom, :GX // zoom]
        big = ink.max(-1)
        gy, gx = np.nonzero((glyph > 0) & (big > .07))
        gain = np.clip(1.7 / max(np.percentile(big[gy, gx], 80), 1e-3), 1, 4.)      # dark songs need a little help
        return np.stack([(gx + .5) * CW * zoom, (gy + .5) * CH * zoom], 1).astype(float), glyph[gy, gx], ink[gy, gx] * gain
    rng = np.random.default_rng(seed)
    home, char, tint = cells(glyph, ink)
    there = (home, char, tint) if goal is None else cells(*goal)
    n = max(len(home), len(there[0]))
    pick = np.concatenate([np.arange(len(home)), rng.integers(0, len(home), n - len(home))])
    home, char, tint = home[pick], char[pick], tint[pick]
    order = np.lexsort((rng.random(n), -home[:, 1]))                               # low letters land first and end up underneath
    cols = 40
    c = (np.arange(cols) + .5) / cols
    # A drift: high in the middle, uneven, thin towards the walls.
    shape = np.exp(-((c - .5) / .24) ** 2) + .13 + .09 * np.sin(c * 23 + 1) * np.exp(-((c - .5) / .3) ** 2)
    if tall < 300:                                                          # a low heap lies spread out, lowest in the middle
        shape = .55 + .45 * np.abs(c - .5) * 2 + .10 * np.sin(c * 23 + 1)
    count = np.maximum(np.round(shape / shape.sum() * n).astype(int), 1)
    col = np.repeat(np.arange(cols), count)
    col = np.concatenate([col, rng.integers(cols // 4, 3 * cols // 4, max(0, n - len(col)))])[:n]
    level = np.zeros(n)
    for k in range(cols):
        m = np.flatnonzero(col == k)
        level[m] = np.arange(len(m))
    lift = min(tall / max(level.max(), 1), 14.)
    slot = np.argsort(level + rng.random(n) * .8)                          # fill from the bottom up
    rest, high = np.empty((n, 2)), np.empty(n)
    # Among letters landing at about the same time, each takes the slot nearest to where it hung.
    for a in range(0, n, 160):
        i, j = order[a:a + 160], slot[a:a + 160]
        i, j = i[np.argsort(home[i, 0], kind="stable")], j[np.argsort(col[j], kind="stable")]
        rest[i, 0] = (col[j] + rng.random(len(j))) * W / cols
        rest[i, 1] = floor - 10 - level[j] * lift - rng.random(len(j)) * 8
        high[i] = level[j] / np.maximum(count[col[j]], 1)
    if goal is None:
        new, char1, tint1 = home, char, tint
    else:                                                                  # each letter goes to a place roughly above it
        pick = np.concatenate([np.arange(len(there[0])), rng.integers(0, len(there[0]), n - len(there[0]))])
        pick = pick[np.argsort(there[0][pick, 0] + rng.normal(0, 60, n))]
        who = np.argsort(rest[:, 0] + rng.normal(0, 60, n))
        new, char1, tint1 = np.empty((n, 2)), np.empty(n, int), np.empty((n, 3))
        new[who], char1[who], tint1[who] = there[0][pick], there[1][pick], there[2][pick]
    draw = np.argsort(-rest[:, 1])                                         # the front of the heap is its top
    f32 = lambda v: v[draw].astype(np.float32)
    i32 = lambda v: v[draw].astype(np.int32)
    return f32(home), f32(new), f32(rest), i32(char), i32(char1), f32(tint), f32(tint1), rng.random((n, 4)).astype(np.float32), f32(np.clip(high, 0, 1))


@lru_cache(None)
def cutouts(k=3, pad=9):
    """Every character with room around it, and the soft shadow it throws on whatever lies behind."""
    A = glyphs.atlas(k)
    out = np.zeros((len(A), A.shape[1] + 2 * pad, A.shape[2] + 2 * pad, 2), np.float32)
    for i, g in enumerate(A):
        q = np.pad(g, pad)
        im = Image.fromarray((q * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1.8))
        out[i, ..., 0], out[i, ..., 1] = q, np.asarray(im, np.float32) / 255
    return out


@njit(**JIT_OPTS)
def shed(home, goal, rest, char, char1, col, col1, rnd, high, t, back, hits, hop, leap, cut, zoom, k, out):
    """t: beats since they let go; back: 0 loose, 1 home again.
    hits: beats at which the drums hit, how high the heap hops, and how far the letters leap towards home."""
    order = (1, 2, 0)
    G = 820.                                                       # pixels per beat squared
    ph, pw = cut.shape[1], cut.shape[2]
    q0 = k / float(zoom)                                           # texels per pixel
    hw, hh = pw * .5 / q0, ph * .5 / q0
    for i in range(len(home)):
        r0, r1, r2, r3 = rnd[i, 0], rnd[i, 1], rnd[i, 2], rnd[i, 3]
        x0, y0, x1, y1, top = home[i, 0], home[i, 1], rest[i, 0], rest[i, 1], high[i]
        s = t - .55 * (1 - y0 / H) - .22 * r0 * r0
        T = math.sqrt(2 * max(1., y1 - y0) / G)
        glow, dim, new = 0., 1.2, 0.
        gx, gy = goal[i, 0], goal[i, 1]
        if s <= 0:
            x, y, a = x0 + 2. * math.sin(t * 60 + r1 * 40) * min(1., t * 6), y0, 0.
        elif s < T:
            u = s / T
            x = x0 + (x1 - x0) * u * u + 34 * math.sin(u * 7 + r2 * 6.28) * u * (1 - u)
            y = y0 + (y1 - y0) * u * u
            a = (r1 - .5) * 5 * u + .9 * math.sin(u * 9 + r3 * 6.28) * u * (1 - u)
        else:
            x, y = x1, y1
            a = (r1 - .5) * 5
            dim = .78 + .42 * top
            q = (s - T) / .30                                      # one small bounce on landing
            if q < 1:
                y -= 60 * r2 * top * 4 * q * (1 - q)
            for j in range(len(hits)):
                q = t - hits[j]
                if q < 0 or hits[j] < T + .55 * (1 - y0 / H) + .22 * r0 * r0 or q > 1.4:
                    continue
                if hop[j] > 0:
                    e = _h(r0 * 91, r1 * 37, j + 1.)
                    w = hop[j] * (.12 + .88 * top * top) * (.35 + e * 1.1)
                    L = .28 + .55 * math.sqrt(w)
                    if q < L:
                        v = q / L
                        y -= 300 * w * 4 * v * (1 - v)
                        x += (e - .5) * 60 * w * math.sin(math.pi * v)
                        a += (r2 - .5) * 5 * math.sin(math.pi * v) * w
                        glow = max(glow, .7 * (1 - v) * min(1., 2 * w))
                if leap[j] > 0:
                    v = (q - .07 * r2) / .90
                    if 0 < v < 1:                                  # up like a shot, hang there, down
                        b = abs(2 * v - 1)
                        w = (1 - b * b * b) * leap[j] ** (.4 + 1.2 * r3)
                        x, y, a = x + (x0 - x) * w, y + (y0 - y) * w, a * (1 - w)      # towards what they were; what they become comes last
                        dim = dim + (1.40 - dim) * w
                        glow = max(glow, .5 * w * (1 - v))
        if back > 0:
            v = min(1., max(0., back * 1.30 - .30 * r3))
            e = v * v * (3 - 2 * v)
            e = e * (.35 + .65 * e)
            x, y, a = x + (gx - x) * e + math.sin(math.pi * e) * (150 * (r2 - .5) + (W * .5 - x) * .30), y + (gy - y) * e, a * (1 - e)
            new = max(new, e)
            glow = max(glow, .8 * math.sin(math.pi * e))
            dim = dim + (1 - dim) * e
        c, z = math.cos(a), math.sin(a)
        ex, ey = abs(c) * hw + abs(z) * hh, abs(z) * hw + abs(c) * hh
        f = (1. + glow) * dim
        m = min(1., new * 1.6)
        ink = ((col[i, 0] + (col1[i, 0] - col[i, 0]) * m) * f + .06 * glow, (col[i, 1] + (col1[i, 1] - col[i, 1]) * m) * f + .06 * glow, (col[i, 2] + (col1[i, 2] - col[i, 2]) * m) * f + .06 * glow)
        l = (0., 0., 0.)
        v0, v1, v2 = 1.9 * ink[0], 1.9 * ink[1], 1.9 * ink[2]
        l = (min(1., v0 * (1 + v0 * .0625) / (1 + v0)) * 255., min(1., v1 * (1 + v1 * .0625) / (1 + v1)) * 255., min(1., v2 * (1 + v2 * .0625) / (1 + v2)) * 255.)
        g = char1[i] if new > .3 else char[i]
        for yy in range(max(0, int(y - ey)), min(H, int(y + ey) + 1)):
            for xx in range(max(0, int(x - ex)), min(W, int(x + ex) + 1)):
                dx, dy = xx + .5 - x, yy + .5 - y
                u, v = (c * dx + z * dy) * q0 + pw * .5 - .5, (-z * dx + c * dy) * q0 + ph * .5 - .5
                iu, iv = int(math.floor(u)), int(math.floor(v))
                if iu < 0 or iv < 0 or iu >= pw - 1 or iv >= ph - 1:
                    continue
                fu, fv = u - iu, v - iv
                w00, w01, w10, w11 = (1 - fu) * (1 - fv), fu * (1 - fv), (1 - fu) * fv, fu * fv
                sh = cut[g, iv, iu, 1] * w00 + cut[g, iv, iu + 1, 1] * w01 + cut[g, iv + 1, iu, 1] * w10 + cut[g, iv + 1, iu + 1, 1] * w11
                if sh < .02:
                    continue
                q = cut[g, iv, iu, 0] * w00 + cut[g, iv, iu + 1, 0] * w01 + cut[g, iv + 1, iu, 0] * w10 + cut[g, iv + 1, iu + 1, 0] * w11
                keep = 1 - .88 * sh
                for p in range(3):
                    out[p, yy, xx] = np.uint8(out[p, yy, xx] * keep * (1 - q) + l[order[p]] * q + .5)


# ---------------------------------------------------------------- inside

@njit(**JIT_OPTS)
def halve(src, dst):
    for c in range(3):
        for y in range(dst.shape[1]):
            for x in range(dst.shape[2]):
                a, b = 2 * y, 2 * x
                dst[c, y, x] = np.uint8((int(src[c, a, b]) + src[c, a + 1, b] + src[c, a, b + 1] + src[c, a + 1, b + 1] + 2) >> 2)


def pyramid(pic):
    """The picture at every half size down to 1/64."""
    out = [pic]
    while out[-1].shape[2] > 17:
        s = out[-1]
        d = np.empty((3, s.shape[1] // 2, s.shape[2] // 2), np.uint8)
        halve(s[:, :d.shape[1] * 2, :d.shape[2] * 2], d)
        out.append(d)
    size = max(p.size for p in out)
    flat = np.concatenate([p.ravel() for p in out])
    at = np.cumsum([0] + [p.size for p in out[:-1]]).astype(np.int64)
    dims = np.array([p.shape[1:] for p in out], np.int64)
    return flat, at, dims


@njit(inline="always", fastmath=True)
def _tap(flat, off, h, w, c, x, y):
    x, y = min(max(x - .5, 0.), w - 1.001), min(max(y - .5, 0.), h - 1.001)
    i, j = int(x), int(y)
    f, g = x - i, y - j
    o = off + c * h * w + j * w + i
    return (flat[o] * (1 - f) + flat[o + 1] * f) * (1 - g) + (flat[o + w] * (1 - f) + flat[o + w + 1] * f) * g


@njit(**JIT_OPTS)
def inside(flat, at, dims, glyph, ink, paper, atlas, z, tx, ty, tile, roll, light, focus, night, out):
    """z runs 0 to 1: the whole page, one letter, one of the tiny pages it is made of, which is the whole page again."""
    k = atlas.shape[2] // CW
    S = float(H) / (CH / TV)                                      # how much smaller a tiny page is
    s = S ** z
    u0, v0 = (tx + tile[0] / TU) * CW, (ty + tile[1] / TV) * CH    # its corner on the page
    X, Y = S * u0 / (S - 1), S * v0 / (S - 1)                      # the one point that never moves
    c, q = math.cos(roll) / s, math.sin(roll) / s
    crisp = _ss(1.8, 4.5, s)                                       # from photograph to freshly set type
    hush = .86 * _ss(5., 24., s)                                   # the other letters step back when one is in the spotlight
    build = _ss(9., 42., s)                                        # from solid ink to tiny pages
    page = 1 - _ss(1.6, 4.5, s) if PURE else 1.                    # what lies behind the letters goes black before it can be seen from near
    size = s * CH / TV / H                                         # a tiny page on screen, as a share of the frame
    lod = min(max(math.log(1 / max(size, 1e-6)) / math.log(2.) - .35, 0.), len(at) - 1.)
    l0 = int(lod)
    l1 = min(l0 + 1, len(at) - 1)
    lf = lod - l0
    solid = .62 * (1 - _ss(.016, .075, size))                       # solid ink from afar, dark paper with a lit tree on it from near
    gain = 1 + 1.5 * (1 - _ss(.03, .30, size))
    rim = .16 * (1 - _ss(.30, .90, size))
    if PURE:
        solid = rim = 0.
        gain = 1 + 2.6 * (1 - _ss(.012, .10, size))
    order = (1, 2, 0)
    for py in range(H):
        for px in range(W):
            dx, dy = px + .5 - X, py + .5 - Y
            x, y = X + c * dx + q * dy, Y - q * dx + c * dy
            if x < 0 or y < 0 or x >= W or y >= H:
                out[0, py, px] = out[1, py, px] = out[2, py, px] = 0
                continue
            r0 = r1 = r2 = 0.
            if crisp < 1:
                r0, r1, r2 = (_tap(flat, 0, H, W, 0, x, y), _tap(flat, 0, H, W, 1, x, y), _tap(flat, 0, H, W, 2, x, y))
            if crisp > 0:
                gx, gy = int(x / CW), int(y / CH)
                lu, lv = x / CW - gx, y / CH - gy
                g = glyph[gy, gx]
                lit = 1. if gx == tx and gy == ty else 1 - focus * hush
                A = atlas[g]
                a, b = min(max(lu * CW * k - .5, 0.), CW * k - 1.001), min(max(lv * CH * k - .5, 0.), CH * k - 1.001)
                i, j = int(a), int(b)
                fa, fb = a - i, b - j
                cov = (A[j, i] * (1 - fa) + A[j, i + 1] * fa) * (1 - fb) + (A[j + 1, i] * (1 - fa) + A[j + 1, i + 1] * fa) * fb
                m = 1.6 if s > 6 else 1.0                          # sharpen the edge as it grows
                cov = min(1., max(0., (cov - .5) * m + .5))
                e = [0., 0., 0.]
                if build > 0:
                    ti, tj = min(int(lu * TU), TU - 1), min(int(lv * TV), TV - 1)
                    au, av = lu * TU - ti, lv * TV - tj
                    on = A[int((tj + .5) / TV * CH * k), int((ti + .5) / TU * CW * k)] > .42
                    if gx == tx and gy == ty and ti == tile[0] and tj == tile[1]:
                        on = True
                bt = build
                if PURE and build > 0:                             # every tiny page turns up at once, one after another: no fading through grey
                    bt = _ss(0., .10, build * 1.12 - _h(gx * 31. + ti, gy * 17. + tj, 4.))
                for p in range(3):
                    w = order[p]
                    f = 1.9 * (paper[gy, gx, w] * page + cov * ink[gy, gx, w])
                    f = min(1., f * (1 + f * .0625) / (1 + f)) * 255.
                    if build > 0:
                        t = 0.
                        if BIG and not PURE:               # unlit tiles keep a trace of the colour behind the letter
                            h = 1.9 * (night[w] * 1.5 + min(.03, .22 * paper[gy, gx, w]))
                            t = h / (1 + h) * 255.
                        if on:
                            t = _tap(flat, at[l0], dims[l0, 0], dims[l0, 1], p, au * dims[l0, 1], av * dims[l0, 0]) * (1 - lf)
                            t += _tap(flat, at[l1], dims[l1, 0], dims[l1, 1], p, au * dims[l1, 1], av * dims[l1, 0]) * lf
                            h = 1.9 * ink[gy, gx, w]
                            h = min(1., h * (1 + h * .0625) / (1 + h)) * 255.
                            t = min(255., t * gain + h * (solid + rim * (.35 + .65 * av)))
                        f += (t - f) * bt
                    e[p] = f * lit
                r0, r1, r2 = r0 + (e[0] - r0) * crisp, r1 + (e[1] - r1) * crisp, r2 + (e[2] - r2) * crisp
            out[0, py, px], out[1, py, px], out[2, py, px] = np.uint8(min(255., r0 * light)), np.uint8(min(255., r1 * light)), np.uint8(min(255., r2 * light))
