"""jolabass_short5_ascii_vector: Tórshavn in small dim characters, in front of it the words as solid plates that turn like a sign in the wind, cut by rays and printed in characters (vec.py).
python film.py film out.mp4 | python film.py stills out.png bar bar ...   (env SIGNATURE: the words in the corner; DRAFT: letters over a still town, without the engine)

Bars (134 BPM): the town fades in from 30.75, GET 31, READY 31.25, FOR 31.5, drop JÓLABASS 32 with 26 DECEMBER 32.25, acts 34 35 36 37 38, everybody 39 (on the back of the last sign), the hit on 40 at full level, then the song goes until 40.95."""
import math, os, subprocess, sys, time
from functools import lru_cache
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
from numba import njit
from PIL import Image, ImageDraw, ImageFont
from xmas import jola
import vec

SONG, VERSION, BPM = "comedown", "trip", 134.
B0, B1, DROP, FPS = 30.75, 40.95, 32., 30
BAR = 240 / BPM                                               # seconds
W, H = 1080, 1920
TAU = 2 * math.pi
KICKS = [31., 31.125, 31.25, 31.375, 31.4375] + [b + k / 16 for b in range(32, 41) for k in (0, 8)]
CLAPS = [b + k / 16 for b in range(32, 39) for k in (4, 12)] + [39 + k / 16 for k in (4, 11, 13, 14, 15)] + [40.25, 40.75]
FILL = [39 + k / 16 for k in (4, 11, 13, 14, 15)]              # the five claps of the fill: one for every act of the line-up

# ---------------------------------------------------------------- colours (RGB), from night to light
ICE, LAV, PINK = 0, 1, 2
#   what kind:      -     1 the polished front, 2 the chamfer round it, 3 the walls. INK: the characters. BODY: what is seen between them
INK = np.array([
    [[(0, 0, 0)] * 5, [(20, 40, 170), (52, 112, 250), (104, 192, 255), (196, 240, 255), (255, 255, 255)], [(34, 44, 170), (84, 120, 244), (150, 205, 255), (226, 246, 255), (255, 255, 255)], [(38, 10, 104), (72, 28, 180), (118, 62, 238), (166, 112, 255), (216, 184, 255)]],
    [[(0, 0, 0)] * 5, [(58, 20, 160), (122, 72, 248), (182, 136, 255), (230, 206, 255), (255, 253, 255)], [(72, 26, 170), (134, 92, 246), (204, 172, 255), (242, 230, 255), (255, 255, 255)], [(38, 10, 104), (72, 26, 180), (110, 56, 238), (150, 104, 255), (206, 180, 255)]],
    [[(0, 0, 0)] * 5, [(112, 6, 104), (226, 28, 168), (255, 92, 210), (255, 178, 236), (255, 252, 255)], [(120, 14, 120), (222, 56, 186), (255, 150, 230), (255, 220, 246), (255, 255, 255)], [(50, 8, 104), (92, 22, 170), (140, 44, 226), (186, 90, 250), (230, 170, 255)]],
], np.float32)
BODY = np.array([
    [[(0, 0, 0)] * 5, [(4, 6, 52), (8, 24, 118), (14, 62, 190), (38, 122, 236), (132, 206, 255)], [(8, 8, 62), (18, 32, 138), (40, 84, 204), (90, 160, 246), (176, 226, 255)], [(7, 2, 26), (16, 5, 58), (32, 12, 104), (58, 26, 160), (104, 66, 220)]],
    [[(0, 0, 0)] * 5, [(18, 4, 58), (46, 14, 134), (88, 42, 204), (138, 86, 246), (208, 172, 255)], [(22, 6, 66), (54, 24, 142), (98, 62, 208), (156, 116, 248), (216, 190, 255)], [(7, 2, 26), (16, 5, 58), (30, 11, 104), (52, 24, 160), (96, 62, 220)]],
    [[(0, 0, 0)] * 5, [(42, 2, 50), (100, 6, 92), (178, 16, 142), (238, 58, 188), (255, 156, 228)], [(46, 4, 58), (108, 14, 104), (184, 40, 158), (240, 100, 204), (255, 180, 236)], [(11, 2, 28), (24, 4, 60), (46, 10, 104), (78, 20, 150), (130, 52, 206)]],
], np.float32)
#         night                                                      light
FAR = np.array([
    [(12, 5, 38), (52, 22, 136), (94, 54, 206), (146, 112, 250), (222, 214, 255)],         # 0 town: violet to lavender
    [(16, 3, 36), (96, 14, 116), (178, 28, 160), (240, 80, 204), (255, 200, 240)],         # 1 the red houses
    [(9, 7, 44), (24, 30, 138), (46, 74, 224), (100, 146, 255), (192, 214, 255)],           # 2 ice: water and the foot of the northern lights
], np.float32)


