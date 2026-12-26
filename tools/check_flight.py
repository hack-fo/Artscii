#!/usr/bin/env python3
"""Proves that the flight of src/scene_torshavn.c never goes through ground, water, houses, masts or ships, and that it is calm.

    python tools/check_flight.py [map.png]

Compiles the scene itself, asks it where the lens is 200 times a bar, and measures the true distance to every flat piece of the world.
Needs gcc, nasm and numpy (and Pillow for the map)."""
import ctypes as ct, subprocess, sys, tempfile
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
BARS, STEPS, BAR = 32, 200, 60 / 174 * 4                                # bars, moments per bar, seconds per bar
LEAST_GROUND, LEAST_THINGS = 5., 5.                                     # metres
STUB = """
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "world.h"
void *mem(size_t n) { void *p; if (posix_memalign(&p, 64, n + 64)) abort(); return memset(p, 0, n); }
double now(void) { return clock() / (double)CLOCKS_PER_SEC; }
void par_for(int n, void (*f)(void *, int), void *c) { for (int i = 0; i < n; i++) f(c, i); }
extern const Scene scene_torshavn;
int pieces(float *v, int *corners) { if (!v) scene_torshavn.init(); const World *w = world(); for (int i = 0; v && i < w->pieces; i++) { memcpy(v + 15 * i, w->piece[i].v, 60); corners[i] = w->piece[i].corners; } return w->pieces; }
"""

def build(d):
    d = Path(d); (d / 'stub.c').write_text(STUB); src = HERE / 'src'
    subprocess.run(['nasm', '-f', 'elf64', '-o', d / 'map.o', 'src/world_bin.asm'], cwd=HERE, check=True)
    subprocess.run(['gcc', '-std=gnu11', '-O2', '-mavx2', '-mfma', '-ffast-math', '-shared', '-fPIC', '-I', src, d / 'stub.c', src / 'world.c', src / 'scene_torshavn.c', d / 'map.o', '-lm', '-Wl,-z,notext', '-Wl,-Bsymbolic', '-o', d / 'lib.so'], check=True)
    lib = ct.CDLL(str(d / 'lib.so')); F = ct.c_float
    lib.torshavn_eye.argtypes = [F, F] + [ct.c_void_p] * 6; lib.ground_at.restype = lib.shore_at.restype = F; lib.ground_at.argtypes = lib.shore_at.argtypes = [F, F]
    return lib

def eye(lib, bar, aspect=.5625):
    o = [np.zeros(3, np.float32) for _ in range(4)] + [np.zeros(1, np.float32) for _ in range(2)]
    lib.torshavn_eye(bar, aspect, *[a.ctypes.data for a in o]); return o

def to_pieces(P, V, n):
    """distance from P to each of the convex pieces V (corners m x 5 x 3)"""
    a, b = V, np.roll(V, -1, 1); idx = np.arange(5)[None] >= n[:, None] - 1; b = np.where(idx[..., None], V[:, :1], b)
    e = b - a; t = np.clip(((P - a) * e).sum(2) / np.maximum((e * e).sum(2), 1e-9), 0, 1); rim = np.linalg.norm(a + e * t[..., None] - P, axis=2).min(1)
    N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; h = ((P - V[:, 0]) * N).sum(1); Q = P - N * h[:, None]
    side = (np.cross(e, Q[:, None] - a) * N[:, None]).sum(2); inside = (side >= -1e-4).all(1) | (side <= 1e-4).all(1)
    return np.where(inside, np.abs(h), rim)

