"""jolabass_short4_copper: Tórshavn as a VGA picture (dots of 4 x 4), every word a window onto a stack of copper bars.
python film.py film out.mp4 | python film.py stills out.png bar bar ...      (COLS, WIDE: how the stills are laid out)

Everything is painted on a grid of 270 x 480 dots and blown up by 4 at the very end; only the signature is written at full size.
  copper()  the stack of bars: one colour per row     Piece  a word or an act as a logo (letters, outline, block, rim), drawn once and kept
  lay_on()  puts a piece into the picture: fills its letters with the bars, moves its rows (the logo distorter)
  ground()  night, stars, town and water              picture(b)  the picture at bar b (3 x 1920 x 1080, uint8, order G B R)"""
import math, os, subprocess, sys, time
from functools import lru_cache
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
from numba import njit, prange
from PIL import Image, ImageDraw
from xmas import jola
jola.G["G"] = (66, [[(61, 20, .74), (38, 7), (13, 24), (8, 55), (20, 86), (42, 93), (58, 84), (58, 60, .92)], [(38, 61, .60), (74, 54, .72)]])   # opened a little wider than in the old alphabet, so that it is a G at every size

SONG, VERSION, BPM = "computer", "trip", 137.
jola.G["r"] = (74, [[(14, 0), (12, 100, .9)], [(-4, 12, .74), (40, 6), (66, 29), (46, 57), (12, 62, .70)], [(34, 59), (52, 84), (78, 99, .72)]])   # an R with a wide open bowl and a waist, for DAGMAR, BRYNJOLFUR and MARIN: small letters in the texts below mean these other shapes
# letters for the long row of the closing line-up, made for a height of 20 dots: a B with two open bowls, an L with a long foot, an I without serifs (with them it looks like a J there)
jola.G["b"] = (66, [[(14, 0), (12, 98)], [(-2, 9, .76), (42, 7), (56, 27), (24, 46, .66)], [(26, 47, .66), (56, 56), (59, 76), (38, 93), (-2, 94, .74)]])
jola.G["l"] = (62, [[(15, -2), (13, 88), (36, 91), (70, 80, .8), jola.A]])
jola.G["i"] = (31, [[(16, -1), (14, 101)]])
BAR, FPS, DROP = 240 / BPM, 30, 80.                           # BAR in seconds
B0, B1 = DROP - 53 / FPS / BAR, 88.75                         # 79.0 and a hair earlier, so that picture 53 stands exactly on the drop
W, H, P = 1080, 1920, 4                                       # a dot is 4 x 4
GX, GY = W // P, H // P
TAU = 2 * math.pi
KICKS = [b + k / 16 for b in range(80, 87) for k in (0, 8)] + [87 + k / 4 for k in range(8)]
SNARES = [b + k / 16 for b in range(80, 87) for k in (4, 12)]
BEATS = sorted(KICKS + SNARES)
C = lambda *v: np.array(v, np.float32)

jola.G["*"] = (75, [[(x + 17, y, n) for x, y, n in k] for k in jola.G["x"][1]])                           # the small x with a little air on both sides


def sm(x):
    x = min(1., max(0., x)); return x * x * (3 - 2 * x)


def dying(b, hits, fall=9.):
    q = [h for h in hits if h <= b + 1e-6]
    return math.exp(-(b - q[-1]) * fall) if q else 0.


def ramp(keys, n=256):
    """A colour gradient from (place, (r, g, b)) keys."""
    x, c = np.array([k[0] for k in keys], float), np.array([k[1] for k in keys], float)
    return np.stack([np.interp(np.linspace(0, 1, n), x, c[:, j]) for j in range(3)], 1).astype(np.float32)


# ---------------------------------------------------------------- the copper bars
METAL = dict(                                                  # across a bar, from its dark rim to its core; warm gold only in the very middle
    pink=ramp([(0, (34, 2, 48)), (.20, (112, 6, 104)), (.45, (226, 22, 150)), (.66, (255, 78, 176)), (.80, (255, 146, 184)), (.90, (255, 196, 150)), (1, (255, 240, 196))]),
    plum=ramp([(0, (28, 2, 52)), (.25, (84, 8, 116)), (.55, (156, 20, 158)), (.80, (226, 66, 190)), (1, (255, 170, 214))]),
    violet=ramp([(0, (18, 4, 58)), (.20, (54, 14, 136)), (.45, (112, 42, 240)), (.66, (162, 100, 255)), (.80, (210, 164, 255)), (.90, (255, 206, 176)), (1, (255, 242, 204))]),
    indigo=ramp([(0, (14, 4, 52)), (.25, (42, 12, 118)), (.55, (84, 28, 196)), (.80, (142, 80, 248)), (1, (216, 180, 255))]),
)
SETS = dict(pink=("pink", "plum", .42, .60), violet=("violet", "indigo", .54, .72), dim=("plum", "indigo", 0., 0.),
            pinks=("pink", "pink", .48, .62), violets=("violet", "violet", .48, .62))   # bars in front and between them, and how dim the stack behind them is


def gloss(d):
    """How bright a round metal bar is across its height, d = -1 (top) .. 1 (bottom): a sharp light above the middle, a faint one from below."""
    body = np.sqrt(np.clip(1 - d * d, 0, 1))
    return np.clip(.60 * body ** 1.4 + .62 * np.exp(-((d + .24) / .20) ** 2) + .16 * np.exp(-((d - .60) / .16) ** 2), 0, 1)


