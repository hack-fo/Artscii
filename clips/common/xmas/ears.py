"""What the music really does at every moment. The songs were taken apart into voice, synths, bass and drums; this is what each of them does.

    e = ears(s)
    e.voice e.lead e.bass e.drums e.low e.mid e.high    loudness 0..1 for every moment i of the score (low, mid, high: the drums' own bands)
    e("bass", b)                                        the same at bar b, for flights and places that are functions of the bar
    e.tone("bass", b)                                   the pitch at bar b as a MIDI number (0: none): voice, lead, bass
    e.glide("lead", b0, b1)                             -> f(b): the pitch between those bars from 0 (lowest) to 1 (highest), without gaps: for sirens
    e.hits("bass", b0, b1)                              the bars on which something starts: voice, lead, bass, low (kick), mid (clap), high
    e.words                                             (bar, syllable) of everything that is sung, by hand, exact
"""
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[2] / "common" / "xmas" / "heard"

# Fuck My Computer: what is sung, syllable by syllable. "her name" is called on every beat before the drop, higher every time.
COMPUTER = [(55.625, "I"), (55.735, "wan"), (55.85, "na"), (55.97, "f***"), (56.70, "my"), (56.79, "com"), (56.88, "pu"), (57.0, "ter"),
            (57.86, "cause"), (58.03, "no"), (58.18, "one"), (58.30, "in"), (58.38, "the"), (58.50, "world"), (58.74, "knows"), (58.89, "me"), (59.0, "bet"), (59.12, "ter"),
            (59.63, "it"), (59.72, "says"), (59.88, "my"), (59.97, "name"), (60.64, "it"), (60.75, "says")]
COMPUTER += [(b, "her name") for b in (61, 61.25, 61.5, 61.75, 62, 62.25, 62.5, 62.75, 63, 63.16, 63.28, 63.41)] + [(63.625, "I"), (63.745, "wan"), (63.86, "na")]
COMPUTER += [(b + h + q / 16, w) for b in range(64, 71) for h in (0, .5) for q, w in ((2, "I"), (5, "wanna"))]
COMPUTER += [(71 + 2 / 16, "I"), (71 + 10 / 16, "I"), (71 + 12 / 16, "wanna"), (71 + 14 / 16, "f***")]
COMPUTER += [(b + q, w) for b in (80, 82, 84, 86, 88) for q, w in ((.23, "I"), (.34, "wan"), (.45, "na"), (.62, "f***"), (1.28, "my"), (1.40, "com"), (1.48, "pu"), (1.58, "ter")) if b + q < 87 or b == 88]


class Ears:
    def __init__(self, s):
        name = {137: "computer", 134: "comedown"}[int(round(s.bpm))]
        z = np.load(HERE / f"ears_{name}.npz")
        self.s, self.bar, self.z, self.t0 = s, 4 * s.spb, z, float(z["t0"])
        t = (np.asarray(s.t) - self.t0) * 60
        for k in ("voice", "lead", "bass", "drums", "low", "mid", "high"):
            setattr(self, k, np.interp(t, np.arange(len(z[k])), z[k]))
        self.words = COMPUTER if name == "computer" else []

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
