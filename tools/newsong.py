"""Measures a song: its exact tempo, where bar 0 begins, where the drops are. The first step to a film on a song of your own.

    python tools/newsong.py /path/to/song.mp3                    only measures
    python tools/newsong.py /path/to/song.mp3 --tempo 120 140    look for a tempo between these (without it: 160 to 186)
    python tools/newsong.py /path/to/song.mp3 --bar0 0.345       if it mistakes another beat for the first of a bar: say where bar 0 begins (seconds)
    python tools/newsong.py /path/to/song.mp3 --save mysong      also writes songs/mysong.flac, cut so that bar 0 begins at 0.00 s

After that: write the tempo into BPM in engine/films.py, and its drums into engine/xmas/songs.py (a function like bareup_drums). Always check the result with your
ears: which beat is the first of a bar is the hardest part, and it is wrong for some songs. The tempo and the beat itself are mostly right."""
import argparse
import subprocess
from pathlib import Path

import numpy as np

from common import films, run, sound

SR = 44100


def attacks(x):
    """When something starts above 2 kHz (seconds, to the millisecond), and how strongly."""
    n, hop, w = 256, 64, np.hanning(256).astype(np.float32)
    part = np.lib.stride_tricks.sliding_window_view(x, n)[::hop]
    e = np.concatenate([(np.abs(np.fft.rfft(part[i:i + 20000] * w, axis=1))[:, 12:] ** 2).sum(1) for i in range(0, len(part), 20000)])
    e = np.log10(e + 1e-4)
    d = np.maximum(e[4:] - e[:-4], 0)
    on = d > np.percentile(d, 97)
    return ((np.arange(len(d)) + 4) * hop / SR + n / 2 / SR)[on], d[on]


def tempo(t, d, lo, hi):
    """The tempo whose beats, halves and quarters meet the most attacks. -> exact, rounded, candidates"""
    def fits(b):
        p = 2 * np.pi * t * b / 30
        return sum(abs((d * np.exp(1j * k * p)).sum()) for k in (1, 2, 4))
    grid = np.arange(lo, hi, .012)
    v = np.array([fits(b) for b in grid])
    order, best = np.argsort(-v), []
    for j in order:
        if all(abs(grid[j] - grid[i]) > .6 for i in best):
            best.append(j)
        if len(best) == 4:
            break
    b = grid[order[0]]
    for step in (.003, .0006):
        near = b + np.arange(-8, 9) * step
        b = near[np.argmax([fits(q) for q in near])]
    whole = round(b) if abs(b - round(b)) < .025 else round(b * 2) / 2 if abs(b * 2 - round(b * 2)) < .04 else round(b, 3)
    return b, whole, [(grid[j], v[j] / v[order[0]]) for j in best]


def phase(t, d, beat):
    """Where in a beat most attacks are, in seconds."""
    h = np.bincount(((t % beat) / beat * 688).astype(int) % 688, d, 688)
    return np.convolve(np.r_[h[-6:], h, h[:6]], np.hanning(13), "same")[6:-6].argmax() / 688 * beat


