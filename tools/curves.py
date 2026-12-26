#!/usr/bin/env python3
"""curves.py - finds the numbers in src/vec.h: short sums of powers that follow 2^x, log2, atan and sin. Needs numpy; not needed for building.

A sum of powers is laid through the curve by least squares, again and again; places where it is too far off count more each time, until the
error is equally large everywhere. That is the smallest largest error there is. Then every number becomes a float, the most important one
first, and the others are found once more around it."""
import numpy as np

def fit(curve, powers, a, b, least, rounds=300):
    """sum of c[i] * x^powers[i] close to curve(x) for a..b; `least` = what an error costs at x"""
    x = (a + b) / 2 + (b - a) / 2 * np.cos(np.pi * (np.arange(3000) + .5) / 3000)
    A, y, fixed = np.stack([x ** p for p in powers], 1) * least(x)[:, None], curve(x) * least(x), []
    for i in range(len(powers)):
        rest, w, best = y - A[:, :i] @ np.array(fixed, float), np.ones(len(x)), (9e9, 0)
        for _ in range(rounds):
            c = np.linalg.lstsq(A[:, i:] * np.sqrt(w)[:, None], rest * np.sqrt(w), rcond=None)[0]
            off = abs(A[:, i:] @ c - rest)
            best = min(best, (off.max(), c[0]))
            w *= (off / off.mean() + 1e-9) ** .5
            w /= w.mean()
        fixed.append(np.float32(best[1]))
    return fixed

def show(name, c, x, value, truth):
    print(f'{name:<6}', ', '.join(f'{v:.8g}f' for v in c), f'  largest error {abs(value(c, x.astype("f4")) - truth(x)).max():.1e}')

def powers(c, x):
    s = np.full_like(x, c[-1])
    for v in c[-2::-1]: s = s * x + v
    return s

x = np.linspace(0, 1, 100001)
# 2^x = 1 + x * (..), for 0..1: exactly 1 at 0
show('vexp', fit(lambda x: (2 ** x - 1) / x, range(5), 1e-6, 1, lambda x: x / 2 ** x), x, lambda c, x: (1 + x * powers(c, x)) / 2 ** x, lambda x: 1)
# log2(x) = (x - 1) * (..), for 1..2: exactly 0 at 1
show('vlog', fit(lambda x: np.log2(x) / (x - 1), range(6), 1 + 1e-7, 2, lambda x: x - 1), 1 + x, lambda c, x: (x - 1) * powers(c, x), np.log2)
# atan(x) = x + x^3 * (..), in x^2, for 0..1
show('vatan2', fit(lambda x: (np.arctan(x) - x) / x ** 3, (0, 2, 4), 1e-3, 1, lambda x: x ** 3), x, lambda c, x: x + x ** 3 * powers(c, x * x), np.arctan)
# sin(x) = x + x^3 * (..), in x^2, for 0..pi/2
show('vsin', fit(lambda x: (np.sin(x) - x) / x ** 3, (0, 2, 4, 6), 1e-2, np.pi / 2, lambda x: x ** 3), x * np.pi / 2, lambda c, x: x + x ** 3 * powers(c, x * x), np.sin)
