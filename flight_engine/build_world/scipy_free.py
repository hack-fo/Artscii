import numpy as np
def hull(v):
    """flat faces of a convex solid, corners in turning order seen from outside"""
    from itertools import combinations
    n = len(v); out = {}; c = v.mean(0)
    for i, j, k in combinations(range(n), 3):
        m = np.cross(v[j] - v[i], v[k] - v[i]); l = np.linalg.norm(m)
        if l < 1e-6: continue
        m /= l; d = (v - v[i]) @ m
        if (d < 1e-5).all(): pass
        elif (d > -1e-5).all(): m = -m; d = -d
        else: continue
        f = np.flatnonzero(np.abs(d) < 1e-5); key = tuple(f)
        if key in out: continue
        o = v[f].mean(0); x = v[f[0]] - o; x /= np.linalg.norm(x); y = np.cross(m, x); a = np.arctan2((v[f] - o) @ y, (v[f] - o) @ x); out[key] = f[np.argsort(a)]
    return list(out.values())
