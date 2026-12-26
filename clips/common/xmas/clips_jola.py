"""The film under the JÓLABASS words: the machine's trip (clips_ctrip), but wherever a word stands one sees Tórshavn: the lighthouse on Skansin, the cathedral, the red houses of Tinganes.
The words stand low in the picture, the place above them."""
import math

import numpy as np

from . import clips_ctrip as Q, looks
from .air import CHURCH, orbit
from .clips_ctrip import BL, CY, GO, PK, TAU, VI, WIRES, at, bang, beats, closer, dying, fly, pumped, raining, ring, since, stretched
from .drone import Eye, lin, smooth, surge
from .ears import ears
from .score import ease_out, lerp

SKANSIN, LAMP = np.array((387., 14., 76.)), np.array((387., 26.2, 76.))
NIGHT = dict(LAMP=2.6, WIN=5., FLOOD=.9)
looks.WORLDS[("computer", "loop")] = Q.machine
if ("comedown", "trip") in looks.WORLDS:
    looks.WORLDS[("comedown", "loop")] = looks.WORLDS[("comedown", "trip")]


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
    from .drone import Spline
    t = np.array([k[0] for k in keys], float)
    f = [Spline(t, np.array([np.atleast_1d(k[j]).astype(float) for k in keys])[:, c]) for j, m in ((1, 3), (2, 3), (3, 1), (4, 1)) for c in range(m)]

    def eye(b):
        v = [float(q(b)[0]) for q in f]
        return seat(v[0:3], v[3:6], v[6], cy=v[7])
    return eye


def low(b0, b1):
    """From the boat harbour: the red houses and their light in the water."""
    return way(b0, b1, (b0, (134., 5., 34.), (62., 12.5, 33.), 19., .37), (b1, (124., 5.2, 46.), (60., 13., 36.), 19.5, .37))


def drop(s, b0, b1):
    """Tinganes in all its colours: along the water, round the point, and up, until the whole town stands behind it."""
    K = beats(b0, b1)
    e = way(b0, b1, (b0 - .3, (132., 5., 28.), (62., 12., 32.), 19., .37), (b0, (130., 5., 38.), (62., 12., 34.), 19., .37), (b0 + .8, (146., 8., 96.), (62., 11., 46.), 18.5, .37), (b0 + 1.4, (168., 24., 150.), (50., 9., 34.), 17.5, .38), (b1, (196., 46., 200.), (34., 8., 14.), 16.5, .40), (b1 + .4, (212., 58., 228.), (28., 8., 6.), 16., .40))
    clap = [b0 + v for v in (1.25, 1.75)]
    tinganes(s, b0, b1, e, K, wire=lambda b: any(c <= b < c + .125 for c in clap), high=3.0, fall=5.5)
    bang(s, b0)


def postcard(s, b0, b1, hits, cy=.36, near=False, wire=False):
    """Tinganes, the cathedral above it, and the town up the hills."""
    if near:
        e = way(b0, b1, (b0 - .5, (140., 10., 118.), (64., 12., 52.), 18., cy), (b0, (146., 12., 124.), (62., 12., 48.), 18., cy), (b1, (172., 26., 160.), (50., 9., 34.), 17., cy), (b1 + 1, (182., 32., 176.), (46., 9., 30.), 17., cy))
    else:
        e = way(b0, b1, (b0 - .5, (240., 74., 262.), (30., 8., 2.), 16.5, cy), (b0, (228., 66., 248.), (30., 8., 4.), 16.2, cy), (b1, (186., 38., 188.), (42., 9., 22.), 16., cy), (b1 + 1, (176., 32., 176.), (44., 9., 26.), 16., cy))
    tinganes(s, b0, b1, e, hits, wire=wire, high=1.8, fall=6., rings=True)


def words_at_61(s, t0=61.):
    lighthouse(s, max(s.b0 - .01, 60.), 61.90, t0)
    cathedral(s, 61.90, 62.86)
    tinganes(s, 62.86, 63.63, low(62.86, 63.63), Q.CALLS[-4:] if hasattr(Q, "CALLS") else [63., 63.16, 63.28, 63.41])
    Q.s_breath(s, 63.63, 64)
    drop(s, 64, 66)


def middle(s, b1=78):
    Q.s_race(s, 66, 68)
    Q.s_wheel(s, 68, 71)
    Q.s_stabs(s, 71)
    Q.s_riff(s, 72)
    Q.s_long(s, 73)
    Q.s_riff(s, 74, -1)
    Q.s_long(s, 75, (GO, Q.OR, PK, Q.OR), .3, -1.)
    Q.s_riff(s, 76)
    Q.s_long(s, 77, (CY, Q.LI, BL, VI), .6, lift=ears(s).glide("lead", 77.4, 78))


def film(s, kind):
    a = s.b0 - .01
    if kind == "loop":
        lighthouse(s, a, 61.90, 61.)
        cathedral(s, 61.90, 62.86)
        tinganes(s, 62.86, 63.63, low(62.86, 63.63), [63., 63.16, 63.28, 63.41])
        Q.s_breath(s, 63.63, 64)
        drop(s, 64, 66)
        Q.s_race(s, 66, 68)
        Q.s_wheel(s, 68, 70)
        postcard(s, 70, 74, beats(70, 74), cy=.20, near=True)
        postcard(s, 74, 78, beats(74, 78), cy=.21)
        rainy = raining(s, gain=lambda b: .75 * smooth(lin(b, 78., 78.2)) * (1 - smooth(lin(b, 78.5, 78.95))), dens=.5, speed=15.)
        lighthouse(s, 78, s.b1, 79., wover=rainy)
        return
    Q.s_ticks(s, a, 56)
    Q.s_struck(s, 56, 57.86)
    Q.s_world(s, 57.86, 60)
    words_at_61(s)
    middle(s)
    rainy = raining(s, gain=lambda b: .7 * (1 - lin(b, 78.8, 79.7)), dens=.5, speed=15.)
    cathedral(s, 78., 78.70, a=(4.35, 3.95), r=(74., 64.), y=(34., 24.), fov=(16.5, 16.5), aim=1., wover=rainy)
    tinganes(s, 78.70, 79.46, way(78.7, 79.46, (78.7, (158., 6., 132.), (70., 13., 58.), 17.5, .37), (79.46, (150., 7., 118.), (68., 13., 54.), 17., .37)), [78.75, 79.125], wover=rainy)
    lighthouse(s, 79.46, 79.92, 79.3, a=(142., 150.), near=(76., 70.), fov=(10.5, 10.5))
    Q.show(s, 79.92, 80, lambda b, i: Q.canvas((0., .010, .007), (0., .004, .003)))
    Q.s_fold(s, 80, 82)
    Q.s_ring(s, 82, 84)
    if kind == "b":
        postcard(s, 84, 86.5, beats(84, 86.5), cy=.20, near=True)
        postcard(s, 86.5, s.b1, beats(86.5, 88) + [88., 89.], cy=.21)
    else:
        Q.s_ringgates(s, 84, 86)
        Q.s_out(s, 86, 87)
        postcard(s, 87, s.b1, beats(87, 88) + [88., 89.], cy=.38)
    bang(s, 89., .8)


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
    try:
        from . import clips_needle
        return getattr(clips_needle, "ride", None) or clips_needle.needle_ride
    except ImportError:
        return lambda s, b0, b1: Q.show(s, b0, b1, lambda b, i: Q.canvas((0., .010, .007), (0., .004, .003)))


def comedown_trip(s):
    import os
    film2(s, os.environ.get("XMAS_SAY"), _ride())


def comedown_loop(s):
    film2(s, "loop", _ride())
