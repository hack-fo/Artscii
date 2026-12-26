"""Places of Torshavn that a word can stand in front of: the lighthouse on Skansin, the cathedral, the red houses of Tinganes. The words stand low in the picture, the place above them.

    way(b0, b1, (bar, place, where it looks, fov, cy), ...)   the lens on a smooth way"""
import math

import numpy as np

from .air import CHURCH, orbit
from .drone import Eye, Spline, lin, smooth
from .score import ease_out, lerp
from .wire import CY, PK, TAU, WIRES, beats, closer, dying, fly, pumped, ring, since, stretched

SKANSIN, LAMP = np.array((387., 14., 76.)), np.array((387., 26.2, 76.))
NIGHT = dict(LAMP=2.6, WIN=5., FLOOD=.9)


def seat(p, to, fov, cy=.36, k=0., roll=0.):
    e = Eye(tuple(p), to=tuple(to), fov=fov, k=k, roll=roll)
    e.cy = cy
    return e


def sweep(b, turn=1., long=230., col=WIRES, power=1., n=9, open_=.075):
    """The light of the lighthouse: two beams, round once a bar."""
    out = []
    for side in (0., .5):
        for j in range(n):
            w = (j - (n - 1) / 2) / ((n - 1) / 2)
            a = TAU * (b * turn + side) + w * open_
            d = np.array((math.cos(a), -.02 + .03 * abs(w), math.sin(a)))
            g = power * (1 - .75 * abs(w))
            out.append([*(LAMP + d * 1.5), *(LAMP + d * long), *(np.asarray(col) * 1.0), *(np.asarray(col) * .02), .55 + 1.1 * (1 - abs(w)), 1.6 * g])
    return np.array(out)


def lighthouse(s, b0, b1, t0, wire=True, a=(50.5, 74.), far=300., near=(66., 54.), fov=(12., 12.5), **k):
    """Low over the sea, and there it stands. t0: the bar at which we have arrived."""
    H = beats(b0, b1)
    f = closer(s, H, .05, .08)

    def eye(b):
        u = b - t0
        r = lerp(far, near[0], ease_out(np.float64(min(1., max(0., u + 1))), 3)) if u < 0 else lerp(near[0], near[1], min(1., u))
        w = math.radians(lerp(a[0] - 9., a[0], smooth(min(1., max(0., u + 1)))) if u < 0 else lerp(a[0], a[1], min(1., u)))
        p = SKANSIN + (r * math.cos(w), 3. + 18. * max(0., -u) ** 1.5, r * math.sin(w))
        return seat(p, SKANSIN + (0, 1.6 + 5. * max(0., -u), 0), lerp(fov[0] + 14. * max(0., -u) ** 2, fov[1], max(0., u)), roll=.16 * max(0., -u) * math.sin(3 * u))
    return fly(s, b0, b1, pumped(eye, f), wire=wire, mood="town", look=lambda b, i: NIGHT, lines=lambda b, i: sweep(b, col=(1., .74, .30), power=1.2), wlines=lambda b, i: sweep(b, power=1.1 + .8 * dying(b, H, 9.)),
               wlook=lambda b, i: dict(WTH=2.4, WFAR=.45, WX=SKANSIN[0], WZ=SKANSIN[2], WBAND=30. + 420. * smooth(min(1., max(0., t0 - b))), WIN=5. + 4. * dying(b, H, 8.)), **k)


def cathedral(s, b0, b1, a=(3.62, 4.00), r=(66., 54.), y=(13., 16.), fov=(17.5, 17.), aim=4.5, wire=True, cy=.37, **k):
    """The white church, with its clock."""
    H = beats(b0, b1)
    e = orbit(b0, b1, CHURCH, r, y, a[0] / TAU, a[1] / TAU, fov=fov, aim=aim, k=0., cy=cy)
    return fly(s, b0, b1, pumped(e, closer(s, H, .06, .08)), wire=wire, mood="town", look=lambda b, i: NIGHT,
               wlook=lambda b, i: dict(WTH=2.5, WFAR=.45, WX=CHURCH[0], WZ=CHURCH[2], WBAND=30. + 60. * ease_out(np.float64(lin(b, b0, b0 + .3)), 2), WIN=4. + 5. * dying(b, H, 8.)), **k)


def tinganes(s, b0, b1, eye, hits, wire=True, col=(PK, CY), high=2.4, fall=7., rings=True, **k):
    """The red houses on the point; they jump to the music."""
    n = [0]
    hue = lambda b: np.asarray(col[max(0, since(b, hits)[1]) % len(col)], float)
    return fly(s, b0, b1, pumped(eye, closer(s, hits, .05, .08)), wire=wire, mood="town", spec=lambda b, i: stretched(b, hits, high, fall, rest=.35),
               look=lambda b, i: NIGHT | dict(EQ=1., WIN=5. + 6. * dying(b, hits, 9.)) | (ring(b, hits, (60., 0., 40.), hue(b) * .8, .95, 260., 5., 3.6) if rings else {}),
               wlook=lambda b, i: dict(EQ=1., WTH=2.3, WFAR=.5, WX=60., WZ=30., WBAND=260., WIN=3. + 5. * dying(b, hits, 8.)), **k)


def way(b0, b1, *keys):
    """The lens on a smooth way: keys are (bar, place, where it looks, fov, cy)."""
    t = np.array([k[0] for k in keys], float)
    f = [Spline(t, np.array([np.atleast_1d(k[j]).astype(float) for k in keys])[:, c]) for j, m in ((1, 3), (2, 3), (3, 1), (4, 1)) for c in range(m)]

    def eye(b):
        v = [float(q(b)[0]) for q in f]
        return seat(v[0:3], v[3:6], v[6], cy=v[7])
    return eye
