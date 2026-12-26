"""Everything a choreography is made of, under one roof: "from .scenes import *".

    score      the clock of the film: bars, drums, camera keys (fly), Span (settings from one bar to another), shocks, stutters, strobes
    comedy     dancers and faces          light       aurora, lighthouse, words as constellations
    M          midnight: fireworks, the harbour, the ball, toasts, crowds       Z     showtime: batteries of fireworks, drones, tiles
    party      the drop, the crowd, the mirror ball                             G     gags: faces, glasses, small pictures

Bars count from the start of the recording; the first beat of a song is at 0.00."""
import numpy as np                                                    # noqa: F401

from .kernels import OY                                               # noqa: F401
from .score import *          # noqa: F401,F403
from .score import PI, TAU, Score, Span                               # noqa: F401
from .comedy import *         # noqa: F401,F403
from .light import aurora, constellation, lighthouse                  # noqa: F401
from . import midnight as M, party, showtime as Z                     # noqa: F401


def at(b, *steps):
    """Bar positions of sixteenth steps inside bar b."""
    return [b + s / 16 for s in steps]


def k(bar, yaw, pitch=.10, dist=3.5, ty=1.12, roll=0., ease="", fov=1., cx=0., cy=0.):
    return bar, ease, dict(yaw=yaw, pitch=pitch, dist=dist, ty=ty, roll=roll, fov=fov, cx=cx, cy=cy)


def thrown(bar, yaw, d0=1.1, d1=4.0, p0=-.10, p1=.12, roll=.22, turn=.5, length=1.):
    """Two keys: the camera is hit by the blast on `bar` and thrown back."""
    return [k(bar, yaw, p0, d0, 1.15, roll, "cut", 1.32), k(bar + length, yaw + turn, p1, d1, 1.18, 0., "out", 1.)]


def climb(bar, bars, yaw, turns=.85, d0=1.90, d1=1.30):
    """Keys for a spiral up the tree, close enough to touch it."""
    return [k(bar + bars * u, yaw + TAU * turns * u, -.10 + .30 * u, lerp(d0, d1, u ** .8), lerp(.40, 2.15, u), .10 * np.sin(PI * u))
            for u in (0, .33, .67, 1)]



# ==================================================================== for the song "bareup"
# Every other bar of its drop ends in complete silence, the bars in between in a wall of sound.
QUIET = {64: (13.25, 16), 70: (13.25, 16), 72: (14.5, 16), 73: (13.75, 16), 76: (14.25, 16), 77: (14.25, 16), 80: (13.25, 16), 83: (2.5, 4)}


def hush(s, bar, how, **o):
    """What becomes of the picture where there is no sound at all."""
    return halt(s, bar, *QUIET[bar], how, **o)


def curtain_call(s, place, way=0, seed=0):
    """96: the last one of the year, a second one on the chord, and a third."""
    party.drop(s, 96, s.b1, way, place, last=True); shock(s, 96, 1.2, 14., 4.)
    Z.battery(s, 96, 11, seed=seed); Z.battery(s, 96.75, 13, wide=2.6, power=14., seed=seed + 1); Z.battery(s, 97, 13, wide=2.6, power=13., lean=.5, seed=seed + 2)
    M.barrage(s, 96.75, 7, .9, .05, size=2.8, seed=seed + 5, z=-4.5); M.cannons(s, 96.75); M.barrage(s, 97, 7, 1., .05, size=2.6, seed=seed + 8, z=-5.)


def bouquet(s, bar, rows, z=-7., power=1.1):
    """A handful of shells at once, every one in its own place: rows of x, y, kind, colour, second colour, size."""
    for x, y, kind, c, c2, size in rows:
        M.shell(s, bar, x, y, z, kind, c, c2, size, None, power)
    return s


def cheers(s, bar, hit, place):
    """The last picture: two glasses, meeting on the very last hit, and everything that is left goes up behind them."""
    M.toast(s, bar, s.b1, [hit], spark=1.3)
    if place == "water":
        M.harbour(s, bar, s.b1)
    else:
        M.overfly(s, bar, s.b1, .5)
    fly(s, [k(bar, .30, -.10, 3.5, 1.45, .08, "cut"), k(hit, .02, -.02, 2.9, 1.55, .0, "in"), k(s.b1, -.22, .04, 3.3, 1.45, -.05, "out")])
    Z.battery(s, bar, 9, wide=2.6, z=-3.2, power=13., drops=900, seed=3); Z.battery(s, hit, 11, wide=3., z=-3.4, power=14., drops=900, lean=.5, seed=4)
    bouquet(s, bar, [(-1.9, 5.3, "ring", 1, 3, 2.6), (2., 5.7, "peony", 2, 3, 2.7)]); bouquet(s, hit, [(0., 6.4, "peony", 0, 3, 3.6), (-2.5, 4.4, "crackle", 3, 1, 2.6), (2.6, 4.5, "ring", 1, 0, 2.8)], power=1.2)
    return shock(s, hit, .9, 14., 3.)


def twins(s, b0, b1, look=.70, dist=(3.2, 4.4), yaw=(-.3, .8), turn=(.40, 1.30), speed=6.5):
    """Two rockets side by side, swirling round one another: the town is folded in two, and the fold turns."""
    q = M.climb_out(s, b0, b1, speed=speed, look=look, dist=dist, yaw=yaw)
    e, d = spring(q.b / .8 * .9, 5.5, 4.5), lerp(*turn, ease(q.u))
    return q.set(FOLDV=lerp(-2.4, -.5, e), FOLDR=PI / 2 + d, CX=-.25 * e * np.cos(d), CY=-.25 * 9 / 16 * e * np.sin(d))
