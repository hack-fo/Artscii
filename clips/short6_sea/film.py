"""jolabass_short6_mirror_sea: the names ride along a long sine wave over the harbour of Tórshavn, and the sea carries them a second time, in raster lines.
python film.py film out.mp4 | python film.py stills out.png bar bar ...      Smooth pixel art on a grid of P x P dots: no characters, no dither."""
import math, os, shutil, subprocess, sys, time
from functools import lru_cache
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont
from xmas import jola

SONG, VERSION, BPM = "bareup", "trip", 175.                   # the song and its grid; bars are counted from 0, a bar has 16 steps
B0, B1, DROP, FPS = 78., 88.9, 80., 30
BAR = 240 / BPM                                               # seconds
W, H = 1080, 1920
P = int(os.environ.get("PIX", 3))                             # one pixel of the picture is P x P dots
GW, GH = W // P, H // P
TAU = 2 * math.pi
KICKS = [b + k / 16 for b in range(80, 91) for k in (0, 2, 10)]
SNARES = [b + k / 16 for b in range(80, 91) for k in (4, 12)]
C = lambda *c: np.array(c, np.float32)


def sm(x):
    x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def dying(b, hits, fall=9.):
    q = [h for h in hits if h <= b + 1e-6]
    return math.exp(-(b - q[-1]) * fall) if q else 0.


def ramp(stops, n=256, steps=None, ring=False):
    """A run of colours (n x 3) through the stops; steps: how many different ones it may have."""
    q = np.array(stops + ([stops[0]] if ring else []), np.float32)
    t = np.linspace(0, 1, n, endpoint=not ring)
    if steps:
        t = (np.floor(t * steps) + (0. if ring else .5)) / steps
    x = np.linspace(0, 1, len(q))
    return np.stack([np.interp(t, x, q[:, c]) for c in range(3)], 1).astype(np.float32)


NIGHT = ramp([(7, 3, 22), (24, 9, 66), (58, 26, 140), (112, 72, 226), (196, 160, 255), (246, 236, 255)], 256)       # houses, by their light
ROSE = ramp([(12, 2, 24), (66, 6, 72), (158, 18, 138), (240, 66, 194), (255, 150, 232), (255, 236, 250)], 256)       # the red ones
MOONLIT = ramp([(6, 5, 28), (22, 22, 84), (50, 62, 168), (92, 128, 240), (160, 204, 255), (238, 248, 255)], 256)     # roofs under the moon
SKY = ramp([(13, 6, 40), (20, 9, 60), (30, 13, 84), (46, 19, 112), (70, 27, 140), (106, 38, 164), (150, 52, 180)], 256, 44)
MOON = ramp([(62, 34, 142), (92, 58, 184), (126, 92, 220), (160, 130, 242), (190, 166, 252), (214, 198, 255)], 256, 26)
PLASMA = [ramp(q, 256, 40, True) for q in (
    [(76, 20, 206), (112, 44, 244), (158, 84, 255), (206, 150, 255), (246, 234, 255), (170, 216, 255), (128, 136, 255), (98, 52, 232)],     # violet, with a little cyan
    [(186, 14, 158), (236, 34, 184), (255, 78, 206), (255, 146, 228), (255, 214, 246), (226, 168, 255), (196, 90, 248), (190, 28, 196)],    # hot pink, with a little violet
    [(128, 58, 246), (152, 88, 255), (184, 124, 255), (214, 168, 255), (246, 234, 255), (186, 220, 255), (150, 162, 255), (134, 88, 250)],  # the same for small letters: nothing in it goes dark
    [(232, 30, 172), (255, 62, 190), (255, 104, 212), (255, 152, 232), (255, 220, 247), (232, 178, 255), (212, 114, 252), (218, 46, 204)],
    [(214, 186, 255), (236, 222, 255), (255, 252, 255), (232, 244, 255), (196, 224, 255), (224, 222, 255)],                                  # the x between two names: only the light end, so that it stands out from both
    [(255, 188, 238), (255, 216, 246), (255, 250, 255), (250, 238, 255), (238, 212, 255), (255, 206, 246)],
)]


# ---------------------------------------------------------------- the town
_S = {}


def score():
    if not _S:
        from xmas import show
        c = show.Clip(SONG, VERSION, 60)
        _S["s"], _S["c"] = c.score, c
    return _S["s"]


def water(b):
    """How high the line of the water lies, in dots. It sinks slowly, to give the names their sky."""
    return 1352 + 44 * sm((b - 78.) / 4.) + 130 * sm((b - 86.35) / 1.2)


def eye(b):
    """A boat that glides in towards Tinganes."""
    from xmas import clips_jola as J
    if "e" not in _S:
        _S["e"] = J.way(B0, B1, *((k, p, q, f, 0.) for k, p, q, f in (
            (B0 - .5, (207., 3.3, 146.), (46., 10., 24.), 19.6), (B0, (205., 3.3, 143.), (46., 10., 24.), 19.6), (DROP, (197., 3.2, 134.), (47., 10., 25.), 19.4),
            (83., (184., 3.1, 121.), (48., 10., 26.), 19.), (86., (172., 3., 108.), (50., 10., 28.), 18.6), (B1, (161., 3., 97.), (51., 10., 29.), 18.3), (B1 + .5, (159., 3., 95.), (51., 10., 29.), 18.3))))
    e = _S["e"](b)
    e.cy = (water(b) - 62) / H
    return e


