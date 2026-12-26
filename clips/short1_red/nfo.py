"""jolabass_short2_nfo_purple: Tórshavn as one page of ANSI art, every DJ as a scene logo.   python nfo.py film out.mp4 | python nfo.py stills out.png bar bar ..."""
import math, os, subprocess, sys, time
from functools import lru_cache
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont
from xmas import jola

B0, B1, DROP, FPS = 62.25, 73.0, 64., 30
W, H, C = 1080, 1920, 8                                       # a cell is 8 x 16, half a cell 8 x 8
GX, GY = W // C, H // C
TAU = 2 * math.pi
KICKS = [b + k / 16 for b in range(64, 73) for k in (0, 2, 10)]
SNARES = [b + k / 16 for b in range(64, 73) for k in (4, 12)]
DJS = ["Brynjolfur", "Anthony Charles", "Dagmar", "JVNTORxTRYGVII", "Solmunde X bara marin"]
#         night    ...                                                                    light
RAMPS = np.array([
    [(5, 2, 13), (26, 10, 66), (74, 30, 160), (142, 84, 246), (234, 214, 255)],           # 0 town
    [(8, 1, 13), (62, 6, 66), (164, 18, 140), (250, 84, 206), (255, 226, 246)],           # 1 the red houses
    [(38, 8, 96), (98, 26, 214), (160, 72, 255), (214, 156, 255), (255, 250, 255)],       # 2 letters
    [(12, 3, 30), (34, 8, 84), (62, 16, 142), (92, 32, 196), (130, 60, 235)],             # 3 their 3D block
    [(60, 4, 70), (170, 14, 150), (246, 44, 196), (255, 128, 226), (255, 246, 252)],      # 4 letters, hot
    [(6, 2, 14), (6, 2, 14), (6, 2, 14), (6, 2, 14), (6, 2, 14)],                         # 5 outline
    [(30, 10, 70), (110, 70, 190), (190, 160, 250), (236, 224, 255), (255, 255, 255)],    # 6 rim
], np.float32)


def sm(x):
    x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def dying(b, hits, fall=9.):
    q = [h for h in hits if h <= b + 1e-6]
    return math.exp(-(b - q[-1]) * fall) if q else 0.


# ---------------------------------------------------------------- the town
_S = {}


def score():
    if not _S:
        from xmas import show
        c = show.Clip("bareup", "trip", 60)
        _S["s"], _S["c"] = c.score, c
    return _S["s"]


def eye(b):
    from xmas import clips_jola as J
    if "e" not in _S:
        _S["e"] = J.way(B0, B1, (B0 - .5, (212., 50., 226.), (46., 9., 22.), 16.2, .665), (B0, (205., 46., 217.), (46., 9., 22.), 16.2, .665), (DROP, (186., 36., 190.), (48., 9., 26.), 16.2, .665),
                        (66., (172., 27., 160.), (50., 9.5, 30.), 16.6, .70), (69., (162., 19., 124.), (54., 10., 34.), 17.6, .735), (71.5, (152., 15., 96.), (57., 10.5, 34.), 18.6, .75), (B1, (148., 13., 82.), (58., 10.5, 33.), 19., .75), (B1 + .5, (147., 12.6, 77.), (58., 10.5, 33.), 19., .75))
    return _S["e"](b)


@njit(cache=True, parallel=True)
def _town(a, m, z, R, V, k, hot):
    for y in prange(R.shape[0]):
        for x in range(R.shape[1]):
            l = r = t = 0.
            big = 0.
            sky = 0
            for j in range(4):
                for i in range(4):
                    p = a[y * 4 + j, x * 4 + i]
                    q = .30 * p[0] + .50 * p[1] + .30 * p[2]
                    l += q; t += p[0] + p[1] + p[2] + 1e-6; r += p[0] - .5 * (p[1] + p[2])
                    big = max(big, q)
                    sky += m[y * 4 + j, x * 4 + i] == 0
            f = .42 * math.exp(-z[y * 4 + 2, x * 4 + 2] / 260.)     # near windows shine, far lights melt into one another
            l = (1 - f) * l / 16 + f * big
            v = 1 - math.exp(-k * l)
            R[y, x] = 1 if r / t > .22 and l < 1.6 else 0
            V[y, x] = v * 4.
            if sky > 8:
                R[y, x] = -1


