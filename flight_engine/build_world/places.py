"""Terrain of the wild places and of all the islands, made ready for the renderer (metres from the old town, sea at 0). Run once with geo/bin/python."""
import os as _os; WORK = _os.environ.get("XMAS_WORK", ".")                # folders of the workshop, see tools/README.txt
import json, numpy as np
from scipy import ndimage as nd
S = WORK + '/fo/'; E0, N0 = 616726.147227545, 6877132.7812506575
def load(name, sea):
    d = np.load(f'{S}npz/dem_{name}.npz'); z = d['z'] - sea; c = float(d['cell']); return z, float(d['x0']) - E0, N0 - float(d['y1']), c
def clean(z, c, keep_near=None, small=30000.):
    """sea to -6 m, falling away from the shore; holes in the model are filled with sea or with their surroundings"""
    bad = ~np.isfinite(z); land = np.where(bad, False, z > 1.6); lab, n = nd.label(land); area = nd.sum(land, lab, np.arange(1, n + 1)) * c * c; top = nd.maximum(np.where(bad, 0, z), lab, np.arange(1, n + 1)); ok = (area > small) | (top > 12)
    land = np.isin(lab, np.flatnonzero(ok) + 1); hole = bad & nd.binary_fill_holes(land | bad) & (nd.distance_transform_edt(~land) * c < 160); i = nd.distance_transform_edt(bad, return_distances=False, return_indices=True); z = np.where(hole, z[tuple(i)], z); land |= hole & (z > 1.6)
    d = nd.distance_transform_edt(~land) * c; z = np.where(land, z, -np.minimum(d * .35, 6.)); return np.nan_to_num(z).astype(np.float32), land
out = {}
for name, sea in (('kallur', None), ('vagar', None), ('lake', None), ('isles', None)):
    z, x0, z0, c = load(name, 0); q = z[np.isfinite(z)]; h, e = np.histogram(q[(q > 50) & (q < 64)], 280); s = e[h.argmax()] + .025; h_, land = clean(z - s, c, small=30000. if c < 10 else 60000.)
    if name == 'isles':                                    # patches of false land far out in the west and north-west
        lab, n = nd.label(land); idx = np.arange(1, n + 1); com = nd.center_of_mass(land, lab, idx); top = nd.maximum(h_, lab, idx); area = nd.sum(land, lab, idx) * c * c
        for k in range(n):
            y, x = com[k]; X, Z = x0 + x * c, z0 + y * c
            if area[k] > 1.5e5: print('  land', k, 'at', round(X), round(Z), 'top', round(float(top[k])), 'km2', round(area[k] / 1e6, 2))
    np.save(f'{S}world/{name}_h.npy', h_); out[name] = dict(x0=x0, z0=z0, cell=c, sea=float(s)); print(name, h_.shape, 'sea', round(float(s), 2), 'land', round(land.mean() * 100, 1), '% top', h_.max().round(1), 'corner', round(x0), round(z0), flush=True)
json.dump(out, open(S + 'world/places.json', 'w'))