def coast(m):
    """In which row of the grid the water begins, for every column."""
    land = m != 4
    y = (960 - np.argmax(land[::-1], 0)) * 2 / P
    return np.ceil(y[np.minimum(539, ((np.arange(GW) + .5) * P / 2).astype(int))] - .35).astype(np.int64)


@njit(cache=True)
def _hash(x, y, s):
    n = (x * 374761393 + y * 668265263 + s * 974634777) & 0x7fffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.


@njit(cache=True)
def _noise(x, y, s):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    ix, iy = int(ix), int(iy)
    return (_hash(ix, iy, s) * (1 - fx) + _hash(ix + 1, iy, s) * fx) * (1 - fy) + (_hash(ix, iy + 1, s) * (1 - fx) + _hash(ix + 1, iy + 1, s) * fx) * fy


@njit(cache=True)
def _fbm(x, y, s, n=4):
    v, a = 0., .5
    for j in range(n):
        v += a * _noise(x, y, s + j)
        x, y, a = x * 2.03 + 11.7, y * 2.03 + 5.1, a * .5
    return v


@njit(cache=True, parallel=True)
def _back(a, m, out, P, t, yw, mx, my, mr, power, glow, dawn, NIGHT, ROSE, MOONLIT, SKY, MOON):
    """Sky, moon and town on the grid. Every colour comes out of a run of colours in fine steps."""
    H, W = out.shape[1:]
    q = P / 2.
    for y in prange(H):
        for x in range(W):
            # what the sky is like here
            u = min(1., max(0., y / yw))
            v = .135 + .13 * u + .62 * max(0., u - .42) ** 1.7 * 1.9
            d = math.hypot(x - mx, y - my)
            halo = math.exp(-max(0., d - mr) / (mr * .42))
            v += (.30 * halo) * glow + dawn * u ** 5
            # long thin clouds that drift by
            c = _fbm(x * P / 330. - t * .10, y * P / 46. + .6 * math.sin(x * P / 400.), 3) * .75 + .25 * _noise(x * P / 90. - t * .16, y * P / 15., 9)
            veil = min(1., max(0., (c - .47) * 4.2))
            veil *= min(1., max(0., (u - .06) * 4.)) * (1 - .5 * max(0., u - .75) * 4)
            i = min(255, max(0, int((v + .10 * veil * (.3 + glow * halo * 1.4)) * 255)))
            r0, g0, b0 = SKY[i, 0], SKY[i, 1], SKY[i, 2]
            if d < mr + .7:
                nx, ny = (x - mx) / mr, (y - my) / mr
                nz = math.sqrt(max(0., 1 - nx * nx - ny * ny))
                k = 1 + .35 * (1 - nz)
                sea = _fbm(nx * k * 1.5 + 7.3, ny * k * 1.5 + 2.2, 21, 5)
                w = .86 - .55 * min(1., max(0., (sea - .46) * 5.)) + .16 * (_fbm(nx * k * 6., ny * k * 6., 31, 3) - .45)
                w = w * (.52 + .48 * nz) * (1.05 - .16 * (nx + ny))
                w = w * (1 - .55 * veil) * glow
                j = min(255, max(0, int(w * 255)))
                k = min(1., max(0., mr + .5 - d))
                k *= min(1., .25 + glow)
                r0, g0, b0 = r0 + (MOON[j, 0] - r0) * k, g0 + (MOON[j, 1] - g0) * k, b0 + (MOON[j, 2] - b0) * k
            elif _hash(x, y, 77) > .9982 and u < .8:           # stars: single points
                s = (.35 + .65 * _hash(x, y, 78)) * (1 - veil) * (.75 + .25 * math.sin(t * 1.3 + 40 * _hash(x, y, 79)))
                s *= max(0., 1 - halo)
                r0, g0, b0 = r0 + (214 - r0) * s, g0 + (206 - g0) * s, b0 + (255 - b0) * s
            # the town, where there is one: mean over the pixel
            y0, y1, x0, x1 = y * q, (y + 1) * q, x * q, (x + 1) * q
            sr = sg = sb = sk = 0.; n = 0.
            for j in range(int(y0), int(math.ceil(y1 - 1e-6))):
                wy = min(y1, j + 1.) - max(y0, j)
                for i in range(int(x0), int(math.ceil(x1 - 1e-6))):
                    wq = wy * (min(x1, i + 1.) - max(x0, i))
                    n += wq
                    if m[j, i] == 0:
                        sk += wq; continue
                    p = a[j, i]
                    # light -> number, then into the family of colours
                    l = .30 * p[0] + .50 * p[1] + .26 * p[2]
                    z = 1 - math.exp(-power * l)
                    s = p[0] + p[1] + p[2] + 1e-4
                    red = min(1., max(0., (p[0] - .5 * (p[1] + p[2])) / s * 3.4 - .28)) * (1 if l < 1.6 else 0)
                    cool = min(1., max(0., (max(p[1], p[2]) - p[0]) / s * 5. - .35))
                    z = min(1., z * (1 + .55 * red))
                    e = min(255, max(0, int(z * 255)))
                    for c_, w_ in ((0, 1 - red - (1 - red) * cool), (1, red), (2, (1 - red) * cool)):
                        if w_ > 0:
                            Q = NIGHT if c_ == 0 else ROSE if c_ == 1 else MOONLIT
                            sr += wq * w_ * Q[e, 0]; sg += wq * w_ * Q[e, 1]; sb += wq * w_ * Q[e, 2]
            k = sk / n
            out[0, y, x] = r0 * k + sr / n
            out[1, y, x] = g0 * k + sg / n
            out[2, y, x] = b0 * k + sb / n