def copper(t, y0, y1, kind="pink", n=8, half=18., hit=0., speed=.125, phase=0., reach=1., level=1.):
    """Colours of the rows of the whole page (GY x 3). The bars ride on a turning drum between the rows y0 and y1: those in front go one way, those behind the other, and they cross on sine paths.
    hit: 0..1, how much the bar that is passing in front lights up. level: below 1 the metal is dimmer: deeper in colour, not greyer."""
    y = np.arange(GY, dtype=np.float32)
    mid, A = (y0 + y1) / 2, (y1 - y0) / 2 * reach
    a, b = (METAL[k] for k in SETS[kind][:2])
    lo, hi = SETS[kind][2:]
    w = .5 + .5 * np.sin(y / half * 3.6 + 1.3 * t + phase) * np.sin(y / half * 1.1 - .5 * t)   # far behind: a dim stack that drifts, so that no letter ever goes flat
    out = b[np.clip((lo + (hi - lo) * w) * level * 255, 0, 255).astype(int)].copy()
    bars = []
    for i in range(n):
        q = TAU * (i / n + speed * t) + phase + .22 * math.sin(.9 * t + i * 2.1)
        bars.append((math.cos(q), mid + A * math.sin(q), i))
    for z, c, i in sorted(bars):
        h = half * (.82 + .20 * z)
        d = (y - c) / h
        s = np.abs(d) < 1
        near = .5 + .5 * z
        v = gloss(d[s]) * min(1., .60 + .46 * near + .10 * near * hit)   # what is farther back is deeper in colour, never greyer
        m = a if i % 2 == 0 else b
        col = m[np.clip(v * level * 255, 0, 255).astype(int)] * (1 + .30 * near ** 2 * hit)
        k = np.clip((1 - np.abs(d[s])) * h / 1.6, 0, 1)[:, None]   # the last dot melts into what lies behind
        out[s] = out[s] * (1 - k) + col * k
    return np.minimum(out, 255)


# ---------------------------------------------------------------- letters
def blade(x, y, dx, dy, w0, w1=0., n=7, bend=0.):
    """A long tapering blade, bent like a wing."""
    p = [np.array((x + dx * v, y + dy * v + bend * v * v)) for v in np.linspace(0, 1, n)]
    out = []
    for i in range(n - 1):
        a, b = w0 + (w1 - w0) * (i / (n - 1)) ** .8, w0 + (w1 - w0) * ((i + 1) / (n - 1)) ** .8
        out.append(np.array([p[i] + (0, -a / 2), p[i + 1] + (0, -b / 2), p[i + 1] + (0, b / 2), p[i] + (0, a / 2)]))
    return out


def wings(L, h, kind=0, reach=1.):
    """What makes a scene logo of a word: blades that run out under it."""
    q = np.concatenate([p for l in L for p in l["polys"]])
    x0, y0 = q.min(0); x1, y1 = q.max(0)
    base = np.median([l["mid"][1] for l in L]) + h * .5
    w, out = x1 - x0, []
    if kind == 0:
        out += [blade(x0 + w * .30, base + h * .24, -w * .42 * reach, h * .02, h * .17, 0, bend=-h * .26), blade(x1 - w * .30, base + h * .24, w * .42 * reach, h * .02, h * .17, 0, bend=-h * .26),
                blade(x0 + w * .40, base + h * .26, w * .20, 0, h * .10, h * .10)]
    elif kind == 3:                                            # only the two outer ones: under them stands another line
        out += [blade(x0 + w * .20, base + h * .17, -w * .34 * reach, h * .02, h * .17, 0, bend=-h * .24), blade(x1 - w * .20, base + h * .17, w * .34 * reach, h * .02, h * .17, 0, bend=-h * .24)]
    elif kind == 1:
        out += [blade(x0 + w * .02, base + h * .22, w * 1.02, h * .02, h * .24, 0, bend=-h * .10), blade(x0 + w * .14, y0 - h * .02, -w * .22, h * .10, h * .14, 0, bend=h * .26)]
    else:
        out += [blade(x1 - w * .02, base + h * .20, -w * 1.04, h * .04, h * .24, 0, bend=-h * .10)]
    return [dict(ch="~", polys=o, lines=[], mid=np.concatenate(o).mean(0), k=h / 100, h=h, w=w * 100 / h, i=-1) for o in out] + L


def grown(a, x, y):
    """a moved by x, y dots."""
    o = np.zeros_like(a)
    h, w = a.shape
    if abs(x) < w and abs(y) < h:
        o[max(0, y):h + min(0, y), max(0, x):w + min(0, x)] = a[max(0, -y):h + min(0, -y), max(0, -x):w + min(0, -x)]
    return o


def far(m):
    """Distance in dots to the nearest place where m is set."""
    return jola._edt((~m).astype(np.uint8))


def soft(a, n=2):
    for _ in range(n):
        a = np.pad(a, 1, mode="edge")
        a = (a[1:-1, 1:-1] * 4 + (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]) * 2 + a[:-2, :-2] + a[:-2, 2:] + a[2:, :-2] + a[2:, 2:]) / 16
    return a


def bites(l, r, many):
    """Splinters missing from the rim of a letter, as polygons that move with it. Never deeper than half a stroke: a letter stays what it is."""
    q = np.concatenate(l["polys"]) / P
    o = np.floor(q.min(0)).astype(int) - 3
    w, h = np.ceil(q.max(0)).astype(int) + 3 - o
    im = Image.new("L", (w * P, h * P))
    d = ImageDraw.Draw(im)
    for p in l["polys"]:
        d.polygon([tuple(v) for v in p - o * P], fill=255)
    c = np.asarray(im.resize((w, h), Image.BOX)) > 127
    gy, gx = np.gradient(soft(c.astype(np.float32), 2))
    e = np.argwhere(c & (far(~c) < 1.5))
    k, out = l["k"] * 100, []
    if len(e) < 20:
        return out
    for y, x in e[r.choice(len(e), many, replace=False)]:
        n = np.array((gx[y, x], gy[y, x])); m = np.linalg.norm(n)
        if m < 1e-3:
            continue
        a = math.atan2(n[1], n[0]) + (r.random() - .5) * 1.1
        u, v = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
        T = 1
        while T < 40 and 0 <= int(y + u[1] * T) < h and 0 <= int(x + u[0] * T) < w and c[int(y + u[1] * T), int(x + u[0] * T)]:
            T += 1
        long, b = min(k * (.12 + .20 * r.random() ** 1.3), T * P * .52), k * (.030 + .035 * r.random())
        z = (np.array((x + .5, y + .5)) + o) * P - u * k * .05
        bend = v * long * (r.random() - .5) * .35
        out.append(np.array([z + v * b * 1.3, z + u * long * .5 + bend + v * b * .55, z + u * long + bend * 1.6, z + u * long * .5 + bend - v * b * .45, z - v * b]))
    return out