@njit(cache=True, parallel=True)
def _sky(R, V, t, power):
    """Northern lights in columns of blocks."""
    H, W = R.shape
    for x in prange(W):
        u = x / W
        for n in range(2):
            foot = (62 if n == 0 else 40) + 13 * math.sin(3.1 * u + .45 * t + n * 2.2) + 6 * math.sin(8.3 * u - .7 * t + n)
            ray = .62 + .38 * math.sin(41 * u + 2.1 * t + 3 * math.sin(6 * u + .4 * t)) * math.sin(17 * u - 1.1 * t + n)
            for y in range(H):
                if R[y, x] >= 0 and not (R[y, x] == 7):
                    continue
                d = foot - y
                g = math.exp(-d / (26. * ray + 6)) if d > 0 else math.exp(d / 2.2)
                if R[y, x] < 0:
                    R[y, x] = 7; V[y, x] = 0.
                V[y, x] += 2.5 * power * ray * g * (1. if n == 0 else .6)
    for y in prange(H):
        for x in range(W):
            if R[y, x] == 7:
                R[y, x] = 0


# ---------------------------------------------------------------- letters as blocks
@njit(cache=True)
def _down(a, n=8):
    h, w = a.shape[0] // n, a.shape[1] // n
    out = np.zeros((h, w), np.float32)
    for y in range(h):
        for x in range(w):
            s = 0.
            for j in range(n):
                for i in range(n):
                    s += a[y * n + j, x * n + i]
            out[y, x] = s / n ** 2
    return out


STYLE = dict(chrome=0, bands=1, slant=2, fade=3, split=4)