def measure(path, lo, hi, bar0=None):
    x = sound(path, SR, stereo=True).mean(1)
    length = len(x) / SR
    t, d = attacks(x)
    exact, bpm, best = tempo(t, d, lo, hi)
    print(f"{Path(path).name}: {length:.1f} s\ntempo {bpm} (measured: {exact:.4f}); others: " + ", ".join(f"{b:.2f} ({100 * v:.0f}%)" for b, v in best[1:]))
    beat = 60 / bpm
    line = phase(t, d, beat)
    parts = [phase(t[q], d[q], beat) for a in np.arange(6) * length / 6 for q in [(t >= a) & (t < a + length / 6)]]
    print("the beat, in six parts of the song: " + " ".join(f"{((p - line + beat / 2) % beat - beat / 2) * 1000:+.0f}" for p in parts) + " ms from the average (large numbers: the tempo changes, or it is wrong)")
    # drums and loudness, a hundred times a second and more
    n, hop, w = 1024, 220, np.hanning(1024).astype(np.float32)
    hz, part = np.fft.rfftfreq(n, 1 / SR), np.lib.stride_tricks.sliding_window_view(np.pad(x, (n // 2, n)), n)[::hop]
    M = np.concatenate([np.abs(np.fft.rfft(part[i:i + 4000] * w, axis=1)).astype(np.float32) for i in range(0, len(part), 4000)])
    T = np.arange(len(M)) * hop / SR
    band = lambda a, c: (M[:, (hz >= a) & (hz < c)] ** 2).sum(1)

    def rise(e, lag=3):
        v, q = np.log1p(e / (np.percentile(e, 90) * .03 + 1e-9)), np.zeros(len(e))
        q[lag:] = np.maximum(v[lag:] - v[:-lag], 0)
        return q
    low, body, high = map(rise, (band(40, 130), band(150, 420), band(2000, 8000)))
    kick, snare = low * (.4 + high * .5), np.sqrt(body * high)
    kick, snare = kick / np.percentile(kick, 99.3), snare / np.percentile(snare, 99.3)
    sub, tone, air = band(25, 90), band(300, 3400), band(6000, 16000)
    def at(e, beats):
        return np.array([e[a:c].max(initial=0) for a, c in zip(np.searchsorted(T, beats - .018), np.searchsorted(T, beats + .030))])
    half = (line + beat / 2) % beat                                       # bright hats between the beats can be louder than the beats: the kicks decide
    if at(kick, np.arange(half, length - beat, beat)).mean() > 1.2 * at(kick, np.arange(line, length - beat, beat)).mean():
        line = half
    if beat - line < .02:                                                 # a hair before the beat
        line -= beat
    beats = np.arange(max(line, 0), length - beat, beat)
    k, s = at(kick, beats), at(snare, beats)
    bass = np.array([sub[np.searchsorted(T, b):np.searchsorted(T, b + beat)].mean() for b in beats])
    loud = bass > np.percentile(bass, 45)
    one = [sum(((k[o::4] - .7 * s[o::4]) * loud[o::4]).mean() if q == 0 else (s[o + q::4] * loud[o + q::4]).mean() if q in (1, 3) else -.6 * (k[o + q::4] * loud[o + q::4]).mean() for q in range(4)) for o in range(4)]
    bar, t0 = 4 * beat, line + int(np.argmax(one)) * beat
    while t0 - bar > -.12:
        t0 -= bar
    t0 = t0 if bar0 is None else bar0
    print("which beat is the first of a bar (check this with your ears): " + " ".join(f"{q:.2f}" for q in one) + f" -> bar 0 begins at {t0:.4f} s, a bar is {bar:.6f} s")
    # power, bar by bar
    m = int((length - t0) / bar)
    db = lambda e, q: 10 * np.log10(e[q].mean() + 1e-9)
    F = np.array([[db(sub, q), db(tone, q), db(air, q), kick[q].mean() * 10 + snare[q].mean() * 10] for i in range(m) for q in [(T >= t0 + i * bar) & (T < t0 + (i + 1) * bar)]])
    F[:, :3] = np.maximum(F[:, :3] - np.percentile(F[:, :3], 95, axis=0), -30)
    F[:, 3] /= np.percentile(F[:, 3], 95)
    power = np.clip(1 + F[:, 0] / 24, 0, 1) * .4 + np.clip(1 + F[:, 2] / 20, 0, 1) * .25 + np.clip(F[:, 3], 0, 1.2) * .35
    jump = np.array([power[i:i + 4].mean() - power[max(i - 2, 0):i].mean() if i > 1 else 0 for i in range(m)])
    new = np.r_[0, np.abs(np.diff(F / (6, 6, 6, .25), axis=0)).sum(1)]
    print(f"phrases of eight bars begin on bar {int(np.argmax([new[p::8].mean() for p in range(8)]))}, and every eight after it")
    drops = [i for i in range(2, m - 3) if jump[i] > .16 and jump[i] == jump[max(0, i - 3):i + 4].max()]
    print("drops: " + (", ".join(f"bar {i} ({int((t0 + i * bar) // 60)}:{(t0 + i * bar) % 60:05.2f})" for i in drops) or "none found"))
    print("power, every four bars, 0 to 9: " + " ".join(f"{i}:{power[i:i + 4].mean() * 9:.0f}" for i in range(0, m, 4)))
    long = min(m - 1, int(56 / bar))
    runs = sorted(((power[i:i + long].mean() + .10 * sum(i < q < i + long - 6 for q in drops), i) for i in range(max(1, m - long))), reverse=True)
    print(f"the strongest {long} bars (a film of a minute) begin at bar " + ", ".join(str(i) for _, i in runs[:4]))
    return t0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", type=Path)
    p.add_argument("--tempo", type=float, nargs=2, default=(160, 186), metavar=("LOW", "HIGH"))
    p.add_argument("--bar0", type=float)
    p.add_argument("--save", metavar="NAME")
    q = p.parse_args()
    t0 = measure(q.file, *q.tempo, q.bar0)
    if q.save:
        to = films.SONGS / f"{q.save}.flac"
        if to.exists():
            raise films.Missing(f"{to} is there already. Take another name, or move it away.")
        to.parent.mkdir(parents=True, exist_ok=True)
        cut, pad = (["-ss", f"{t0:.6f}"], []) if t0 > 0 else ([], ["-af", f"adelay={-t0 * 1000:.3f}:all=1"] if t0 < 0 else [])
        subprocess.run([films.ffmpeg(), "-v", "error", *cut, "-i", str(q.file), "-map", "0:a:0", "-ar", str(SR), *pad, "-c:a", "flac", str(to)], check=True)
        print(f"written: {to}")


if __name__ == "__main__":
    run(main)