@njit(cache=True)
def _closed(m):
    """No holes: what the background cannot reach from the edge belongs to the piece."""
    h, w = m.shape
    out = np.zeros((h, w), np.bool_)
    todo = [(0, 0)]
    for y in range(h):
        todo.append((y, 0)); todo.append((y, w - 1))
    for x in range(w):
        todo.append((0, x)); todo.append((h - 1, x))
    while todo:
        y, x = todo.pop()
        if 0 <= y < h and 0 <= x < w and not m[y, x] and not out[y, x]:
            out[y, x] = True
            todo.append((y + 1, x)); todo.append((y - 1, x)); todo.append((y, x + 1)); todo.append((y, x - 1))
    return ~out


@njit(cache=True)
def _clean(m, least):
    """Crumbs of metal smaller than so many dots go."""
    h, w = m.shape
    seen = np.zeros((h, w), np.bool_)
    out = m.copy()
    for a in range(h):
        for b in range(w):
            if m[a, b] and not seen[a, b]:
                todo, got = [(a, b)], [(a, b)]
                seen[a, b] = True
                while todo:
                    y, x = todo.pop()
                    for q, r in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= q < h and 0 <= r < w and m[q, r] and not seen[q, r]:
                            seen[q, r] = True
                            todo.append((q, r)); got.append((q, r))
                if len(got) < least:
                    for q, r in got:
                        out[q, r] = False
    return out


class Piece:
    """One word or one act as a logo on the grid. lines: letter lists from letters(), the later ones lie on the earlier ones; together they get one block and one rim. The x between two names is white, without bars; air: how much wider its outline is."""

    def __init__(self, lines, size, line=3., block=(-.13, .17), rim=2., move=None, air=0.):
        ps = []
        for L in lines:
            for i, l in enumerate(L):
                mv = move(l["i"], l) if move else None
                ps.append((jola._moved(l, mv), jola._moved(dict(l, polys=l.get("bites", [])), mv), l["ch"] in "xX*"))
        q = np.concatenate([p for a, *_ in ps for p in a]) / P
        h, m = size, int(size / P * .30) + 12
        self.y0 = y0 = max(0, int(q[:, 1].min()) - m)
        self.y1 = y1 = max(y0 + 8, min(GY, int(q[:, 1].max()) + m))
        n = y1 - y0
        o = np.array((0., y0 * P))
        fill, ink, cov = np.zeros((n, GX), bool), np.zeros((n, GX), bool), np.zeros((n, GX), np.float32)
        pale = np.zeros((n, GX), bool)
        for a, b, x in ps:
            im = Image.new("L", (W, n * P))
            d = ImageDraw.Draw(im)
            for p in a:
                d.polygon([tuple(v) for v in p - o], fill=255)
            c = np.asarray(im.resize((GX, n), Image.BOX)) > 127
            if not c.any():
                continue
            z = far(c) <= line + .3 + air * x
            for p in b:
                d.polygon([tuple(v) for v in p - o], fill=0)
            v = np.asarray(im.resize((GX, n), Image.BOX), np.float32) / 255
            fill = (fill & ~z) | (v > .5)
            cov = np.where(z, v, cov)
            ink |= z
            pale[z] = x
        fill = _clean(fill, 14)
        dx, dy = block[0] * h / P, block[1] * h / P
        k = max(1, int(round(max(abs(dx), abs(dy)) * 1.5)))
        gy, gx = np.gradient(soft(ink.astype(np.float32), 3))
        g = np.hypot(gx, gy) + 1e-4
        face = (gx * .25 - gy * .9) / g              # the lower faces catch the light of the town, those at the side stay dark
        body, tone, deep = ink.copy(), np.zeros((n, GX), np.float32), np.zeros((n, GX), np.float32)
        for j in range(1, k + 1):
            x, y = int(round(dx * j / k)), int(round(dy * j / k))
            s = grown(ink, x, y)
            new = s & ~body
            tone[new], deep[new] = grown(face, x, y)[new], j / k
            body |= new
        body = _closed(body)
        self.dist = far(body)
        self.kind = np.where(fill, 4, np.where(ink, 3, np.where(body, 2, np.where(self.dist <= rim + .3, 1, 0)))).astype(np.int8)
        self.cov = np.where(ink, np.clip(cov, 0, 1), 0)
        ins = far(~fill)
        gy, gx = np.gradient(soft(np.minimum(ins, 6.), 1))
        g = np.hypot(gx, gy) + 1e-3
        self.ins, self.lit, self.ny = ins, ((gx * .55 + gy * .85) / np.maximum(g, .3)).astype(np.float32), (gy / np.maximum(g, .3)).astype(np.float32)
        self.tone, self.deep, self.pale = tone, deep, pale
        m = np.concatenate([p for L in lines for l in L if l["i"] >= 0 for p in l["polys"]]) / P
        self.a, self.b, self.low = m[:, 1].min(), m[:, 1].max(), q[:, 1].max()      # rows: top and foot of the letters, foot of the blades

    def move(self, d):
        """The whole piece d rows further down."""
        self.y0, self.y1, self.a, self.b, self.low = self.y0 + d, self.y1 + d, self.a + d, self.b + d, self.low + d

    def top(self):
        return self.y0 + int((self.kind > 0).any(1).argmax())

    def reach(self):
        """The first and the last row of the outline in every column of the page."""
        on = self.kind > 0
        has = on.any(0)
        return np.where(has, on.argmax(0) + self.y0, 10 ** 6), np.where(has, on.shape[0] - 1 - on[::-1].argmax(0) + self.y0, -10 ** 6)


