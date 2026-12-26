"""Midnight, the trip: solid figures of light, a room of mirrors, the town folded round itself."""
from .scenes import *         # noqa: F401,F403


# how hard the drums hit the camera (see engine/xmas/punch.py)
PUNCH = dict(midnight_trip=dict(power=1., angles=.45, space=.0, seed=11, spans=[(38, 41, 1., .6, 0.), (41, 43, 1., .35, .65), (46, 47, 1., .4, .6), (47, 49, 1., .35, .3), (49, 51, 1., .35, .4), (51, 53, 1., .35, .7), (57, 58.5, 1., .4, .35), (58.5, 59.75, 1., .35, .7), (59.75, 60, .6, .2, 0.), (60, 64, 1., .35, .75), (64, 66, 1., .6, 0.), (70, 72, 1., .35, .3), (72, 74, 1., .35, .75), (76, 79, 1., .3, .3)]))


def midnight_trip(s):
    """The last minutes of the year from the inside: clockwork, mirrors, and a town that hangs over its own reflection."""
    M.full(s)
    from . import figs as F
    from .figs import FIRE, GOLD, ICE, MINT, PINK, VIOLET
    ROSE = (1.25, .52, .62)
    c = lambda b0, b1: M.harbour(s, b0, b1, dance_=.35)
    a = s.b0 - .01
    # 38.75: straight into a tunnel of lamps; 41: the drums build a cube; 43: over the town, turned on the beat; 46: five stabs, five figures
    F.tunnel(s, a, 41, dye=(GOLD, ROSE))
    F.show(s, 41, 43, [(41, F.Build([41, 41, 41.25, 41.5, 41.75, 42, 42.25, 42.6875]))], dye=[(ICE, VIOLET)], react=0., size=.040, spin=.45, solid=.75); c(41, 43)
    fly(s, [k(41, .7, .20, 4.4, .82, .0, "cut"), k(42, .1, .10, 4.3, .82), k(43, -.5, .16, 4.0, .86)])
    Z.streets(s, 43, 46)
    F.show(s, 46, 46.875, [(46, "ring"), (46.25, "cube"), (46.5, "knot"), (46.625, "gem"), (46.75, "burst")], beats=.42, dye=[(GOLD, FIRE), (ICE, VIOLET)], spin=1.2); c(46, 46.875)
    fly(s, [k(46, -.2, .04, 4.2, .86, .0, "cut"), k(46.75, .3, .08, 3.9, .90), k(46.875, .4, .02, 2.2, 1.1, .1, "in")]); core(s, 46.86, 47)
    # 47: midnight: the loudspeaker; 49: the music round the ball; 51: the cube everybody knows
    sway = lambda b, i: (float(s.Sdir[i]) * (.52 - .30 * float(s.Sslow[i])) + .10 * math.sin(b * PI), -.10 + .16 * float(s.S[i]))
    F.show(s, 47, 49, [(47, F.Speaker())], dye=[(ROSE, VIOLET)], react=0., size=.036, look=sway, more=F.waves(s, colour=ROSE)); c(47, 49); shock(s, 47, 1.1, 14., 4.)
    fly(s, [k(47, .0, .02, 3.9, .88, .0, "cut"), k(48, .0, .05, 4.3, .88), k(48.75, .0, .05, 4.1, .90), k(49, .0, .0, 2.2, 1.1, .0, "in")])
    F.show(s, 49, 51, [(49, F.Equaliser())], dye=[(GOLD, PINK)], react=0., size=.046, spin=.35, tilt=.0); c(49, 51)
    fly(s, [k(49, .0, .26, 4.4, .84, .0, "cut"), k(50, .9, .50, 4.8, .88), k(50.75, 1.6, .16, 4.2, .84), k(51, 2.0, .30, 3.4, .90, .1, "in")])
    F.show(s, 51, 53, [(51, F.Rubik([51 + j / 4 for j in range(4)] + [52 + j / 8 for j in range(8)], seed=12))], solid=.9, react=.06, size=.038, spin=.6); c(51, 53)
    fly(s, [k(51, .9, .14, 4.5, .80, .0, "cut"), k(52, .3, .20, 4.6, .82), k(52.75, -.1, .10, 4.3, .84), k(53, -.2, .0, 2.0, 1.1, .1, "in")])
    # 53: one ball after another, and through every one of them; 55: plasma; 57: what the song sounds like, as a sea; 58.5: a figure on every stroke
    dive(s, 53, 55); M.overfly(s, 53, 55, .8); Span(s, 53, 55).set(THIN=.88); Z.plasma(s, 55, 57)
    F.sea(s, 57, 58.5, dye=(ICE, GOLD)); fly(s, [k(57, .0, .22, 3.6, 1.0, .0, "cut"), k(57.75, .5, .12, 3.2, 1.1, .08), k(58.5, -.4, .34, 3.0, 1.05, -.08)])
    F.show(s, 58.5, 59.75, [(58.5, F.Tesseract(speed=1.5)), (59.25, "helix"), (59.5, "knot"), (59.625, "cube")], beats=.5, dye=[(ICE, VIOLET), (GOLD, FIRE), (ROSE, VIOLET), (GOLD, ROSE)]); c(58.5, 59.75)
    fly(s, [k(58.5, -.6, .12, 4.3, .84, .0, "cut"), k(59.4, .3, .04, 4.0, .88), k(59.75, .0, .0, .9, 1.1, .4, "in")]); core(s, 59.75, 60)
    # 60: the second drop: the cube flies apart on every clap; 62: figures in the air; 64: through the lamps
    F.show(s, 60, 62, [(60, F.Rubik([60, 60.25, 60.625, 60.75, 61, 61.25, 61.625, 61.75], seed=21, apart=1.1))], solid=.9, react=.05, size=.040, spin=.7); c(60, 62); shock(s, 60, 1.1, 14., 4.)
    fly(s, [k(60, .5, .14, 4.7, .80, .0, "cut"), k(61, -.2, .06, 4.9, .80), k(61.75, -.6, .16, 4.5, .84), k(62, -.8, .0, 2.0, 1.1, .1, "in")])
    F.show(s, 62, 64, [(62, "burst"), (62.25, "ring"), (62.75, "knot5"), (63.25, "gem"), (63.75, "helix")], dye=[(ROSE, VIOLET), (GOLD, FIRE), (ICE, VIOLET), (MINT, ICE)], beats=.5); c(62, 64)
    fly(s, [k(62, .3, .04, 4.2, .86, .0, "cut"), k(63, -.3, .12, 4.3, .86), k(63.75, .2, .06, 4.0, .88), k(64, .4, .0, 1.8, 1.1, .2, "in")])
    F.tunnel(s, 64, 66, dye=(ICE, PINK), speed=6.)
    # 66: down a square pipe; 68: a cube with the clock on every side
    Z.pipe(s, 66, 68, square=True, ball=False, speed=4.); Z.clock_cube(s, 68, 70, back="rain", size=(.29, .35))
    # 70: the loudspeaker again, the other way about; 72: four dimensions; 74: and into the fire with it
    F.show(s, 70, 72, [(70, F.Speaker())], dye=[(ICE, VIOLET)], react=0., size=.036, look=lambda b, i: (-sway(b, i)[0] * 1.2, .24 - sway(b, i)[1]), more=F.waves(s, colour=ICE)); c(70, 72)
    fly(s, [k(70, .0, .10, 4.3, .88, .12, "cut"), k(71, .0, .02, 4.0, .88, -.10), k(71.75, .0, .05, 4.2, .90), k(72, .0, .0, 2.2, 1.1, .0, "in")])
    F.show(s, 72, 74, [(72, F.Tesseract(speed=1.3)), (73.25, "knot"), (73.75, "ball")], dye=[(GOLD, FIRE), (ROSE, VIOLET), (GOLD, FIRE)]); c(72, 74)
    fly(s, [k(72, .4, .10, 4.3, .82, .0, "cut"), k(73, -.3, .16, 4.4, .84), k(73.75, .1, .04, 4.0, .90), k(74, .2, .0, 1.6, 1.1, .1, "in")])
    Z.fire(s, 74, 76)
    punch(s, 76, s.b1); M.harbour(s, 76, s.b1); fly(s, [k(76, .5, .04, 5.4, .65), k(s.b1, .6, .04, 5.4, .65)]); stutter(s, at(76, 0, 2, 8, 10), .10, end=77)
    for j, b in enumerate(at(76, 0, 2, 8, 10)):
        M.shell(s, b, (-1.6, 1.6, -.7, .8)[j], 3.8 + .3 * j, -5., ("peony", "ring", "star", "crackle")[j], j, j + 3, 2.0)
    M.burst(s, 77, 40, 0, 1.2, seed=1, size=4.0, c=(3, 0, 2), menu=("peony", "willow", "ring")); M.barrage(s, 77.1, 9, 1.1, size=2.6, seed=3, z=-5.); fly(s, thrown(77, .5, 1.3, 5.6, p1=.05, turn=.5, length=s.b1 - 77))
