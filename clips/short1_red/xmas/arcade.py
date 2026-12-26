"""JÓLABASS, short 1: an arcade machine's select screen over the film, in our own graffiti letters (jola.py) of red chrome whose palette runs.
The five come one after the other, each as large as the screen allows: a cursor frame snaps round the name, it stands, it bursts into pixels, and the next one is there. All of them together only at the end. Bulbs chase round the edge."""
import hashlib
import math
import os
import pickle
from functools import lru_cache
from pathlib import Path

import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont

from . import glyphs, jola
from .ctl import GX, GY

W, H = 1080, 1920
KEEP = Path(__file__).resolve().parents[3] / "engine" / "cache"
CODE = Path(jola.__file__).read_text(encoding="utf-8") + Path(__file__).read_text(encoding="utf-8").split("class Piece:")[1].split("def paint(")[0]
TAU = 2 * math.pi
MONO = str(Path(__file__).resolve().parents[2] / "common" / "xmas" / "fonts" / "DejaVuSansMono-Bold.ttf")
T_GET, T_READY, T_FOR, T_DROP, T_ALL = 62.75, 63.16, 63.5, 64., 69.
TURNS = [64.75, 65.5, 66.25, 67., 68., T_ALL]                     # when each of the five comes, and when they are all there
LEAD = .045                                                       # a name sets out this long before its beat, so that it lands on it
GONE = .060                                                       # a name bursts this long before the next one comes
MID = 1076                                                        # the middle of the space for a name


def clamp(x, a=0., b=1.):
    return min(max(x, a), b)


def ease(x, p=3.):
    return 1 - (1 - clamp(x)) ** p


def back(x, o=1.9):
    """Comes, goes a little too far, and stands."""
    x = clamp(x) - 1
    return 1 + (o + 1) * x ** 3 + o * x * x


def lerp(a, b, t):
    return a + (b - a) * t


# ==================================================================== colours
def ramp(*keys):
    t = np.linspace(0, 1, 32)
    k = np.array([v[0] for v in keys])
    return np.stack([np.interp(t, k, [v[1][c] for v in keys]) for c in range(3)], 1).astype(np.float32)


CHROME = dict(
    red=ramp((0, (255, 226, 205)), (.20, (255, 92, 62)), (.44, (255, 22, 22)), (.52, (150, 0, 12)), (.60, (214, 4, 18)), (.82, (255, 40, 22)), (1, (255, 132, 60))),
    hot=ramp((0, (255, 252, 228)), (.22, (255, 214, 92)), (.45, (255, 128, 16)), (.52, (186, 24, 4)), (.60, (240, 60, 6)), (.82, (255, 122, 14)), (1, (255, 210, 96))),
    white=ramp((0, (255, 255, 255)), (.30, (255, 238, 214)), (.46, (255, 176, 110)), (.53, (206, 40, 14)), (.62, (255, 92, 40)), (.84, (255, 196, 140)), (1, (255, 246, 226))),
    ice=ramp((0, (255, 255, 255)), (.30, (190, 250, 255)), (.48, (60, 220, 255)), (.54, (0, 96, 150)), (.64, (10, 180, 230)), (1, (190, 250, 255))),
)
RIMS = dict(run=np.array([(255, 240, 225), (255, 240, 225), (255, 150, 40), (255, 34, 20), (255, 34, 20), (255, 150, 40)], np.float32),
            plain=np.array([(255, 238, 224)] * 6, np.float32), ember=np.array([(255, 60, 22), (255, 60, 22), (255, 120, 30), (255, 200, 110), (255, 120, 30), (255, 60, 22)], np.float32))


