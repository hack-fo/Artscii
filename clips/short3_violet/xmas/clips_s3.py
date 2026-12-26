"""JÓLABASS, the short one in the snow: one quiet glide over the harbour of Tórshavn towards the red houses of Tinganes, violet northern lights above.
The words and the snow are in say3.py."""
import math

import numpy as np

from . import clips_ctrip as Q, looks
from .clips_jola import seat, way
from .drone import smooth
from .ears import ears



def violet():
    """The machine's look with only the colours of this night in its windows: violet, ice, and warm light."""
    look, *rest = Q.machine()
    look.hues = np.array([(1., .66, .22), (.62, .24, 1.), (.45, .80, 1.), (1., .74, .34), (.80, .30, 1.), (.62, .88, 1.), (1., .60, .18)], np.float32)
    return look, *rest


looks.WORLDS[("comedown", "snow")] = violet
HITS = [47., 47.25, 47.75, 47.8125, 47.906, 47.969] + [b + v / 16 for b in range(48, 55) for v in (0, 4, 8, 11, 14)] + [55., 55.25, 55.5]
SPOT = (66., 3., 34.)                                       # here the tree of light stands
KEYS = [(46.0, (176., 9., 92.), (60., 12., 44.), 21., .597), (47.0, (164., 8.2, 84.), (61., 12., 43.), 20.5, .597), (49., (148., 7.4, 72.), (62., 12.2, 41.), 20., .597), (52., (134., 6.8, 52.), (61., 12.5, 37.), 20.5, .597), (55., (126., 6.6, 34.), (59., 12.8, 32.), 21., .597), (56., (123., 6.6, 27.), (58., 13., 30.), 21., .597), (57., (121., 6.6, 21.), (58., 13., 28.), 21., .597)]
path_ = way(46., 57., *KEYS)


def _turned():
    """The same quiet glide, but the lens turns slowly towards the red house, so that at the end the tree stands free beside the names."""
    t = np.linspace(46., 57., 221)
    want = 655 - 6 * (t - 46.9) - 518 * np.array([smooth((v - 48.4) / 5.8) for v in t])
    lo, hi = np.full(len(t), -60.), np.full(len(t), 90.)
    for _ in range(26):                                        # where it has to look for that
        mid = (lo + hi) / 2
        x = np.array([Q.flat(np.array([SPOT]), _look(b, z))[0][0] * 2 for b, z in zip(t, mid)])
        lo, hi = np.where(x < want, mid, lo), np.where(x < want, hi, mid)
    z = (lo + hi) / 2
    return lambda b: _look(b, float(np.interp(b, t, z)))


def _look(b, z):
    e = path_(b)
    return seat(e.p, (60.5, 12.4, z), e.fov, cy=e.cy)
eye = _turned()
VIOLET = dict(MC=(.50, .46, 1.05), A=(.13, .10, .34), G=(.05, .04, .10), LAMP=2.6, WIN=6., FLOOD=1.0, FOG=.012, CALM=1., GLINT=1., SEA=(.018, .022, .085), Z=(.012, .006, .040), H=(.050, .020, .125),
              AUR=1.15, AUY=.17, AU1R=.42, AU1G=.20, AU1B=1.15, AU2R=.62, AU2G=.07, AU2B=.95, STARS=.35, MOON=0., CONT=1.3, CONTD=26., CO=(.40, .30, 1.15))




def comedown_snow(s):
    E = ears(s)

    def look(b, i):
        k = Q.dying(b, HITS, 7.)
        return VIOLET | dict(WIN=5.5 + 2.2 * k, AUR=1.05 + .22 * E("bass", b), AUPH=float(s.t[i]) * .30)
    Q.fly(s, s.b0 - .01, s.b1, eye, wire=False, mood="town", look=look, kick=0., expo=1.9)
