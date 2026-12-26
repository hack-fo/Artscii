"""The clips with the drone: the real Torshavn, the islands, and what computers did for show when they had sixteen colours."""
import math

import numpy as np

from .air import air, fall, salvo
from .drone import Eye
from .score import Span, ease, ease_out, lasers, shed

PI, TAU = math.pi, 2 * math.pi


def at(b, *steps):
    return [b + v / 16 for v in steps]


def switched_on(s, b0, b1):
    """A tube warms up: a line, then the picture."""
    q = Span(s, b0, b1)
    u = q.u
    x, y = np.clip(u / .45, 0, 1), np.clip((u - .30) / .70, 0, 1)
    return q.set(SQX=np.maximum(ease_out(x, 3), .004), SQY=np.maximum(ease(y) ** 1.5, .006), CHROMA=6 * (1 - y), EXPO=1 + 1.4 * (1 - y) ** 2)


def bang(s, bar, power=1.):
    """What a drop does to the picture."""
    q = Span(s, bar, min(bar + .5, s.b1))
    q.top(CHROMA=7 * power * np.exp(-q.sec / .20))
    q.mul(EXPO=1 + 1.1 * power * np.exp(-q.sec / .09))       # more of its own light, not white over everything
    return q


def switched_off(s, b0, b1):
    """The same tube, going out: the picture falls into a line, the line into a dot, and it is dark."""
    q = Span(s, b0, b1)
    u = q.u
    y, x = np.clip(u / .34, 0, 1), np.clip((u - .30) / .40, 0, 1)
    return q.set(SQX=np.maximum(1 - ease(x) * .996, .004), SQY=np.maximum((1 - ease_out(y, 2)) ** 1.5, .006), CHROMA=6 * y, EXPO=np.where(u < .72, 1 + 1.6 * y, 0.))


def nudge(s, hits, zoom=.06, chroma=3.):
    """Every one of these hits (bars) knocks the picture."""
    for b in hits:
        q = Span(s, b, min(b + .24, s.b1))
        q.top(CHROMA=chroma * np.exp(-q.sec / .10))
    return s


def closer(s, hits, amount=.10, fall=.10):
    """A factor for the lens: it jumps closer on each of the hits (bars) and lets go again."""
    h = np.asarray(hits, float)

    def f(b):
        a = h[h <= b + 1e-6]
        return 1 - amount * math.exp(-(b - a[-1]) * 4 * s.spb / fall) if len(a) else 1.
    return f


def pumped(eye, f):
    def go(b):
        e = eye(b)
        e.fov = e.fov * f(b)
        return e
    return go


# ==================================================================== Fuck My Computer: a greeting from hack.fo


def crashed(s, b0, b1, blink=4., col=(.55, 1.2, 1.25), size=(.30, .50), **k):
    """Every letter falls off the picture, and on the empty screen the cursor waits."""
    q = shed(s, b0, b1, home=.0001, tall=300.)
    s.rings.pop(); s.ripples.pop()                           # nothing gets up again
    q.set(BGI=0, LBR=0)
    i0 = q.i0

    def fn(i, C):
        b = float(q.b[i - i0])
        on = b > .75 and (b * blink / 4 * 2) % 1 < .55
        o = dict(copies=[])
        if on:
            x = np.linspace(-.5, .5, 9) * size[0]
            o["strokes"] = np.array([(v, 1.40 - size[1] / 2, 0., v, 1.40 + size[1] / 2, 0.) for v in x]), np.tile(np.array(col, float), (9, 1)), np.full(9, size[0] / 9)
        return o
    q.extra(fn)
    q.set(YAW=0, PITCH=0, DIST=3.5, TY=1.2, ROLL=0, CX=0, CY=0, FOV=1.)
    return q


def globe(at_, r, turn=0., done=1., col=(.06, .95, .72), fat=.32, glow=1.5, ways=12, rings=7, fine=28):
    """The ball as a computer draws it before it has colours: meridians and parallels, as many of them as are `done` (0 to 1)."""
    if done <= 0:
        return np.zeros((0, 14))
    a = np.linspace(0, TAU, fine * 2 + 1)
    out = []
    for j in range(ways):
        w = TAU * (j / ways / 2 + turn)
        q = np.stack([np.sin(a) * math.cos(w), np.cos(a), np.sin(a) * math.sin(w)], 1)
        out.append((q[:-1], q[1:]))
    for j in range(rings):
        v = PI * (j + 1) / (rings + 1)
        q = np.stack([math.sin(v) * np.cos(a), np.full(len(a), math.cos(v)), math.sin(v) * np.sin(a)], 1)
        out.append((q[:-1], q[1:]))
    p, q = (np.concatenate(v) * r + np.asarray(at_, float) for v in zip(*out))
    n = len(p)
    keep = np.arange(n) < done * n
    c = np.tile(np.asarray(col, float), (n, 1))
    rows = np.concatenate([p, q, c, c, np.full((n, 1), fat), np.full((n, 1), glow)], 1)[keep]
    rope = np.array([[at_[0], at_[1] + r, at_[2], at_[0], at_[1] + r * 6, at_[2], *col, *col, fat, glow]])
    return np.concatenate([rows, rope])


def quay(s, b0, b1, seed=9, kind="fan", power=3.2, every=.5, way=1, r=25., at_=(2., 44., 70.), **k):
    """The whole town is out on the quay, and the ball hangs over the harbour."""
    o = dict(mood="disco", ball=dict(at=at_, r=r), dots=9, bangs=salvo(s, b0, b1, every, where=(0, 270, -200), spread=(190, 30, 60), size=110, power=power, seed=seed), CROWD=1., ARMS=.85, JUMP=1.) | k
    hits = [v / 4 for v in s.kicks if b0 <= v / 4 < b1]
    c = np.asarray(at_)
    air(s, b0, b1, pumped(lambda b: Eye((-44 * way + 3 * way * (b - b0), 7., 122.), to=(c[0], c[1] - 6, c[2]), fov=46), closer(s, hits, .06)), **o)
    if kind:
        lasers(s, b0, b1, kind)
    return s