def sm(x):
    x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def dying(b, hits, fall=9.):
    q = [h for h in hits if h <= b + 1e-6]
    return math.exp(-(b - q[-1]) * fall) if q else 0.


def track(*keys):
    """A value on its way through (bar, value), without shooting over (monotone cubic)."""
    t, v = np.array(keys, float).T
    d = np.diff(v) / np.diff(t)
    m = np.zeros(len(t))
    for i in range(1, len(t) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = t[i] - t[i - 1], t[i + 1] - t[i]
            m[i] = 3 * (a + b) / ((2 * b + a) / d[i - 1] + (b + 2 * a) / d[i])
    def f(b):
        if b <= t[0]: return float(v[0])
        if b >= t[-1]: return float(v[-1])
        i = int(np.searchsorted(t, b, side="right")) - 1
        h = t[i + 1] - t[i]; x = (b - t[i]) / h
        return float((1 + 2 * x) * (1 - x) ** 2 * v[i] + x * (1 - x) ** 2 * h * m[i] + x * x * (3 - 2 * x) * v[i + 1] - x * x * (1 - x) * h * m[i + 1])
    return f


# ---------------------------------------------------------------- the town
_S = {}


def score():
    if not _S:
        from xmas import show
        c = show.Clip(SONG, VERSION, 60)
        _S["s"], _S["c"] = c.score, c
    return _S["s"]


def eye(b):
    from xmas import clips_jola as J
    if "e" not in _S:
        _S["e"] = J.way(B0, B1, (30.5, (212., 50., 226.), (46., 9., 22.), 16.2, .665), (31., (205., 46., 217.), (46., 9., 22.), 16.2, .665), (32., (186., 36., 190.), (48., 9., 26.), 16.2, .665),
                        (34., (172., 27., 160.), (50., 9.5, 30.), 16.6, .70), (37., (162., 19., 124.), (54., 10., 34.), 17.6, .735), (39.5, (152., 15., 96.), (57., 10.5, 34.), 18.6, .75), (B1, (146.6, 12.5, 75.), (58., 10.5, 33.), 19., .75), (B1 + .5, (145.4, 12., 69.), (58., 10.5, 33.), 19., .75))
    return _S["e"](b)


FINE = vec.Print(6, 10, 10, 2)                                 # the town, the header, the line-up: 180 x 192 characters
BOLD = vec.Print(9, 15, 15, 1)                                 # the great names: 120 x 128
SEA, AIR = vec.ramp_of(FINE, " .-~=+*%#"), vec.ramp_of(FINE, " .:;!|/lIH#")
TABS = {P: np.stack([vec.ramp_of(P, vec.FACE)] * 2 + [vec.ramp_of(P, ":-=+*%#&@"), vec.ramp_of(P, " .:;!|/iIlH")]) for P in (FINE, BOLD)}


@njit(cache=True)
def _mix(far, R, ice, v, o):
    q = min(3.999, max(0., v * 4)); i = int(q); q -= i
    for c in range(3):
        o[c] = far[R, i, c] * (1 - q) + far[R, i + 1, c] * q
        if ice > 0: o[c] += (far[2, i, c] * (1 - q) + far[2, i + 1, c] * q - o[c]) * ice


@njit(cache=True, fastmath=True)
def _town(pic, a, m, z, soft, ink, edge, far, sea, air, t, expo, dim, glow, ring, power, land):
    """The whole page in characters of 6 x 10. a: light 960 x 540, m: material, z: distance. glow: 0..1 the windows on the beat; ring: how far the light of the drop has run; land: more light on the ground."""
    H, W = 192, 180
    tg = np.zeros(15, np.float32); o = np.zeros(3); p2 = np.zeros(3)
    for y in range(H):
        for x in range(W):
            l = r = tt = 0.; hi = 0.; sky = 0; wet = 0
            for j in range(5):
                for i in range(3):
                    p = a[y * 5 + j, x * 3 + i]
                    q = .30 * p[0] + .50 * p[1] + .32 * p[2]
                    k = m[y * 5 + j, x * 3 + i]
                    sky += k == 0; wet += k == 4
                    tg[j * 3 + i] = 0. if k == 0 else q
                    l += tg[j * 3 + i]; r += p[0] - .5 * (p[1] + p[2]); tt += p[0] + p[1] + p[2] + 1e-6
                    hi = max(hi, tg[j * 3 + i])
            l /= 15
            u, w = x / W, y / H
            d = math.hypot((u - .5) * 1080, (w - .44) * 1700) - ring
            wave = power * math.exp(-(d / (45. if d > 0 else 190.)) ** 2)
            R, g, ice = 0, 0, 0.
            if sky > 8:
                v = 0.; e = 0.
                for n in range(2):                             # two curtains that hang over the hills and drift
                    foot = (.262 if n == 0 else .165) + .034 * math.sin(3.4 * u + .42 * t + n * 2.2) + .014 * math.sin(8.3 * u - .6 * t + n) + .006 * math.sin(19 * u + .9 * t)
                    ray = .56 + .44 * math.sin(38 * u + 1.5 * t + 3 * math.sin(6 * u + .4 * t)) * math.sin(15 * u - .9 * t + n)
                    foot += .030 * (ray - .5)                  # every ray hangs down a little further or less: no closed outline
                    d = (foot - w) * 192
                    q = math.exp(-d / (30. * ray + 10)) if d > 0 else math.exp(d / (8. if n == 0 else 14.))   # a soft foot: a hard one looks like the outline of a hill
                    v += q * (.35 + .65 * ray) * (1. if n == 0 else .35)
                    e += q * q * (1. if n == 0 else .3)
                v = .95 * v * (.82 + .18 * glow) + .24 * math.exp(-w * 13.) * (.6 + .4 * math.sin(23 * u + 1.3 * t) * math.sin(9 * u - .7 * t)) + .10
                d = math.hypot((u - .5) * 1080, (w - .44) * 1700) - ring
                v = min(1., v * (1 + .45 * power * math.exp(-(d / (220. if d > 0 else 300.)) ** 2))) * dim      # the light of the drop only lifts the rays, without a rim: no cloud
                ice = min(1., max(0., (e - .16) / .34)); ice = ice * ice * (3 - 2 * ice)
                g = air[min(63, int(v * 63))]
            else:
                f = .40 * math.exp(-z[y * 5 + 2, x * 3 + 1] / 260.)
                l = (1 - f) * l + f * hi
                v = ((1 - math.exp(-expo * l * (1 + .60 * glow))) ** .62 * .92 + .06) * (land if wet < 8 else 1.)
                R = 1 if r / tt > .20 and l < 1.6 and wet < 8 else 0
                if wet > 7:                                    # long waves that carry the light towards us
                    R = 2 if r / tt < .1 else 0
                    e = max(0., (w - .60) / .40)
                    s = math.sin(y * .92 / (1 + 1.2 * e) + 2.2 * math.sin(u * 5. + y * .07 + t * .8) + t * 1.7) * math.sin(u * 27. / (1 + 1.4 * e) + y * .45 - t * 1.0)
                    v = max(v, .10 + e ** .6 * (.18 + .46 * max(0., s - .05)))
                surf = False
                if wet < 8 and w > .66:                        # a thin bright line where the land meets the water
                    for j, i in ((1, 0), (0, 1), (0, -1)):
                        yy, xx = min(H - 1, y + j), min(W - 1, max(0, x + i))
                        surf = surf or m[yy * 5 + 2, xx * 3 + 1] == 4
                    if surf: R, v = 2, max(v, .34 + .62 * max(0., .25 + math.sin(x * .37 + y * .61 + t * 1.5) * math.sin(x * .17 - y * .29 - t * .8)))   # broken up, as foam is
                v = min(1., max(v, min(.72, v + .55 * wave))) * dim
                if wet > 7 or surf:
                    g = sea[min(63, int(v * 63))]
                else:
                    q = (.35 + .65 * v) / max(hi, 1e-4)
                    best = 1e9
                    for c in edge:
                        s = 0.
                        for j in range(15):
                            k = soft[c, j] - tg[j] * q * 1.1
                            s += k * k
                            if s > best: break
                        if s < best: best, g = s, c
            _mix(far, R, ice, v, o)
            _mix(far, R, ice, v * .42 + .04, p2)                 # between the characters the same colour, deeper: never grey
            for j in range(10):
                for i in range(6):
                    s = ink[g, j, i]
                    for c, k in ((0, 1), (1, 2), (2, 0)):
                        pic[c, y * 10 + j, x * 6 + i] = np.uint8(o[k] * s + p2[k] * .54 * (1 - s))


# ---------------------------------------------------------------- the words as bodies
def line_(text, h, y, fit=940, hue=ICE, wild=.8, gap=2.5, weight=None, x=540., tall=True, seed=3, space=30.):
    n = len(text)
    L = jola.lay(text, h, x, y, fit=fit, wild=wild, gap=gap, seed=seed, space=space, weight=weight or (1. if n < 7 else .92 if n < 9 else .84))
    k = np.median([l["k"] for l in L]) * 100
    for l in L:
        if l["ch"] == "Ó":                                     # the accent closer to its letter
            l["polys"][-1] = (l["polys"][-1] - l["mid"]) * (1., .86) + l["mid"] + (0., h * .0)
        if tall:                                               # as high as asked, however narrow it had to become
            Z = np.array((1., h / k))
            l["polys"] = [(p - (0, y)) * Z + (0, y) for p in l["polys"]]
            l["mid"] = (l["mid"] - (0, y)) * Z + (0, y)
        l["span"], l["hue"] = (y - (h if tall else k), y), hue
    return L


def bar_(x0, x1, y, w0, w1, lift, hue):
    """A blade under a word, broad on one side, running out to a point on the other."""
    p, n = [], 9
    for v in np.linspace(0, 1, n):
        p.append(((x0 + (x1 - x0) * v, y + lift * v * v), w0 + (w1 - w0) * v ** .8))
    P = [np.array([(a[0], a[1] - u / 2), (b[0], b[1] - w / 2), (b[0], b[1] + w / 2), (a[0], a[1] + u / 2)]) for (a, u), (b, w) in zip(p, p[1:])]
    return [dict(ch="~", polys=P, lines=[], mid=np.array(((x0 + x1) / 2, y)), k=1., h=100., w=10., i=-1, span=(y - max(w0, w1) * .7, y + max(w0, w1) * .7), hue=hue)]


def shift(L, dy):
    for l in L:
        l["polys"], l["mid"], l["span"] = [p + (0, dy) for p in l["polys"]], l["mid"] + (0, dy), (l["span"][0] + dy, l["span"][1] + dy)
    return L


def ink_of(L):
    """Which dots a line covers (1080 x 1920), its outline between the letters included."""
    m = jola.masks(L, W, H, line=.02, block=(0., 0.), wide=0.)["fill"]
    return m > .5


def below(A, B, gap):
    """Moves line B so far down or up that its rim stands exactly gap dots from the rim of A."""
    far = jola._edt((~ink_of(A)).astype(np.uint8))
    top = lambda L: min(p[:, 1].min() for l in L for p in l["polys"])
    low = max(p[:, 1].max() for l in A for p in l["polys"])
    shift(B, low - 170 - top(B))
    m = ink_of(B)
    e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
    y, x = np.nonzero(e)
    dy = 0
    while dy < 500:
        d = far[np.clip(y + dy, 0, H - 1), x].min()
        if d >= gap: break
        dy += max(1, int(gap - d))
    return shift(B, dy)


def top_at(L, y):
    return shift(L, y - min(p[:, 1].min() for l in L for p in l["polys"]))


HUE = {0: ICE, 1: LAV, 2: ICE, 3: LAV, 4: ICE}
UNDER = 604.                                                   # upper edge of the great names: 70 to 90 dots of air under the date


def pair(a, b, x=None, gap=30., lift=0.):
    """Two lines that are one act; the x lies over the gap (lift: so much higher)."""
    top_at(a, UNDER); below(a, b, gap)
    if x:
        lo = np.median([l["span"][1] for l in a]); hi = np.median([l["span"][0] for l in b])
        h = x[0]["span"][1] - x[0]["span"][0]
        shift(x, (lo + hi) / 2 + h * (.0 if x[0]["ch"] == "x" else .5) - x[0]["span"][1] + (h * .33 if x[0]["ch"] == "x" else 0) - lift)
        q = np.concatenate(x[0]["polys"])[:, 1]                # its own horizon: bright above, like the great letters
        x[0]["span"] = (q.min(), q.max() + .12 * np.ptp(q))
    return a + b + (x or [])


@lru_cache(None)
def rows():
    """The closing line-up: five even rows, one for every act, tight."""
    R = [line_("BRYNJOLFUR", 122, 700, 800, HUE[0], .45), line_("ANTHONY CHARLES", 122, 860, 960, HUE[1], .45), line_("DAGMAR", 122, 1000, 560, HUE[2], .45),
         line_("JVNTORxTRYGVII", 122, 1160, 960, HUE[3], .45, gap=3.), line_("SOLMUNDE x BARA MARIN", 122, 1320, 990, HUE[4], .35, gap=3., space=23., weight=.86)]
    top_at(R[0], 556.)
    for u, v, g in zip(R, R[1:], (14., 13., 13., 18.)): below(u, v, g)
    return R


@lru_cache(None)
def body(who):
    """name -> distance field and its fellows, and where the axis stands in it."""
    if who == "GET": L = bar_(150, 930, 1172, 64, 6, -34, ICE) + line_("GET", 540, 1100, 900, ICE, 1.2)
    elif who == "READY": L = line_("READY", 540, 1130, 930, LAV, 1.2)
    elif who == "FOR": L = bar_(930, 150, 1172, 64, 6, -34, ICE) + line_("FOR", 540, 1100, 900, ICE, 1.2)
    elif who == "DROP": L = line_("JÓLABASS", 370, 1010, 955, ICE, .8, gap=4., weight=.88)
    elif who == "DATE": L = below(line_("JÓLABASS", 370, 1010, 955, ICE, .8, gap=4., weight=.88), line_("26 DECEMBER", 190, 1236, 930, PINK, .5, seed=5), 22.)
    elif who == "head": L = line_("JÓLABASS", 170, 331, 900, ICE, .8)
    elif who == "day": L = line_("26 DECEMBER", 128, 504, 830, PINK, .4, seed=5)
    elif who == 0: L = top_at(line_("BRYNJOLFUR", 440, 1200, 970, HUE[0], .6, gap=6.5, weight=.78), UNDER)
    elif who == 1: L = pair(line_("ANTHONY", 340, 1000, 935, HUE[1], .8), line_("CHARLES", 340, 1350, 935, HUE[1], .8), None, 14.)
    elif who == 2: L = top_at(line_("DAGMAR", 520, 1290, 950, HUE[2], .8), UNDER)
    elif who == 3: L = pair(line_("JVNTOR", 330, 978, 930, HUE[3], .8), line_("TRYGVII", 330, 1380, 930, HUE[3], .7, gap=4.), line_("x", 165, 1086, 200, HUE[3], .2, x=505.), 40., 10.)   # clear of the Y, or it reads as its accent
    elif who == 4: L = pair(line_("SOLMUNDE", 326, 982, 950, HUE[4], .6, gap=6., weight=.84), line_("BARA MARIN", 326, 1404, 965, HUE[4], .5, gap=7.5, weight=.78, space=40.), line_("X", 118, 1078, 200, HUE[4], .2))
    elif who == "all": L = sum(rows(), [])                     # the back of the last sign
    else: L = rows()[int(who[3])]
    F, FH, FC, (x0, y0) = vec.field(L, line=.05 if not str(who).startswith(("all", "day")) else .06)
    yc = y0 + F.shape[0] / 2
    return F, FH, FC, 540. - x0, yc - y0, yc


NOBODY = (np.full((2, 2), 40., np.float32), np.zeros((2, 2), np.float32), np.zeros((2, 2), np.int16), 0., 0., 0.)
EYE, DIST = 960., 1500.


class Page:
    """What is cast for one kind of characters."""
    def __init__(self):
        self.out, self.col, self.zb = np.zeros((H, W), np.float32), np.zeros((H, W), np.int16), np.full((H, W), 1e9, np.float32)
        self.y0, self.y1 = H, 0

    def plate(self, front, back, deg, thick, z=0., x=540., bev=16., amt=1., amt2=1., dy=0.):
        """A sign: front (a name of body()) and what is on its back, which only stands out of the plate once that is turned towards us."""
        A = body(front)
        B = body(back) if back is not None else NOBODY
        a = (deg + 180) % 360 - 180
        t0 = thick * sm((115 - abs(a)) / 40) if back is not None else thick
        t1 = thick * sm((abs(a) - 65) / 40) if back is not None else 0.
        yc = A[5] + dy
        hh = max(A[4], B[4]) * DIST / max(300., DIST + z - 560 * abs(math.sin(math.radians(deg)))) + 30
        m = EYE + (yc - EYE) * DIST / (DIST + z)
        y0, y1 = int(max(0, m - hh * 1.15)), int(min(H, m + hh * 1.15))
        self.y0, self.y1 = min(self.y0, y0), max(self.y1, y1)
        vec.cast(self.out, self.col, self.zb, *A[:5], *B[:5], max(t0, .01), t1, bev, x, yc, z, math.radians(deg), EYE, DIST, float(amt), float(amt2), y0, y1)

    def press(self, pic, P, bright=1.):
        if self.y1 > self.y0:
            vec.press(pic, self.out, self.col, P.ink, P.soft, P.k, vec.EDGE, TABS[P], INK, BODY, self.y0, self.y1, float(bright))


# ---------------------------------------------------------------- the small letters
@lru_cache(None)
def mono(text, size):
    f = ImageFont.truetype(vec.FONT, size)
    im = Image.new("L", (int(f.getlength(text)) + 4, int(size * 1.4)))
    ImageDraw.Draw(im).text((1, int(size * 1.02)), text, font=f, fill=255, anchor="ls")
    return np.asarray(im, np.float32) / 255


def grow(a, r):
    """Every dot becomes a round spot of radius r."""
    q = np.pad(a, r); out = q.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if 0 < dx * dx + dy * dy <= r * r + 1: out = np.maximum(out, np.roll(q, (dy, dx), (0, 1)))
    return out


@lru_cache(None)
def print_(text, size, r):
    a = mono(text, size)
    return np.pad(a, r), grow(a, r)


def write(out, text, size, x, y, top, low, light=1., align="m", upto=None, r=5):
    """Small letters in the picture itself: bright above, coloured below, night close round them. upto: how many characters are there yet."""
    a, d = print_(text, size, r)
    x0 = int(x - (a.shape[1] - 2 * r) * dict(m=.5, l=0., r=1.)[align]) - r; y0 = int(y - size * 1.02) - r
    if upto is not None and upto < len(text):
        n = int(int(max(0, upto)) * (a.shape[1] - 2 * r) / len(text)) + (r if upto >= 1 else 0)
        a, d = a[:, :n], d[:, :n]
        if n < 1: return
    q = out[:, y0:y0 + a.shape[0], x0:x0 + a.shape[1]]
    a, d = a[:q.shape[1], :q.shape[2]] * light, d[:q.shape[1], :q.shape[2]]
    v = np.clip((np.arange(a.shape[0]) - r - size * .25) / (size * .78), 0, 1)[:, None]
    for c, k in ((0, 1), (1, 2), (2, 0)):
        p = q[c] * (1 - .90 * d) + (3, 3, 14)[k] * d * .9
        q[c] = (p * (1 - a) + (top[k] * (1 - v) + low[k] * v) * a).astype(np.uint8)


SIGNATURE = os.environ.get("SIGNATURE", "artscii by hack.fo")


def sign(out, light=1.):
    """Who made the picture: small, right in the corner at the bottom right."""
    write(out, SIGNATURE, 24, 1068, 1904, (232, 226, 255), (188, 172, 255), light=light, align="r", r=4)


def lines(out, b):
    """Where, and by whom: low in the water, from shortly after the drop to the end."""
    if b < 32.5: return
    n = (b - 32.5) / .30 * 31
    write(out, "Tórshavn", 44, 118, 1716, (250, 250, 255), (150, 172, 255), align="l", upto=n)
    write(out, "Secret location TBA", 44, 962, 1716, (255, 236, 250), (255, 96, 208), align="r", upto=n - 11)
    write(out, "Hosted by Gorilla Undirgrundin", 44, 540, 1780, (250, 252, 255), (176, 158, 255), upto=n - 5)


# ---------------------------------------------------------------- the film
SIGNS = ["GET", "READY", "FOR", "DROP", 0, 1, 2, 3, 4, "all"]          # what stands on the sign, one after the other: word n faces us at n * 180 degrees
_k = [(30.89, -90.), (31., -9.), (31.045, 3.), (31.12, 11.), (31.185, 9.), (31.22, 90.), (31.26, 176.), (31.34, 191.), (31.435, 189.), (31.47, 270.), (31.51, 356.), (31.60, 370.), (31.85, 338.), (31.963, 450.), (32.004, 535.),
      (32.10, 552.), (32.58, 527.), (33.10, 552.), (33.58, 528.), (33.82, 546.)]
for _j in range(5):
    _a, _o = 34. + _j, 180. * (4 + _j)
    _k += [(_a - .095, _o - 90), (_a, _o - 7), (_a + .10, _o + 14), (_a + .48, _o - 14), (_a + .82, _o + 7)]
_k += [(38.905, 1530.), (39., 1613.), (39.09, 1628.), (39.34, 1620.)]   # everybody: comes to rest, then every row sways for itself
MADE = {0: (60., 10.), 4: (66., 11.5), 3: (76., 14.), "DROP": (85., 13.), "all": (26., 4.5)}   # thickness and chamfer; narrow letters want a thinner plate
TURN = track(*_k)
_near = track((31.5, 0.), (31.62, 0.), (31.87, 170.), (32.004, -105.), (32.10, 25.), (32.22, 0.), (33., 0.))


def NEAR(b, d=0.):
    """How far off the sign stands: on the drop it slams towards us; from the acts on it swings back while it stands on edge (d: its angle), so that its near side stays in its place."""
    return _near(b) + 480 * math.sin(math.radians(d)) ** 2 * sm((b - 33.6) / .2)


def leave(a):
    """A plate that comes from nowhere or goes there grows out of its edge."""
    return sm((90 - abs(a)) / 34)


def town(b, t):
    if "DRAFT" in os.environ:                                  # a still town from the shelf: to look at the letters without the engine
        d = np.load(HERE / "out" / ("t%d.npz" % max(n for n in (31, 32, 34, 37, 39) if n <= max(b, 31))))
        return d["a"], d["m"], d["z"]
    from xmas import clips_ctrip as Q
    s = score()
    i = min(s.n - 1, max(0, int(round((b - s.b0) * 4 * s.spb * 60))))
    return Q.taken(Q.moment(s, b, i, eye(b), look=dict(WIN=6., LAMP=2.6, AUPH=t)))


def picture(b):
    t = (b - B0) * BAR
    kick, clap = dying(b, KICKS, 9.), dying(b, CLAPS, 7.)
    a, m, z = town(b, t)
    out = np.empty((3, H, W), np.uint8)
    before = b < DROP
    dim = (.80 if before else 1. - .10 * sm((b - 33.85) / .3) - .08 * sm((b - 38.9) / .2))
    ring, power = (400 + (b - DROP) * 1900, max(0., 1 - (b - DROP) / .55) ** 1.2) if not before else (0., 0.)
    _town(out, a, m, z.astype(np.float32), FINE.soft, FINE.ink, vec.EDGE, FAR, SEA, AIR, t, (2.0 if before else 2.7), dim, (.5 * kick if before else max(.6 * kick, clap)), ring, power, 1.4 if before else 1.4 - .4 * sm((b - DROP) / .5))
    big, fine = Page(), Page()
    # the great sign
    th = TURN(b)
    if b < 39.02:
        n = int(math.floor(th / 180 + .5))
        d = th - 180 * n
        k = n + (1 if d > 0 else -1)
        back = SIGNS[k] if 0 <= k < len(SIGNS) else None
        alone = back is None and abs(d) > 45 and n == 0
        q = abs(d) / 180 if back is not None else 0.
        thick, bev = ((1 - q) * u + q * v for u, v in zip(MADE.get(SIGNS[n], (85., 16.)), MADE.get(back, (85., 16.))))
        if alone and abs(d) > 89.5: pass                       # not there yet
        elif n == 9: fine.plate("all", back, d, thick, z=NEAR(b, d), bev=bev, amt=1.08)
        else: big.plate(SIGNS[n], back, d, thick * (leave(d) if alone else 1), z=NEAR(b, d), bev=bev, amt2=1.08 if back == "all" else 1., amt=1 if before else 1 + .10 * clap + (.40 if b < 34 else .20) * math.exp(-(b - max(DROP, min(38., math.floor(b)))) * 7) * (b < 32.9 or b >= 34))
    if 32.17 <= b < 33.905:
        d = -90 * (1 - sm((b - 32.17) / .10)) ** 1.0 + (TURN(b - .05) - 540) * sm((b - 32.2) / .1) if b < 33.70 else TURN(b) - 540 + (TURN(b - .05) - TURN(b)) * (1 - sm((b - 33.70) / .1))
        if abs(d) < 90:
            fine_ = big
            fine_.plate("DATE", None, d, 62 * leave(d), z=NEAR(b, d), bev=11., amt=1 + .14 * clap)
    # the header: from the first act to the end
    if b >= 33.88:
        for who, lag, th_ in (("head", 0., 34.), ("day", .07, 26.)):
            c = b - 33.88                                      # both come as one sign, then each sways for itself
            d = -90 * (1 - sm(c / .12)) + 4 * math.sin((b - 34. - lag) * TAU * .5 + .4) * sm(c / .3)
            if c > 0 and abs(d) < 90:
                fine.plate(who, None, d, th_ * leave(d), z=300 * math.sin(math.radians(d)) ** 2, bev=7. if who == "head" else 5., amt=1.04 + .12 * clap * (who == "day"))
    # everybody, once, together: they came on the back of the last sign, now five signs that sway one after the other
    if b >= 39.02:
        d0 = TURN(b) - 1620
        q = abs(d0) / 180
        for j in range(5):
            hit = max([math.exp(-(b - FILL[j]) * 9)] if b >= FILL[j] else [0.])
            all_ = math.exp(-(b - 40.) * 5) if b >= 40. else 0.
            d = d0 + (9.5 if j < 4 else 6.5) * math.sin((b - 39.) * TAU * .5 - j * .55) * sm((b - 39.1) / .35)
            fine.plate("all%d" % j, None, d, 26 + 40 * q, z=NEAR(b, d0), bev=4.5 + 7 * q, amt=1.08 + .55 * hit + .22 * all_)
    vec.shade(out, big.col, 62., .72)
    if fine.y1: vec.shade(out, fine.col, 40., .78)
    big.press(out, BOLD)
    fine.press(out, FINE)
    lines(out, b)
    if not before:
        sign(out)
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
        open(f"{tmp}/l.txt", "w").write("".join(f"file '{j[2]}'\n" for j in jobs))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{tmp}/l.txt", "-i", f"{tmp}/a.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", path], check=True)


if __name__ == "__main__":
    if sys.argv[1] == "film":
        film(sys.argv[2])
    else:
        bars = [float(v) for v in sys.argv[3:]]
        cols, w = min(len(bars), int(os.environ.get("COLS", 5))), int(os.environ.get("WIDE", 540))
        h = round(H * w / W)
        im = Image.new("RGB", (w * cols, h * -(-len(bars) // cols)))
        for n, b in enumerate(bars):
            t = time.process_time(); o = picture(b); print(b, round(time.process_time() - t, 2), flush=True)
            im.paste(Image.fromarray(o[[2, 0, 1]].transpose(1, 2, 0)).resize((w, h), Image.LANCZOS), (n % cols * w, n // cols * h))
        im.save(sys.argv[2])
