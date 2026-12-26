"""Words over a film. A big word is made of the same signs as everything else in the picture, and every one of its signs can leave: they rain down and pile up to the word, are sucked into a point,
burst out of it, hang in the air when the music holds its breath, and are blown away by the wind. While it stands the word flashes with the drums. The small lines stand there as on a terminal.
Switched on by XMAS_SAY (a: the words and the signature, b: with the evening's details, loop: the round for a post)."""
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import glyphs
from .ctl import GX, GY

CW_, CH_ = 1080 // GX, 1920 // GY
FONTS = Path(__file__).resolve().parents[2] / "common" / "xmas" / "fonts"
MINT, PINK, CYAN, GOLD, WHITE = (.20, 1.25, .86), (1.30, .16, .72), (.10, .95, 1.30), (1.30, .82, .14), (1.15, 1.15, 1.10)
SIZES = (1., 1.05, 1.12, 1.24, 1.42)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def E_(x, p=3.):
    x = min(max(x, 0.), 1.)
    return 1 - (1 - x) ** p


def beats(b0, b1, step=.25):
    return [b0 + step * j for j in range(int(round((b1 - b0) / step)))]


# ---------------------------------------------------------------- the shapes of the big letters
_small = None


def small():
    """Every character at 6 x 10 dots, and which of them may be used at an edge."""
    global _small
    if _small is None:
        a = glyphs.atlas()
        n, h, w = a.shape
        q = a.reshape(n, 10, h // 10, 6, w // 6).mean((2, 4)).reshape(n, 60)
        use = [glyphs.index(c) for c in "/\\|()[]{}<>LJ7TPbdq9VAYvMWHNE#@%&=-_^\"'`,.:;!"] + [glyphs.index(c) for c in "▀▄▌▐█"]
        _small = q, np.array(sorted(set(use)))
    return _small


def shape(text, font, cols, rows):
    """The word as an array of 10 rows x 6 dots a letter cell, stretched to so many cells."""
    f = ImageFont.truetype(str(FONTS / font), 360)
    x0, y0, x1, y1 = f.getbbox(text)
    im = Image.new("L", (x1 - x0 + 8, y1 - y0 + 8))
    ImageDraw.Draw(im).text((4 - x0, 4 - y0), text, font=f, fill=255)
    return im.resize((max(6, round(cols * 6)), max(10, round(rows * 10))), Image.LANCZOS)


class Big:
    """One word at one size, set in the middle of the page: which cells it takes, which character stands there, how far away it reaches as a dark rim, and its side."""

    def __init__(self, im, mid, fill, deep=2):
        a = np.zeros((GY * 10, GX * 6), np.float32)
        w, h = im.size
        x, y = GX * 3 - w // 2, round(mid * 10) - h // 2
        src = np.asarray(im, np.float32) / 255
        X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, GX * 6), min(y + h, GY * 10)
        a[Y0:Y1, X0:X1] = src[Y0 - y:Y1 - y, X0 - x:X1 - x]
        m = a.reshape(GY, 10, GX, 6).transpose(0, 2, 1, 3).reshape(GY, GX, 60)
        self.cover = c = m.mean(-1)
        q, use = small()
        k = np.array([glyphs.index(v) for v in fill])
        yy, xx = np.mgrid[:GY, :GX]
        g = k[(xx + yy * 3) % len(k)]
        edge = (c > .10) & (c < .90)
        if edge.any():
            v = m[edge]                                        # the character whose shape comes closest
            d = (v ** 2).sum(1)[:, None] - 2 * v @ q[use].T + (q[use] ** 2).sum(1)[None]
            g[edge] = use[d.argmin(1)]
        self.on, self.full, self.glyph = c > .10, c >= .90, g
        solid = c > .35
        side = np.zeros_like(solid)
        for j in range(1, deep + 1):                           # its side, down to the right
            s = np.zeros_like(solid)
            s[j:, j:] = solid[:GY - j, :GX - j]
            side |= s
        self.side = side & ~self.on
        near = (self.on | self.side).astype(np.float32)
        rim = near.copy()
        for r, v in ((1, 1.), (2, .92), (3, .62), (4, .30)):
            p = np.zeros((GY + 8, GX + 8), np.float32)
            p[4:-4, 4:-4] = near
            o = np.zeros_like(near)
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if dx * dx + dy * dy * 1.9 <= r * r + .5:
                        o = np.maximum(o, p[4 + dy:4 + dy + GY, 4 + dx:4 + dx + GX])
            rim = np.maximum(rim, o * v)
        self.rim = rim
        self.shade = np.clip((yy - yy[self.on].min()) / max(1, np.ptp(yy[self.on])), 0, 1) if self.on.any() else yy * 0.


