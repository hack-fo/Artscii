"""Choreography. A Score is one row of controls per frame, written scene by scene in bars.

Everything is a pure function of time, so any frame can be rendered on its own and a clip
can be cut into pieces that render side by side.
"""
import math

import numpy as np

from .ctl import BIG, DEFAULT, IDX, NC, NAMES, RINGS, TIERS

PI, TAU = math.pi, 2 * math.pi
ALT = np.where(np.arange(TIERS) % 2 == 0, 1., -1.)
LEVEL = np.arange(TIERS) / (TIERS - 1)

# Phases that run at a speed (per beat) and must never jump.
SPEEDS = dict(SPIN=.05, BGPH=.12, SNOWPH=.10, SNOWX=.02, FLPH=.15, LPH=.25, JITPH=.6, ORBPH=.25, UNPH=.3, WAVEPH=1.2,
              TUNPH=0., TUNSP=0., SLPH=.5, ZROT=0., SPOTPH=0., TOWNX=0., TOWNZ=0.)


def clip(x, a=0., b=1.):
    return np.minimum(np.maximum(x, a), b)


def ease(x):
    x = clip(x)
    return x * x * (3 - 2 * x)


def ease_out(x, p=3.):
    return 1 - (1 - clip(x)) ** p


def ease_in(x, p=3.):
    return clip(x) ** p


def spring(x, bounce=9., damp=5.):
    """0 to 1 with an overshoot."""
    x = np.maximum(x, 0)
    return 1 - np.exp(-damp * x) * np.cos(bounce * x)


def lerp(a, b, t):
    return a + (b - a) * t


def noise(t, seed=0):
    """Smooth wander, about -1..1."""
    return (np.sin(t * 1.0 + seed * 1.7) + .6 * np.sin(t * 2.3 + seed * 4.1) + .3 * np.sin(t * 4.9 + seed * 2.9)) / 1.6


def step(b, s16):
    """Bar position of a sixteenth inside bar b."""
    return b + s16 / 16


EYES = [IDX[n] for n in "YAW PITCH DIST ROLL CX CY TY FOV".split()]                          # the camera
HOT = [IDX[n] for n in ("HEAT", "ANSI", "STARF")]
PAGE = [IDX[n] for n in "GLI GLSEED CHROMA FB FBZ FBR FLASH EXPO SAT HUE BLOOM SWIRLP TYPE SCRAM SQX SQY SQR SLASH SLASHA WIPE FOLDV FOLDR".split()]      # what is done to the finished picture


class Span:
    """A stretch of bars that scenes write into."""

    def __init__(self, s, b0, b1):
        self.s, self.b0, self.b1 = s, b0, b1
        self.i0, self.i1 = s.frame(b0), s.frame(b1)
        sl = self.sl = slice(self.i0, self.i1)
        self.beat, self.t = s.beat[sl], s.t[sl]
        self.b = self.beat - b0 * 4                   # beats since the scene began
        self.sec = self.b * s.spb                     # seconds since the scene began
        self.n = (b1 - b0) * 4                        # length in beats
        self.u = clip(self.b / self.n)
        self.bar = self.b / 4
        self.K, self.S, self.H = s.K[sl], s.S[sl], s.H[sl]
        self.k, self.sn = s.Kslow[sl], s.Sslow[sl]
        self.sub, self.lead, self.mid, self.high, self.loud = (s.a[k][sl] for k in ("sub", "lead", "mid", "high", "loud"))
        self.dir = s.Sdir[sl]                         # flips sign on every snare
        self.spec = s.spec[sl]

    def set(self, **k):
        for n, v in k.items():
            self.s.C[self.sl, IDX[n]] = v
        return self

    def add(self, **k):
        for n, v in k.items():
            self.s.C[self.sl, IDX[n]] += v
        return self

    def mul(self, **k):
        for n, v in k.items():
            self.s.C[self.sl, IDX[n]] *= v
        return self

    def top(self, **k):
        for n, v in k.items():
            self.s.C[self.sl, IDX[n]] = np.maximum(self.s.C[self.sl, IDX[n]], v)
        return self

    def get(self, n):
        return self.s.C[self.sl, IDX[n]]

    def vel(self, **k):
        for n, v in k.items():
            self.s.V[n][self.sl] = v
        return self

    def tier(self, name, v):
        self.s.T[name][self.sl] = v
        return self

    def extra(self, fn):
        self.s.extras.append((self.i0, self.i1, fn))
        return self

    def knock(self, zoom=.07, roll=.022, shake=.006):
        """What the drums do to the camera."""
        self.s.knocks[self.sl] = zoom, roll, shake
        return self

    turn = None

    def front(self, beats=0.):
        """Stop spinning and turn to face forward."""
        self.turn = [self.i0, beats]
        self.s.fronts.append(self.turn)
        return self

    def reset(self):
        """Start from a clean slate, keeping the listening defaults."""
        s = self.s
        s.C[self.sl] = s.base[self.sl]
        for k in s.T:
            s.T[k][self.sl] = 1 if k == "RAD" else 0
        for k in s.V:
            s.V[k][self.sl] = s.speeds[k]
        s.knocks[self.sl] = 0
        s.home[self.sl] = True
        return self


class Score:
    """One clip: bars b0 to b1 of a song. mode is solo, rave or trip."""

    def __init__(self, track, bpm, b0, b1, shapes, look, mode, fps=60):
        self.fps, self.bpm, self.mode, self.look = fps, bpm, mode, look
        self.b0, self.b1 = b0, b1
        self.spb = 60 / bpm
        self.f0 = int(math.ceil(b0 * 4 * self.spb * fps - .5))
        self.n = int(math.ceil(b1 * 4 * self.spb * fps - .5)) - self.f0
        self.t = (self.f0 + np.arange(self.n) + .5) / fps
        self.beat = self.t / self.spb
        self.ids = {n: i for i, n in enumerate(shapes)}
        self.a = {k: track.at(k, self.t).astype(np.float32) for k in ("sub", "bass", "mid", "lead", "high", "loud")}
        k = np.clip((self.t * (len(track.spectrum) / track.duration)).astype(int), 0, len(track.spectrum) - 1)
        self.spec = track.spectrum[k].astype(np.float32)
        self.C = np.tile(np.array(DEFAULT, np.float64), (self.n, 1))
        self.speeds = {**SPEEDS, **(dict(SPOTPH=.07) if look.party else {})}
        self.V = {k: np.full(self.n, v, np.float64) for k, v in self.speeds.items()}
        self.T = dict(RAD=np.ones((self.n, TIERS), np.float32), DX=np.zeros((self.n, TIERS), np.float32),
                      DY=np.zeros((self.n, TIERS), np.float32), ROT=np.zeros((self.n, TIERS), np.float32))
        self.knocks = np.zeros((self.n, 3))
        self.home = np.ones(self.n, bool)             # where the town stays put instead of passing underneath
        self.gentle = 1.                              # below 1: less glitch, smear and colour fringe
        self.kicks, self.snares, self.hats = [], [], []
        self.rings, self.ripples, self.extras, self.fronts = [], [], [], []
        self.album = {}                               # frame: how its photograph is cut
        self.after = []                               # last nudges to the camera: rows, factors, offsets
        self.when = np.arange(self.n)                 # which moment of the world every frame shows; time may stop, or run backwards
        self.eye = np.ones(self.n, bool)              # whether the camera goes on by itself while it does

    # ---- time
    def frame(self, bar):
        return int(np.clip(math.ceil(bar * 4 * self.spb * self.fps - .5) - self.f0, 0, self.n))

    def pattern(self, b0, b1, kicks=(0, 2.5), snares=(1, 3), hats=(.5, 1.5, 2.5, 3.5), bars=1):
        """Lay the drum pattern of a section onto the grid (positions in beats)."""
        for b in np.arange(b0, b1 - 1e-6, bars):
            for src, dst in ((kicks, self.kicks), (snares, self.snares), (hats, self.hats)):
                dst.extend(b * 4 + p for p in src if b * 4 + p < b1 * 4 - 1e-6)
        return self

    def hits(self, bar, kicks=(), snares=()):
        """Extra hits at sixteenth steps of one bar."""
        self.kicks += [bar * 4 + k / 4 for k in kicks]
        self.snares += [bar * 4 + k / 4 for k in snares]
        return self

    def _pulse(self, times, tau):
        """1 at each hit, fading with time constant tau seconds."""
        out = np.zeros(self.n, np.float64)
        ts = np.unique(np.array(times)) * self.spb
        if not len(ts):
            return out
        k = np.searchsorted(ts, self.t, side="right") - 1
        ok = k >= 0
        out[ok] = np.exp(-(self.t[ok] - ts[k[ok]]) / tau)
        return out

    def listen(self):
        """Turn hits and levels into the reactive defaults every scene starts from."""
        self.K, self.S, self.H = self._pulse(self.kicks, .10), self._pulse(self.snares, .12), self._pulse(self.hats, .06)
        self.Kslow, self.Sslow = self._pulse(self.kicks, .26), self._pulse(self.snares, .30)
        sn = np.unique(np.array(self.snares)) * self.spb
        self.Sdir = np.where((np.searchsorted(sn, self.t, side="right") % 2) == 0, 1., -1.) if len(sn) else np.ones(self.n)
        C, a = self.C, self.a

        def put(n, v):
            C[:, IDX[n]] = v
        put("BEAT", self.beat); put("FRAME", (self.f0 + np.arange(self.n)) * 60. / self.fps)
        put("SUB", a["sub"]); put("KICK", self.K); put("SNARE", self.S); put("HAT", self.H); put("LEAD", a["lead"]); put("LOUD", a["loud"])
        put("CONE", np.clip(1.0 * clip(a["sub"]) * (.62 + .38 * np.sin(self.t * 60)) - .15, 0, 1) * .8 + .45 * self.K)
        put("BREATH", .050 * self.K + .015 * np.sin(self.beat * PI / 4))
        put("STRETCH", -.035 * self.K + .045 * self.S)
        put("STARF", .25 + .55 * self.S + .20 * a["lead"])
        put("STARL", .85 + .7 * self.S)
        put("LBR", 1.15 + .55 * self.H + .60 * self.S)
        put("LG", .36 + .26 * self.S)
        put("OGLOW", .06 + .40 * self.S)
        if self.look.party:                           # New Year's Eve: a city underneath instead of a floor, foil instead of snow
            put("FLI", 0); put("REFL", 0); put("OSC", 0); put("SNOW", .10); put("TOWN", 1); put("TOWND", .25); put("TOWNH", 1.1)
            put("SPOTS", .45 + .45 * self.S); put("STARF", .55 * self.S); put("STARL", .8 + .5 * self.S); put("LG", .20 + .20 * self.S); put("LBR", .75 + .55 * self.H + .55 * self.S)
        self.base = C.copy()
        return self

    # ---- accents
    def ring(self, bar, power=1., speed=2.6, width=.15):
        self.rings.append((bar * 4 * self.spb, power, speed, width))

    def ripple(self, bar, power=.35, speed=2.6):
        self.ripples.append((bar * 4 * self.spb, power, speed))

    def finish(self):
        C, t = self.C, self.t
        for k, v in self.V.items():
            C[:, IDX[k]] += np.cumsum(v * self.bpm / 60 / self.fps) * (~self.home if k in ("TOWNX", "TOWNZ") else 1)
        wheel = np.cumsum(self.V["ZROT"] * self.bpm / 60 / self.fps)
        c = IDX["SPIN"]
        for i, beats in sorted(self.fronts):
            if i < self.n:
                C[i:, IDX["ZROT"]] -= wheel[i]        # and upright again, whatever turned like a wheel before
                wheel[i:] -= wheel[i]
                a = C[i, c]
                C[i:, c] += (round(a / TAU) * TAU - a) * (ease((self.beat[i:] - self.beat[i]) / beats) if beats else 1.)
        if self.gentle < 1:
            for n in ("CHROMA", "GLI", "FB", "ANSI", "HEAT"):
                C[:, IDX[n]] *= self.gentle
            C[:, IDX["TYPE"]] = 1
            self.knocks *= .6
        if getattr(self.look, "hue", 0):
            C[:, IDX["LHUE"]] = self.look.hue
            C[:, IDX["LBR"]] *= 1.9                    # it is made of lamps, not of mirrors
            C[:, IDX["LG"]] *= 1.7
            C[:, IDX["BSC"]] *= 1.45
        zoom, roll, shake = self.knocks.T
        C[:, IDX["FOV"]] *= 1 + zoom * self.S
        C[:, IDX["ROLL"]] += roll * self.Sdir * self.Sslow
        C[:, IDX["CX"]] += shake * self.K * np.sin(t * 91)
        C[:, IDX["CY"]] += shake * 1.4 * self.K * np.sin(t * 77 + 1)
        for sl, mul, plus in self.after:
            for k, v in mul.items():
                C[sl, IDX[k]] *= v
            for k, v in plus.items():
                C[sl, IDX[k]] += v
        n = self.n
        self.R = np.zeros((n, RINGS, 3), np.float32)
        self.G = np.zeros((n, 4, 2), np.float32)
        t0 = self.f0 / self.fps
        for store, src, slots in ((self.R, sorted(self.rings), RINGS), (self.G, sorted(self.ripples), 4)):
            for j, ev in enumerate(src):
                i0 = int(np.clip(np.ceil((ev[0] - t0) * self.fps - .5), 0, n))
                i1 = min(n, i0 + int(1.3 * self.fps))
                age = t[i0:i1] - ev[0]
                if store is self.R:
                    store[i0:i1, j % slots] = np.stack([ev[2] * age ** .85, ev[1] * np.exp(-age / .30), ev[3] + .22 * age], 1)
                else:
                    store[i0:i1, j % slots] = np.stack([.3 + ev[2] * age, ev[1] * np.exp(-age / .38)], 1)
        self.C = C.astype(np.float32)
        return self

    def controls(self, i):
        """Everything Stage.render needs for frame i."""
        now, i = i, int(self.when[i])
        C = self.C[i]
        if now != i:
            C = C.copy()
            C[PAGE] = self.C[now][PAGE]
            if self.eye[now]:
                C[EYES] = self.C[now][EYES]
            else:                                        # backwards there is no blast at the end of it
                C[HOT] *= (.35, 0, .3)
        ex = {}
        for a, b, fn in self.extras:
            if a <= i < b:
                r = fn(i, C)
                if r:
                    for k, v in r.items():
                        if k == "light" and k in ex:
                            v = tuple(np.concatenate([p, q]) for p, q in zip(ex[k], v))
                        elif k in ("rays", "stars", "lamps", "works", "guns", "foam", "corks") and k in ex:
                            v = np.concatenate([ex[k], v])
                        elif k in ("decals", "photos") and k in ex:
                            v = ex[k] + v
                        ex[k] = v
        return (C, [self.T[k][i] for k in ("RAD", "DX", "DY", "ROT")], self.R[i], self.G[i], self.spec[i]), ex


