"""vec.py: words as solid bodies. The outline of a word (xmas/jola.py) becomes a distance field; a plate of that shape is cut by rays, pixel by pixel, in true perspective, and printed in characters.

solid(...)  one side of a plate: distance field of a word, with its rounded or chamfered front
cast(...)   rays through a plate that turns round its upright axis: what is hit (1 face, 2 chamfer, 3 wall), how bright, and how far away
Print       the characters: chosen by brightness inside a surface, by shape along its edges"""
import math
from functools import lru_cache
from pathlib import Path
import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont
from xmas import jola

FONT = str(Path(__file__).resolve().parents[1] / "common" / "xmas" / "fonts" / "DejaVuSansMono-Bold.ttf")
FACE = " .:-=+*oxXO#%8&@"
ALL = "".join(chr(c) for c in range(32, 127) if chr(c) not in "`\"',")
EDGE = np.array([ALL.index(c) for c in " .:;-=_~^+*/\\|!()[]<>7LJTYVvrnuo#%&@M8dbqp"])


# ---------------------------------------------------------------- the body
def field(L, pad=24, line=.05):
    """Signed distance to the rim of the letters in pixels, below 0 inside; how high in its line every place lies (0 top, 1 base line); which scheme of colours. And the place of the upper left corner.
    A letter may carry span = (top, base line) and hue."""
    q = np.concatenate([p for l in L for p in l["polys"]])
    x0, y0 = np.floor(q.min(0)).astype(int) - pad
    x1, y1 = np.ceil(q.max(0)).astype(int) + pad
    m = jola.masks(L, int(x1 - x0), int(y1 - y0), y0=0, line=line, block=(0., 0.), wide=0., move=lambda i, l: (-x0, -y0))
    who = m["who"].astype(np.int64)
    span = np.array([l["span"] for l in L] + [(0., 1.)], np.float32)
    hue = np.array([l.get("hue", 0) for l in L] + [0], np.int16)
    ys = np.arange(who.shape[0], dtype=np.float32)[:, None] + y0
    h = np.clip((ys - span[who, 0]) / (span[who, 1] - span[who, 0]), 0, 1).astype(np.float32)
    return soft(m["fill"]), h, hue[who], (int(x0), int(y0))


def soft(m):
    on = m > .5
    d = np.where(on, .5 - jola._edt(on.astype(np.uint8)), jola._edt((~on).astype(np.uint8)) - .5).astype(np.float32)
    k = np.array((1, 2, 1), np.float32) / 4                    # a breath of smoothing: calm normals
    for ax in (0, 1):
        q = np.pad(d, [(1, 1) if a == ax else (0, 0) for a in (0, 1)], mode="edge")
        d = sum(w * np.take(q, np.arange(d.shape[ax]) + j, ax) for j, w in enumerate(k))
    return np.ascontiguousarray(d, np.float32)


@njit(cache=True)
def _at(s, u, v):
    h, w = s.shape
    if u < 0 or v < 0 or u >= w - 1.001 or v >= h - 1.001:
        return 40.
    i, j = int(u), int(v)
    a, b = u - i, v - j
    return (s[j, i] * (1 - a) + s[j, i + 1] * a) * (1 - b) + (s[j + 1, i] * (1 - a) + s[j + 1, i + 1] * a) * b