# ---------------------------------------------------------------- the letters
def blade(x, y, dx, dy, w0, w1=0., n=7, bend=0.):
    """A long tapering blade, bent like a wing."""
    p = [np.array((x + dx * v, y + dy * v + bend * v * v)) for v in np.linspace(0, 1, n)]
    out = []
    for i in range(n - 1):
        a, b = w0 + (w1 - w0) * (i / (n - 1)) ** .8, w0 + (w1 - w0) * ((i + 1) / (n - 1)) ** .8
        out.append(np.array([p[i] + (0, -a / 2), p[i + 1] + (0, -b / 2), p[i + 1] + (0, b / 2), p[i] + (0, a / 2)]))
    return out


def grow(L, h, kind, lo, hi):
    """Blades that belong to the first and the last letter and ride along with them. lo, hi: where their tips end."""
    base = np.median([l["mid"][1] for l in L]) + h * .5
    a, z = L[0], L[-1]
    ax, zx = a["mid"][0] + h * .30, z["mid"][0] - h * .30
    if "l" in kind:                                            # low on the left, nearly out to the edge
        a["polys"] = blade(ax, base + h * .20, lo - ax, h * .02, h * .15, 0, bend=-h * .20) + a["polys"]
    if "r" in kind:
        z["polys"] = blade(zx, base + h * .20, hi - zx, h * .02, h * .15, 0, bend=-h * .20) + z["polys"]
    return L


FINE = 2                                                       # letters are drawn this much finer than the grid and then gathered


@njit(cache=True, parallel=True)
def _down(a, n):
    h, w = a.shape[0] // n, a.shape[1] // n
    out = np.zeros((h, w), np.float32)
    for y in prange(h):
        for x in range(w):
            s = 0.
            for j in range(n):
                for i in range(n):
                    s += a[y * n + j, x * n + i]
            out[y, x] = s / n ** 2
    return out


@njit(cache=True, parallel=True)
def _calm(v, m, r):
    """v without its steps: the mean over (2r + 1) x (2r + 1), only where m is."""
    h, w = v.shape
    a, b = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    for y in prange(h):
        for x in range(w):
            s = n = 0.
            for i in range(max(0, x - r), min(w, x + r + 1)):
                s += v[y, i] * m[y, i]; n += m[y, i]
            a[y, x], b[y, x] = s, n
    out = np.zeros((h, w), np.float32)
    for y in prange(h):
        for x in range(w):
            if m[y, x] > 0:
                s = n = 0.
                for j in range(max(0, y - r), min(h, y + r + 1)):
                    s += a[j, x]; n += b[j, x]
                out[y, x] = s / max(n, 1e-3)
    return out


jola.G["G"] = (66, [[(62, 18, .8), (38, 7), (14, 22), (8, 54), (20, 86), (42, 92), (58, 84), (57, 53, .95)], [(42, 56, .7), (73, 49, .75)]])      # a G that stays open
jola.G["L"] = (54, [[(15, -2), (13, 88), (32, 90), (52, 84, .8)]])      # an L without the arrow: its tip looked out behind the next letter like a full stop
AIR = {"Rx": 7., "xT": 9., "TR": 9., "AM": 25., "YN": 3., "NJ2": 3.}      # air where two letters would hide a part of one another; AM: the gap between BARA and MARIN
_pen = jola._nib


def _nib(k=1., wt=1.):
    """The pen. wt may be (weight, how flat): a word that is pulled up high keeps its level strokes as thin as its uprights."""
    w, flat = wt if isinstance(wt, tuple) else (wt, 1.)
    return _pen(k, w) * (1., flat)


jola._nib = _nib