@njit(cache=True)
def _letters(R, V, y0, fill, line, block, wide, edge, lit, shine, style, t, h, top, ramp, dark, load, light, n0=8):
    """load: how many cells of the piece have come over the line yet (from the top, left to right)."""
    gh, gw = fill.shape
    for y in range(gh):
        Y = y + y0
        if not 0 <= Y < R.shape[0]:
            continue
        for x in range(gw):
            if wide[y, x] < .4 and block[y, x] < .4:
                continue
            n = (y // 2) * gw + x
            if n > load:
                continue
            fresh = max(0., 1 - (load - n) / (gw * 3.)) if load < 1e8 else 0.
            u = (Y * n0 - top) / h
            if fill[y, x] > .45:
                e = edge[y, x] / h
                if style == 0:                                 # chrome: sky, horizon, ground
                    v = 1.3 + 3. * u / .52 if u < .52 else .3 + 2.9 * (u - .52) / .48
                elif style == 1:                               # contour lines that run inwards
                    v = 1.2 + 2.6 * (.5 + .5 * math.cos(e * 95. - t * 7.))
                elif style == 2:                               # slanting light
                    v = 1.1 + 2.7 * (.5 + .5 * math.sin((x * .9 + y * .9) * .42 - t * 7.))
                elif style == 3:                               # from white down to deep violet
                    v = 4.1 - 3.6 * u
                else:                                          # dark core, light rim
                    v = 3.9 - e * 34. + .8 * math.sin(u * 9 - t * 5)
                if y > 0 and x > 0 and fill[y - 1, x] <= .45 and fill[y, x - 1] <= .45:
                    v = 5.
                elif n0 == 8 and (x * 7 + (y // 2) * 13) % 11 == 0 and e < .05 and lit[y, x] > .3:
                    v = 5.
                if u > .80 and style != 0:
                    v = max(min(v, 1.1), v - 5. * (u - .80) * (1 + ((x * 5) % 3) * .5))
                v = min(4., max(.35, v + .9 * lit[y, x] * max(0., 1 - e * 16) + 1.5 * shine[y, x]))
                r = ramp
            elif line[y, x] > .45:
                r, v = 5, 0.
            elif block[y, x] > .45:
                r, v = 3, max(0., 3.2 - 2.8 * max(0., u - .15)) + .5 * math.sin((x + y) * .8)
            else:
                r, v = 6, 3.
            if r != 5:
                v = v * light * dark + 4 * fresh
                if fresh > .75:
                    r = 6
            R[Y, x] = r
            V[Y, x] = min(4., max(0., v))


def crumbs(R, V, x0, y0, x1, y1, b, a0, n=46, seed=1):
    """Loose blocks round a logo: they fly off with the blow and hang there."""
    r = np.random.default_rng(seed)
    q = r.random((n, 5))
    ang = q[:, 0] * TAU
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    out_ = 1 + (.10 + .34 * q[:, 1]) * (1 - math.exp(-max(0., b - a0) * 7))
    c, s = np.cos(ang), np.sin(ang)
    k = np.minimum(1 / np.maximum(np.abs(c), 1e-3), 1 / np.maximum(np.abs(s), 1e-3)) * .55 + .45
    X, Y = ((cx + c * rx * out_ * k) / C).astype(int), ((cy + s * ry * out_ * k + 30 * (b - a0)) / C).astype(int)
    for j in range(n):
        w = 1 + int(q[j, 2] * 3)
        h = 1 + (q[j, 3] > .7)
        y, x = Y[j], X[j]
        if 0 <= y < GY - 2 and 0 <= x < GX - 4:
            R[y:y + h, x:x + w] = 4 if q[j, 4] > .6 else 2
            V[y:y + h, x:x + w] = (1. + 2.6 * q[j, 4]) * max(0., 1 - (b - a0) * .5)


DOTS = np.zeros((5, 4, 4), np.float32)                         # ░ ▒ ▓ as the old card drew them: dots of 2 x 2
DOTS[1][[0, 2], [0, 2]] = 1; DOTS[1][[1, 3], [2, 0]] = 0
DOTS[1] = np.array([(1, 0, 0, 0), (0, 0, 1, 0), (1, 0, 0, 0), (0, 0, 1, 0)])
DOTS[2] = np.array([(1, 0, 1, 0), (0, 1, 0, 1), (1, 0, 1, 0), (0, 1, 0, 1)])
DOTS[3] = np.array([(0, 1, 1, 1), (1, 1, 0, 1), (0, 1, 1, 1), (1, 1, 0, 1)])
DOTS[4] = 1


@njit(cache=True, parallel=True)
def _press(R, V, ramps, dots, out, n=8):
    """Blocks to dots. out: 3 x H x W, G B R. Where R is below 0 the picture stays."""
    for y in prange(R.shape[0]):
        for x in range(R.shape[1]):
            if R[y, x] < 0:
                continue
            v = min(3.999, max(0., V[y, x]))
            i = int(v)
            q = int((v - i) * 4 + .5)
            a, b = ramps[R[y, x], i], ramps[R[y, x], i + 1]
            for j in range(n):
                for k in range(n):
                    d = dots[q, ((y * n + j) // 2) % 4, ((x * n + k) // 2) % 4]
                    for c, o in ((0, 2), (1, 0), (2, 1)):
                        out[o, y * n + j, x * n + k] = np.uint8(a[c] + (b[c] - a[c]) * d)


def blade(x, y, dx, dy, w0, w1=0., n=7, bend=0.):
    """A long tapering blade, bent like a wing."""
    p = [np.array((x + dx * v, y + dy * v + bend * v * v)) for v in np.linspace(0, 1, n)]
    out = []
    for i in range(n - 1):
        a, b = w0 + (w1 - w0) * (i / (n - 1)) ** .8, w0 + (w1 - w0) * ((i + 1) / (n - 1)) ** .8
        out.append(np.array([p[i] + (0, -a / 2), p[i + 1] + (0, -b / 2), p[i + 1] + (0, b / 2), p[i] + (0, a / 2)]))
    return out


def wings(L, h, kind=0, reach=1.):
    """What makes a scene logo of a word: blades that grow out of its first and its last letter and one that runs along under it."""
    q = np.concatenate([p for l in L for p in l["polys"]])
    x0, y0 = q.min(0); x1, y1 = q.max(0)
    base = np.median([l["mid"][1] for l in L]) + h * .5
    out = []
    w = x1 - x0
    if kind == 0:
        out += blade(x0 + w * .30, base + h * .24, -w * .42 * reach, h * .02, h * .17, 0, bend=-h * .26)
        out += blade(x1 - w * .30, base + h * .24, w * .42 * reach, h * .02, h * .17, 0, bend=-h * .26)
        out += blade(x0 + w * .40, base + h * .26, w * .20, 0, h * .10, h * .10)
    elif kind == 1:
        out += blade(x0 + w * .02, base + h * .22, w * 1.02, h * .02, h * .24, 0, bend=-h * .10)
        out += blade(x0 + w * .14, y0 - h * .02, -w * .22, h * .10, h * .14, 0, bend=h * .26)
    else:
        out += blade(x1 - w * .05, base + h * .20, -w * 1.02, h * .04, h * .24, 0, bend=-h * .10)
        out += blade(x1 - w * .16, y0 + h * .02, w * .24, h * .08, h * .14, 0, bend=h * .26)
    ins = dict(ch="~", polys=out, lines=[], mid=np.array(((x0 + x1) / 2, base)), k=h / 100, h=h, w=w * 100 / h, i=-1)
    return [ins] + L


@lru_cache(64)
def _piece(text, h, y, fit, tall, kind, wild, x, line, block):
    n = len(text)
    L = jola.lay(text, h, x, y, fit=fit, wild=wild, gap=-1. if n < 8 else 1.5, weight=1. if n < 7 else .92 if n < 9 else .80)
    k = np.median([l["k"] for l in L]) * 100
    if tall:                                                   # as high as asked, however narrow it had to become
        for l in L:
            S = np.array((1., h / k))
            l["polys"] = [(p - (0, y)) * S + (0, y) for p in l["polys"]]
            l["mid"] = (l["mid"] - (0, y)) * S + (0, y)
    if kind is not None:
        L = wings(L, h if tall else k, kind)
    return L


def put(R, V, text, h, y, t, style="chrome", ramp=2, fit=960, tall=False, kind=None, wild=1., x=548., move=None, load=1e9, light=1., line=.075, block=(-.13, .17), wide=.05, drips=0., dark=1., whole=False, n=8, weight=None):
    """One word as a scene logo. y: base line in dots."""
    L = _piece(text, h, y, fit, tall, kind, wild, x, line, block)
    q = np.concatenate([l["polys"][0] for l in L])
    top, low = int(y - h * 1.75) // 8 * 8, int(y + h * .95) // 8 * 8 + 8
    if whole:                                                  # letters that come from the front need the whole page
        top, low = 0, H
    mv = None
    if move:
        mv = lambda i, l: move(i, l)
    m = jola.masks(L, W, low - top, y0=top, line=line, block=block, wide=wide, move=mv, drips=drips)
    d = [_down(np.ascontiguousarray(m[k].astype(np.float32)), n) for k in ("fill", "line", "block", "wide", "edge", "lit", "shine")]
    _letters(R, V, top // n, *d, STYLE[style], float(t), float(m["h"] if not tall else h), float(y - h), ramp, float(dark), float(load), float(light), n)


# ---------------------------------------------------------------- the small letters
FONT = str(HERE.parent / "common" / "xmas" / "fonts" / "DejaVuSansMono-Bold.ttf")


@lru_cache(None)
def mono(text, size):
    f = ImageFont.truetype(FONT, size)
    im = Image.new("L", (int(f.getlength(text)) + 4, int(size * 1.4)))
    ImageDraw.Draw(im).text((1, int(size * 1.02)), text, font=f, fill=255, anchor="ls")
    return np.asarray(im, np.float32) / 255


def write(out, text, size, x, y, col, light=1., align="m", upto=1.):
    a = mono(text, size)
    if upto < 1:
        a = a[:, :int(a.shape[1] * upto)]
        if a.shape[1] < 2: return
    w = mono(text, size).shape[1]
    x0 = int(x - w * dict(m=.5, l=0., r=1.)[align]); y0 = int(y - size * 1.02)
    q = out[:, y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
    a = a[:q.shape[1], :q.shape[2]][None] * light
    q[:] = (q * (1 - a) + a * np.array((col[1], col[2], col[0]), np.float32)[:, None, None]).astype(np.uint8)


def sign(out, light=1.):
    """Who made the picture: small, right in the corner at the bottom right."""
    x1, y = 1066, 1902
    a = mono("generated by hack.fo", 24)
    q = out[:, y - 27:y + 10, x1 - a.shape[1] - 8:x1 + 8]
    q[:] = (q * .30).astype(np.uint8)
    write(out, "generated by hack.fo", 24, x1, y, (206, 176, 255), light=light, align="r")


BX, BY, ROW = 5, 139, 10                                       # the window of the list, in half cells: 125 wide, a row is 80 dots high


LINES = [("Brynjolfur", 0), ("Anthony Charles", 1), ("Dagmar", 2), ("JVNTORxTRYGVII", 3), ("Solmunde", 4), ("X bara marin", 4)]


def window(R, V, b, opened, row, glow, every):
    """The window of the line-up: frame of blocks, one bright row that jumps."""
    h = ROW * 6 + 8
    y0, y1 = BY + int(h / 2 * (1 - opened)), BY + h - int(h / 2 * (1 - opened))
    q = np.s_[y0:y1, BX:GX - BX]
    R[q], V[q] = 5, 0.
    xs = np.arange(GX - 2 * BX)
    run = 1.6 + 1.6 * np.cos((xs / len(xs) - b * .5) * TAU * 2)
    for y in (y0, y0 + 1):
        R[y, BX:GX - BX], V[y, BX:GX - BX] = 2, run + (y == y0) * .7
        R[y1 - 1 - (y - y0), BX:GX - BX], V[y1 - 1 - (y - y0), BX:GX - BX] = 2, run[::-1] + (y == y0) * .7
    ys = np.arange(y1 - y0)
    side = 1.6 + 1.6 * np.cos((ys / h * .6 - b * .5) * TAU * 2)
    for j, v in ((0, 1.), (1, .55)):
        R[y0:y1, BX + j], V[y0:y1, BX + j] = 2, side * v
        R[y0:y1, GX - BX - 1 - j], V[y0:y1, GX - BX - 1 - j] = 2, side[::-1] * v
    if opened >= 1:
        for j, (_, who) in enumerate(LINES):
            on = glow if who == row else every
            if on > .02:
                y = BY + 4 + ROW * j
                w = np.minimum(xs[3:-3] - 3, xs[3:-3][::-1] - 3) / 10.
                e = y + ROW - (j != 4)                         # Solmunde and bara marin share one bar
                R[y:e, BX + 3:GX - BX - 3] = 4 if who == row else 3
                V[y:e, BX + 3:GX - BX - 3] = np.minimum(1., .25 + w)[None] * (1.9 if who == row else 1.6) * on


def names(out, b, row, glow, every):
    for j, (n, who) in enumerate(LINES):
        came = 66 + j * .05 + .06
        if b < came: continue
        on = who == row
        c = (255, 255, 255) if on else tuple(np.array((168, 138, 226)) * (1 - every) + np.array((255, 246, 255)) * every)
        write(out, n, 70, 541, (BY + 4 + ROW * j) * 8 + 60, c, upto=min(1., (b - came) / .16))


# ---------------------------------------------------------------- the film
SHOW = [  # who, lines (text, height, base line, blades), style. Small ones come last and lie on top
    ([("BRYNJOLFUR", 410, 1168, 0)], "chrome"),
    ([("ANTHONY", 262, 930, None), ("CHARLES", 262, 1206, 0)], "slant"),
    ([("DAGMAR", 430, 1172, 1)], "split"),
    ([("JVNTOR", 252, 914, None), ("TRYGVII", 252, 1240, 2), ("x", 176, 1008, None)], "fade"),
    ([("SOLMUNDE", 252, 914, None), ("BARA MARIN", 252, 1240, 0), ("X", 104, 1006, None)], "chrome"),
]
ALL = [("BRYNJOLFUR", 2), ("ANTHONY CHARLES", 4), ("DAGMAR", 2), ("JVNTORxTRYGVII", 4), ("SOLMUNDE", 2), ("X BARA MARIN", 2)]


def slam(b, b0, long=.10, high=2.4):
    """Letters come from the front, one just after the other, and stand."""
    def f(i, l):
        v = min(1., max(0., (b - b0 - max(0, i) * .012) / long))
        z = 1 + (high - 1) * (1 - v) ** 3
        return (0., 0., .25 * (1 - v) ** 2 * (-1) ** i, z, z, 0.)
    return f


def gone(b, b0, long=.10, seed=0):
    """Cut into slices of blocks that shoot out to the sides."""
    r = np.random.default_rng(seed + 5).random(400)
    v = max(0., (b - b0) / long)
    return v, r


def picture(b):
    from xmas import clips_ctrip as Q
    s = score()
    i = min(s.n - 1, max(0, int(round((b - s.b0) * 4 * s.spb * 60))))
    t = (b - B0) * 240 / 175
    kick, snare = dying(b, KICKS, 9.), dying(b, SNARES, 7.)
    a, m, z = Q.taken(Q.moment(s, b, i, eye(b), look=dict(WIN=5. + 5. * max(kick, snare), LAMP=2.6, AUPH=t)))
    R, V = np.zeros((GY, GX), np.int64), np.zeros((GY, GX), np.float32)
    before = b < DROP
    _town(a, m, z.astype(np.float32), R, V, (2.5 if before else 2.9), 0.)
    _sky(R, V, t * 1.4, (.55 if before else .85 + .35 * snare))
    dj = int(b) - 66 if 66 <= b < 71 else -1
    dim = 1 - .22 * sm((b - 65.9) / .3) - .18 * sm((b - 71.) / .3)
    if before:
        dim = .92
    v = V * dim
    if b >= DROP:                                              # the drop runs through the town as a ring of light
        yy, xx = np.mgrid[:GY, :GX]
        d = np.hypot(xx - GX / 2, (yy - 92) * .8)
        r = (b - DROP) * 210
        v = v + 2.2 * np.exp(-((d - r) / 7.) ** 2) * max(0., 1 - (b - DROP) / .9)
    V[:] = v
    _rims(R, V, m, t, max(kick, snare))
    out = np.zeros((3, H, W), np.uint8)
    if before:
        for w, a0, a1, h, kw in (("GET", 62.25, 62.75, 560, dict(style="slant", ramp=4, kind=0)), ("READY", 62.75, 63.25, 460, dict(style="split", ramp=2, kind=1, tall=True)), ("FOR", 63.25, 63.94, 560, dict(style="bands", ramp=4, kind=2))):
            if a0 <= b < a1:
                u = b - a0
                if w == "GET":
                    mv = slam(b, a0, .10, 2.4)
                elif w == "READY":
                    mv = lambda i, l: ((-1) ** i * 900 * max(0., 1 - u / .11) ** 2, 0, 0, 1, 1, .5 * max(0., 1 - u / .16) * (-1) ** i)
                else:
                    mv = lambda i, l: (0, -1500 * max(0., 1 - (u - max(i, 0) * .03) / .10) ** 2, 0, 1 + .22 * math.exp(-max(0, u - .10) * 22) * math.sin(max(0, u - .10) * 60), 1 - .22 * math.exp(-max(0, u - .10) * 22) * math.sin(max(0, u - .10) * 60), 0)
                put(R, V, w, h, 900, t, fit=960, move=mv, drips=min(1., u * 2.2), whole=u < .22, **kw)
                e = (b - (a1 - .055)) / .055
                if e > 0:
                    torn(R, V, e, int(a0 * 8))
        _press(R, V, RAMPS, DOTS, out)
        return out
    u = sm((b - 65.82) / .26)                                  # from the middle of the picture up to its place
    big = 1 - u
    h = 142 + 158 * big
    y = 394 + 390 * (1 - u)
    jump = .05 * snare + .035 * kick
    mv = slam(b, 64., .07, 1.9) if b < 64.4 else (lambda i, l: (0, 0, 0, 1 + jump * .5, 1 + jump, 0))
    dates = [("26 DECEMBER", 102 + 32 * big, 564 + 432 * (1 - u))]
    if dj >= 0:
        lines, style = SHOW[dj]
        a0 = 66 + dj
        crumbs(R, V, 80, 640, 1000, 1290, b, a0, n=60, seed=dj + 2)
        for k, (n, hh, yy, kind) in enumerate(lines):
            load = (b - a0) / .20 * GX * 84 if b - a0 < .22 else 1e9
            pop = .10 * dying(b, [a0 + .25, a0 + .75], 8.) + .05 * dying(b, [a0 + .125, a0 + .625], 8.)
            put(R, V, n, hh, yy, t, style=style if len(n) > 1 else "fade", ramp=2 if dj % 2 else 4, fit=930, tall=len(n) > 1, kind=kind, load=load, move=lambda i, l: (0, 0, 0, 1 + pop * .5, 1 + pop, 0), wild=.8)
        e = (b - (a0 + .93)) / .07
        if e > 0:
            torn(R, V, e, dj * 7 + 3, 74, 172)
    put(R, V, "JÓLABASS", h, y, t, style="chrome", ramp=2, fit=905 + 40 * big, tall=True, kind=0 if big > .5 else None, move=mv, drips=.5 * sm((b - 64.2) / 1.2) * (1 - u), whole=b < 64.2)
    for n, hh, yy in dates:
        if b >= 64.25:
            put(R, V, n, hh, yy, t, style="fade", ramp=4, fit=930, tall=True, move=slam(b, 64.25, .08, 2.) if b < 64.6 else None, wild=.4, line=.09, wide=.07, whole=b < 64.5)
    _press(R, V, RAMPS, DOTS, out)
    if b >= 71:                                                # everybody, once, together
        R2, V2 = np.full((GY * 2, GX * 2), -1, np.int64), np.zeros((GY * 2, GX * 2), np.float32)
        for k, (n, ramp) in enumerate(ALL):
            a0 = 71 + k * .0625
            if b >= a0:
                side = 1 if k % 2 else -1
                v = max(0., 1 - (b - a0) / .09) ** 3
                wave = .06 * dying(b, [71.5 + q * .25 + k * .03 for q in range(8)], 9.)
                put(R2, V2, n, 82, (722, 876, 1030, 1184, 1338, 1444)[k], t, style="chrome", ramp=ramp, fit=920, tall=True, wild=.45, line=.085, wide=.065, block=(-.10, .13), n=4,
                    move=lambda i, l: (side * 1100 * v, 0, 0, 1 + wave * .5, 1 + wave, 0))
        _press(R2, V2, RAMPS, DOTS, out, 4)
    if b >= 64.5:                                              # where and by whom: small, from the drop to the end
        up = min(1., (b - 64.5) / .25)
        y0, y1, half = 1520, 1584, int((540 - 40) * sm(up))
        out[:, y0:y1, 540 - half:540 + half] = np.array((2, 14, 6), np.uint8)[:, None, None]
        xs = np.arange(540 - half, 540 + half)
        run = .5 + .5 * np.cos((xs / 1080 - b * .5) * TAU * 2)
        for y in (y0, y1 - 4):
            for c, (lo, hi) in enumerate(((40, 210), (150, 255), (90, 225))):
                out[c, y:y + 4, 540 - half:540 + half] = (lo + (hi - lo) * run).astype(np.uint8)
        write(out, "Tórshavn", 44, 72, 1566, (255, 226, 250), align="l", upto=up)
        write(out, "Gorilla Undirgrundin", 44, 1008, 1566, (255, 226, 250), align="r", upto=up)
        sign(out)
    return out


@njit(cache=True, parallel=True)
def _rims(R, V, m, t, kick):
    """Light up to the edge of the picture: curtains that hang down from above, and long waves that carry the light of the town towards us."""
    H, W = R.shape
    for x in prange(W):
        u = x / W
        ray = .5 + .5 * math.sin(23 * u + 1.7 * t + 2.4 * math.sin(5 * u - .6 * t)) * math.sin(9 * u - .8 * t)
        for y in range(H):
            if m[min(959, y * 4 + 2), min(539, x * 4 + 2)] == 0:
                V[y, x] = max(V[y, x], (1.15 + 1.05 * ray + .35 * kick) * math.exp(-y / 34.))
            elif y > 176:
                d = (y - 176) / 64.
                w = math.sin(y * 1.15 / (1 + d) + 2.6 * math.sin(u * 5. + y * .11 + t * .9) + t * 2.2) * math.sin(u * 31. / (1 + 1.4 * d) + y * .7 - t * 1.3)
                V[y, x] = max(V[y, x], d ** .7 * (1.02 + (1.25 + .5 * kick) * max(0., w - .15)))


def torn(R, V, e, seed, y0=0, y1=GY):
    """The page tears in rows of blocks, faster and faster, and is gone."""
    r = np.random.default_rng(seed)
    y = y0
    while y < y1:
        n = int(r.integers(2, 9))
        d = int((r.random() * 2 - 1) * 150 * e * e + np.sign(r.random() - .5) * 24 * e)
        s = np.s_[y:min(y1, y + n)]
        R[s], V[s] = np.roll(R[s], d, 1), np.roll(V[s], d, 1) * (1 - .35 * e)
        y += n


def piece(job):
    a, b, path = job
    import make
    enc = make.encoder(path, FPS, 12, 160, 1080, "veryfast")
    for i in range(a, b):
        enc.stdin.write(picture(B0 + i / FPS * 175 / 240).tobytes())
    enc.stdin.close(); assert enc.wait() == 0
    return b - a


def film(path):
    import multiprocessing as mp, make, tempfile
    n = round((B1 - B0) * 240 / 175 * FPS)
    s = score()
    t0 = s.f0 / 60 + (B0 - s.b0) * 240 / 175
    k = 9
    e = np.linspace(0, n, k + 1).round().astype(int)
    with tempfile.TemporaryDirectory(dir=HERE / "out") as tmp:
        jobs = [(int(p), int(q), f"{tmp}/{j:02d}.mp4") for j, (p, q) in enumerate(zip(e, e[1:]))]
        with mp.get_context("spawn").Pool(int(os.environ.get("JOBS", 3))) as pool:
            print(sum(pool.imap_unordered(piece, jobs)), "frames")
        make.sound("bareup", t0, t0 + n / FPS, f"{tmp}/a.wav", fade_out=.05)
        open(f"{tmp}/l.txt", "w").write("".join(f"file '{j[2]}'\n" for j in jobs))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/l.txt", "-i", f"{tmp}/a.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", path], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "film":
        film(sys.argv[2])
    else:
        bars = [float(v) for v in sys.argv[3:]]
        cols = min(len(bars), int(os.environ.get("COLS", 5)))
        ims = []
        for b in bars:
            t = time.time(); o = picture(b); print(b, round(time.time() - t, 2), flush=True)
            ims.append(o[[2, 0, 1]].transpose(1, 2, 0))
        ims += [np.zeros_like(ims[0])] * (-len(ims) % cols)
        im = np.concatenate([np.concatenate(ims[j:j + cols], 1) for j in range(0, len(ims), cols)])
        w = int(os.environ.get("WIDE", 540)); im = Image.fromarray(im)
        im.resize((w * cols, int(im.height * w * cols / im.width)), Image.LANCZOS).save(sys.argv[2])
