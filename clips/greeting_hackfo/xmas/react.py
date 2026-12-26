"""Things that do what the music does: a sheet of the town that rolls up, a ball that is a hammer, a screen that shows the voice, screens inside screens."""
import math

import numpy as np

from . import drone as D
from .demo import screen
from .drone import F, View, lin, night, smooth, unit
from .ears import ears

PI, TAU = math.pi, 2 * math.pi
E_ = lambda u, p=3.: 1 - (1 - min(1., max(0., u))) ** p


def at(b, *steps):
    return [b + v / 16 for v in steps]


def count(b, hits, dur=.10, p=3.):
    """How many of the hits (bars) there have been; the latest is still arriving, fast at first."""
    return sum(E_((b - h) / dur, p) for h in hits if b >= h)


def since(b, hits):
    """Number of the latest hit (-1: none yet), bars since then, bars to the next."""
    j = int(np.searchsorted(hits, b + 1e-6)) - 1
    return j, (b - hits[j] if j >= 0 else 9.), (hits[j + 1] - b if j + 1 < len(hits) else 9.)


def ring(b, hits, high=12., speed=620., wide=34., fall=5., at_=(0., 0.)):
    """The ground jumps in a ring that runs outwards from a place, new on every hit: the tail of a `bend`."""
    j, t, _ = since(b, hits)
    if j < 0:
        return (0, at_[0], at_[1], 0, -1, 0, 1e9, 4.2, 0, 0, 40, 0, .02, 0)
    return (0, at_[0], at_[1], 0, -1, 0, 1e9, 4.2, high * math.exp(-t * fall), speed * t, wide, 0, .02, 0)


def sheet(at=(0., 0.), way=(1., 0.), A=440., Lw=220., roll=0., ring=0., inside=False, y=0., flat=1., shade=0., hs=1., tw=0., jump=None, wob=(0, .02, 0)):
    """A piece cut out of the town, 2 A long and 2 Lw wide. roll: 0 flat, 1 a closed pipe; ring: 0 straight, 1 its ends meet: a doughnut. inside: the houses stand on the inside.
    y: height of its middle. jump: (height, radius, width, place x, place z) of a ring that runs through it."""
    w = np.asarray(way, float) / np.linalg.norm(way)
    sg = 1. if inside else -1.
    q1 = sg * roll * PI / Lw if roll > 1e-4 else 0.
    R1 = 1 / q1 if q1 else 0.
    c = R1 * (1 - math.sin(PI * roll) / (PI * roll)) if q1 else 0.
    q2 = R2 = 0.
    if ring > 1e-4:
        R = A / (PI * ring)
        q2, R2 = -PI * ring / A, R1 - R
        c = c + (R2 - c) * (1 - math.sin(PI * ring) / (PI * ring))
    j = jump or (0, 0, 40, 0, 0)
    return [2, at[0], at[1], w[0], w[1], 0, 1e9, 4.2, j[0], j[1], j[2], *wob, R1, q1, R2, q2, A, Lw, flat, shade, y - c, j[3], j[4], 1. if jump else 0., hs, tw]


# ---------------------------------------------------------------- what is on the glass
def voice(s, b, i, w=320, h=240, open_=1., col=(.10, 1.15, .80), power=1., thick=2.2, ground=(.0, .035, .026), what="voice", least=.0):
    """The voice as the green line of an oscilloscope: dead straight while nobody sings."""
    e = ears(s)
    v = max(least, float(getattr(e, what)[i])) ** .8 * power
    tone = e.tone("voice", b) or 60.
    x = np.linspace(-1, 1, w)
    f = 1.3 + (tone - 48) / 16.
    t = float(s.t[i])
    y = np.sin(TAU * (f * x + 5.1 * t)) * .62 + .34 * np.sin(TAU * (f * 2.13 * x - 7.7 * t)) + .22 * np.sin(TAU * (f * 4.7 * x + 3.1 * t))
    y = h * .5 - y * v * h * .42 * np.sqrt(np.maximum(0, 1 - x ** 4))
    slope = np.sqrt(1 + np.gradient(y) ** 2)
    d = np.abs(np.arange(h)[:, None] - y[None]) / slope[None]
    k = np.exp(-(d / thick) ** 2) * 1.9 + np.exp(-d / (thick * 3.2)) * (.10 + .16 * v)
    a = np.asarray(ground)[None, None] + k[..., None] * np.asarray(col)[None, None] + (np.exp(-(d / (thick * .55)) ** 2) * .8)[..., None]
    if open_ < 1:
        a = a * (np.abs(np.linspace(-1, 1, h)) <= open_)[:, None, None]
    return a.astype(np.float32)


WIDE = {}


def canvas(k=1, tall=1.06):
    """A sheet for the picture on a screen: 4 to 3, as fine as the film itself when it fills the frame. k: so many times coarser."""
    if (k, tall) not in WIDE:
        t = F.Type(12, 20)
        t.h = int(round(D.PAGE.h * tall / k))
        t.w = int(round(t.h * 4 / 3))
        WIDE[k, tall] = t
    return WIDE[k, tall]


def wide(e, tall=1.06):
    """The same lens, for that sheet."""
    q = D.Eye(e.p, R=e.R, fov=e.fov, k=0.)
    t = canvas(1, tall)
    q.fov = math.degrees(math.atan(math.tan(math.radians(e.fov)) * t.w / D.PAGE.w))
    return q


class Deep:
    """Screens inside screens. m: the computer; pose(level) -> (distance, side, height, roll) of the lens when it arrives on a level; view(eye, quads, b, i) -> View."""

    def __init__(self, m, pose, view, fov=24., rows=None, tall=1.06):
        self.m, self.pose, self.view, self.fov, self.tall, self.rows = m, pose, view, fov, tall, rows

    def eye(self, level, u):
        """u: 0 just arrived, 1 at the glass, whose picture then is exactly what the lens sees next."""
        c, n, w, h = self.m.glass()
        near = h / self.tall / 2 / (math.tan(math.radians(self.fov)) * D.PAGE.h / D.PAGE.w)
        d, side, up, roll = self.pose(level)
        g = smooth(u) if u < 1 else 1.
        r = np.cross((0, 1, 0), n)
        p = c + n * (d * (near / d) ** u) + (r * side + np.array([0, up, 0])) * d * (1 - g) ** 1.5 * (near / d) ** (u * .6)
        return D.Eye(p, R=F.basis(c - p, roll * (1 - g)), fov=self.fov, k=0.)

    def __call__(self, x, b, i, depth=3, last=None):
        level, u = int(math.floor(x)), x - math.floor(x)
        tex = last
        for k in range(depth, 0, -1):
            e = wide(self.eye(level + k, 0.), self.tall)
            tex = screen(self.view(e, (self.rows(b, i, level + k), tex, .3, 0.), b, i, level + k), 1., canvas(2 ** (k - 1), self.tall))
        return self.view(self.eye(level, u), (self.rows(b, i, level), tex, .3, 0.), b, i, level)


# ---------------------------------------------------------------- the ball as a hammer
def pound(b, hits, high=30., most=.25):
    """Height above the ground between hits (bars): it touches down exactly on each of them, whatever their distance."""
    j, t, n = since(b, hits)
    if j < 0:
        return high * min(1., (n / most)) ** 2 if n < most else high
    gap = min(t + n, most * 1.6)
    u = min(1., t / gap)
    return high * min(1., gap / most) ** 1.5 * 4 * u * (1 - u) if t + n <= most * 1.6 else high * (E_(t / .2, 2.) if n > .12 else (n / .12) ** .5)