# ==================================================================== pieces
class Piece:
    """A line of our letters with everything that belongs to it, cut out; x, y are measured from its middle."""

    def __init__(self, text, wide, tall=1., seed=3, gap=0., only=None, h=420, wild=1., block=(-.14, .18), rim=.055, line=.072, drips=0., like=None, high=None, weight=1.):
        P = 1500, 1100
        kw = dict(line=line, block=block, wide=rim, drips=drips)
        if like is None:
            fit = wide * .86 if wide else None
            for turn in range(5):
                L = jola.lay(text, h, P[0] / 2, P[1] / 2 + 150, gap=gap, wild=wild, seed=seed, fit=fit, weight=weight)
                self._tall(L, tall)
                m = jola.masks(L, P[0], P[1], **kw)
                x, y = np.flatnonzero((m["wide"] > .1).any(0)), np.flatnonzero((m["wide"] > .1).any(1))
                gw, gh = x[-1] - x[0] + 1, y[-1] - y[0] + 1
                if (not wide or abs(gw - wide) < 5) and (high is None or abs(gh - high) < 6):
                    break
                if wide:
                    fit *= wide / gw
                    if high is not None:
                        tall *= high / gh * (gw / wide)
                else:
                    h *= high / gh                                # natural proportions, only the height is given
        else:                                                     # one letter of a word, at the place it has there
            L = like.L
            m = jola.masks([L[only]], P[0], P[1], **kw)
        self.L = L
        on = m["wide"] > .02
        y, x = np.flatnonzero(on.any(1)), np.flatnonzero(on.any(0))
        self.box = x[0], y[0], x[-1] + 1, y[-1] + 1
        s = np.s_[y[0]:y[-1] + 1, x[0]:x[-1] + 1]
        self.F, self.I, self.B, self.R, self.E, self.G, self.S = (np.ascontiguousarray(m[k][s]).astype(np.float32) for k in ("fill", "line", "block", "wide", "edge", "lit", "shine"))
        self.who = np.ascontiguousarray(m["who"][s]).astype(np.int64)
        self.h, self.w = self.F.shape
        self.em = float(m["h"])
        rows = np.flatnonzero((self.F > .5).sum(1) > self.w * (.06 if only is None else .15))
        self.y0, self.y1 = (rows[0], rows[-1]) if len(rows) else (0, self.h)
        self.mid = (self.box[0] + self.box[2]) / 2, (self.box[1] + self.box[3]) / 2
        self.buf = np.zeros((self.h, self.w, 4), np.float32)

    @staticmethod
    def _tall(L, t):
        if t != 1:
            y0 = np.mean([l["mid"][1] for l in L])
            for l in L:
                for key in ("polys", "lines"):
                    l[key] = [np.stack([p[:, 0], y0 + (p[:, 1] - y0) * t], 1) for p in l[key]]
                l["mid"] = np.array((l["mid"][0], y0 + (l["mid"][1] - y0) * t))

    def paint(self, b, chrome="red", rim="run", sweep=None, light=1., lit=-1, side=(118, 0, 16), side2=(48, 0, 12), tex=.16, speed=1., hot=0., rings=.38):
        """Colours for this moment. The palette runs in steps on sixteenths, along the rim and from the edge of every letter inwards; sweep: 0..1, where the light is that runs over it; lit: the letter that lights up."""
        step = math.floor(b * 16 * speed + 1e-6)
        _paint(self.buf, self.F, self.I, self.B, self.R, self.E, self.G, self.S, self.who, signs(), CHROME[chrome], RIMS[rim], np.array(side, np.float32), np.array(side2, np.float32), float(self.y0), float(self.y1),
               int(step), -1e9 if sweep is None else sweep * (self.w + self.h * .5 + 260.) - 130., float(light), int(lit), float(tex), float(hot), float(rings), max(4., self.em * .034))
        return self.buf

    def outline(self, colour, light=1.):
        """Only its rim, as a line of light."""
        o = np.zeros((self.h, self.w, 4), np.float32)
        a = np.clip(self.R - self.B, 0, 1) * light
        o[..., 3] = a
        o[..., :3] = a[..., None] * np.array(colour, np.float32)
        return o


@lru_cache(None)
def signs():
    """What the paint is made of: the engine's own characters."""
    a = glyphs.atlas()
    use = [glyphs.index(c) for c in "#%@&$XHMW*+="]
    r = np.random.default_rng(4)
    k = r.integers(0, len(use), (16, 18))
    t = np.concatenate([np.concatenate([a[use[v]] for v in row], 1) for row in k], 0)
    return np.ascontiguousarray(t.astype(np.float32))


BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + .5) / 16