# ==================================================================== lights

def light_rig(look, kind, beat, k, s, power=1., seed=0):
    """Lasers and spotlights for one frame, in camera-facing coordinates."""
    L = look.laser
    seg, col, wid = [], [], []

    def ray(o, d, length, c, e, w0=.012, w1=.026):
        seg.append((*o, o[0] + d[0] * length, o[1] + d[1] * length, o[2] + d[2] * length))
        col.append((*L[c % len(L)], e * power * 1.7))
        wid.append((w0 * 1.35, w1 * 1.35))
    half = math.floor(beat * 2) % 2
    if kind == "star":                                   # a fan out of the star
        n = 12
        mid = .75 * math.sin(beat * PI / 4 + seed)
        spread = .55 + .55 * abs(math.sin(beat * PI / 2))
        for j in range(n):
            a = mid + spread * (j / (n - 1) * 2 - 1)
            ray((0, 2.40, .02), (math.sin(a), math.cos(a) * .75, .30), 6.5, j % 2, .75 + .7 * s)
            ray((0, 2.40, .02), (math.sin(a + PI + .2), math.cos(a + PI + .2) * .8, .55), 6., j % 2 + 1, .30 + .5 * s)
    elif kind == "fan":                                  # from behind the trunk, opening and closing
        n = 16
        spread = 1.35 * (.35 + .65 * abs(math.sin(beat * PI / 8 + seed)))
        for j in range(n):
            a = spread * (j / (n - 1) * 2 - 1) + .10 * math.sin(beat * PI / 2)
            on = 1. if (j + half) % 2 == 0 else .22
            ray((0, .55, -1.0), (math.sin(a), math.cos(a), .10), 6.5, j % 2 + (1 if abs(j - 7.5) > 5 else 0), on * (.95 + .7 * s))
    elif kind == "cross" and look.party:                 # from the stacks on the left and right, crossing high over the ball
        for side in (-1, 1):
            for j in range(7):
                a = side * (-.16 - .15 * j) + .26 * math.sin(beat * PI / 4 + side + j * .12)
                ray((side * 2.7, .10, -1.7), (math.sin(a), .92 + .10 * math.cos(beat * PI / 4 + j * .4), .10), 8., j % 2 + (side > 0), .75 + .7 * s)
    elif kind == "cross":                                # two towers slicing across each other
        for side in (-1, 1):
            for j in range(7):
                a = side * (-.35 - .20 * j) + .45 * math.sin(beat * PI / 4 + side + j * .12)
                ray((side * 1.75, 2.75, -1.2), (math.sin(a), -.35 + .55 * math.cos(beat * PI / 4 + j * .4), .55), 7., j % 2 + (side > 0), .75 + .7 * s)
    elif kind == "tunnel":                               # a cone of beams around the lens
        n = 18
        for j in range(n):
            a = TAU * j / n + beat * PI / 16 + seed
            r = .30 + .10 * math.sin(beat * PI / 2 + j * PI * 2 / 3)
            ray((0, 1.25, -5.5), (math.cos(a) * r, math.sin(a) * r, 1.), 9.5, j % 3, .75 + .6 * s, .010, .024)
    elif kind == "sweep":                                # one hard sheet passing through the haze
        for j in range(9):
            a = 1.25 * math.sin(beat * PI / 2 - j * .055)
            ray((0, 2.40, .0), (math.sin(a), .10 - math.cos(a) * .9, .45), 6., 0, (1.05 - j * .11) * (.7 + .5 * k))
    elif kind == "cage":                                 # upright bars marching round the tree
        n = 14
        for j in range(n):
            a = TAU * j / n + beat * PI / 16
            on = 1. if (j + math.floor(beat)) % 2 == 0 else .15
            ray((math.cos(a) * 1.28, 0., math.sin(a) * 1.28), (0, 1., 0), 5.5, j % 2, on * (.70 + .8 * s), .014, .014)
    if kind in ("spots", "star", "cross"):               # moving heads overhead
        for j in range(5):
            x = (j - 2) * .95
            a = .55 * math.sin(beat * PI / 4 + j * 1.3 + seed)
            ray((x, 4.1, -1.6), (math.sin(a) * .8, -1., .32), 4.8, j, .10 + .09 * s, .025, .42)
    return np.array(seg), np.array(col), np.array(wid)


def face(light, yaw):
    """Turn a rig so it keeps facing the camera."""
    seg, col, wid = light
    c, s = math.cos(yaw), math.sin(yaw)
    out = seg.copy()
    for a in (0, 3):
        out[:, a], out[:, a + 2] = c * seg[:, a] - s * seg[:, a + 2], s * seg[:, a] + c * seg[:, a + 2]
    return out, col, wid


def lasers(s, b0, b1, kind, power=1., seed=0, fade=0., out=0.):
    """Switch a laser look on for some bars; fade in/out in beats."""
    q = Span(s, b0, b1)
    look, a0, a1 = s.look, b0 * 4, b1 * 4

    def fn(i, C):
        b = float(s.beat[i])
        e = power
        if fade:
            e *= min(1., (b - a0) / fade)
        if out:
            e *= min(1., (a1 - b) / out)
        if e < .02:
            return None
        return dict(light=face(light_rig(look, kind, b, float(s.K[i]), float(s.S[i]), e, seed), float(C[IDX["YAW"]])))
    q.extra(fn)
    return q


# ==================================================================== camera

VIEW = dict(yaw=0., pitch=.10, dist=3.55, ty=1.12, roll=0., fov=1., cx=0., cy=0.)


def fly(s, keys, drift=1.):
    """One continuous camera move through keyframes.

    keys: (bar, ease, dict of yaw pitch dist ty roll fov cx cy). ease says how the camera gets there:
    '' smooth through, 'out' thrown and settling, 'in' accelerating, 'cut' jumps on the bar."""
    keys = sorted(keys, key=lambda k: k[0])
    n = len(keys)
    x = np.array([k[0] for k in keys], float)
    how = [k[1] for k in keys]
    cur = dict(VIEW)
    vals = []
    for _, _, d in keys:
        cur = {**cur, **d}
        vals.append(cur)
    q = Span(s, keys[0][0], keys[-1][0])
    bar = q.beat / 4
    j = np.clip(np.searchsorted(x, bar, side="right") - 1, 0, n - 2)
    h = np.maximum(x[j + 1] - x[j], 1e-6)
    u = clip((bar - x[j]) / h)
    kind = np.array(how, dtype=object)[j + 1]
    out = {}
    for name in VIEW:
        v = np.array([d[name] for d in vals], float)
        m = np.zeros(n)                               # tangents, zero next to anything abrupt
        for i in range(1, n - 1):
            if how[i] == "" and how[i + 1] == "":
                a, b = (v[i] - v[i - 1]) / (x[i] - x[i - 1]), (v[i + 1] - v[i]) / (x[i + 1] - x[i])
                m[i] = 0. if a * b < 0 else (a * (x[i + 1] - x[i]) + b * (x[i] - x[i - 1])) / (x[i + 1] - x[i - 1])
        a, b = v[j], v[j + 1]
        u2, u3 = u * u, u * u * u
        smooth = (2 * u3 - 3 * u2 + 1) * a + (u3 - 2 * u2 + u) * h * m[j] + (3 * u2 - 2 * u3) * b + (u3 - u2) * h * m[j + 1]
        thrown = a + (b - a) * (1 - np.exp(-6.5 * u)) / (1 - math.exp(-6.5))
        diving = a + (b - a) * u3
        out[name] = np.select([kind == "out", kind == "in", kind == "cut"], [thrown, diving, a], smooth)
    t = q.t
    q.set(YAW=out["yaw"] + .022 * drift * noise(t * .55, 1), PITCH=out["pitch"] + .010 * drift * noise(t * .6, 2), DIST=out["dist"],
          TY=out["ty"], FOV=out["fov"], ROLL=out["roll"] + .008 * drift * noise(t * .7, 3), CX=out["cx"], CY=out["cy"])
    return q


