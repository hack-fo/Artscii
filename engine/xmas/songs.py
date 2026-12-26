"""The songs: how fast each one is, and on which sixteenth its drums hit.

Bars count from the start of the recording, and the first beat of bar 0 is at 0.00 seconds of the file. A song that is new here needs its tempo in
engine/films.py (BPM; tools/newsong.py finds it, and cuts the file so that bar 0 is at its beginning) and a function here that lays its drums onto the grid."""
import sys

import numpy as np

from films import BPM, song as file                                   # noqa: F401
from .score import Score


def santadan_drums(s):
    for b in (47, 79, 127):
        s.hits(b, (0, 7, 9, 10, 15), (4, 13))
    s.hits(48, (0, 8, 10, 15), (4, 12)); s.hits(49, (0, 2, 8, 10), (4, 12))
    s.hits(80, (0, 6, 10), (4, 12)); s.hits(81, (0, 11), (4, 12))
    s.hits(128, (0, 2, 8, 10), (4, 12)); s.hits(129, (0, 2, 11), (4, 12))
    for a, b in ((50, 56), (58, 76), (82, 88), (130, 136), (138, 152), (154, 172)):
        s.pattern(a, b)
    for b in (56, 136, 152):
        s.pattern(b, b + 1, (0, 2), (1, 3)).pattern(b + 1, b + 2, (0, 2), (1, 3))
    s.pattern(76, 78, (0, 2.5), (1, 3)); s.hits(78, (0, 8, 10, 13), (4, 12))


ROLL = (0, 2, 4, 6, 8, 9, 10, 11, 12)                                    # the sixteenths of its drum roll


def lastchristmas_drums(s):
    s.pattern(16, 23, (0, 2.5), (), ()); s.pattern(112, 119, (0, 2.5), (), ())
    s.hits(23, ROLL[::2], ROLL[1::2]); s.hits(119, ROLL[::2], ROLL[1::2])
    s.pattern(24, 55); s.pattern(122, 151)
    s.hits(120, (0, 12)); s.hits(121, (0, 5, 8), (12,))
    s.hits(55, (0,), ()); s.hits(56, (0,), ()); s.hits(151, (0, 10), (4, 12))


def rocking_drums(s):
    s.pattern(24, 29, (0, 2), (1, 3)); s.hits(29, (0, 6, 8), (4, 12)); s.hits(30, (0,), (7,)); s.pattern(31, 32, (0, 2), ()); s.hits(32, (8,), (4, 7))
    for a, b in ((33, 44), (49, 63), (89, 100), (105, 115)):
        s.pattern(a, b)
    s.pattern(44, 46, (0, 2), (1, 3)); s.pattern(100, 102, (0, 2), (1, 3))
    for b in (46, 86, 102):
        s.hits(b, (0,), (7,)); s.pattern(b + 1, b + 2, (0, 2), ()); s.hits(b + 2, (8,), (4, 7))
    s.pattern(64, 80, (0, 2), (1, 3)); s.pattern(80, 86, (0, 2), (1, 3))
    s.hits(115, (0,), (4, 8, 12)); s.pattern(116, 118, (0, 2), (1, 3)); s.hits(118, (4, 12), ()); s.hits(119, (4, 12), ())
    s.pattern(120, 123, (0, 2), (1, 3)); s.hits(123, (0,), (6,))


def sleighbells_drums(s):
    for o in (0, 96):
        for b in range(32, 72, 2):
            if b == 64:
                s.hits(b + o, (0, 8), ()); s.hits(b + 1 + o, (1, 5), ())
                continue
            s.pattern(b + o, b + 1 + o, (0, 2), (1, 3)).pattern(b + 1 + o, b + 2 + o, (0,), (1, 3))
        for b in (39, 47, 55, 71):
            s.hits(b + o, (10,), ())


def guvlangsyne_drums(s):
    s.pattern(4, 6, (0, .5, 1, 1.5, 2, 2.5, 3, 3.5), (), ()); s.hits(6, (0, 5, 6, 12), ()); s.hits(7, (0, 2, 5, 8), (12,))
    s.pattern(8, 15, (0, 2.75), (1, 3)); s.hits(15, (0,), (12,)); s.pattern(16, 23, (0, 1.75), (1, 3)); s.hits(23, (0,), (12,))
    s.pattern(24, 34, (0, 1.75), (1, 3)); s.pattern(34, 38, (0,), (0, 1, 2, 3)); s.hits(38, (), (0, 4, 8, 12))
    s.pattern(39, 42, (0,), (1, 3)); s.pattern(42, 46); s.hits(46, (0, 8), (4, 10, 12))
    s.pattern(47, 55, (0, 2), (1, 3)); s.pattern(55, 56, (0, 1, 2, 3), ()); s.pattern(56, 57, (0, .5, 1, 1.5, 2, 2.5, 3, 3.5), ()); s.pattern(57, 58, (), (0, 1, 2, 3)); s.hits(59, (), (8, 10, 12, 14))
    s.pattern(60, 76, (0, 2.5), (1, 3)); s.hits(76, (0, 2), (8, 10)); s.hits(77, (0, 2), ())


