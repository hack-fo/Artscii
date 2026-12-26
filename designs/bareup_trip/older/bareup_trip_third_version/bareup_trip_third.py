"""The trip on "And You Thought", third version."""
from .scenes import *         # noqa: F401,F403


# how hard the drums hit the camera (see engine/xmas/punch.py)
PUNCH = dict(bareup_trip=dict(power=1., angles=.5, space=.0, seed=3, spans=[(53, 56, 1., .35, .55), (56, 58, 1., .35, .7), (58, 60, 1., .35, .8), (60, 62, 1., .45, .55), (62, 64, 1., .5, 0.), (64, 66, 1., .35, .30), (68, 71, 1., .35, .75), (76, 77, 1., .35, .5), (79, 80, 1., .3, .3), (80, 83, 1., .35, .4), (83, 86, 1., .35, .65), (86, 88, 1., .6, 0.), (87.99, 91.75, .30, .0, .0), (91.75, 92, .5, .2, 0.), (92, 94, 1., .4, .35), (94, 95.75, 1., .35, .7), (95.75, 96, .6, .2, 0.), (96, 98, 1., .3, .3)]))


def bareup_trip(s):
    """One colour until midnight, and then every one there is."""
    from . import figs as F
    from .figs import FIRE, GOLD, ICE, MINT, PINK, VIOLET
    M.full(s); a = s.b0 - .01
    # 53.75: the ball comes apart into its mirrors, and they snap into one figure after another; 56: a cube that every drum turns a slice of; 58: on every snare the next figure; 60: on every beat
    F.show(s, a, 56, [(a, "burst"), (54, "cube"), (54.75, "knot"), (55.25, "ring"), (55.625, "gem")], beats=.55, dye=[(MINT, ICE)])
    F.show(s, 56, 58, [(56, F.Rubik([56 + j / 4 for j in range(4)] + [57 + j / 8 for j in range(8)], seed=3))], solid=.9, react=.08, size=.037, spin=.55)
    F.show(s, 58, 60, [(58, F.Tesseract()), (58.75, "knot5"), (59.25, "helix"), (59.75, "cube")], dye=[(ICE, VIOLET), (GOLD, FIRE), (MINT, ICE), (PINK, VIOLET)])
    F.show(s, 60, 62, [(60, "ring"), (60.25, "cube"), (60.5, "knot"), (60.75, "gem"), (61, "burst"), (61.25, "helix"), (61.5, "knot5"), (61.75, "ball")], beats=.45, spin=1.3, dye=[(GOLD, FIRE), (VIOLET, ICE)])
    M.harbour(s, a, 62, dance_=.35)
    fly(s, [k(a, -.4, .02, 2.6, 1.0, .10, "cut"), k(54, -.1, .04, 4.0, .86, .0, "out"), k(55, .4, .10, 4.2, .86), k(56, .9, .08, 4.2, .80), k(57, .5, .20, 4.4, .82), k(58, -.2, .06, 4.1, .84), k(59, -.6, .12, 4.3, .86), k(60, -.2, .04, 4.2, .86), k(61.75, .3, .08, 3.9, .90), k(62, .4, .02, 1.3, 1.1, .2, "in")])
    q = M.strike(s, 62, 63, 5., power=2.); q.set(ZPIV=OY); q.vel(ZROT=-.3 - .9 * q.u ** 2); M.overfly(s, 62, 63, .5); fly(s, [k(62, -.4, .10, 3.9, 1.15, ease="cut"), k(63, .0, .0, 1.0, 1.08, .5, "in")])
    # 63: it is twelve; and you thought
    q = M.rosette(s, 63, 63.75, 4, (.80, .80), False, 3.4, shape="dial", lean=(0., 0.)); j = np.floor(q.b * 2 + 1e-6); q.set(HANDS=2, MINUTE=0, HOUR=0, KAL=4 + 2 * j, KROT=j * PI / 5, KZOOM=.95 - .07 * j, FB=.2, TREEL=1.1); core(s, 63.75, 64)
    # so far there is only one colour, and a rain of signs behind it; and at twelve another one on every hit
    Span(s, 62, 63).set(SAT=0., TINTR=.09, TINTG=1.04, TINTB=.44, RAIN=.75, HAZE=.45); q = Span(s, 63, 64)
    j = np.minimum(np.floor(q.b * 2 + 1e-6), 5).astype(int); q.set(SAT=0., RAIN=.75, HAZE=.45, **{n: np.array([(.09, 1.04, .44), (.06, .92, 1.40), (.34, .60, 2.1), (1.10, .42, 2.0), (1.75, .36, 1.0), (1.60, .72, .10)])[j, i] for i, n in enumerate(("TINTR", "TINTG", "TINTB"))})
    # 64: colour
    sway = lambda b, i: (float(s.Sdir[i]) * (.52 - .30 * float(s.Sslow[i])) + .10 * math.sin(b * PI), -.10 + .16 * float(s.S[i]))
    F.show(s, 64, 66, [(64, F.Speaker())], dye=[(GOLD, FIRE)], react=0., size=.036, look=sway, more=F.waves(s)); M.harbour(s, 64, 66, dance_=.35); shock(s, 64, 1.1, 14., 4.); hush(s, 64, "hole")
    fly(s, [k(64, .0, .02, 3.9, .88, .0, "cut"), k(65, .0, .05, 4.3, .88), k(65.75, .0, .05, 4.1, .90), k(66, .0, .0, 2.2, 1.1, .0, "in")])
    # 66: down a chequered pipe after the ball
    Z.pipe(s, 66, 68)
    F.show(s, 68, 70, [(68, F.Rubik([68, 68.25, 68.625, 68.75, 69, 69.25, 69.625, 69.75], seed=8, apart=1.05))], solid=.9, react=.05, size=.040, spin=.7); M.harbour(s, 68, 70, dance_=.35)
    fly(s, [k(68, .5, .14, 4.6, .80, .0, "cut"), k(69, -.2, .06, 4.8, .80), k(69.75, -.6, .16, 4.5, .84), k(70, -.8, .0, 2.0, 1.1, .1, "in")])
    # 70: it goes off, and comes back
    F.show(s, 70, 71, [(70, "burst"), (70.25, "ball"), (70.625, "burst"), (70.75, "ball")], beats=.5, dye=[(ICE, VIOLET)], big=1.15); M.harbour(s, 70, 71, dance_=.35); hush(s, 70, "rewind")
    fly(s, [k(70, .3, .04, 4.2, .84, .0, "cut"), k(71, -.3, .10, 3.9, .86)])
    # 71: it jumps about in a room of lines; 72: the houses of the town, wrung like a cloth; 74: clocks without an end
    Z.bounce(s, 71, 72); Z.wrung(s, 72, 74); hush(s, 72, "slash", side=-1); hush(s, 73, "crt")
    Z.clock_roto(s, 74, 76)
    F.show(s, 76, 77, [(76, F.Tesseract(speed=1.6))], dye=[(PINK, VIOLET)], big=1.15); M.harbour(s, 76, 77, dance_=.35); fly(s, [k(76, .4, .10, 4.2, .80, .0, "cut"), k(77, -.3, .0, 1.9, .95, .1, "in")])
    hush(s, 76, "hole", side=-1); Z.rasters(s, 77, 78, what="ring"); hush(s, 77, "cls", side=-1); Z.rasters(s, 78, 79)
    # 79: a quarter turn on every stroke
    punch(s, 79, 80); M.harbour(s, 79, 80); clockwork(s, 79, 80, -1)
    # 80: second drop, upside down
    F.show(s, 80, 83, [(80, F.Equaliser())], dye=[(ICE, PINK)], react=0., size=.040, spin=.35, tilt=.0); M.harbour(s, 80, 83, dance_=.35); shock(s, 80, 1., 14., 4.); hush(s, 80, "rewind", back=.14)
    fly(s, [k(80, .0, .26, 4.4, .84, .0, "cut"), k(81, .9, .50, 4.8, .88), k(82, 1.9, .16, 4.2, .84), k(83, 2.9, .34, 3.6, .90, .1, "in")])
    # 83: the drums build a cube; 85: and turn it; 86: through rings
    F.show(s, 83, 85, [(83, F.Build([83, 83, 83.25, 83.625, 83.75, 84, 84.25, 84.625]))], dye=[(GOLD, FIRE)], react=0., size=.040, spin=.35, solid=.75); M.harbour(s, 83, 85, dance_=.35); hush(s, 83, "freeze", turn=.5)
    F.show(s, 85, 86, [(85, "cube"), (85.25, "knot5"), (85.625, "gem"), (85.75, "ring")], beats=.5, dye=[(GOLD, FIRE), (MINT, ICE)]); M.harbour(s, 85, 86, dance_=.35)
    fly(s, [k(83, .7, .20, 4.4, .82, .0, "cut"), k(84, .2, .10, 4.3, .82), k(85, -.3, .12, 4.1, .84), k(85.75, -.4, .1, 3.9, .86), k(86, -.5, .0, 1.4, 1.1, .1, "in")])
    F.tunnel(s, 86, 88)
    # 88: strings: the ball comes apart into its mirrors, and they stand in the air in one figure after another
    Z.tiles(s, 88, 92, ["burst", "ring", "cube", "knot", "ball"], [88.75, 89.75, 90.75, 91.75]); M.harbour(s, 88, 92, dance_=.35)
    fly(s, [k(88, -.6, .02, 4.0, .85, .08, "cut"), k(89, .1, .10, 4.4, .88), k(90, .8, .04, 3.9, .92, -.05), k(91, 1.5, .12, 4.2, .90, .04), k(91.75, 2.0, .04, 3.7, 1.0), k(92, 2.15, .0, 1.3, 1.12, .20, "in")])
    # 92: what the song sounds like, as a sea of lights; 94: and the cube is solved, on the last beat of all
    F.sea(s, 92, 94, dye=(ICE, PINK)); fly(s, [k(92, .0, .22, 3.6, 1.0, .0, "cut"), k(93, .5, .12, 3.2, 1.1, .08), k(94, -.4, .34, 3.0, 1.05, -.08)])
    F.show(s, 94, 95.75, [(94, F.Rubik([94 + j / 8 for j in range(14)], seed=5, solve=True))], solid=.9, react=.05, size=.040, spin=.9); M.harbour(s, 94, 95.75, dance_=.35)
    fly(s, [k(94, .6, .20, 4.5, .80, .0, "cut"), k(95, .1, .10, 4.2, .84, .05), k(95.5, -.1, .06, 4.0, .86, .08), k(95.75, -.3, .0, .9, 1.1, .3, "in")]); core(s, 95.75, 96)
    # 96: every colour there is
    Z.tiles(s, 96, s.b1, ["burst", "ring", "ball"], [96.75, 97.], count=1000, size=.046, big=1.7, grow=1.6, spin=.8, solid=1., bright=1.25); M.harbour(s, 96, s.b1); shock(s, 96, 1.2, 14., 4.)
    q = Span(s, 96, 97); q.top(FLASH=.6 * np.exp(-q.sec / .05), HEAT=.5 * np.exp(-q.sec / .12), CHROMA=6 * np.exp(-q.sec / .2)); s.ring(96, 1.4, 3., .2)
    fly(s, [k(96, .3, .0, 1.3, 1.15, .25, "cut", 1.3), k(96.6, -.1, .05, 4.9, .95, 0., "out"), k(97, -.3, .06, 4.4, 1.05, .03, "in"), k(s.b1, -.6, .06, 5.6, 1.15, -.03, "out")])
    bouquet(s, 96, [(-2.2, 5., "peony", 1, 3, 2.4), (2.3, 5.4, "ring", 5, 3, 2.6), (0., 6.6, "crackle", 2, 3, 2.8)]); bouquet(s, 96.75, [(-1.7, 6., "ring", 6, 0, 2.6), (2.1, 6.2, "peony", 4, 3, 2.6)]); bouquet(s, 97, [(0., 6.8, "peony", 3, 2, 3.4), (-2.6, 4.8, "ring", 5, 3, 2.6), (2.7, 4.7, "crackle", 1, 3, 2.6)]); Z.battery(s, 96, 11); Z.battery(s, 96.75, 9, wide=2.8, z=-3., power=14., seed=1); Z.battery(s, 97, 11, wide=3.4, z=-3.6, power=14., lean=.5, seed=2)
    Span(s, 64, s.b1).mul(SAT=1.30)
