"""Turns one row of controls into one finished picture."""
import math
import time

import numpy as np
from numba import njit

from . import gags as G, glyphs, kernels as K, light as N, newyear as Y, night, type as T
from . import punch
from .ctl import *           # noqa: F401,F403
from .ctl import CH as CELLH, CW as CELLW
from .shapes import Bank

FOCAL = 470.0 * UNIT


@njit(fastmath=True, cache=True, nogil=True)
def light_string(P, C, cols, spec, rnd, out):
    """Brightness of every bulb for the current pattern."""
    pat, ph, lev, br = int(C[LPAT]), C[LPH], C[LLEVEL], C[LBR]
    n, nc = len(P), len(cols)
    for j in range(n):
        h = min(1., max(0., P[j, 1] / (2.1 * TALL)))
        a = math.atan2(P[j, 2], P[j, 0])
        if pat == 0:
            b = .75 + .25 * math.sin(ph * 6.28 + rnd[j, 0] * 6.28)
        elif pat == 1:
            t = j / 14. - ph
            b = max(.10, 1 - 2.6 * (t - math.floor(t)))
            b = b * 1.25
        elif pat == 2:
            b = 1.3 if (j + int(math.floor(ph))) % 2 == 0 else .10
        elif pat == 3:
            t = ph - math.floor(ph)
            b = .10 + 1.5 * math.exp(-((h - t * 1.35 + .15) / .11) ** 2)
        elif pat == 4:
            f = math.floor(ph)
            q = K._h(j, f, 1.3)
            b = .10 + (1.45 * math.exp(-3.2 * (ph - f)) if q > .52 else 0.)
        elif pat == 5:
            b = 1.35 if h < lev else .05
            if abs(h - lev) < .045:
                b = 2.2
        elif pat == 6:
            b = .12 + 1.5 * lev
        elif pat == 7:
            k = int(h * 26)
            b = .08 + 1.5 * spec[k] ** 1.5
        elif pat == 8:
            q = math.cos(a * 2 - ph * 6.28 + h * 5)
            b = .10 + 1.35 * max(0., q) ** 3
        elif pat == 10:                                     # filled from the top
            b = 1.35 if 1.02 - h * .90 < lev else .03
        else:
            t = h * 3 - ph
            b = 1.4 if (t - math.floor(t)) < .5 else .08
        c = cols[j % nc]
        b *= br
        w = C[LHUE]
        if w > 0:                                          # colours that run round and up instead of one colour a lamp
            t = (a / 6.28318 + h * 1.3 - ph * .25) * nc
            i = int(math.floor(t))
            f = t - i
            f = f * f * (3 - 2 * f)
            d, e = cols[i % nc], cols[(i + 1) % nc]
            out[j, 0] = (c[0] * (1 - w) + (d[0] * (1 - f) + e[0] * f) * w) * b
            out[j, 1] = (c[1] * (1 - w) + (d[1] * (1 - f) + e[1] * f) * w) * b
            out[j, 2] = (c[2] * (1 - w) + (d[2] * (1 - f) + e[2] * f) * w) * b
        else:
            out[j, 0], out[j, 1], out[j, 2] = c[0] * b, c[1] * b, c[2] * b


def ground_texture(n=256):
    """Tiling noise: soft drifts, frost cracks, single-sample hash."""
    rng = np.random.default_rng(5)
    k = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None] ** 2

    def soft(p, lo):
        f = np.fft.fft2(rng.normal(0, 1, (n, n))) / (k + lo ** 2) ** (p / 2)
        v = np.fft.ifft2(f).real
        return (v - v.mean()) / v.std()
    drift = np.clip(soft(2.2, .012) * .45, -1, 1)
    a, b = soft(2.6, .010), soft(2.6, .016)
    crack = np.maximum(np.clip(1 - np.abs(a) * 16, 0, 1), .8 * np.clip(1 - np.abs(b) * 14, 0, 1))
    return np.stack([drift, crack, rng.random((n, n))]).astype(np.float32)


TEX = ground_texture()


