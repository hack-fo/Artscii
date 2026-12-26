"""A record as big as a country, and what is cut into it.

One spiral groove. Its left wall is the left channel of the song, its right wall the right one: the bass swells at the foot of the walls, the middle waves half way up,
the high notes ripple under the ridge, a kick is a bulge that leans into the canyon and a clap is a hoop of light. Whoever travels through it at the speed of the song meets
every one of them on its beat, because the groove is cut by the journey itself: angle of the record -> moment of the song.

The picture is made by walking along every ray until it touches something (270 x 480 rays), and painted into the page the letters are set from."""
import math
import subprocess

import numpy as np
from numba import njit

from films import ffmpeg
from . import CACHE
from .kernels import JIT_OPTS

PI, TAU = math.pi, 2 * math.pi
IN = dict(inline="always", fastmath=True, error_model="numpy")
W, H = 270, 480
BPM, BAR = 134., 240 / 134.

R0, PITCH, R1, TOP = 700., 25., 7.2, 40.                     # the first turn, from groove to groove, the half width at the foot, the height of the ridges over the axis
LABEL, INNER, EDGE, PLATE = 236., 272., 716., 64.            # the paper in the middle, the last turn, the rim of the record; how far the plate under it stands out
NT, NG = 8192, 2048                                          # samples to a turn
T0, TURNS = -2., 26                                          # the table begins so many turns before the first one
KICK, CLAP, LOWL, LOWR, MIDL, MIDR, HIL, HIR, CREST, TUBEL, TUBER, STEP, LOUD = range(13)


# ================================================================ the song, cut into the walls
def heard(song):
    """Left and right in three bands, 16000 samples a second."""
    size = song.stat()
    f = CACHE / f"groove_{song.stem}_{size.st_size:x}_{size.st_mtime_ns:x}.npz"          # made from the song when it is needed for the first time
    if f.exists():
        z = np.load(f)
        return z["w"].astype(np.float32) / 32767, float(z["t0"]), int(z["sr"])
    t0, sr = 30 * BAR, 16000
    raw = subprocess.run([ffmpeg(), "-v", "error", "-ss", f"{t0}", "-t", f"{36 * BAR}", "-i", str(song), "-map", "0:a:0", "-ar", str(sr), "-ac", "2", "-f", "f32le", "-"], stdout=subprocess.PIPE, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).T
    out, X, hz = [], np.fft.rfft(x, axis=1), np.fft.rfftfreq(x.shape[1], 1 / sr)
    for lo, hi in ((28, 130), (220, 1100), (2500, 6500)):
        band = 1 / np.sqrt((1 + (lo / np.maximum(hz, 1e-3)) ** 6) * (1 + (hz / hi) ** 6))
        y = np.fft.irfft(X * band, x.shape[1], axis=1)
        out.append(np.clip(y / np.percentile(np.abs(y), 99.6), -1, 1))
    w = np.stack(out)
    tmp = f.with_name(f"groove_{np.random.randint(1 << 30)}.npz")
    np.savez_compressed(tmp, w=np.round(w * 32767).astype(np.int16), t0=t0, sr=sr)
    tmp.replace(f)
    return heard(song)


def under_glass(x, t0, sr, bars, cell, slow):
    """The wave itself under a microscope: every cell of so many bars shows the first piece of its own sound, slowed down so that single swings can be seen; the pieces melt into each other."""
    out = np.zeros(len(bars), np.float32)
    for half in (0., .5):
        j = np.floor(bars / cell - half)
        u = bars / cell - half - j                           # 0..1 in the cell
        t = ((j + half) * cell + (u * cell) / slow) * BAR + .004
        k = (t - t0) * sr
        i = np.clip(k.astype(int), 0, len(x) - 2)
        out += (x[i] * (1 - (k - i)) + x[i + 1] * (k - i)) * np.sin(u * PI) ** 2
    return out


