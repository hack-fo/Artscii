"""The greeting of hack.fo as it was at first."""
import math

import numpy as np

from . import sign as G
from .air import CHURCH, MOOD, air, chase, orbit, planet, plunge, salvo, storm, well
from .demo import cube, dough, flames, map_roto, pipe, tower, waves
from .drone import Eye, View, night, lin
from .score import Span
from .flights import at, bang, closer, crashed, globe, nudge, pumped, quay, switched_off, switched_on
from .sign import hack_sign


def computer_hackfo(s):
    """A computer is switched on. It draws a town, line by line; then somebody turns the colours on, and it shows everything it can do, until it is too much for it.
    In the end the lamps of the town write a greeting."""
    a = s.b0 - .01
    # 55: on. The machine draws the church
    air(s, a, 56.5, orbit(55, 56.5, CHURCH, (25., 15.), (13., 36.), -.12, .50, fov=(47., 50.), aim=4., su=.6), mood="wire", look=lambda b, i: dict(WX=CHURCH[0], WZ=CHURCH[2], WBAND=2 + 700 * lin(b, 55.02, 56.1) ** 2.2), expo=2.2, kick=.03)
    switched_on(s, 55, 55.14); Span(s, a, 55).set(EXPO=0)
    air(s, 56.5, 57.5, well(56.5, 57.5, (8., 7., 20.), (8., 7., 20.), turns=.45), mood="wire", expo=2.2)
    air(s, 57.5, 59, planet(57.5, 59, (-10., 46., -10.), turns=.6, fov=(74., 102.), su=.8), mood="wire", reflect=False, expo=2.2)
    # 59: what computers did for show
    dough(s, 59, 61, size=(.27, .34))
    tower(s, 61, 62, half=.25)
    waves(s, 62, 63)
    pipe(s, 63, 64, hero=False, speed=9.); switched_off(s, 63.75, 64)
    # 64: colour. After the ball, over the harbour and the roofs
    e, c = chase(s, 64, [(-.6, (-95, 1, 235)), (0, (-60, 1, 190)), (.6, (-10, 1, 128)), (1.15, (40, 6, 80)), (1.6, (34, 20, 20)), (2.1, (-10, 24, -60)), (2.6, (-60, 26, -120))])
    beats = [64 + j / 4 for j in range(28)]
    air(s, 64, 66, pumped(e, closer(s, beats, .05)), ball=c, dots=7, bangs=salvo(s, 64, 66, .5, where=(20, 200, -200), size=110, power=3.4)); bang(s, 64)
    air(s, 66, 67, pumped(orbit(66, 67, CHURCH, (30., 21.), (24., 40.), -.06, .30, fov=(46., 48.), aim=6., su=.5), closer(s, beats, .04)), mood="disco", ball=dict(at=(CHURCH[0] + 6, 60., CHURCH[2] - 10), r=10), dots=8, look=lambda b, i: dict(FLOOD=.30))
    e, f = storm(s, 67, 69); air(s, 67, 69, pumped(e, closer(s, beats, .04)), bangs=f)
    air(s, 69, 71, plunge(69, 71, (18., 60., 46.)), mood="map", ball=dict(at=(18, 60, 46), r=13), dots=5, bangs=salvo(s, 69, 69.8, .25, where=(-20, 120, 30), spread=(260, 30, 260), size=70, seed=4, power=3.2))
    # 71: four stabs, four places
    where = [(18., 60., 46.), (-77.5, 62., -115.), (40., 40., 120.), (18., 60., 46.)]
    looks_ = [((30., 26.), (50., 54.), .0, .10, 48.), ((34., 28.), (58., 62.), .55, .45, 48.), ((30., 25.), (22., 26.), .02, -.06, 48.), ((24., 19.), (84., 88.), .3, .5, 56.)]
    for j in range(4):
        r, y, a0, a1, fov = looks_[j]
        air(s, 71 + j / 4, 71.25 + j / 4, orbit(71 + j / 4, 71.25 + j / 4, where[j], r, y, a0, a1, fov=fov), mood="disco", ball=dict(at=where[j], r=13), dots=9)
    nudge(s, at(71, 0, 2, 4, 6, 8, 10, 12, 14))
    # 72: broken rhythm: the machine shows what it can do
    pipe(s, 72, 73.5)
    g = orbit(73.5, 75, CHURCH, (30., 19.), (24., 36.), -.06, .55, fov=(42., 44.), aim=2.)
    cube(s, 73.5, 75, lambda b, i: View("town", g(b), night(s.look, **MOOD["wire"]), reflect=False))
    map_roto(s, 75, 76.5)
    flames(s, 76.5, 78, h=(.42, .80), glow=(.8, 2.))
    nudge(s, [b + v / 16 for b in range(72, 78) for v in (0, 2, 4, 6, 8, 10, 14)], chroma=2.)
    # 78: too much. It crashes
    crashed(s, 78, 79.375)
    air(s, 79.375, 80, lambda b: Eye((-44 + 3 * (b - 80), 7., 122.), to=(2, 38, 70), fov=46), mood="wire", look=lambda b, i: dict(WX=-44, WZ=122, WBAND=20 + 900 * lin(b, 79.375, 79.9) ** 2), expo=2.2,
        lines=lambda b, i: globe((2., 44., 70.), 25., .25 * (b - 80), lin(b, 79.36, 79.8)))
    # 80: the whole town is out
    quay(s, 80, 82); bang(s, 80)
    # 82: the lamps of the town rise and write, a letter on every hit
    H = at(82, 0, 2, 4, 7, 10) + at(83, 0, 2, 4, 7, 10, 11, 12) + at(84, 0, 2, 4, 7) + at(85, 0, 2, 4, 7, 10, 11, 12)
    seat = np.array([14., 9., 196.])
    sign = hack_sign(s, H, seat)
    kick = closer(s, H, .035, .08)

    def eye(b):
        w = float(np.mean([np.interp(b + d, [82, 83, 84, 85, 86, 87, 88, 89.1], [-.62, -.16, .46, .20, .0, -.05, .04, .0]) for d in np.linspace(-.35, .35, 9)]))
        r = 118 + 6 * math.sin((b - 82) * .9)
        p = np.array([14., 0., 78.]) + np.array([math.sin(w) * r, 9. + 3 * abs(w), math.cos(w) * r])
        return Eye(p, to=(14, 83, 78), fov=33 * kick(b), k=.3, roll=-.16 * w)
    jump = [((j,), 87 + j / 4, 9., .10) for j in range(4)] + [((0, 1, 2, 3), 88., 12., .12)]
    air(s, 82, s.b1, eye, sign=lambda b, i: G.all_of(sign(b, i, jump=jump), sign.cursor(b, start=81.9)), lines=lambda b, i: sign.trails(b), expo=1.7, kick=.0,
        bangs=salvo(s, 82, 86, .5, where=(14, 640, -60), spread=(210, 50, 40), size=150, power=3.4, seed=10) + salvo(s, 86, 88, .25, where=(14, 650, -60), spread=(230, 50, 40), size=160, power=3.6, seed=11) + salvo(s, 88, 88.2, .04, where=(14, 650, -60), spread=(260, 60, 40), size=190, power=4., seed=12),
        CROWD=1., ARMS=.85, JUMP=1.)
    Span(s, 84.75, s.b1).set(ARMS=.66)                       # the sparklers go down before the words come within their reach
    bang(s, 88, .5)