def settled(pieces, top, gap):
    """Pieces one under the other, the first with its outline from the row top on; each next one moves up until its outline is just so many dots clear of all above it."""
    pieces[0].move(top - pieces[0].top())
    foot = np.full(GX, -10 ** 6)
    for i, p in enumerate(pieces):
        up, low = p.reach()
        if i:
            f = np.max([np.roll(foot, k) for k in range(-gap, gap + 1)], 0)
            d = int((f - up).max()) + gap + 1
            p.move(d); low = np.where(low >= 0, low + d, low)
        foot = np.maximum(foot, low)
    return pieces


LINE = np.array((9, 2, 20), np.float32)
WHITE = (255., 246., 250.)                                      # the x between two names


@njit(cache=True)
def _shade(G, dist, y0, shift, halo):
    """The shade a piece throws on what is behind it."""
    h, w = dist.shape
    for y in range(max(0, -y0), min(h, G.shape[0] - y0)):
        for X in range(w):
            x = X - shift[y]
            if 0 <= x < w and dist[y, x] < 24:
                for c in range(3):
                    G[y + y0, X, c] *= 1 - halo * math.exp(-dist[y, x] / 6.)


@njit(cache=True)
def _lay_on(G, kind, cov, ins, lit, ny, tone, deep, dist, pale, y0, rows, cb, cr, cl, shift, light, back, bulge, flat):
    h, w = kind.shape
    H = G.shape[0]
    for y in range(h):
        Y = y + y0
        if not 0 <= Y < H:
            continue
        u = y / h
        for X in range(w):
            x = X - shift[y]
            if not 0 <= x < w or kind[y, x] == 0:
                continue
            k = kind[y, x]
            if k == 1:
                for c in range(3):
                    G[Y, X, c] = (cr[0, c] * (1 - u) + cr[1, c] * u) * back
            elif k == 2:
                v = .26 + .62 * max(0., tone[y, x]) + .12 * (1 - deep[y, x])
                for c in range(3):
                    G[Y, X, c] = (cb[0, c] * (1 - u) + cb[1, c] * u) * v * light + .16 * rows[Y, c] * v
            else:
                a = 0.
                if k == 4:
                    a = 1.
                elif cov[y, x] > .22:
                    a = .42                                    # one step between metal and outline, as a hand would set it
                for c in range(3):
                    G[Y, X, c] = cl[c]
                if a > 0:
                    e = ins[y, x] if k == 4 else 1.
                    q = max(0., 1 - (e - 1) / 5.)
                    R = min(H - 1, max(0, Y + int(round(bulge * ny[y, x] * q))))
                    m = 0.; dark = 1.
                    if e < 1.6:
                        m = .62 * max(0., lit[y, x]); dark = 1 - .46 * (1 - flat) * max(0., -lit[y, x])
                    elif e < 2.6:
                        m = .20 * (1 - flat) * max(0., lit[y, x]); dark = 1 - .22 * (1 - flat) * max(0., -lit[y, x])
                    for c in range(3):
                        v = rows[R, c] * dark if not pale[y, x] else WHITE[c]
                        v += (255. - v) * m
                        G[Y, X, c] += (min(255., v * light) - G[Y, X, c]) * a


BLOCK = np.array([(98, 30, 186), (62, 14, 132)], np.float32)
RIM = np.array([(252, 240, 255), (206, 168, 255)], np.float32)


def lay_on(G, *things, halo=.6):
    """things: (piece, rows of the bars, more). First all shades, then the pieces, so that none darkens another. more: v: how far it has come in (1: it stands), t: which swing, light, bulge, flat: 1 = only one light dot at the rim of the letters, no dark one (small letters)."""
    for p, _, o in things:
        _shade(G, p.dist, p.y0, distort(np.arange(p.y0, p.y1), o.get("v", 1.), o.get("t", 0.)), float(halo) * min(1., max(0., o.get("v", 1.))))
    for p, rows, o in things:
        _lay_on(G, p.kind, p.cov, p.ins, p.lit, p.ny, p.tone, p.deep, p.dist, p.pale, p.y0, rows.astype(np.float32), BLOCK, RIM, LINE, distort(np.arange(p.y0, p.y1), o.get("v", 1.), o.get("t", 0.)), float(o.get("light", 1.)), 1., float(o.get("bulge", 2.)), float(o.get("flat", 0.)))


def distort(y, v, t=0.):
    """The logo distorter: how far the rows y are pushed to the side. v: 0 = away on both sides, 1 = locked. Every other row comes from the other side, and all of them swing on one sine."""
    e = min(1., max(0., 1 - v))
    side = np.where(y % 2, 1, -1)
    return np.round(side * (GX + 30) * e ** 2.4 + 46 * e ** 1.4 * np.sin(y * TAU / 74. + 7. * v + 2.1 * t)).astype(np.int64)


# ---------------------------------------------------------------- the words
@lru_cache(64)
def letters(text, h, y, fit=930, tall=True, kind=None, wild=.8, x=548., weight=None, gap=None, chips=4, seed=3, space=30, front="", whole=""):
    """front: letters that lie in front of their neighbours; whole: letters without splinters."""
    n = len(text)
    L = jola.lay(text, h, x, y, fit=fit, wild=wild, space=space, gap=(-1. if n < 8 else 1.5) if gap is None else gap, weight=weight or (1. if n < 7 else .92 if n < 9 else .80))
    k = np.median([l["k"] for l in L]) * 100
    if tall:                                                   # as high as asked, however narrow it had to become
        for l in L:
            S = np.array((1., h / k))
            l["polys"] = [(p - (0, y)) * S + (0, y) for p in l["polys"]]
            l["mid"] = (l["mid"] - (0, y)) * S + (0, y)
    if kind is not None:
        L = wings(L, h if tall else k, kind)
    L = [l for l in L if l["ch"] not in front] + [l for l in L if l["ch"] in front] if front else L
    r = np.random.default_rng(seed + n)
    for l in L:
        l["bites"] = bites(l, r, chips if l["i"] >= 0 else min(chips, 3)) if chips and l["ch"] not in whole else []
    return L


