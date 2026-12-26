"""The words of the short JÓLABASS in the snow. All big letters are our own graffiti alphabet (jola.py). Get: ice that cracks. Ready: cut by lasers. For: struck by lightning. JÓLABASS slams in on the drop, with snow on its rims and icicles.
Then every name is written over the harbour as a neon sign by a spark, burns to the drums, stands upside down in the water, and falls to snow that becomes the next one; JÓLABASS, date and place stay on top. At the end everybody stands there together."""
import math

import numba
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import glyphs, ink3 as K, jola
from .ctl import GX, GY
from .ears import ears

W, H, CX, CY = 1080, 1920, 12, 20
KICK = [b + v / 16 for b in range(48, 55) for v in (0, 4, 8, 11, 14)] + [55., 55.25, 55.5]
SHORE = 1370                                                  # where the water begins, for the image in it
ICE, VIO, BLUE, SNOWC = (.62, .86, 1.), (.62, .22, 1.), (.30, .28, 1.), (.90, .95, 1.)
rgb = lambda c: np.array((c[1], c[2], c[0]), np.float32)       # the picture's order


def smooth(x):
    x = np.clip(x, 0., 1.)
    return x * x * (3 - 2 * x)


def last(b, hits):
    j = int(np.searchsorted(hits, b + 1e-6)) - 1
    return (b - hits[j], j) if j >= 0 else (9., -1)


