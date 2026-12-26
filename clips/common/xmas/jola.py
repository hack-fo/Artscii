"""jola.py: our own graffiti alphabet. Every letter is written with a broad slanted marker (the nib), so strokes run from thick to thin and end in a cut; arrows grow out of some of them. No font file.

lay(text, h, x, y)      -> list of letters: polygons and centre lines in pixels; h: height of a capital, x: middle (or left/right), y: base line
masks(L, W, H, ...)     -> dict of pictures (H x W): fill, line, block, who, edge, shine, wide  (floats 0..1; edge: pixels in from the rim; who: number of the letter)
Letters may be moved singly: masks(L, move=lambda i, l: (dx, dy, turn, sx, sy, shear)) turns them round their own middle.
paint(out, m, ...)      -> a finished piece on a picture out (3 x H x W, uint8, G B R as in the engine; order="rgb" for plain RGB)"""
import math
from functools import lru_cache

import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw

NIB, FLAT, SLANT = 27., 12.5, math.radians(33)
A = "arrow"
# letter: (width, [stroke, ...]); a stroke is a list of points (x, y[, size of the nib]); 0 = top of a capital, 100 = base line. A at the end: it runs out in an arrow. "c" in front: a round stroke.
G = {
    "A": (72, [[(0, 99, .95), (18, 54), (38, 5)], [(35, 3), (68, 97, 1.05)], [(-8, 81, .62), (58, 71, .72)]]),
    "B": (62, [[(15, 0), (13, 98)], [(0, 9, .9), (40, 8), (52, 26), (20, 47, .8)], [(24, 47, .8), (50, 54), (55, 74), (36, 92), (-2, 93, .8)]]),
    "C": (60, [[(58, 26, .8), (40, 8), (16, 20), (8, 52), (18, 82), (38, 93), (62, 78, .7)]]),
    "D": (66, [[(15, 0), (13, 98)], [(-4, 11, .8), (36, 8), (58, 32), (54, 68), (30, 92), (0, 93, .8)]]),
    "E": (58, [[(60, 5, .75), (18, 12), (10, 48), (13, 90), (60, 88, .8)], [(8, 51), (46, 45, .75)]]),
    "F": (60, [[(66, 3, .78), (16, 12), (14, 60), (10, 104, .8)], [(10, 56), (54, 47, .78)]]),
    "G": (66, [[(62, 18, .8), (38, 7), (14, 22), (8, 54), (20, 86), (42, 92), (58, 84), (57, 53, .95)], [(30, 57, .7), (72, 49, .75)]]),
    "H": (66, [[(13, 0), (12, 102, .85)], [(57, -4, .85), (55, 98)], [(-4, 58, .7), (66, 44, .85)]]),
    "I": (32, [[(16, 4), (15, 96)], [(-2, 10, .75), (34, 6, .7)], [(-2, 94, .7), (34, 90, .75)]]),
    "J": (58, [[(-4, 13, .8), (64, 5, .9)], [(44, 8), (45, 66), (32, 91), (12, 88), (-6, 66, .72), A]]),
    "J2": (52, [[(-2, 12, .8), (62, 5, .85)], [(42, 8), (43, 68), (28, 92), (-2, 80, .75)]]),
    "K": (64, [[(14, 0), (13, 100)], [(62, 0, .8), (20, 52, .9)], [(28, 46), (46, 78), (72, 98, .75), A]]),
    "L": (54, [[(15, -2), (13, 88), (34, 90), (62, 82, .75), A]]),
    "M": (82, [[(6, 102, .8), (14, 6)], [(14, 4), (40, 62)], [(40, 62, .9), (68, 4)], [(68, 2), (74, 98)]]),
    "N": (74, [[(8, 104, .85), (12, 4)], [(12, 3, .92), (62, 96, .92)], [(62, 96), (66, -4, .8)]]),
    "O": (66, [[(36, 6), (12, 26), (8, 60), (28, 93), (52, 78), (58, 42), (36, 6)]]),
    "P": (60, [[(15, 0), (13, 104, .85)], [(-4, 11, .8), (40, 8), (55, 28), (40, 52), (14, 58, .8)]]),
    "Q": (66, [[(36, 6), (12, 26), (8, 60), (28, 93), (52, 78), (58, 42), (36, 6)], [(36, 66), (68, 104, .8)]]),
    "R": (64, [[(15, 0), (13, 100, .9)], [(-4, 11, .8), (40, 8), (54, 26), (38, 48), (14, 54, .8)], [(28, 50), (46, 82), (72, 98, .72)]]),
    "S": (58, [[(60, 20, .78), (40, 7), (16, 16), (14, 36), (48, 56), (52, 76), (34, 92), (4, 84, .8), (-8, 70, .6)]]),
    "T": (60, [[(-8, 16, .8), (68, 5, .85)], [(34, 10), (32, 70), (26, 106, .7)]]),
    "U": (64, [[(12, 0), (11, 66), (28, 92), (50, 80), (55, 50), (57, -4, .85)]]),
    "V": (62, [[(4, -2), (32, 94)], [(30, 95, .9), (62, -2, .85)]]),
    "W": (86, [[(4, -2), (22, 94)], [(22, 94, .9), (42, 34)], [(42, 34), (62, 94)], [(62, 94, .9), (84, -4, .85)]]),
    "X": (62, [[(4, 0), (62, 98)], [(64, -4, .85), (30, 52), (-4, 104, .8)]]),
    "Y": (60, [[(2, -2), (32, 50)], [(64, -4, .85), (34, 52), (22, 106, .72)]]),
    "Z": (60, [[(0, 12, .8), (58, 8)], [(58, 8), (6, 90)], [(4, 91), (66, 86, .75), A]]),
    "x": (40, [[(4, 42, .72), (38, 94, .72)], [(40, 38, .62), (-2, 98, .6)]]),
    "0": (64, [[(36, 6), (12, 26), (8, 60), (28, 93), (52, 78), (58, 42), (36, 6)]]),
    "1": (40, [[(0, 26, .75), (24, 6), (22, 98)]]),
    "2": (66, [[(4, 28, .75), (22, 7), (48, 9), (57, 30), (38, 58), (8, 88), (36, 91), (70, 82, .75)]]),
    "3": (58, [[(2, 14, .8), (30, 6), (50, 20), (26, 46)], [(26, 46), (54, 62), (44, 88), (-2, 88, .7)]]),
    "4": (62, [[(38, 0), (4, 62), (66, 56, .8)], [(46, 34), (42, 104, .8)]]),
    "5": (58, [[(60, 6, .8), (16, 10), (12, 46), (42, 46), (52, 70), (34, 92), (-2, 86, .7)]]),
    "6": (74, [[(56, 0, .8), (28, 18), (9, 54), (16, 86), (42, 94), (66, 78), (62, 56), (40, 45), (16, 58, .8)]]),
    "7": (58, [[(-2, 14, .8), (60, 6), (24, 104, .8)]]),
    "8": (62, [[(48, 10), (18, 12), (16, 34), (52, 60), (46, 88), (14, 88), (12, 64), (50, 34), (48, 10)]]),
    "9": (62, [[(50, 40), (22, 46), (10, 26), (30, 7), (52, 18), (52, 52), (22, 98, .75)]]),
    ".": (24, [[(8, 90, .9), (14, 91, .9)]]),
    "-": (40, [[(0, 54, .9), (40, 48, .9)]]),
}
G["Ó"] = (G["O"][0], G["O"][1] + [[(28, -20, .95), (52, -44, .8)]])
WIDE = 100.


