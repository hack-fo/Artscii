"""JÓLABASS, short 1: the picture under the arcade machine. Tórshavn in wire, red and orange, and one long quiet flight round Tinganes and up to the cathedral."""
import numpy as np

from . import clips_ctrip as Q, looks
from .clips_ctrip import F, dying
from .clips_jola import way

__all__ = ["computer_arcade"]
looks.WORLDS[("computer", "arcade")] = Q.machine
RED, HOT, PALE = np.array((1., .020, .012), np.float32), np.array((1., .13, .02), np.float32), np.array((1., .50, .22), np.float32)


def tinted(gain=1.):
    """The green of the wire becomes red, and orange where it is bright."""
    def over(b, i):
        a = F.light()
        v = a.max(-1)
        u = np.clip(v / 1.1, 0, 1)[..., None]
        w = np.clip((v - 1.1) / 2.2, 0, 1)[..., None]
        a[:] = ((RED * (1 - u) + HOT * u) * (1 - w) + PALE * w) * (v * gain)[..., None]
    return over


def computer_arcade(s):
    a, z = s.b0 - .01, s.b1
    eye = way(a, z,                                               # low over the harbour; the town stands at the foot of the picture, under the words
              (62.0, (208., 9., 178.), (62., 9., 48.), 21., .84),
              (64.0, (180., 9., 148.), (62., 9., 46.), 21., .84),
              (66.0, (158., 10., 112.), (60., 9., 42.), 22., .84),
              (68.0, (147., 13., 76.), (50., 9., 32.), 23., .84),
              (70.0, (142., 19., 44.), (34., 10., 10.), 24., .84),
              (71.5, (138., 25., 24.), (18., 12., -12.), 24., .84))
    Q.fly(s, a, z, eye, wire=True, mood="town", wover=tinted(1.35),
          wlook=lambda b, i: dict(WTH=2.4, WFAR=.42, WX=50., WZ=20., WBAND=300., WIN=3.2 + 2.2 * dying(b, [round(b * 4 - .5) / 4], 7.)))