def rough(h, w, seed, cells=((9, 5), (30, 17), (120, 70))):
    """Cloudy noise in which every value between 0 and 1 is equally frequent."""
    r, o = np.random.default_rng(seed), 0.
    for n, (a, b) in enumerate(cells):
        o = o + np.asarray(Image.fromarray(r.random((max(2, h * a // 400 + 2), b * 2)).astype(np.float32)).resize((w, h), Image.BICUBIC)) * (1., .55, .35)[n]
    q = np.sort(o[::7, ::7].ravel())
    return (np.searchsorted(q, o.ravel()) / len(q)).reshape(h, w).astype(np.float32)


jola.G["ó"] = (jola.G["O"][0], jola.G["O"][1] + [[(36, -21, 1.), (51, -44, .9)]])      # Ó with a shorter accent, for the line under the date


class Piece:
    """One or more lines of graffiti, painted once. rows: (text, height of a capital, base line[, how much taller than wide])."""

    def __init__(self, rows, top, bottom, block, wide=(235, 244, 255), cap=.10, ice=0., seed=3, fit=930, tex=.34, x=548, order=.45, sweep=False, weight=1., wild=1.):
        self.L = [jola.lay(t, h, x, y, fit=fit, seed=seed + n, weight=weight, wild=wild) for n, (t, h, y, *_) in enumerate(rows)]
        for L, (_, _, y, *more) in zip(self.L, rows):          # taller, from the base line up
            f = np.array((1., more[0] if more else 1.))
            for l in L:
                l["polys"], l["lines"] = ([(q - (0, y)) * f + (0, y) for q in l[k]] for k in ("polys", "lines"))
                l["mid"] = (l["mid"] - (0, y)) * f + (0, y)
        ys = np.concatenate([p for L in self.L for l in L for p in l["polys"]])
        hh = max(L[0]["k"] for L in self.L) * 100
        self.hh, self.y0 = hh, int(max(0, ys[:, 1].min() - .30 * hh)) // 2 * 2
        self.h = h = int(min(H, ys[:, 1].max() + (.45 + .5 * ice) * hh)) - self.y0
        self.h = h = h // 2 * 2
        out = np.zeros((3, H, W), np.uint8)
        al, ink, fill = (np.zeros((h, W), np.float32) for _ in range(3))
        over = []
        for L in self.L:
            m = jola.masks(L, W, h, y0=self.y0, seed=seed)
            jola.paint(out, m, top=top, bottom=bottom, block=block, wide=wide, tex=tex)
            al = np.maximum(al, np.maximum(m["wide"], m["block"]))
            over.append(m["block"] > .5)
            ink, fill = np.where(m["block"] > .5, m["line"], ink), np.maximum(np.where(m["block"] > .5, 0, fill), m["fill"])
        p = out[:, self.y0:self.y0 + h].astype(np.float32)
        r = np.random.default_rng(seed)
        if ice:                                                # icicles along the lower rim
            im = Image.new("L", (W, h))
            d = ImageDraw.Draw(im)
            solid = al > .5
            foot = np.where(solid.any(0), h - 1 - solid[::-1].argmax(0), -1)
            x = 20.
            while x < W - 20:
                i, w = int(x), hh * (.035 + .045 * r.random())
                if foot[i] > 0:
                    d.polygon([(x - w, foot[i] - 7), (x + w, foot[i] - 7), (x + w * .15, foot[i] + hh * ice * (.10 + .55 * r.random() ** 2))], fill=255)
                x += w * 2 + hh * .16 * r.random()
            q = np.asarray(im, np.float32) / 255 * (1 - al)
            g = np.clip((np.arange(h)[:, None] - foot[None]) / (hh * .4), 0, 1)
            for c, (a, b) in enumerate(zip(rgb((.92, .97, 1.)), rgb((.35, .45, 1.)))):
                p[c] += 255 * q * (a * (1 - g) + b * g)
            al = al + q
        if cap:                                                # snow lies on every upper rim
            n = np.interp(np.arange(W), np.arange(0, W + 30, 15), r.random((W + 44) // 15))
            t = hh * cap * (.55 + .75 * n)
            low = K.run_down(ink.astype(np.float32))
            m = ((low > 0) & (low < t[None])).astype(np.float32)
            up = max(1, int(hh * cap * .45))
            m = np.maximum(m, np.concatenate([m[up:], np.zeros((up, W), np.float32)]))
            im = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W // 3, h // 3), Image.BOX).resize((W, h), Image.BICUBIC), np.float32) / 255
            m = np.clip((im - .42) * 5, 0, 1)
            sh = np.clip(K.run_down((m > .5).astype(np.float32)) / (hh * cap * 1.5), 0, 1)
            for c, (a, b) in enumerate(zip(rgb((1., 1., 1.)), rgb((.55, .66, 1.)))):
                p[c] = p[c] * (1 - m) + 255 * m * (a * (1 - sh) + b * sh)
            al = np.maximum(al, m)
        self.rgb, self.al, self.fill = np.ascontiguousarray(p, np.float32), np.ascontiguousarray(al, np.float32), fill
        self.noise = rough(h, W, seed)
        self.cx, self.cy = W / 2, float(np.mean([l["mid"][1] for L in self.L for l in L]))
        # the way of the hand: every letter begins a little after the one before it
        self.dist, self.when = np.full((h, W), 1e6, np.float32), np.full((h, W), 1., np.float32)
        self.ways, letters = [], [l for L in self.L for l in L]
        n = len(letters)
        key = [l["mid"][0] / W for l in letters] if sweep or len(self.L) > 1 else [j / max(1, n - 1) for j in range(n)]
        rowof = [j for j, L in enumerate(self.L) for _ in L]
        for j_, (l, u) in enumerate(zip(letters, key)):
            if j_ == 0 or rowof[j_] != rowof[j_ - 1]:          # what lies on top hides the tubes below
                self.dist[over[rowof[j_]]] = 1e6
            q = []
            for s in l["lines"]:
                e = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
                q += [(x_, y_, v, float(j == 0)) for j, ((x_, y_), v) in enumerate(zip(s, e))]
            q = np.array(q, np.float64)
            base = 0.
            for j in range(len(q)):                            # length so far, over all strokes
                if q[j, 3] > .5:
                    base = q[j - 1, 2] if j else 0.
                q[j, 2] += base
            q[:, 2] /= max(q[-1, 2], 1e-6)
            w0, w1 = order * u, order * u + 1 - order
            self.ways.append((q, w0, w1))
            K.field(q, self.y0, h, W, self.dist, self.when, w0, w1, hh * .5)
        # the same in the cells of the page: its light, for the shine on the sky and the image in the water
        a, b = -(-(self.y0 + h) // CY) * CY, self.y0 // CY * CY
        full = np.zeros((4, a - b, W), np.float32)
        full[:3, self.y0 - b:self.y0 - b + h], full[3, self.y0 - b:self.y0 - b + h] = self.rgb / 255, self.al
        c = full.reshape(4, (a - b) // CY, CY, GX, CX).mean((2, 4))
        self.r0, self.cells, self.cover = b // CY, c[[2, 0, 1]].transpose(1, 2, 0), c[3]
        t = np.zeros((a - b, W), np.float32)
        t[self.y0 - b:self.y0 - b + h] = np.exp(-(self.dist / (hh * .11)) ** 2)
        self.tube = t.reshape((a - b) // CY, CY, GX, CX).mean((1, 3))
        self.still = np.zeros(H, np.float32)
        half = lambda a: np.ascontiguousarray(a.reshape(*a.shape[:-2], h // 2, 2, W // 2, 2).mean((-3, -1)), np.float32)
        self.less = [half(a) for a in (self.rgb, self.al, self.when, self.noise)]

    def points(self, n, seed, line=False):
        """n places in its letters (or on their middle lines), with the moment at which each is written."""
        y, x = np.nonzero((self.dist < 4) if line else (self.fill > .5))
        k = np.random.default_rng(seed).integers(0, len(x), n)
        return x[k].astype(float), y[k] + float(self.y0), self.noise[y[k], x[k]], self.when[y[k], x[k]]

    def heads(self, u):
        """Where the hand is in every letter that is being written."""
        o = []
        for q, w0, w1 in self.ways:
            t = (u - w0) / (w1 - w0)
            if 0 < t < 1:
                o.append((np.interp(t, q[:, 2], q[:, 0]), np.interp(t, q[:, 2], q[:, 1])))
        return o

    def draw(self, out, z=1., wide=1., dx=0., dy=0., gain=1., white=0., shift=None, u=9., thr=0., hot=(0., 0., 0.)):
        if z < .66:                                            # much smaller: from the copy half the size
            a, l, w, n = self.less
            return K.blit(out, a, l, self.y0 // 2, self.cx / 2, self.cy / 2, float(z * 2), float(z * 2 * wide), float(self.cx / 2 + dx), float(self.cy / 2 + dy), float(gain), float(white), self.still if shift is None else shift, w, float(u), n, float(thr), rgb(hot))
        K.blit(out, self.rgb, self.al, self.y0, self.cx, self.cy, float(z), float(z * wide), float(dx), float(dy), float(gain), float(white), self.still if shift is None else shift, self.when, float(u), self.noise, float(thr), rgb(hot))


def bolt(p, q, r, rough_=.20, n=5):
    """A crooked line from p to q."""
    v = np.array([p, q], float)
    for _ in range(n):
        d = v[1:] - v[:-1]
        m = (v[1:] + v[:-1]) / 2 + np.stack([-d[:, 1], d[:, 0]], 1) * (r.random((len(d), 1)) - .5) * 2 * rough_
        o = np.empty((len(v) + len(m), 2))
        o[::2], o[1::2] = v, m
        v = o
    return v


def lines(v, w, far, soft, col):
    c = np.repeat(rgb(col)[None], len(v) - 1, 0)
    return np.concatenate([v[:-1], v[1:], np.tile((w, far, soft), (len(v) - 1, 1)), c], 1)


class Say:
    def __init__(self, s):
        numba.set_num_threads(1)                               # four processes draw at once
        E = ears(s)
        self.s = s
        # ---- the words
        self.get = Piece([("GET", 400, 880, 1.2)], x=572, top=(176, 232, 255), bottom=(64, 104, 255), block=(28, 24, 130), wide=(200, 232, 255), ice=.5, cap=.07, seed=4, fit=840)
        self.ready = Piece([("READY", 330, 850, 1.45)], top=(196, 110, 255), bottom=(70, 60, 255), block=(40, 10, 120), wide=(150, 210, 255), cap=0, seed=5, fit=930, sweep=True, order=.10)
        self.for_ = Piece([("FOR", 400, 880, 1.2)], x=572, top=(238, 200, 255), bottom=(136, 60, 255), block=(40, 8, 110), wide=(190, 160, 255), cap=0, seed=6, fit=840)
        self.jola = Piece([("JÓLABASS", 250, 610, 1.45)], top=(226, 140, 255), bottom=(92, 48, 255), block=(52, 12, 140), wide=(226, 236, 255), ice=.62, cap=.11, seed=3, fit=950)
        self.date = Piece([("26 DECEMBER", 150, 825, 1.1)], top=(180, 234, 255), bottom=(88, 136, 255), block=(44, 14, 130), wide=(150, 110, 255), cap=.10, seed=8, fit=900)
        self.place = Piece([("TóRSHAVN", 130, 1014)], top=(236, 180, 255), bottom=(150, 80, 255), block=(44, 14, 130), wide=(220, 235, 255), cap=.10, seed=9, fit=800)
        sign = dict(top=(150, 74, 255), bottom=(70, 32, 220), block=(30, 8, 96), wide=(150, 120, 255), cap=.08, tex=.42)
        # one act, one block; its lines do not touch (measured, see fit3.py), and the X lies over the gap
        rows = [[("BRYNJOLFUR", 250, 950, 2.25)], [("ANTHONY", 210, 782, .84), ("CHARLES", 210, 1041, .72)], [("DAGMAR", 300, 951, 1.52)], [("JVNTOR", 210, 768, 0.74), ("TRYGVII", 210, 1041, 0.72), ("X", 92, 902, 1.)], [("SOLMUNDE", 210, 771, .96), ("BARA MARIN", 210, 1054, 1.11), ("X", 92, 910, 1.)]]
        self.names = [Piece(r, **sign, seed=11 + j, fit=(950, 950, 950, 830, 940)[j], weight=.92 if j == 0 else 1.) for j, r in enumerate(rows)]
        # ---- all of them together, at the end: every act has one row and one colour, the rows stand tight
        two = dict(top=(184, 236, 255), bottom=(96, 146, 255), block=(36, 18, 130), wide=(120, 90, 235)), dict(top=(238, 190, 255), bottom=(150, 84, 255), block=(48, 12, 130), wide=(150, 180, 255))
        acts = [("BRYNJOLFUR", 84, 646), ("ANTHONY CHARLES", 84, 804), ("DAGMAR", 84, 955, 1.02), ("JVNTORxTRYGVII", 84, 1111), ("SOLMUNDE x BARA MARIN", 84, 1264, 1.26)]
        self.all = [Piece([r], **two[j % 2], x=546, cap=.10, seed=31 + j, fit=964, weight=.92, wild=.45) for j, r in enumerate(acts)]
        self.tubes = [ICE, (.92, .60, 1.), ICE, (.92, .60, 1.), ICE]
        # ---- ice that breaks
        r = np.random.default_rng(7)
        g = self.get
        P = np.stack([r.uniform(60, 1020, 70), r.uniform(g.y0 + 20, g.y0 + g.h - 60, 70)], 1)
        P[:14] = np.array((540, 670)) + r.normal(0, 1, (14, 2)) * (130, 80)
        self.lab, self.gap = np.zeros((g.h, W), np.int32), np.zeros((g.h, W), np.float32)
        K.nearest(g.h, W, g.y0, P, self.lab, self.gap)
        self.P, self.Pr = P, r.random((70, 5))
        # ---- signs for snow and sparks
        sizes, half = (10, 14, 19, 26, 36), 22
        signs = "*+.x*#%"
        self.S, self.half = np.zeros((len(signs), len(sizes), 2 * half, 2 * half), np.float32), half
        for i, ch in enumerate(signs):
            for j, v in enumerate(sizes):
                im = Image.new("L", (2 * half, 2 * half))
                ImageDraw.Draw(im).text((half, half), ch, font=ImageFont.truetype(glyphs.FONT, v), fill=255, anchor="mm")
                self.S[i, j] = np.asarray(im, np.float32) / 255
        r = np.random.default_rng(21)
        n = 1150
        self.fx, self.fy, self.fr = r.random(n), r.random(n), r.random((n, 5))
        lay = np.sort(self.fr[:, 0] ** 1.35)                    # few near ones, many far ones
        self.lay = .25 + .75 * lay
        self.fs = np.digitize(lay, (.22, .48, .74, .92))
        self.fg = np.where(self.fr[:, 1] < .70, 0, np.where(self.fr[:, 1] < .86, 1, 2))
        b = np.asarray(s.beat, float) / 4
        bass = np.clip([E("bass", v) for v in b], 0, 1.2)
        kick = np.array([math.exp(-last(v, KICK)[0] * 9.) if v >= 48 else 0. for v in b])
        self.beat = b
        self.wind = np.cumsum((.35 + 1.1 * bass * (b >= 48) + 2.6 * kick) / 60.)
        # ---- texture of signs for paint, and the small type
        a = glyphs.atlas()
        pick = np.random.default_rng(2).choice([glyphs.index(c) for c in "JOLABS26#%@&$XKW"], (GY, GX))
        self.tex = np.ascontiguousarray(a[pick].transpose(0, 2, 1, 3).reshape(H, W), np.float32)
        self.small = {}

    # ---------------------------------------------------------------- what stands when
    def state(self, b):
        """The pieces that shine at this moment: (piece, how bright, part written, part worn away, tube)."""
        o = []
        if b < 47.25:
            if b > 46.89:
                o.append((self.get, .9 * smooth((b - 46.9) / .08) * (1 - smooth((b - 47.17) / .07)), 9., 0., None))
        elif b < 47.75:
            o.append((self.ready, 1.1 * (1 - smooth((b - 47.68) / .07)), (b - 47.25) / .11, 0., None))
        elif b < 48:
            o.append((self.for_, 1.0, 9., 0., None))
        elif b < 48.94:
            k = .95 + .6 * math.exp(-last(b, KICK)[0] * 12)
            v = self.moved(b)
            o += [(p, k * (1 - v), 9., v, None) for p in (self.jola, self.date, self.place)]
        for j, p in enumerate(self.names):
            k = 49 + j
            if k - .10 < b < k + .99:
                o.append((p, self.power(b, k), (b - k + .06) / .22, self.worn(b, k + 1), self.tubes[j]))
        if b >= 53.98:
            o += [(p, .55 + .35 * math.exp(-last(b, KICK)[0] * 12), 9., 1 - self.there(b, j), None) for j, p in enumerate(self.all)]
        return o

    def moved(self, b):
        """JÓLABASS, date and place stand large on the drop; then they go up and make room (0 to 1)."""
        return float(smooth((b - 48.82) / .14))

    def there(self, b, j):
        """How far line j of the last picture has come in."""
        return float(np.clip((b - 53.975 - .018 * j) / .03, 0, 1))

    def pose(self, b, big, head):
        """Size and place (middle) of what stays on the picture from the drop on."""
        u = self.moved(b)
        return [p + (q - p) * u for p, q in zip(big, head)]

    def worn(self, b, k):
        """How far a word is worn away that ends at bar k."""
        return float(1.06 * smooth((b - k + .17) / .15)) if b > k - .17 else 0.

    def power(self, b, k):
        """How bright the tubes burn: written, then they flicker on, then they blaze to the drums."""
        t = b - k
        if t < .15:
            return .62
        if t < .235:
            return (1.5, .25, 1.2, .2, .9, 1.6, .5, 1.5)[min(7, int((t - .15) / .0107))]
        return .72 + .78 * math.exp(-last(b, KICK)[0] * 9)

    # ---------------------------------------------------------------- light on the page, before it is set
    def cells(self, b, glyph, ink, paper, lum):
        if b < 46.5:
            return
        t = b - 48
        if 0 <= t < .2:                                        # the drop lifts the whole place for a moment
            k = 1 + 1.0 * math.exp(-t * 26)
            ink *= k
            paper *= k
        if b > 53.97:                                          # the town steps back behind the names
            k = 1 - .36 * smooth((b - 53.97) / .06) * smooth((np.arange(GY) - 32) / 5.)
            for a in (ink, paper, lum):
                a *= k[:, None, None].astype(np.float32)
        for a, least in ((ink, .30), (paper, .06), (lum, .06)):          # few colours: a green window is a warm one tonight
            g = a[50:, :, 1]
            m = (g > least) & (g > 1.25 * a[50:, :, 0]) & (g > 1.25 * a[50:, :, 2])
            a[50:][m] = g[m][:, None] * np.array((1.25, .78, .26), np.float32)
        q, x = np.mgrid[SHORE // CY + 4:GY, :GX]               # the near water is never black: long violet swell
        v = (.5 + .5 * np.sin(x * .16 + q * .55 + b * 5.) * np.sin(x * .07 - q * .9 - b * 3.4))[..., None] * smooth((q - SHORE / CY - 4) / 16.)[..., None]
        ink[SHORE // CY + 4:] += (v ** 2 * np.array((.20, .09, .52))).astype(np.float32)
        paper[SHORE // CY + 4:] += ((.035 + .065 * v) * np.array((.42, .16, 1.)) * smooth((q - SHORE / CY - 4) / 16.)[..., None]).astype(np.float32)
        for p, power, u, thr, tube in self.state(b):
            n = len(p.cells)
            r = slice(p.r0, min(GY, p.r0 + n))
            n = r.stop - r.start
            here = np.ones((1, GX), np.float32)
            if u < 1.3:                                        # as far as it is written: from left to right
                here = np.clip((u * 1.15 - np.linspace(0, 1, GX)[None] * .5) * 4, 0, 1)
            here = here * max(0., 1 - thr) * min(1., 1.3 * float(power))
            dark = (1 - .80 * np.minimum(1, p.cover[:n] * 1.4) * here)[..., None]
            for a in (ink, paper, lum):
                a[r] *= dark
            c = p.cells[:n] * .55
            if tube is not None:
                c = c * .6 + p.tube[:n, :, None] * np.asarray(tube, np.float32) * 1.5
                wet = np.maximum(0., p.tube[:n] - .10)[..., None] * np.asarray(tube, np.float32) * 1.9 * float(power) * here[..., None]
            c = c * float(power) * here[..., None]
            if tube is None:
                wet = np.maximum(0., c * 1.5 - .10)
            lum[r] += c * np.array((.60, .52, .95), np.float32) * (.62 * max(0., 1 - thr))      # its shine is violet, and goes with it
            if p in self.all:
                continue
            for q in range(SHORE // CY, min(GY, SHORE // CY + 24)):      # the image in the water: it stands on its head, pressed flat, and the waves pull it apart
                d = q - SHORE // CY
                j = n - 1 - int((d + .5) / .80)
                if j < 0:
                    continue
                s = int(round((.4 + .07 * d) * math.sin(q * .9 + b * 24.) + (.2 + .03 * d) * math.sin(q * 2.3 - b * 35.)))
                v = np.roll(wet[j], s, 0) * (1.15 if q % 4 != 3 else .70) * (1 - .60 * d / 24)
                v = v * np.array((.45, .30, .55), np.float32) + v.max(1)[:, None] * np.array((.16, .10, .75), np.float32)      # water is blue, whatever shines on it
                on = v.max(1) > .05
                glyph[q, on] = glyphs.index("=~-="[q % 4])
                ink[q, on] = ink[q, on] * .35 + v[on] * 2.2
                paper[q, on] = paper[q, on] * .5 + v[on] * .13
                lum[q, on] += v[on] * .22

    # ---------------------------------------------------------------- on the finished picture
    def pixels(self, b, out):
        i = min(int(np.searchsorted(self.beat, b)), len(self.beat) - 1)
        t = float(self.s.t[i])
        self.tree(b, t, out)
        self.snow(b, t, float(self.wind[i]), out, 0, .82)
        if b < 48:
            self.before(b, out)
        else:
            self.evening(b, out)
            self.small_print(b, out)
        self.sparks(b, out)
        self.snow(b, t, float(self.wind[i]), out, .82, 9.)

    def snow(self, b, t, w, out, near0, near1):
        k = (self.lay >= near0) & (self.lay < near1)
        l, r = self.lay[k], self.fr[k]
        X = ((self.fx[k] + (.012 * t + .055 * w) * l + .03 * r[:, 2]) % 1.) * 1240 - 80
        Y = ((self.fy[k] + (.070 * t + .035 * w) * (.45 + l)) % 1.) * 2040 - 60
        a = 62 * l
        x = X + a * np.sin(Y * .0052 + w * 1.25 + r[:, 2] * 2.4) + .4 * a * np.sin(Y * .013 - w * 2.1 + r[:, 3] * 6.28)
        y = Y + .8 * a * np.sin(X * .0061 - w * 1.10 + r[:, 3] * 2.4)
        light = (.30 + .62 * l) * (.70 + .55 * math.exp(-last(b, KICK)[0] * 8) * (b >= 48))
        for h, p in ((48., 1.), (54., .7)):                    # the drop blows it away in a ring
            q = b - h
            if 0 <= q < .5:
                dx, dy = x - 540, y - 680
                d = np.hypot(dx, dy) + 1
                push = p * 420 * math.exp(-q * 7) * q ** .35 * np.exp(-((d - 1900 * q) / 420) ** 2)
                x, y = x + dx / d * push, y + dy / d * push
                light = light + p * .8 * np.exp(-((d - 1900 * q) / 260) ** 2) * math.exp(-q * 5)
        if near0 > 0 and b > 48.85:                            # the near ones keep off the small type
            light = np.where(((y > 1672) & (y < 1796) & (np.abs(x - 540) < 412)) | ((y > 1868) & (x > 750)), 0., light)
        col = rgb(SNOWC)[None] * .75 + rgb(VIO)[None] * .25 * r[:, 4:5]
        K.stamp(out, x, y, self.fg[k], self.fs[k], col.astype(np.float32), light, self.S, self.half)

    def tree(self, b, t, out, high=9.6, wide=3.0, n=190):
        """One big Christmas tree of nothing but light on the quay: strings of lamps from the star down, and with every drum a wave of light runs up. It stands in the water, too."""
        from . import clips_ctrip as Q, clips_s3 as C
        e, at = C.eye(b), C.SPOT
        u = (np.arange(n) + .5) / n
        k = np.arange(n)
        h = 1 - np.sqrt(u)
        a = 2.39996 * k + .30 * t
        r = wide * (1 - h) ** .90
        p = np.stack([at[0] + r * np.cos(a), at[1] + high * h, at[2] + r * np.sin(a)], 1)
        x, y, d, _ = Q.flat(np.concatenate([p, [[at[0], at[1] + high + .4, at[2]], [at[0], at[1], at[2]]]]), e)
        x, y = x * 2, y * 2
        q = last(b, C.HITS)[0]
        wave = np.exp(-((h - 5.5 * q) / .15) ** 2) * math.exp(-q * 3) if q < 1 else 0.
        front = np.cos(a) > -.1                                 # what hangs behind is hidden by the boughs
        light = ((.80 + .35 * np.sin(t * 5 + k * 2.1)) + 1.0 * wave) * np.where(front, 1., .25)
        top, foot = y[n], y[n + 1]
        K.cone(out, float(x[n]), float(top), float(foot + 4), float((x[:n].max() - x[:n].min()) / 2 + 9), .10)
        col = np.array([rgb(c) for c in ((.62, .88, 1.), (.80, .30, 1.), (1., 1., 1.), (1., .74, .30))], np.float32)[k % 4]
        size = np.where(wave > .4, 2, 1) if np.ndim(wave) else np.ones(n, int)
        K.caps(out, np.concatenate([x[:n, None], y[:n, None], x[:n, None] + .1, y[:n, None], np.full((n, 1), 1.9), np.full((n, 1), 4.5), np.full((n, 1), .42), col * np.minimum(1.6, light)[:, None]], 1).astype(np.float64)[front])
        K.stamp(out, x[:n], y[:n], np.zeros(n, int), size, col, np.minimum(1.2, light) * .7, self.S, self.half)
        Y = SHORE + (foot - y[:n]) * .8 + 6                    # and once more in the water
        K.stamp(out, x[:n] + 7 * np.sin(Y * .09 + b * 24.), Y, np.full(n, 1), size, col, light * .55 * np.clip(1 - (Y - SHORE) / 420, 0, 1), self.S, self.half)
        s = 1 + .5 * math.exp(-q * 9)
        X, T = float(x[n]), float(top)
        rays = np.array([(X - dx * 19 * s, T - dy * 19 * s, X + dx * 19 * s, T + dy * 19 * s) for dx, dy in ((1, 0), (0, 1.25), (.55, .55), (.55, -.55))])
        K.caps(out, np.concatenate([rays, np.tile((1.6, 7., .55), (4, 1)), np.repeat(rgb((.92, .95, 1.))[None], 4, 0)], 1))

    def tear(self, b, much, seed=0):
        r = np.random.default_rng(int(b * 990) + seed)
        s = np.zeros(H, np.float32)
        for _ in range(7):
            y = r.integers(300, 1000)
            s[y:y + r.integers(10, 60)] = (r.random() - .5) * much
        return s

    def before(self, b, out):
        if b < 47.42:                                          # GET: frost grows to letters; on the beat it cracks, then it flies apart
            g = self.get
            if b < 47.:
                u = (b - 46.90) / .09
                if u > 0:
                    g.draw(out, gain=.92, thr=1.05 * (1 - smooth(u)) if u < 1 else 0., hot=(.5, .7, 1.))
            elif b < 47.165:
                q = b - 47.
                g.draw(out, gain=1 + .25 * math.exp(-q * 30), white=.65 * math.exp(-q * 45), z=1 + .05 * math.exp(-q * 30))
                self.cracks(out, smooth(q / .10))
            else:
                q = (b - 47.165) / .235
                v, r = self.P - (540, 670), self.Pr
                d = np.hypot(*v.T) + 60
                far = (1 - (1 - min(1., q)) ** 2) * (520 + 900 * r[:, 0])
                a = (r[:, 1] - .5) * 7 * q
                S = np.stack([self.P[:, 0], self.P[:, 1], v[:, 0] / d * far, v[:, 1] / d * far + 900 * q * q * (.4 + r[:, 2]), np.cos(a), np.sin(a), np.maximum(.02, (1 + .4 * q * r[:, 3]) * min(1., 2.6 * max(0., 1 - q)) ** .8), np.full(70, 1. if q < .98 else 0.), np.full(70, 170.)], 1)
                K.shards(out, g.rgb, g.al, self.lab, g.y0, S, 1.05)
        if 47.25 <= b < 47.80:                                 # READY: lasers cut it out of the night, two to a letter; then they cut it through
            g, u = self.ready, (b - 47.25) / .11
            v = max(0., b - 47.655) / .095
            if v <= 0:
                g.draw(out, u=u if u < 1.4 else 9., hot=(1., .85, 1.), gain=1 + .22 * math.exp(-max(0, b - 47.5) * 14) * (b > 47.5), z=1 + .04 * math.exp(-max(0, b - 47.5) * 26) * (b > 47.5))
                for x, y in g.heads(u):
                    for x0 in (90, 990):
                        K.caps(out, lines(np.array([(x0 + .25 * (x - 540), -30), (x, y)]), 2.4, 9., .55, (.55, .35, 1.)))
                    K.caps(out, lines(np.array([(x, y), (x + .1, y)]), 9., 16., .9, (.95, .9, 1.)))
            elif v < 1:
                s = np.zeros(H, np.float32)
                for y0, y1, k in ((0, 600, 1.), (600, 725, -1.), (725, H, 1.)):
                    s[y0:y1] = k * (18 + 1500 * v ** 2.2)
                g.draw(out, shift=s, gain=1.1, white=.4 * math.exp(-v * 5))
                for y in (600, 725):
                    K.caps(out, lines(np.array([(-40., y), (1120., y)]), 2.5 * (1 - v), 10., .7 * (1 - v), (.6, .8, 1.)))
        if b >= 47.74:                                         # FOR: lightning
            hits = [47.75, 47.8125, 47.906, 47.969]
            q, j = last(b, hits)
            if j >= 0:
                g = self.for_
                f = math.exp(-q * 42)
                g.draw(out, gain=.80 + .75 * f, white=.7 * f, shift=self.tear(b, 90 * f) if f > .3 else None, z=1 + .06 * f)
                r = np.random.default_rng(int(b * 268))       # a new shape at every picture
                L = g.L[0]
                show = min(1., .25 + 1.1 * f)
                for n, l in enumerate(L):
                    if j == 0 or n == (j - 1) % 3 or q < .012:
                        x = float(l["mid"][0])
                        K.caps(out, lines(bolt((x + 240 * (r.random() - .5), -20), (x + 60 * (r.random() - .5), l["mid"][1] - g.hh * .45), r), 3.6 * show, 13., .60 * show, (.72, .62, 1.)))
                for _ in range(5):                             # and it creeps round the letters
                    l = L[r.integers(0, 3)]
                    y, x = l["mid"][1] + (r.random(2) - .5) * g.hh * 1.1, l["mid"][0] + (r.random(2) - .5) * g.hh * .95
                    K.caps(out, lines(bolt((x[0], y[0]), (x[1], y[1]), r, .32, 4), 2.0, 8., .5, (.70, .80, 1.)))

    def cracks(self, out, u):
        g = self.get
        far = np.hypot(np.arange(W)[None] - 540, (np.arange(g.h)[:, None] + g.y0 - 670) * 1.3)
        m = np.clip(3.4 - self.gap, 0, 1) * (far < 80 + 620 * u) * g.al
        lit = np.clip(6.5 - self.gap, 0, 1) * (far < 80 + 620 * u) * g.al * .55
        p = out[:, g.y0:g.y0 + g.h].astype(np.float32)
        for c, (dark, light) in enumerate(zip(rgb((.02, .02, .20)), rgb((1., 1., 1.)))):
            p[c] = p[c] * (1 - lit) + 255 * light * lit
            p[c] = p[c] * (1 - m) + 255 * dark * m
        out[:, g.y0:g.y0 + g.h] = np.clip(p, 0, 255).astype(np.uint8)

    def evening(self, b, out):
        k, j = last(b, KICK)
        t = b - 48
        slam, flash, beat = .55 * math.exp(-t * 34), .8 * math.exp(-t * 26), math.exp(-k * 14)
        for p, head in ((self.date, (.84, 540, 418, 1.00)), (self.jola, (.70, 540, 252, 1.20)), (self.place, None)):
            gone = 0. if head else self.moved(b)               # the place breaks to snow like the names; from then on it stands small on the water
            if gone >= 1:
                continue
            z, x, y, wide = self.pose(b, (1., 540, p.cy, 1.), head) if head else (1., 540, p.cy, 1.)
            z *= 1 + slam + .030 * beat
            p.draw(out, z=z, wide=wide, dx=x - p.cx, dy=y - p.cy, gain=1.14 + .25 * beat, white=flash + (.5 * math.exp(-(b - 54) * 26) if b >= 54 else 0.), shift=self.tear(b, 260 * math.exp(-t * 40)) if t < .05 else None, thr=gone)
        for j, p in enumerate(self.all):
            v = self.there(b, j) if b > 53.97 else 0.
            if v > 0:
                q = max(0., b - 54 - .018 * j)
                p.draw(out, z=1 + .5 * (1 - v) + .02 * beat, gain=1.22 + .22 * beat, white=.8 * math.exp(-q * 30), thr=0.)
        for n, p in enumerate(self.names):
            h = 49 + n
            if not h - .06 < b < h + .99:
                continue
            u, thr, power = (b - h + .06) / .22, self.worn(b, h + 1), self.power(b, h)
            p.draw(out, u=u if u < 1.4 else 9., thr=thr, gain=.46 + .50 * power, hot=(.5, .6, 1.))
            K.neon(out, p.dist, p.when, self.tex, p.noise, p.y0, float(u if u < 1.6 else 9.), float(power), rgb(self.tubes[n]), float(p.hh * .036), float(thr))
            for x, y in p.heads(u):
                K.caps(out, lines(np.array([(x, y), (x + .1, y)]), 7., 15., .9, (.95, .97, 1.)))

    def sparks(self, b, out):
        """What falls off one word flies to the next one, and the spark throws stars."""
        chain = [(self.jola, self.names[0], 49)] + [(self.names[j], self.names[j + 1], 50 + j) for j in range(4)] + [(self.names[4], None, 54)]
        for A, B, k in chain:
            if not k - .18 < b < k + .24:
                continue
            n = 900
            x0, y0, a, _ = A.points(n, k)
            if B is None:                                      # to all the lines of the last picture
                x1, y1, _, w = (np.concatenate(v) for v in zip(*[p.points(180, k + j) for j, p in enumerate(self.all)]))
            else:
                x1, y1, _, w = B.points(n, k + 1, line=True)
            t0 = k - .17 + .13 * a
            t1 = k - .06 + .22 * w if B else k - .01 + 0 * w
            u = (b - t0) / (t1 - t0)
            r = np.random.default_rng(k).random((n, 4))
            e = smooth(u)
            d = np.sin(np.pi * np.clip(u, 0, 1))
            ang = r[:, 0] * 6.28 + 3.5 * u
            x = x0 + (x1 - x0) * e + d * np.cos(ang) * (60 + 230 * r[:, 1])
            y = y0 + (y1 - y0) * e + d * (np.sin(ang) * (40 + 120 * r[:, 1]) + 90 * r[:, 2])
            light = np.where((u > 0) & (u < 1), .55 + .45 * r[:, 3], 0.)
            col = rgb(SNOWC)[None] * (1 - .5 * r[:, 2:3]) + rgb(VIO)[None] * .5 * r[:, 2:3]
            K.stamp(out, x, y, (r[:, 3] * 2.4).astype(int), (r[:, 0] * 3.2).astype(int), col.astype(np.float32), light, self.S, self.half)
            if B:                             # stars from the tip of the spark
                for j in range(1, 7):
                    v = (b - .010 * j - k + .06) / .22
                    q = np.random.default_rng(int(b * 268) + j * 7919)
                    for x, y in B.heads(v):
                        s = q.random((5, 2))
                        X, Y = x + (s[:, 0] - .5) * 34 * j, y + (s[:, 1] - .6) * 20 * j + 2.2 * j * j
                        K.stamp(out, X, Y, np.where(s[:, 0] < .5, 1, 2), np.full(5, max(0, 2 - j // 3)), np.repeat(rgb(ICE)[None], 5, 0), np.full(5, 1.1 - .15 * j), self.S, self.half)

    # ---------------------------------------------------------------- small type
    def text(self, out, text, size, y, col, light=1., alpha=1., x=None, step=None, small=0, rim=0):
        """A line in the machine's own letters. x: left edge, or None for the middle. step: distance of the letters. small: so many letters at the beginning are smaller and dimmer."""
        key = text, size, step, small, rim
        if key not in self.small:
            f, g = ImageFont.truetype(glyphs.FONT, size), ImageFont.truetype(glyphs.FONT, max(8, int(size * .70)))
            a = step or f.getlength("M")
            im = Image.new("L", (int(a * len(text)) + 8, int(size * 1.4)))
            d = ImageDraw.Draw(im)
            for j, ch in enumerate(text):
                d.text((4 + a * (j + .5), size), ch, font=g if j < small else f, fill=170 if j < small else 255, anchor="ms")
            dark = None
            if rim:                                            # a dark outline round every letter, in place of a bar
                dark = Image.new("L", im.size)
                dd = ImageDraw.Draw(dark)
                for j, ch in enumerate(text):
                    dd.text((4 + a * (j + .5), size), ch, font=f, fill=255, anchor="ms", stroke_width=rim)
                dark = np.asarray(dark.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
            self.small[key] = np.asarray(im, np.float32) / 255, a * len(text), dark
        m, w, dark = self.small[key]
        if dark is not None:
            K.mix(out, dark, int(round((W - w) / 2 if x is None else x)) - 4, int(y - size), rgb((.05, .01, .13)), 1., float(alpha) * .94)
        K.mix(out, m, int(round((W - w) / 2 if x is None else x)) - 4, int(y - size), rgb(col), float(light), float(alpha))
        return w

    def small_print(self, b, out):
        """Who asks us in, and who drew it: there from the first name on, quietly."""
        a = float(smooth((b - 48.88) / .12))
        v = ImageFont.truetype(glyphs.FONT, 44).getlength("M")
        left = (W - 30 * v) / 2                                # both rows are as wide as each other
        self.text(out, "Tórshavn", 44, 1716, (.80, .94, 1.), 1., a, x=left, rim=5)
        self.text(out, "Secret location TBA", 44, 1716, (.92, .82, 1.), 1., a, x=left + 11 * v, rim=5)
        self.text(out, "Hosted by Gorilla Undirgrundin", 44, 1780, (.92, .82, 1.), 1., a, x=left, rim=5)
        w = 18 * ImageFont.truetype(glyphs.FONT, 24).getlength("M")
        self.text(out, "artscii by hack.fo", 24, 1900, (.82, .88, 1.), .82, a, x=1064 - w)      # in the corner, as a signature


def make(name, s):
    return Say(s)