def snaps(s, b0, b1, turn=PI / 4, bounce=8., damp=5.5, flip=False):
    """The camera whips round to a new side of the tree on every snare."""
    q = Span(s, b0, b1)
    k = np.floor((q.b - 1) / 2)
    f = (q.b - 1) / 2 - k
    e = spring(f * 2.4, bounce, damp)
    if flip:
        sg = np.where(k % 2 == 0, 1., -1.)
        q.add(YAW=turn * sg * (2 * e - 1) * .5)
    else:
        q.add(YAW=turn * (k + e))
    blur = np.exp(-f * 2 * s.spb / .09)
    q.top(FB=.62 * blur, CHROMA=3.5 * blur)
    return q


SHOTS = [  # yaw, turn, pitch, distance, look-at height, roll
    (-.35, .22, .06, 3.7, 1.20, 0), (.55, -.20, -.16, 2.5, 1.35, .07), (-.10, .30, .42, 3.5, 1.05, -.04),
    (-.75, .18, -.05, 2.05, 1.55, -.09), (.25, .25, .16, 4.2, 1.30, 0), (.95, -.35, .22, 2.7, .95, .06),
]


def cuts(s, b0, b1, every=2, order=(0, 1, 4, 3, 2, 5)):
    """Edit between fixed angles every few bars, always drifting."""
    q = Span(s, b0, b1)
    k = np.floor(q.bar / every + 1e-9).astype(int)
    f = (q.bar / every) % 1
    v = np.array(SHOTS)[np.array(order)[k % len(order)]]
    q.set(YAW=v[:, 0] + v[:, 1] * f * every / 2, PITCH=v[:, 2], DIST=v[:, 3] * (1 - .13 * ease_out(f, 2)), TY=v[:, 4], FOV=1,
          ROLL=v[:, 5] * (1 - f * .5))
    near = v[:, 3] < 3.
    q.set(CROWD=np.where(near, 0., q.get("CROWD")), RIG=np.where(near, 0., q.get("RIG")))
    return q


def since(q, times):
    """Beats since the last of these hits, and how many there have been in this scene."""
    ts = np.unique(np.array(list(times) or [-99.], float))
    ts = ts[(ts >= q.b0 * 4 - 1e-6) & (ts < q.b1 * 4)]
    if not len(ts):
        return np.full(len(q.beat), 99.), np.zeros(len(q.beat), int)
    k = np.searchsorted(ts, q.beat, side="right")
    return np.where(k > 0, q.beat - ts[np.maximum(k - 1, 0)], 99.), k


def within(q, rise=1., fall=1.):
    """0 at both ends of the scene, 1 in between, so a move starts and ends level."""
    return ease(q.b / rise) * (1 - ease((q.b - q.n + fall) / fall))


def barrel(s, b0, b1, turns=1., room=.28):
    """The horizon goes all the way round and is level again on the bar line."""
    q = Span(s, b0, b1)
    q.add(ROLL=TAU * turns * ease(q.u))
    q.mul(DIST=1 + room * np.sin(PI * q.u) ** 2)
    q.top(FB=.45 * np.sin(PI * q.u))
    return q


def level(s, b0, b1, room=.55):
    """The picture is taller than wide: the lens opens up while the horizon stands on end."""
    q = Span(s, b0, b1)
    return q.mul(FOV=1 / (1 + room * np.sin(q.get("ROLL")) ** 2))


def clockwork(s, b0, b1, side=1, wide=4.7):
    """The whole world clicks round a quarter turn on every beat."""
    q = Span(s, b0, b1)
    k = np.floor(q.b)
    a = PI / 2 * (k + spring((q.b - k) * 1.9, 7, 6))
    q.add(ROLL=side * a)
    q.set(DIST=lerp(3.5, wide, np.sin(a) ** 2), TY=1.2, PITCH=.08, CX=0, CY=0, FOV=1)
    q.top(CHROMA=4 * np.exp(-(q.b - k) / .25))
    return q


def tilts(s, b0, b1, amp=.30, swing=.35):
    """A crooked horizon that snaps to the other side on every snare."""
    q = Span(s, b0, b1)
    x, k = since(q, s.snares)
    sg = np.where(k % 2 == 0, -1., 1.)
    e = np.where(k > 0, lerp(-sg, sg, spring(x * 1.5, 7, 5.5)), -1.) * within(q, 1., .5)
    q.add(ROLL=amp * e, YAW=swing * e, CX=-.03 * e)
    q.mul(DIST=1 + .10 * within(q, 1., .5))
    return q


def vertigo(s, b0, b1, far=5.6, near=1.60, ty=1.15, size=3.45, back=False):
    """The tree stays the same size while the room stretches away behind it."""
    q = Span(s, b0, b1)
    e = ease(q.u)
    if back:
        e = 1 - e
    d = far * (near / far) ** e * (1 - .05 * q.k)
    q.set(DIST=d, FOV=d / size * (1 + .05 * q.k), TY=ty, PITCH=.06, ROLL=0, CX=0, CY=0)
    return q


def overhead(s, b0, b1, dist=3.9, up=1.22, rise=2.5, fall=1.75):
    """Up over the star until the tree is a wheel of light, then a swoop down that lands on the bar line."""
    q = Span(s, b0, b1)
    e = ease(q.b / rise) * (1 - ease_in((q.b - q.n + fall) / fall, 1.8))
    q.set(PITCH=lerp(q.get("PITCH"), up, e), DIST=lerp(q.get("DIST"), dist, e) * (1 - .05 * q.sn * e), TY=lerp(q.get("TY"), 1.0, e), ROLL=q.get("ROLL") * (1 - e),
          CROWD=np.where(e > .12, 0, q.get("CROWD")), RIG=np.where(e > .12, 0, q.get("RIG")), FLI=q.get("FLI") * (1 - .6 * e))
    q.set(FOV=lerp(q.get("FOV"), 1.22, e), LPAT=np.where(e > .3, 8, q.get("LPAT")), LBR=q.get("LBR") * (1 + .5 * e))
    ring_ = 1 + e[:, None] * (.26 * (1 - LEVEL[None]) - .22 * LEVEL[None] + .14 * q.k[:, None] * np.cos(LEVEL[None] * PI * 3))
    s.T["RAD"][q.sl] *= ring_
    n = np.floor(q.b)
    s.T["ROT"][q.sl] += (e * (n + spring((q.b - n) * 1.5, 7, 5)) * PI / 8)[:, None] * ALT[None]
    s.V["SPIN"][q.sl] += .25 * e
    return q


def worm(s, b0, b1, dist=2.35, pitch=-.42, ty=1.42, yaw=None, turn=.6):
    """From the floor between the presents, looking up at a giant."""
    q = Span(s, b0, b1)
    q.set(PITCH=pitch + .05 * np.sin(q.b * PI / 8), DIST=dist * (1 - .05 * q.k), TY=ty, ROLL=.13 * np.sin(q.b * PI / 8 + .5), FOV=.92, CX=0, CY=0, CROWD=0, RIG=0)
    if yaw is not None:
        q.set(YAW=yaw + turn * q.u)
    return q


def swish(s, bars, side=1):
    """The lens whips off the tree and finds it again, on the beat."""
    for j, b in enumerate(bars):
        q = Span(s, b - .125, b + .25)
        x = q.b - .5
        go, come = ease_in((x + .5) / .5, 2.6), np.exp(-np.maximum(x, 0) / .16)
        q.add(CX=side * (1 if j % 2 == 0 else -1) * np.where(x < 0, -1.6 * go, 1.5 * come), ROLL=.10 * np.where(x < 0, go, -come))
        q.top(FB=.70 * np.where(x < 0, go, come), CHROMA=6 * np.where(x < 0, go, come))
    return s


def pendulum(s, b0, b1, amp=.25):
    """The whole view swings like a bauble on a thread, turning back on every snare."""
    q = Span(s, b0, b1)
    x = np.sin(q.b * PI / 2) * within(q, .8, .8)
    q.add(ROLL=amp * x, CX=-.12 * x, YAW=.28 * x, CY=-.018 * (1 - x * x) * within(q))
    q.mul(DIST=1 + .10 * within(q, .8, .8))
    return q


def upside(s, b0, b1, first=1., last=1.):
    """On the first snare the world turns over and hangs there like a chandelier; on the last it drops back."""
    q = Span(s, b0, b1)
    turn = lambda at: np.where(q.b > at, spring((q.b - at) * 1.35, 6, 5), 0.)
    a = PI * (turn(first) + turn(q.n - last))
    q.add(ROLL=a)
    q.mul(DIST=1 + .25 * np.sin(a) ** 2)
    q.set(CROWD=0, RIG=0)
    q.top(FB=.45 * np.sin(a) ** 2)
    return q


def crash(s, bars, ty=2.30, fov=2.3, hold=.8):
    """A crash zoom at the star on a hit, and straight back out."""
    for b in bars:
        q = Span(s, b, b + (hold + .4) / 4)
        e = (1 - np.exp(-q.sec / .05)) * (1 - ease((q.b - hold) / .4))
        q.set(TY=lerp(q.get("TY"), ty, e), FOV=q.get("FOV") * lerp(1, fov, e))
        q.add(ROLL=.14 * e)
        q.top(FB=.5 * np.exp(-q.sec / .12), CHROMA=5 * np.exp(-q.sec / .12), STARF=1.6 * e)
    return s


def ratchet(s, b0, b1, step=PI / 4, nod=.16, dist=3.3):
    """The orbit only moves when a drum does."""
    q = Span(s, b0, b1)
    x, k = since(q, s.kicks + s.snares)
    e = np.where(k > 0, k - 1 + spring(np.minimum(x, 9) * 1.8, 7, 6), 0.)
    sg = np.where(k % 2 == 0, -1., 1.)
    p = np.where(k > 0, lerp(-sg, sg, spring(np.minimum(x, 9) * 1.8, 6, 6)), -1.) * within(q, .5, .5)
    q.add(YAW=step * e, PITCH=nod * p, ROLL=.07 * p)
    q.set(DIST=dist * (1 - .10 * p), CX=0, CY=0)
    return q


def eight(s, b0, b1, yaw=0., wide=1.05, near=1.95, far=3.8, loops=1.):
    """A figure of eight: close past one side of the tree, out wide, close past the other."""
    q = Span(s, b0, b1)
    p = TAU * q.u * loops
    q.set(YAW=yaw + wide * np.sin(p), DIST=lerp(near, far, .5 + .5 * np.cos(2 * p)), PITCH=.09 + .24 * np.sin(p + .5), ROLL=-.26 * np.sin(p) * np.cos(p) * 2,
          TY=1.18 + .22 * np.sin(p + .5), CX=0, CY=0, FOV=1)
    return q


def through(s, b0, b1, yaw=0., start=3.4):
    """Straight in through the branches, out at the back on a snare, and a whip round to face it again."""
    q = Span(s, b0, b1)
    half = q.n / 2
    u, v = clip(q.b / half), clip((q.b - half) / half)
    a = q.b < half
    p = math.log(1 / 1.62) / math.log((half - 1) / half)                         # passes the trunk one beat before the turn
    d = np.where(a, lerp(start, -.62 * start, u ** p), lerp(.62 * start, start, ease_out(v, 2.4)))
    near = np.exp(-(d / 1.0) ** 2) * a
    q.set(DIST=d, YAW=yaw + np.where(a, 0., PI), PITCH=.03, TY=1.15, ROLL=.5 * np.sin(PI * u) * a, FOV=1 - .12 * near, CX=0, CY=0, CROWD=0, RIG=0)
    q.top(CHUNK=.95 * near, CHSPIN=1.1 * near, FB=.45 * near, CHROMA=4 * near)
    swish(s, [(b0 + b1) / 2])
    return q


