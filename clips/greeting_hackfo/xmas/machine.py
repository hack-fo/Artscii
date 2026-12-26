"""The big old computer, as high as the church tower twice over. It is drawn stroke by stroke, or stands in the town with a living picture on its screen."""
import math

import numpy as np

PI, TAU = math.pi, 2 * math.pi

# metres: the case, the foot, the front of the tube and its back, the glass, the keys. (middle of the foot of each, width, height, depth)
CASE = ((0., 0., 0.), (108., 21., 74.))
FOOT = ((0., 21., -2.), (46., 6., 34.))
TUBE = ((0., 27., 12.), (94., 76., 26.))
BACK = ((0., 32., -20.), (72., 60., 38.))
KEYS = ((0., 0., 66.), (108., 6., 36.))
GLASS = ((0., 66., 25.4), (76., 57.))                       # its middle, width, height


def turn(yaw):
    c, s = math.cos(yaw), math.sin(yaw)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


class Machine:
    """at: the middle of its foot; yaw 0 looks south (z), size 1: 103 m high."""

    def __init__(self, at=(0., 0., 0.), yaw=0., size=1., lean=0., nod=0.):
        c, d, e, f = math.cos(lean), math.sin(lean), math.cos(nod), math.sin(nod)
        self.at, self.k, self.yaw = np.asarray(at, float), size, yaw
        self.R = turn(yaw) @ np.array([[c, -d, 0], [d, c, 0], [0, 0, 1.]]) @ np.array([[1., 0, 0], [0, e, -f], [0, f, e]])

    def but(self, up=0., lean=0., nod=0., size=None):
        """The same computer, just hopping."""
        return Machine(self.at + (0, up, 0), self.yaw, size or self.k, lean, nod)

    def free(self, mid, R, size=None):
        """The same computer in the air: its middle there, turned by R (3 x 3: where its right, its top and its front point)."""
        m = Machine(self.at, self.yaw, size or self.k)
        m.R, m.loose = np.asarray(R, float), True
        m.at = np.asarray(mid, float) - (np.array([0., 50., 12.]) * m.k) @ m.R.T
        return m

    def put(self, p):
        return self.at + (np.asarray(p, float) * self.k) @ self.R.T

    # ------------------------------------------------ sides
    def row(self, o, u, v, kind=0, face=(.1, .1, .1), edge=(0, 0, 0), ew=.5, gain=1., a=0., b=0.):
        return [*self.put(o), *(self.R @ np.asarray(u, float) * self.k), *(self.R @ np.asarray(v, float) * self.k), kind, *face, *edge, ew * self.k, gain, a, b]

    def block(self, box, face, edge, ew, front=None):
        (x, y, z), (w, h, d) = box
        x0, z0, z1 = x - w / 2, z - d / 2, z + d / 2
        r = lambda *q, **k: self.row(*q, face=face, edge=edge, ew=ew, **k)
        out = [r((x0, y, z0), (0, 0, d), (0, h, 0)), r((x0 + w, y, z1), (0, 0, -d), (0, h, 0)), r((x0, y + h, z1), (w, 0, 0), (0, 0, -d)), r((x0 + w, y, z0), (-w, 0, 0), (0, h, 0))]
        if front is None:
            out.append(r((x0, y, z1), (w, 0, 0), (0, h, 0)))
        return out

    def quads(self, face=(.0, .020, .016), edge=(.06, 1.05, .78), ew=.9, gain=1.15, glass=(.0, .02, .016), rim=None, keys=None, led=1., parts=5, bulge=.10, dim=.35):
        """All of its sides. gain: how bright the picture on the screen is. keys: colour of the pressed ones. parts: how many of case, tube, glass, keys there are already."""
        out = []
        dark = tuple(np.asarray(face) * .6)
        if parts >= 1:
            out += self.block(CASE, face, edge, ew, front=1)
            (x, y, z), (w, h, d) = CASE
            out.append(self.row((-w / 2, y, z + d / 2), (w * .46, 0, 0), (0, h, 0), 4, face, edge, ew, a=7))
            for j in range(2):
                out.append(self.row((-w / 2 + w * .46, y + h / 2 * j, z + d / 2), (w * .54, 0, 0), (0, h / 2, 0), 3, face, edge, ew, led if j else led * .0))
            if getattr(self, "loose", False):                  # in the air one sees it from below too
                out.append(self.row((x - w / 2, y, z - d / 2), (w, 0, 0), (0, 0, d), 0, dark, edge, ew))
        if parts >= 2:
            out += self.block(FOOT, dark, edge, ew) + self.block(BACK, dark, edge, ew) + self.block(TUBE, face, edge, ew)
        if parts >= 3:
            (x, y, z), (w, h) = GLASS
            out.append(self.row((x - w / 2, y - h / 2, z), (w, 0, 0), (0, h, 0), 1, glass, rim if rim is not None else edge, ew * 1.3, gain, bulge, dim))
        if parts >= 4:
            (x, y, z), (w, h, d) = KEYS
            out += self.block(KEYS, face, edge, ew)[:2] + [self.row((x - w / 2, y, z + d / 2), (w, 0, 0), (0, h * .55, 0), 0, face, edge, ew)]
            out.append(self.row((x - w / 2, y + h * .55, z + d / 2), (w, 0, 0), (0, h * .9, -d), 2, face, keys if keys is not None else edge, ew * .7, 1.2, 15, 5))
        return np.array(out, np.float32)

    # ------------------------------------------------ the same as strokes, for when it is being drawn
    def box_lines(self, box):
        (x, y, z), (w, h, d) = box
        a, b, c, e = x - w / 2, x + w / 2, z + d / 2, z - d / 2
        f = [(a, y, c), (b, y, c), (b, y + h, c), (a, y + h, c), (a, y, c)]
        g = [(a, y, e), (b, y, e), (b, y + h, e), (a, y + h, e), (a, y, e)]
        return [f] + [[(a, y + h, c), (a, y + h, e), (b, y + h, e), (b, y + h, c)]] + [[(a, y, c), (a, y, e), (a, y + h, e)], [(b, y, c), (b, y, e), (b, y + h, e)]]

    def strokes(self):
        """Its parts in the order in which they are drawn, each a list of polylines."""
        (x, y, z), (w, h) = GLASS
        r = 7.
        ring = []
        for cx, cy, a0 in ((x + w / 2 - r, y + h / 2 - r, 0.), (x - w / 2 + r, y + h / 2 - r, PI / 2), (x - w / 2 + r, y - h / 2 + r, PI), (x + w / 2 - r, y - h / 2 + r, 1.5 * PI)):
            ring += [(cx + r * math.cos(a0 + t), cy + r * math.sin(a0 + t), z) for t in np.linspace(0, PI / 2, 7)]
        ring.append(ring[0])
        glass = [ring]
        tube = self.box_lines(TUBE)[:2] + [self.box_lines(TUBE)[2], self.box_lines(TUBE)[3]]
        case = self.box_lines(CASE) + [[(-54 + 108 * .46, 0, 37), (-54 + 108 * .46, 21, 37)], [(-54 + 108 * .46, 10.5, 37), (54, 10.5, 37)], [(5, 17, 37), (48, 17, 37)], [(5, 6.5, 37), (48, 6.5, 37)]]
        (x, y, z), (w, h, d) = KEYS
        lift = lambda v: y + h * .55 + h * .9 * v
        key = [[(x - w / 2, lift(0), z + d / 2), (x + w / 2, lift(0), z + d / 2), (x + w / 2, lift(1), z - d / 2), (x - w / 2, lift(1), z - d / 2), (x - w / 2, lift(0), z + d / 2)]]
        rows = [[(x - w / 2, lift(j / 5), z + d / 2 - d * j / 5), (x + w / 2, lift(j / 5), z + d / 2 - d * j / 5)] for j in range(1, 5)]
        cols = [[(x - w / 2 + w * j / 15, lift(0), z + d / 2), (x - w / 2 + w * j / 15, lift(1), z - d / 2)] for j in range(1, 15)]
        return [glass, tube, case, key + rows, cols]

    def drawing(self, done, col=(.06, 1.05, .78), fat=.8, glow=2.2, hot=(.75, 1.5, 1.3), dim=1.):
        """Rows of strokes; done: for every part how much of it is there (0..1), the end of the stroke is bright."""
        out = []
        c, h = np.asarray(col, float) * dim, np.asarray(hot, float)
        for part, u in zip(self.strokes(), done):
            if u <= 0:
                continue
            for line in part:
                p = np.array([self.put(q) for q in line])
                l = np.linalg.norm(np.diff(p, axis=0), axis=1)
                e = np.concatenate([[0], np.cumsum(l)])
                end = e[-1] * min(u, 1)
                for a, b, s0, s1 in zip(p[:-1], p[1:], e[:-1], e[1:]):
                    if s0 >= end or s1 - s0 < 1e-6:
                        continue
                    q = a + (b - a) * min(1, (end - s0) / (s1 - s0))
                    tip = u < 1 and s1 >= end
                    out.append([*a, *q, *c, *(h if tip else c), fat * self.k, glow])
        return np.array(out, np.float32).reshape(-1, 14)

    def only_glass(self, **k):
        q = self.quads(**k)
        return q[q[:, 9] == 1]

    def glass(self):
        """Middle of the screen, the way it looks, width and height."""
        (x, y, z), (w, h) = GLASS
        return self.put((x, y, z)), self.R @ np.array([0., 0., 1.]), w * self.k, h * self.k
