"""The greeting that ends with "Happy 2027!", on "If you come down"."""
import math

import numpy as np

from . import sign as G
from .air import BALL, CHURCH, HOUSES, MOOD, air, chase, cliffs, dive, fall, lake, loop, masts, orbit, paint, path, peaks, pin, planet, plunge, salvo, skim, storm, tint, well
from .ctl import IDX
from .demo import bars, box, clear, coppers, cube, deep, donut, dough, flames, map_roto, moire, pipe, plasma, rain, roto, screen, tower, tunnel, vivid, waves
from .drone import Drone, Eye, Sky, View, basis, lin, night, ramp, smooth, surge, unit
from .flights import at, bang, closer, crashed, globe, nudge, pumped, quay, switched_off, switched_on
from .score import Span, ease, ease_out, halt, lasers, lerp, shed, stutter

PI, TAU = math.pi, 2 * math.pi

__all__ = ["comedown_happy2027"]


def comedown_happy2027(s):
    raise NotImplementedError