# ---------------------------------------------------------------- the signs, let loose
class Dust:
    """The signs of a word, each with a will of its own."""

    def __init__(self, big, seed=1):
        y, x = np.nonzero(big.on)
        self.x, self.y, self.g, self.full, self.u = x.astype(float), y.astype(float), big.glyph[y, x], big.full[y, x], big.shade[y, x]
        self.n = len(x)
        self.r = np.random.default_rng(seed).random((self.n, 6))
        self.x0, self.x1, self.y0, self.y1 = x.min(), x.max(), y.min(), y.max()
        self.cx, self.cy = (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2
        self.xn, self.yn = (self.x - self.x0) / max(1, self.x1 - self.x0), (self.y - self.y0) / max(1, self.y1 - self.y0)


FADE = None


def worn(g, age):
    """What is left of a sign after a while in the wind: 0 as it was, 1 a speck."""
    global FADE
    if FADE is None:
        FADE = np.array([glyphs.index(c) for c in "#*+=~-:,.'"])
    k = np.clip(((age - .22) / .78 * len(FADE)).astype(int), 0, len(FADE) - 1)
    return np.where(age < .22, g, FADE[k])


def strew(page, x, y, g, col, light, trail=None):
    """Signs at any place, on the grid of the page. trail: how far each has come since the last picture, for a tail."""
    glyph, ink, paper, lum = page
    if trail is not None:
        dx, dy = trail
        far = np.hypot(dx, dy * 1.6)
        for f, a in ((.95, .16), (.62, .30), (.32, .50)):
            k = far > 1.5
            strew(page, (x - dx * f)[k], (y - dy * f)[k], np.where(np.abs(dx) > np.abs(dy) * 1.5, glyphs.index("-"), np.where(np.abs(dy) > np.abs(dx) * 1.2, glyphs.index(":"), glyphs.index("~")))[k], col[k], (light * a)[k])
    ix, iy = np.rint(x).astype(int), np.rint(y).astype(int)
    ok = (ix >= 0) & (ix < GX) & (iy >= 0) & (iy < GY) & (light > .03)
    ix, iy, g, col, light = ix[ok], iy[ok], g[ok], col[ok], light[ok]
    o = np.argsort(light)
    ix, iy, g, col, light = ix[o], iy[o], g[o], col[o], light[o][:, None]
    glyph[iy, ix] = g
    ink[iy, ix] = col * light * 1.15
    paper[iy, ix] = col * light * .16
    lum[iy, ix] = np.maximum(lum[iy, ix], col * light * .42)


# coming: u from 0 to 1, whole at 1. Each gives x, y, sign, light
def rain(d, u, T):
    """It rains signs, and they pile up to the word from the foot to the top."""
    a = .34 + .58 * (1 - d.yn) + .08 * d.r[:, 0]
    f = .30
    e = np.clip((u - (a - f)) / f, 0, 1)
    y = d.y - (30 + 40 * d.r[:, 1]) * (1 - e ** 1.7)
    hot = np.exp(-np.maximum(0, u - a) * 14) * (u >= a)
    return d.x, y, d.g, np.where(u < a - f, 0., .55 + .35 * e) + .9 * hot


def burst(d, u, T):
    """Out of one point."""
    e = 1 - (1 - u) ** 2.6
    a = (1 - e) * (1.6 + d.r[:, 0])
    x, y = (d.x - d.cx) * 1.0, (d.y - d.cy) * 1.667
    c, s = np.cos(a), np.sin(a)
    over = 1 + .22 * math.sin(math.pi * min(1., u * 1.1)) * d.r[:, 1]
    return d.cx + (x * c - y * s) * e * over, d.cy + (x * s + y * c) * e * over / 1.667, d.g, np.full(d.n, .7 + .8 * (1 - u))


def blown_in(d, u, T):
    """The wind brings it, from the left."""
    a = .30 + .55 * d.xn + .15 * d.r[:, 0]
    q = np.maximum(0, a - u)
    x = d.x - (150 * q + 90 * q ** 2) * (.8 + .5 * d.r[:, 1])
    y = d.y - 26 * q ** 1.2 * (d.r[:, 2] - .3) * 2 + 5 * np.sin(q * 17 + d.r[:, 3] * 6.28) * np.minimum(1, q * 5)
    return x, y, worn(d.g, np.clip(q * 1.5, 0, 1)), np.clip(1.1 - q * 1.1, 0, 1) + .6 * np.exp(-np.maximum(0, u - a) * 14) * (u >= a)


def whirl(d, u, T):
    """A storm of signs that winds itself up to the word."""
    e = np.clip((u - .28 * d.r[:, 0]) / .72, 0, 1)
    e = 1 - (1 - e) ** 2.4
    a = (1 - e) * (2.8 + 1.6 * d.r[:, 1])
    k = 1 + (1 - e) * (1.2 + 1.6 * d.r[:, 2])
    x, y = (d.x - d.cx) * k, (d.y - d.cy) * 1.667 * (1 + (1 - e) * 5.) + (1 - e) * (d.r[:, 3] - .5) * 60
    c, s = np.cos(a), np.sin(a)
    return d.cx + x * c - y * s, d.cy + (x * s + y * c) / 1.667, worn(d.g, np.clip((1 - e) * .8, 0, 1)), .45 + .75 * e


def risen(d, u, T):
    """Out of the water: it wells up, drips and stands."""
    a = .15 + .55 * (1 - d.yn) + .10 * np.sin(d.x * .55) * .5
    e = np.clip((u - a + .30) / .30, 0, 1)
    e = 1 - (1 - e) ** 2
    y = d.y1 + 6 + (d.y - d.y1 - 6) * e
    return d.x + 1.6 * np.sin(d.y * .8 + u * 22) * (1 - u), y, d.g, np.where(u < a - .30, 0., .6 + .4 * e)


# going: v from 0 to 1, gone at 1
def sucked(d, v, T):
    """Into one point."""
    e = np.clip((v - .25 * d.r[:, 0]) / .75, 0, 1) ** 2.0
    a = -e * (1.8 + 1.2 * d.r[:, 1])
    x, y = (d.x - d.cx) * (1 - e), (d.y - d.cy) * 1.667 * (1 - e)
    c, s = np.cos(a), np.sin(a)
    return d.cx + x * c - y * s, d.cy + (x * s + y * c) / 1.667, d.g, .8 + .9 * e


def wind(d, v, T):
    """The wind takes it, sign by sign: first the edge that lies in it, then the rest, up and away to the right."""
    a = .50 * (1 - d.xn) + .12 * d.yn + .16 * d.r[:, 0]
    q = np.maximum(0, v - a)
    x = d.x + (70 * q + 330 * q ** 2) * (.65 + .7 * d.r[:, 1])
    y = d.y - (22 * q + 70 * q ** 2) * (.15 + d.r[:, 2]) + (2 + 16 * q) * np.sin(q * 15 + d.r[:, 3] * 6.28 + d.y * .25) * np.minimum(1, q * 7)
    age = np.clip(q * 2.0 * (.7 + .6 * d.r[:, 4]), 0, 1)
    return x, y, worn(d.g, age), np.where(q > 0, np.clip(1.25 - 1.25 * age, 0, 1.2), .62)


def blast(d, v, T):
    """Apart, in all directions, and down."""
    x, y = d.x - d.cx, (d.y - d.cy) * 1.667
    k = np.hypot(x, y) + 4
    p = (40 + 120 * d.r[:, 0]) * (1 - (1 - v) ** 2)
    return d.x + x / k * p + (d.r[:, 1] - .5) * 30 * v, d.y + (y / k * p + (d.r[:, 2] - .5) * 40 * v) / 1.667 + 46 * v ** 2, worn(d.g, np.clip(v * (.7 + .6 * d.r[:, 3]), 0, 1)), np.clip(1.3 - 1.3 * v * (.7 + .6 * d.r[:, 3]), 0, 1.3)


def melted(d, v, T):
    """It turns liquid and runs down."""
    col = .5 + .5 * np.sin(d.x * .9 + 1.7 * np.sin(d.x * .31))
    q = np.maximum(0, v - .45 * (1 - d.yn) * .8 - .12 * col)
    y = d.y + (120 * q ** 1.8) * (.55 + .9 * col)
    age = np.clip(q * 1.5, 0, 1)
    return d.x + .8 * np.sin(d.y * .5 + v * 9), y, np.where(age > .12, np.where(d.r[:, 0] < .6, glyphs.index("|"), glyphs.index(":")), d.g), np.clip(1. - age, 0, 1)


def hang(d, v, T):
    """The music holds its breath: the signs float apart and wait."""
    e = 1 - (1 - v) ** 3
    x, y = d.x - d.cx, (d.y - d.cy) * 1.667
    k = np.hypot(x, y) + 6
    p = (6 + 34 * d.r[:, 0]) * e
    a = .5 * e + v * .4
    X, Y = x + x / k * p + (d.r[:, 1] - .5) * 22 * e, y + y / k * p + (d.r[:, 2] - .5) * 60 * e
    c, s = math.cos(a), math.sin(a)
    return d.cx + X * c - Y * s, d.cy + (X * s + Y * c) / 1.667, d.g, np.clip(.95 - .55 * e + .25 * np.sin(v * 9 + d.r[:, 3] * 6.28), .1, 1.2)


WAYS = dict(rain=rain, burst=burst, blown=blown_in, whirl=whirl, risen=risen, sucked=sucked, wind=wind, blast=blast, melted=melted, hang=hang)


class Word:
    """text: what it says; b0, b1: from when to when it stands (bars); come, go: (how, how long before or after); hits: it flashes on each; cols, rows, mid: its size and its height on the page, in letter cells.
    after: the word whose hanging signs this one is made of."""

    def __init__(self, text, b0, b1, hits, colours, cols, rows, mid, fill, come=None, go=None, after=None, font="LilitaOne-Regular.ttf", dim=.42, low=.30, fall=5., first=.24, punch=.05, deep=2, sparks=0, seed=1, water=None):
        self.big = [Big(shape(text, font, cols * z, rows * z), mid, fill, deep) for z in SIZES]
        self.b0, self.b1, self.hits, self.colours = b0, b1, [h for h in hits if b0 - 1e-6 <= h < b1], colours
        self.come, self.go, self.after = come, go, after
        self.dim, self.low, self.fall, self.first, self.punch, self.sparks = dim, low, fall, first, punch, sparks
        self.dust = Dust(self.big[0], seed)
        self.from_, self.to_ = b0 - (come[1] if come else 0.), b1 + (go[1] if go else 0.)
        self.foot = self.dust.y1 + 2                           # below it lies the water, and the word stands in it upside down. water: the row where that begins, and how flat it is
        self.shore, self.flat = water or (self.foot + 1, .74)

    def hue(self, b):
        j = max(0, sum(b >= h - 1e-6 for h in self.hits) - 1)
        return j, np.asarray(self.colours[j % len(self.colours)], np.float32), max(0., b - (self.hits[j] if self.hits else self.b0))

    def darken(self, page, much, rim=None):
        k = 1 - (1 - self.dim) * much
        k = np.full((GY, GX), k, np.float32) if rim is None else (1 - rim * .94) * k
        for a in page[1:]:
            a *= k[..., None]

    def put(self, b, page):
        if b < self.b0 - 1e-6:
            u = (b - self.from_) / self.come[1]
            if self.after is not None:                         # what hung in the air flies together
                w = self.after
                X, Y, G, L = WAYS[w.go[0]](w.dust, 1., 1.)
                k = np.random.default_rng(5).permutation(self.dust.n) % w.dust.n
                e = u ** 2.2
                f = lambda e: (X[k] + (self.dust.x - X[k]) * e, Y[k] + (self.dust.y - Y[k]) * e)
                x, y = f(e)
                p, q = f(max(0., u - .30) ** 2.2)
                c = np.asarray(self.colours[0], np.float32) * u + w.hue(w.b1)[1] * (1 - u)
                self.darken(page, .5 + .5 * u)
                self.wet(b, page, x, y, np.repeat(c[None], self.dust.n, 0), np.full(self.dust.n, .45 + .75 * u))
                return strew(page, x, y, self.dust.g, np.repeat(c[None], self.dust.n, 0), np.full(self.dust.n, .45 + .75 * u), (x - p, y - q))
            self.darken(page, u)
            return self.fly(b, page, WAYS[self.come[0]], u, .5 / 30 / 1.75 / self.come[1])
        if b < self.b1 - 1e-6:
            return self.stand(b, page)
        v = (b - self.b1) / self.go[1]
        self.darken(page, (1 - v) ** 1.2)
        self.fly(b, page, WAYS[self.go[0]], v, .5 / 30 / 1.75 / self.go[1])

    def fly(self, b, page, way, u, du):
        d = self.dust
        x, y, g, light = way(d, u, 0.)
        x_, y_, _, _ = way(d, max(0., u - 2.2 * du), 0.)
        c = self.hue(min(b, self.b1 - 1e-4))[1]
        col = c[None] * (1.12 - .30 * d.u)[:, None]
        still = np.hypot(x - x_, y - y_) < .4
        light = np.where(still & (light < .7), np.maximum(light, .62), light)
        self.wet(b, page, x, y, col, light)
        strew(page, x, y, g, col, light, (x - x_, y - y_))

    def sway(self, y, b):
        """How far the water pushes a row of the mirror image aside."""
        k = np.clip((y - self.shore) / (GY - self.shore), 0, 1)
        return (.35 + 1.3 * k) * np.sin(y * .95 + b * 26.) + (.15 + .7 * k) * np.sin(y * 2.7 - b * 37.)

    def wet(self, b, page, x, y, col, light, k=.36):
        """The signs in the air, seen in the water."""
        Y = self.shore + (self.foot - y) * self.flat
        q = np.clip(1 - .75 * (Y - self.shore) / (GY - self.shore), 0, 1)
        ok = (Y >= self.shore) & (light > .05)
        r = np.rint(Y).astype(int)
        g = np.array([glyphs.index(c) for c in "=~-="])[r % 4]
        strew(page, (x + self.sway(r, b))[ok], Y[ok], g[ok], col[ok] * 1.1 + np.array((.05, .06, .42)), (light * k * q)[ok])

    def stand(self, b, page):
        glyph, ink, paper, lum = page
        j, c, t = self.hue(b)
        z = 1 + (self.first if j == 0 else self.punch) * math.exp(-t * 26)
        w = self.big[int(np.argmin([abs(z - q) for q in SIZES]))]
        e = self.low + (1 - self.low) * math.exp(-t * self.fall)
        hot = math.exp(-t * 20)
        self.darken(page, 1., w.rim)
        roll = np.zeros(GY, int)
        if t < .040 and (j == 0 or self.sparks):               # torn like a bad signal, for a picture or two
            r = np.random.default_rng(int(b * 997) % 4096)
            for _ in range(4 if j == 0 else 2):
                y, h = r.integers(0, GY), r.integers(2, 6)
                roll[y:y + h] = r.integers(-4, 5)
        rows = np.arange(GX)[None] - roll[:, None]
        pick = lambda a: np.take_along_axis(a, np.clip(rows, 0, GX - 1), 1)
        on, full, side, g, u = pick(w.on), pick(w.full), pick(w.side), pick(w.glyph), pick(w.shade)
        col = c[None, None] * (1.12 - .30 * u)[..., None]
        light = (col * (1 - .55 * hot) + np.asarray(WHITE, np.float32) * .55 * hot) * e
        glyph[side] = glyphs.index("%")
        ink[side], paper[side], lum[side] = (c * .20 * e)[None], (c * .055 * e)[None], (c * .02)[None]
        body = on & full
        glyph[on] = g[on]
        ink[on], paper[on], lum[on] = light[on] * 1.05, 0., light[on] * .55
        ink[body], paper[body], lum[body] = np.minimum(light[body] * 1.15 + .10 * e, 1.5), light[body] * .52, light[body] * .75
        r = np.arange(int(self.shore), GY)                     # and its image in the water
        src = np.rint(self.foot - (r - self.shore) / self.flat).astype(int)
        r, src = r[src >= 0], src[src >= 0]
        cols_ = np.clip(np.arange(GX)[None] - np.rint(self.sway(r, b)).astype(int)[:, None], 0, GX - 1)
        wet = np.take_along_axis(w.on[src], cols_, 1)
        q = (np.where(r % 3 == 2, .10, .31) * (1 - .80 * (r - self.shore) / (GY - self.shore)) * (.42 + .58 * e))[:, None, None] * (c * 1.1 + np.array((.05, .06, .42), np.float32))[None, None]
        q = np.broadcast_to(q, wet.shape + (3,))
        signs = np.broadcast_to(np.array([glyphs.index(v) for v in "=~-="])[r % 4][:, None], wet.shape)
        for a, v in ((glyph, signs), (ink, q * 1.25), (paper, q * .22), (lum, q * .55)):
            part = a[r]
            part[wet] = v[wet]
            a[r] = part
        if self.sparks and t < .24:                            # the drum shakes signs out of it
            d, v = self.dust, t / .24
            k = np.random.default_rng(int((self.hits[j] if self.hits else 0) * 64)).choice(d.n, min(d.n, self.sparks), replace=False)
            x, y = d.x[k] - d.cx, (d.y[k] - d.cy) * 1.667
            q = np.hypot(x * .5, y * 1.6) + 5
            P = lambda v: (d.x[k] + (x * .5 / q * (10 + 40 * d.r[k, 0]) + (d.r[k, 1] - .5) * 14) * (1 - (1 - v) ** 2), d.y[k] + (np.sign(y) * (8 + 26 * d.r[k, 2]) * (1 - (1 - v) ** 2) + 20 * v ** 2) / 1.667)
            x, y = P(v)
            p, q = P(max(0., v - .16))
            ix, iy = np.clip(np.rint(x).astype(int), 0, GX - 1), np.clip(np.rint(y).astype(int), 0, GY - 1)
            free = ~(on | side)[iy, ix]
            strew(page, x[free], y[free], worn(d.g[k], np.clip(.25 + v, 0, 1))[free], np.repeat(c[None], free.sum(), 0), np.full(free.sum(), 1.1 * (1 - v) ** 1.2), ((x - p)[free], (y - q)[free]))


# ---------------------------------------------------------------- the small letters
class Line:
    """A line as on a terminal: typed out from b0 on, with a dark field behind it (back: how much of the picture is left there). size: height of the type in dots; y: its base line. x: left edge (or None: in the middle; below 0: from the right).
    away: (when, how long): the wind takes it."""

    def __init__(self, text, b0, size, y, colour=(235, 255, 246), speed=70., x=None, b1=1e9, back=.16, mark=True, away=None, light=1.):
        f = ImageFont.truetype(glyphs.FONT, size)
        self.adv = f.getlength("M")
        self.w = self.adv * len(text)
        self.x = round((1080 - self.w) / 2 if x is None else 1080 + x - self.w if x < 0 else x)
        self.text, self.b0, self.b1, self.size, self.y, self.colour, self.speed, self.back, self.mark, self.away, self.light = text, b0, b1, size, y, colour, speed, back, mark, away, light
        im = Image.new("L", (int(self.w) + 4, int(size * 1.5)))
        ImageDraw.Draw(im).text((0, int(size * 1.08)), text, font=f, fill=255, anchor="ls")
        self.im = np.asarray(im, np.float32) / 255
        self.r = np.random.default_rng(len(text) * 7 + int(y)).random((len(text), 4))

    def put(self, b, out):
        col = np.array([self.colour[1], self.colour[2], self.colour[0]], np.float32)[:, None, None]
        if self.away and b >= self.away[0]:                    # letter by letter
            v = (b - self.away[0]) / self.away[1]
            n = len(self.text)
            for j, ch in enumerate(self.text):
                q = max(0., v - .45 * (1 - j / max(1, n - 1)) - .18 * self.r[j, 0])
                l = self.light * max(0., 1 - q * 2.4)
                if ch == " " or l <= .02:
                    continue
                x = int(self.x + self.adv * j + (700 * q + 3600 * q * q) * (.6 + .6 * self.r[j, 1]))
                y = int(self.y - self.size * 1.08 - (260 * q + 1300 * q * q) * (.1 + self.r[j, 2]) + 40 * math.sin(q * 14 + self.r[j, 3] * 6.28) * min(1, q * 8))
                a = self.im[:, int(round(self.adv * j)):int(round(self.adv * (j + 1)))]
                paste(out, x, y, a, col, l)
            return
        n = min(len(self.text), int((b - self.b0) * self.speed) + 1)
        x, y = self.x, self.y - int(self.size * 1.08)
        w = int(round(self.adv * n))
        if self.back < 1:
            m = 10 if self.size < 30 else 18
            x0, x1 = max(0, (x - m) // CW_ * CW_), min(1080, -(-(x + w + m) // CW_) * CW_)
            y0, y1 = (self.y - int(self.size * .98)) // CH_ * CH_, -(-(self.y + int(self.size * .34)) // CH_) * CH_
            out[:, y0:y1, x0:x1] = (out[:, y0:y1, x0:x1] * self.back).astype(np.uint8)
        paste(out, x, y, self.im[:, :w], col, self.light)
        if self.mark and (n < len(self.text) or (b - self.b0) * 2 % 1 < .5) and b - self.b0 < 1.:
            c = x + w + 4
            for p, m in zip(range(3), (self.colour[1], self.colour[2], self.colour[0])):
                out[p, self.y - int(self.size * .74):self.y + int(self.size * .06), c:min(1080, c + int(self.adv * .8))] = int(m * self.light)


def paste(out, x, y, a, col, light=1.):
    h, w = a.shape
    X0, Y0, X1, Y1 = max(x, 0), max(y, 0), min(x + w, 1080), min(y + h, 1920)
    if X1 <= X0 or Y1 <= Y0:
        return
    a = a[Y0 - y:Y1 - y, X0 - x:X1 - x][None] * light
    q = out[:, Y0:Y1, X0:X1]
    q[:] = np.clip(q * (1 - a) + a * col, 0, 255).astype(np.uint8)


class Panel:
    """A dark window with a frame of line characters; it opens from the middle when it comes, and closes to a line when it goes."""
    G, L = 24, 40

    def __init__(self, x0, y0, cols, rows, b0, colour, b1=1e9, back=.07):
        self.x0, self.y0, self.cols, self.rows, self.b0, self.b1, self.back = x0, y0, cols, rows, b0, b1, back
        f = ImageFont.truetype(glyphs.FONT, 40)
        im = Image.new("L", (cols * self.G, rows * self.L))
        d = ImageDraw.Draw(im)
        for r in range(rows):
            for c in range(cols):
                e = (r == 0, r == rows - 1, c == 0, c == cols - 1)
                ch = {(1, 0, 1, 0): "╔", (1, 0, 0, 1): "╗", (0, 1, 1, 0): "╚", (0, 1, 0, 1): "╝"}.get(tuple(map(int, e))) or ("═" if e[0] or e[1] else "║" if e[2] or e[3] else "")
                if ch:
                    d.text((c * self.G + self.G / 2, r * self.L + self.L / 2), ch, font=f, fill=255, anchor="mm")
        self.im, self.colour = np.asarray(im, np.float32) / 255, colour

    def put(self, b, out):
        u = min(E_((b - self.b0) / .13), 1. if self.b1 > 1e8 else E_((self.b1 - b) / .13))
        n = self.rows if u > .985 else max(2, 2 * round(self.rows / 2 * u))
        h, H = n * self.L, self.rows * self.L
        a = np.concatenate([self.im[:h // 2], self.im[H - (h - h // 2):]])
        y = self.y0 + (H - h) // 2
        q = out[:, y:y + h, self.x0:self.x0 + self.cols * self.G]
        v = a[None] * np.array([self.colour[1], self.colour[2], self.colour[0]], np.float32)[:, None, None]
        q[:] = np.clip(q * self.back * (1 - a[None]) + v, 0, 255).astype(np.uint8)


class Say:
    def __init__(self, words, lines, dims=()):
        self.words, self.lines, self.dims = words, lines, dims

    def cells(self, b, glyph, ink, paper, lum):
        for b0, b1, v in self.dims:
            if b0 <= b < b1:
                q = 1 - (1 - v) * E_((b - b0) / .12)
                for a in (ink, paper, lum):
                    a *= q
        for w in self.words:
            if w.from_ <= b < w.to_:
                w.put(b, (glyph, ink, paper, lum))

    def pixels(self, b, out):
        for l in self.lines:
            if l.b0 <= b < l.b1:
                l.put(b, out)


# ---------------------------------------------------------------- what is said, and when
BIG = dict(Get=(66, 28), Ready=(80, 32), For=(66, 28))


def word(name, b0, b1, hits, colours=(MINT,), mid=63, **k):
    """mid: where it stands; the place it belongs to is seen above it."""
    if name in BIG:
        c, r = BIG[name]
        return Word(name, b0, b1, hits, colours, **(dict(cols=c, rows=r, mid=mid, fill=name.upper(), dim=.72) | k))
    return Word("JÓLABASS", b0, b1, hits, (PINK, CYAN) if colours == (MINT,) else colours, **(dict(cols=84, rows=25, mid=mid, fill="BASS", dim=.80, low=.46, sparks=110) | k))


INK = dict(pink=(255, 92, 196), ice=(120, 240, 255), gold=(255, 205, 84), white=(240, 255, 250), mint=(120, 255, 214))


def signature(b0, y=1640, b1=1e9, **k):
    """Who made the picture: small, in the corner, like the name on a painting."""
    return Line("generated by hack.fo", b0, 26, y, INK["mint"], x=-44, b1=b1, back=.22, mark=False, light=.92, speed=40., **k)


def evening(b0, step, top=1040, away=None):
    """The details of the evening, one after the other on the beat; then they stay to be read."""
    names = ["Brynjolfur", "Anthony Charles", "Dagmar", "JVNTORxTRYGVII", "Solmunde X bara marin"]
    k = dict(back=1., speed=110., away=away, b1=1e9 if away is None else away[0] + away[1])
    out = [Panel(60, top, 40, 14, b0, INK["pink"], b1=1e9 if away is None else away[0] + .30)]
    out += [Line("26 December", b0 + step, 60, top + 82, INK["gold"], x=100, **k), Line("Tórshavn", b0 + step * 2, 60, top + 82, INK["gold"], x=-100, **k)]
    out += [Line(n, b0 + step * (3 + j), 56, top + 164 + 68 * j, INK["white"] if j % 2 == 0 else INK["ice"], **k) for j, n in enumerate(names)]
    return out + [Line("Gorilla Undirgrundin", b0 + step * 8, 46, top + 506, INK["pink"], **k)]


def make(name, s):
    kind = os.environ.get("XMAS_SAY", "")
    if not kind:
        return None
    L = lambda *a: [v for v in a]
    if name == "computer":
        W = L(word("Get", 61., 61.80, [61., 61.25, 61.5, 61.75], come=("rain", .42), go=("sucked", .14)))
        W += L(word("Ready", 62., 62.68, [62., 62.25, 62.5], come=("burst", .06), go=("wind", .42), first=.12))
        W += L(word("For", 63., 63.52, [63., 63.16, 63.28, 63.41], come=("blown", .30), go=("hang", .41), fall=6.))
        W += L(word("J", 64., 65.75, beats(64, 66), come=("snap", .07), go=("wind", .95), after=W[2]))
        two = L(word("Get", 78., 78.62, [78., 78.375], come=("whirl", .25), go=("melted", .30), first=.24), word("Ready", 78.75, 79.36, [78.75, 79.125], come=("risen", .16), go=("blast", .22), first=.12), word("For", 79.5, 79.72, [79.5, 79.625], come=("burst", .08), go=("hang", .22)))
        two += L(word("J", 80., 81.75, beats(80, 82), come=("snap", .06), go=("wind", .95), after=two[2]))
        if kind == "loop":                                     # 61 to 79 and round again: the first word is already on its way when the round closes
            W += L(word("J", 70., 77.75, beats(70, 77.75), mid=41, rows=20, come=("whirl", .40), go=("wind", .95), low=.62, dim=1., water=(80, .72)),
                   word("Get", 79., 79.5, [79.], come=("rain", .42)))
            return Say(W, evening(70.5, .25, top=1010, away=(77.75, .80)) + [signature(74., 1622, b1=78.4)], [(70., 78., .75)])
        W += two
        if kind == "b":
            W += L(word("J", 84., 99., beats(84, 89) + [89.], mid=41, rows=20, come=("whirl", .40), low=.62, dim=1., water=(81, .72)))
            return Say(W, evening(84.25, .25) + [signature(87., 1650)], [(84., 99., .75)])
        W += L(word("J", 87., 99., beats(87, 88) + [88., 89.], come=("whirl", .45), low=.62))
        return Say(W, [signature(87.4)])
    if name == "comedown":
        W = L(word("Get", 31., 31.19, [31., 31.125], come=("rain", .40), go=("sucked", .055), first=.12), word("Ready", 31.25, 31.44, [31.25, 31.375], come=("burst", .05), go=("wind", .30), first=.12))
        W += L(word("For", 31.5, 31.80, [31.5, 31.75], come=("blown", .16), go=("hang", .14)))
        W += L(word("J", 32., 33.75, beats(32, 34), come=("snap", .06), go=("wind", .95), after=W[2]))
        if kind == "loop":                                     # 31 to 47 and round again
            W += L(word("J", 40.25, 45.75, beats(40.25, 45.75), mid=41, rows=20, come=("whirl", .40), go=("wind", .95), low=.62, dim=1., water=(80, .72)), word("Get", 47., 47.5, [47.], come=("rain", .42)))
            return Say(W, evening(40.5, .25, top=1010, away=(45.75, .80)) + [signature(43.5, 1622, b1=46.4)], [(40.25, 46., .75)])
        W += L(word("Get", 47., 47.19, [47., 47.125], come=("whirl", .30), go=("melted", .25), first=.24), word("Ready", 47.25, 47.62, [47.25, 47.5], come=("burst", .05), go=("wind", .25), first=.12), word("For", 47.75, 47.89, [47.75, 47.8125], come=("blown", .10), go=("hang", .055)))
        W += L(word("J", 48., 49.75, beats(48, 50), come=("snap", .05), go=("wind", .95), after=W[6]))
        if kind == "b":
            W += L(word("J", 59., 99., beats(59, 64.1), mid=41, rows=20, come=("whirl", .40), low=.62, dim=1., water=(81, .72)))
            return Say(W, evening(59.25, .25) + [signature(62., 1650)], [(59., 99., .75)])
        W += L(word("J", 62., 99., beats(62, 64.1), come=("whirl", .45), low=.62))
        return Say(W, [signature(62.5)])
    return None