def turned(L, s, x0, y0, x1, y1, thin=1.):
    """The letters with all that is on them, s = (across, down) times as big, the point x0, y0 moved to x1, y1. thin: how much is left of the blades; they are drawn in towards the word."""
    s, a, b = np.array(s, float), np.array((x0, y0), float), np.array((x1, y1), float)
    out = []
    for l in L:
        c, z = l["mid"], np.ones(2)
        if l["i"] < 0:
            e = np.concatenate(l["polys"])[:, 0]
            c, z = np.array((min(e.min(), e.max(), key=lambda v: abs(v - x0)), c[1])), np.array((thin, thin))
        if z[1] > .08:
            f = lambda p: (((p - c) * z + c) - a) * s + b
            out.append(dict(l, polys=[f(p) for p in l["polys"]], bites=[f(p) for p in l["bites"]], mid=(c - a) * s + b, k=l["k"] * s[0], h=l["h"] * s[1]))
    return out


# What stands on the page. Lines: text, height, blades (r: the open R); one act has one colour. The small x comes last and lies over the gap between the two names.
SHOW = [
    ([("BrYNJOLFUr", 344, 0)], "pink"),
    ([("ANTHONY", 240, None), ("CHARLES", 240, 0)], "violet"),
    ([("DAGMAr", 436, 1)], "pink"),
    ([("JVNTOr", 228, None), ("TRYGVII", 228, 2), ("x", 140, None)], "violet"),
    ([("SOLMUNDE", 228, None), ("BArA MAriN", 228, 0), ("X", 88, None)], "pink"),
]
FIRST = [("GET", 79., 560, 900, 0, "pink"), ("READY", 79 + 1 / 3, 470, 900, 1, "violet"), ("FOR", 79 + 2 / 3, 560, 900, 2, "pink")]
MORE = {"BrYNJOLFUr": dict(weight=.76, gap=4., fit=950, front="Y", whole=("J2", "r", "Y", "N")), "DAGMAr": dict(weight=.84, gap=1.5, whole="r"), "JVNTOr": dict(whole="r"), "BArA MAriN": dict(whole="ri")}   # how some of them are set
# The bars of an act: phase of each line (chosen by measuring, so that a bright bar stands in the letters all the time); how many, how high
BARS = [dict(phase=(4.97,), n=4, half=26.), dict(phase=(5.24, 4.97), n=6, half=15.), dict(phase=(2.36,), n=8, half=18.), dict(phase=(4.19, 4.19), n=6, half=15.), dict(phase=(3.40, .52), n=6, half=15.)]
ALL = [("BRYNJOLFUR", "pink"), ("ANTHONY CHARLES", "violet"), ("DAGMAR", "pink"), ("JVNTOR*TRYGVII", "violet"), ("SOlMUNDE*bArA MAriN", "pink")]


@lru_cache(None)
def act(j, seeds=(3, 4, 5, 31, 11)):
    """An act: every line a logo of its own, clear of the others; about 80 px of air under the date."""
    q = SHOW[j][0]
    ps = [Piece([letters(n, h, 1000, kind=k, seed=seeds[j], **MORE.get(n, {}))], 240 if len(q) == 1 else 200, line=2.2 if n[:2] == "Br" else 3.) for n, h, k in q if len(n) > 1]
    settled(ps, 149, 7 if len(q) == 3 else 3)
    for n, h, k in q:
        if len(n) == 1:
            x = Piece([letters(n, h, 1000, tall=False, chips=0)], 100, line=2.)
            on = np.flatnonzero((x.kind > 0).any(0))
            low, up = ps[0].reach()[1][on], ps[1].reach()[0][on]
            x.move(int(round((np.median(low) + np.median(up)) / 2 - (x.top() + x.reach()[1].max()) / 2)))
            ps.append(x)
    return ps


def drum(j, k, t, hit):
    """The bars of line k of act j: every line has a drum of its own, so that both names of a pair always carry light."""
    q, p = BARS[j], act(j)[min(k, len(BARS[j]["phase"]) - 1)]
    return copper(t, p.a, p.b + .5 * (p.low - p.b), SHOW[j][1], n=q["n"], half=q["half"], phase=q["phase"][min(k, len(q["phase"]) - 1)], hit=hit)


@lru_cache(None)
def early(j):
    w, _, h, y, k, _ = FIRST[j]
    return Piece([letters(w, h, y, fit=960, tall=w == "READY", kind=k, wild=1., chips=5, seed=j + 1)], 320)


@lru_cache(None)
def everyone():
    """All acts, once, together: five rows, tight."""
    return settled([Piece([letters(n, 116, 1000, fit=1000 if len(n) > 18 else 940, wild=.25 if len(n) > 18 else .4, chips=0, x=544., weight=.80 if len(n) > 18 else None, space=28 if len(n) > 18 else 30)], 90, line=2., rim=1., air=1., block=(-.10, .15)) for n, _ in ALL], 137, 3)


TITLE, DATE = .52, 5.24                                         # phases of the bars in both lines
BIG, SMALL = (300, 780, 134, 1028), (148, 306, 104, 474)        # the header: height and base line of JÓLABASS, of 26 DECEMBER; in the middle of the page and in its place