class Look:
    """Colours and world of one song."""

    def __init__(self, **k):
        self.__dict__.update(k)
        f = lambda v: np.array(v, np.float32)
        L = np.array(k.get("light", (-.46, .60, .66)), float)
        L /= np.linalg.norm(L)
        self.look = f([k["key"], k["amb"], k["rim"], L, k["scan"]])
        self.heat = f(k["heat"])
        self.sky = f(k["sky"])
        self.ground = f(k["ground"])
        self.lights = f(k["lights"])
        self.balls = f(k["balls"])
        self.snow = f(k["snow"])
        self.flare3 = f(k["flare"])
        self.cone = f(k.get("cone", k["laser"][0]))
        self.haze = f(k.get("haze", k["laser"][0]))
        self.aurora = f(k.get("aurora", ((.06, 1., .40), (.62, .14, 1.))))
        self.far, self.glow = k.get("far", .085 * self.lights), k.get("glow", .05 * self.lights.mean(0))
        # New Year's Eve instead of Christmas Eve
        self.party = k.get("party", False)
        self.cga = K.CGA.copy()
        if self.party:
            self.hues, self.foil, self.neon, self.town, self.wine = (f(k[n]) for n in ("hues", "foil", "neon", "town", "wine"))
            self.hands, self.metal, self.band = (f(k.get(n, v)) for n, v in (("hands", ((1.35, 1.25, 1.05), (1.35, 1.25, 1.05), (1.5, .25, .25))), ("metal", (1., .74, .30)), ("band", (1.2, 1.1, .9))))
            self.cga[[4, 6, 12, 13, 14]] = (.60, .30, .10), (.62, .40, .12), (1., .70, .26), (1., .30, .62), (1., .92, .50)      # reds turn to gold
            self.paper = f(k.get("paper", ((1., .22, .60), (1., .76, .28), (.58, .28, 1.), (1., .93, .80), (.18, .62, 1.))))          # party hats; never green, or they pass for little trees
            self.hue = k.get("hue", 0.)                           # lamps that take turns with the colours
            self.glint, self.fall = k.get("glint", (-.40, .46)), f(k.get("fall", (.62, .42, .12)))          # where it glints; what colour fire is as it falls
            self.mirror, self.vault = f(k.get("mirror", (1., 1., 1.04))), k.get("vault", 0)
            self.mist = f(k.get("mist", ((.42, .10, 1.), (.95, .08, .62), (.08, .36, 1.))))          # what the smoke in the sky is lit by: three colours that do not make grey between them
            self.lazy = k.get("lazy", {})                         # who in the crowd is slower to raise a hand: number -> how much ARMS it takes


NOTHING = np.zeros((0, 12), np.float32)