# ==================================================================== accents

def big(s, bar, first=3, second=5):
    """The whole picture jumps to giant characters on a hit and snaps back to fine ones."""
    i = s.frame(bar)
    c = IDX["TYPE"]
    s.C[i:i + first, c] = 4
    s.C[i + first:i + first + second, c] = 2
    return s


def collapse(s, b0, b1, deepest=8):
    """Resolution falls away in steps: fine type, large, huge, a handful of letters."""
    levels = [k for k in (2, 4, 8) if k <= deepest]
    for j, k in enumerate(levels):
        q = Span(s, lerp(b0, b1, j / len(levels)), b1)
        q.set(TYPE=k)
    return s


def stutter(s, bars, amp=.10, type_=True, end=None, ring=.55, heat=lambda j: .30):
    """Hard zoom steps on named hits. bars are positions in bars; heat(j): how much the j-th one lights up."""
    for j, b in enumerate(bars):
        q = Span(s, b, bars[j + 1] if j + 1 < len(bars) else end or b + .25)
        sec = q.sec
        q.mul(DIST=max(.35, 1 - amp * (j % 4 + 1)))
        q.add(ROLL=.07 * (1 if j % 2 else -1), BREATH=.16 * np.exp(-sec / .10))
        q.top(CHROMA=6 * np.exp(-sec / .08), HEAT=heat(j) * np.exp(-sec / .12), CHUNK=.16 * np.exp(-sec / .16))
        q.set(LPAT=2, LPH=j)
        q.vel(LPH=0)
        if ring:
            s.ring(b, ring, 2.4, .09)
        s.ripple(b, .35)
        if type_ and j % 2 == 0:
            i = s.frame(b)
            s.C[i:i + 4, IDX["TYPE"]] = 2
    return s


def whip(s, bar, beats=1., turn=PI):
    """A blurred spin that lands on the bar line."""
    q = Span(s, bar - beats / 4, bar)
    x = q.b / beats
    q.add(YAW=turn * (ease_in(x, 2.6) - 1) * (x > 0))
    q.top(FB=.75 * x, GLI=.20 * x ** 2, CHROMA=6 * x ** 2)
    return q


def flare(s, bar, power=1.):
    """A star burst on a hit."""
    q = Span(s, bar, bar + .75)
    q.top(STARF=2.2 * power * np.exp(-q.sec / .22))
    return q


# ==================================================================== when the music stops

def halt(s, bar, a, b=16, how="freeze", side=1, turn=.9, back=0.):
    """From sixteenth a to b of this bar there is no sound, and the world does something about it:
    freeze (time stands still, colour drains, the camera swings on), rewind (it all runs back to `back` bars after the bar line),
    crt (the picture is switched off), hole (it goes down the drain), slash (cut in two), cls (wiped, line by line)."""
    q = Span(s, bar + a / 16, bar + b / 16)
    i0, i1 = q.i0, q.i1
    if i1 - i0 < 2:
        return s
    u = (np.arange(i1 - i0) + .5) / (i1 - i0)
    if how != "hole":
        s.when[i0:i1] = i0
    if how == "freeze":
        e = ease_out(u, 2.)
        q.add(YAW=side * turn * e, ROLL=side * .14 * e, PITCH=.08 * e)
        q.mul(DIST=1 - .20 * e, SAT=1 - .90 * clip(u * 5), EXPO=1 - .20 * clip(u * 5))
        q.set(FB=0, CHROMA=0, GLI=0)
    elif how == "rewind":
        s.when[i0:i1] = np.round(lerp(i0, s.frame(bar + (back or .09)), ease(u) ** .9)).astype(int)
        s.eye[i0:i1] = False
        q.set(GLI=.16, GLSEED=np.floor(u * 7) + bar, FB=.30, CHROMA=3.)
        q.mul(SAT=.55, EXPO=1 - .35 * u)
    elif how == "crt":
        x, y = clip(u / .50), clip((u - .50) / .38)
        q.set(SQY=np.maximum((1 - x) ** 1.8, .004), SQX=np.maximum(1 - ease_in(y, 1.6), .002), FB=0, CHROMA=5 * x, GLI=0)
        q.mul(EXPO=(1 + 1.1 * x) * (1 - clip((u - .90) / .10)))
    elif how == "hole":
        z = np.maximum((1 - clip(u / .92)) ** 1.5, .002)
        q.set(SQX=z, SQY=z, SQR=side * 3.0 * u ** 1.7, SWIRLP=side * 2.6 * u, FB=0)
        q.mul(EXPO=(1 + .8 * u) * (u < .95))
    elif how == "slash":
        q.set(SLASH=.012 + 1.25 * ease_in(u, 2.4), SLASHA=side * .55, FB=0, CHROMA=0)
    elif how == "cls":
        q.set(WIPE=side * clip(u * 1.08, .01, 1.), FB=0)
    return s


def shock(s, bar, power=.8, speed=12., start=0., bars=1.5):
    """The blast runs outwards through the town, and every house it reaches jumps with all its lights on."""
    q = Span(s, bar, min(bar + bars, s.b1))
    return q.set(SHOCKR=start + speed * q.sec, SHOCKA=power * np.exp(-q.sec / .60))


def fold(s, b0, b1, beats=1.5, away=1.5, turn=0., at=0.):
    """The town folds over: another one comes down out of the sky, upside down, until the two meet in the middle."""
    q = Span(s, b0, b1)
    e = spring(q.b / beats * .9, 5.5, 4.5) * (1 - ease_in((q.b - q.n + away) / away, 2.)) if away else spring(q.b / beats * .9, 5.5, 4.5)
    return q.set(FOLDV=lerp(-2.4, at, e), FOLDR=turn * ease(q.u))


# ==================================================================== the big moments

def boom(s, bar, hold=4., back=4., amp=1.6, seed=0, flash=1., to=None, frm="tree", spin=2.2, slam=True, big_type=True, ringed=0.):
    """Blow the thing apart on `bar`; pull it back together after `hold` beats, over `back` beats."""
    q = Span(s, bar, min(bar + (hold + back) / 4, s.b1))
    sec = q.sec
    out = amp * (1 - np.exp(-sec / .15)) + .10 * amp * sec
    ret = 1 - ease((q.b - hold) / max(back, 1e-3)) ** .85 if back else 1.
    q.top(CHUNK=out * ret * (1 - .6 * ringed), CHSPIN=spin * ((1 - np.exp(-sec / .5)) + .6 * sec) * ret, RAD=.05 * out * ret, RING=ringed * out * ret, FOG=.05 + .12 * clip(out * ret), TREEL=.85 + .75 * clip(out * ret))
    calm_ = 1 - clip(out * ret)
    q.mul(SNOW=calm_, FLI=calm_, REFL=calm_, LG=1 + .5 * (1 - calm_))
    q.set(CHSEED=seed)
    if to is not None:
        q.set(SHA=s.ids[frm], SHB=s.ids[to], MIX=ease((q.b - .30 * hold) / (hold * .75)), MSWIRL=1.2, MBULGE=0)
    j = Span(s, bar, bar + 2)
    sec = j.sec
    j.top(HEAT=.72 * np.exp(-sec / .30), SPARK=(sec < 1.9) * 1., CHROMA=8 * np.exp(-sec / .13), GLI=.25 * np.exp(-sec / .10),
          ANSI=.85 * np.exp(-sec / .22), FLASH=.14 * flash * np.exp(-sec / .06), FB=.78 * np.exp(-sec / .7))
    j.set(SPARKT=sec, FBZ=.035 * np.exp(-sec / .5))
    j.mul(EXPO=1 - .25 * np.exp(-sec / .10))
    if big_type:
        big(s, bar)
    s.ring(bar, 1.25, 2.9, .17); s.ring(bar + .125, .75, 2.4, .12)
    s.ripple(bar, .60); s.ripple(bar + .25, .35)
    if slam and back > 0:
        s.ring(bar + (hold + back) / 4, .7, 2.2, .10)
        s.ripple(bar + (hold + back) / 4, .35)
    return q


def implode(s, b0, b1, gap=1., amount=.985, yaw=(0, 1.6), dist=(3.5, 1.5), pitch=None, ty=None, shape="tree", lpow=2.4, swirl=5., deepest=8):
    """Suck everything into a point, faster and faster, then hold the breath for `gap` beats."""
    q = Span(s, b0, b1)
    x = clip(q.b / max(q.n - gap, .5)) if q.n - gap > .01 else np.ones(len(q.b))
    hold = clip((q.b - (q.n - gap)) / max(gap, 1e-3))
    held = (q.b >= q.n - gap) * 1. if gap else np.zeros(len(q.b))
    q.reset()
    q.set(SHA=s.ids[shape], SHB=s.ids[shape], MIX=0)
    q.set(IMP=amount * x ** lpow, IMPSW=swirl * x, DIST=lerp(*dist, x ** 1.7), YAW=lerp(*yaw, x ** 1.4),
          FOV=1 + .45 * x ** 2, JIT=.030 * x ** 2, FB=.80 * x, FBZ=-.030 * x, FBR=.020 * x)
    if pitch:
        q.set(PITCH=lerp(*pitch, ease(x)))
    if ty:
        q.set(TY=lerp(*ty, ease(x)))
    q.set(ROLL=.35 * x ** 2.5, CX=.012 * x ** 2 * np.sin(q.t * 83), CY=.014 * x ** 2 * np.sin(q.t * 71))
    q.top(HEAT=.85 * x ** 3, CHROMA=3.5 * x ** 3)
    q.set(LPAT=1, SAT=1 + .2 * x)
    q.vel(LPH=.5 * 2. ** (3.2 * x), BGPH=.3 + 1.8 * x ** 2, SNOWPH=-.6 * x, SPIN=.1 + 1.4 * x ** 2)
    tiny = 1 - .24 * held
    q.set(SCALE=tiny, LIFT=1.10 * (1 - tiny), TREEL=.85 + .5 * held, HEAT=np.maximum(q.get("HEAT"), .95 * held), FLI=q.get("FLI") * (1 - held), REFL=q.get("REFL") * (1 - held),
          SNOW=q.get("SNOW") * (1 - held), STARF=.5 * (1 - held) + (.9 + .5 * np.sin(q.t * 40)) * held)
    q.set(CX=q.get("CX") * (1 - held), CY=q.get("CY") * (1 - held) - .016 * held, TY=q.get("TY") * (1 - held) + 1.10 * held, ROLL=q.get("ROLL") * (1 - held),
          EXPO=1 + .9 * held, IMP=np.where(held > 0, 1., q.get("IMP")))
    if s.mode == "rave":
        q.set(CROWD=1 - ease(x * 1.5), RIG=1 - ease(x * 1.2))
    if gap and deepest:
        collapse(s, b1 - gap / 4, b1, deepest)
    return q


def core(s, b0, b1, deepest=8):
    """Everything as one white-hot point, held for a breath before a drop."""
    return implode(s, b0, b1, (b1 - b0) * 4 - .001, yaw=(0, 0), dist=(2., 1.5), deepest=deepest)