@lru_cache(4)
def header(u, z=1.):
    """JÓLABASS and 26 DECEMBER. u: 0 = big, in the middle of the page, 1 = in its place at the top. z: blow-up while it slams in."""
    h, y, h2, y2 = (a + (b - a) * u for a, b in zip(BIG, SMALL))
    sx = 1 + (905 / 945 - 1) * u
    J = turned(letters("JÓLABASS", 300, 784, fit=945, kind=3, wild=1., whole="S"), (sx * z, h / 300 * z), 548, 634, 548, y - h / 2, 1 - u)
    D = turned(letters("26 DECEMBER", 134, 996, fit=930, wild=.4, chips=2), (sx, h2 / 134), 548, 996, 548, y2)
    return Piece([J], 250 - 90 * u, line=3. - .5 * u), Piece([D], 120 - 24 * u, line=2.4 - .4 * u)


# ---------------------------------------------------------------- the small letters, drawn dot by dot
TINY = {k: v.split("/") for k, v in {                          # 8 rows of a capital, then two below the base line where a letter needs them
    "T": "XXXXXX/XXXXXX/..XX../..XX../..XX../..XX../..XX../..XX..", "S": ".XXXXX/XX..../XX..../.XXXX./....XX/....XX/....XX/XXXXX.", "B": "XXXXX./XX..XX/XX..XX/XXXXX./XX..XX/XX..XX/XX..XX/XXXXX.",
    "A": ".XXXX./XX..XX/XX..XX/XX..XX/XXXXXX/XX..XX/XX..XX/XX..XX", "H": "XX..XX/XX..XX/XX..XX/XXXXXX/XX..XX/XX..XX/XX..XX/XX..XX", "G": ".XXXXX/XX..../XX..../XX.XXX/XX..XX/XX..XX/XX..XX/.XXXXX",
    "U": "XX..XX/XX..XX/XX..XX/XX..XX/XX..XX/XX..XX/XX..XX/.XXXX.",
    "a": "//.XXXX./....XX/.XXXXX/XX..XX/XX..XX/.XXXXX", "b": "XX..../XX..../XXXXX./XX..XX/XX..XX/XX..XX/XX..XX/XXXXX.", "c": "//.XXXX/XX.../XX.../XX.../XX.../.XXXX", "d": "....XX/....XX/.XXXXX/XX..XX/XX..XX/XX..XX/XX..XX/.XXXXX",
    "e": "//.XXXX./XX..XX/XXXXXX/XX..../XX..../.XXXXX", "f": "..XXX/.XX../XXXXX/.XX../.XX../.XX../.XX../.XX..", "g": "//.XXXXX/XX..XX/XX..XX/XX..XX/XX..XX/.XXXXX/....XX/.XXXX.", "h": "XX..../XX..../XXXXX./XX..XX/XX..XX/XX..XX/XX..XX/XX..XX",
    "i": "XX//XX/XX/XX/XX/XX/XX", "k": "XX..../XX..../XX..XX/XX.XX./XXXX../XXXX../XX.XX./XX..XX", "l": "XX/XX/XX/XX/XX/XX/XX/XX", "n": "//XXXXX./XX..XX/XX..XX/XX..XX/XX..XX/XX..XX", "o": "//.XXXX./XX..XX/XX..XX/XX..XX/XX..XX/.XXXX.",
    "r": "//XX.XX/XXXXX/XX.../XX.../XX.../XX...", "s": "//.XXXXX/XX..../.XXXX./....XX/....XX/XXXXX.", "t": ".XX../.XX../XXXXX/.XX../.XX../.XX../.XX../..XXX", "u": "//XX..XX/XX..XX/XX..XX/XX..XX/XX..XX/.XXXXX", "v": "//XX..XX/XX..XX/XX..XX/.XXXX./.XXXX./..XX..",
    "y": "//XX..XX/XX..XX/XX..XX/XX..XX/XX..XX/.XXXXX/....XX/.XXXX.", ".": "//////XX/XX",
}.items()}


@lru_cache(None)
def tiny(text, gap=2):
    """A line of small letters as dots, 13 rows: one for the accent, 8 for a capital (rows 1 to 8), 2 below, and room for the outline."""
    out = [np.zeros((13, 1), bool)]
    for ch in text:
        if ch == " ":
            out.append(np.zeros((13, 4), bool)); continue
        rows = TINY["o" if ch == "ó" else ch]
        g = np.zeros((13, max(map(len, rows)) + gap), bool)
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                g[y + 2, x] = c == "X"
        if ch == "ó":
            g[1, 3:5] = g[2, 2:4] = True
        out.append(g)
    return np.concatenate(out, 1)[:, :-gap + 1]


LILAC = ramp([(0, (255, 252, 255)), (.5, (240, 226, 255)), (1, (190, 146, 255))], 13)
ROSE = ramp([(0, (255, 226, 240)), (.5, (255, 168, 214)), (1, (255, 84, 178))], 13)
SMALLS = [("Tórshavn", LILAC, 429, 0), ("Secret location TBA", ROSE, 429, 1), ("Hosted by Gorilla Undirgrundin", LILAC, 445, 2)]   # text, colour, row of the base line, 0 left 1 right 2 middle


@lru_cache(None)
def quiet():
    """The rows 400 to 465 in which the small lines stand (0..1), with an edge of 14 dots above and below."""
    y = np.arange(400, 466)
    k = np.clip(1 - np.maximum(0, np.maximum(416 - y, y - 450)) / 14, 0, 1)
    return (k * k * (3 - 2 * k)).astype(np.float32)[:, None]