@lru_cache(64)
def _piece(text, h, x, y, fit, tall, kind, wild, gap, weight, seed, rim=(.245, .125)):
    """A word (sizes in dots, letters in fine pixels). rim: how far outline and block reach out on the left and on the right, in parts of the height."""
    n = len(text)
    k_ = FINE / P
    lay = lambda f: jola.lay(text, h * k_, x * k_, y * k_, fit=f, wild=wild, gap=gap if gap is not None else (-1. if n < 8 else 1.5), weight=weight or (1. if n < 7 else .92 if n < 9 else .82), seed=seed)
    L = lay(fit * k_)
    k = np.median([l["k"] for l in L]) * 100
    more = np.cumsum([0.] + [AIR.get(a["ch"] + b["ch"], 0.) * (.55 if n > 12 and a["ch"] + b["ch"] == "AM" else 1.) for a, b in zip(L, L[1:])])
    if more[-1]:
        q = np.concatenate([p for l in L for p in l["polys"]])[:, 0]
        w = q.max() - q.min()
        full = w + more[-1] * k / 100
        if full > fit * k_:                                    # the air may not make the word wider than asked
            L = lay(w * fit * k_ / full)
            k = np.median([l["k"] for l in L]) * 100
        for l, m in zip(L, more):
            d = np.array((k / 100 * (m - more[-1] / 2), 0.))
            l["polys"], l["mid"] = [p + d for p in l["polys"]], l["mid"] + d
    if tall:                                                   # as high as asked, however narrow it had to become
        S = np.array((1., h * k_ / k))
        for l in L:
            l["polys"] = [(p - (0, y * k_)) * S + (0, y * k_) for p in l["polys"]]
            l["mid"] = (l["mid"] - (0, y * k_)) * S + (0, y * k_)
    if kind:                                                   # word and blades with all their rims in the middle of the picture, the tips 12 dots inside
        d = np.array(((rim[0] - rim[1]) / 2 * k, 0.))
        for l in L:
            l["polys"], l["mid"] = [p + d for p in l["polys"]], l["mid"] + d
        L = grow(L, h * k_ if tall else k, kind, 12 * k_ + rim[0] * k, (W - 12) * k_ - rim[1] * k)
    return L, (h * k_ if tall else k)


@njit(cache=True, parallel=True)
def _face(LC, LA, y0, fill, ink, block, wide, edge, lit, who, pal, t, top, h, light, P, ph, grit):
    """Paint: plasma on the faces, chipped at the rims, on a dark outline, on a block, in a light rim."""
    gh, gw = fill.shape
    for y in prange(gh):
        Y = y + y0
        if not 0 <= Y < LC.shape[1]:
            continue
        u = min(1., max(0., (Y - top) / h))
        for x in range(gw):
            al = max(wide[y, x], block[y, x])
            if al < .02:
                continue
            # rim: moon from above, town from below
            r, g, b = 206 + 49 * u, 232 - 34 * u, 255. - 8 * u
            k = block[y, x]
            if k > 0:                                          # the block: raster bars that get darker downwards
                s = .5 + .5 * math.sin(Y * P * .21 + ph)
                br, bg, bb = 70 - 34 * u + 26 * s, 22 - 10 * u + 10 * s, 170 - 70 * u + 40 * s
                r, g, b = r + (br - r) * k, g + (bg - g) * k, b + (bb - b) * k
            k = ink[y, x]
            r, g, b = r + (9 - r) * k, g + (3 - g) * k, b + (24 - b) * k
            k = fill[y, x]
            if k > 0:
                e = edge[y, x] * P                             # dots in from the rim
                dry = 0.
                X_, Y_ = x * P, Y * P
                if grit > 0:                                   # chips out of the rim, and a few dry strokes of the brush
                    c = _noise(X_ / 24. + who[y, x] * 7.1, Y_ / 17. - X_ / 40., 41)
                    if e < (c - .785) * 90 * grit:
                        k = 0.
                    s = _noise((X_ + Y_ * .55) / 8., (Y_ - X_ * .55) / 170. + who[y, x] * 3.3, 47)
                    dry = min(1., max(0., (s - .86) * 12.)) * .5 * grit * min(1., max(0., (u - .3) * 4))
                v = .5 + .125 * (math.sin(X_ * .0085 + .55 * t + ph) + math.sin(Y_ * .0125 - .75 * t + 1.3 * math.sin(X_ * .0052 - .3 * t)) + math.sin((X_ * .8 + Y_) * .0092 + .9 * t) + math.sin(math.hypot(X_ - 540 - 260 * math.sin(.31 * t), Y_ - 900 - 200 * math.cos(.23 * t)) * .0145 - 1.1 * t))
                v = v * 1.7 + ph * .1 + .06 * t
                j = int((v - math.floor(v)) * 256) & 255
                pr, pg, pb = pal[j, 0], pal[j, 1], pal[j, 2]
                sh = 1.08 - .52 * max(0., u - .40)              # darker towards the foot
                pr, pg, pb = pr * (.35 * sh + .65 * min(1., sh)) * (1 - .7 * dry), pg * sh * min(1., sh) * (1 - dry), pb * (.7 + .3 * min(1., sh)) * (1 - .35 * dry)
                f = lit[y, x] * max(0., 1 - e / 15.)            # a bevel
                if f > 0:
                    f = min(1., f * 1.15) * .75
                    pr, pg, pb = pr + (255 - pr) * f, pg + (250 - pg) * f, pb + (255 - pb) * f
                else:
                    f = 1 + .55 * f
                    pr, pg, pb = pr * f, pg * f * f, pb * (1 + .6 * (f - 1))
                s = .80 * max(0., 1 - abs(e - .052 * h * P) / max(3., .015 * h * P)) * min(1., max(0., lit[y, x] * 3.2 - .75)) * min(1., h * P / 220.)
                pr, pg, pb = pr + (255 - pr) * s, pg + (255 - pg) * s, pb + (255 - pb) * s
                r, g, b = r + (pr - r) * k, g + (pg - g) * k, b + (pb - b) * k
            LC[0, Y, x] += (r * light - LC[0, Y, x]) * al
            LC[1, Y, x] += (g * light - LC[1, Y, x]) * al
            LC[2, Y, x] += (b * light - LC[2, Y, x]) * al
            LA[Y, x] += (1 - LA[Y, x]) * al