@njit(cache=True, fastmath=True)
def cast(out, col, zb, F, FH, FC, ox, oy, K, KH, KC, kx, ky, thick, back, bev, wx, wy, wz, th, cy, D, amt, amt2, y0, y1):
    """out: value 0..1, col: kind + 4 * ramp (0: nothing), zb: depth, all H x W. F: field of the front, K: field of the other side (may be one pixel), (ox, oy), (kx, ky): where in them the axis stands; FH, FC, KH, KC: height in the line and hue.
    thick, back: how far the front and the other side stand off the middle. bev: width of the chamfer. (wx, wy, wz): place of the axis, th: angle, cy, D: the eye. amt, amt2: light on front and back."""
    H, W = out.shape
    c, s = math.cos(th), math.sin(th)
    # the ray in the frame of the plate: u = c X - s Z, w = s X + c Z
    o0x, o0z = 540. - wx, -D - wz
    ou, ow = (c * o0x - s * o0z), (s * o0x + c * o0z)
    ov = cy - wy
    U = max(F.shape[1], K.shape[1])
    f0, f1 = -thick, back
    for y in range(max(0, y0), min(H, y1)):
        for x in range(W):
            X, Y = (x + .5 - 540.) / D, (y + .5 - cy) / D
            du, dw, dv = c * X - s, s * X + c, Y
            # where the ray is between the two faces and within the width
            if abs(dw) < 1e-6: dw = 1e-6
            a, b = (f0 - ow) / dw, (f1 - ow) / dw
            if a > b: a, b = b, a
            if abs(du) > 1e-6:
                p, q = (-U - ou) / du, (U - ou) / du
                if p > q: p, q = q, p
                a, b = max(a, p), min(b, q)
            if a >= b or b <= 0 or a >= zb[y, x]:
                continue
            lat = math.sqrt(du ** 2 + dv ** 2) + 1e-6
            t = a + 1e-3
            hit = 0
            first = True
            for n in range(140):
                if t > b: break
                u, v, w = ou + du * t, ov + dv * t, ow + dw * t
                if w < 0:
                    d = _at(F, u + ox, v + oy); e = w + thick
                    g = bev * (thick / 60. if thick < 60. else 1.)
                else:
                    d = _at(K, -u + kx, v + ky); e = back - w
                    g = bev * (back / 60. if back < 60. else 1.)
                q = d + max(0., g - e)
                if q <= 0:
                    hit = 1 if (e < 1. and d < -g + 1.) else (2 if e < g else 3)
                    break
                step = max(.5, q * .70 / (lat + abs(dw)))
                if w < 0 and dw > 0: step = min(step, -w / dw + 1e-3)
                elif w >= 0 and dw < 0: step = min(step, -w / dw + 1e-3)
                t += step
                first = False
            if hit == 0 or t >= zb[y, x]:
                continue
            front = w < 0
            uu = u + ox if front else -u + kx
            vv = v + (oy if front else ky)
            Q = F if front else K
            gx = _at(Q, uu + 1.5, vv) - _at(Q, uu - 1.5, vv)
            gy = _at(Q, uu, vv + 1.5) - _at(Q, uu, vv - 1.5)
            if not front: gx = -gx
            k = math.sqrt(gx * gx + gy * gy) + 1e-6
            gx /= k; gy /= k
            nz = -1. if front else 1.
            if hit == 1: nu, nv, nw = 0., 0., nz
            elif hit == 2: nu, nv, nw = gx * .72, gy * .72, nz * .69
            else: nu, nv, nw = gx, gy, 0.
            # back into the room
            nx, nY, nZ = c * nu + s * nw, nv, -s * nu + c * nw
            m = 1 / math.sqrt(X * X + Y * Y + 1)
            vx, vy, vz = X * m, Y * m, m
            nd = nx * vx + nY * vy + nZ * vz
            rx, ry, rz = vx - 2 * nd * nx, vy - 2 * nd * nY, vz - 2 * nd * nZ
            iy, ix = int(vv + .5), int(uu + .5)
            iy, ix = min(Q.shape[0] - 1, max(0, iy)), min(Q.shape[1] - 1, max(0, ix))
            h = FH[iy, ix] if front else KH[iy, ix]
            if hit == 1:
                az = math.atan2(rx, -rz) + .34 * (h - .5)      # softboxes in the room: upright bars of light, a little aslant
                beam = math.exp(-((az - .20) / .085) ** 2) + .55 * math.exp(-((az + .16) / .045) ** 2) + .55 * math.exp(-((az - .52) / .06) ** 2) + .7 * math.exp(-((az + .62) / .10) ** 2)
                hz = h - .53 - .10 * rx                          # the horizon of the room in the polished front
                base = .30 + .66 * max(0., 1 + hz / .55) ** 1.5 if hz < 0 else .17 + .50 * min(1., hz / .47) ** 1.2
                val = base * (.90 + .10 * abs(nZ)) + (.26 + .30 * (hz < 0)) * beam
            elif hit == 2:
                li = nx * -.52 + nY * -.70 + nZ * -.49
                val = .16 + .95 * max(0., li) ** 1.5 + .30 * max(0., nx * .8 - nZ * .3 + nY * .2) ** 3
            else:
                li = max(0., nx * -.55 + nY * -.62 + nZ * -.35)
                ri = max(0., nx * .85 - nZ * .4) ** 2
                val = (.10 + .52 * li + .34 * ri) * (1 - .45 * min(1., e / max(thick, 1.)))
            zb[y, x] = t
            out[y, x] = min(1., max(.02, val * (amt if front else amt2)))
            col[y, x] = hit + 4 * (FC[iy, ix] if front else KC[iy, ix])


# ---------------------------------------------------------------- the characters
def _blur(a, r):
    k = np.exp(-.5 * (np.arange(-3, 4) / r) ** 2); k /= k.sum()
    for ax in (1, 2):
        q = np.pad(a, [(3, 3) if d == ax else (0, 0) for d in range(3)])
        a = sum(w * np.take(q, np.arange(a.shape[ax]) + i, ax) for i, w in enumerate(k))
    return a


