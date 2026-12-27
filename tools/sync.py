"""Do picture and sound of a finished film hit the bar?

    python tools/sync.py films/bareup_rave.mp4 54 64 80 96     around these bars: when the picture jumps, when the sound rises
    python tools/sync.py films/bareup_rave.mp4 64-72           over a whole stretch: how far the snares are from the beat, on average

Bars are bars of the song. The film has to have the name it got from render.py, so that the tool knows its song and its first bar (or --as <film>)."""
import sys
from pathlib import Path

import numpy as np

from common import SR, film, films, fps, frames, run, sound


def single(path, rate, bar, b0, b):
    t = (b - b0) * bar
    t0 = max(0, round((t - .25) * rate) / rate)
    v, a = frames(path, 54, 96, start=t0, seconds=.5).astype(float), sound(path, start=t0, seconds=.5)
    i = np.abs(np.diff(v, axis=0)).mean((1, 2)).argmax() + 1
    e = np.sqrt(np.convolve(a ** 2, np.ones(96) / 96, "same"))
    k = np.maximum(e[240:] - e[:-240], 0).argmax() + 240
    print(f"bar {b:7.2f} at {t:7.3f} s: the picture jumps {1000 * (t0 + i / rate - t):+4.0f} ms, the sound rises {1000 * (t0 + k / SR - t):+4.0f} ms, light {v[i - 1].mean():.0f} -> {v[i].mean():.0f}")


def many(path, bar, b0, a, b, s):
    x = sound(path)
    X, hz = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    e = np.sqrt(np.convolve(np.fft.irfft(X * ((hz > 1500) & (hz < 6000)), len(x)) ** 2, np.ones(240) / 240, "same"))
    w, rows = int(.06 * SR), []
    for q in np.unique(s.snares) / 4:
        i = int((q - b0) * bar * SR)
        if a <= q < b and i - w >= 0 and i + w < len(e):
            rows.append(e[i - w:i + w] / (e[i - w:i + w].max() + 1e-9))
    if not rows:
        sys.exit("The film has no snares in these bars.")
    k = np.gradient(np.convolve(np.median(rows, 0), np.ones(200) / 200, "same"))[100:-100].argmax() + 100
    print(f"over {len(rows)} snares the sound rises {1000 * (k - w) / SR:+.0f} ms from the beat")


def main():
    words = sys.argv[1:]
    name = words.pop(words.index("--as") + 1) if "--as" in words else Path(words[0]).stem if words else ""
    words = [w for w in words if w != "--as"]
    if len(words) < 2:
        sys.exit(__doc__)
    f, path = film(name), words[0]
    bar = 240 / films.BPM[f["song"]]
    d = films.open_film(f) if f["pages"] or any("-" in w for w in words[1:]) else None
    b0 = d.t0 / bar if f["pages"] else (f["cut"] or f["bars"])[0]
    for w in words[1:]:
        a, _, b = w.partition("-")
        many(path, bar, b0, float(a), float(b), d.m.score() if f["pages"] else d.c.score) if b else single(path, fps(path), bar, b0, float(a))


if __name__ == "__main__":
    run(main)
