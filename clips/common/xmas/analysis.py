"""Listen to a track: tempo, beat grid, kicks, snares, sections and drops.

Everything is computed ahead of the render, so the picture can start sucking
itself inwards before a drop and blow up on the exact frame the bass lands.
"""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field

import numpy as np

SR = 44100
HOP = 245                    # 180 analysis frames per second
AR = SR / HOP


def ffmpeg_exe():
    import shutil
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def decode(path):
    cmd = [ffmpeg_exe(), "-v", "error", "-i", str(path), "-vn", "-ac", "1",
           "-ar", str(SR), "-f", "f32le", "-"]
    raw = subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def stft_mag(x, n):
    """Magnitudes at AR frames per second, window centred on the frame time."""
    pad = np.pad(x, (n // 2, n))
    count = len(x) // HOP + 1
    win = np.hanning(n).astype(np.float32)
    out = np.empty((count, n // 2 + 1), np.float32)
    for a in range(0, count, 4096):
        idx = np.arange(a, min(count, a + 4096)) * HOP
        out[a:a + len(idx)] = np.abs(np.fft.rfft(pad[idx[:, None] + np.arange(n)] * win, axis=1))
    return out * (2.0 / n)


def band(mag, n, lo, hi):
    f = np.fft.rfftfreq(n, 1 / SR)
    sel = (f >= lo) & (f < hi)
    return np.sqrt((mag[:, sel] ** 2).sum(1))


def smooth(x, seconds, rate):
    k = max(1, int(round(seconds * rate)))
    if k == 1:
        return x
    w = np.hanning(k + 2)[1:-1]
    return np.convolve(np.pad(x, (k, k), mode="edge"), w / w.sum(), "same")[k:-k]


def norm(x, lo=5, hi=98):
    a, b = np.percentile(x, [lo, hi])
    return np.clip((x - a) / max(b - a, 1e-9), 0, 1.25)


def flux(env, lag=3):
    """Rise of the log envelope, half-wave rectified."""
    e = np.log1p(env / (np.percentile(env, 90) * 0.05 + 1e-9))
    d = np.zeros_like(e)
    d[lag:] = np.maximum(0, e[lag:] - e[:-lag])
    return d


def peaks(x, thresh, gap):
    c = np.flatnonzero((x[1:-1] >= x[:-2]) & (x[1:-1] > x[2:]) & (x[1:-1] > thresh)) + 1
    keep = []
    for i in c[np.argsort(-x[c])]:
        if all(abs(i - j) >= gap for j in keep[-400:]) and all(abs(i - j) >= gap for j in keep):
            keep.append(i)
    return np.array(sorted(keep), int)


@dataclass
class Track:
    duration: float
    bpm: float
    t0: float                       # time of a phrase-aligned downbeat
    beats: np.ndarray               # beat times, beats[k] is beat k + first
    first: int                      # index of beats[0] relative to t0
    env: dict = field(default_factory=dict)      # name -> AR-rate envelope
    spectrum: np.ndarray | None = None           # AR-rate x 32
    kicks: np.ndarray | None = None              # (time, strength)
    snares: np.ndarray | None = None
    hats: np.ndarray | None = None
    drops: list = field(default_factory=list)
    sections: list = field(default_factory=list)
    drive: np.ndarray | None = None

    def beatpos(self, t):
        k = np.arange(len(self.beats)) + self.first
        per = 60 / self.bpm
        b = np.interp(t, self.beats, k)
        b = np.where(t < self.beats[0], k[0] + (t - self.beats[0]) / per, b)
        return np.where(t > self.beats[-1], k[-1] + (t - self.beats[-1]) / per, b)

    def time(self, beat):
        k = np.arange(len(self.beats)) + self.first
        per = 60 / self.bpm
        beat = np.asarray(beat, float)
        t = np.interp(beat, k, self.beats)
        t = np.where(beat < k[0], self.beats[0] + (beat - k[0]) * per, t)
        return np.where(beat > k[-1], self.beats[-1] + (beat - k[-1]) * per, t)

    def at(self, name, t):
        e = self.env[name]
        return np.interp(np.asarray(t) * AR, np.arange(len(e)), e)

    def report(self):
        def ts(s):
            return f"{int(s // 60)}:{s % 60:05.2f}"
        rows = [f"length {ts(self.duration)}   tempo {self.bpm:.2f} BPM   "
                f"{len(self.kicks)} kicks, {len(self.snares)} snares"]
        for s in self.sections:
            rows.append(f"  {ts(s['t0'])} - {ts(s['t1'])}  {s['kind']:<6} "
                        f"{s['bars']:>3} bars  energy {s['energy']:.2f}")
        for d in self.drops:
            rows.append(f"  DROP at {ts(d['t'])}  strength {d['strength']:.2f}  "
                        f"build {d['build']} bars")
        return "\n".join(rows)


def _tempo(on, lo, hi):
    """Constant tempo from the spectrum of the onset curve, then refined."""
    t = np.arange(len(on)) / AR
    x = on - smooth(on, 1.0, AR)
    x = x * np.hanning(len(x)) ** 0.25

    def power(bpms):
        s = np.zeros(len(bpms))
        for k, bpm in enumerate(bpms):
            for h, w in ((0.5, .6), (1, 1.), (2, .8), (4, .4)):
                s[k] += w * abs(np.dot(x, np.exp(-2j * np.pi * bpm / 60 * h * t)))
        return s
    # Decimate for the coarse pass.
    full_t, full_x = t, x
    grid = np.arange(lo, hi, 0.06)
    p = power(grid)
    b = grid[p.argmax()]
    for step in (0.01, 0.002):
        g = b + np.arange(-8, 9) * step
        b = g[power(g).argmax()]
    return float(b)


def _fold(x, beat, bins, span):
    """Average x over a repeating span of beats."""
    k = np.floor((beat % span) / span * bins).astype(int) % bins
    return np.bincount(k, x, bins) / np.maximum(1, np.bincount(k, minlength=bins))


def _grid(low, mid, on, bpm, duration):
    """Beat times that follow small drifts, with beat 0 on a one."""
    per = 60 / bpm
    t = np.arange(len(on)) / AR
    bins = 64
    prof = _fold(on, t / per, bins, 1.0)
    base = (np.convolve(np.r_[prof[-2:], prof, prof[:2]], [.1, .2, .4, .2, .1], "same")[2:-2].argmax() + .5) / bins
    # Track the phase in 12 s windows, never moving more than a fifth of a beat.
    centres, offs, weights = [], [], []
    for c in np.arange(6, max(duration - 4, 6.1), 4.0):
        sel = slice(int(max(0, c - 6) * AR), int((c + 6) * AR))
        if on[sel].sum() < 1e-6:
            continue
        p = _fold(on[sel], t[sel] / per - base + .5, bins, 1.0)
        w = np.exp(-0.5 * ((np.arange(bins) + .5) / bins - .5) ** 2 / .09 ** 2)
        q = np.convolve(np.r_[p[-1:], p, p[:1]], [.25, .5, .25], "same")[1:-1] * w
        k = int(q.argmax())
        centres.append(c); offs.append((k + .5) / bins - .5); weights.append(q[k] / (p.mean() + 1e-9))
    if centres:
        centres, offs, weights = map(np.array, (centres, offs, weights))
        good = weights > np.percentile(weights, 25)
        a = np.vstack([centres[good], np.ones(good.sum())]).T
        slope, icpt = np.linalg.lstsq(a, offs[good], rcond=None)[0]
        resid = offs - (slope * centres + icpt)
        wobble = np.abs(resid[good]).mean()
        drift = slope * t + icpt if wobble < .05 else np.interp(t, centres, smooth(offs, 6, 1))
    else:
        drift = np.zeros(len(t))
    phase = t / per - base - drift
    ks = np.arange(np.ceil(phase[0]), np.floor(phase[-1]) + 1)
    return np.interp(ks, phase, t), ks.astype(int)


def _downbeat(kick, snare, energy, beats):
    """Which of four beats is the one: drum pattern plus where the energy jumps."""
    at = np.clip(np.round(beats * AR).astype(int), 0, len(kick) - 1)
    def near(x, i, r=5):
        return np.max([x[np.clip(i + d, 0, len(x) - 1)] for d in range(-r, r + 1)], 0)
    k, s = near(kick, at), near(snare, at)
    half = np.round((beats + np.gradient(beats) / 2) * AR).astype(int)
    kh = near(kick, half)
    per_beat = np.add.reduceat(energy, at) / np.maximum(1, np.diff(np.r_[at, len(energy)]))
    score = np.zeros(4)
    for o in range(4):
        i = (np.arange(len(beats)) - o) % 4
        drum = (k[i == 0].mean() + .7 * kh[i == 2].mean() + s[i == 1].mean() + s[i == 3].mean()
                - s[i == 0].mean() - .7 * s[i == 2].mean() - .6 * k[i == 1].mean() - .4 * kh[i == 0].mean())
        jumps = []
        for b in np.flatnonzero(i == 0):
            if 8 <= b < len(beats) - 8:
                jumps.append(per_beat[b:b + 8].mean() - per_beat[b - 4:b].mean())
        jumps = np.sort(np.abs(jumps))[-6:] if jumps else np.zeros(1)
        score[o] = drum / (k.mean() + s.mean() + 1e-9) + 1.5 * np.mean(jumps)
    return int(score.argmax())


def analyse(path, bpm=None, bpm_range=(160, 184), drops=None):
    x = decode(path)
    peak = np.abs(x).max() + 1e-9
    x /= peak
    duration = len(x) / SR
    n1, n2 = 1024, 4096
    m1, m2 = stft_mag(x, n1), stft_mag(x, n2)

    low_fast = band(m1, n1, 30, 140)
    body = band(m1, n1, 160, 480)
    crack = band(m1, n1, 1800, 8000)
    air = band(m1, n1, 8500, 17000)
    f_low, f_body, f_crack, f_air = map(flux, (low_fast, body, crack, air))
    f_all = flux(band(m1, n1, 30, 16000))
    f_kick = f_low * (0.4 + f_all) / (1 + 1.2 * f_crack)
    f_snare = np.sqrt(f_body * f_crack) * (0.5 + f_all)
    for f in (f_low, f_kick, f_snare, f_air):
        f /= np.percentile(f, 99.3) + 1e-9
    on = np.clip(f_kick, 0, 1.5) + np.clip(f_snare, 0, 1.5) + .25 * np.clip(f_air, 0, 1)

    bpm = float(bpm) if bpm else _tempo(on, *bpm_range)
    beats, ks = _grid(f_kick, f_snare, on, bpm, duration)

    e_low = band(m2, n2, 30, 150)
    rms = np.sqrt(np.maximum(smooth(band(m2, n2, 30, 16000) ** 2, .15, AR), 0))
    db = 20 * np.log10(rms + 1e-5)
    perc = smooth(np.clip(f_snare, 0, 1.2) + .4 * np.clip(f_air, 0, 1) + .6 * np.clip(f_kick, 0, 1.2), .7, AR)
    loud = np.clip((db - np.percentile(db, 97) + 24) / 24, 0, 1.1)
    drive_ar = .45 * norm(smooth(e_low, .35, AR), 5, 90) + .25 * norm(perc, 5, 92) + .30 * loud

    one = _downbeat(f_kick, f_snare, drive_ar, beats)
    ks = ks - ks[one]
    # Bars, and the 8-bar phrase they belong to.
    bar_k = np.arange(int(np.ceil(ks[0] / 4)), int(ks[-1] // 4) + 1)
    bar_t = np.interp(bar_k * 4, ks, beats)
    edge = np.clip(np.round(np.r_[bar_t, duration] * AR).astype(int), 0, len(drive_ar) - 1)
    drive = np.array([drive_ar[a:max(b, a + 1)].mean() for a, b in zip(edge[:-1], edge[1:])])
    n = len(drive)

    def med(a, b):
        a, b = max(a, 0), min(b, n)
        return float(np.median(drive[a:b])) if b > a else 0.
    jump = np.array([med(b, b + 8) - med(b - 4, b) if b >= 2 else 0 for b in range(n)])
    step = np.array([med(b, b + 2) - med(b - 1, b) if b >= 2 else 0 for b in range(n)])
    novelty = np.maximum(jump, 0) + .5 * np.maximum(step, 0)
    phrase = max(range(8), key=lambda p: np.sort(np.abs(jump[p::8]) + .5 * np.abs(step[p::8]))[-6:].sum())
    ks = ks - (bar_k[phrase % n]) * 4
    bar_k = bar_k - bar_k[phrase % n]

    # Drops: the energy steps up and stays up.
    found = []
    hi_level = np.percentile(drive, 80)
    if drops:
        for t in drops:
            found.append(int(np.abs(bar_t - t).argmin()))
    else:
        bonus = np.where(bar_k % 8 == 0, 1.25, np.where(bar_k % 4 == 0, 1.08, .8))
        for b in np.argsort(-novelty * bonus):
            if novelty[b] * bonus[b] < .24 or med(b, b + 8) < .72 * hi_level or b < 4 or n - b < 8:
                continue
            if all(abs(b - o) >= 12 for o in found):
                found.append(int(b))
            if len(found) == 5:
                break
    found.sort()

    lo_level = np.percentile(drive, 15)
    thr = lo_level + .55 * (hi_level - lo_level)
    cuts = {0: "intro"}
    for i, b in enumerate(found):
        cuts[b] = "drop"
        end = found[i + 1] if i + 1 < len(found) else n
        fall = next((c for c in range(b + 8, end) if med(c, c + 4) < thr), None)
        if fall is not None:
            near8 = [c for c in range(fall - 2, fall + 3) if b < c < end and bar_k[c] % 4 == 0]
            cuts[near8[0] if near8 else fall] = "break"
    marks = sorted(cuts)
    if found and cuts[marks[-1]] == "break":
        cuts[marks[-1]] = "outro"
    sections = []
    for a, b in zip(marks, marks[1:] + [n]):
        sections.append(dict(kind=cuts[a], bar0=int(bar_k[a]), bars=b - a,
                             t0=float(bar_t[a]) if a else 0.,
                             t1=float(bar_t[b]) if b < n else duration,
                             energy=float(np.mean(drive[a:b]))))

    def strength(f):
        return np.clip(f, 0, 1.4)
    kp = peaks(f_kick, .22, int(.085 * AR))
    sp = peaks(f_snare, .26, int(.12 * AR))
    hp = peaks(f_air, .25, int(.05 * AR))
    # The same hit cannot be both: the louder reading wins.
    kp = np.array([k for k in kp if not np.any((np.abs(sp - k) < .05 * AR) & (f_snare[sp] > .8 * f_kick[k]))], int)

    def table(p, f):
        # The flux peak trails the attack by about half its lag.
        return np.stack([np.maximum(p / AR - 1.0 / AR, 0), strength(f[p])], 1) if len(p) else np.zeros((0, 2))
    kicks, snares, hats = table(kp, f_kick), table(sp, f_snare), table(hp, f_air)

    dl = []
    for b in found:
        t = float(bar_t[b])
        near = np.r_[kicks[np.abs(kicks[:, 0] - t) < .07], snares[np.abs(snares[:, 0] - t) < .07]]
        if len(near):
            t = float(near[near[:, 1].argmax(), 0])
        prev = max([m for m in marks if m < b], default=0)
        build = int(np.clip(b - prev, 2, 8))
        dl.append(dict(t=t, bar=int(bar_k[b]), strength=float(np.clip(novelty[b] / .7, .5, 1)), build=build))

    env = dict(
        sub=norm(smooth(band(m2, n2, 25, 70), .03, AR)),
        bass=norm(smooth(band(m2, n2, 40, 160), .03, AR)),
        mid=norm(smooth(band(m1, n1, 300, 2500), .05, AR)),
        lead=norm(smooth(band(m2, n2, 500, 4000), .12, AR)),
        high=norm(smooth(band(m1, n1, 4000, 12000), .02, AR)),
        loud=loud,
        drive=smooth(drive_ar, 1.2, AR),
    )
    edges = np.geomspace(35, 14000, 33)
    spec = np.stack([norm(smooth(np.log1p(band(m2, n2, a, max(b, a + 12)) * 60), .04, AR), 20, 99)
                     for a, b in zip(edges[:-1], edges[1:])], 1).astype(np.float32)
    t0 = float(np.interp(0, ks, beats))
    return Track(duration, bpm, t0, beats, int(ks[0]), env, spec, kicks, snares, hats, dl, sections, drive)


if __name__ == "__main__":
    import sys
    print(analyse(sys.argv[1]).report())