def bareup_drums(s):
    eighths = tuple(np.arange(8) / 2)
    s.hits(53, (0,), (12,)); s.hits(54, (0,), (12,)); s.hits(55, (0,), ())
    s.pattern(56, 60, (0, 2), (1, 3), eighths); s.pattern(60, 63, (), (0, 1, 2, 3), (.5, 1.5, 2.5, 3.5)); s.hits(63, (2, 6, 10, 12), (0, 4, 8))
    for b in range(64, 92):
        if b not in (71, 78, 79, 86, 87):
            s.pattern(b, b + 1, (0, 2.5), (1, 3), (.5, 1.5, 2.))
    s.hits(71, (0, 10), (4, 12, 14, 15)); s.hits(78, (0, 6, 14), (4, 8, 12)); s.hits(79, (0, 4, 8, 12), (2, 6, 10)); s.hits(86, (0, 2, 13), (4, 10, 15)); s.hits(87, (0, 2, 10), (4, 8, 12))
    s.pattern(92, 95, (0, 2), (1, 3), eighths); s.hits(95, (0, 8, 12), (4,)); s.hits(96, (0,), (12,)); s.hits(97, (0,), (4,))


def computer_drums(s):
    s.hits(55, (0,), ()); s.pattern(56, 63, (), (), (1, 3)); s.hits(63, (0, 4, 6), (8, 10, 12, 14))
    for b in range(64, 88):
        if b in (71, 87):
            s.hits(b, (0, 4, 8, 12), (0, 4, 8, 12))
        elif b in (78, 79):
            s.hits(b, (0,) if b == 78 else (0, 6), ())
        elif b < 72:
            s.pattern(b, b + 1, (0, 1, 2, 3), (1, 3), (.5, 1.5, 2.5, 3.5))
        elif b < 78:
            s.hits(b, (0, 4, 8, 14) if b % 2 == 0 else (0, 8, 14), (2, 6, 10) if b % 2 == 0 else (2, 5, 12))
        else:
            s.hits(b, (0, 2, 4, 7, 10, 12), (4, 12))
    s.hits(88, (0,), (0,))


def comedown_drums(s):
    s.hits(31, (8, 12), (4, 7))
    for b in range(32, 48):
        if b == 39:
            s.hits(b, (0, 4, 8), (4, 11, 13, 14, 15))
        elif b == 47:
            s.hits(b, (0, 12, 14), (4, 13, 15))
        else:
            s.pattern(b, b + 1, (0, 1, 2, 3), (1, 3), (.25, .5, 1.25, 1.5, 2.25, 2.5, 3.25, 3.5) if b >= 40 else (.5, 1.5, 2.5, 3.5))
    for b in range(48, 64):
        s.hits(b, (0, 4, 8) if b in (55, 63) else (0, 4, 8, 11, 14), (4, 12)); s.pattern(b, b + 1, (), (), (.25, .5, 1.25, 1.5, 2.25, 2.5, 3, 3.5))
    s.hits(64, (0,), ())


DRUMS = dict(santadan=santadan_drums, lastchristmas=lastchristmas_drums, rocking=rocking_drums, sleighbells=sleighbells_drums,
             guvlangsyne=guvlangsyne_drums, computer=computer_drums, comedown=comedown_drums, bareup=bareup_drums)


def score(song, bars, track, bank, look, version="", fps=60, scenes=None):
    """The clock of a film from bar bars[0] to bar bars[1], and in it everything that happens.

    scenes(s) writes the choreography. If its file has PUNCH = {its name: settings of punch.drive}, the drums push the camera that hard;
    DIM = {its name: [(bar, bar, how much light is left)]} darkens stretches that would flicker."""
    s = Score(track, BPM[song], *bars, bank.names if bank else (), look, version, fps)
    s.bank = bank
    DRUMS[song](s)
    s.listen()
    if scenes:
        scenes(s)
        code = sys.modules[scenes.__module__]
        how = getattr(code, "PUNCH", {}).get(scenes.__name__)
        if how:
            from . import punch
            punch.drive(s, **how)
        for b0, b1, f in getattr(code, "DIM", {}).get(scenes.__name__, ()):
            from .ctl import IDX
            s.C[s.frame(b0):s.frame(b1), IDX["EXPO"]] *= f
    return s.finish()