def small_lines(G, v):
    """Where and by whom: low in the water, no box, only a dark outline. They come as everything comes, row by row from both sides (v), and stay to the end."""
    m = G[400:466].max(2)                                      # what shines behind them is held down softly, the dark rest stays as it is: no box
    a = (quiet() * min(1., max(0., v)) * np.where(m > 54, 1 - (54 + (m - 54) * .05) / np.maximum(m, 1), 0))[..., None]
    G[400:466] = G[400:466] * (1 - a) ** C(1., 1.35, .8) + a * C(26, 8, 46)      # what is dimmed goes to violet, not to brown
    wide = tiny(SMALLS[0][0]).shape[1] + tiny(SMALLS[1][0]).shape[1] + 15
    for text, col, base, right in SMALLS:
        a = np.pad(tiny(text), ((5, 5), (8, 8)))
        X, Y = GX // 2 + (-wide // 2 - 8, wide // 2 - a.shape[1] + 8, -(a.shape[1] // 2))[right], base - 14
        d = far(a)
        s = distort(np.arange(Y, Y + a.shape[0]), v, 5)
        for y in range(a.shape[0]):
            for x in range(a.shape[1]):
                q = X + x + s[y]
                if 0 <= q < GX and Y + y < GY:
                    if d[y, x] < 2.3:
                        G[Y + y, q] = col[y - 5] if a[y, x] else G[Y + y, q] * .12 + LINE * .88
                    else:                                      # a breath of shade, so that no window of the town shines into a word
                        G[Y + y, q] *= 1 - .55 * max(0., 1 - (d[y, x] - 2) / 6.) * min(1., v)


# ---------------------------------------------------------------- night, stars, town, water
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
        _S["e"] = J.way(B0, B1, (B0 - .5, (212., 50., 226.), (46., 9., 22.), 16.2, .70), (B0, (205., 46., 217.), (46., 9., 22.), 16.2, .70), (DROP, (186., 36., 190.), (48., 9., 26.), 16.2, .70),
                        (82., (172., 27., 160.), (50., 9.5, 30.), 16.6, .735), (85., (162., 19., 124.), (54., 10., 34.), 17.6, .775), (87.5, (152., 15., 96.), (57., 10.5, 34.), 18.6, .795), (B1, (148., 13., 82.), (58., 10.5, 33.), 19., .80), (B1 + .5, (147., 12.6, 77.), (58., 10.5, 33.), 19., .80))
    return _S["e"](b)


TOWN = ramp([(0, (9, 3, 26)), (.16, (30, 12, 72)), (.36, (68, 28, 140)), (.58, (122, 64, 214)), (.80, (196, 146, 255)), (1, (255, 236, 250))])
REDS = ramp([(0, (16, 2, 26)), (.16, (66, 6, 66)), (.36, (136, 12, 104)), (.58, (222, 36, 150)), (.80, (255, 126, 186)), (1, (255, 232, 236))])
WARM = ramp([(0, (16, 3, 26)), (.16, (56, 12, 66)), (.36, (126, 32, 116)), (.58, (222, 88, 150)), (.80, (255, 176, 158)), (1, (255, 238, 206))])
STEPS = 22.                                                    # shades of a gradient


@njit(cache=True, parallel=True)
def _ground(G, a, m, z, sky, k, dim, town, reds, warm, t, wave, glow):
    H, W = G.shape[0], G.shape[1]
    for y in prange(H):
        for x in range(W):
            n = 0
            r = g = l = big = f = 0.
            for j in range(2):
                for i in range(2):
                    p = a[y * 2 + j, x * 2 + i]
                    if m[y * 2 + j, x * 2 + i] == 0:
                        n += 1
                    q = .30 * p[0] + .50 * p[1] + .30 * p[2]
                    l += q / 4; big = max(big, q); r += p[0]; g += p[1]; f += p[0] + p[1] + p[2] + 1e-6
            if n >= 3:
                for c in range(3):
                    G[y, x, c] = sky[y, c]
                continue
            near = math.exp(-z[y * 2, x * 2] / 240.)
            l = l + (big - l) * .5 * near
            v = 1 - math.exp(-k * l)
            v = v ** .82
            red, gold = r / f, (r + g) / f
            v *= dim * (.55 + .45 * min(1., near * 2.2 + .25))
            sea = m[y * 2, x * 2] == 4
            if sea:                                            # long quiet lines of light on the water
                d = max(0., (y - 300) / 180.)
                s = math.sin(y * 1.9 / (1 + d) + 2.2 * math.sin(x * .021 + y * .09 + t * .7) + t * 1.5) * math.sin(x * .11 / (1 + 1.4 * d) + y * .7 - t * .9)
                v = max(v, .06 + .10 * d + wave * (.25 + .5 * d) * max(0., s - .25))
            v = math.floor(min(1., v) * STEPS + .5) / STEPS
            i = int(v * 255)
            if red > .52 and not sea or (sea and red > .55):
                R = reds
            elif gold > .72 and l > .35:
                R = warm
            else:
                R = town
            for c in range(3):
                G[y, x, c] = R[i, c]


@lru_cache(1)
def stars():
    r = np.random.default_rng(12)
    out = []
    for n, v, c, s in ((120, 3.75, (92, 58, 170), 0), (54, 7.5, (164, 124, 236), 0), (16, 15., (244, 226, 255), 1)):
        out.append((r.integers(0, GX, n), r.integers(0, 330, n), v, C(*c), s, .55 + .45 * r.random(n)))
    return out