@njit(cache=True, parallel=True, fastmath=True)
def _paint(o, F, I, B, R, E, G, S, who, sign, lut, rim, side, side2, y0, y1, step, sw, light, lit, tex, hot, rings, wide):
    h, w = F.shape
    th, tw = sign.shape
    bay = BAYER
    n, m = lut.shape[0], rim.shape[0]
    for y in prange(h):
        t = (y - y0) / max(1., y1 - y0)
        for x in range(w):
            a = max(R[y, x], B[y, x])
            if a <= .004:
                for c in range(4):
                    o[y, x, c] = 0.
                continue
            q = rim[((x + y) // 46 - step) % m]
            g = max(0., 1. - abs(x + .5 * y - sw) / 120.)
            g = g * g
            u = min(1., max(0., t))
            k = (y // 12) % 2                                     # the side of the letters, in stripes
            f, i, bl = F[y, x], I[y, x], B[y, x]
            z = t * 15. + bay[(y // 4) % 4, (x // 4) % 4] * .9
            z = min(n - 1., max(0., math.floor(z) / 15. * (n - 1)))
            s = 1. - tex + tex * 1.7 * sign[y % th, x % tw]
            up = 1.32 if lit >= 0 and who[y, x] == lit else 1.
            band = (int(E[y, x] / wide) - step) % 5               # rings of colour that wander from the edge to the middle
            ring = rings if band == 0 else rings * .45 if band == 1 else 0.
            for c in range(3):
                v = q[c] * (.92 + .5 * g)
                e = (side[c] * (1 - u) + side2[c] * u) * (1.14 if k else .86) + 120. * g * (1. if c == 0 else .3)
                v += (e - v) * bl
                v += ((10. if c == 0 else 1.) - v) * i
                p = lut[int(z), c]
                p += ((255. if c == 0 else 226. if c == 1 else 170.) - p) * ring
                p *= s * (.90 + .24 * G[y, x]) * up
                p += ((255. if c == 0 else 236. if c == 1 else 196.) - p) * min(1., .95 * g + S[y, x] * .9 + hot)
                v += (p - v) * f
                o[y, x, c] = min(255., v * light) * a
            o[y, x, 3] = a


@njit(cache=True, parallel=True, fastmath=True)
def _blit(col, al, src, x0, y0, sx, sy, rot, shear, gain, op, shift, clip0, clip1):
    """A piece onto the picture: middle at x0, y0. shift: how far every row of the picture is moved to the side."""
    h, w, _ = src.shape
    HH, WW = al.shape
    c, s = math.cos(rot), math.sin(rot)
    rx, ry = w * .5 * abs(sx), h * .5 * abs(sy)
    ry2 = abs(s) * (rx + abs(shear) * ry) + abs(c) * ry + 1
    a, b = max(0, clip0, int(y0 - ry2)), min(HH, clip1, int(y0 + ry2) + 2)
    for y in prange(a, b):
        dy = y + .5 - y0
        off = shift[y]
        for x in range(WW):
            dx = x + .5 - x0 - off
            u, v = c * dx + s * dy, -s * dx + c * dy
            u = (u - shear * v) / sx + w * .5 - .5
            v = v / sy + h * .5 - .5
            i, j = math.floor(u), math.floor(v)
            if i < -1 or j < -1 or i >= w or j >= h:
                continue
            fu, fv = u - i, v - j
            r0 = r1 = r2 = r3 = 0.
            for q in range(4):
                ii, jj = i + (q & 1), j + (q >> 1)
                if 0 <= ii < w and 0 <= jj < h:
                    k = (fu if q & 1 else 1 - fu) * (fv if q >> 1 else 1 - fv)
                    r0 += k * src[jj, ii, 0]; r1 += k * src[jj, ii, 1]; r2 += k * src[jj, ii, 2]; r3 += k * src[jj, ii, 3]
            if r3 <= .003:
                continue
            r3 *= op
            g = gain * op
            col[y, x, 0] = col[y, x, 0] * (1 - r3) + r0 * g
            col[y, x, 1] = col[y, x, 1] * (1 - r3) + r1 * g
            col[y, x, 2] = col[y, x, 2] * (1 - r3) + r2 * g
            al[y, x] = al[y, x] * (1 - r3) + r3


@njit(cache=True)
def _blocks(col, al, x, y, size, rgb, op):
    HH, WW = al.shape
    for k in range(len(x)):
        s = size[k]
        if s < 1 or op[k] <= .01:
            continue
        a, b = int(x[k] - s * .5), int(y[k] - s * .5)
        n = int(s)
        for j in range(max(0, b), min(HH, b + n)):
            for i in range(max(0, a), min(WW, a + n)):
                o = op[k]
                for c in range(3):
                    col[j, i, c] = col[j, i, c] * (1 - o) + rgb[k, c] * o
                al[j, i] = al[j, i] * (1 - o) + o


@njit(cache=True, parallel=True)
def _over(out, col, al):
    for y in prange(al.shape[0]):
        for x in range(al.shape[1]):
            a = al[y, x]
            if a > 0:
                for p, c in ((0, 1), (1, 2), (2, 0)):
                    out[p, y, x] = min(255., max(0., out[p, y, x] * (1 - a) + col[y, x, c]))


class Bits:
    """A piece broken into square pixels, each with a way of its own."""

    def __init__(self, items, size=13, seed=1, power=1.):
        X, Y, C = [], [], []
        for rgba, x0, y0, s in items:
            h, w, _ = rgba.shape
            yy, xx = np.mgrid[size // 2:h:size, size // 2:w:size]
            q = rgba[yy, xx].reshape(-1, 4)
            k = q[:, 3] > .5
            X.append(((xx.ravel() - w / 2) * s + x0)[k]); Y.append(((yy.ravel() - h / 2) * s + y0)[k]); C.append(q[k, :3])
        self.x, self.y, self.c = np.concatenate(X), np.concatenate(Y), np.concatenate(C).astype(np.float32)
        r = np.random.default_rng(seed)
        n = len(self.x)
        cx, cy = self.x.mean(), self.y.mean()
        a = np.arctan2(self.y - cy, (self.x - cx) * .7) + r.normal(0, .5, n)
        v = (240 + 1150 * r.random(n) ** 1.8) * power
        self.vx, self.vy, self.s, self.r = np.cos(a) * v * 1.1, np.sin(a) * v * 1.2, size * (.7 + .7 * r.random(n)), r.random(n)

    def draw(self, page, a, long=.34, fall=900.):
        """a: bars since it broke."""
        if not 0 <= a < long:
            return
        t = a * 1.75
        q = (1 - math.exp(-3.6 * t)) / 3.6
        u = a / long
        x = np.round((self.x + self.vx * q * 1.9) / 6) * 6
        y = np.round((self.y + self.vy * q * 1.9 + fall * t * t * .6) / 6) * 6
        keep = np.clip((1.05 - u - .55 * self.r) * 4, 0, 1)
        warm = np.array([255, 70, 24], np.float32)
        c = self.c * (1 - min(1., u * 1.6)) + warm * min(1., u * 1.6) + np.array([120, 64, 20], np.float32) * math.exp(-a * 60)
        _blocks(page.col, page.al, x, y, (self.s * (1 - .55 * u)).astype(np.float32), np.minimum(c, 255).astype(np.float32), keep.astype(np.float32))

    def gather(self, page, u, frm):
        """u 0..1: the pixels come out of one place (frm) and lie down where they belong."""
        w = np.clip((u - .35 * self.r) / .65, 0, 1)
        e = 1 - (1 - w) ** 3
        x = frm[0] + (self.r - .5) * 900 * (1 - e) + (self.x - frm[0]) * e
        y = frm[1] + (self.y - frm[1]) * e
        _blocks(page.col, page.al, np.round(x / 4) * 4, np.round(y / 4) * 4, np.full(len(x), 14, np.float32), self.c, (w > 0).astype(np.float32))


def write(text, size):
    """A line in the engine's own letters: its shape 0..1 and, a little wider, its shadow."""
    f = ImageFont.truetype(MONO, size)
    p = 12
    im = Image.new("L", (int(f.getlength(text)) + 2 * p, int(size * 1.35) + 2 * p))
    sh = Image.new("L", im.size)
    ImageDraw.Draw(im).text((p, p + size), text, font=f, fill=255, anchor="ls")
    ImageDraw.Draw(sh).text((p, p + size), text, font=f, fill=255, anchor="ls", stroke_width=max(3, size // 11))
    return np.asarray(im, np.float32) / 255, np.asarray(sh, np.float32) / 255


def pitch(size):
    return ImageFont.truetype(MONO, size).getlength("M")


# ==================================================================== the bulbs round the screen
def _bulbs():
    m, nx, ny = 24, 18, 33
    x, y = np.linspace(m, W - m, nx + 1), np.linspace(m, H - m, ny + 1)
    p = [(v, m) for v in x[:-1]] + [(W - m, v) for v in y[:-1]] + [(v, H - m) for v in x[:0:-1]] + [(m, v) for v in y[:0:-1]]
    r = 30
    yy, xx = np.mgrid[-r:r, -r:r] + .5
    d = np.hypot(xx, yy)
    layers = np.clip(13.5 - d, 0, 1), np.clip(17 - d, 0, 1), np.clip(1 - d / 30, 0, 1) ** 2, np.clip(1 - np.hypot(xx + 4, yy + 5) / 5.5, 0, 1)
    return (np.round(np.array(p)).astype(int), *(v[..., None].astype(np.float32) for v in layers))


class Arcade:
    def __init__(self):
        self.col, self.al = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
        self.b = None
        self.flat = np.zeros(H, np.float32)
        self.bulb = _bulbs()
        self.bits = {}
        self.sig = write("generated by hack.fo", 25)
    # ---------------------------------------------------------------- pieces, made when they are needed
    @lru_cache(None)
    def piece(self, text, wide, tall=1., seed=3, **k):
        key = repr((text, wide, tall, seed, sorted((a, b.text if isinstance(b, Piece) else b) for a, b in k.items())))
        name = KEEP / f"piece_{hashlib.sha1((key + CODE).encode()).hexdigest()[:16]}.pkl"
        if name.exists():
            return pickle.loads(name.read_bytes())
        p = Piece(text, wide, tall, seed, **k)
        p.text = key
        tmp = name.with_suffix(f".{os.getpid()}")
        tmp.write_bytes(pickle.dumps(p, protocol=4))
        tmp.rename(name)
        return p

    @lru_cache(None)
    def parts(self, no):
        """The big piece of one of the five: (piece, x, y, chrome, rim)."""
        P = self.piece
        two = lambda a, b, m, c, r: [(P(a[0], 985, seed=a[1], high=492), 540, MID - 229, c, r), (P(b[0], 985, seed=b[1], high=492, weight=b[2]), 540, MID + 229, c, r), (P(m, None, seed=3, h=150, high=150), 540, MID - 4, c, r)]
        return [                                                  # an act is one piece, however many lines it needs: close together, one colour, one movement
            [(P("BRYNJOLFUR", 985, seed=3, high=690, weight=.9), 540, MID, "hot", "run")],
            [(P("ANTHONY", 985, seed=5, high=500), 540, MID - 225, "white", "ember"), (P("CHARLES", 985, seed=4, high=500), 540, MID + 225, "white", "ember")],
            [(P("DAGMAR", 985, seed=6, high=750), 540, MID, "red", "run")],
            two(("JVNTOR", 3), ("TRYGVII", 5, 1.), "x", "hot", "ember"),
            two(("SOLMUNDE", 4), ("BARA MARIN", 7, .9), "X", "white", "run"),
        ][no]

    # ---------------------------------------------------------------- tools
    def put(self, rgba, x, y, sx=1., sy=None, rot=0., shear=0., gain=1., op=1., shift=None, clip=(0, H)):
        sy = sx if sy is None else sy
        if op > .004 and abs(sx) > .002 and abs(sy) > .002:
            _blit(self.col, self.al, rgba, float(x), float(y), float(sx), float(sy), float(rot), float(shear), float(gain), float(op), self.flat if shift is None else shift.astype(np.float32), int(clip[0]), int(clip[1]))

    def rect(self, x0, y0, x1, y1, c, a):
        x0, y0, x1, y1 = max(0, int(round(x0))), max(0, int(round(y0))), min(W, int(round(x1))), min(H, int(round(y1)))
        if x1 > x0 and y1 > y0 and a > 0:
            s = np.s_[y0:y1, x0:x1]
            self.col[s] = self.col[s] * (1 - a) + np.array(c, np.float32) * a
            self.al[s] = self.al[s] * (1 - a) + a

    def stamp(self, m, x, y, c, a=1.):
        """A shape (0..1) in one colour, its upper left corner at x, y."""
        x, y = int(round(x)), int(round(y))
        h, w = m.shape[:2]
        X0, Y0, X1, Y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
        if X1 <= X0 or Y1 <= Y0 or a <= .004:
            return
        s = np.s_[Y0:Y1, X0:X1]
        q = m[Y0 - y:Y1 - y, X0 - x:X1 - x] * a
        self.al[s] = self.al[s] * (1 - q) + q
        q = q[..., None]
        self.col[s] = self.col[s] * (1 - q) + np.asarray(c, np.float32) * q

    def broken(self, key, items, **k):
        if key not in self.bits:
            self.bits[key] = Bits(items(), **k)
        return self.bits[key]

    def tunnel(self, p, x, y, sx, sy, b, n=7, step=.17, twist=.05, power=1., speed=16., cols=((255, 40, 16), (255, 130, 24), (255, 230, 200), (255, 130, 24))):
        """Its outline again and again, larger and larger, coming at us."""
        f = b * speed
        ph = f - math.floor(f)
        for k in range(n, 0, -1):
            u = k - 1 + ph
            z = (1 + step) ** (u + .25)
            c = cols[(math.floor(f) - k) % len(cols)]
            self.put(p.outline(c), x, y, sx * z, sy * z, rot=twist * u, op=power * clamp(1.05 - u / n) ** 1.3)

    # ---------------------------------------------------------------- Get, Ready, For
    def get(self, b):
        a = b - T_GET
        if not -.03 <= a < T_READY - T_GET + .02:
            return
        p = self.piece("GET", 960, 1.45, 3, drips=.35)
        x, y = 540, 880
        u = ease((a + .03) / .055, 2)
        z = lerp(3.4, 1., u) if a < .03 else 1. + .05 * a / .4 - .10 * math.exp(-a * 26) * math.cos(a * 60)
        out = clamp((a - .345) / .075)
        z *= 1 + 3.2 * out ** 2
        hit = math.exp(-abs(a - .25) * 30) if a >= .25 else 0.
        if a > .0:
            self.tunnel(p, x, y, z, z, b, n=8, step=.16, twist=.055 * (1 + a), power=min(1., a * 14) * (1 - out))
        sh = None
        if a < .07 or hit > .05:                                  # torn into strips on the hits
            r = np.random.default_rng(int(b * 64))
            sh = np.repeat(r.normal(0, 90 * max(hit, 1 - max(a, 0) / .07 if a < .07 else 0), H // 60 + 1), 60)[:H]
            self.put(p.outline((40, 220, 255)), x + 26, y, z, op=.8, shift=sh)
            self.put(p.outline((255, 30, 20)), x - 26, y, z, op=.8, shift=sh)
        g = p.paint(b, "white" if int(b * 16) % 4 == 1 else "hot", "run", sweep=(a * 4) % 1, hot=.35 * hit)
        self.put(g, x, y, z, rot=-.05 + .05 * u, op=1 - out ** 3, shift=sh)

    def ready(self, b):
        a = b - T_READY
        if not -.02 <= a < T_FOR - T_READY + .03:
            return
        whole = self.piece("READY", 1010, 1.75, 4, gap=7.)
        hits = [0., .12, .25]
        j = max(k for k in range(3) if a >= hits[k] - .021 or k == 0)
        v = max(0., a - hits[j])
        out = clamp((a - (T_FOR - T_READY - .035)) / .06)
        chrome = ("hot", "red", "white")
        for k in (0, 4, 2, 3, 1):
            p = self.piece("READY", 1010, 1.75, 4, gap=7., only=k, like=whole)
            t0 = k * .017
            u = clamp((a - t0 + .02) / .035)
            if u <= 0:
                continue
            r = np.random.default_rng(40 + 7 * j + k)
            hop = math.exp(-v * 24) if j else 0.
            dx, dy = p.mid[0] - whole.mid[0], p.mid[1] - whole.mid[1]
            side = 1 if (k + j) % 2 else -1
            wave = math.sin(b * TAU * 6 + k * 1.3)
            sy = 1 + .10 * wave + .40 * hop
            sx = 1 - .10 * hop
            z = lerp(4.5, 1., ease(u, 2))
            X, Y = 540 + dx * lerp(1.6, 1, ease(u, 2)), 880 + dy + side * (70 * hop + 6) + 900 * out ** 2 * side
            g = p.paint(b + k * .11, chrome[(k + j) % 3], "run", sweep=(v * 3.2 + k * .1) % 1, hot=.5 * math.exp(-max(0, a - t0) * 40))
            if hop > .08:
                self.put(p.outline((40, 220, 255)), X + 40 * hop, Y, sx * z * 1.04, sy * z * 1.04, op=.7)
                self.put(p.outline((255, 60, 20)), X - 40 * hop, Y + 30 * hop, sx * z * 1.08, sy * z * 1.08, op=.7)
            self.put(g, X, Y, sx * z, sy * z, rot=(r.random() - .5) * .5 * hop + (1 - u) * side * .8 + .03 * wave, op=min(1., u * 2.5))
        for k in range(5):                                        # where a letter lands, pixels fly
            p = self.piece("READY", 1010, 1.75, 4, gap=7., only=k, like=whole)
            q = self.broken(("ready", k), lambda: [(p.paint(63.2, "hot"), 540 + p.mid[0] - whole.mid[0], 880 + p.mid[1] - whole.mid[1], 1.)], size=36, seed=k, power=1.7)
            q.draw(self, a - k * .017 - .015, .13)

    def for_(self, b):
        a = b - T_FOR
        if not -.02 <= a < .5:
            return
        p = self.piece("FOR", 960, 1.45, 3, drips=.55)
        x, y = 540, 880
        u = ease((a + .02) / .13, 3)
        rows = np.arange(H)
        band = ((rows // 38) % 2) * 2 - 1
        off = band * 1250 * (1 - u) + np.sin(rows * .013 + b * 40) * (16 + 60 * (1 - u)) * clamp(1 - (a - .30) * 6) + np.sin(rows * .041 - b * 66) * 5
        shut = clamp((a - .385) / .085)                           # like an old tube that is switched off: to a line, to a point, dark
        sy, sx = lerp(1. + .10 * a, .012, ease(shut, 2.2)), 1. + .10 * a + .25 * shut
        if a > .45:
            q = clamp((a - .45) / .045)
            self.rect(540 - 420 * (1 - q) - 14, y - 12, 540 + 420 * (1 - q) + 14, y + 12, (255, 90, 30), .5)
            self.rect(540 - 560 * (1 - q) - 6, y - 5, 540 + 560 * (1 - q) + 6, y + 5, (255, 225, 200), 1.)
            return
        if a > .10 and shut < .6:
            for k in range(5, 0, -1):                             # it pulls its own echo behind it, up and down
                e = k * 46 * (1 + .5 * math.sin(b * 20)) * clamp((a - .1) * 8)
                c = ((255, 34, 16), (255, 120, 24), (120, 0, 14))[(k + int(b * 16)) % 3]
                for s in (-1, 1):
                    self.put(p.outline(c), x, y + s * e, sx * (1 - .03 * k), sy, op=.75 - .12 * k, shift=off * (1 + .5 * k))
        g = p.paint(b, "red" if int(b * 8) % 2 else "hot", "run", sweep=clamp((a - .12) * 4.5), hot=.9 * shut)
        self.put(g, x, y, sx, sy, shift=off)

    # ---------------------------------------------------------------- JÓLABASS, the date, the place, the house: they never leave again
    def heads(self, b):
        go, end = ease((b - TURNS[0] + .03) / .10, 3), ease((b - T_ALL + .02) / .10, 3)
        J = self.piece("JÓLABASS", 1016, seed=9, high=400)
        D = self.piece("26 DECEMBER", 980, seed=4, high=225, rim=.05)
        T = self.piece("TÓRSHAVN", 760, seed=4, high=215, rim=.05)
        G = self.piece("GORILLA UNDIRGRUNDIN", 800, seed=3, high=100, gap=3, wild=.5, h=140, rim=.06, line=.08, weight=.85)
        way = lambda a, h, z: [lerp(lerp(p, q, go), v, end) for p, q, v in zip(a, h, z)]
        a = b - T_DROP
        x, y, z = way((540, 610, 1.), (540, 288, .85), (540, 288, .85))
        slam = back(a / .06, 2.6) if a < .06 else 1.
        z *= max(.03, slam) * (1 + .02 * math.sin(max(0, a - .06) * 3) * (1 - go))
        hit = math.exp(-a * 26) + (.6 * math.exp(-(b - T_ALL) * 26) if b >= T_ALL else 0.)
        if a < .5:
            self.tunnel(J, x, y, z, z, b, n=6, step=.19, twist=0., power=clamp(1.2 - a * 2.6))
        sweep = (b * 2 - .24) % 1 if go < .5 or end > .5 else (b * 1.) % 1 * 2
        self.put(J.paint(b, "red", "run", sweep=sweep if sweep < 1 else None, hot=.8 * hit, lit=int((b - T_ALL) * 16) % 24 if end >= 1 else -1), x, y, z, z * (1 - .12 * go))
        for p, big, head, last, t0, side, chrome in ((D, (540, 960, 1.), (343, 514, .602), (343, 514, .602), .03, 1, "white"), (T, (540, 1215, 1.), (842, 514, .507), (842, 514, .507), .10, -1, "hot"),
                                                     (G, (540, 1415, 1.), (540, 1612, .84), (540, 1612, .84), .25, 1, "white")):
            if a < t0:
                continue
            u = back((a - t0) / .10, 1.4)
            x, y, z = way(big, head, last)
            x += side * 1100 * (1 - u)
            sweep = (b + (.1 if side > 0 else .5) + (.3 if p is G else 0)) % 1 * 1.6
            g = p.paint(b, chrome, "ember", sweep=sweep if sweep < 1 else None, tex=.10 if p is not G else 0., rings=.30 if p is not G else 0.)
            for k in range(3, 0, -1):
                if abs(1 - u) > .02:
                    self.put(g, x + side * 90 * k * abs(1 - u) * 3, y, z, op=.28)
            self.put(g, x, y, z)
        if b >= 65.5:                                             # quietly, who made it
            m, sh = self.sig
            k = clamp((b - 65.5) / .4)
            self.stamp(sh, W - 54 - m.shape[1], 1680, (12, 0, 3), .8 * k)
            self.stamp(m, W - 54 - m.shape[1], 1680, (255, 186, 150), .85 * k)

    # ---------------------------------------------------------------- the five
    def bounds(self, n):
        """What the cursor closes round: x, y of the middle, half the width, half the height."""
        P = self.parts(n)
        x0, x1 = min(x - p.w / 2 for p, x, *_ in P), max(x + p.w / 2 for p, x, *_ in P)
        y0, y1 = min(y - p.h / 2 for p, x, y, *_ in P), max(y + p.h / 2 for p, x, y, *_ in P)
        return 540., (y0 + y1) / 2, 494., (y1 - y0) / 2 + 14

    def turn(self, b):
        n = -1
        for k in range(5):
            if b >= TURNS[k] - LEAD:
                n = k
        return n if b < T_ALL else 5

    def show(self, b):
        n = self.turn(b)
        for k in (n - 1, n):                                      # the one that has just burst, and the one that is there
            if 0 <= k < 5 and b > TURNS[k + 1] - GONE:
                P = self.parts(k)
                self.broken(("show", k), lambda: [(p.paint(TURNS[k + 1], c, r).copy(), x, y, 1.03) for p, x, y, c, r in P], size=16, seed=k, power=1.25).draw(self, b - TURNS[k + 1] + GONE, .25)
        if not 0 <= n < 5 or b >= TURNS[n + 1] - GONE:
            return
        a = b - TURNS[n] + LEAD
        P = self.parts(n)
        L = .09
        u = clamp(a / L)
        e = ease(u, 3)
        first = 0
        total = sum(len(p.L) for p, *_ in P)
        light = int((a - .16) * 24) % (total + 6) if a > .16 else -99      # a light that runs from letter to letter
        grow = 1 + .03 * a
        if u >= 1:
            for p, x, y, c, r in P[:2]:                           # its outline runs out of it, to the edge of the screen
                self.tunnel(p, x, y, grow, grow, b, n=4, step=.13, twist=0., power=.42 * clamp((a - L) * 12), speed=8.)
        if n == 2 and u < 1:                                      # pixels that find each other
            p, x, y, c, r = P[0]
            self.broken("come2", lambda: [(p.paint(TURNS[n], c, r).copy(), x, y, 1.)], size=16).gather(self, u, (540, MID))
        def pose(u, a):
            """Where the whole act is: moved to the side, scale, turn, strips. All its lines alike."""
            e = ease(u, 3)
            if n == 0:                                            # out of the depth
                return 0., lerp(.08, 1., back(u, 1.6)) * grow, 0., None
            if n == 1:                                            # it drives in from the left
                return -1150 * (1 - e), grow, 0., None
            if n == 3:                                            # it comes down on the screen like a stamp
                hit = math.exp(-max(0, a - L) * 28) * (u >= 1)
                return 0., (lerp(2.3, 1., u ** 1.4) - .05 * hit) * grow, .30 * (1 - u) ** 1.5, None
            if n == 4:                                            # strip by strip
                return 0., grow, 0., (((np.arange(H) // 30) % 2) * 2 - 1) * 1150 * (1 - ease(u, 2.4))
            return 0., grow, 0., None

        def place(g, x, y, pos, op=1.):
            dx, z, rot, sh = pos
            X, Y = (x - 540) * z, (y - MID) * z
            self.put(g, 540 + dx + X * math.cos(rot) - Y * math.sin(rot), MID + X * math.sin(rot) + Y * math.cos(rot), z, rot=rot, shift=sh, op=op)

        if n == 3 and a > L:                                      # where it lands, pixels fly
            self.broken("stamp", lambda: [(p.paint(TURNS[n], "white", "plain").copy(), x, y, 1.12) for p, x, y, c, r in P], size=30, power=1.9, seed=12).draw(self, a - L, .20, fall=300.)
        if not (n == 2 and u < 1):
            quarter = (a * 4) % 1
            G = []
            for p, x, y, c, r in P:
                G.append((p.paint(b, c, r, sweep=quarter * 1.5 if quarter < .66 and a > .1 else None, hot=.55 * math.exp(-max(0., a - L) * 34) if u >= 1 else .35, lit=light - first if light >= first else -1), x, y))
                first += len(p.L)
            if u < 1 and n in (0, 1, 3):
                for q in range(4, 0, -1):                         # what it leaves behind on its way
                    for g, x, y in G:
                        place(g, x, y, pose(clamp(u - .13 * q), a), .26 * (1 - q / 6))
            for g, x, y in G:
                place(g, x, y, pose(u, a), min(1., u * 3) if n == 3 else 1.)
        self.cursor(b, n, a)

    def cursor(self, b, n, a):
        """The frame: it snaps from the last name to this one and closes round it; on every beat it breathes once."""
        now = np.array(self.bounds(n))
        was = np.array(self.bounds(n - 1)) if n else np.array((540., 610., 494., 220.))
        c = (255, 255, 255) if int(b * 8) % 2 else (90, 232, 255)
        x, y, ex, ey = lerp(was, now, ease(a / .06))
        k = .8 * math.exp(-a * 30) + .16 * math.exp(-((a * 4) % 1) * 5)
        for q in range(3, 0, -1):
            if a < .07:
                X, Y, A, B_ = lerp(was, now, ease((a - .012 * q) / .06))
                self.frame(X, Y, A, B_, 120, 8, (255, 90, 30), .5 - .12 * q)
        self.frame(x, y, ex + 10 * k, ey + 44 * k, 128, 15, (18, 0, 4), .8)
        self.frame(x, y, ex + 10 * k - 3, ey + 44 * k - 3, 122, 9, c, 1.)

    def all(self, b):
        """Everybody, once: line by line, and then the cursor runs through them on the beat."""
        if b < T_ALL:
            return
        ROWS = [("BRYNJOLFUR", "hot"), ("ANTHONY CHARLES", "white"), ("DAGMAR", "hot"), ("JVNTORxTRYGVII", "white"), ("SOLMUNDE", "hot"), ("X BARA MARIN", "hot")]
        a = b - T_ALL
        y = [680, 842, 1004, 1166, 1328, 1446]                    # clear air between the acts, the last two lines belong together
        k = int((a - .5) * 8 + 1e-6) if a >= .5 else -1
        at = [(0,), (1,), (2,), (3,), (4, 5)][k % 5] if k >= 0 else ()
        for j, (n, c) in enumerate(ROWS):
            t0 = .03 + min(j, 4) / 16                             # the last two lines are one act and come in together
            if a < t0:
                continue
            p = self.piece(n, None if len(n) < 14 else 990, seed=3 + j, h=100, high=128, gap=3, wild=.6, rim=.05, line=.075, weight=.9)
            u = back((a - t0) / .08, 1.4)
            on = j in at
            v = .20 * math.exp(-((a - .5) * 8 % 1) * 3) if on else 0.
            sweep = (a * 2 - j * .08) % 1 * 1.4
            g = p.paint(b, "white" if on else c, "plain" if on else "ember", sweep=sweep if sweep < 1 else None, tex=0., rings=0., hot=.7 * math.exp(-(a - t0) * 40) + v)
            self.put(g, 540 + (1 if min(j, 4) % 2 else -1) * 1100 * (1 - u), y[j], 1.0 + .2 * v)

    def frame(self, x, y, ex, ey, arm, t, c, a):
        """Four corners round a middle; arm: how long they are."""
        ay = min(arm, ey) * .7
        for sx in (-1, 1):
            for sy in (-1, 1):
                X, Y = x + sx * ex, y + sy * ey
                self.rect(min(X, X - sx * arm), min(Y, Y - sy * t), max(X, X - sx * arm), max(Y, Y - sy * t), c, a)
                self.rect(min(X, X - sx * t), min(Y, Y - sy * ay), max(X, X - sx * t), max(Y, Y - sy * ay), c, a)

    def lamps(self, b):
        P, disc, ring, glow, shine = self.bulb
        full = b >= T_DROP
        k = math.floor(b * (16 if full else 8) + 1e-6)
        for i, (x, y) in enumerate(P):
            j = (i - k) % 3 if b < T_ALL else (i // 3 - k) % 2 * 2
            on = (1., .42, .12)[j] if full else (.62, .20, .08)[j]
            c = np.array((255, 214, 150) if j == 0 and (i // 6) % 2 else (255, 64, 26), np.float32)
            s = np.s_[max(0, y - 30):min(H, y + 30), max(0, x - 30):min(W, x + 30)]
            q = np.s_[s[0].start - y + 30:s[0].stop - y + 30, s[1].start - x + 30:s[1].stop - x + 30]
            self.col[s] = self.col[s] * (1 - ring[q]) + (glow[q] * .55 * on + ring[q] * .10) * c
            self.al[s] = np.maximum(self.al[s] * (1 - ring[q][..., 0]) + ring[q][..., 0], glow[q][..., 0] * .25 * on)
            self.col[s] = self.col[s] * (1 - disc[q]) + disc[q] * np.minimum(255, c * (.16 + .95 * on) + 235 * shine[q] * (.25 + .75 * on))

    # ---------------------------------------------------------------- all of it
    def compose(self, b):
        if self.b == b:
            return
        self.b = b
        self.col[:] = 0
        self.al[:] = 0
        self.get(b)
        self.for_(b)
        self.ready(b)
        if b >= T_DROP:
            if b < 64.5:                                          # the point it all comes out of
                p = self.piece("JÓLABASS", 1016, seed=9, high=400)
                self.broken("drop", lambda: [(p.paint(64., "hot").copy(), 540, 800, 1.)], size=16, seed=9, power=2.1).draw(self, b - T_DROP, .42, fall=500.)
            self.show(b)
            self.all(b)
            self.heads(b)
        self.lamps(b)

    def cells(self, b, glyph, ink, paper, lum):
        self.compose(b)
        a = self.al.reshape(GY, H // GY, GX, W // GX).mean((1, 3))
        c = self.col.reshape(GY, H // GY, GX, W // GX, 3).mean((1, 3)) / 255.
        e = np.clip(a, 0, 1)
        for r in (2, 3, 4):                                       # it gets dark round the letters
            for ax in (0, 1):
                k = np.cumsum(np.pad(e, [(r + 1, r) if v == ax else (0, 0) for v in (0, 1)], mode="edge"), ax)
                n = k.shape[ax]
                e = (np.take(k, range(2 * r + 1, n), ax) - np.take(k, range(0, n - 2 * r - 1), ax)) / (2 * r + 1)
        dark = (1. - .68 * np.clip(e * 1.7, 0, 1))[..., None].astype(np.float32)
        dark *= 1 - .34 * ease((b - T_ALL) / .25) if b > T_ALL else 1.      # and behind the line-up it is night
        ink *= dark
        paper *= dark
        lum *= dark
        np.maximum(lum, (c * .30).astype(np.float32), out=lum)

    def pixels(self, b, out):
        self.compose(b)
        _over(out, self.col, self.al)


def make(name, score):
    return Arcade()
