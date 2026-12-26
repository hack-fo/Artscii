"""Words made of lamps that hang in the air over the town. The lamps come from somewhere, the streets or the mirror ball,
and every letter is complete on its own drum hit. They are real things in the world of the drone: it can fly round them, and the water shows them."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import FONTS
from .drone import F, unit

PI, TAU = math.pi, 2 * math.pi

# The letters of an old computer: strokes two dots wide, dots twice as high as they are wide.
OLD = {k: v.split() for k, v in dict(
    H="11..11 11..11 11..11 111111 11..11 11..11 11..11 ......",
    a="...... ...... .1111. ....11 .11111 11..11 .11111 ......",
    p="...... ...... 11111. 11..11 11..11 11111. 11.... 11....",
    y="...... ...... 11..11 11..11 11..11 .11111 ....11 .1111.",
    n="...... ...... 11111. 11..11 11..11 11..11 11..11 ......",
    e="...... ...... .1111. 11..11 111111 11.... .1111. ......",
    w="....... ....... 11...11 11.1.11 11.1.11 1111111 .11.11. .......",
    r="...... ...... 11.111 1111.. 11.... 11.... 11.... ......",
    f="..1111 .11... 11111. .11... .11... .11... .11... ......",
    o="...... ...... .1111. 11..11 11..11 11..11 .1111. ......",
    m="........ ........ 1111111. 11.11.11 11.11.11 11.11.11 11.11.11 ........",
    h="11.... 11.... 11111. 11..11 11..11 11..11 11..11 ......",
    c="...... ...... .1111. 11..11 11.... 11..11 .1111. ......",
    k="11.... 11.... 11..11 11.11. 1111.. 11.11. 11..11 ......").items()}
OLD["."] = ".. .. .. .. .. 11 11 ..".split()
BLOCK = ["111111"] * 7 + ["......"]


def typed(text, gap=1.):
    """Lamps of a line in the old computer's letters: across, up (0: the base line), letter; and how wide the line is."""
    x, out, j = 0., [], 0
    for ch in text:
        if ch == " ":
            x += 4.
            continue
        g = OLD[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "1":
                    out += [(x + c + .5, 2 * (7 - r) - .5, j), (x + c + .5, 2 * (7 - r) - 1.5, j)]
        x += len(g[0]) + gap
        j += 1
    return np.array(out, float), x - gap


def drawn(text, font, cells, tall=1., track=0., fat=0):
    """The same in the letters of a font, `cells` lamps from the left to the right."""
    path = str(FONTS / font)
    f = ImageFont.truetype(path, 400)
    left, at = 0., []
    for ch in text:
        at.append(left)
        left += f.getlength(ch) + track * 400
    out, j = [], 0
    asc = f.getbbox("H")
    whole = left - track * 400
    k = whole / cells                                        # pixels to a lamp
    for ch, x in zip(text, at):
        if ch == " ":
            continue
        im = Image.new("L", (int(whole) + 200, 760))
        ImageDraw.Draw(im).text((100 + x, 100), ch, font=f, fill=255, stroke_width=fat)
        a = np.asarray(im, np.float32) / 255
        base = 100 + asc[3]
        nx, ny = int(whole / k) + 4, int(700 * tall / k)
        for r in range(-ny // 3, ny):
            for c in range(-2, nx):
                px, py = 100 + (c + .5) * k, base - (r + .5) * k / tall
                x0, x1, y0, y1 = int(px - k / 2), int(px + k / 2) + 1, int(py - k / 2 / tall), int(py + k / 2 / tall) + 1
                if x0 < 0 or y0 < 0 or x1 > a.shape[1] or y1 > a.shape[0]:
                    continue
                if a[y0:y1, x0:x1].mean() > .5:
                    out.append((c + .5, r + .5, j))
        j += 1
    return np.array(out, float), whole / k


class Line:
    """text: its lamps; size: metres from lamp to lamp; up: where its base line is, in metres from the middle of the sign; colours: at the foot and at the head."""

    def __init__(self, lamps, width, size, up, foot, head, across=0.):
        self.p, self.w, self.size, self.up, self.across = lamps, width, size, up, across
        self.foot, self.head = np.asarray(foot, float), np.asarray(head, float)
        self.tints = {}                                       # letters in a colour of their own: number -> (at the foot, at the head)


class Sign:
    """hits: the bar on which each letter is complete. at: the middle of the sign. towards: which way it faces. frm: "town" or a function (n, rng) -> places."""

    def __init__(self, s, lines, hits, at, towards, frm="town", flight=(.55, .95), fat=.62, seed=5, arc=30., glow=1.05):
        self.s, self.at, self.fat, self.arc, self.glow = s, np.asarray(at, float), fat, arc, glow
        f = unit(np.asarray(towards, float) - self.at)
        self.f, self.r = f, unit(np.cross((0, 1, 0), f))
        self.u = np.cross(f, self.r)
        X, Y, L, R, C, G, first = [], [], [], [], [], [], 0
        self.box, self.lines = [], lines
        for k, q in enumerate(lines):
            x, y, j = q.p.T
            X.append((x - q.w / 2) * q.size + q.across); Y.append(y * q.size + q.up); L.append(j + first); R.append(np.full(len(x), q.size)); G.append(np.full(len(x), k))
            h = np.clip((y - y.min()) / max(np.ptp(y), 1), 0, 1)[:, None]
            c = q.foot * (1 - h) + q.head * h
            for a, (lo, hi) in q.tints.items():
                m = j == a
                g = np.clip((y[m] - y[m].min()) / max(np.ptp(y[m]), 1), 0, 1)[:, None]
                c[m] = np.asarray(lo, float) * (1 - g) + np.asarray(hi, float) * g
            C.append(c)
            for a in range(int(j.max()) + 1):
                m = j == a
                self.box.append((X[-1][m].min(), X[-1][m].max(), Y[-1][m].min(), Y[-1][m].max()))
            first += int(j.max()) + 1
        self.X, self.Y, self.L, self.R, self.C, self.G = (np.concatenate(v) for v in (X, Y, L, R, C, G))
        self.L, self.box = self.L.astype(int), np.array(self.box)
        self.hits = np.asarray(hits, float)
        assert len(self.hits) == first, (len(self.hits), first)
        self.n, self.home = len(self.X), self.place(self.X, self.Y)
        rng = np.random.default_rng(seed)
        self.rnd = rng.random((self.n, 4))
        self.away = self.lamps(rng) if frm == "town" else np.asarray(frm(self.n, rng), float)
        self.go = self.hits[self.L] - (flight[0] + (flight[1] - flight[0]) * self.rnd[:, 0])
        self.wobble = lambda b: None

    def place(self, x, y, z=0.):
        x, y, z = (np.asarray(v, float)[..., None] for v in (x, y, z))
        return self.at + self.r * x + self.u * y + self.f * z

    def lamps(self, rng):
        """The street lamps nearest to the foot of the sign, those on the left for the left of it."""
        q = F.L_("town_lamps")
        foot = self.at * (1, 0, 1)
        d = np.linalg.norm(q[:, [0, 2]] - foot[[0, 2]], axis=1)
        near = q[np.argsort(d)[:420], :3].astype(float)
        pick = near[rng.integers(0, len(near), self.n)] + rng.normal(0, 1.2, (self.n, 3)) * (1, .3, 1)
        a = np.argsort(pick @ self.r)
        b = np.argsort(self.X + rng.normal(0, 25., self.n))
        out = np.empty_like(pick)
        out[b] = pick[a]
        return out

    def where(self, b):
        """Where every lamp is, and how far it has come (0: still at home, 1: in its letter)."""
        span = self.hits[self.L] - self.go
        u = np.clip((b - self.go) / span, 0, 1)
        e = u ** 2.1
        p = self.away + (self.home - self.away) * e[:, None]
        p = p + np.array([0, 1., 0]) * (self.arc * np.sin(PI * e) * (.4 + self.rnd[:, 1]))[:, None]
        w = np.sin(PI * e)[:, None] * 9.
        p = p + w * np.stack([np.sin(self.rnd[:, 2] * TAU + b * 7), np.zeros(self.n), np.cos(self.rnd[:, 3] * TAU + b * 6)], 1)
        return p, u

    def __call__(self, b, i=None, jump=None, wave=1., burst=0., only=None):
        """The lamps at bar b. jump: rows (line or letter list, bar, height) - see `hop`. burst: how far apart it has been blown."""
        s = self.s
        i = min(max(s.frame(b), 0), s.n - 1) if i is None else i
        p, u = self.where(b)
        on = u >= 1
        age = np.maximum(b - self.hits[self.L], 0)
        flash = np.exp(-age / .05) * on
        k = float(s.Kslow[i])
        size = self.R * self.fat * (1 + .10 * k)
        dz = np.zeros(self.n)
        dy, dx, big = np.zeros(self.n), np.zeros(self.n), np.ones(self.n)
        for who, at, high, grow in jump or ():
            t = b - at
            if t < 0 or t > 1.2:
                continue
            m = np.isin(self.G, who) if grow >= 0 else np.isin(self.L, who)
            e = math.exp(-t * 5.5) * abs(math.cos(t * 4 * PI)) if t < 1.2 else 0.
            dy += m * high * e * (t > 0)
            big = big + m * abs(grow) * math.exp(-t * 9)
        mid = np.array([[(q[0] + q[1]) / 2, (q[2] + q[3]) / 2] for q in self.box])[self.L]
        lx, ly = mid[:, 0] + (self.X - mid[:, 0]) * big, mid[:, 1] + (self.Y - mid[:, 1]) * big + dy
        if burst:
            a = self.rnd[:, 0] * TAU
            lx, ly, dz = lx * (1 + .20 * burst) + np.cos(a) * 14 * burst * self.rnd[:, 1], ly * (1 + .20 * burst) + np.sin(a) * 14 * burst * self.rnd[:, 1], dz + burst * 60 * (self.rnd[:, 2] - .25)
        q = np.where(on[:, None], self.place(lx, ly, dz), p)
        # a gradient runs down through the letters, as it did on those machines
        run = .5 + .5 * np.sin(self.Y / 9. - b * TAU * .5 + self.X * .012)
        col = self.C * (.80 + .35 * run * wave)[:, None]
        warm = np.array([1., .72, .36])
        e = u[:, None] ** 3
        col = np.where(on[:, None], col + flash[:, None] * np.array([1.3, 1.35, 1.4]), warm * (1 - e) + self.C * e)
        light = np.where(on, self.glow * (1 + .22 * k + 1.2 * flash), 1.5 + 1.2 * u)
        light = np.where(u <= 0, 0., light)
        rad = np.where(on, size * big * (1 + .35 * flash), -self.R * self.fat * (.45 + .35 * u))
        out = np.concatenate([q, rad[:, None], col, light[:, None]], 1)
        return out[out[:, 7] > 0] if only is None else out[(out[:, 7] > 0) & only]

    def trails(self, b, back=.06):
        """What those on their way draw behind them."""
        p, u = self.where(b)
        o, _ = self.where(b - back)
        m = (u > .02) & (u < 1)
        c = (np.array([1., .66, .28]) * (1 - u[:, None] ** 3) + self.C * u[:, None] ** 3)[m] * 1.5
        n = int(m.sum())
        return np.concatenate([p[m], o[m], c, c * .02, np.full((n, 1), .8), np.full((n, 1), 1.6)], 1)

    def cursor(self, b, col=(.55, 1.2, 1.25), start=None, blink=4., cells=None):
        """The block that waits where the next letter will be; blinks a turn a beat while it has nothing to do."""
        j = int(np.searchsorted(self.hits, b + 1e-6))
        if start is not None and b < start:
            return np.zeros((0, 8))
        last = b - (self.hits[j - 1] if j else -9)
        if last > .26 and (b * blink) % 1 > .55:
            return np.zeros((0, 8))
        line, k = 0, 0
        for a, q in enumerate(self.lines):                     # the line the next letter is in
            c = int(q.p[:, 2].max()) + 1
            line = a
            if j < k + c:
                break
            k += c
        q = self.lines[line]
        if j < len(self.box) and j < k + int(q.p[:, 2].max()) + 1:
            x0 = self.box[j][0] - .5 * q.size
        else:
            x0 = self.box[-1][1] + 1.7 * q.size
        out = [((x0 + (c + .5) * q.size), q.up + (r + .5) * q.size) for r in range(14) for c in range(6)]
        x, y = np.array(out).T
        p = self.place(x, y)
        n = len(p)
        return np.concatenate([p, np.full((n, 1), q.size * self.fat), np.tile(np.asarray(col, float), (n, 1)), np.full((n, 1), 1.)], 1)


def all_of(*a):
    a = [np.asarray(q, np.float32).reshape(-1, 8) for q in a if len(q)]
    return np.concatenate(a) if a else np.zeros((0, 8), np.float32)


def hack_sign(s, hits, seat, **o):
    U = 2.52
    cy, pk, wh, vi = (.10, .78, 1.0), (1.1, .08, .50), (.92, 1.0, 1.1), (.72, .56, 1.08)
    rows = [("Happy", 1.40, 52.5, cy, wh, 1.5, 0.), ("new year", 1.04, 33.6, cy, wh, 1., 0.), ("from", .84, 17.8, vi, wh, 1.8, 0.), ("hack.fo", 1.20, -3.4, pk, (1.15, .72, .95), 1., -4.4)]
    lines = [Line(*typed(t, g), k * U, (y - 33) * U, a, c, x * U) for t, k, y, a, c, g, x in rows]
    lines[3].tints = {4: ((.10, .95, 1.15), (.45, 1.2, 1.25))}
    return Sign(s, lines, hits, (14, 103, 78), seat, **(dict(arc=22., flight=(.60, 1.05)) | o))
