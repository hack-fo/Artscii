"""Words over a finished film: the big ones are made of the same letters as everything else in the picture, stand out by a dark rim and flash with the drums;
the small ones stand there as on a terminal. The film underneath stays as it is. Switched on by XMAS_SAY (a: only the words and the credit, b: with the evening's details)."""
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


def E_(x, p=3.):
    x = min(max(x, 0.), 1.)
    return 1 - (1 - x) ** p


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


SIZES = (1., 1.05, 1.12, 1.24, 1.42)


class Word:
    """text: what it says; b0, b1: from when to when (bars); hits: it flashes on each; cols, rows, mid: its size and its height on the page, in letter cells."""

    def __init__(self, text, b0, b1, hits, colours, cols, rows, mid, fill, font="LilitaOne-Regular.ttf", dim=.42, low=.30, fall=5., punch=.12, first=.42, deep=2, quiet=False):
        im = [shape(text, font, cols * z, rows * z) for z in SIZES]
        self.big = [Big(q, mid, fill, deep) for q in im]
        self.b0, self.b1, self.hits, self.colours = b0, b1, [h for h in hits if b0 - 1e-6 <= h < b1], colours
        self.dim, self.low, self.fall, self.punch, self.first, self.quiet = dim, low, fall, punch, first, quiet

    def put(self, b, glyph, ink, paper, lum):
        j = max(0, sum(b >= h - 1e-6 for h in self.hits) - 1)
        t = max(0., b - (self.hits[j] if self.hits else self.b0))
        z = 1 + (self.first if j == 0 else self.punch) * math.exp(-t * 26)
        w = self.big[int(np.argmin([abs(z - q) for q in SIZES]))]
        e = self.low + (1 - self.low) * math.exp(-t * self.fall)
        hot = math.exp(-t * 20)
        c = np.asarray(self.colours[j % len(self.colours)], np.float32)
        k = (1 - w.rim * .94) * (1 - (1 - self.dim) * E_((b - self.b0) / .04))
        for a in (ink, paper, lum):
            a *= k[..., None]
        roll = np.zeros(GY, int)
        if t < .045 and not self.quiet:                        # torn like a bad signal, for a picture or two
            r = np.random.default_rng(int(b * 997) % 4096)
            for _ in range(4):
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