def bloom(s, bar, frm, to, beats=2., swirl=4.5, bulge=.9):
    """One shape opens into another on a hit. Nothing breaks: it swirls out wide and lands as something new."""
    q = Span(s, bar, bar + beats / 4)
    q.set(SHA=s.ids[frm], SHB=s.ids[to], MIX=ease_out(q.u, 1.7), MSWIRL=swirl, MBULGE=bulge, MSTAG=.45)
    j = Span(s, bar, min(bar + 1.5, s.b1))
    j.top(SPARK=(j.sec < 1.9) * 1., CHROMA=5 * np.exp(-j.sec / .14), FB=.60 * np.exp(-j.sec / .5), HEAT=.30 * np.exp(-j.sec / .25))
    j.set(SPARKT=j.sec, FBZ=.03 * np.exp(-j.sec / .5))
    s.ring(bar, 1.1, 2.8, .15); s.ring(bar + .125, .6, 2.4, .12)
    s.ripple(bar, .60); s.ripple(bar + .25, .35)
    return q


def morph(q, a, b, beats=2., swirl=2.5, bulge=.25, at=0.):
    s = q.s
    q.set(SHA=s.ids[a], SHB=s.ids[b], MIX=clip((q.b - at) / beats), MSWIRL=swirl, MBULGE=bulge)
    if q.turn:
        q.turn[1] = beats                             # turn while it changes, not before
    return q


def hold(q, name):
    q.set(SHA=q.s.ids[name], SHB=q.s.ids[name], MIX=0)
    return q


# ==================================================================== set pieces (the body, not the camera)

def base(s, b0, b1, lights=2):
    """A clean stretch with the room switched on if this is the rave cut."""
    q = Span(s, b0, b1)
    q.reset()
    q.set(LPAT=lights)
    q.vel(LPH=2.)
    if s.mode == "rave":
        q.set(CROWD=1., RIG=1., ARMS=.8, JUMP=1.)
    return q


def punch(s, b0, b1, shell=.20, breath=.13):
    """The bread and butter: kick swells it, snare knocks the needles off for a moment."""
    q = base(s, b0, b1)
    q.add(BREATH=breath * q.k * (1 - .3 * q.k), STRETCH=-.10 * q.K + .12 * q.S)
    q.top(RAD=shell * q.sn * (1 - q.sn) * 3.6, CHUNK=.12 * q.sn)
    q.set(TWIST=.55 * q.dir * q.sn, CHROMA=3.2 * q.S)
    q.vel(SPIN=.16)
    for b in np.arange(b0, b1 - 1e-6):
        s.ring(b + .75, .35, 2.4, .08); s.ripple(b, .30)
    return q.knock()


def gulp(s, b0, b1, amp=.34, pop=.42):
    """It breathes in hard before every snare and pops on it."""
    q = base(s, b0, b1, 6)
    f = ((q.b - 1) / 2) % 1
    x = clip((f - .55) / .45)
    sec = f * 2 * s.spb
    q.set(IMP=amp * x ** 2, IMPSW=1.6 * x, CHUNK=pop * np.exp(-sec / .20) * (1 - np.exp(-sec / .02)), CHSEED=np.floor((q.b - 1) / 2) % 4,
          RAD=.20 * np.exp(-sec / .22) * (1 - np.exp(-sec / .02)), LLEVEL=.35 + 1.1 * np.exp(-sec / .25), HEAT=.45 * np.exp(-sec / .12), CHROMA=5 * np.exp(-sec / .09))
    for b in np.arange(b0, b1 - 1e-6, .5):
        s.ring(b + .25, .75, 2.6, .11); s.ripple(b + .25, .40)
    q.vel(SPIN=.10)
    return q.knock(.10, .03)


def slicer(s, b0, b1, amp=.50):
    """Tiers slide apart like drawers, snapping sides on every beat."""
    q = base(s, b0, b1)
    k = np.floor(q.b)
    f = q.b - k
    sign = np.where(k % 2 == 0, 1., -1.)
    x = np.stack([lerp(-sign, sign, spring((f - LEVEL[j] * .12) * 1.6, 8, 5.5)) for j in range(TIERS)], 1)
    q.tier("DX", x * ALT[None] * amp * (.75 + .5 * q.k[:, None]))
    q.tier("ROT", ((k + ease(f * 2)) * PI / 4)[:, None] * ALT[None])
    q.set(CHROMA=5 * q.S, GLI=.08 * q.S)
    return q.knock(.05)


def twister(s, b0, b1, turns=1.0):
    """The whole tree wrings itself, tier after tier, and snaps back on the snare."""
    q = base(s, b0, b1)
    b = q.b / 2
    k, f = np.floor(b), b % 1
    sg = np.where(k % 2 == 0, 1., -1.)
    q.tier("ROT", np.stack([k * PI + PI * spring((f - .10 * LEVEL[j]) * 1.35, 7, 5) for j in range(TIERS)], 1) * turns)
    q.set(TWIST=sg * 1.9 * np.sin(PI * clip(f * 1.4)) * turns, WAVE=.10 * q.k, FB=.40)
    q.add(BREATH=.08 * q.k)
    return q.knock()


def accordion(s, b0, b1, amp=.34):
    """Tiers fly up and stack back down."""
    q = base(s, b0, b1)
    f = q.b % 2
    up = np.sin(PI * clip(f)) ** .8 * (f < 1) + .45 * np.sin(PI * clip(f - 1)) ** .8 * (f >= 1)
    q.tier("DY", up[:, None] * amp * (LEVEL[None] * 2.0 + .05))
    q.tier("ROT", (np.floor(q.b / 2) * PI / 2 + ease(clip(f / 1.2)) * PI / 2)[:, None] * ALT[None])
    q.tier("RAD", 1 - .22 * up[:, None] * (1 - LEVEL[None]))
    q.add(STRETCH=-.10 * q.K)
    return q.knock(.05)


def equal(s, b0, b1, amount=1.15):
    """The tree is the spectrum analyser: every tier rides its own band."""
    q = base(s, b0, b1, 7)
    bands = np.stack([q.spec[:, a:b].mean(1) for a, b in ((0, 3), (3, 7), (7, 11), (11, 15), (15, 20), (20, 25), (25, 32))], 1)
    q.tier("RAD", .52 + amount * bands ** 1.3)
    q.tier("ROT", np.cumsum(bands * .035 * 60 / s.fps, 0) * ALT[None])
    q.tier("DY", .10 * (bands - .4))
    q.set(STRETCH=.06 * q.S)
    return q.knock(.05)


def orbitals(s, b0, b1, amp=.95):
    """Baubles leave the tree and circle it like planets."""
    q = base(s, b0, b1, 1)
    e = ease(q.b / 2) * (1 - ease((q.b - q.n + 1.5) / 1.5))
    q.set(ORB=amp * e * (1 + .18 * q.k), UNSP=.55 * e, OSC=1 + .55 * e * (1 + .35 * q.S), OGLOW=.25 + .6 * q.S)
    q.vel(ORBPH=1.15, UNPH=.65, SPIN=.12, LPH=1.)
    q.add(BREATH=.08 * q.k)
    return q.knock()


def dance(s, b0, b1, amp=.15):
    """It bends like something made of rubber, one side per beat."""
    q = base(s, b0, b1)
    k = np.floor(q.b)
    f = q.b - k
    sign = np.where(k % 2 == 0, 1., -1.)
    x = lerp(-sign, sign, spring(f * 1.7, 7.5, 5))
    q.set(BEND=amp * x, WAVE=.09 * q.k + .03, STRETCH=.16 * np.sin(PI * clip(f * 1.2)) - .14 * np.exp(-f * 8), TWIST=.5 * x)
    q.vel(WAVEPH=2.5, SPIN=.10)
    return q.knock(.05, .015)


def stomp(s, b0, b1, hop=.28):
    """It jumps on every beat, turns in the air, and the floor feels it."""
    q = base(s, b0, b1)
    n = np.floor(q.b)
    f = q.b - n
    up = np.sin(PI * clip(f * 1.12)) * (f < .893)
    high = np.where(n % 4 == 3, 1.35, 1.)
    q.set(LIFT=hop * high * up, STRETCH=.15 * up - .19 * np.exp(-f * 9), ROCK=.09 * np.sin(q.b * PI))
    q.add(BREATH=.13 * np.exp(-f * 9))
    q.tier("ROT", np.repeat(((n + ease(f * 1.12)) * PI / 2)[:, None], TIERS, 1))
    q.vel(SPIN=0.)
    for b in np.arange(b0, b1 - 1e-6, .25):
        s.ripple(b, .45)
    q.knock(.05)
    q.add(CY=.012 * np.exp(-f * 10) * np.cos(f * 40))
    return q


def top(s, b0, b1, lean=.34, speed=1.15):
    """A spinning top: it leans, wobbles round, throws its tinsel out, and stands straight again on the bar line."""
    q = base(s, b0, b1, 1)
    e = within(q, 1., 1.5)
    q.set(ROCK=lean * e * np.sin(q.b * PI / 2), UNSP=.42 * e * (1 + .3 * q.k), WAVE=.05 * q.k)
    q.add(PITCH=.16 * e * np.cos(q.b * PI / 2), BREATH=.10 * q.k)
    q.tier("RAD", 1 + .20 * e[:, None] * (1 - LEVEL[None]))
    q.vel(SPIN=speed, UNPH=.6, LPH=1.)
    return q.knock(.05)


def voxel(s, b0, b1, size=.15):
    """Blocks. Real ANSI ones."""
    q = base(s, b0, b1)
    f = q.b % 1
    v = np.round(size * (.45 + 1.1 * np.exp(-f * 3.2)) / .015) * .015
    q.set(VOX=np.maximum(v, .03), ANSI=1., SAT=1.25, FLI=0, REFL=.12, STRETCH=.16 * q.S - .14 * q.K, JIT=0)
    q.add(BREATH=.10 * q.k)
    q.vel(SPIN=.22)
    return q.knock()


def hologram(s, b0, b1, thick=.26, rings=17, speed=.5):
    """Only rings of light are left, climbing the tree."""
    q = base(s, b0, b1, 3)
    q.set(SLW=clip(thick + .55 * q.sn), SLN=rings, TREEL=1.5, SAT=1.2, RAD=.05 + .16 * q.k, LBR=1.6 + .8 * q.S)
    q.vel(SLPH=speed, SPIN=.20, LPH=.5)
    q.tier("ROT", (np.floor(q.b) + spring((q.b % 1) * 1.5, 7, 5))[:, None] * PI / 8 * ALT[None])
    return q.knock()


def bombs(s, b0, b1, amp=1.05, every=4):
    """Detonate, hang, slam back. Every bar."""
    q = base(s, b0, b1)
    f = q.b % every
    sec = f * s.spb
    out = (1 - np.exp(-sec / .11)) * (1 - ease((f - every * .42) / (every * .52)) ** .9)
    q.set(CHUNK=amp * out, CHSPIN=2.2 * out, RAD=.05 * amp * out, FOG=.05 + .12 * out, TREEL=.85 + .75 * out, SNOW=.35 * (1 - out), FLI=.10 * (1 - clip(out)), REFL=.30 * (1 - clip(out)), HEAT=.95 * np.exp(-sec / .22), CHSEED=np.floor(q.b / every) % 4,
          SPARK=(sec < 1.2) * .8, SPARKT=sec, CHROMA=6 * np.exp(-sec / .10), FB=.62 * np.exp(-sec / .4), FBZ=.03, ANSI=.55 * np.exp(-sec / .16))
    q.top(FLASH=.22 * np.exp(-sec / .05))
    for b in np.arange(b0, b1 - 1e-6, every / 4):
        s.ring(b, .95, 2.7, .13); s.ripple(b, .45)
    q.vel(SPIN=.15)
    return q.knock(.05)