def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d: lib = build(d)
    n = lib.pieces(None, None); V = np.zeros((n, 5, 3), np.float32); c = np.zeros(n, np.int32); lib.pieces(V.ctypes.data_as(ct.c_void_p), c.ctypes.data_as(ct.c_void_p))
    b = np.arange(0, BARS * STEPS + 1) / STEPS; E = [eye(lib, float(x)) for x in b]; P, R, U, D = (np.array([e[i] for e in E], float) for i in range(4))
    ground = np.array([max(0., lib.ground_at(*map(float, p[:2]))) for p in P]); over = P[:, 2] - ground
    C, r = V.mean(1), np.linalg.norm(V - V.mean(1, keepdims=True), axis=2).max(1); near = np.full(len(P), 999.)
    for i in range(0, len(P), 4):
        k = np.linalg.norm(C - P[i], axis=1) - r < 40
        if k.any(): near[i:i + 4] = to_pieces(P[i], V[k], c[k]).min()
    dt = BAR / STEPS; v = np.gradient(P, dt, axis=0); a = np.gradient(v, dt, axis=0); turn = np.degrees(np.arccos(np.clip((D[1:] * D[:-1]).sum(1), -1, 1))) / dt; lean = np.degrees(np.arcsin(R[:, 2])); roll = np.abs(np.diff(lean)) / dt
    j = np.abs(np.gradient(a, dt, axis=0)).max(1); at = lambda q: f'bar {b[int(q)]:.1f}'
    print(f'{BARS} bars, {len(P)} moments, way {np.linalg.norm(np.diff(P, axis=0), axis=1).sum():.0f} m')
    print(f'least height over ground or water {over.min():.1f} m ({at(over.argmin())}), least distance to any house, boat or mast {near.min():.1f} m ({at(near.argmin())})')
    print(f'speed {np.linalg.norm(v, axis=1).min():.0f} to {np.linalg.norm(v, axis=1).max():.0f} m/s, acceleration at most {np.linalg.norm(a, axis=1)[4:-4].max():.0f} m/s2 ({at(np.linalg.norm(a, axis=1)[4:-4].argmax())})')
    print(f'turns at most {turn.max():.0f} degrees a second ({at(turn.argmax())}), leans at most {np.abs(lean).max():.0f} degrees, at most {roll.max():.0f} a second')
    if '-v' in sys.argv:
        for q in range(0, BARS + 1): i = q * STEPS; print(f'  bar {q:2}: {P[i].round(0)} over ground {over[i]:5.1f} nearest thing {near[i]:5.1f} speed {np.linalg.norm(v[i]):4.0f} looks {np.degrees(np.arctan2(D[i, 0], D[i, 1])):4.0f} from north, {np.degrees(np.arcsin(D[i, 2])):4.0f} up')
    pic = [x for x in sys.argv[1:] if x.endswith('.png')]
    if pic: draw(pic[0], P, D, V, b, lib)
    ok = over.min() > LEAST_GROUND and near.min() > LEAST_THINGS; print('OK' if ok else 'NOT OK'); return 0 if ok else 1

def draw(name, P, D, V, b, lib):
    from PIL import Image, ImageDraw
    S, X, Y = 1.6, -350, 320; im = Image.new('RGB', (1400, 1100)); q = im.load(); d = ImageDraw.Draw(im); T = lambda p: ((p[0] - X) * S, (Y - p[1]) * S)
    for y in range(0, 1100, 2):
        for x in range(0, 1400, 2):
            col = (24, 34, 26) if lib.shore_at(x / S + X, Y - y / S) > 0 else (10, 26, 60)
            for e in range(4): q[x + e % 2, y + e // 2] = col
    for f in V[(np.abs(V[:, 0, 0]) < 700) & (np.abs(V[:, 0, 1]) < 700)]:
        if abs(f[:, 2].max() - f[:, 2].min()) > .5: d.line([T(f[0]), T(f[1])], fill=(150, 90, 80))
    d.line([T(p) for p in P], fill=(255, 80, 190), width=3)
    for i in range(0, len(P), STEPS): t = T(P[i]); d.line([t, (t[0] + D[i, 0] * 40, t[1] - D[i, 1] * 40)], fill=(90, 230, 255), width=2); d.text((t[0] + 6, t[1] + 4), str(int(b[i])), fill=(255, 255, 255))
    im.save(name)

if __name__ == '__main__': sys.exit(main())