class Stage:
    def __init__(self, look, bank, words, sky_style, floor_style):
        self.look, self.bank = look, bank
        self.sky_style, self.floor_style = sky_style, floor_style
        n = bank.total
        self.oP, self.oN, self.oC = (np.zeros((n, 3), np.float32) for _ in range(3))
        self.vis = np.ones(n, np.uint8)
        self.zb = np.zeros((SH, SW), np.float32)
        self.rgb = np.zeros((SH, SW, 3), np.float32)
        self.mat = np.zeros((SH, SW), np.uint8)
        self.comp = np.zeros((SH, SW, 3), np.float32)
        self.prev = np.zeros((SH, SW, 3), np.float32)
        self.omat = np.zeros((SH, SW), np.uint8)
        self.skyc = np.zeros((GY, GX, 3), np.float32)
        self.glyph = np.zeros((GY, GX), np.int32)
        self.ink, self.paper, self.lum, self.t1, self.b1, self.b2 = (np.zeros((GY, GX, 3), np.float32) for _ in range(6))
        self.prevt = np.zeros((GY, GX), np.float32)
        self.first, self.before = np.zeros((SH, SW, 3), np.float32), None
        self.told, self.cover, self.seen = np.zeros((GY, GX), np.float32), glyphs.coverage(), np.zeros((GY, GX, 5), np.float32)
        self.calm, self.turn, self.then = (2.5 if BIG else 0.), 0, None      # how steady the characters are
        self.out, self.out2 = np.zeros((3, H, W), np.uint8), np.zeros((3, H, W), np.uint8)
        self.target = GX // 2, GY * 58 // 128                             # the letter the lens can dive into
        self.LC = np.zeros((bank.nb, 3), np.float32)
        self.atlas = glyphs.atlas()
        self.lut = glyphs.shape_lut()
        self.ramps = glyphs.ramps()
        self.blocks = glyphs.words("".join(glyphs.BLOCKS))
        self.words = glyphs.words(words)
        k1, k2 = np.exp(-.5 * (np.arange(5) / (1.35 * UNIT)) ** 2), np.exp(-.5 * (np.arange(17) / (5.8 * UNIT)) ** 2)
        self.k1 = (k1 / (k1[0] + 2 * k1[1:].sum())).astype(np.float32)
        self.k2 = (k2 / (k2[0] + 2 * k2[1:].sum())).astype(np.float32)
        rng = np.random.default_rng(3)
        self.sn = np.stack([rng.uniform(-4, 4, 2600), rng.uniform(0, 5.2, 2600), rng.uniform(-3.2, 3.0, 2600)], 1).astype(np.float32)
        self.sr = rng.random((2600, 2)).astype(np.float32)
        d = rng.normal(0, 1, (3600, 3)) + np.array([0, .25, 0])
        self.spd = (d / np.linalg.norm(d, axis=1, keepdims=True)).astype(np.float32)
        self.spr = rng.random((3600, 2)).astype(np.float32)
        self.look.needle, self.look.tinsel = (np.array(v, np.float32) for v in bank.wreath)
        self.bcol = self.look.balls[np.arange(bank.ng) % len(self.look.balls)]
        rng = np.random.default_rng(11)
        rows = []
        for row, (cnt, r) in enumerate(((8, SW * .0463), (6, SW * .0611)) if BIG else ((8, 12.), (6, 17.))):
            for j in range(cnt):
                rows.append(((j + .5 + rng.uniform(-.22, .22)) * SW / cnt, r * rng.uniform(.9, 1.1), (j * .618 + .3 * row) % 1, (j * .414 + .17 + .5 * row) % 1, row))
        self.people = np.array(rows, np.float32)
        for j, v in getattr(self.look, "lazy", {}).items():
            self.people[j, 3] = v
        self.starpts = np.flatnonzero(bank.kind == 3)[::9]
        self.far = night.far_lights()
        self.hide, self.hide2 = (np.zeros((GY, GX), np.float32) for _ in range(2))
        self.far_tint, self.glow = np.array(look.far, np.float32), np.array(look.glow, np.float32)
        self.bend = np.zeros((1024, 2), np.float32)
        self.under, self.uz = np.zeros((SH, SW, 3), np.float32), np.zeros((SH, SW), np.float32)
        self.leaf, self.lmat = np.zeros((SH, SW, 3), np.float32), np.zeros((SH, SW), np.uint8)
        self.air, self.airm, self.seen_from = np.zeros((SH, SW, 3), np.float32), np.zeros((SH, SW), np.uint8), None
        self.airz = np.zeros((SH, SW), np.uint8)
        self.timing = {}
        self.word = None
        self.flash = None

    def camera(self, C):
        cam = np.zeros(18, np.float32)
        near, mid = 1., .485
        if BIG and C[TUN] < .5:                          # wide shots come closer, so that what they show reaches the edges
            q = min(max((C[DIST] - 2.3) / 1.1, 0.), 1.)
            near = 1 + .14 * q * q * (3 - 2 * q)
            if C[KAL] < 2:
                mid = .485 + .045 * q
        cam[:] = [math.cos(C[YAW]), math.sin(C[YAW]), math.cos(C[PITCH]), math.sin(C[PITCH]), C[DIST], FOCAL * C[FOV] * near,
                  SW * (.5 + C[CX]), SH * (mid + C[CY]), math.cos(C[ROLL]), math.sin(C[ROLL]),
                  0., C[TY] * (1 + .8 * (TALL - 1)), 0., C[ROCK], C[BEND], C[LIFT], C[MOVEX], C[SCALE]]
        return cam

    def swell(self, C):
        """One over how brightly the tree is lit just now: what every bough does together, a drum hit, is not shimmer."""
        return 1 / max(.05, float(C[TREEL]) + .6 * float(C[LG]) * float(self.LC.mean()) + .4 * float(C[HEAT]))

    def spell(self, letters):
        """The words with every letter moved on its own."""
        b = self.bank
        if self.word is None:
            k = b.names.index("words")
            who = b.when[:, 1].astype(int)
            n = who.max() + 1
            box = [b.P[k][who == j] for j in range(n)]
            mid = np.array([[(q[:, a].min() + q[:, a].max()) / 2 for a in (0, 1)] for q in box], np.float32)
            self.word = k, mid, np.empty_like(b.P[k]), np.empty_like(b.N[k])
        k, mid, P, N = self.word
        G.place(b.P[k], b.N[k], b.when, mid, letters.astype(np.float32), P, N)
        return k, P, N

    def body(self, C, TR, TDX, TDY, TROT, letters=None):
        b = self.bank
        a, z = int(C[SHA]), int(C[SHB])
        pa, na, pz, nz = b.P[a], b.N[a], b.P[z], b.N[z]
        if letters is not None:
            k, P, N = self.spell(letters)
            if a == k:
                pa, na = P, N
            if z == k:
                pz, nz = P, N
        w = 0 if a == 0 and z == 0 else 1                # along the boughs, or in blocks
        K.transform(b.total, b.n, b.nb, pa, na, b.C[a], b.D[a], pz, nz, b.C[z], b.D[z],
                    b.centre[w, a], b.centre[w, z], b.is_tree[a], b.is_tree[z], b.tier, b.chunk[w], b.kind, b.rnd, b.hgt,
                    b.chrand, b.when, C, TR, TDX, TDY, TROT, self.oP, self.oN, self.oC, self.vis)

    def put(self, C, cam, ox, oz, step, gain):
        b, L = self.bank, self.look
        n, m = b.n, b.n + b.nb
        look = L.look if self.flash is None else self.flash
        K.splat(n, step, self.oP, self.oN, self.oC, self.vis, b.kind, b.size, b.rnd, b.near, b.nearw, self.LC, C, cam,
                ox, oz, gain, look, L.heat, K.LAMPS, L.lights, self.glow, self.zb, self.rgb, self.mat)
        if L.party:
            Y.discos(self.oP[m:], b.ball_r, self.vis[m:], C, cam, ox, oz, L.mirror, K.LAMPS, L.lights, self.glow, L.heat, self.zb, self.rgb, self.mat)
        else:
            K.glass_balls(self.oP[m:], b.ball_r, self.bcol, self.vis[m:], C, cam, ox, oz, look, L.heat, self.zb, self.rgb, self.mat)

    def drown(self, C, cam, strokes=None, lamps=None):
        """What hangs over the water, upside down, for the water to show."""
        b, L = self.bank, self.look
        d = cam.copy()
        d[13], d[15] = -cam[13], 2 * C[TOWNY] - cam[15]
        up = np.array([1, -1, 1], np.float32)
        self.under[:], self.uz[:] = 0, 1000
        K.splat(b.n, 2, self.oP * up, self.oN * up, self.oC, self.vis, b.kind, b.size, b.rnd, b.near, b.nearw, self.LC, C, d,
                0., 0., 1., L.look, L.heat, K.LAMPS, L.lights, self.glow, self.uz, self.under, np.empty_like(self.mat))
        if strokes is not None and len(strokes[0]):
            K.strokes((strokes[0] * (1, -1, 1, 1, -1, 1)).astype(np.float32), strokes[1].astype(np.float32), strokes[2].astype(np.float32), C, d, self.uz, self.under, np.empty_like(self.mat), 3)
        if lamps is not None:
            N.globes((lamps * (1, -1, 1, 1, 1, 1, 1, 1)).astype(np.float32), C, d, self.uz, self.under, np.empty_like(self.mat))

    def tunnel(self, C, cam):
        """Endless wreaths, with baubles hanging in the way. On New Year's Eve: mirrors, clockwork, rings of light."""
        L = self.look
        if L.party:
            i = np.arange(1024) * .04
            q, w, e = .31 * C[TUNPH], .23 * C[TUNPH] + 1., C[TUNB]
            self.bend[:, 0] = e * (np.sin(q + .31 * i) - np.sin(q) - .31 * i * np.cos(q))
            self.bend[:, 1] = e * (np.sin(w + .23 * i) - np.sin(w) - .23 * i * np.cos(w))
            Y.vault(int(C[TUN]) - 1, C, cam, L.metal, L.band, L.lights, L.flare3, L.heat, K.LAMPS, self.glow, self.bend, self.zb, self.rgb, self.mat)
        else:
            K.wreaths(C, cam, L.needle, L.tinsel, L.lights, L.flare3, L.heat, self.zb, self.rgb, self.mat)
        n = 26
        j = np.arange(n)
        span = 13.
        d = (j * span * .618 - C[TUNPH]) % span + .25
        a = j * 2.4 + .25 * np.sin(C[TUNPH] * .4 + j)
        r = .60 + .16 * np.sin(j * 1.7)
        bx, by = np.array([K._bend(float(q), float(C[TUNPH]), float(C[TUNB])) for q in d]).T
        P = np.stack([np.cos(a) * r + bx, np.sin(a) * r + by, -d], 1).astype(np.float32)
        c = np.array([1, 0, 1, 0, 0., cam[5], cam[6], cam[7], cam[8], cam[9], 0, 0, 0, 0, 0, 0, 0, 1], np.float32)
        R = (.085 + .06 * ((j * .37) % 1)).astype(np.float32)
        if L.party:
            C = C.copy()
            C[OSC] = 1.
            Y.discos(P, R, np.ones(n, np.uint8), C, c, 0., 0., L.mirror, K.LAMPS, L.lights, self.glow, L.heat, self.zb, self.rgb, self.mat)
        else:
            K.glass_balls(P, R, self.bcol[:n], np.ones(n, np.uint8), C, c, 0., 0., L.look, L.heat, self.zb, self.rgb, self.mat)

    def render(self, C, tiers, rings, ripples, spec, strokes=None, copies=None, alt=None, light=None, flames=None, shed=None, inside=None, pen=None,
               decals=(), bulbs=None, snap=None, pops=None, letters=None, photos=(), rays=None, stars=None, lamps=None, works=None, guns=None, foam=None, corks=None, fizz=None, world=None, half=False):
        """copies: rows of (x, z, step, gain, set); alt: a second set of controls for set 1.
        light: (segments, colours, widths) of lasers and spotlights. flames: (positions, brightness).
        shed: (letters, beats since they let go, return, hits, hops, leaps); inside: (depth, letter, roll, light, spotlight on the letter). pen: (x, y, brightness).
        decals: little pictures hung in space (see gags.decal). bulbs: flashguns lighting the scene (x, y, z, power), seen from the camera.
        snap: the cameras in the crowd; pops: flashes far out in the dark (x, y, size, power). letters: every letter of the words
        moved on its own. photos: (picture, x, y, angle, size, white). rays: northern lights (light.curtain); stars: light.sparkle; lamps: the bulbs of a sign (light.globes).
        works: shells in the sky (newyear.fireworks); guns: confetti cannons; foam: bottles that have been opened; fizz: we are in the glass.
        world: (name of the moment, function that makes the drone.View): the real town, or an effect, in place of the city.
        half: only collect the light, for the next picture to add to its own (30 pictures a second from 60 moments)."""
        b, L = self.bank, self.look
        C = C.copy()
        # Lights and baubles belong to the tree, not to what it turns into.
        tn = b.is_tree[int(C[SHA])] * (1 - C[MIX]) + b.is_tree[int(C[SHB])] * C[MIX]
        C[LG] *= tn
        C[[LBR, OSC]] *= max(tn, C[HANG])
        C[STARF] *= tn
        a, z = int(C[SHA]), int(C[SHB])
        C[GLOSS] *= b.gloss[a] * (1 - C[MIX]) + b.gloss[z] * C[MIX]
        works, guns = NOTHING if works is None else works, NOTHING if guns is None else guns
        if L.party:                                      # there is no floor to stand on, and foil is heavier than snow
            C[FLI] = C[REFL] = 0
            C[SNOW] *= .6
        if world is not None:
            C[[TOWN, SPOTS, WATER]] = 0
        C[TREEL] *= 1 + .7 * (1 - tn)
        t = [time.perf_counter()]
        cam = self.camera(C)
        light_string(b.P[0][b.n:b.n + b.nb], C, L.lights, spec, b.rnd, self.LC)
        pool = self.LC.mean(0) * 2.2
        if world is not None:
            self.skyc[:] = 0
        elif L.party and C[BGI] > .01 and C[TUN] < .5:
            Y.heaven(self.glow, works, L.hues, C, cam, C[SPOTS], L.lights, C[SPOTPH], L.mist, self.skyc)
        elif BIG and C[BGI] > .01 and C[TUN] < .5:
            night.bokeh(self.far, self.far_tint, self.glow, C, cam, self.skyc)
        elif not BIG and C[BGI] > .01:
            K.sky(self.sky_style, C, cam, L.sky, spec, self.skyc)
        else:
            self.skyc[:] = 0
        if BIG:                                          # it is hung behind the tree once the tree is there
            C[FLI] *= 2.2
            C[FLR] *= 2.4
            self.rgb[:] = 0
            self.zb[:] = 1000
            self.mat[:] = K.BG
            if world is not None:                        # drawn once for both moments of a picture
                name, make = world
                if name != self.seen_from:
                    from . import drone as D                 # only films with the flight engine come here
                    D.light(make(), self.air, self.airm, self.airz)
                    self.seen_from = name
                self.rgb[:], self.mat[:] = self.air, self.airm
                self.zb[self.airz > 0] = 0
        else:
            K.paint_sky(self.skyc, self.zb, self.rgb, self.mat)
        if C[FLI] > .01:
            K.floor(self.floor_style, C, cam, L.ground, spec, pool, ripples, self.skyc, TEX, self.zb, self.rgb, self.mat)
        if pops is not None:
            for x, y, size, e in pops:
                G.twinkle(x * SW, y * SH, size, e, 1., 1., 1.12, 500., self.zb, self.rgb, self.mat)
        self.flash = None
        if bulbs is not None and bulbs[:, 3].sum() > .01:
            e = float(bulbs[:, 3].sum())
            w = min(1., e)
            d = (bulbs[:, :3] * bulbs[:, 3:]).sum(0)
            f = L.look.copy()
            f[0] = f[0] * (1 - .6 * w) + np.array([1.7, 1.75, 1.95], np.float32) * 1.5 * e
            f[1] += .35 * e
            f[3] = f[3] * (1 - w) + d / np.linalg.norm(d) * w
            f[3] /= np.linalg.norm(f[3])
            self.flash = f.astype(np.float32)
        t.append(time.perf_counter())
        copies = [(0., 0., 1, 1., 0)] if copies is None else copies
        alts = [] if alt is None else alt if isinstance(alt, list) else [alt]
        sets = {0: (C, cam)}
        lights = []
        if C[TUN] > .5:
            copies = []
            self.tunnel(C, cam)
        for s in range(len(alts), -1, -1):
            group = [c for c in copies if c[4] == s]
            if not group:
                continue
            q = (C, *tiers) if s == 0 else alts[s - 1]
            self.body(*q, letters)
            own = cam if s == 0 else self.camera(q[0])
            sets[s] = q[0], own
            for ox, oz, step, gain, _ in group:
                self.put(q[0], own, ox, oz, int(step), gain)
                if L.party and s == 0 and ox == 0 and oz == 0 and C[WATER] > .5:
                    self.drown(q[0], own, strokes, lamps)
                if s == 0 or len(group) < 3:
                    lights.append((q[0], own, ox, oz, gain, self.oP[b.n:b.n + b.nb].copy(), self.vis[b.n:b.n + b.nb].copy()))
        for tex, x, y, z, turn, roll, w, h, curve, bias, who, ox, oz in decals:
            G.decal(tex, x, y, z, turn, roll, w, h, curve, bias, ox, oz, *sets[who], self.zb, self.rgb, self.mat, K.LEDM)
        if C[HANDS] > .5 and C[TUN] < .5:
            Y.hands(np.array([C[HOUR], C[MINUTE], C[MINUTE] * 60 % 1 if C[HANDS] > 1.5 else C[MINUTE] * 7 % 1], np.float32), L.hands, K.OY, C, cam, self.zb, self.rgb, self.mat)
        if C[TOWN] > .01 and C[TUN] < .5:
            on = works[(works[:, 3] >= 0) & (works[:, 3] < 1.2)]
            lit = (L.hues[on[:, 5].astype(int) % len(L.hues)] * (on[:, 10] * np.exp(-3.2 * on[:, 3]) * .5)[:, None]).sum(0) if len(on) else np.zeros(3)
            plan = np.array([C[TOWNH], C[TOWNR], C[TOWND], C[TOWNY], C[TOWNW], C[TOWNV], C[TOWN], C[WATER], C[SHOCKR], C[SHOCKA], C[TOWNX], C[TOWNZ]], np.float32)
            Y.town(C, cam, L.town, L.neon, spec, plan, np.minimum(lit, 1.2).astype(np.float32), self.under, L.mist, self.zb, self.rgb, self.mat)
        t.append(time.perf_counter())
        if BIG and C[TUN] < .5:
            veil = 1. if shed is None else max(1 - shed[1] / 1.5, min(1., shed[2]) ** 3, 0.)
            if L.party:
                Y.hang(self.skyc, veil, self.zb, self.rgb, self.mat)
            else:
                night.behind(self.skyc, self.hide2, self.hide, veil, self.zb, self.rgb, self.mat)
        if C[RIG] > .01:
            K.stacks(C, cam, L.look[2] * .8 + .25, L.cone, L.lights, L.metal if L.party else L.needle[1], L.party, self.zb, self.rgb, self.mat)
        if strokes is not None and len(strokes[0]):
            K.strokes(strokes[0].astype(np.float32), strokes[1].astype(np.float32), strokes[2].astype(np.float32), C, cam, self.zb, self.rgb, self.mat, 3)
        if flames is not None:
            K.flames(flames[0].astype(np.float32), flames[1].astype(np.float32), C, cam, self.zb, self.rgb, self.mat)
        if rays is not None:
            N.curtain(rays.astype(np.float32), L.aurora[0], L.aurora[1], C, cam, self.zb, self.rgb, self.mat)
        if lamps is not None:
            N.globes(lamps.astype(np.float32), C, cam, self.zb, self.rgb, self.mat)
        if C[TUN] < .5:
            K.mirror(C, cam, C[REFL], 1.2 if self.floor_style == 3 else 2.2, self.zb, self.rgb, self.mat)
        for q, own, ox, oz, gain, P, v in lights:
            lc = self.LC if gain == 1 else self.LC * np.float32(gain)
            K.glow_lights(P, v, lc, q, own, ox, oz, self.zb, self.rgb, self.mat)
        if fizz is not None:
            Y.fizz(fizz.astype(np.float32), L.wine, C, cam, self.zb, self.rgb, self.mat)
        if light is not None and len(light[0]):
            K.beams(*(v.astype(np.float32) for v in light), C, cam, self.zb, self.rgb, self.mat)
        if stars is not None:
            N.sparkle(stars.astype(np.float32), C, cam, self.zb, self.rgb, self.mat)
        if L.party:
            if len(works) and C[TUN] < .5:
                Y.fireworks(works.astype(np.float32), L.hues, L.fall, -99., C, cam, self.zb, self.rgb, self.mat)
                if C[WATER] > .5 and C[TOWN] > .01:
                    Y.fireworks(works.astype(np.float32), L.hues, L.fall, C[TOWNY], C, cam, self.zb, self.rgb, self.mat)
            if foam is not None:
                Y.spray(foam.astype(np.float32), L.wine, L.heat, L.hues, -99., C, cam, self.zb, self.rgb, self.mat)
                if C[WATER] > .5 and C[TOWN] > .01 and not FIRST:
                    Y.spray(foam.astype(np.float32), L.wine, L.heat, L.hues, C[TOWNY], C, cam, self.zb, self.rgb, self.mat)
            if corks is not None:
                Y.stoppers(corks.astype(np.float32), C, cam, self.zb, self.rgb, self.mat)
            if C[SNOW] > .001 or len(guns):
                Y.confetti(self.sn, self.sr, L.foil, guns.astype(np.float32), C, cam, self.zb, self.rgb, self.mat)
            C[SNOW] = 0
        K.snow_and_sparks(self.sn, self.sr, self.spd, self.spr, C, cam, L.snow, L.heat, self.zb, self.rgb, self.mat)
        if C[STARF] > .01 and C[TUN] < .5:
            p = self.oP[self.starpts].mean(0)
            x, y, d = K._view(float(p[0]), float(p[1]), float(p[2]), cam)
            if L.party and int(C[SHA]) == 0:             # a glint on the brightest mirrors, until the thing flies apart
                q = .92 * C[SCALE] * max(0., 1 - 2 * C[CHUNK]) * (1 + C[BREATH])
                x, y = x + L.glint[0] * q, y + L.glint[1] * q
            if d > .4:
                sx, sy, k = K._screen(x, y, d, cam)
                g = C[STARF]
                K.star_flare(sx, sy, min(260., (.30 + .55 * g) * k), g, .3 * C[YAW], 4, *[float(v) for v in L.flare], self.rgb)
        if pen is not None and pen[2] > .01:
            x, y, d = K._view(float(pen[0]), float(pen[1]), .10, cam)
            sx, sy, k = K._screen(x, y, d, cam)
            K.star_flare(sx, sy, .34 * k * (.6 + .4 * pen[2]), 1.5 * pen[2], .9 * C[BEAT], 6, 1.2, 1., .85, self.rgb)
        t.append(time.perf_counter())
        x, y, d = K._view(0., K.OY, 0., cam)
        if d > .4:
            cx, cy, _ = K._screen(x, y, d, cam)
            cx, cy = min(max(cx, 0), SW), min(max(cy, 0), SH)
        else:
            cx, cy = cam[6], cam[7]
        K.lens(self.rgb, self.mat, self.prev, C, cx, cy, rings, self.comp, self.omat)
        self.prev, keep = self.comp, self.prev
        if C[CROWD] > .01:
            # Drawn on a copy, so the crowd never leaves trails.
            keep[:] = self.comp
            self.comp = keep
            if snap is None:
                snap = np.full(len(self.people), -1.)
            q = np.zeros((len(self.people), 3), np.float32)
            q[:, 0] = snap
            (Y.revellers if L.party else K.crowd)(self.people, C, L.haze, L.paper if L.party else L.lights, q, self.comp, self.omat)
            for e, x, y in q:
                if e > .04:
                    G.twinkle(x, y, 26 + 66 * min(e, 1.), 1.5 * e, 1., 1., 1.12, 0., self.zb, self.comp, self.omat)
        if punch.needed(C):
            if self.comp is not keep:                    # leave the trails alone
                keep[:] = self.comp
                self.comp = keep
            if not hasattr(self, "hit"):
                self.hit, self.hitm = np.zeros_like(self.comp), np.zeros_like(self.omat)
            punch.apply(C, self.comp, self.omat, cx, cy, self.hit, self.hitm)
            self.comp[:], self.omat[:] = self.hit, self.hitm
        torn = C[SQX] < .999 or C[SQY] < .999 or C[SLASH] > .001
        if torn:
            K.sheet(self.comp, self.omat, C, self.leaf, self.lmat)
            self.comp, self.omat, self.lmat = self.leaf, self.lmat, self.omat
            C[LIFTC] *= max(0., min(C[SQX], C[SQY], 1 - 2 * C[SLASH]))
        if half:
            self.first[:] = self.comp
            self.before = C
            self.comp = keep
            return None
        if self.before is not None:
            if not cut(self.before, C) and max(C[KICK] - self.before[KICK], C[SNARE] - self.before[SNARE]) < .35:      # drum hits stay sharp
                if self.comp is not keep:                # leave the trails alone
                    keep[:] = self.comp
                    self.comp = keep
                K.blend(self.first, self.comp)
            self.before = None
        t.append(time.perf_counter())
        zoom = int(C[TYPE])
        if zoom > 1:
            if self.comp is not keep:                # leave the trails alone
                keep[:] = self.comp
                self.comp = keep
            K.coarsen(self.comp, self.omat, zoom)
        glare = rings.copy()
        glare[:, 1] *= tn * (not torn)                  # a shock wave bends the figures but only lights up the tree
        self.turn ^= 1
        jump = self.then is None or cut(self.then, C)
        self.then = C
        K.typeset(self.comp, self.omat, L.cga, L.party, self.lut, self.ramps, self.blocks, self.words, len(self.words), self.prevt, self.told, C, cx, cy,
                  glare, zoom, self.cover, -1 if jump else self.turn, self.calm, self.seen, self.swell(C), self.glyph, self.ink, self.paper, self.lum)
        if abs(C[WIPE]) > .001:                         # a bright line runs down the page, and there is nothing behind it
            m = GY // zoom
            j = min(m, int(abs(C[WIPE]) * (m + 1)))
            gone, line = (slice(0, j), slice(j, j + 1)) if C[WIPE] > 0 else (slice(m - j, m), slice(max(m - j - 1, 0), m - j))
            self.glyph[gone], self.ink[gone], self.paper[gone], self.lum[gone] = 0, 0, 0, 0
            if j < m:
                self.glyph[line], self.ink[line], self.paper[line], self.lum[line] = glyphs.index("="), L.flare3 * 1.2, L.flare3 * .75, L.flare3 * .9
        if inside is not None and zoom == 1:
            x, y = self.target
            self.glyph[y, x] = glyphs.index(inside[1])
            c, clean = L.flare3, L.party and C[CLEAN] > .5
            if clean and C[SAT] < 1:                     # in the one colour that is left
                c = c * C[SAT] + float(c @ (.3, .59, .11)) * C[[TINTR, TINTG, TINTB]] * (1 - C[SAT])
            self.ink[y, x] = c * 1.15
            self.paper[y, x] = c * .05
        if getattr(self, "say", None) is not None and zoom == 1:      # words over the film
            self.say.cells(self.say_b, self.glyph, self.ink, self.paper, self.lum)
        if zoom > 1 and L.party and C[CLEAN] > .5:
            K.scour(self.glyph, self.ink, self.paper, self.lum, L.hues if C[SAT] > .3 else C[[TINTR, TINTG, TINTB]][None], zoom)
        K.blur(self.lum, self.t1, self.b1, self.k1, GX // zoom, GY // zoom)
        K.blur(self.lum, self.t1, self.b2, self.k2, GX // zoom, GY // zoom)
        t.append(time.perf_counter())
        if zoom > 1:
            K.press_big(self.glyph, self.ink, self.paper, self.b1, self.b2, C[BLOOM], glyphs.atlas(zoom), zoom, self.out)
        else:
            K.press(self.glyph, self.ink, self.paper, self.b1, self.b2, C[BLOOM], self.atlas, self.out)
        self.comp = keep
        shown = self.out
        if shed is not None:
            letters, beats, back, hits, hop, leap = shed
            T.shed(*letters, beats, back, hits, hop, leap, T.cutouts(3), 2, 3, self.out)
        if inside is not None:
            z, letter, roll, light, focus = inside
            if z > .002:
                shown = self.out2
                T.inside(*T.pyramid(self.out), self.glyph, self.ink, self.paper, glyphs.atlas(8), z, *self.target, glyphs.tile(letter, T.TU, T.TV), roll, light, focus, self.glow, shown)
        for pic, x, y, a, s, white in photos:
            G.card(pic, x, y, a, s, white, shown)
        t.append(time.perf_counter())
        for name, dt in zip(("world", "points", "lights", "lens", "type", "press"), np.diff(t)):
            self.timing[name] = self.timing.get(name, 0) + dt
        return shown

    def photo(self, zoom, cols, rows, foot, tint=None):
        """The page that was just set, cut out as a photograph: cream card all round, wide at the foot. In characters, too.
        tint: print it as pop art, on this colour with darker dots."""
        (c0, c1), (r0, r1) = cols, rows
        m = 6 // zoom if zoom < 3 else 2
        a, b, c, d = c0 - m // 2, c1 + m // 2, r0 - max(1, m // 3), r1 + foot
        edge = np.zeros((GY // zoom, GX // zoom), bool)
        edge[c:d, a:b] = True
        edge[r0:r1, c0:c1] = False
        y, x = np.nonzero(edge)
        n = np.random.default_rng(1).random(len(y))
        self.glyph[y, x] = np.where(n < .10, glyphs.index("."), np.where(n < .16, glyphs.index(":"), np.where(n < .19, glyphs.index("'"), 0)))
        self.ink[y, x] = np.array([-.50, -.52, -.46], np.float32)
        self.paper[y, x] = np.array([1.62, 1.46, 1.22], np.float32) * (.96 + .08 * n[:, None])
        self.b1[y, x] = 0
        self.b2[y, x] = 0
        if tint is not None:
            v = np.maximum(self.ink[r0:r1, c0:c1].max(-1), 2.2 * self.paper[r0:r1, c0:c1].max(-1))
            y, x = np.nonzero(v < .16)
            y, x = y + r0, x + c0
            dot = (x + 2 * (y % 2)) % 4 == 0
            self.glyph[y, x] = np.where(dot, glyphs.index("@"), 0)
            self.ink[y, x] = np.array(tint, np.float32) * .30
            self.paper[y, x] = np.array(tint, np.float32)
            self.b1[y, x] = 0
            self.b2[y, x] = 0
        out = np.empty_like(self.out)
        if zoom > 1:
            K.press_big(self.glyph, self.ink, self.paper, self.b1, self.b2, .6, glyphs.atlas(zoom), zoom, out)
        else:
            K.press(self.glyph, self.ink, self.paper, self.b1, self.b2, .6, self.atlas, out)
        return out[:, c * CELLH * zoom:d * CELLH * zoom, a * CELLW * zoom:b * CELLW * zoom].copy()

    def letters(self, floor, seed, goal=None):
        """The letters of the picture that was just set, ready to fall, and to get up again as `goal` if there is one."""
        return T.loosen(self.glyph, self.ink, floor[0], seed, tall=floor[1], goal=goal)


def cut(a, b):
    """Does the picture jump between these two moments?"""
    if any(a[n] != b[n] for n in (SHA, SHB, KAL, TUN, TYPE, AERIAL)):
        return True
    d = np.abs(b - a)
    return bool(d[SQX] > .2 or d[SQY] > .2 or d[SLASH] > .2 or d[YAW] > .3 or d[PITCH] > .2 or d[ROLL] > .3 or d[TY] > .25 or d[CX] > .15 or d[CY] > .15 or d[CHUNK] > .3 or d[TILE] > .5
                or leap(a[DIST], b[DIST]) or leap(a[FOV], b[FOV]))


def leap(p, q):
    """A step in a distance; flying through the trunk takes it past zero, where only its size counts."""
    return abs(math.log(q / p)) > .2 if min(p, q) > .5 else abs(q - p) > .5


def neutral():
    return (np.array(DEFAULT, np.float32), [np.ones(TIERS, np.float32)] + [np.zeros(TIERS, np.float32) for _ in range(3)],
            np.zeros((RINGS, 3), np.float32), np.zeros((4, 2), np.float32), np.zeros(32, np.float32))