def _nib(k=1., wt=1.):
    c, s = math.cos(SLANT), math.sin(SLANT)
    a, b = NIB * k * wt / 2, FLAT * k ** .6 * wt ** .5 / 2
    return np.array([(a * c + b * s, -a * s + b * c), (a * c - b * s, -a * s - b * c), (-a * c - b * s, a * s - b * c), (-a * c + b * s, a * s + b * c)])


def _hull(p):
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    def half(q):
        h = []
        for v in q:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (v[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (v[0] - h[-2][0]) <= 1e-9:
                h.pop()
            h.append(v)
        return h[:-1]
    return np.array(half(p) + half(p[::-1]))


def _bent(p, bite=.16):
    """Corners cut a little round, as a hand does it; long straight parts stay straight."""
    if len(p) < 3:
        return p
    out, ring = [], np.allclose(p[0, :2], p[-1, :2])
    q = p if not ring else np.concatenate([p[-2:-1], p, p[1:2]])
    if not ring:
        out.append(p[0])
    for a, b, c in zip(q[:-2], q[1:-1], q[2:]):
        u, v = b + (a - b) * bite * 1.6, b + (c - b) * bite * 1.6
        for t in np.linspace(0, 1, 6):
            out.append((1 - t) ** 2 * u + 2 * t * (1 - t) * b + t * t * v)
    if not ring:
        out.append(p[-1])
    else:
        out.append(out[0])
    return np.array(out)


@lru_cache(None)
def shape(ch, wt=1.):
    """(width, convex pieces, centre lines) of a letter, 100 high. wt: weight of the pen."""
    w, strokes = G[ch]
    polys, lines = [], []
    for s in strokes:
        arrow = s[-1] == A
        p = _bent(np.array([(v + (1.,))[:3] for v in (s[:-1] if arrow else s)], float))
        lines.append(p[:, :2])
        for a, b in zip(p[:-1], p[1:]):
            polys.append(_hull(np.concatenate([a[:2] + _nib(a[2], wt), b[:2] + _nib(b[2], wt)])))
        if arrow:
            e, d = p[-1, :2], p[-1, :2] - p[-2, :2]
            d /= np.linalg.norm(d)
            n = np.array((-d[1], d[0]))
            polys.append(np.array([e + d * 27, e - d * 5 + n * 22, e + d * 1, e - d * 5 - n * 22]))
    return w, polys, lines


def lay(text, h, x=540., y=400., gap=2., wild=1., seed=3, space=30., fit=None, align="m", ends=1.10, lean=-.06, weight=1.):
    """Letters of a line of text. gap: distance in hundredths of h (below 0: they overlap). wild: how much they dance. fit: greatest width in pixels. ends: how much bigger the first and the last letter are. weight: of the pen (.8 for long names)."""
    r = np.random.default_rng(seed + len(text) * 13)
    k, n, L, at = h / 100., len(text), [], 0.
    for i, ch in enumerate(text):
        if ch == " ":
            at += space
            continue
        c = ch if ch in G else ch.upper()
        c = "J2" if c == "J" and i and text[i - 1] != " " else c   # inside a word the J has no arrow
        w, polys, lines = shape(c, weight)
        z = (ends if i in (0, n - 1) and n > 2 else 1.) * (1 + .05 * wild * (r.random() - .5) * 2)
        t = math.radians(3.6) * wild * (r.random() * 2 - 1)
        up = 3.5 * wild * (r.random() * 2 - 1) + (z - 1) * 40
        L.append(dict(ch=c, at=at, z=z, t=t, up=up, w=w, polys=polys, lines=lines, i=i))
        at += w * z + gap + 8
    Z = lambda l: (l["z"], math.cos(l["t"]), math.sin(l["t"]))  # the true rims, arrows and all
    lo, hi = 1e9, -1e9
    for l in L:
        z, c, s = Z(l)
        q = (np.concatenate(l["polys"]) - (l["w"] / 2, 50.))
        q = (q[:, 0] + lean * q[:, 1]) * c * z - q[:, 1] * s * z + l["at"] + l["w"] * z / 2
        lo, hi = min(lo, q.min()), max(hi, q.max())
    if fit and (hi - lo) * k > fit:
        k = fit / (hi - lo)
    x0 = x - k * (lo + (hi - lo) * dict(m=.5, l=0., r=1.)[align])
    for l in L:
        c, s, z = math.cos(l["t"]), math.sin(l["t"]), l["z"]
        M = np.array([(c, -s), (s, c)]) @ np.array([(1., lean), (0., 1.)]) * z * k
        mid = np.array((l["w"] / 2, 50.))
        o = np.array((x0 + (l["at"] + l["w"] * z / 2) * k, y + (l["up"] - 50. * z) * k))
        l["polys"] = [(p - mid) @ M.T + o for p in l["polys"]]
        l["lines"] = [(p - mid) @ M.T + o for p in l["lines"]]
        l["mid"], l["k"], l["h"] = o, k * z, h
    return L


def _moved(l, mv):
    if mv is None:
        return l["polys"]
    dx, dy, t, sx, sy, sh = (tuple(mv) + (0., 0., 0., 1., 1., 0.)[len(mv):])
    c, s = math.cos(t), math.sin(t)
    M = np.array([(c, -s), (s, c)]) @ np.array([(sx, sh * sy), (0., sy)])
    return [(p - l["mid"]) @ M.T + l["mid"] + (dx, dy) for p in l["polys"]]


@njit(cache=True, parallel=True)
def _edt(m):
    """Distance to the nearest place where m is 0 (exact)."""
    H, W = m.shape
    g = np.empty((H, W), np.float32)
    for x in prange(W):
        d = 1e6
        for y in range(H):
            d = 0. if m[y, x] == 0 else d + 1
            g[y, x] = d
        d = 1e6
        for y in range(H - 1, -1, -1):
            d = 0. if m[y, x] == 0 else d + 1
            g[y, x] = min(g[y, x], d)
    out = np.empty((H, W), np.float32)
    for y in prange(H):
        v, z = np.zeros(W, np.int64), np.zeros(W + 1)
        k = 0
        z[0], z[1] = -1e18, 1e18
        f = g[y].astype(np.float64) ** 2
        for q in range(1, W):
            while True:
                s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2. * q - 2. * v[k])
                if s <= z[k] and k > 0:
                    k -= 1
                    continue
                break
            k += 1
            v[k], z[k], z[k + 1] = q, s, 1e18
        k = 0
        for q in range(W):
            while z[k + 1] < q:
                k += 1
            out[y, q] = math.sqrt((q - v[k]) ** 2 + f[v[k]])
    return out


def masks(L, W=1080, H=1920, y0=0, line=.075, block=(-.16, .20), wide=.06, move=None, drips=0., seed=1, write=None):
    """All layers of a piece. H: height of the window, which begins at y0. line/block/wide: outline, 3D block, outer rim in parts of the letter height. drips: 0..1, how far paint has run down.
    write: lambda i, l: 0..1, how much of the letter is written yet (stroke after stroke)."""
    h = L[0]["h"] if L else 100.
    who = np.full((H, W), -1, np.int16)
    fill, ink = np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8)
    edge = np.zeros((H, W), np.float32)
    hh = np.median([l["k"] for l in L]) * 100 if L else h
    lw = max(2., line * hh)
    for i, l in enumerate(L):                                  # one after the other: each lies on the one before, with its outline
        P = _moved(l, move(i, l) if move else None)
        if write:                                              # only as far as the marker has come
            P = P[:int(math.ceil(len(P) * min(1., write(i, l))))]
            if not P:
                continue
        Q = np.concatenate(P)
        m = int(lw + 3)
        a, b = np.floor(Q.min(0)).astype(int) - m, np.ceil(Q.max(0)).astype(int) + m
        a, b = np.maximum(a, (0, y0)), np.minimum(b, (W, y0 + H))
        if (b - a <= 2).any():
            continue
        im = Image.new("L", tuple((b - a) * 2))
        d = ImageDraw.Draw(im)
        for p in P:
            d.polygon([tuple(v) for v in (p - a) * 2], fill=255)
        c = np.asarray(im.resize(tuple(b - a), Image.BOX))
        s = np.s_[a[1] - y0:b[1] - y0, a[0]:b[0]]
        out = _edt((c < 128).astype(np.uint8))
        rim = np.clip(lw + .5 - out, 0, 1)
        q = np.maximum(c.astype(np.float32) / 255, rim)
        fill[s] = np.maximum(fill[s] * (1 - q), c).astype(np.uint8)
        ink[s] = np.maximum(ink[s], q * 255).astype(np.uint8)
        ins = _edt((c >= 128).astype(np.uint8))
        on = c >= 128
        edge[s] = np.where(on, ins, np.where(q > .5, 0, edge[s]))
        who[s] = np.where(q > .3, i, who[s])
    if drips > 0:                                              # paint that runs down from the lower rim
        r = np.random.default_rng(seed)
        im = Image.fromarray(ink)
        d = ImageDraw.Draw(im)
        for i, l in enumerate(L):
            for _ in range(2):
                x = int(l["mid"][0] + (r.random() - .5) * l["w"] * l["k"] * .8)
                long, w = drips * hh * (.12 + .5 * r.random() ** 2), max(2.5, hh * (.024 + .020 * r.random()))
                if 0 <= x < W:
                    col = np.flatnonzero(ink[:, x] > 200)
                    if len(col):
                        y = col[-1]
                        d.rectangle((x - w, y - 2, x + w, y + long), fill=255)
                        d.ellipse((x - w * 1.5, y + long - w * 1.5, x + w * 1.5, y + long + w * 2), fill=255)
        ink = np.asarray(im).copy()
    bl = ink.copy()
    dx, dy = block[0] * hh, block[1] * hh
    n = max(1, int(max(abs(dx), abs(dy)) / 1.5))
    for j in range(1, n + 1):
        x, y = int(round(dx * j / n)), int(round(dy * j / n))
        src = ink[max(0, -y):H - max(0, y), max(0, -x):W - max(0, x)]
        t = bl[max(0, y):H - max(0, -y), max(0, x):W - max(0, -x)]
        np.maximum(t, src, out=t)
    far = _edt((bl < 128).astype(np.uint8))
    gy, gx = np.gradient(edge)
    lit = np.clip(gx * .62 + gy * .78, -1, 1)             # light from the upper left
    band = np.clip(1 - np.abs(edge - .050 * hh) / (.018 * hh), 0, 1)
    return dict(fill=fill.astype(np.float32) / 255, line=ink.astype(np.float32) / 255, block=bl.astype(np.float32) / 255, far=far, wide=np.clip(wide * hh + .5 - far, 0, 1), edge=edge, who=who, lit=lit, shine=band * np.clip(lit * 1.7 - .75, 0, 1), y0=y0, h=hh, L=L)