def put(LC, LA, text, h, y, t, pal=PLASMA[0], x=540., fit=960, tall=False, kind="", wild=1., gap=None, weight=None, seed=3, move=None, light=1., line=.075, block=(-.12, .16), wide=.05, ph=0., grit=1.):
    """A word onto the layer of the letters. y: base line in dots."""
    L, hh = _piece(text, h, x, y, fit, tall, kind, wild, gap, weight, seed, (line + wide - block[0], line + wide))
    q = np.concatenate([p for l in L for p in l["polys"]])
    reach, mv, f = 0., None, FINE / P
    if move:                                                   # move works in dots
        r = [move(i, l["mid"][0] / f) for i, l in enumerate(L)]
        if all(abs(v[0]) > W * 1.15 for v in r):
            return
        reach = max(abs(v[1]) + 200 * abs(v[2]) for v in r) * f
        mv = lambda i, l: (r[i][0] * f, r[i][1] * f) + r[i][2:]
    y0 = int(max(0, math.floor(q[:, 1].min() - hh * .25 - reach))) // FINE
    y1 = int(min(GH * FINE, math.ceil(q[:, 1].max() + hh * .35 + reach))) // FINE
    m = jola.masks(L, GW * FINE, (y1 - y0) * FINE, y0=y0 * FINE, line=line, block=block, wide=wide, move=mv)
    m["lit"] = _calm(m["lit"].astype(np.float32), m["fill"].astype(np.float32), 4)
    d = [_down(np.ascontiguousarray(m[k].astype(np.float32)), FINE) for k in ("fill", "line", "block", "wide", "edge", "lit")]
    d[4] /= FINE
    _face(LC, LA, y0, *d, np.ascontiguousarray(m["who"][::FINE, ::FINE].astype(np.float32)), pal, float(t), float(y / P - hh / FINE), float(hh / FINE), float(light), P, float(ph), float(grit))


# ---------------------------------------------------------------- the sea
@njit(cache=True, parallel=True)
def _sea(U, LC, LA, shore, out, yw, t, mx, beat, glow, crest, push, P):
    """Everything above the line once more, upside down, in lines that waver: narrow ones far away, broad ones near us.
    shore: where the water begins in each column (the town is mirrored there), yw: the line under the letters. crest, push: a swell that rolls towards us, so many dots below the line and so strong."""
    H, W = out.shape[1:]
    for y in prange(H):
        D = max(0., (y - yw + .5) * P)                         # dots below the line
        d = D / ((H - yw) * P)
        f = 7.4 * math.log(D + 52.)                            # waves in perspective
        z = math.floor(f * 6.5)                                # the raster lines: each has a shift of its own
        own = _hash(int(z), 3, 11) - .5
        roll = push * math.exp(-((D - crest) / (16. + .13 * crest)) ** 2)
        A = ((1.5 + 27. * d) * (1 + .5 * beat) + (10. + 30. * d) * roll) / P
        own = .55 * own * math.sin(1.7 * t + 9. * own + 2.2 * z)
        soft = (.5 + 4. * d) / P
        for x in range(W):
            if y < shore[x]:
                a = LA[y, x]
                for c in range(3):
                    out[c, y, x] = U[c, y, x] * (1 - a) + LC[c, y, x] * a
                continue
            X = (x - W / 2) * P / (1 + 1.5 * d)
            row = .50 * math.sin(f * 3.1 - 2.2 * t + X * .0045) + .36 * math.sin(f * 7.7 + 1.6 * t + 1. - X * .007) + own
            w = .6 * math.sin(f * 5.3 + X * .015 + 1.9 * t) + .4 * math.sin(f * 9.1 - X * .024 - 2.7 * t)
            dx = A * (row + .55 * w)
            dy = (1.0 + 15. * d) / P * 1.5 * w * (1 + .35 * beat)
            sr = sg = sb = 0.
            for q in range(3):
                sx = min(W - 1.001, max(0., x + dx + (q - 1) * soft))
                i = int(sx); fx = sx - i
                k = shore[i]
                j = min(k - 1, max(0, int(k - 1 - (y - shore[x]) * 1.30 - abs(dy) * .7)))
                n = int(yw - 1 - (y - yw) * 1.30 - dy)
                r, g, b = U[0, j, i], U[1, j, i], U[2, j, i]
                if y >= yw and n < yw and n >= 0:
                    a = LA[n, i] * (1 - fx) + LA[n, i + 1] * fx
                    r = r * (1 - a) + (LC[0, n, i] * (1 - fx) + LC[0, n, i + 1] * fx) * a
                    g = g * (1 - a) + (LC[1, n, i] * (1 - fx) + LC[1, n, i + 1] * fx) * a
                    b = b * (1 - a) + (LC[2, n, i] * (1 - fx) + LC[2, n, i + 1] * fx) * a
                sr += r / 3; sg += g / 3; sb += b / 3
            # bluer and darker towards us; flat lenses of open water lie in the mirror, more and more of them
            far = 1 - .46 * d
            sr, sg, sb = sr * .57 * far + 6., sg * .51 * far + 3., sb * .90 * far + 26.
            g = _noise(X / 150. + .35 * t, f * 5.2 - .9 * t, 51) * .62 + _noise(X / 62. - .5 * t, f * 11. + 1.3 * t, 52) * .38
            k = min(1., max(0., (g - (.74 - .22 * d)) * 9.)) * (.45 + .40 * d)
            u = min(1., max(0., ((.24 + .10 * d) - g) * 9.)) * (.16 + .22 * d)
            sr += (17. - sr) * k + (92. - sr) * u; sg += (7. - sg) * k + (50. - sg) * u; sb += (64. - sb) * k + (214. - sb) * u
            k = roll * (.30 + .30 * w)                         # its crest catches the light
            if k > 0:
                sr += (150. - sr) * k; sg += (96. - sg) * k; sb += (255. - sb) * k
            # the way of the moon
            k = math.exp(-((x - mx) * P / (46. + 250. * d)) ** 2) * glow
            s = math.sin(f * 11.3 + X * .045 + 3.1 * t) * math.sin(f * 17.9 - X * .061 - 2.2 * t) + .3 * w
            s = min(1., max(0., (s - .58) * 6.)) * k * (.8 + .4 * beat) * (1 - .65 * d)
            out[0, y, x], out[1, y, x], out[2, y, x] = sr + (178. - sr) * s, sg + (170. - sg) * s, sb + (255. - sb) * s


