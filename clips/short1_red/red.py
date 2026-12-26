"""jolabass_short1_arcade_red: Tórshavn in red ANSI blocks behind an arcade machine's bulbs, every DJ as a rough street piece.   python red.py film out.mp4 | python red.py stills out.jpg bar bar ... | python red.py seq out.jpg from step n"""
import math, os, sys, time
from functools import lru_cache
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
from numba import njit
from PIL import Image
import nfo as N
from nfo import GX, GY, H, TAU, W, dying, sm
from xmas import jola

BPM, B0, B1, DROP, FPS = 137., 62.4, 72.4, 64., 30
BAR = 240 / BPM
WORDS = [("GET", 62.5), ("READY", 63.), ("FOR", 63.5)]
TURN = [65., 66., 67., 68., 69.]
END = 70.
BEATS = [64 + k / 4 for k in range(36)]
STABS = [71., 71.25, 71.5, 71.75]
#         dark blood                                                                       light
N.RAMPS = np.array([
    [(7, 0, 3), (40, 0, 8), (112, 4, 10), (206, 34, 12), (255, 176, 84)],                 # 0 town
    [(9, 0, 2), (74, 0, 6), (186, 6, 10), (255, 74, 18), (255, 232, 160)],                # 1 the red houses
    [(112, 0, 10), (190, 4, 14), (246, 26, 16), (255, 122, 30), (255, 246, 206)],           # 2 letters
    [(14, 0, 3), (36, 0, 6), (66, 0, 9), (100, 2, 11), (146, 8, 14)],                     # 3 their 3D block
    [(176, 18, 6), (238, 58, 8), (255, 126, 16), (255, 200, 72), (255, 252, 222)],        # 4 letters, hot
    [(7, 0, 2)] * 5,                                                                      # 5 outline
    [(90, 6, 8), (190, 40, 20), (255, 150, 80), (255, 226, 178), (255, 250, 232)],        # 6 rim
], np.float32)


# ==================================================================== a street piece: letters that lean on one another, a swash with an arrow, paint that runs
def _turned(l, M, o):
    l["polys"] = [(p - l["mid"]) @ M.T + l["mid"] + o for p in l["polys"]]
    l["lines"] = [(p - l["mid"]) @ M.T + l["mid"] + o for p in l["lines"]]
    l["mid"] = l["mid"] + o


def _low(l, x):
    """The lowest paint of a letter at this x."""
    y = -1e9
    for p in l["polys"]:
        q = np.roll(p, -1, 0)
        for (ax, ay), (bx, by) in zip(p, q):
            if min(ax, bx) <= x <= max(ax, bx) and ax != bx:
                y = max(y, ay + (by - ay) * (x - ax) / (bx - ax))
    return y


def _arrow(pts, w0, w1, head):
    """A bent blade from thick to thin that ends in an arrow."""
    p = np.array(pts, float)
    t = np.linspace(0, 1, 9)[:, None]
    q = (1 - t) ** 2 * p[0] + 2 * t * (1 - t) * p[1] + t * t * p[2]
    out = []
    for i in range(8):
        d = q[i + 1] - q[i]
        n = np.array((-d[1], d[0])) / np.linalg.norm(d)
        a, b = w0 + (w1 - w0) * i / 8, w0 + (w1 - w0) * (i + 1) / 8
        out.append(np.array([q[i] + n * a / 2, q[i + 1] + n * b / 2, q[i + 1] - n * b / 2, q[i] - n * a / 2]))
    d = (q[-1] - q[-2]) / np.linalg.norm(q[-1] - q[-2])
    n = np.array((-d[1], d[0]))
    if head:
        out.append(np.array([q[-1] + d * head, q[-1] - d * head * .35 + n * head * .72, q[-1] + d * head * .1, q[-1] - d * head * .35 - n * head * .72]))
    return out