@lru_cache(None)
def _signs(text="JOLABS26#%@&$XKW", cw=12, ch=20):
    """The letters the paint is made of: a tile of characters, 0..1."""
    from PIL import ImageFont
    from pathlib import Path
    for d in (Path(__file__).resolve().parents[2] / "common" / "xmas" / "fonts",):
        if (d / "DejaVuSansMono-Bold.ttf").exists():
            f = ImageFont.truetype(str(d / "DejaVuSansMono-Bold.ttf"), ch)
            break
    im, k = Image.new("L", (cw * 48, ch * 32)), np.random.default_rng(5)
    d = ImageDraw.Draw(im)
    for r in range(32):
        for c in range(48):
            d.text((c * cw, r * ch + ch * 4 // 5), text[k.integers(len(text))], font=f, fill=255, anchor="ls")
    return np.asarray(im, np.float32) / 255


@njit(cache=True, parallel=True)
def _paint(out, y0, fill, line, block, wide, edge, lit, shine, top, bot, cl, cb, cb2, cw, sign, tex, yt, yb, light, back):
    H, W = fill.shape
    th, tw = sign.shape
    for y in prange(H):
        if not 0 <= y + y0 < out.shape[1]:
            continue
        u = min(1., max(0., (y + y0 - yt) / max(1., yb - yt)))
        for x in range(W):
            w = wide[y, x]
            if w <= 0 and block[y, x] <= 0:
                continue
            s = sign[y % th, x % tw]
            for c in range(3):
                v = float(out[c, y + y0, x])
                v += (cw[c] * light - v) * w * back
                b = block[y, x]
                v += ((cb[c] * (1 - u) + cb2[c] * u) * (.62 + .55 * s) * light - v) * b
                l = line[y, x]
                v += (cl[c] - v) * l
                f = fill[y, x]
                if f > 0:
                    p = (top[c] * (1 - u) + bot[c] * u) * (1.04 - tex + tex * 1.75 * s) * (.96 + .26 * lit[y, x])
                    v += (p * light - v) * f
                    v += (255. * light - v) * shine[y, x] * f
                out[c, y + y0, x] = min(255., max(0., v))


def paint(out, m, top=(255, 120, 255), bottom=(110, 60, 255), line=(8, 2, 14), block=(96, 20, 160), block2=None, wide=(255, 255, 255), tex=.34, light=1., back=1., span=None, order="gbr", signs="JOLABS26#%@&$XKW"):
    """The whole piece onto out (3 x H x W, uint8). Colours in RGB. span: (y of top colour, y of bottom colour). tex: how strongly the characters show in the paint. back: strength of the outer rim."""
    o = [1, 2, 0] if order == "gbr" else [0, 1, 2]
    C = lambda c: np.array(c, np.float32)[o]
    yt, yb = span or (min(l["mid"][1] for l in m["L"]) - m["h"] * .5, max(l["mid"][1] for l in m["L"]) + m["h"] * .5)
    _paint(out, m["y0"], m["fill"], m["line"], m["block"], m["wide"], m["edge"], m["lit"].astype(np.float32), m["shine"].astype(np.float32), C(top), C(bottom), C(line), C(block), C(block2 or block), C(wide), _signs(signs), float(tex), float(yt), float(yb), float(light), float(back))
    return out