# ---------------------------------------------------------------- the small letters
FONT = str(HERE.parent / "common" / "xmas" / "fonts" / "DejaVuSansMono-Bold.ttf")


LILAC, PINK = ((206, 170, 255), (255, 250, 255), (176, 206, 255)), ((255, 132, 226), (255, 240, 250), (255, 96, 208))      # top, middle, bottom


@lru_cache(None)
def _tag(text, size, rim):
    f = ImageFont.truetype(FONT, size)
    w = int(f.getlength(text)) + 2 * rim + 4
    im, on = (Image.new("L", (w, int(size * 1.4) + 2 * rim)) for _ in range(2))
    at = (rim + 1, int(size * 1.02) + rim)
    ImageDraw.Draw(im).text(at, text, font=f, fill=255, anchor="ls")
    ImageDraw.Draw(on).text(at, text, font=f, fill=255, anchor="ls", stroke_width=rim)
    return np.asarray(im, np.float32) / 255, np.asarray(on, np.float32) / 255


def tag(out, text, x, y, hue, light=1., align="l", size=15, rim=3, p=P):
    """Small letters that stand in the water, on the same grid as the big ones: p dots to a pixel, size and rim in pixels. Chrome, a dark rim, no box. x: left or right end, y: base line, in dots."""
    a, on = _tag(text, size, rim)
    up = int(size * 1.02) + rim
    x0, y0 = (x // p - rim - 1 if align == "l" else x // p - a.shape[1] + rim + 1) * p, (y // p - up) * p
    v = np.clip((np.arange(len(a)) - (up - size * .74)) / (size * .74), 0, 1)
    col = np.stack([np.interp(v, (0, .45, 1), [h[c] for h in hue]) for c in (1, 2, 0)])[:, :, None]
    a, on, col = a.repeat(p, 0).repeat(p, 1), on.repeat(p, 0).repeat(p, 1), col.repeat(p, 1)
    q = out[:, y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
    a, on, col = a[:q.shape[1], :q.shape[2]] * light, on[:q.shape[1], :q.shape[2]] * light, col[:, :q.shape[1]]
    v = q * (1 - on) + on * np.array((3, 28, 10), np.float32)[:, None, None]
    q[:] = (v * (1 - a) + a * col).astype(np.uint8)


def small(out, k):
    """Where and by whom: low in the water, from shortly after the drop to the end."""
    tag(out, "Tórshavn", 135, 1716, LILAC, k)
    tag(out, "Secret location TBA", 945, 1716, PINK, k, "r")
    tag(out, "Hosted by Gorilla Undirgrundin", 135, 1779, LILAC, k)


def sign(out, light=1.):
    """Who made the picture: small, right in the corner at the bottom right."""
    tag(out, "artscii by hack.fo", 1068, 1902, ((206, 176, 255),) * 3, light, "r", 12, 3, 2)


# ---------------------------------------------------------------- the ride
_r = np.linspace(0, 1, 1025)
_v = _r ** 1.6 * (1 - _r) ** 2.9                               # how fast: it sets off softly and brakes for longer
GLIDE = np.concatenate([[0], np.cumsum((_v[1:] + _v[:-1]) / 2)]); GLIDE /= GLIDE[-1]


def glide(u):
    return float(np.interp(u, _r, GLIDE))


FAR = 1240.                                                    # dots from one word to the next one behind it


def ride(b, came, gone, long=.30, lag=.04, high=1., row=0., t=0., long0=None, swell=None):
    """Letters on the wave, one behind the other. came: the bar at which the word stands, gone: at which the next one stands. row: how much later this line is."""
    def f(i, x0):
        X = x0 / W
        q = 0.
        for hit, side in ((came, 1.), (gone, 0.)):             # the word that comes hangs on to the one that goes
            if hit is not None:
                n = long0 if side and long0 else long
                q += FAR * (side - glide((b - (hit - .75 * n - lag) - lag * (X + side) - row) / n))
        x = x0 + q
        env = min(1., abs(q) / 420.) ** .8
        w = TAU * x / 1150. + 2.2 * t
        a = 118. * env * high
        dy = -a * math.sin(w) - 5. * math.sin(TAU * x / 900. + 1.9 * t) * (1 - env)
        turn = -a * math.cos(w) * TAU / 1150. * .9 - .010 * math.cos(TAU * x / 900. + 1.9 * t) * (1 - env)
        if swell is not None and b > swell:                    # one wave runs through the word that stands
            v = (b - swell) / .34
            z = (x - (-160. + 1400. * v)) / 150.
            g = 52. * math.exp(-z * z) * max(0., 1 - .45 * v)
            dy, turn = dy - g, turn + g * 2 * z / 150. * .8
        return (q, dy, turn, 1., 1., 0.)
    return f


# ---------------------------------------------------------------- the film
WORDS = [("GET", 78.25, 78.75, 560, 1, "lr"), ("READY", 78.75, 79.25, 470, 0, "lr"), ("FOR", 79.25, 79.86, 560, 1, "r")]      # no blade under the F: it would read as an E
SHOW = [  # who: lines (text, height, base line, blades, lag of the line), palette. Small ones come last and lie on top. Places measured by fit2.py: 78 dots under the date, 30 between two names
    ([("BRYNJOLFUR", 320, 1000, "lr", 0.)], 1),
    ([("ANTHONY", 206, 861, "", 0.), ("CHARLES", 206, 1195, "lr", .014)], 0),
    ([("DAGMAR", 405, 1120, "lr", 0.)], 1),
    ([("JVNTOR", 192, 860, "", 0.), ("TRYGVII", 192, 1210, "", .014), ("X", 92, 1000, "", .007)], 0),
    ([("SOLMUNDE", 204, 857, "", 0.), ("BARA MARIN", 204, 1201, "l", .014), ("X", 92, 983, "", .007)], 1),
]
ALL = [("BRYNJOLFUR", 0), ("ANTHONY CHARLES", 1), ("DAGMAR", 0), ("JVNTORxTRYGVII", 1), ("SOLMUNDE x BARA MARIN", 0)]
ROW0, ROW, TALL = 664, 168, 92                                 # the closing line-up: first base line, from row to row, height


def how(n, kind, pal):
    """How the name of an act is drawn on its own screen."""
    big = n[:2] == "BR"
    return dict(pal=PLASMA[4 + pal if len(n) == 1 else pal], fit=915 if kind else 940, tall=len(n) > 1, kind=kind, wild=.8, weight=(.88, .62) if big else None, gap=2.5 if big else None, grit=0. if len(n) == 1 else .55 if big else .85)


def picture(b, raw=False):
    from xmas import clips_ctrip as Q
    s = score()
    i = min(s.n - 1, max(0, int(round((b - s.b0) * 4 * s.spb * 60))))
    t = (b - B0) * BAR
    kick, snare = dying(b, KICKS, 9.), dying(b, SNARES, 7.)
    beat = max(kick, .6 * snare)
    up = sm((b - (DROP - .036)) / .042)                          # before the drop: moon behind clouds, few lights
    a, m, _ = Q.taken(Q.moment(s, b, i, eye(b), look=dict(WIN=5. + 3. * up + 2. * beat, LAMP=2.6, AUPH=t)))
    U = np.zeros((3, GH, GW), np.float32)
    line = water(b)
    mx, my, mr = (690. - 60. * (b - B0) / 11.) / P, (620. - 11. * (b - B0)) / P, 352. / P
    glow = .50 + .50 * up
    _back(np.ascontiguousarray(a, np.float32), np.ascontiguousarray(m).astype(np.int64), U, P, float(t), line / P, mx, my, mr, 1.05 + .45 * up, glow, float(up * (.05 + .26 * dying(b, [DROP], 2.2) + .035 * beat)), NIGHT, ROSE, MOONLIT, SKY, MOON)
    LC, LA = np.zeros((3, GH, GW), np.float32), np.zeros((GH, GW), np.float32)
    if b < DROP + .1:
        for w, came, gone, h, pal, kind in WORDS:
            if came - .45 < b < gone + .25:
                put(LC, LA, w, h, 950, t, pal=PLASMA[pal], fit=865, gap=5., tall=True, kind=kind, line=.058, block=(-.09, .12), wide=.036, move=ride(b, came, gone, .24, .03, .8, t=t, long0=.50 if w == "GET" else None), ph=came)
    if 81.5 < b < 87.3:
        for k, (lines, pal) in enumerate(SHOW):
            if 82 + k - .45 < b < 83 + k + .3:
                for n, h, y, kind, row in lines:
                    put(LC, LA, n, h, y, t, move=ride(b, 82. + k, 83. + k, row=row, high=.85, t=t), ph=.9 * k, **how(n, kind, pal))
    if b >= DROP - .35:
        u = sm((b - 81.60) / .34)                              # from the middle of the picture up to its place
        big = 1 - u
        mv = ride(b, DROP, None, .26, .04, 1., t=t, swell=DROP + .03); grit = .4 + .3 * big
        hue = [PLASMA[j] * big + PLASMA[2 + j] * (1 - big) for j in (0, 1)]
        put(LC, LA, "26 DECEMBER", 104 + 38 * big, 480 + 648 * big, t, pal=hue[1], fit=930, tall=True, wild=.4, line=.09, wide=.07, move=ride(b, DROP + .25, None, .26, .04, .8, t=t + 1.), ph=1., grit=.4)
        put(LC, LA, "JÓLABASS", 137 + 183 * big, 298 + 572 * big, t, pal=hue[0], fit=905 + 55 * big, tall=True, kind="", move=mv, grit=grit, block=(-.12, .10 + .06 * big))
    if b > 86.5:                                               # everybody, once, together
        for k, (n, pal) in enumerate(ALL):
            put(LC, LA, n, TALL, ROW0 + ROW * k, t, pal=PLASMA[2 + pal], fit=1000, tall=True, wild=.45, gap=4. if n[0] == "J" else None, line=.095, wide=.075, block=(-.10, .13), move=ride(b, 87. + .04 * k, None, .32, .05, .45, t=t + .4 * k), ph=.7 * k, grit=.35)
    rolled = (b - math.floor(b)) / .85                         # with every bar a swell rolls in, a great one with the drop
    push = 0. if b < DROP else (1. if b < 81 else .42) * max(0., 1 - rolled) ** .7
    G = np.zeros((3, GH, GW), np.float32)
    _sea(U, LC, LA, coast(m), G, int(round(line / P)), float(t), mx, float(beat * up), glow, 760. * rolled ** 1.6, float(push), P)
    g = np.clip(G + .5, 0, 255).astype(np.uint8)[[1, 2, 0]]
    out = g.repeat(P, 1).repeat(P, 2)
    if out.shape[1] < H:
        out = np.pad(out, ((0, 0), (0, H - out.shape[1]), (0, 0)), mode="edge")
    out = np.ascontiguousarray(out)
    if b >= DROP + .5:                                         # where and by whom: small, from the drop to the end
        k = min(1., (b - DROP - .5) / .10)
        small(out, k)
        sign(out, k)
    return out


def piece(job):
    a, b, path = job
    import make
    enc = make.encoder(path, FPS, 12, 160, 1080, "veryfast")
    for i in range(a, b):
        enc.stdin.write(picture(B0 + i / FPS / BAR).tobytes())
    enc.stdin.close(); assert enc.wait() == 0
    return b - a


def film(path):
    import multiprocessing as mp, make, tempfile
    n = round((B1 - B0) * BAR * FPS)
    s = score()
    t0 = s.f0 / 60 + (B0 - s.b0) * BAR
    k = 9
    e = np.linspace(0, n, k + 1).round().astype(int)
    with tempfile.TemporaryDirectory(dir=HERE / "out") as tmp:
        jobs = [(int(p), int(q), f"{tmp}/{j:02d}.mp4") for j, (p, q) in enumerate(zip(e, e[1:]))]
        with mp.get_context("spawn").Pool(int(os.environ.get("JOBS", 3))) as pool:
            print(sum(pool.imap_unordered(piece, jobs)), "frames")
        make.sound(SONG, t0, t0 + n / FPS, f"{tmp}/a.wav", fade_out=.05)
        shutil.copy(f"{tmp}/a.wav", path + ".wav")             # fade.py takes the song from here, so that it is encoded only once
        open(f"{tmp}/l.txt", "w").write("".join(f"file '{j[2]}'\n" for j in jobs))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/l.txt", "-i", f"{tmp}/a.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", path], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "film":
        film(sys.argv[2])
    else:
        bars = [float(v) for v in sys.argv[3:]]
        cols = min(len(bars), int(os.environ.get("COLS", 5)))
        ims, w = [], int(os.environ.get("WIDE", 540))
        for b in bars:
            t = time.time(); o = picture(b); print(b, round(time.time() - t, 2), flush=True)
            ims.append(np.asarray(Image.fromarray(o[[2, 0, 1]].transpose(1, 2, 0)).resize((w, w * 16 // 9), Image.LANCZOS)))
        ims += [np.zeros_like(ims[0])] * (-len(ims) % cols)
        Image.fromarray(np.concatenate([np.concatenate(ims[j:j + cols], 1) for j in range(0, len(ims), cols)])).save(sys.argv[2])