def bullet(s, b0, b1, amp=1.15, on=4., cycle=8., sweep=PI, yaw=0., camera=True):
    """Blow up, stop time, swing around the frozen debris, run it backwards."""
    q = base(s, b0, b1)
    f = q.b % cycle
    k = np.floor(q.b / cycle)
    sec = f * s.spb
    burst = 1 - np.exp(-sec / .12)
    fz = clip((f - on * .30) / (cycle - on * .30 - 1.4))                       # the frozen stretch
    ret = 1 - ease((f - (cycle - 1.3)) / 1.3)
    q.set(CHUNK=amp * burst * ret * (1 + .05 * fz), CHSPIN=1.7 * burst * ret, RAD=.05 * amp * burst * ret, FOG=.05 + .12 * burst * ret, TREEL=.85 + .75 * burst * ret, FLI=.10 * (1 - burst * ret), REFL=.30 * (1 - burst * ret), CHSEED=k % 4,
          HEAT=.95 * np.exp(-sec / .25), SPARK=(sec < 1.) * .7, SPARKT=np.minimum(sec, .35 + .06 * sec), SNOW=.15, CHROMA=5 * np.exp(-sec / .12))
    if camera:
        q.set(YAW=yaw + k * sweep + sweep * ease(fz), PITCH=.10 + .30 * np.sin(PI * fz), DIST=3.3 - 1.1 * np.sin(PI * fz), TY=1.15, ROLL=.14 * np.sin(PI * fz))
    q.top(FLASH=.22 * np.exp(-sec / .05), ANSI=.5 * np.exp(-sec / .16))
    q.vel(SNOWPH=np.where((fz > 0) & (ret > .99), .004, .12), SPIN=np.where(fz > 0, 0., .1), ORBPH=.0)
    if s.mode == "rave":
        q.set(CROWD=0)
    for b in np.arange(b0, b1 - 1e-6, cycle / 4):
        s.ring(b, 1., 2.8, .14); s.ripple(b, .5)
        s.ring(b + cycle / 4, .6, 2.2, .1)
    return q


def lasso(s, b0, b1, amp=1.1):
    """Tinsel and lights unwind and whirl around."""
    q = base(s, b0, b1, 1)
    e = np.sin(PI * q.u) ** .6
    q.set(UNSP=amp * e * (1 + .15 * q.k), LBR=1.5 + .4 * q.H)
    q.vel(UNPH=.9, LPH=.8, SPIN=-.08)
    return q


GROVE = [(-1.65, -1.5), (1.7, -1.6), (-.85, -3.1), (1.0, -3.2), (-2.9, -3.4), (3.0, -3.5), (0., -4.8), (-2.0, -5.2), (2.1, -5.4), (-4.0, -5.6), (4.1, -5.8)]


def forest(s, b0, b1, hop=.42):
    """Everyone gets a tree, and they all dance."""
    q = base(s, b0, b1)
    q.set(RIG=0)
    f, g = q.b % 1, (q.b + .5) % 1

    def jump(x):
        return np.sin(PI * clip(x * 1.15)) * (x < .87)
    q.set(LIFT=hop * jump(f), STRETCH=.16 * jump(f) - .16 * np.exp(-f * 9), ROCK=.13 * np.sin(q.b * PI))
    q.add(BREATH=.10 * np.exp(-f * 9))
    q.vel(SPIN=.25)
    lift2, st2, rock2 = hop * jump(g), .16 * jump(g) - .16 * np.exp(-g * 9), -.13 * np.sin(q.b * PI)
    i0 = q.i0

    def fn(i, C):
        d = C.copy()
        j = i - i0
        d[IDX["LIFT"]], d[IDX["STRETCH"]], d[IDX["ROCK"]] = lift2[j], st2[j], rock2[j]
        yaw = float(C[IDX["YAW"]])
        c, w = math.cos(yaw), math.sin(yaw)
        T = [s.T[k][i] for k in ("RAD", "DX", "DY", "ROT")]
        rows = [(0, 0, 1, 1., 0)]
        for m, (x, z) in enumerate(GROVE):
            far = -z
            rows.append((c * x - w * z, w * x + c * z, 3 if far < 2 else 5 if far < 4 else 8, max(.45, 1 - far * .09), 1 if m % 2 == 0 else 0))
        return dict(copies=rows, alt=(d, *T))
    q.extra(fn)
    return q.knock(.04)


def calm(s, b0, b1, light=.45, snow=.5):
    """Nobody touches anything: snow, breath, a few lights."""
    q = base(s, b0, b1, 0)
    br = .5 - .5 * np.cos(q.beat * PI / 4)
    q.set(TREEL=light + .35 * q.lead, LBR=.55 + .9 * q.lead + .4 * br, LG=.22 + .30 * br, SNOW=snow, BREATH=.075 * br, RAD=.030 * br, STARF=.25 + .5 * br, CROWD=0, RIG=0)
    q.vel(SPIN=.04, LPH=.12, BGPH=.06, SNOWPH=.055)
    return q


def grow(q, frm=0., to=1.):
    """Rise out of the ground behind a line of light."""
    g = lerp(frm, to, ease(q.u))
    q.set(GROW=g, SCAN=np.where(g < .995, g * 2.5, -9), SCANW=.09, LPAT=5, LLEVEL=g * 1.05, LBR=1.5)
    return q


def gather(s, b0, b1, amp=1.25, seed=1, spin=2.4):
    """A frozen cloud of pieces drifts home and clicks together on the last bar line."""
    q = calm(s, b0, b1, .75)
    x = q.u
    e = 1 - ease_in(x, 2.4)
    q.set(CHUNK=amp * e, CHSPIN=spin * e + .15 * q.sec * e, RAD=.05 * amp * e, FOG=.05 + .12 * clip(e), TREEL=.80 + .75 * clip(e), SNOW=.35 * (1 - clip(e)), FLI=.10 * (1 - clip(e)), REFL=.30 * (1 - clip(e)), CHSEED=seed, LBR=1.2 + .5 * q.lead, LG=.35)
    q.vel(SPIN=.05 + .10 * x, SNOWPH=.05 + .15 * x)
    s.ring(b1, .8, 2.4, .12); s.ripple(b1, .5)
    return q


def slam(s, b0, b1, amp=1.8, seed=1, spin=3.):
    """No introduction: the pieces are already in the air and lock together on b1."""
    q = base(s, b0, b1)
    pieces(q, amp * (1 - ease_in(q.u, 2.2)), spin * (1 - ease_in(q.u, 2.2)), seed)
    s.ring(b1, 1., 2.6, .14); s.ripple(b1, .5)
    return q


def roll_in(s, b0, b1, hits, amp=1.8, seed=1, spin=3.):
    """The pieces jump closer on every hit of a drum roll until the tree stands."""
    q = base(s, b0, b1)
    e = np.ones(len(q.b))
    for j, h in enumerate(hits):
        x = q.beat - h * 4
        e = np.where(x >= 0, 1 - (j + 1 - np.exp(-np.maximum(x, 0) / .06)) / len(hits), e)
        s.ring(h, .45, 2.4, .09)
        near = (x >= 0) * np.exp(-np.maximum(x, 0) / .10)
        q.top(CHROMA=5 * near, HEAT=.22 * near)
    pieces(q, amp * e, spin * e, seed)
    return q


def pieces(q, out, spin, seed):
    """The tree in pieces, `out` from its place, with the room dark while they fly."""
    e = clip(out)
    q.set(CHUNK=out, CHSPIN=spin, RAD=.05 * out, FOG=.05 + .12 * e, TREEL=.85 + .75 * e, SNOW=.35 * (1 - e), FLI=.10 * (1 - e), REFL=.30 * (1 - e), CHSEED=seed)
    return q


# ==================================================================== pieces that own the camera

def tunnel(s, b0, b1, rings=2., bend=.55, wide=1.0, pitch=.55, spin=.10, roll=.10):
    """Fly through an endless line of wreaths, `rings` of them per beat, in time."""
    q = Span(s, b0, b1)
    q.reset()
    q.set(TUN=1, FLI=0, REFL=0, SNOW=0, SPARK=0, CROWD=0, RIG=0, STARF=0, TUNW=pitch, TUNB=bend * ease(q.b / 4), TUNR=wide * (1 + .10 * q.k),
          FOV=1 + .22 * q.S, ROLL=0, CX=0, CY=.015, OGLOW=.10 + .4 * q.S, CHROMA=3 * q.S, EXPO=.95)
    v = rings * pitch
    q.vel(TUNPH=v * (1 + .55 * (q.K - .25)), TUNSP=spin * (1 + 5 * q.S))
    q.add(ROLL=roll * (q.b * .5 + .8 * q.dir * q.sn))
    return q


def kaleido(s, b0, b1, n=6, zoom=(.9, .62)):
    """Fold the tree into a turning flower."""
    q = base(s, b0, b1, 8)
    q.set(CROWD=0, RIG=0, KAL=n, KZOOM=lerp(*zoom, ease(q.u)) * (1 - .10 * q.sn), FB=.50, FBZ=.02, DIST=2.7, PITCH=.05, TY=1.12, CY=.015,
          YAW=.2 * q.bar, FLI=0, REFL=0, SNOW=0, CHROMA=3 * q.S, ROLL=0)
    q.set(KROT=PI / 16 * q.b + PI / 8 * np.floor(q.b / 4) + .25 * q.dir * q.sn)
    q.add(BREATH=.12 * q.k, TWIST=.8 * np.sin(q.b * PI / 4))
    q.vel(SPIN=.5, LPH=.5)
    q.tier("ROT", (q.b[:, None] * PI / 8) * ALT[None])
    return q


def mirrors(s, b0, b1, reach=3.4):
    """Pull back and find the room was one of many."""
    q = base(s, b0, b1)
    q.set(CROWD=0, RIG=0)
    k = np.floor(q.bar / 2)
    f = (q.bar / 2) % 1
    z = 1 + (reach - 1) * ease_in(f * 1.05, 1.6) * (1 - ease((f - .94) / .06))
    q.set(TILE=z, CHROMA=4 * q.S, YAW=.5 * f + k, ROLL=.20 * f * np.where(k % 2 == 0, 1, -1))
    q.add(BREATH=.12 * q.k)
    q.tier("ROT", (spring((q.b % 1) * 1.5, 7, 5)[:, None] + np.floor(q.b)[:, None]) * PI / 4 * ALT[None])
    return q.knock(.04)


def mandala(s, b0, b1, dist=(3.4, 2.0), n=8):
    """Straight down from above, the tiers turn against each other like a rose window."""
    q = base(s, b0, b1, 8)
    q.set(KAL=n, KZOOM=1., KROT=q.b * PI / 24, CY=.015, SNOW=0)
    q.set(CROWD=0, RIG=0, PITCH=1.50, TY=1.0, DIST=lerp(*dist, ease(q.u)) * (1 - .06 * q.sn), YAW=q.b * PI / 32, FLI=0, FB=.35, FBR=.03, FBZ=.015,
          ROLL=q.b * PI / 16)
    f = q.b % 1
    st = np.floor(q.b) + spring(f * 1.5, 7, 5)
    q.tier("ROT", st[:, None] * PI / 8 * ALT[None] * (1 + .5 * LEVEL[None]))
    q.tier("RAD", 1 + .22 * q.k[:, None] * np.cos(LEVEL[None] * PI * 2) + .10 * q.S[:, None])
    q.set(UNSP=.35 + .35 * np.sin(q.b * PI / 4) ** 2)
    q.vel(UNPH=.5, LPH=.6)
    return q