# ---------------------------------------------------------------- the small letters
class Line:
    """A line as on a terminal: typed out from b0 on, with a dark field behind it. size: height of the type in dots; y: its base line."""

    def __init__(self, text, b0, size, y, colour=(235, 255, 246), speed=70., x=None, b1=1e9, back=.16, mark=True):
        f = ImageFont.truetype(glyphs.FONT, size)
        self.adv = f.getlength("M")
        self.w = self.adv * len(text)
        self.x = round((1080 - self.w) / 2 if x is None else x)
        self.text, self.f, self.b0, self.b1, self.size, self.y, self.colour, self.speed, self.back, self.mark = text, f, b0, b1, size, y, colour, speed, back, mark
        im = Image.new("L", (int(self.w) + 4, int(size * 1.5)))
        ImageDraw.Draw(im).text((0, int(size * 1.08)), text, font=f, fill=255, anchor="ls")
        self.im = np.asarray(im, np.float32) / 255

    def put(self, b, out):
        n = min(len(self.text), int((b - self.b0) * self.speed) + 1)
        x, y = self.x, self.y - int(self.size * 1.08)
        w = int(round(self.adv * n))
        a = self.im[:, :w]
        x0, x1 = max(0, (x - 18) // CW_ * CW_), min(1080, -(-(x + w + 18) // CW_) * CW_)
        y0, y1 = (self.y - int(self.size * .98)) // CH_ * CH_, -(-(self.y + int(self.size * .34)) // CH_) * CH_
        out[:, y0:y1, x0:x1] = (out[:, y0:y1, x0:x1] * self.back).astype(np.uint8)
        v = a[None] * np.array([self.colour[1], self.colour[2], self.colour[0]], np.float32)[:, None, None]
        q = out[:, y:y + a.shape[0], x:x + w]
        q[:] = np.clip(q * (1 - a[None]) + v, 0, 255).astype(np.uint8)
        if self.mark and (n < len(self.text) or (b - self.b0) * 2 % 1 < .5) and b - self.b0 < 1.:
            c = x + w + 4
            for p, m in zip(range(3), (self.colour[1], self.colour[2], self.colour[0])):
                out[p, self.y - int(self.size * .74):self.y + int(self.size * .06), c:min(1080, c + int(self.adv * .8))] = m


class Panel:
    """A dark window with a frame of line characters; it opens from the middle when it comes."""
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
        n = self.rows if b - self.b0 > .13 else max(2, 2 * round(self.rows / 2 * E_((b - self.b0) / .13)))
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
            if w.b0 <= b < w.b1:
                w.put(b, glyph, ink, paper, lum)

    def pixels(self, b, out):
        for l in self.lines:
            if l.b0 <= b < l.b1:
                l.put(b, out)


def beats(b0, b1, step=.25):
    return [b0 + step * j for j in range(int(round((b1 - b0) / step)))]


def word(name, b0, b1, hits, colours, **k):
    size = dict(Get=(66, 30, 47), Ready=(82, 34, 49), For=(66, 30, 47))
    if name in size:
        c, r, m = size[name]
        return Word(name, b0, b1, hits, colours, **(dict(cols=c, rows=r, mid=m, fill=name.upper(), first=.24 if name == "Ready" else .42) | k))
    return Word("JÓLABASS", b0, b1, hits, colours, **(dict(cols=84, rows=26, mid=47, fill="BASS", dim=.62, low=.42, first=.24, punch=.05) | k))


def evening(b0, step, tick):
    """The details of the evening, one after the other on the beat; then they stay to be read. tick: one drum beat."""
    pink, ice, gold, white, mint = (255, 92, 196), (120, 240, 255), (255, 205, 84), (240, 255, 250), (120, 255, 214)
    names = ["Brynjolfur", "Anthony Charles", "Dagmar", "JVNTORxTRYGVII", "Solmunde X bara marin"]
    k = dict(back=1., speed=90.)
    out = [Panel(72, 720, 39, 22, b0, pink), Line("26 December", b0 + step, 84, 834, gold, **k), Line("Tórshavn", b0 + step * 2, 84, 934, gold, **k)]
    out += [Line(n, b0 + step * (3 + j), 66, 1056 + 88 * j, white if j % 2 == 0 else ice, **k) for j, n in enumerate(names)]
    return out + [Line("Gorilla Undirgrundin", b0 + step * 8, 58, 1536, pink, **k), Line("generated by hack.fo", b0 + step * 9, 40, 1668, mint)]


def make(name, s):
    kind = os.environ.get("XMAS_SAY", "")
    if kind not in ("a", "b"):
        return None
    if name == "computer":
        calls = [61 + j / 4 for j in range(8)] + [63., 63.16, 63.28, 63.41]
        W = [word("Get", 61., 62., calls, (MINT,)), word("Ready", 62., 63., calls, (MINT,)), word("For", 63., 63.56, calls, (MINT,), fall=6.),
             word("J", 64., 66., beats(64, 66), (PINK, CYAN)),
             word("Get", 78., 78.75, [78., 78.375], (MINT,)), word("Ready", 78.75, 79.5, [78.75, 79.125], (MINT,)), word("For", 79.5, 79.92, [79.5, 79.75], (MINT,)),
             word("J", 80., 82., beats(80, 82), (PINK, CYAN))]
        last, end, stop = beats(87, 88) + [88., 89.], 84., 89.
    elif name == "comedown":
        W = [word("Get", 31., 31.25, [31., 31.125], (MINT,), fall=7.), word("Ready", 31.25, 31.5, [31.25, 31.375, 31.4375], (MINT,), fall=7.), word("For", 31.5, 31.94, [31.5, 31.75], (MINT,)),
             word("J", 32., 34., beats(32, 34), (PINK, CYAN)),
             word("Get", 47., 47.25, [47., 47.125], (MINT,)), word("Ready", 47.25, 47.75, [47.25, 47.5], (MINT,)), word("For", 47.75, 47.985, [47.75, 47.8125, 47.90625, 47.96875], (MINT,), fall=7.),
             word("J", 48., 50., beats(48, 50), (PINK, CYAN))]
        last, end, stop = beats(62, 64) + [64.], 59., 64.
    if kind == "b":                                            # the word on top, the details below it, long enough to be read
        W.append(word("J", end, 99., beats(end, stop) + [stop], (PINK, CYAN), rows=20, mid=23, dim=1., low=.62))
        return Say(W, evening(end, .25, .25), [(end, 99., .62)])
    W.append(word("J", last[0], 99., last, (PINK, CYAN), low=.62))      # the last thing one sees is the name
    return Say(W, [Line("generated by hack.fo", last[0] + .5, 42, 1330, (120, 255, 214))])