def cut(song, path, bars, begin, kicks, claps, loud, roof=((), ())):
    """The table of the groove. path: turns at the moments bars (rising). kicks, claps: bars; loud(b): 0..1; roof: from where to where the left and the right wall close over the traveller.
    Seen from the middle the whole record keeps one beat: whatever turn it is on, a place holds the bar at which the traveller comes by at that angle (from turn begin on, for one turn).
    Only the waves in between come from another bar on every turn, always at the same place in the bar."""
    turns = T0 + np.arange(NT * TURNS + 2) / NT
    lane = np.floor(turns + 1e-9)
    a = turns - lane
    th = begin + np.mod(a - begin, 1.)
    b = np.interp(th, path, bars)
    at_ = lambda q: np.interp(np.sort(np.asarray(q, float)), bars, path)
    m = TAU * (R0 - 125)                                     # metres to a turn
    Z = np.zeros((len(turns), 13), np.float32)
    Z[:, KICK] = np.exp(-(_nearest(at_(kicks), th) * m / 8.) ** 2)
    Z[:, CLAP] = np.exp(-(_nearest(at_(claps), th) * m / 1.5) ** 2)
    w, t0, sr = heard(song)
    into = lambda v: np.where(v < 32, v + 4 * np.ceil((32 - v) / 4), np.where(v >= 63, v - 4 * np.ceil((v - 62.99) / 4), v))      # always a bar with music
    meet = np.clip((a - .93) / .07, 0, 1)
    meet = meet * meet * (3 - 2 * meet)
    for q, (cell, slow) in enumerate(((.25, 9.), (.125, 44.), (.0625, 330.))):
        for side in (0, 1):
            f = lambda n: under_glass(w[q, side], t0, sr, into(b + 4 * (np.mod(n * 5, 7) - 3)), cell, slow)
            Z[:, LOWL + 2 * q + side] = f(lane) * (1 - meet) + f(lane + 1) * meet       # one turn melts into the next where the count begins anew
    grid = np.arange(30, 66, 1 / 64)
    L = np.convolve(np.array([loud(v) for v in grid]), np.ones(3) / 3, "same")
    Z[:, LOUD] = np.interp(into(b), grid, L)
    own = lambda n: .5 + .5 * np.sin(n * 2.4)
    Z[:, CREST] = TOP * (.74 + .30 * Z[:, LOUD] + .20 * Z[:, KICK] + .10 * Z[:, MIDL] + .16 * (own(lane) * (1 - meet) + own(lane + 1) * meet))
    f = lambda e0, e1: np.clip((b - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((b - e0) / (e1 - e0), 0, 1))
    for side in (0, 1):
        for e0, e1 in roof[side]:
            Z[:, TUBEL + side] += f(e0 - .02, e0 + .16) * (1 - f(e1 - .16, e1))
    Z[:, STEP] = b * 16
    return Z


def _nearest(q, b):
    i = np.clip(np.searchsorted(q, b), 1, len(q) - 1)
    return np.minimum(np.abs(b - q[i - 1]), np.abs(b - q[i]))


def lay(wave=1., hills=1.):
    """How the groove wanders to the side and up and down on its way round; the same for all turns, so that they never cross."""
    a = np.arange(NG + 2) / NG * TAU
    side = 12. * np.sin(17 * a + .6) + 5. * np.sin(29 * a + 2.1) + 5. * np.sin(8 * a)
    up = 8. * np.sin(13 * a + 1.) + 5. * np.sin(24 * a + 4.) + 5. * np.sin(6 * a + 2.)
    return np.stack([side * wave, up * hills], 1).astype(np.float32)


# ================================================================ the field
@njit(**IN)
def _sat(x):
    return 0. if x < 0. else 1. if x > 1. else x


@njit(**IN)
def _ss(a, b, x):
    t = (x - a) / (b - a)
    t = 0. if t < 0. else 1. if t > 1. else t
    return t * t * (3 - 2 * t)


@njit(**IN)
def _where(x, y, z, G, wave):
    """-> r, angle 0..1, side way off the axis of the nearest turn (+ outwards), height over the axis, number of the turn"""
    r = math.sqrt(x * x + z * z)
    a = math.atan2(-z, x) / TAU
    if a < 0:
        a += 1.
    g = a * NG
    i = int(g)
    f = g - i
    k = wave * r / 600.
    side, up = (G[i, 0] * (1 - f) + G[i + 1, 0] * f) * k, (G[i, 1] * (1 - f) + G[i + 1, 1] * f) * k
    v = (R0 + side - r) / PITCH - a
    n = math.floor(v + .5)
    return r, a, (n - v) * PITCH, y - up, n


@njit(**JIT_OPTS)
def _field(x, y, z, T, G, q, E):
    """How far it is at least to the next wall. q: how strong everything is: 0 wave of the road, 1 kick, 2 bass, 3 middle, 4 high, 5 hoops, 6 lobes of the barrel, 7 their twist (to a turn), 8 ridges, 9 breath, 10 the roof,
    11 the turn the twist is counted from, 12 how far it is turned there, 13 swell of the liquid wall, 14 its phase, 15 rings on the label, 16 their phase, 17 how high the pin stands. E: how much higher every ridge stands just now."""
    r = math.sqrt(x * x + z * z)
    if r > EDGE + PLATE + 26.:                               # beside the record: the deck
        return min(y + 70., max(r - EDGE - PLATE, 12.)) if y < 80. else y - 70.
    r, a, X, Y, n = _where(x, y, z, G, q[0])
    if Y > 106.:                                             # high above there is nothing but the pin
        return min(Y - 98., max(r - 13., Y - q[17]))
    deck = min(y + 70., max(r - EDGE - PLATE, y + 26.))        # the plate the record lies on
    ax = abs(X)
    if n < -1:
        n = -1.
    if r < INNER:                                            # the smooth land before the label, and the label
        e = _ss(INNER, INNER - 14., r)
        flat = Y - (TOP * .30 + TOP * .22 * _ss(LABEL + 6., LABEL, r))
        if q[15] > 0:                                        # gold, and it is liquid: rings run out from the pin
            flat -= q[15] * math.sin(r * .125 - q[16]) * _ss(15., 34., r) * _ss(LABEL, LABEL - 30., r)
        flat = min(flat, max(r - 13., Y - q[17]))              # the pin in the middle
        if e >= 1:
            return flat * .9
    else:
        e, flat = 0., 0.
    u = (n + a - T0) * NT
    i = int(u)
    f = u - i
    if i < 0:
        i = 0
    elif i > T.shape[0] - 2 - NT:
        i = T.shape[0] - 2 - NT
    g = 1 - f
    s = 0 if X < 0 else 1
    j = i if X < 0 else i - NT                               # the ridge belongs to the turn outside of it
    if j < 0:
        j = 0
    k = int(n) + 3 - s
    top = ((T[j, CREST] * g + T[j + 1, CREST] * f) * q[8] + TOP * (1 - q[8])) * (1. + E[k if k > 0 else 0])
    over = Y - top
    if over > 9.:
        d = over * .80
    else:
        h = Y / top
        kick, clap = T[i, KICK] * g + T[i + 1, KICK] * f, T[i, CLAP] * g + T[i + 1, CLAP] * f
        lo = T[i, LOWL + s] * g + T[i + 1, LOWL + s] * f
        mi = T[i, MIDL + s] * g + T[i + 1, MIDL + s] * f
        hi = T[i, HIL + s] * g + T[i + 1, HIL + s] * f
        m = 0.
        if q[10] > 0:
            ml, mr = T[i, TUBEL] * g + T[i + 1, TUBEL] * f, T[i, TUBER] * g + T[i + 1, TUBER] * f
            m = (ml + (mr - ml) * _ss(-4.5, 2.5, X)) * q[10]
        rr = math.sqrt(X * X + Y * Y)
        if Y > 0:
            rad = R1 + (PITCH * .5 - R1) * h - ax
            hh = h if h < 1 else 1.
            D = (1 - hh * hh) * (q[1] * kick + q[2] * lo) + (1 - hh * hh * hh * hh) * (q[3] * mi * 4. * hh * (1.25 - hh) + q[4] * hi * hh + q[5] * clap)
            D = max(D, -.70 * (PITCH * .5 - R1) * (1 - hh))  # never through the ridge into the next groove
        else:
            rad = R1 - rr
            D = q[1] * kick * (.55 + .45 * ax / (rr + 1e-6)) + q[2] * lo * ax / (rr + 1e-6) + q[5] * clap
        swell = 0.
        if q[13] > 0:                                        # liquid: long waves that run towards the lens
            k_ = (n + a - q[11]) * TAU
            swell = q[13] * (math.sin(k_ * 61. + q[14] + 1.5 * h) + .6 * math.sin(k_ * 101. + 1.7 * q[14] - 2. * h)) * (1 - min(1., max(0., h)) ** 3)
        if m > 0:                                            # a rifled barrel
            w = math.atan2(X, -Y)
            c = .5 + .5 * X / (rr + 1e-6)
            c = c * c * (3 - 2 * c)
            lo = T[i, LOWL] * (1 - c) + T[i, LOWR] * c
            rad = rad * (1 - m) + m * (R1 + 2.0 + q[6] * math.cos(3. * w + q[7] * (n + a - q[11]) * TAU + q[12]) - rr)
            D = D * (1 - m) + m * max(-1.1, .8 * q[1] * kick + .6 * q[2] * lo + q[5] * clap)
        D += q[9] + swell
        D = max(D, -.75 * (PITCH * .5 - R1) * (1 - min(1., max(0., h))) - 12. * m)
        if m > .2:                                           # never through the wall into the next groove
            D = max(D, R1 + 2.0 + q[6] * math.cos(3. * math.atan2(X, -Y) + q[7] * (n + a - q[11]) * TAU + q[12]) - 11.6)
        d = (rad - D) * .80
        d = max(d, over * .80)
        if 0 < m < 1:
            d *= .75
    if e > 0:
        d = d * (1 - e) + flat * .9 * e
    if r > EDGE - 30:
        d = max(d, r - EDGE)
    return min(d, deck)


# ================================================================ light
@njit(**IN)
def _sky(dx, dy, dz, S, out):
    """What hangs over the record: a dark night, ribbons of colour in it, and the glow at the end of the groove. S: row 0 base colour, 1 glow and haze, 2.. ribbons: height, half width, colour, gain; the last row: direction and gain of the glow."""
    n = S.shape[0] - 3
    up = dy if dy > 0 else -1.6 * dy
    f = (1 - min(up, 1.)) ** 3
    for c in range(3):
        out[c] = S[0, c] * (.35 + S[0, 4] + (.65 - S[0, 4]) * f) + S[0, 3] * S[1, 3 + c] * f * f
    for k in range(n):
        q = 1 - abs(dy - S[2 + k, 0]) / S[2 + k, 1]
        if q > 0:
            q = q * q * (3 - 2 * q) * S[2 + k, 5]
            for c in range(3):
                out[c] += S[2 + k, 2 + c] * q
    m = S[n + 2, 0] * dx + S[n + 2, 1] * dy + S[n + 2, 2] * dz
    if m > 0:
        m = m * m
        m = m * m
        m = m * m * S[n + 2, 3]
        for c in range(3):
            out[c] += S[1, c] * m


@njit(**JIT_OPTS)
def ride(C, M, Z, cam, T, G, q, E, S, L, pulses, far, steps):
    """Paint what is seen into the page (two dots to a ray). cam: place, right, up, forward, focal length in rays, middle of the picture.
    L: the look. 0 left wall, 1 right wall, 2 foot, 3 hoops, 4 light of the pulses (rgb each; 3: gain of the hoops) | 5: lines, fill, gloss, wire | 6: how thick the fog is, own light, cross lines, bulge light |
    7: spread of the lines, breadth of a line, stripes, ridge light | 8: the shine of vinyl (gain, where), lamps of the plate, swirl of the label (how far it is turned) | 9: a wave of light over the whole record: how far out, breadth, gain | 10: the label"""
    px, py, pz = cam[0], cam[1], cam[2]
    rx, ry, rz, ux, uy, uz, fx, fy, fz, foc, cx, cy = cam[3], cam[4], cam[5], cam[6], cam[7], cam[8], cam[9], cam[10], cam[11], cam[12], cam[13], cam[14]
    sky, ref = np.zeros(3), np.zeros(3)
    col = np.zeros(3)
    a0 = math.atan2(-pz, px) / TAU
    wire, gap, lw = L[5, 3], L[7, 0], L[7, 1]
    for yy in range(H):
        for xx in range(W):
            sx, sy = (xx + .5 - cx) / foc, (cy - yy - .5) / foc
            dx, dy, dz = rx * sx + ux * sy + fx, ry * sx + uy * sy + fy, rz * sx + uz * sy + fz
            i_ = 1 / math.sqrt(dx * dx + dy * dy + dz * dz)
            dx, dy, dz = dx * i_, dy * i_, dz * i_
            t, hit = .3, False
            if py > 126. and py > q[17] + 20.:               # from high above: straight down to the land
                if dy > -1e-4:
                    t = far
                else:
                    t = max(t, (py - max(124., q[17] + 18.)) / -dy)
            for k in range(steps):
                if t >= far:
                    break
                d = _field(px + dx * t, py + dy * t, pz + dz * t, T, G, q, E)
                if d < .0016 * t + .004:
                    hit = True
                    break
                t += max(d, .0035 * t)
            _sky(dx, dy, dz, S, sky)
            if not hit:
                r_, g_, b_, mat, z = sky[0], sky[1], sky[2], 0, 1e4
            else:
                x, y, z = px + dx * t, py + dy * t, pz + dz * t
                e = .05 + .0012 * t
                n0 = _field(x + e, y, z, T, G, q, E) - _field(x - e, y, z, T, G, q, E)
                n1 = _field(x, y + e, z, T, G, q, E) - _field(x, y - e, z, T, G, q, E)
                n2 = _field(x, y, z + e, T, G, q, E) - _field(x, y, z - e, T, G, q, E)
                i_ = 1 / math.sqrt(n0 * n0 + n1 * n1 + n2 * n2 + 1e-12)
                n0, n1, n2 = n0 * i_, n1 * i_, n2 * i_
                r, a, X, Y, n = _where(x, y, z, G, q[0])
                face = -(dx * n0 + dy * n1 + dz * n2)
                face = 0. if face < 0 else face
                foot = t / foc                               # what one ray covers there
                if n < -1:
                    n = -1.
                u = (n + a - T0) * NT
                i = int(u)
                f = u - i
                i = max(0, min(i, T.shape[0] - 2 - NT))
                kick, clap = T[i, KICK] * (1 - f) + T[i + 1, KICK] * f, T[i, CLAP] * (1 - f) + T[i + 1, CLAP] * f
                m = bar = lip = 0.
                if q[10] > 0:
                    ml, mr = T[i, TUBEL] * (1 - f) + T[i + 1, TUBEL] * f, T[i, TUBER] * (1 - f) + T[i + 1, TUBER] * f
                    m = (ml + (mr - ml) * _ss(-4.5, 2.5, X)) * q[10]
                    bar = _ss(.55, .75, min(ml, mr) * q[10]) * L[7, 2]
                    lip = max(0., ml - mr) * q[10] * _ss(3.5, 1.5, X) * _ss(-4., 2., Y)
                step = T[i, STEP] * (1 - f) + T[i + 1, STEP] * f
                loud = T[i, LOUD]
                s = 0 if X < 0 else 1
                j = max(0, i - NT * s)
                k_ = int(n) + 3 - s
                top = (T[j, CREST] * q[8] + TOP * (1 - q[8])) * (1. + E[k_ if k_ > 0 else 0])
                w = math.atan2(X, -Y)                        # 0 at the foot, + right, - left
                aw = abs(w)
                arc = R1 * aw if Y < 0 else R1 * PI * .5 + Y / top * TOP
                if m > .5:                                   # twelve lines round the barrel, and they screw
                    k = (w + (q[7] * (n + a - q[11]) * TAU + q[12]) / 3.) / TAU
                    arc = (k - math.floor(k)) * gap * 12.
                # which colour: the left channel, the right channel, the foot
                p = _ss(.25, 1.0, aw)
                for c in range(3):
                    col[c] = L[2, c] * (1 - p) + (L[s, c] * (1 - lip) + L[0, c] * lip) * p
                own = 0.
                if bar > 0:                                  # the barrel: panes of light between black joints; the left channel and the right one wind round each other
                    k = w + (q[7] * (n + a - q[11]) * TAU + q[12]) / 3.
                    p = _ss(-.10, .10, math.sin(k))
                    e = bar
                    k = k / TAU * 12.
                    j = int(math.floor(k)) % 12
                    p_ = k - math.floor(k)
                    g_ = step - math.floor(step)
                    h_ = math.sin((j * 12.9898 + math.floor(step) * 78.233)) * 43758.5453
                    h_ = h_ - math.floor(h_)
                    b_ = _ss(.04, .04 + max(.04, foot / 5.), p_) * _ss(.96, .96 - max(.04, foot / 5.), p_) * _ss(1., 1. - max(.03, foot / 20.), g_)
                    own = e * b_ * (_ss(.70, .74, h_) * g_ * g_ * (.25 + .55 * loud) + .03)          # a pane that is lit has a bright head and a tail
                    for c in range(3):
                        col[c] = col[c] * (1 - e) + e * (L[0, c] * p + L[1, c] * (1 - p))
                land = r < INNER - 6 or r > EDGE
                if L[9, 3] > 0 and not land:                 # from far above the black vinyl throws one fan of light in every colour: one, violet, the other
                    p = math.cos(a * TAU - L[8, 1]) * 1.6
                    p = max(-1., min(1., p))
                    s = 0 if p > 0 else 1
                    p = abs(p)
                    p = p * p * (3 - 2 * p)
                    for c in range(3):
                        col[c] = col[c] * (1 - L[9, 3]) + L[9, 3] * (L[s, c] * p + L[2, c] * (1 - p))
                if land:
                    arc = r * .5
                    kick = clap = 0.
                    own = 0.
                    if r < LABEL:                            # the label: a swirl of gold and black, and the pin
                        for c in range(3):
                            col[c] = L[10, c]
                        g = r / 22. - 3. * a + L[8, 3] if L[9, 3] < .5 else r / 64. - 2. * a + L[8, 3]
                        g = abs(g - math.floor(g + .5)) * 2.
                        own = 1.05 * _ss(.56 - .03 * foot, .68 + .03 * foot, g) * (.30 + .70 * _ss(-.02, .30, math.cos(a * TAU * 24. + r * .02) + 1.1 - .6 * _ss(120., 230., r)))
                        if r < 14.5 and y > TOP * .5 + 4.:   # the pin: a dark tower, rings of light climb it, and a lamp on top
                            k = 1. if foot < .95 else 3. if foot < 2.85 else 9.             # far away only every third ring is left, and it is broader
                            g = (y / 9. - L[4, 3]) / k
                            j = int(math.floor(g + .5))
                            g = abs(g - math.floor(g + .5))
                            k = max(.12, foot * .10 / k)
                            own = 1.25 * (1 - _ss(k, k + .10, g))
                            arc, loud = 2.3, -.62
                            for c in range(3):
                                col[c] = L[j % 2, c]
                            if n1 > .7:
                                own = .9
                                for c in range(3):
                                    col[c] = L[10, c]
                        else:
                            loud = -.35                      # black between the gold
                    elif r < INNER:
                        for c in range(3):
                            col[c] = L[2, c]
                    else:
                        g = (r - EDGE - PLATE * .54) / (PLATE * .30)     # lamps round the plate
                        e = a * 72.
                        e = abs(e - math.floor(e + .5)) * 2.
                        k = 0.
                        if y > -40. and abs(g) < 1:
                            k = min(1., (1 - _ss(.45, .70, e)) * (1 - g * g) * 1.6)
                        own = k * L[8, 2]
                        if y <= -40. and L[9, 3] > .5:       # and the sound goes out over the table in rings
                            g = r / 118. - L[1, 3]
                            g = abs(g - math.floor(g + .5)) * 2.
                            own = .78 * _ss(.45, .80, g) * (.62 + .38 * _ss(1300., 760., r)) * _ss(2900., 1500., r) * (1. + .9 * _ss(760., 1300., r))
                        for c in range(3):
                            col[c] = L[2, c] * (1 - k) + L[3, c] * k
                        arc = r * .16
                        loud = 0.
                # lines along the groove; far away only every third is left, and it is broader
                g = arc / gap
                wl = min(max(lw, foot * 1.0), foot * 3.4)
                e = abs(g - math.floor(g + .5)) * gap
                line = (1 - _ss(wl * .55, wl * 1.35, e)) * (1 - _ss(.16, .34, foot / gap))
                e = abs(g / 3 - math.floor(g / 3 + .5)) * gap * 3
                wl = min(max(lw * 1.25, foot * 1.15), foot * 3.8)
                line = max(line, (1 - _ss(wl * .55, wl * 1.35, e)) * (1 - _ss(.45, 1.0, foot / gap)))
                if t < 16. and not land:                     # so near that single letters rush by: the fine grain of the wall
                    wl = foot * 2.2
                    e = abs(g * 5 - math.floor(g * 5 + .5)) * gap / 5
                    line = max(line, (1 - _ss(wl * .55, wl * 1.35, e)) * .42 * (1 - _ss(8., 16., t)) * (1 - _ss(.16, .30, foot * 5 / gap)))
                # lines across it: the sixteenths of the song
                ws = max(.030, foot / max(face, .10) * .028)
                g = abs(step / 4 - math.floor(step / 4 + .5)) * 4
                cross = (1 - _ss(ws * 1.4, ws * 3.2, g)) * min(1., .060 / ws)
                g = abs(step - math.floor(step + .5))
                fine = (1 - _ss(ws, ws * 2.4, g)) * min(1., .045 / ws)
                if land:
                    cross = fine = 0.
                    line *= .55 if r < LABEL else .95 if r < EDGE else .30
                # the light: from the end of the groove, and from the lens
                near = 1 / (1 + (t / 26.) ** 2)
                shade = .10 + 1.5 * face * face
                if L[0, 3] > 0:                              # in the narrow parts a wall at the lens must not light up the whole picture
                    shade *= .20 + .80 * _ss(1., L[0, 3], t)
                    near *= .30 + .70 * _ss(1., L[0, 3], t)
                deep = _ss(-R1 * 1.1, TOP * .5, Y) * .55 + .45
                k = L[5, 1] * shade * deep * (.55 + .8 * loud) * (1 - .8 * bar) + L[5, 0] * line * (.45 + .75 * near) * (1 - .35 * bar) + L[6, 2] * (cross + .35 * fine) + own * (.25 + .75 * _ss(5., 26., t) if m > 0 else 1.) + bar * 1.2 * fine * _ss(7., 30., t)
                k += L[6, 3] * kick * (.15 + 1.2 * face) * (.12 + .88 * _ss(5., 26., t))
                r_, g_, b_ = col[0] * k, col[1] * k, col[2] * k
                # the ridge
                edge = 0.
                if not land and m < .5:
                    g = abs(Y - top) + (PITCH * .5 - abs(X))
                    wr = max(.55, foot * (1.1 + .8 * wire * L[4, 3]))
                    k = (1 - _ss(wr * .8, wr * 2.0, g)) * L[7, 3] * min(1., 1.5 / wr)
                    edge = k
                    r_, g_, b_ = r_ + (.45 + .55 * col[0]) * k, g_ + (.45 + .55 * col[1]) * k, b_ + (.45 + .55 * col[2]) * k
                # hoops of light on the claps
                k = clap * L[3, 3] * (.04 + .96 * _ss(L[2, 3] * .25, L[2, 3], t))
                hoop = k
                r_, g_, b_ = r_ + L[3, 0] * k, g_ + L[3, 1] * k, b_ + L[3, 2] * k
                # light that runs ahead
                g = (a - a0)
                g = g - math.floor(g + .5)
                g *= TAU * r
                for c in range(pulses.shape[0]):
                    if pulses[c, 2] > 0 and not land:
                        k = (g - pulses[c, 0]) / pulses[c, 1]
                        k = math.exp(-k * k) * pulses[c, 2]
                        e = k * (.30 + 1.3 * face)
                        k *= line
                        r_, g_, b_ = r_ + col[0] * e + L[4, 0] * k, g_ + col[1] * e + L[4, 1] * k, b_ + col[2] * e + L[4, 2] * k
                if L[8, 0] > 0 and r < EDGE:                 # the shine of vinyl: two fans of light that stay while the record turns under them
                    k = math.cos(2 * (a * TAU - L[8, 1]))
                    k = k * k * k * k if k > 0 else 0.
                    k = 1 - L[8, 0] + L[8, 0] * (.62 + 1.5 * k)
                    if r < LABEL:
                        k = 1.
                    r_, g_, b_ = r_ * k, g_ * k, b_ * k
                if L[9, 3] > .5 and not land:                # and it shows its bands: five pieces, a dark gap between two of them
                    g = (r - INNER) / (EDGE - INNER) * 5.
                    g = abs(g - math.floor(g + .5))
                    k = (.16 + .84 * _ss(.05, .17, g)) * (.80 + .9 * _ss(.10, .16, g) * _ss(.34, .20, g))
                    r_, g_, b_ = r_ * k, g_ * k, b_ * k
                if L[9, 2] > 0:                              # the last hit runs out over everything
                    k = (r - L[9, 0]) / L[9, 1]
                    k = math.exp(-k * k) * L[9, 2] * (.4 + line)
                    r_, g_, b_ = r_ + L[3, 0] * k, g_ + L[3, 1] * k, b_ + L[3, 2] * k
                # black gloss: it shows the sky
                if L[5, 2] > 0:
                    k = 2 * face
                    ax, ay, az = dx + n0 * k, dy + n1 * k, dz + n2 * k
                    _sky(ax, ay, az, S, ref)
                    k = 1 - face
                    k = k * k
                    k = (.10 + .90 * k * k) * L[5, 2] * _ss(-.35, .30, ay)
                    r_, g_, b_ = r_ + ref[0] * k, g_ + ref[1] * k, b_ + ref[2] * k
                # green wire: lines only
                if wire > 0:
                    k = 1.15 * line * (.35 + .9 * near) * (1 - .7 * L[4, 3]) + (.95 * cross + .55 * fine) * (1 - .8 * L[4, 3]) + 1.1 * edge * L[4, 3] + .012 + .72 * clap * (.10 + .90 * _ss(5., 22., t)) + .22 * kick * face
                    r_, g_, b_ = r_ * (1 - wire) + wire * L[0, 0] * k, g_ * (1 - wire) + wire * L[0, 1] * k, b_ * (1 - wire) + wire * L[0, 2] * k
                k = math.exp(-t * L[6, 0])
                r_, g_, b_ = r_ * k + sky[0] * (1 - k) * L[6, 1], g_ * k + sky[1] * (1 - k) * L[6, 1], b_ * k + sky[2] * (1 - k) * L[6, 1]
                mat = 12 if wire > .5 else 5
                if hoop > .5:
                    mat = 11
                z = t
            for j in range(2):
                for i in range(2):
                    yp, xp = 2 * yy + j, 2 * xx + i
                    C[yp, xp, 0], C[yp, xp, 1], C[yp, xp, 2] = r_, g_, b_
                    M[yp, xp] = mat
                    Z[yp, xp] = z


@njit(**JIT_OPTS)
def clear(p, T, G, q, E, room):
    """The groove pushes the lens: never nearer to a wall than room."""
    e = .05
    for k in range(6):
        d = _field(p[0], p[1], p[2], T, G, q, E)
        if d >= room:
            break
        n0 = _field(p[0] + e, p[1], p[2], T, G, q, E) - _field(p[0] - e, p[1], p[2], T, G, q, E)
        n1 = _field(p[0], p[1] + e, p[2], T, G, q, E) - _field(p[0], p[1] - e, p[2], T, G, q, E)
        n2 = _field(p[0], p[1], p[2] + e, T, G, q, E) - _field(p[0], p[1], p[2] - e, T, G, q, E)
        i = (room - d) * .8 / math.sqrt(n0 * n0 + n1 * n1 + n2 * n2 + 1e-12)
        p[0], p[1], p[2] = p[0] + n0 * i, p[1] + n1 * i, p[2] + n2 * i


# ================================================================ the needle
@njit(**IN)
def _cone(px, py, pz, ax, ay, az, bx, by, bz, r1, r2):
    """A round cone from a to b."""
    bax, bay, baz = bx - ax, by - ay, bz - az
    pax, pay, paz = px - ax, py - ay, pz - az
    l2 = bax * bax + bay * bay + baz * baz
    h = _sat((pax * bax + pay * bay + paz * baz) / l2)
    dx, dy, dz = pax - bax * h, pay - bay * h, paz - baz * h
    return math.sqrt(dx * dx + dy * dy + dz * dz) - (r1 + (r2 - r1) * h), h


@njit(**JIT_OPTS)
def _needle(x, y, z):
    """The needle in its own room: the tip in the origin, y up, z the way it goes. -> distance, part (0 diamond, 1 cantilever, 2 body, 3 arm), place along the part"""
    # the diamond: eight faces to a blunt tip
    a = math.atan2(x, z)
    k = PI / 4
    a = a - math.floor(a / k + .5) * k
    r = math.sqrt(x * x + z * z) * math.cos(a)
    c = r * .930 - (y + 2.) * .366 - 1.6
    c = max(c, -y - 1., y - 26.)
    best, part, h = c, 0, y / 26.
    d, q = _cone(x, y, z, 0., 25., -2., 0., 56., -58., 3.6, 3.6)
    if d < best:
        best, part, h = d, 1, q
    # the cartridge: a box with its nose down; h is how far the nearest edge is
    u, v = y - 70., z + 112.
    u, v = u * .978 - v * .208, u * .208 + v * .978
    u, v, a = abs(u) - 17., abs(v) - 66., abs(x) - 27.
    d = math.sqrt(max(u, 0.) ** 2 + max(v, 0.) ** 2 + max(a, 0.) ** 2) + min(max(u, v, a), 0.)
    if d < best:
        best, part, h = d, 2, max(0., -(u + v + a - max(u, v, a) - min(u, v, a)))
    d, q = _cone(x, y, z, 0., 88., -170., 0., 190., -1150., 13., 13.)
    if d < best:
        best, part, h = d, 3, q
    return best, part, h


@njit(**JIT_OPTS)
def needle(C, M, Z, cam, N, L, S, look, far):
    """Paint the needle over what is there, unless something stands in front of it. N: tip, right, up, way (12 numbers). look: gain, wire, glow of the rings, hue of the diamond (rgb), edge light"""
    px, py, pz = cam[0] - N[0], cam[1] - N[1], cam[2] - N[2]
    ox, oy, oz = px * N[3] + py * N[4] + pz * N[5], px * N[6] + py * N[7] + pz * N[8], px * N[9] + py * N[10] + pz * N[11]
    rx, ry, rz, ux, uy, uz, fx, fy, fz, foc, cx, cy = cam[3], cam[4], cam[5], cam[6], cam[7], cam[8], cam[9], cam[10], cam[11], cam[12], cam[13], cam[14]
    ref = np.zeros(3)
    for yy in range(H):
        for xx in range(W):
            sx, sy = (xx + .5 - cx) / foc, (cy - yy - .5) / foc
            wx, wy, wz = rx * sx + ux * sy + fx, ry * sx + uy * sy + fy, rz * sx + uz * sy + fz
            i = 1 / math.sqrt(wx * wx + wy * wy + wz * wz)
            wx, wy, wz = wx * i, wy * i, wz * i
            dx, dy, dz = wx * N[3] + wy * N[4] + wz * N[5], wx * N[6] + wy * N[7] + wz * N[8], wx * N[9] + wy * N[10] + wz * N[11]
            most = min(far, Z[2 * yy, 2 * xx])
            t, hit, part, h = .2, False, 0, 0.
            for k in range(70):
                d, part, h = _needle(ox + dx * t, oy + dy * t, oz + dz * t)
                if d < .002 * t + .01:
                    hit = True
                    break
                t += d * .95
                if t > most:
                    break
            if not hit or t > most:
                continue
            x, y, z = ox + dx * t, oy + dy * t, oz + dz * t
            e = .05 + .001 * t
            n0 = _needle(x + e, y, z)[0] - _needle(x - e, y, z)[0]
            n1 = _needle(x, y + e, z)[0] - _needle(x, y - e, z)[0]
            n2 = _needle(x, y, z + e)[0] - _needle(x, y, z - e)[0]
            i = 1 / math.sqrt(n0 * n0 + n1 * n1 + n2 * n2 + 1e-12)
            n0, n1, n2 = n0 * i, n1 * i, n2 * i
            face = max(0., -(dx * n0 + dy * n1 + dz * n2))
            k = 2 * face
            ax, ay, az = dx + n0 * k, dy + n1 * k, dz + n2 * k
            vx, vy, vz = ax * N[3] + ay * N[6] + az * N[9], ax * N[4] + ay * N[7] + az * N[10], ax * N[5] + ay * N[8] + az * N[11]
            _sky(vx, vy, vz, S, ref)
            rim = 1 - face
            rim = rim * rim * rim
            foot = t / foc * math.sqrt(N[3] * N[3] + N[4] * N[4] + N[5] * N[5])
            if part == 0:                                    # every face of the diamond is another light
                a = math.floor(math.atan2(n0, n2) / (PI / 4) + .5)
                g = math.cos(a * 2.4 + look[8])
                g = .03 + .15 * g * g * g * g
                k = .5 + .5 * math.sin(a * 1.9 + 1.)
                r_ = (look[3] * (1 - .6 * k) + L[0, 0] * .6 * k) * g + ref[0] * .35
                g_ = (look[4] * (1 - .6 * k) + L[0, 1] * .6 * k) * g + ref[1] * .35
                b_ = (look[5] * (1 - .6 * k) + L[0, 2] * .6 * k) * g + ref[2] * .35
                a = math.atan2(x, z) / (PI / 4) - .5
                w = abs(a - math.floor(a + .5)) * PI / 4 * math.sqrt(x * x + z * z)
                line = 1 - _ss(foot * .7, foot * 1.8, w)
                w = abs(y / 8.67 - math.floor(y / 8.67 + .5)) * 8.67
                line = max(line, 1 - _ss(foot * .7, foot * 1.8, w))
                if look[7] > 0:                              # cut like a stone: every field is two triangles
                    q = y / 8.67
                    w = q - math.floor(q) + (1 if int(math.floor(q)) % 2 else -1) * (a - math.floor(a))
                    w = abs(w - math.floor(w + .5)) * 6.
                    line = max(line, .8 * (1 - _ss(foot * .7, foot * 1.8, w)))
                k = 1.05 * line * math.exp(-max(y, 0.) / 40.) + 1.6 * math.exp(-max(y + 1., 0.) / 3.)      # and it glows where it cuts
                r_, g_, b_ = r_ + k * look[3], g_ + k * look[4], b_ + k * look[5]
            elif part == 2:                                  # dark, and its edges are light
                k = .03 + .05 * face
                s = 0 if x > 0 else 1
                line = 1 - _ss(max(foot * .9, .5), max(foot * 2.4, 1.5), h)
                if look[7] > 0:                              # plates and joints: one sees how big it is
                    u, v = (y - 70.) * .978 - (z + 112.) * .208, (y - 70.) * .208 + (z + 112.) * .978
                    a, w = abs(n1 * .978 - n2 * .208), abs(n1 * .208 + n2 * .978)
                    q = u if a < .7 else v
                    w = x if abs(n0) < .7 and (a < .7 or w < .7) else v
                    q, w = abs(q / 8.5 - math.floor(q / 8.5 + .5)) * 8.5, abs(w / 13.5 - math.floor(w / 13.5 + .5)) * 13.5
                    line = max(line, .45 * (1 - _ss(foot * .7, foot * 1.8, min(q, w))))
                q = line * (.75 + .45 * look[2])
                r_, g_, b_ = L[s, 0] * (k + q) + ref[0] * .15, L[s, 1] * (k + q) + ref[1] * .15, L[s, 2] * (k + q) + ref[2] * .15
            else:
                s = 0 if n0 < 0 else 1
                k = .10 + .30 * face
                r_, g_, b_ = L[s, 0] * k + ref[0] * (.35 + rim), L[s, 1] * k + ref[1] * (.35 + rim), L[s, 2] * k + ref[2] * (.35 + rim)
                n = 3. if part == 1 else 9. if part == 2 else 28.
                w = abs(h * n - math.floor(h * n + .5)) / n * (61. if part == 1 else 197. if part == 2 else 922.)
                line = 1 - _ss(max(foot, 1.) * .8, max(foot, 1.) * 1.9, w)
                k = line * look[2]
                r_, g_, b_ = r_ + L[3, 0] * k, g_ + L[3, 1] * k, b_ + L[3, 2] * k
                a = math.atan2(n0, n1) * 8 / TAU
                w = abs(a - math.floor(a + .5)) * TAU / 8 * (6. if part == 1 else 19. if part == 2 else 13.)
                line = max(line, 1 - _ss(foot * .7, foot * 1.8, w))
            k = rim * look[6]
            s = 0 if n0 < 0 else 1
            r_, g_, b_ = r_ + L[s, 0] * k, g_ + L[s, 1] * k, b_ + L[s, 2] * k
            k = look[0]
            r_, g_, b_ = r_ * k, g_ * k, b_ * k
            if look[1] > 0:
                k = (.05 + 1.1 * line + .5 * rim) * look[0]
                q = look[1]
                r_, g_, b_ = r_ * (1 - q) + q * L[0, 0] * k, g_ * (1 - q) + q * L[0, 1] * k, b_ * (1 - q) + q * L[0, 2] * k
            k = math.exp(-t * L[6, 0] * .45)
            mat = 12 if look[1] > .5 else 7 if part == 0 else 8
            for j in range(2):
                for i in range(2):
                    yp, xp = 2 * yy + j, 2 * xx + i
                    C[yp, xp, 0], C[yp, xp, 1], C[yp, xp, 2] = r_ * k, g_ * k, b_ * k
                    M[yp, xp] = mat
                    Z[yp, xp] = t