class Print:
    """A page of characters, cw x ch dots each. k: a character is compared with the picture in squares of k x k dots."""
    def __init__(self, cw, ch, size, k=1, foot=.80):
        self.cw, self.ch, self.k = cw, ch, k
        f = ImageFont.truetype(FONT, size)
        g = np.zeros((len(ALL), ch, cw), np.float32)
        for i, c in enumerate(ALL):
            im = Image.new("L", (cw, ch))
            ImageDraw.Draw(im).text((cw / 2, round(ch * foot)), c, font=f, fill=255, anchor="ms")
            g[i] = np.asarray(im, np.float32) / 255
        self.ink = g
        b = _blur(g, cw * .16).reshape(len(ALL), ch // k, k, cw // k, k).mean((2, 4))      # as the eye sees them: a little soft
        full = float(np.sort(b.mean((1, 2)))[-4])
        self.soft = np.minimum(1.3, b / full).astype(np.float32).reshape(len(ALL), -1)
        self.mean = g.mean((1, 2))


def ramp_of(P, chars):
    """Table of 64 steps: which character for which brightness."""
    ids = np.array([ALL.index(c) for c in chars])
    m = P.mean[ids]
    o = np.argsort(m, kind="stable"); ids, m = ids[o], m[o] / m.max()
    v = np.arange(64) / 63.
    return ids[np.abs(v[:, None] ** .9 - m[None]).argmin(1)].astype(np.int64)


@njit(cache=True)
def _tone(R, v, o):
    q = min(3.999, max(0., v * 4)); i = int(q); q -= i
    for c in range(3):
        o[c] = R[i, c] * (1 - q) + R[i + 1, c] * q


@njit(cache=True, fastmath=True)
def press(pic, out, col, ink, soft, k, edge, tabs, pal, body, y0, y1, bright):
    """Prints the cast bodies onto pic (3 x H x W uint8, G B R) in characters. tabs: kind -> character for each brightness. pal: scheme, kind, 5 colours of the characters, body: of what is seen between them."""
    G, ch, cw = ink.shape
    H, W = out.shape
    sh, sw = ch // k, cw // k
    n = sh * sw
    tg = np.zeros(n, np.float32)
    o = np.zeros(3)
    u = np.zeros(3)
    for cy in range(max(0, y0 // ch), min(H // ch, y1 // ch + 1)):
        for cx in range(W // cw):
            tot, sv = 0, 0.
            cnt = np.zeros(4, np.int64); sch = -1; bk = 0
            lo, hi = 2., -1.
            for j in range(n): tg[j] = 0.
            for j in range(ch):
                for i in range(cw):
                    c = col[cy * ch + j, cx * cw + i]
                    if c > 0:
                        v = out[cy * ch + j, cx * cw + i]
                        tot += 1; sv += v; cnt[c & 3] += 1; sch = c >> 2
                        lo = min(lo, v); hi = max(hi, v)
                        tg[(j // k) * sw + i // k] += v
            if tot == 0: continue
            kind = 1 + int(np.argmax(cnt[1:]))
            mean = sv / tot
            cov = tot / (ch * cw)
            if cov < .06: g = 0
            elif cov > .97 and (cnt[kind] > .55 * tot or cnt[3] == 0):
                g = tabs[kind, min(63, int(mean * 63 + .5))]
            else:
                # what is brightest in this cell is as bright as a character can be
                q = 1. / (k * k)
                top = max(.30, hi)
                f = (.55 + .45 * mean) / top
                best, g = 1e9, 0
                for a in edge:
                    e = 0.
                    for j in range(n):
                        d = soft[a, j] - tg[j] * q * f * 1.15
                        e += d * d
                        if e > best: break
                    if e < best: best, g = e, a
            # colour of the character: of the kind that fills the cell
            _tone(pal[sch, kind], min(1., mean ** .85 * 1.06 + .05) , o)
            for j in range(ch):
                Y = cy * ch + j
                for i in range(cw):
                    X = cx * cw + i
                    c = col[Y, X]
                    a = ink[g, j, i]
                    if c > 0:
                        _tone(body[c >> 2, c & 3], out[Y, X], u)
                        for m, r in ((0, 1), (1, 2), (2, 0)):
                            v = u[r]
                            pic[m, Y, X] = np.uint8(min(255., (v + (max(o[r], v) - v) * a) * bright))
                    elif a > 0:
                        for m, r in ((0, 1), (1, 2), (2, 0)):
                            v = float(pic[m, Y, X])
                            pic[m, Y, X] = np.uint8(min(255., v + (o[r] * bright - v) * a))


@njit(cache=True)
def shade(pic, col, r, dark):
    """Night close round what stands in front, so that it lifts off the town: every row of cells of 6 x 10 looks how near the next body is."""
    H, W = pic.shape[1:]
    gh, gw = H // 10, W // 6
    on = np.zeros((gh, gw), np.float32)
    for y in range(gh):
        for x in range(gw):
            for j in (2, 7):
                for i in (1, 4):
                    if col[y * 10 + j, x * 6 + i] > 0: on[y, x] = 1.
    n = int(r / 6)
    a = np.zeros((gh, gw), np.float32)
    for y in range(gh):
        for x in range(gw):
            m = 0.
            for i in range(max(0, x - n), min(gw, x + n + 1)):
                m = max(m, on[y, i] * (1 - abs(i - x) / (n + 1.)))
            a[y, x] = m
    n = int(r / 10)
    for y in range(gh):
        for x in range(gw):
            m = 0.
            for j in range(max(0, y - n), min(gh, y + n + 1)):
                m = max(m, a[j, x] - abs(j - y) / (n + 1.))
            if m > 0:
                f = 1 - dark * min(1., m * 1.6)
                for c in range(3):
                    for j in range(10):
                        for i in range(6): pic[c, y * 10 + j, x * 6 + i] = np.uint8(pic[c, y * 10 + j, x * 6 + i] * f)