@lru_cache(None)
def piece(text, x0, y0, x1, y1, wild=1., seed=3, swash=0, spike=0, weight=1., gap=-2., drip=1., lean=-.10, space=24):
    """The word set into this box (letters, swash and all). wild 0: neat. swash: 1 from the right to the left under it, -1 the other way."""
    h = 400.
    L = jola.lay(text, h, 540, 900, gap=gap * min(1, wild) + (1 - wild) * 1.5, wild=.5 + 1.1 * wild, seed=seed, lean=lean, weight=weight, space=space)
    r = np.random.default_rng(seed * 7 + len(text))
    n = len(L)
    for i, l in enumerate(L):
        s = 1 + wild * (.10 * (-1) ** (i + seed) + .07 * (r.random() - .5))
        a = wild * .085 * (r.random() * 2 - 1)
        c, q = math.cos(a), math.sin(a)
        _turned(l, np.array([(c, -q), (q, c)]) * s, np.array((0., wild * h * (.045 * (-1) ** i + .05 * (r.random() - .5)))))
    P = np.concatenate([p for l in L for p in l["polys"]])
    ax, ay, bx, by = *P.min(0), *P.max(0)
    w = bx - ax
    extra = []
    if swash:
        a, b = (bx - w * .02, ax + w * .10) if swash > 0 else (ax + w * .02, bx - w * .10)
        extra += _arrow([(a, by - h * .04), ((a + b) / 2, by + h * .06), (b, by + h * .10)], h * .13, h * .055, h * .125)      # a slim line under it, straight, with a head
    if spike:                                                  # out of the head of the first or the last letter
        l = L[0] if spike < 0 else L[-1]
        a = l["mid"] + (spike * l["w"] * l["k"] * .18, -h * .40)
        extra += _arrow([a, a + (spike * h * .16, -h * .10), a + (spike * h * .20, -h * .34)], h * .17, h * .07, h * .13)
    if extra:
        L = [dict(ch="~", polys=extra, lines=[], mid=np.array(((ax + bx) / 2, 700.)), k=L[0]["k"], h=h, w=w * 100 / h, i=-1)] + L
    if drip:                                                   # paint that runs down out of the letters
        for l in L[1:] if extra else L:
            for k in range(1 + (r.random() > .45)):
                u = l["mid"][0] + (r.random() - .5) * l["w"] * l["k"] * .72
                v = _low(l, u)
                if v > -1e8:
                    d, long = h * (.016 + .014 * r.random()), h * drip * (.08 + .24 * r.random() ** 1.6)
                    l["polys"].append(np.array([(u - d, v - h * .05), (u + d, v - h * .05), (u + d * .8, v + long), (u - d * .8, v + long)]))
                    t = np.linspace(0, TAU, 9)[:-1]
                    l["polys"].append(np.stack([u + d * 1.5 * np.cos(t), v + long + d * 1.9 * np.sin(t)], 1))
    P = np.concatenate([p for l in L for p in l["polys"]])
    a, b = P.min(0), P.max(0)
    S = np.array(((x1 - x0) / (b[0] - a[0]), (y1 - y0) / (b[1] - a[1])))
    o = np.array((x0, y0), float)
    Y = [l["mid"][1] for l in L if l["ch"] != "~"]
    for l in L:
        l["polys"] = [((p - a) * S + o) for p in l["polys"]]
        l["mid"] = (l["mid"] - a) * S + o
        l["k"] = l["k"] * math.sqrt(S[0] * S[1])
    top = (np.mean(Y) - h * .52 - a[1]) * S[1] + y0
    return L, top, h * 1.04 * S[1]


@njit(cache=True)
def _hash(x, y, s):
    n = (x * 374761393 + y * 668265263 + s * 144665) & 0x7fffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65536.