def dive(s, b0, b1, period=4., gap=5.2, blow=1.5, wob=.16):
    """Fly straight through an endless line of trees, each one bursting as the lens goes in."""
    q = base(s, b0, b1, 9)
    ph = q.b / period
    f = ph % 1
    g = f - .115 * np.sin(TAU * f)                       # slow approach, fast pass; the hit is on the one
    z = gap * (.5 - ((g + .5) % 1))
    near = np.exp(-(z / .95) ** 2)
    q.set(CROWD=0, RIG=0, DIST=z, PITCH=.02, TY=1.10 + .12 * np.sin(q.b * PI / 8), YAW=0, FOV=.92 + .15 * near, SNOW=.6,
          ROLL=.45 * np.sin(q.b * PI / 8) + .05 * q.dir * q.sn, CX=wob * .4 * np.sin(q.b * PI / 8))
    q.set(CHUNK=blow * np.exp(-np.maximum(z + .1, 0) * 1.7) * (z < 2.0), CHSPIN=2.0 * near, HEAT=.18 * near, FB=.55 * near + .2, FBZ=.05 * near, CHROMA=5 * near)
    q.vel(SPIN=.35, LPH=1., BGPH=.5, FLPH=.3)
    names = [IDX[n] for n in ("CHUNK", "CHSPIN", "RAD", "HEAT")]

    def fn(i, C):
        d = C.copy()
        d[names] = 0
        T = [s.T[k][i] for k in ("RAD", "DX", "DY", "ROT")]
        return dict(copies=[(0, 0, 1, 1., 0), (0, -gap, 2, .95, 1), (0, -2 * gap, 5, .75, 1), (0, -3 * gap, 9, .5, 1)], alt=(d, *T))
    q.extra(fn)
    return q


# ==================================================================== what happens to the letters

def shed(s, b0, b1, floor=1560., home=1., to=False, tall=400.):
    """Every letter lets go on b0, drops and heaps up. Kicks make the heap hop; on each snare the letters leap
    a little further back towards the tree they were, until over the last `home` beats they make it.
    to: they get up as whatever picture stands on b1, not as the one they fell from."""
    q = base(s, b0, b1, 2)
    q.set(TREEL=0, AMB=0, LG=0, RIM=0, FLI=0, REFL=0, SNOW=0, CROWD=0, RIG=0, OSC=0, OGLOW=0, STARL=0, STARF=0, CHROMA=0, BREATH=0, STRETCH=0, CONE=0,
          LBR=.22 + .55 * q.K + .95 * q.S, BLOOM=.7)
    q.vel(SPIN=0., LPH=0., SNOWPH=0.)
    q.set(LPH=np.floor(q.b * 2))
    for n in ("YAW", "PITCH", "DIST", "TY", "ROLL", "FOV", "CX", "CY"):        # the camera holds its breath
        c = IDX[n]
        s.C[q.sl, c] = s.C[max(q.i0 - 1, 0), c]
    a, b = b0 * 4, b1 * 4
    kicks = sorted({k - a for k in s.kicks if a + 1. < k < b - home + 1e-6})
    snares = sorted({k - a for k in s.snares if a + 2. < k < b - home - .01})
    hits = np.array(kicks + snares or [-9.], np.float32)
    hop = np.array([.55] * len(kicks) + [0.] * len(snares) or [0.], np.float32)
    leap = np.array([0.] * len(kicks) + [lerp(.55, 1., (j + 1) / len(snares)) for j in range(len(snares))] or [0.], np.float32)
    back = clip((q.b - (q.n - home)) / home)
    i0, i1 = q.i0, q.i1 if to else None
    floor = floor + (330. if BIG else 0.), tall                               # they land at the very bottom of the screen
    q.extra(lambda i, C: dict(shed=(i0, i1, floor, float(q.b[i - i0]), float(back[i - i0]), hits, hop, leap)))
    s.ring(b1, 1., 2.6, .14); s.ripple(b1, .5)
    return q


def inside(s, b0, levels, letters="*8&A", turn=.35, step_=.55, focus=0., light=1.):
    """Dive into a letter, find it is made of tiny trees, fly into one of them; again. levels: bars each dive takes.
    The zoom lurches forward on every beat. focus: how far the other letters step back, light: how bright it is while
    they fly past (one number, or one for every dive)."""
    b1 = b0 + sum(levels)
    q = base(s, b0, b1, 8)
    focus, light = (np.broadcast_to(np.array(v, float), len(levels)) for v in (focus, light))
    edges = b0 + np.concatenate([[0], np.cumsum(levels)])
    bar = q.beat / 4
    j = np.clip(np.searchsorted(edges, bar, side="right") - 1, 0, len(levels) - 1)
    beats = np.array(levels, float)[j] * 4
    b = clip((bar - edges[j]) * 4, 0, beats)
    k = np.floor(b)
    f = clip(lerp(b, k + ease_out(b - k, 3.2), step_) / beats)
    z = clip(f - .075 * np.sin(TAU * f))                                       # lingers on the tree at every bar line
    if s.mode != "rave":
        q.set(FLI=0, REFL=0)
    q.set(YAW=.35 * q.bar, PITCH=.08, DIST=3.5, TY=1.16, ROLL=0, FOV=1, CX=0, CY=.0, SNOW=0, LBR=1.3 + .5 * q.S, TREEL=.95 + .3 * q.S)
    q.add(BREATH=.09 * q.k)
    q.vel(SPIN=.15, LPH=.5)
    u = clip(b / beats)
    roll = turn * np.sin(TAU * u) * np.where(j % 2 == 0, 1, -1)
    q.top(CHROMA=2.5 * q.S)
    i0 = q.i0
    dim = 1 - (1 - light[j]) * np.minimum(1., 1.6 * np.sin(PI * z))
    q.extra(lambda i, C: dict(inside=(float(z[i - i0]), letters[int(j[i - i0]) % len(letters)], float(roll[i - i0]), float(dim[i - i0]), float(focus[j[i - i0]]))))
    return q


def spell(s, b0, name, scene, turn=.10, land=.535, drift=.050):
    """One bar per letter. On the kick the lens falls into a letter of the name; it lands on the snare; on the next snare
    it flies on, into one of the tiny pictures the letter is made of. scene(s, b0, b1) sets what those pictures show."""
    b1 = b0 + len(name)
    q = scene(s, b0, b1)
    j = np.clip(np.floor(q.bar + 1e-9).astype(int), 0, len(name) - 1)
    b = clip(q.bar - j) * 4
    z = land * ease(b) + drift * clip((b - .9) / 2.1) + (1 - land - drift) * ease(b - 3) ** 1.15
    roll = turn * np.where(j % 2 == 0, 1, -1) * np.sin(PI * clip(b / 4))
    q.top(CHROMA=2. * q.S)
    i0 = q.i0
    q.extra(lambda i, C: dict(inside=(float(z[i - i0]), name[int(j[i - i0])], float(roll[i - i0]), 1., 1.)))
    return q


def lubdub(b, period=2.):
    """The two knocks of a heart, `period` beats apart. b: beats."""
    f = b % period
    return np.exp(-f / .22) * (1 - np.exp(-f / .03)) + .75 * np.where(f > .62, np.exp(-np.maximum(f - .62, 0) / .26) * (1 - np.exp(-np.maximum(f - .62, 0) / .03)), 0)


# ==================================================================== what the tree turns into

def pose(s, b0, b1, name, kick=.35, snare=.0, spin=.0, crowd=True):
    """A held shape that pumps with the drums."""
    q = base(s, b0, b1)
    hold(q, name)
    q.set(PUMP=kick * q.k + snare * q.sn, BREATH=.03 * q.K, STRETCH=-.05 * q.K + .06 * q.S, CHROMA=3 * q.S, TREEL=.85 + .30 * q.S)
    q.vel(SPIN=spin)
    if not crowd:
        q.set(CROWD=0, RIG=0)
    return q.front().knock(.06)


FLAKE = [(r, 0., 1.) for r in np.linspace(.10, 1., 13)] + [(b + l * .5, sd * l * .866, .8) for b, m in ((.34, .20), (.56, .30), (.78, .20)) for l in np.linspace(.07, m, 4) for sd in (-1, 1)]


def flakeworks(t, x, y, z, size, seed, cols):
    """A firework that opens as a snowflake. t: seconds since it went off. Returns thin bright lines."""
    if t < 0 or t > 1.9:
        return [], []
    rng = np.random.default_rng(seed)
    turn, seg, col = rng.random() * TAU, [], []
    grow_ = 1 - math.exp(-t / .16)
    drop = .16 * t * t
    e = (2.3 + 3. * math.exp(-t / .12)) * max(0., 1 - t / 1.9) ** 1.1
    for arm in range(6):
        ca, sa = math.cos(turn + arm * PI / 3), math.sin(turn + arm * PI / 3)
        for m, (u, v, w) in enumerate(FLAKE):
            q = _r(seed, arm, m)
            if t > .55 + 1.3 * q:                                  # the points go out one after another
                continue
            k = size * grow_ * (1 + .03 * (q - .5))
            px, py = (ca * u - sa * v) * k, (sa * u + ca * v) * k
            tail = .05 + .16 * math.exp(-t / .12)
            c = cols[(arm + (m > 12)) % len(cols)]
            f = e * w * (.55 + .9 * _r(m, arm, int(t * 24)))
            seg.append((x + px, y + py - drop, z, x + px * (1 - tail), y + py * (1 - tail) - drop, z))
            col.append((c[0] * f, c[1] * f, c[2] * f))
    return seg, col


def _r(a, b, c):
    """A repeatable random number from three integers."""
    v = math.sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453
    return v - math.floor(v)


