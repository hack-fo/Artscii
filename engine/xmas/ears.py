"""What the music really does at every moment. The songs were taken apart into voice, synths, bass and drums; this is what each of them does.

    e = ears(s)
    e.voice e.lead e.bass e.drums e.low e.mid e.high    loudness 0..1 for every moment i of the score (low, mid, high: the drums' own bands)
    e("bass", b)                                        the same at bar b, for flights and places that are functions of the bar
    e.tone("voice", b)                                  the pitch at bar b as a MIDI number (0: none). Only for "computer", and only a few seconds of it: what the films use
    e.glide("lead", b0, b1)                             -> f(b): the pitch between those bars from 0 (lowest) to 1 (highest), without gaps: for sirens
    e.hits("bass", b0, b1)                              the bars on which something starts: voice, lead, bass, low (kick), mid (clap), high
    e.sung                                              the bars on which a syllable is sung, by hand, exact
"""
import numpy as np

from . import HEARD

# "computer": the bar on which every syllable is sung (only when, not what).
SUNG = [
    55.625, 55.735, 55.85, 55.97, 56.7, 56.79, 56.88, 57, 57.86, 58.03, 58.18, 58.3, 58.38, 58.5, 58.74, 58.89, 59, 59.12, 59.63, 59.72, 59.88,
    59.97, 60.64, 60.75, 61, 61.25, 61.5, 61.75, 62, 62.25, 62.5, 62.75, 63, 63.16, 63.28, 63.41, 63.625, 63.745, 63.86, 64.125, 64.3125, 64.625,
    64.8125, 65.125, 65.3125, 65.625, 65.8125, 66.125, 66.3125, 66.625, 66.8125, 67.125, 67.3125, 67.625, 67.8125, 68.125, 68.3125, 68.625, 68.8125,
    69.125, 69.3125, 69.625, 69.8125, 70.125, 70.3125, 70.625, 70.8125, 71.125, 71.625, 71.75, 71.875, 80.23, 80.34, 80.45, 80.62, 81.28, 81.4,
    81.48, 81.58, 82.23, 82.34, 82.45, 82.62, 83.28, 83.4, 83.48, 83.58, 84.23, 84.34, 84.45, 84.62, 85.28, 85.4, 85.48, 85.58, 86.23, 86.34, 86.45,
    86.62, 88.23, 88.34, 88.45, 88.62, 89.28, 89.4, 89.48, 89.58,
]


class Ears:
    def __init__(self, s):
        name = {137: "computer", 134: "comedown"}[int(round(s.bpm))]
        z = np.load(HEARD / f"ears_{name}.npz")
        self.s, self.bar, self.z, self.t0 = s, 4 * s.spb, z, float(z["t0"])
        t = (np.asarray(s.t) - self.t0) * 60
        for k in ("voice", "lead", "bass", "drums", "low", "mid", "high"):
            setattr(self, k, np.interp(t, np.arange(len(z[k])), z[k]))
        self.sung = SUNG if name == "computer" else []

    def __call__(self, what, b):
        a = self.z[what]
        return float(np.interp((b * self.bar - self.t0) * 60, np.arange(len(a)), a))

    def tone(self, what, b):
        a = self.z["tone_" + what]
        return float(a[int(np.clip(round((b * self.bar - self.t0) * 60), 0, len(a) - 1))])

    def glide(self, what, b0, b1, soft=3):
        t = np.arange(b0, b1, 1 / 60 / self.bar)
        v = np.array([self.tone(what, b) for b in t])
        ok = v > 0
        if ok.sum() < 3:
            return lambda b: 0.
        v = np.interp(t, t[ok], v[ok])
        v = np.convolve(np.pad(v, soft, "edge"), np.ones(2 * soft + 1) / (2 * soft + 1), "valid")
        lo, hi = np.percentile(v, 3), np.percentile(v, 97)
        return lambda b: float(np.clip((np.interp(b, t, v) - lo) / max(hi - lo, 1e-6), 0, 1))

    def hits(self, what, b0, b1, least=0.):
        h = self.z[what + "_hits"]
        b = h[:, 0] / self.bar
        b = b[(b >= b0 - .01) & (b < b1 - .01) & (h[:, 1] >= least)]
        near = np.round(b * 16) / 16
        return [float(n if abs(n - v) < .030 else v) for n, v in zip(near, b)]          # what is played on a sixteenth sits on it


def ears(s):
    if not hasattr(s, "_ears"):
        s._ears = Ears(s)
    return s._ears
