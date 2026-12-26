"""The film under the JÓLABASS words on "Fuck My Computer": the scenes of computer_trip, but wherever a word stands one sees Tórshavn. The words themselves: engine/xmas/say.py."""
import os


from .drone import lin, smooth
from .ears import ears
from .wire import BL, CY, GO, PK, VI, beats, bang, canvas, raining, show
from .places import cathedral, lighthouse, tinganes, way
from . import computer_trip as T
from .wire import OR, LI, s_world

# how hard the drums hit the camera (see engine/xmas/punch.py)
PUNCH = dict(jolabass_computer=dict(power=.85, angles=.28, space=.0, seed=4, spans=[(54, 56, .35, 0., 0.), (60, 63.6, .8, .15, 0.), (63.6, 64, 0., 0., 0.), (70.75, 72, .8, .1, 0.), (78, 80, .4, 0., 0.), (86, 90, .7, .12, 0.)]))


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
    tinganes(s, 62.86, 63.63, low(62.86, 63.63), T.CALLS[-4:])
    T.s_breath(s, 63.63, 64)
    drop(s, 64, 66)


def middle(s, b1=78):
    T.s_race(s, 66, 68)
    T.s_wheel(s, 68, 71)
    T.s_stabs(s, 71)
    T.s_riff(s, 72)
    T.s_long(s, 73)
    T.s_riff(s, 74, -1)
    T.s_long(s, 75, (GO, OR, PK, OR), .3, -1.)
    T.s_riff(s, 76)
    T.s_long(s, 77, (CY, LI, BL, VI), .6, lift=ears(s).glide("lead", 77.4, 78))


def film(s, kind):
    a = s.b0 - .01
    if kind == "loop":
        lighthouse(s, a, 61.90, 61.)
        cathedral(s, 61.90, 62.86)
        tinganes(s, 62.86, 63.63, low(62.86, 63.63), [63., 63.16, 63.28, 63.41])
        T.s_breath(s, 63.63, 64)
        drop(s, 64, 66)
        T.s_race(s, 66, 68)
        T.s_wheel(s, 68, 70)
        postcard(s, 70, 74, beats(70, 74), cy=.20, near=True)
        postcard(s, 74, 78, beats(74, 78), cy=.21)
        rainy = raining(s, gain=lambda b: .75 * smooth(lin(b, 78., 78.2)) * (1 - smooth(lin(b, 78.5, 78.95))), dens=.5, speed=15.)
        lighthouse(s, 78, s.b1, 79., wover=rainy)
        return
    T.s_ticks(s, a, 56)
    T.s_struck(s, 56, 57.86)
    s_world(s, 57.86, 60)
    words_at_61(s)
    middle(s)
    rainy = raining(s, gain=lambda b: .7 * (1 - lin(b, 78.8, 79.7)), dens=.5, speed=15.)
    cathedral(s, 78., 78.70, a=(4.35, 3.95), r=(74., 64.), y=(34., 24.), fov=(16.5, 16.5), aim=1., wover=rainy)
    tinganes(s, 78.70, 79.46, way(78.7, 79.46, (78.7, (158., 6., 132.), (70., 13., 58.), 17.5, .37), (79.46, (150., 7., 118.), (68., 13., 54.), 17., .37)), [78.75, 79.125], wover=rainy)
    lighthouse(s, 79.46, 79.92, 79.3, a=(142., 150.), near=(76., 70.), fov=(10.5, 10.5))
    show(s, 79.92, 80, lambda b, i: canvas((0., .010, .007), (0., .004, .003)))
    T.s_fold(s, 80, 82)
    T.s_ring(s, 82, 84)
    if kind == "b":
        postcard(s, 84, 86.5, beats(84, 86.5), cy=.20, near=True)
        postcard(s, 86.5, s.b1, beats(86.5, 88) + [88., 89.], cy=.21)
    else:
        T.s_ringgates(s, 84, 86)
        T.s_out(s, 86, 87)
        postcard(s, 87, s.b1, beats(87, 88) + [88., 89.], cy=.38)
    bang(s, 89., .8)


def jolabass_computer(s):
    film(s, os.environ.get("XMAS_SAY"))


def jolabass_computer_loop(s):
    film(s, "loop")