def greeting(s, b0, b1, bank, hits, heart_at=None, small=.25, high=2.52, heart="heart", works=(), cols=((1.2, .3, .7), (.3, 1.1, 1.3), (1.2, 1., .8)), start=(0., 1.10)):
    """A spark writes the words, one letter on every named drum hit. Then the letters hop and gleam.

    hits: the bar of every letter. heart_at: bar on which a small beating heart appears above the words.
    works: (bar, x, y, size) of snowflake fireworks behind them."""
    q = pose(s, b0, b1, "words", 0., crowd=False)
    beat, pen, ends = q.beat, bank.pen, bank.ends
    h = np.array(hits, float) * 4
    n = len(h)
    assert n == len(ends), (n, len(ends))
    gap = np.append(np.diff(h), 1.)
    line = np.floor(ends - 1e-6).astype(int)
    w = np.zeros(len(beat)); lit = np.zeros(len(beat)); hot = np.full(len(beat), 99.)
    X, Y = np.full(len(beat), start[0], float), np.full(len(beat), start[1], float)
    along = lambda v: (np.interp(v, pen[:, 0], pen[:, 1]), np.interp(v, pen[:, 0], pen[:, 2]))
    for j in range(n):
        u0 = line[j] if j == 0 or line[j - 1] != line[j] else ends[j - 1]
        x = beat - h[j]
        m = x >= 0
        d = min(.42, gap[j] * .92)
        v = u0 + (ends[j] - u0) * ease_out(x / d, 1.5)
        w = np.where(m, v, w)
        px, py = along(v)
        X, Y = np.where(m, px, X), np.where(m, py, Y)
        lit = np.where(m, np.maximum(.42, 1.3 * np.exp(-np.maximum(x - d, 0) / .10)), lit)
        hot = np.where(m, x, hot)
        # On to the next line, or in from wherever the spark was, in one swing that lands on the hit.
        t0 = beat[0] if j == 0 else h[j - 1] + min(.42, gap[j - 1] * .92)
        if j == 0 or line[j - 1] != line[j]:
            (ax, ay), (bx, by) = (start if j == 0 else along(ends[j - 1])), along(float(u0))
            t = clip((beat - t0) / max(h[j] - t0, 1e-3))
            e = ease(t)
            on = (beat >= t0) & (beat < h[j])
            X = np.where(on, lerp(ax, bx, e) + .22 * np.sin(PI * t) * np.cos(t * 7), X); Y = np.where(on, lerp(ay, by, e) + .16 * np.sin(PI * t * 2), Y)
            lit = np.where(on, .9, lit)
    end = h[-1] + .6
    lit = np.where(beat > end, 0., lit)
    after = np.maximum(beat - end, 0)
    q.set(WRITE=np.where(beat < h[0], 0., np.where(beat > end, 80., w)), HOP=.075 * ease(after), HOPPH=-2.2 + 6.2 * (after % 4) / 3.4, GLEAM=1.0 * ease(after), GLEAMPH=-1.9 + 5.2 * ((after + 2) % 4) / 2.6)
    q.set(HANG=1., OSC=0., LPAT=0, LBR=.22 * ease(after / 2), LG=.10, SNOW=.40, FLI=.10, REFL=.22, TREEL=.80, STARF=0, CHROMA=0, BLOOM=.42, STRETCH=0, BREATH=0, LIFTC=.02)
    q.vel(LPH=.25, SNOWPH=.06, SPIN=0)
    i0, dt = q.i0, 1 / s.fps
    fresh = np.zeros(len(beat), bool)
    for v in h:
        k = s.frame(v / 4) - i0
        if 0 <= k < len(fresh):
            fresh[k] = True
    hb = heart_at * 4 if heart_at is not None else 1e9
    grown = spring(np.maximum(beat - hb, 0) * 1.5, 6, 4.4) * (beat >= hb)
    knock_ = lubdub(np.maximum(beat - hb, 0))

    def lines(j):
        """Everything the spark has thrown off lately, and the fireworks."""
        seg, col, wid = [], [], []
        for a in range(max(0, j - 36), j + 1):
            if lit[a] <= .05:
                continue
            for m in range(int(3 + 5 * lit[a]) + (46 if fresh[a] else 0)):
                r = [_r(a + i0, m, k) for k in range(5)]
                age = (j - a) * dt
                life = .16 + .42 * r[0]
                if age >= life:
                    continue
                ang, v = TAU * r[1], .4 + (2.6 if fresh[a] else 1.5) * r[2] ** 1.5
                vx, vy, vz = math.cos(ang) * v, math.sin(ang) * v + .4, (r[3] - .2) * v
                x, y, z = X[a] + vx * age, Y[a] + vy * age - 2.6 * age * age, .10 + vz * age
                k = .024
                seg.append((x, y, z, x - vx * k, y - (vy - 5.2 * age) * k, z - vz * k))
                e = (1 - age / life) * 2.3
                col.append((1.3 * e, (.60 + .5 * r[4]) * e, (.35 + .5 * r[4]) * e))
                wid.append(.009)
        for m, (bar, x, y, size) in enumerate(works):
            p, c = flakeworks((beat[j] - bar * 4) * s.spb, x, y, -1.6, size, m + 3, cols[m % len(cols):] + cols[:m % len(cols)])
            seg += p; col += c; wid += [.026] * len(p)
        return (np.array(seg), np.array(col), np.array(wid)) if seg else None

    def fn(i, C):
        j = i - i0
        out = {}
        if grown[j] > .01:
            d = C.copy()
            for name, v in dict(SHA=s.ids[heart], SHB=s.ids[heart], MIX=0, SCALE=small * grown[j] * (1 + .12 * knock_[j]), LIFT=high - 1.18 * small * grown[j], PUMP=1.1 * knock_[j], SPIN=TAU * (1 - math.exp(-(beat[j] - hb) * 1.4)),
                                HANG=0, LBR=0, OSC=0, LG=0, WRITE=99, TREEL=1.35 + .5 * knock_[j]).items():
                d[IDX[name]] = v
            out.update(copies=[(0, 0, 1, 1., 0), (0, 0, 1, 1., 1)], alt=(d, *[s.T[k][i] for k in ("RAD", "DX", "DY", "ROT")]))
        if lit[j] > 0:
            out["pen"] = (X[j], Y[j], min(lit[j], 1.2) * (.8 + .2 * math.sin(j * 2.1)))
        r = lines(j)
        if r:
            out["strokes"] = r
        return out
    q.extra(fn)
    q.kickback = np.exp(-np.minimum(hot, 30) / .20)                          # what a letter does to the camera
    return q


def record(s, b0, b1, scratches=()):
    """The wreath goes round like a record, with hands on it at the named hits (bars)."""
    q = pose(s, b0, b1, "wreath", .25)
    v = np.full(len(q.b), 1.05)
    for h in scratches:
        x = (q.beat - h * 4)
        v = np.where((x >= 0) & (x < .5), -5.0 * np.sin(TAU * x / .5 - PI / 2) - 1., v)
    q.set(ZPIV=1.15, TREEL=1.10 + .35 * q.S)
    q.vel(ZROT=-v)
    return q


def swing(s, b0, b1, amp=.33):
    """A bell that strikes on the snares."""
    q = pose(s, b0, b1, "bell", .10, .25)
    f = q.b
    q.set(ZPIV=2.15, ZROT=amp * np.cos(PI * (f - 1) / 2) * (1 + .12 * q.S))
    q.top(RAD=.05 * q.sn)
    for b in np.arange(b0, b1 - 1e-6, .5):
        s.ring(b + .25, .7, 2.0, .10)
    return q


def lunge(s, b0, b1, name, hits, power=1.):
    """It swells at the lens on the named hits (bars)."""
    q = pose(s, b0, b1, name, 0.)
    p = np.zeros(len(q.b))
    for h in hits:
        x = (q.beat - h * 4)
        p = np.maximum(p, np.where(x >= 0, spring(x * 2.2, 6, 5) * np.exp(-np.maximum(x - 1.1, 0) * 1.6), 0))
        s.ring(h, .30, 3.4, .10)
        flare(s, h)
    q.set(PUMP=p * power, SCALE=1 + .16 * p, LIFT=-.18 * p, JIT=.006 * p, CHROMA=4 * p * np.exp(-(1 - p) * 2), TREEL=.85 + .45 * p)
    return q


def jig(s, b0, b1, name="ginger", crowd=True):
    """The gingerbread man knows the steps: arms swap on every beat, with a hop in between."""
    q = pose(s, b0, b1, name, 0., crowd=crowd)
    n = np.floor(q.b)
    f = q.b - n
    sign = np.where(n % 2 == 0, 1., -1.)
    x = lerp(-sign, sign, spring(f * 1.9, 7.5, 5.5))
    q.set(PUMP=1.05 * x, LIFT=.17 * np.sin(PI * clip(f * 1.12)) * (f < .9), ROCK=.11 * x, STRETCH=.10 * np.sin(PI * clip(f * 1.2)) - .13 * np.exp(-f * 8), TREEL=.95 + .3 * q.S)
    return q


def cheer(s, b0, b1, name="snowman", crowd=True):
    """The snowman throws his arms up and his hat off on every snare."""
    q = pose(s, b0, b1, name, .25, crowd=crowd)
    x = q.sn * (1 - np.exp(-(1 - q.sn) * 9))
    q.set(PUMP=.20 * q.k + 1.7 * x, ROCK=.09 * np.sin(q.b * PI / 2), LIFT=.10 * x)
    return q


def rattle(s, b0, b1, hits, name="gift"):
    """Something inside the present wants out."""
    q = pose(s, b0, b1, name, 0., crowd=False)
    a = np.zeros(len(q.b)); w = np.zeros(len(q.b))
    for h in hits:
        x = q.beat - h * 4
        e = np.where(x >= 0, np.exp(-x / .45), 0)
        a, w = np.maximum(a, e), np.where(x >= 0, np.sin(x * TAU * 2.6) * e, w)
        s.ring(h, .8, 2.2, .10)
    q.set(ROCK=.20 * w, PUMP=.55 * a, LIFT=.20 * a * (1 - a) * 4, STRETCH=.10 * w, TREEL=.18 + .95 * a, HEAT=.18 * a ** 3, CHROMA=5 * a ** 4)
    return q


def candles(s, b0, b1, lit):
    """Four Advent candles. lit: bar on which each one is lit."""
    q = pose(s, b0, b1, "candles", 0., crowd=False)
    n = len(q.b)
    e = np.zeros((n, 4), np.float32)
    for j, h in enumerate(lit):
        x = q.beat - h * 4
        e[:, j] = np.where(x >= 0, clip(x / .12) * (1 + 1.1 * np.exp(-np.maximum(x, 0) / .8)), 0)
    return flames(q, e)


def flames(q, e):
    """Put flames of brightness e (frames, 4) on the candles; the room is as bright as they make it."""
    from .shapes import CANDLES
    s, i0 = q.s, q.i0
    e = np.asarray(e, np.float32)
    q.set(TREEL=.10 + .24 * e.sum(1), FLI=.05 + .03 * e.sum(1), SNOW=.22, LIFT=0, STRETCH=0, BREATH=0, PUMP=0)

    def fn(i, C):
        out = 1 - 5 * C[IDX["CHUNK"]]
        if out <= 0 or C[IDX["MIX"]] < .6 and C[IDX["SHA"]] != C[IDX["SHB"]]:
            return None
        a = C[IDX["SPIN"]]
        c, w = math.cos(a), math.sin(a)
        P = [(c * x + w * z, y * (1 + C[IDX["STRETCH"]]) + .03, -w * x + c * z) for x, y, z in CANDLES]
        return dict(flames=(np.array(P, np.float32), e[i - i0] * out))
    q.extra(fn)
    return q


def beatheart(s, b0, b1, crack=None):
    """Lub on the kick, dub on the snare."""
    q = pose(s, b0, b1, "heart", .9, .9)
    q.set(SCALE=1 + .10 * q.K + .13 * q.S, HEAT=.25 * q.S)
    if crack is not None:
        q.set(SPLIT=crack)
    return q


def ride(s, b0, b1):
    """The sleigh in full flight: nose up, nose down, snow tearing past."""
    q = pose(s, b0, b1, "sleigh", .25, crowd=False)
    q.set(ZPIV=.95, ZROT=.16 * np.sin(q.b * PI / 4 + .4), LIFT=.22 + .10 * np.sin(q.b * PI / 4 - .6), FLI=0, REFL=0, SNOW=1., TREEL=1.05 + .25 * q.S)
    q.vel(SNOWX=-1.1, SNOWPH=.10)
    return q
