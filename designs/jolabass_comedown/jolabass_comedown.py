"""The film under the JÓLABASS words on "If you come down": here the lens never stands still, and between the words it rides through the groove of the record. The words themselves: engine/xmas/say.py."""
import os
import math

import numpy as np

from .air import CHURCH, orbit
from .drone import lin, smooth
from .score import ease_out, lerp
from .wire import TAU, beats, bang, closer, dying, fly, pumped, raining
from .places import SKANSIN, seat, sweep, tinganes, way
from . import record_ride


# ---------------------------------------------------------------- the same evening on "If you come down": here the lens never stands still
def rush(s, b0, b1, hits):
    """In from the sea at speed, round the red house on the point, over the turf roofs and up to the church, and the whole town opens behind it."""
    d = b1 - b0
    e = way(b0, b1, (b0 - .3, (214., 5.5, 196.), (74., 12., 62.), 23., .37), (b0, (186., 5., 168.), (74., 12.5, 62.), 23., .37), (b0 + .35 * d, (136., 7., 104.), (66., 13., 50.), 25., .38), (b0 + .62 * d, (128., 17., 60.), (36., 13., 6.), 24., .38), (b0 + .85 * d, (112., 38., 30.), (-20., 16., -50.), 22., .39), (b1, (96., 52., 14.), (-60., 18., -96.), 20., .40), (b1 + .3, (84., 60., 4.), (-76., 20., -112.), 19., .40))
    clap = [v for v in hits if abs(v % .5 - .25) < .01]
    tinganes(s, b0, b1, e, hits, wire=lambda b: any(c <= b < c + .115 for c in clap[:1] + clap[2:3]), high=2.2, fall=6.)
    bang(s, b0)


def fly_in(s, b0, b1, hits, side=0, t0=None, long=.235, **k):
    """The lighthouse, coming at us. t0: the bar of the first hit, if the scene begins before it (the way in is the same one, further out)."""
    a = ((128., 146.), (32., 52.))[side]
    t0, H = b0 if t0 is None else t0, beats(b0, b1, .125)
    f = closer(s, hits, .06, .08)

    def eye(b):
        u = min(1.2, (b - t0) / long)
        if u >= 0:
            r, w, y, c = lerp(104., 58., ease_out(np.float64(min(1., u)), 2)), lerp(*a, u), 9. * (1 - u) ** 2, 1 - min(1., u)
            wide = 0.
        else:                                                  # the same way, carried on outwards
            v = t0 - b
            r, w, y, c = 104. + 92. / long * v * math.exp(-1.1 * v), a[0] - (a[1] - a[0]) / long * v * math.exp(-2. * v), 9. + 18. / long * v * math.exp(-2.6 * v), 1 + v / long * math.exp(-3. * v)
            wide = 13. * v * v
        w = math.radians(w)
        return seat(SKANSIN + (r * math.cos(w), 2.5 + y, r * math.sin(w)), SKANSIN + (0, 1.6 + 3. * min(1., wide / 13.), 0), 12.5 + wide, roll=(.20 - .40 * side) * c)
    hit = lambda b, fall: dying(b, hits, fall) if b >= hits[0] - 1e-6 else 0.
    return fly(s, b0, b1, pumped(eye, f), wire=True, mood="town", wlines=lambda b, i: sweep(b, 2., power=1.2 + 1.2 * hit(b, 9.)),
               wlook=lambda b, i: dict(WTH=2.4, WFAR=.45, WX=SKANSIN[0], WZ=SKANSIN[2], WBAND=60. + 160. * hit(b, 5.) + 420. * smooth(min(1., max(0., t0 - b) * 1.6)), WIN=5. + 5. * hit(b, 8.)), **k)


def circled(s, b0, b1, hits, a=(4.02, 4.60), r=(74., 52.), y=(11., 17.), **k):
    """Round the church, fast."""
    e = orbit(b0, b1, CHURCH, r, y, a[0] / TAU, a[1] / TAU, fov=(18., 17.5), aim=4.5, k=0., cy=.37)
    return fly(s, b0, b1, pumped(e, closer(s, hits, .06, .08)), wire=True, mood="town", wlook=lambda b, i: dict(WTH=2.5, WFAR=.45, WX=CHURCH[0], WZ=CHURCH[2], WBAND=40. + 60. * dying(b, hits, 5.), WIN=4. + 5. * dying(b, hits, 8.)), **k)


def along(s, b0, b1, hits, back=False):
    """Low over the harbour, along the red houses."""
    k = [(b0, (142., 4.6, 14.), (62., 12.5, 28.), 20., .37), ((b0 + b1) / 2, (128., 4.8, 38.), (60., 13., 34.), 20., .37), (b1, (124., 6., 62.), (58., 13., 40.), 20., .37)]
    if back:
        k = [(b0, (150., 7., 124.), (66., 13., 56.), 18., .37), ((b0 + b1) / 2, (140., 5.6, 92.), (62., 13., 46.), 19., .37), (b1, (128., 5., 60.), (60., 13., 38.), 20., .37)]
    tinganes(s, b0, b1, way(b0, b1, *k), hits, high=2.4)


def town(s, b0, b1, hits, cy=.20):
    """Over the sea along the point, and never still: the whole postcard goes by."""
    d = b1 - b0
    e = way(b0, b1, (b0 - .5, (118., 9., 150.), (64., 12., 56.), 20., cy), (b0, (134., 10., 138.), (64., 12., 54.), 20., cy), (b0 + .30 * d, (150., 13., 100.), (56., 11., 38.), 19., cy), (b0 + .62 * d, (176., 30., 128.), (44., 9., 22.), 17.5, cy), (b1, (196., 48., 196.), (32., 8., 8.), 16.5, cy), (b1 + .5, (200., 52., 210.), (30., 8., 4.), 16.5, cy))
    tinganes(s, b0, b1, e, hits, wire=False, high=1.8, fall=6.)


def film2(s, kind, ride):
    """ride(s, b0, b1): the trip that runs between the words."""
    a = s.b0 - .01
    K = beats(31, 65)
    fly_in(s, a, 31.235, [31., 31.125])
    circled(s, 31.235, 31.485, [31.25, 31.375, 31.4375])
    along(s, 31.485, 32, [31.5, 31.75])
    rush(s, 32, 34, beats(32, 34))
    if kind == "loop":
        ride(s, 34, 40)
        town(s, 40, 46, beats(40, 46))
        rainy = raining(s, gain=lambda b: .75 * smooth(lin(b, 46., 46.2)) * (1 - smooth(lin(b, 46.5, 46.95))), dens=.5, speed=15.)
        fly_in(s, 46, s.b1, [47., 47.125], t0=47., wover=rainy)
        return
    ride(s, 34, 47)
    circled(s, 47., 47.25, [47.], a=(5.6, 5.1), r=(60., 70.))
    along(s, 47.25, 47.735, [47.25], back=True)
    fly_in(s, 47.735, 48, [47.75, 47.8125, 47.906, 47.969], side=1)
    rush(s, 48, 50, beats(48, 50))
    m = 59 if kind == "b" else 62
    ride(s, 50, m)
    town(s, m, s.b1, [v for v in K if m <= v <= 64], cy=.20 if kind == "b" else .38)
    bang(s, 64., .8)


def _ride():
    return getattr(record_ride, "ride", None) or record_ride.needle_ride


def jolabass_comedown(s):
    film2(s, os.environ.get("XMAS_SAY"), _ride())


def jolabass_comedown_loop(s):
    film2(s, "loop", _ride())