@njit(cache=True)
def _letters(R, V, y0, fill, line, block, wide, edge, far, lit, h, top, ramp, style, light, sweep, flash, rough, spray, seed, n0):
    """rough: chips out of the edge and dry strokes of the marker. spray: crumbs of paint round the rim. sweep: where the light is that runs through the letters (in cells)."""
    gh, gw = fill.shape
    em = h / n0
    for y in range(gh):
        Y = y + y0
        if not 0 <= Y < R.shape[0]:
            continue
        for x in range(gw):
            if wide[y, x] < .4 and block[y, x] < .4:
                d = far[y, x] / n0
                if spray > 0 and d < em * .30 and _hash(x, y, seed) < spray * .30 * math.exp(-d / (em * .055)):
                    q = _hash(x, y, seed + 9)
                    R[Y, x] = 2 if q < .7 else 4
                    V[Y, x] = 1.2 + 2.2 * q
                continue
            u = (Y * n0 - top) / h
            if fill[y, x] > .45:
                e = edge[y, x] / h
                if rough > 0 and e < .026 and _hash(x // 2, y // 2, seed + 1) < .13 * rough:      # a chip out of the edge
                    R[Y, x] = 5; V[Y, x] = 0.
                    continue
                if style == 0:                                 # chrome: sky, horizon, ground
                    v = 1.3 + 2.9 * u / .52 if u < .52 else .7 + 2.5 * (u - .52) / .48
                elif style == 1:                               # from white down to blood
                    v = 4.2 - 3.7 * u
                else:                                          # embers: dark above, glowing below
                    v = .5 + 3.7 * u
                if u > .97:                                    # what runs down, and the arrow, stay in the shade
                    v = max(.9, 2.6 - 7. * (u - .97))
                if y > 0 and x > 0 and fill[y - 1, x] <= .45 and fill[y, x - 1] <= .45:
                    v = 5.
                v += .9 * lit[y, x] * max(0., 1 - e * 16)
                if rough > 0:                                  # the marker is running dry: streaks along the slant
                    k = (2 * x + 3 * y) // 2
                    s = _hash(k, (3 * x - 2 * y) // 34, seed + 2)
                    if s < .15 * rough:
                        v -= 1.5
                    if s < .035 * rough and e > .02:
                        v -= 2.
                v = min(4., max(.2, v))
                v += 3.4 * math.exp(-((x + .45 * y - sweep) / (em * .10)) ** 2) + flash * (4.2 - v)
                r = ramp
            elif line[y, x] > .45:
                r, v = 5, 0.
            elif block[y, x] > .45:
                r, v = 3, max(0., 3.4 - 2.9 * max(0., u - .15)) + .5 * math.sin((x + y) * .8)
            else:
                r, v = 6, 3.1 + flash
                if rough > 0 and _hash(x, y, seed + 4) < .13 * rough:
                    v = 1.
            R[Y, x] = r
            V[Y, x] = min(4., max(0., v * (light if r != 5 else 1.)))


@lru_cache(12)
def _still(key):
    return _masks(PIECES[key], None)


def _masks(p, move):
    (L, top, h), n, kw = p
    a, b = max(0, int(top - h * .75) // 8 * 8), min(H, int(top + h * 2.0) // 8 * 8 + 8)
    if move is not None:
        a, b = 0, H
    m = jola.masks(L, W, b - a, y0=a, move=move, **kw)
    return a, [N._down(np.ascontiguousarray(m[k].astype(np.float32)), n) for k in ("fill", "line", "block", "wide", "edge", "far", "lit")]


PIECES = {}
BIG = 6                                                        # dots to a block in the big words
KX, KY = W // BIG, H // BIG


def put(R, V, text, box, move=None, style=0, ramp=2, light=1., sweep=None, flash=0., rough=1., spray=1., n=BIG, line=.058, block=(-.11, .13), wide=.042, seed=3, **k):
    """One word into R, V. While it stands its shapes are taken from the drawer."""
    q = piece(text, *box, seed=seed, **k)
    kw = dict(line=line, block=block, wide=wide)
    key = (text, box, n, seed)
    PIECES[key] = q, n, kw
    a, d = _still(key) if move is None else _masks(PIECES[key], move)
    sw = -1e9 if sweep is None else (box[0] - 120 + (box[2] - box[0] + 240 + .45 * (box[3] - box[1])) * sweep + .45 * (box[1] - a)) / n
    _letters(R, V, a // n, *d, float(q[2]), float(q[1]), ramp, style, float(light), float(sw), float(flash), float(rough), float(spray), seed, n)


# ==================================================================== coming and going
def slam(b, b0, long=.075, high=2.6, step=.012):
    """Letter after letter comes from the front and stands."""
    if b > b0 + long + step * 11:
        return None

    def f(i, l):
        v = min(1., max(0., (b - b0 - max(0, i - 1) * step) / long))
        if v <= 0:
            return (0., -4000., 0., 1., 1., 0.)
        z = 1 + (high - 1) * (1 - v) ** 2.2
        return (0., 0., .22 * (1 - v) ** 2 * (-1) ** i, z, z, 0.)
    return f


def dropped(b, b0, long=.085):
    """The letters shoot in from above and from below, by turns."""
    if b > b0 + long + .06:
        return None

    def f(i, l):
        v = min(1., max(0., (b - b0 - i * .010) / long))
        return (0., (-1) ** i * -1700. * (1 - v) ** 2, 0., 1., 1., 0.)
    return f


def aside(b, b0, long=.085):
    """In one piece from the left."""
    if b > b0 + long:
        return None
    v = min(1., max(0., (b - b0) / long))
    return lambda i, l: (-1300. * (1 - v) ** 2, 0., 0., 1., 1., -.35 * (1 - v))


def burst(R, V, r, v, e, cx, cy, seed=0):
    """The way out: the piece (r, v on its own page, -1 where there is nothing) breaks into square blocks that fly. e: 0..1."""
    q = 4
    GY, GX = R.shape
    y, x = np.mgrid[:GY // q, :GX // q]
    y, x = y.ravel(), x.ravel()
    g = np.random.default_rng(seed).random((len(y), 3))
    dx, dy = x * q + 2 - cx / BIG, y * q + 2 - cy / BIG
    f = 1.15 * (1 - (1 - e) ** 2) * (.5 + 1.5 * g[:, 0])
    X, Y = np.rint(x * q + dx * f * .9 + 8 * (g[:, 1] - .5) * e).astype(int), np.rint(y * q + dy * f * .7 + 34 * e * e * g[:, 2]).astype(int)
    for k in np.flatnonzero(g[:, 1] > e * 1.1 - .12):
        a, c = r[y[k] * q:y[k] * q + q, x[k] * q:x[k] * q + q], v[y[k] * q:y[k] * q + q, x[k] * q:x[k] * q + q]
        m = a >= 0
        if m.any() and 0 <= X[k] < GX - q and 0 <= Y[k] < GY - q:
            R[Y[k]:Y[k] + q, X[k]:X[k] + q][m] = a[m]
            V[Y[k]:Y[k] + q, X[k]:X[k] + q][m] = c[m] * (1 - .45 * e)


# ==================================================================== the town
_S = {}


def score():
    if not _S:
        from xmas import show
        c = show.Clip("computer", "arcade", 60)
        _S["s"], _S["c"] = c.score, c
    return _S["s"]


def eye(b):
    """One quiet flight: past the cathedral, and behind it the red houses on the point come nearer."""
    from xmas import clips_jola as J
    if "e" not in _S:
        _S["e"] = J.way(B0, B1, *KEYS)
    return _S["e"](b)


KEYS = [(B0 - .5, (206., 12., 190.), (62., 9., 48.), 20., .88), (64., (180., 11., 154.), (62., 9., 46.), 20., .88), (66., (160., 11., 120.), (60., 9., 42.), 21., .885),
        (68., (147., 13., 84.), (52., 9., 34.), 22., .885), (70., (141., 17., 54.), (40., 9., 18.), 23., .885), (72.7, (137., 22., 28.), (26., 10., 0.), 23., .885)]


# ==================================================================== the film
P_, Q_ = 74, 1006                                              # the box of the big words, left and right
SHOW = [  # lines: (text, box, style, ramp, more). The two of a pair stand just free of one another, the x lies over the gap
    [("BRYNJOLFUR", (P_, 628, Q_, 1500), 0, 4, dict(swash=1, weight=.80, seed=4, gap=2., wild=.62, rough=.6))],
    [("ANTHONY", (P_, 622, Q_, 1040), 0, 2, dict(seed=5, weight=.90, wild=.85, rough=.8)), ("CHARLES", (P_, 1114, Q_, 1574), 0, 2, dict(swash=-1, seed=6, weight=.95))],
    [("DAGMAR", (P_, 630, Q_, 1540), 0, 4, dict(swash=1, seed=7))],
    [("JVNTOR", (P_, 620, Q_, 1030), 0, 2, dict(seed=8)), ("TRYGVII", (P_, 1120, Q_, 1574), 0, 2, dict(swash=1, seed=9, weight=.95)), ("x", (474, 1018, 606, 1120), 1, 4, dict(seed=3, drip=0., rough=0., spray=0., wild=.4))],
    [("SOLMUNDE", (P_, 620, Q_, 1030), 0, 4, dict(seed=10, weight=.9)), ("BARA MARIN", (P_, 1120, Q_, 1574), 0, 4, dict(swash=-1, seed=11, weight=.77, gap=2., wild=.62, rough=.6)), ("X", (474, 1018, 606, 1122), 0, 2, dict(seed=4, drip=0., rough=0., spray=0., wild=.4))],
]
ALL = [  # the line-up at the end, one act to a row: name, ramp, width, top, height, more
    ("BRYNJOLFUR", 4, 760, 568, 156, {}), ("ANTHONY CHARLES", 2, 960, 766, 156, {}), ("DAGMAR", 4, 540, 956, 156, {}), ("JVNTORxTRYGVII", 2, 960, 1158, 156, {}),
    ("SOLMUNDE x BARA MARIN", 4, 972, 1342, 152, dict(space=32, weight=.80, gap=2.))]
FINE = dict(line=.070, wide=.050, block=(-.07, .10))
NEAT = dict(wild=.25, gap=0., drip=0., lean=-.06, rough=0., spray=0.)


_F = {}


def facts(out, b):
    """Where, and by whom: two lines in small blocks, free in the picture over the houses, written just after the drop, there to the end."""
    q = 2
    for n, y, a, (lo, hi) in (("Secret location TBA", 1716, 64.40, ((255, 236, 176), (255, 138, 30))), ("Hosted by Gorilla Undirgrundin", 1780, 64.55, ((255, 252, 236), (255, 206, 140)))):
        if b <= a:
            continue
        if n not in _F:
            m = N.mono(n, 46)
            m = np.pad(m, ((8, 12), (10, 12)))
            m = m[:m.shape[0] // q * q, :m.shape[1] // q * q].reshape(m.shape[0] // q, q, m.shape[1] // q, q).mean((1, 3)) > .42
            o = m.copy()
            for _ in range(3):                                 # a dark line round it, and a shadow to the lower right
                p = np.pad(o, 1)
                o = p[1:-1, 1:-1] | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:] | (p[:-2, :-2] if _ < 2 else False)
            _F[n] = np.repeat(np.repeat(m, q, 0), q, 1), np.repeat(np.repeat(o, q, 0), q, 1)
        m, o = _F[n]
        y0, x0 = y - 47 - 8, 540 - m.shape[1] // 2
        w = int(m.shape[1] * min(1., (b - a) / .22))
        g = np.clip((np.arange(m.shape[0]) - 8 - 12) / 34, 0, 1)[None, :, None]
        g = np.floor(g * 6) / 6
        col = np.array([(lo[c], hi[c]) for c in (1, 2, 0)], np.float32)
        s = out[:, y0:y0 + m.shape[0], x0:x0 + w]
        s[:] = np.where(m[None, :, :w], col[:, :1, None] * (1 - g) + col[:, 1:, None] * g, np.where(o[None, :, :w], np.array((0, 0, 8.))[:, None, None], s)).astype(np.uint8)


def bulbs(R, V, b):
    """A ring of bulbs round the screen, in blocks, running; the corner of the signature stays free."""
    full = b >= DROP
    k = math.floor(b * (8 if full else 4) + 1e-6)
    nx, ny = 18, 33
    p = [(2 + 130 * i / nx, 2) for i in range(nx)] + [(132, 2 + 235 * i / ny) for i in range(ny)] + [(132 - 130 * i / nx, 237) for i in range(nx)] + [(2, 237 - 235 * i / ny) for i in range(ny)]
    lit = b >= STABS[0] and dying(b, STABS, 1.) > .93
    for i, (x, y) in enumerate(p):
        x, y = int(round(x)), int(round(y))
        if y > 229 and x > 88:
            continue
        on = 1. if lit else (1., .30, .06)[(i - k) % 3] * (1. if full else .75)
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                d = abs(dx) + abs(dy)
                if d > 3 or not (0 <= y + dy < GY and 0 <= x + dx < GX):
                    continue
                R[y + dy, x + dx] = 5 if max(abs(dx), abs(dy)) == 2 else 4
                V[y + dy, x + dx] = 0. if max(abs(dx), abs(dy)) == 2 else min(4., .15 + 3.4 * on + (.6 if dx < 1 and dy < 1 else -.5) * on)


def picture(b):
    from xmas import clips_ctrip as Q
    s = score()
    i = min(s.n - 1, max(0, int(round((b - s.b0) * BAR * 60))))
    t = (b - B0) * BAR
    beat = dying(b, BEATS, 7.) if b >= DROP else 0.
    a, m, z = Q.taken(Q.moment(s, b, i, eye(b), look=dict(WIN=5. + 3. * beat, LAMP=2.6, FLOOD=.9, AUPH=t)))
    R, V = np.zeros((GY, GX), np.int64), np.zeros((GY, GX), np.float32)
    N._town(a, m, z.astype(np.float32), R, V, 2.7, 0.)
    N._sky(R, V, t * .8, .60)
    y, x = np.mgrid[:60, :GX]                                  # red light hangs down from the upper edge in steps, up to the very rim
    low = 24 + 7 * np.sin(x * .071 + t * .5) + 4 * np.sin(x * .163 - t * .7 + 1)
    V[:60] = np.maximum(V[:60], 2.5 * np.clip(1 - y / low, 0, 1) ** .9)
    V *= .95 + .05 * sm((b - 64.9) / .3)
    if b >= DROP:                                              # at the drop every window lights up
        V *= 1 + .9 * math.exp(-(b - DROP) * 5)
    y, x = np.mgrid[:GY, :GX]                                  # a soft dark corner under the signature
    V *= 1 - .80 * sm((b - 65.4) / .4) * np.clip((x - 78) / 16, 0, 1) * np.clip((y - 216) / 15, 0, 1)
    V *= 1.25 - .50 * sm((b - 64.3) / .3) * np.exp(-((y * 8 - 1734) / 90.) ** 2)      # the houses a little quieter behind the two lines
    bulbs(R, V, b)
    out = np.zeros((3, H, W), np.uint8)
    R2, V2 = np.full((GY * 2, GX * 2), -1, np.int64), np.zeros((GY * 2, GX * 2), np.float32)
    R1, V1 = np.full((KY, KX), -1, np.int64), np.zeros((KY, KX), np.float32)

    def shown(draw, b0, b1, seed, cy):
        """Something that stands from b0 on and breaks apart just before b1."""
        e = (b - b1 + .055) / .13
        if e <= 0:
            draw(R1, V1, b - b0)
        elif e < 1:
            r, v = np.full((KY, KX), -1, np.int64), np.zeros((KY, KX), np.float32)
            draw(r, v, b - b0)
            burst(R1, V1, r, v, e, 540, cy, seed)

    run = lambda a, first=.22, every=.5: ((a - first) % every) / .30 if a > first and (a - first) % every < .30 else None      # a light goes through the letters, twice a bar
    if b < DROP + .08:
        for k, (w, b0) in enumerate(WORDS):
            b1 = WORDS[k + 1][1] if k < 2 else DROP
            if b0 - .035 <= b < b1 + .075:
                come = (slam, dropped, aside)[k](b, b0 - .035)
                kw = (dict(swash=1, seed=5), dict(swash=-1, seed=12, weight=.95), dict(swash=1, seed=8))[k]
                shown(lambda r, v, a: put(r, v, w, (64, 470, 1016, 1330), move=come, ramp=(4, 2, 4)[k], sweep=run(a, .17), **kw), b0, b1, k, 900)
    if b >= DROP:
        go = sm((b - 64.93) / .13)
        at = lambda p, q: tuple(int(round((u + (v - u) * go) / 4)) * 4 for u, v in zip(p, q))
        hit = .8 * dying(b, STABS, 14.) if b >= 71 else 0.
        moving = 0 < go < 1
        for k, lines in enumerate(SHOW):
            b0, b1 = TURN[k], TURN[k + 1] if k < 4 else END
            if b0 - .035 <= b < b1 + .075:
                def draw(r, v, a, lines=lines, b0=b0):
                    for n, box, st, ramp, kw in lines:
                        put(r, v, n, box, move=slam(b, b0 - .035 + (.10 if len(n) == 1 else 0.)), style=st, ramp=ramp, sweep=run(a) if len(n) > 1 else None, **kw)
                shown(draw, b0, b1, 10 + k, 1080)
        big = dict(swash=1, seed=9, wild=.62, weight=.92, gap=0.)
        if go < 1:
            put(R1, V1, "JÓLABASS", at((60, 330, 1020, 860), (96, 86, 984, 372)), move=slam(b, DROP - .012, .06, 2.2, .006), ramp=2, sweep=run(b - DROP, .25), **big)
        else:
            put(R1, V1, "JÓLABASS", (96, 86, 984, 372), ramp=2, sweep=run(b - DROP, .25, 1.), flash=hit, **big)
        for n, p, q, b0, ramp, kw in (("26 DECEMBER", (70, 950, 1010, 1130), (68, 402, 616, 506), 64.125, 4, dict(seed=4)), ("TÓRSHAVN", (150, 1210, 930, 1400), (648, 402, 1012, 502), 64.25, 2, dict(seed=5))):
            if b >= b0 - .02:
                put(R2, V2, n, at(p, q), move=slam(b, b0 - .02, .06, 2.2, .004), style=1, ramp=ramp, n=4, flash=hit, line=.09, wide=.07, block=(-.10, .13), **(NEAT | kw))
        for k, (n, ramp, w, y0, high, more) in enumerate(ALL):                 # everybody, once, together
            b0 = END + min(k, 4) * .0625
            if b >= b0 - .02:
                v = max(0., 1 - (b - b0 + .02) / .08) ** 2.5
                side = 1 if min(k, 4) % 2 else -1
                put(R2, V2, n, (540 - w // 2, y0, 540 + w // 2, y0 + high), move=(lambda i, l: (side * 1100 * v, 0, 0, 1, 1, 0)) if v > 0 else None, style=0, ramp=ramp, n=4,
                    flash=max(hit, .7 * math.exp(-max(0, b - b0 - .06) * 30) if v < 1 else 0), sweep=run(b - END - k * .03, .45, .5) if b < 70.95 else None, **(NEAT | FINE | dict(seed=3 + k, wild=.3, weight=.86, gap=3., space=44) | more))
    N._press(R, V, N.RAMPS, N.DOTS, out)
    N._press(R1, V1, N.RAMPS, N.DOTS, out, BIG)
    if b >= DROP:
        N._press(R2, V2, N.RAMPS, N.DOTS, out, 4)
        if b >= 64.3:                                          # nothing covers these two lines
            facts(out, b)
        if b >= 65.5:
            u = sm((b - 65.5) / .4)
            N.write(out, "artscii by hack.fo", 24, 1064, 1900, (255, 196, 160), light=.92 * u, align="r")
    return out


def piece_of(job):
    a, b, path = job
    import make
    enc = make.encoder(path, FPS, 12, 160, 1080, "veryfast")
    for i in range(a, b):
        enc.stdin.write(picture(B0 + i / FPS / BAR).tobytes())
    enc.stdin.close(); assert enc.wait() == 0
    return b - a


def film(path):
    import multiprocessing as mp, make, subprocess, tempfile
    n = round((B1 - B0) * BAR * FPS)
    s = score()
    t0 = s.f0 / 60 + (B0 - s.b0) * BAR
    e = np.linspace(0, n, 13).round().astype(int)
    t = time.time()
    with tempfile.TemporaryDirectory(dir=HERE / "out") as tmp:
        jobs = [(int(p), int(q), f"{tmp}/{j:02d}.mp4") for j, (p, q) in enumerate(zip(e, e[1:]))]
        with mp.get_context("spawn").Pool(int(os.environ.get("JOBS", 4))) as pool:
            print(sum(pool.imap_unordered(piece_of, jobs)), "frames", n / FPS, "s, sound from", round(t0, 3), "made in", round(time.time() - t), "s", flush=True)
        make.sound("computer", t0, t0 + n / FPS, f"{tmp}/a.wav", fade_out=.05)
        open(f"{tmp}/l.txt", "w").write("".join(f"file '{j[2]}'\n" for j in jobs))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/l.txt", "-i", f"{tmp}/a.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", path], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "film":
        film(sys.argv[2])
    else:
        a = [float(v) for v in sys.argv[3:]]
        bars = a if sys.argv[1] == "stills" else [a[0] + a[1] * j / FPS / BAR for j in range(int(a[2]))]
        cols, w = int(os.environ.get("COLS", min(5, len(bars)))), int(os.environ.get("WIDE", 540))
        ims, t = [], time.time()
        for b in bars:
            ims.append(np.asarray(Image.fromarray(picture(b)[[2, 0, 1]].transpose(1, 2, 0)).resize((w, w * 16 // 9), Image.LANCZOS)))
        ims += [np.zeros_like(ims[0])] * (-len(ims) % cols)
        Image.fromarray(np.concatenate([np.concatenate(ims[j:j + cols], 1) for j in range(0, len(ims), cols)])).save(sys.argv[2], quality=93)
        print(len(bars), "pictures", round(time.time() - t, 1), "s")