def ground(b, t, hit, flare=0., taken=None):
    """The whole picture without the letters. hit: 0..1, a blow of the drum; flare: 0..1, how far the bars in the sky are lit by the drop."""
    G = np.zeros((GY, GX, 3), np.float32)
    ys = np.arange(GY)
    before = b < DROP
    sky = np.stack([np.interp(ys, (0, 60, 170, 250, 330, 480), c) for c in ((40, 27, 13, 26, 74, 74), (12, 7, 3, 7, 18, 18), (92, 66, 36, 60, 120, 120))], 1)
    q = np.minimum(copper(t, 4 - 30 * flare, 150 + 110 * flare, "dim", n=6, half=15. + 6 * flare, speed=.05, phase=1.), C(236, 96, 255))   # a few very dim bars that glow behind the header
    lum = .4 + .6 * q.max(1, keepdims=True) / 255
    fade = np.interp(ys, (0, 20, 130, 175 + 90 * flare), (1, 1, .8, 0))[:, None]
    sky += q * lum * fade * ((.14 if before else .24) + .10 * hit + .60 * flare)
    sky = np.floor(sky / 5 + .5) * 5
    a, m, z = taken if taken is not None else shot(b, t, hit)
    dim = (.82 if before else .90 - .16 * sm((b - 81.8) / .3)) * (1 + .10 * hit + .18 * flare)
    _ground(G, a.astype(np.float32), m.astype(np.int64), z.astype(np.float32), sky.astype(np.float32), 1.7, dim, TOWN, REDS, WARM, float(t), .62 + .25 * hit + .5 * flare, 0.)
    free = m[::2, ::2] == 0
    for xs, ys, v, c, big, l in stars():
        X = (xs - int(t * v)) % GX
        for x, y, k in zip(X, ys, l):
            if free[y, x]:
                G[y, x] = np.maximum(G[y, x], c * k)
                if big:
                    for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        if 0 <= y + i < GY and 0 <= x + j < GX and free[y + i, x + j]:
                            G[y + i, x + j] = np.maximum(G[y + i, x + j], c * k * .42)
    return G


def shot(b, t, hit):
    from xmas import clips_ctrip as Q
    s = score()
    i = min(s.n - 1, max(0, int(round((b - s.b0) * 4 * s.spb * 60))))
    return Q.taken(Q.moment(s, b, i, eye(b), look=dict(WIN=5. + 3. * hit, LAMP=2.6, AUPH=t)))


def blown(G):
    g = np.clip(G, 0, 255).astype(np.uint8)[:, :, [1, 2, 0]].transpose(2, 0, 1)
    return np.ascontiguousarray(g.repeat(P, 1).repeat(P, 2))


SIGNED = "artscii by hack.fo"


def sign(out):
    """Who made the picture: small, right in the corner at the bottom right, in the same letters at half the size (dots of 2 x 2)."""
    a = np.pad(tiny(SIGNED), ((1, 0), (2, 2)))
    a = a.repeat(2, 0).repeat(2, 1)
    d = far(a)
    q = out[:, H - 8 - a.shape[0]:H - 8, W - 8 - a.shape[1]:W - 8]
    q[:] = np.where(d < 3.9, (q * .15).astype(np.uint8), q)
    q[:] = np.where(a, np.array((190, 255, 220), np.uint8)[:, None, None], q)


# ---------------------------------------------------------------- the film
def picture(b, taken=None):
    b += 1e-7
    t = (b - B0) * BAR
    kick, snare = dying(b, KICKS, 7.), dying(b, SNARES, 8.)
    hit = max(kick, .55 * snare) if b >= DROP else 0.
    flare = max(0., 1 - (b - DROP) / .75) ** 2 if b >= DROP else 0.
    G = ground(b, t, hit, flare, taken)
    if b < DROP:
        for j, (w, a0, *_, kind) in enumerate(FIRST):
            a1 = FIRST[j + 1][1] if j < 2 else DROP
            come, go = (b - a0 + (.02 if j else .035)) / .085, (a1 - .012 - b) / .062
            v = min(1., come, go)
            if v > 0:
                p = early(j)
                lay_on(G, (p, copper(t, p.a, p.low, kind, hit=.8 * dying(b, [a0 + .04], 9.)), dict(v=v, t=j)))
        return blown(G)
    u = sm((b - 81.74) / .22)
    J, D = header(u, 1 + .40 * max(0., 1 - (b - DROP) / .058) ** 2)
    things = [(J, copper(t, J.b - 77 + 38 * u, J.b, "violet", half=16. - 6 * u, phase=TITLE, hit=max(hit * .8, flare), reach=1.05), dict(light=1 + .35 * flare, bulge=2 - u))]
    if b >= 80.2:
        things.append((D, copper(t, D.a, D.b, "pinks", n=5, half=10. - 2 * u, phase=DATE, hit=hit * .7, reach=1.1), dict(v=(b - 80.2) / .11, t=3, bulge=1.)))
    for j in range(5):
        v = min(1., (b - 81.95 - j) / .14, (82.97 + j - b) / .08)
        if v > 0:
            ps = act(j)
            things += [(p, drum(j, k, t, hit), dict(v=v, t=j)) for k, p in enumerate(ps)]
    if b > 86.94:
        for k, p in enumerate(everyone()):
            v = (b - 86.94 - .025 * k) / .13
            if v > 0:
                on = 87 + .25 * min(k, 3)                      # one act after the other flashes on the beat, the last two together, and with the last hit all of them
                blow = max(dying(b, [on], 5.), dying(b, [88.], 3.))
                rows = copper(t, p.a, p.b, ALL[k][1] + "s", n=4, half=10., phase=4.85, hit=max(blow, .3 * hit), reach=1.1, level=.92 + .08 * sm((b - on) / .03))
                things.append((p, rows, dict(v=v, t=k, light=1 + .35 * blow, bulge=0., flat=1. if k == 4 else .5)))
    lay_on(G, *things)
    if b > 80.5:
        small_lines(G, (b - 80.5) / .16)
    out = blown(G)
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
        cols = min(len(bars), int(os.environ.get("COLS", 5)))
        ims = []
        for b in bars:
            t = time.time(); o = picture(b); print(b, round(time.time() - t, 2), flush=True)
            ims.append(o[[2, 0, 1]].transpose(1, 2, 0))
        ims += [np.zeros_like(ims[0])] * (-len(ims) % cols)
        im = np.concatenate([np.concatenate(ims[j:j + cols], 1) for j in range(0, len(ims), cols)])
        w = int(os.environ.get("WIDE", 540)); im = Image.fromarray(im)
        (im if w == W else im.resize((w * cols, int(im.height * w * cols / im.width)), Image.LANCZOS)).save(sys.argv[2])
