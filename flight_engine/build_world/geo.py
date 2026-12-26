"""Builds the world the drone flies through, once: Tórshavn from the terrain model and the map, and the wild places.
x = east, y = up, z = south, in metres from the middle of the old town.
Terrain: ArcticDEM (Polar Geospatial Center, CC-BY 4.0). Map: (c) OpenStreetMap contributors, ODbL."""
import os as _os; WORK = _os.environ.get("XMAS_WORK", ".")                # folders of the workshop, see tools/README.txt
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from rasterio.warp import transform
import mapbox_earcut, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import split
S = WORK + '/fo/'; OUT = S + 'world/'; os.makedirs(OUT, exist_ok=True)
E0, N0 = 616726.147227545, 6877132.7812506575; SEA = 56.7
rng = np.random.default_rng(7)
def loc(lon, lat):
    X, Y = transform('EPSG:4326', 'EPSG:32629', np.atleast_1d(lon).tolist(), np.atleast_1d(lat).tolist()); return np.array(X) - E0, N0 - np.array(Y)
def pts(g): x, z = loc([p['lon'] for p in g], [p['lat'] for p in g]); return np.stack([x, z], 1)
def save(name, **k):
    for n, v in k.items(): np.save(f'{OUT}{name}_{n}.npy', v)

# ---- faces: convex pieces of at most five corners, with everything the painter needs to know
WALL, ROOF, FLAT, PLAIN, GLOW, WINDOWS, CLOCK, QUAY, HULL, LED, WATERFALL, DECK = range(12)
class Faces:
    def __init__(s): s.v, s.n, s.a, s.o, s.i = [], [], [], [], []; s.k = 0; s.start = []
    def begin(s): s.start.append(s.k)
    def add(s, P, kind, col, col2=(1, 1, 1), u=None, o=None, length=0., height=0., seed=0., x=0., y=0., w=0.):
        """P: corners in order; u: direction the picture on the face runs along; o: its lower left corner."""
        P = np.asarray(P, float); n = len(P)
        if n < 3: return
        N = np.zeros(3)
        for i in range(n): N += np.cross(P[i], P[(i + 1) % n])
        l = np.linalg.norm(N)
        if l < 1e-4: return
        N /= l; u = P[1] - P[0] if u is None else np.asarray(u, float); u = u / max(np.linalg.norm(u), 1e-9); o = P[0] if o is None else np.asarray(o, float)
        q = np.zeros((5, 3)); q[:n] = P; q[n:] = P[-1]
        s.v.append(q); s.n.append(n); s.a.append([*N, *o, *u, kind, *col, *col2, length, height, seed, x, y, w, 0., 0.]); s.k += 1
    def box(s, c, half, yaw, kind, col, col2=(1, 1, 1), top=None, seed=0., glow=0., bottom=False, x=0.):
        """an upright box standing on c, half = (half length, height, half width)"""
        d, e = np.array([math.cos(yaw), 0, math.sin(yaw)]), np.array([-math.sin(yaw), 0, math.cos(yaw)]); c = np.asarray(c, float); a, h, b = half
        P = [c + d * a * i + e * b * j for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]; up = np.array([0, h, 0])
        for i in range(4):
            p, q = P[i], P[(i + 1) % 4]; s.add([p, q, q + up, p + up], kind, col, col2, length=np.linalg.norm(q - p), height=h, seed=seed + i * .17, x=x)
        s.add([P[0] + up, P[1] + up, P[2] + up, P[3] + up], FLAT if top is None else PLAIN, col if top is None else top, seed=seed)
    def arrays(s):
        st = np.array(s.start + [s.k], np.int32); v = np.array(s.v, np.float32); c = np.zeros((len(st) - 1, 4), np.float32)
        for i in range(len(st) - 1):
            q = v[st[i]:st[i + 1]].reshape(-1, 3)
            if len(q): lo, hi = q.min(0), q.max(0); m = (lo + hi) / 2; c[i] = *m, np.linalg.norm(q - m, axis=1).max()
        return dict(v=v, n=np.array(s.n, np.int32), a=np.array(s.a, np.float32), start=st, ball=c)

def flat(poly):
    """triangles of a polygon with or without holes, seen from above"""
    poly = shapely.geometry.polygon.orient(poly); r = [np.array(poly.exterior.coords)[:-1]] + [np.array(h.coords)[:-1] for h in poly.interiors]
    v = np.concatenate(r); t = mapbox_earcut.triangulate_float64(v, np.cumsum([len(q) for q in r]).astype(np.uint32)).reshape(-1, 3); return [v[k] for k in t]

RED, WHITE, BLACK, STONE, YELLOW = (.50, .045, .040), (.80, .80, .78), (.045, .042, .045), (.30, .28, .25), (.78, .42, .08)
TURF, SLATE, GREEN, RUST, PALE = (.115, .175, .045), (.085, .095, .115), (.05, .27, .17), (.42, .10, .06), (.42, .44, .46)
HOUSES = [(WHITE, 30), (BLACK, 16), ((.42, .06, .05), 14), ((.72, .62, .34), 9), ((.36, .40, .44), 9), ((.12, .22, .38), 6), ((.20, .32, .22), 5), ((.62, .55, .48), 7), ((.55, .28, .12), 4)]
ROOFS = [(BLACK, 26), (SLATE, 26), (TURF, 13), (GREEN, 10), (RUST, 12), (PALE, 13)]
def pick(t, r): w = np.array([q for _, q in t], float); return t[np.searchsorted(np.cumsum(w / w.sum()), r)][0]
# what stands on Tinganes: walls, what the lowest metres are made of, roof, eaves, ridge
TING = {'28686': (RED, WHITE, SLATE, 9.2, 14.2), '28684': (RED, WHITE, TURF, 6.6, 10.4), '65703': (RED, STONE, TURF, 6.2, 10.), '65701': (RED, RED, TURF, 3., 4.), '28699': (WHITE, WHITE, TURF, 5., 8.6), '28691': (WHITE, WHITE, TURF, 4.6, 8.2),
        '28673': (RED, STONE, GREEN, 5.6, 9.2), '28676': (STONE, STONE, TURF, 5.4, 8.6), '28670': (RED, STONE, TURF, 7.4, 10.6), '28672': (BLACK, STONE, TURF, 5., 8.2), '28677': (BLACK, STONE, TURF, 5.2, 9.), '28693': (BLACK, STONE, TURF, 5.4, 9.4),
        '28666': (RED, STONE, TURF, 6., 10.), '28681': (BLACK, STONE, TURF, 5.6, 9.4), '28665': (BLACK, STONE, TURF, 5.6, 9.8), '95947': (YELLOW, STONE, SLATE, 7.6, 11.6), '28679': (WHITE, STONE, SLATE, 6.4, 10.), '29617': (WHITE, STONE, SLATE, 7.4, 10.4),
        '95945': (WHITE, STONE, BLACK, 7., 10.), '28695': ((.85, .60, .12), STONE, SLATE, 9., 12.6), '32571': (RED, STONE, SLATE, 8., 12.), '32572': ((.10, .24, .46), STONE, BLACK, 9., 13.), '32568': ((.52, .10, .07), STONE, SLATE, 8.6, 12.8),
        '32574': ((.86, .66, .20), STONE, BLACK, 9.2, 13.2), '32567': (WHITE, STONE, SLATE, 10., 13.6), '32564': ((.16, .34, .24), STONE, BLACK, 9., 12.6), '32575': (RED, STONE, BLACK, 8., 11.4)}

def town():
    d = np.load(S + 'npz/dem_town.npz'); dsm = d['z'].astype(np.float32) - SEA; n = dsm.shape[0]; x0, z0 = float(d['x0']) - E0, N0 - float(d['y1'])      # corner of the first cell
    b = json.load(open(S + 'raw/q1.json'))['elements']; o = json.load(open(S + 'raw/q2.json'))['elements']
    # sea or land, from the coastline: lines drawn as walls, then the sea poured in
    M = 2 * n; wall = Image.new('L', (M, M)); dr = ImageDraw.Draw(wall); coast = []
    for e in o:
        t = e.get('tags', {})
        if e['type'] == 'way' and t.get('natural') == 'coastline':
            p = pts(e['geometry']); coast.append(p); dr.line([(a - x0, c - z0) for a, c in p], fill=1)
    lab, _ = nd.label(np.asarray(wall) == 0); seed = lab[int(1500 - z0), int(1500 - x0)]; sea = lab == seed; land = ~sea; del lab
    for e in o:
        t = e.get('tags', {})
        if e['type'] == 'way' and t.get('man_made') in ('breakwater', 'quay') and len(e['geometry']) > 3 and e['geometry'][0] == e['geometry'][-1]:
            q = Image.new('L', (M, M)); ImageDraw.Draw(q).polygon([(a - x0, c - z0) for a, c in pts(e['geometry'])], fill=1); land |= np.asarray(q) > 0
    sdf = (nd.distance_transform_edt(land) - nd.distance_transform_edt(~land)).astype(np.float32); sdf = sdf.reshape(n, 2, n, 2).mean((1, 3)); print('land', round(float((sdf > 0).mean()), 3), flush=True)
    # the ground without the houses on it
    foot = Image.new('L', (n, n)); fd = ImageDraw.Draw(foot); polys = []
    for e in b:
        g = e.get('geometry') or max((m['geometry'] for m in e.get('members', []) if m.get('role') == 'outer'), key=len); p = pts(g)
        if len(p) > 3: polys.append((str(e['id']), e['tags'], p)); fd.polygon([((a - x0) / 2, (c - z0) / 2) for a, c in p], fill=1)
    foot = np.asarray(foot) > 0; hole = nd.binary_dilation(foot, iterations=3) | (sdf < 0); g = np.where(hole, 0, dsm); w = (~hole).astype(np.float32); ground = np.where(hole, np.nan, dsm)
    for sg in (2, 4, 8, 16, 40, 100):
        a, c = nd.gaussian_filter(g, sg), nd.gaussian_filter(w, sg); m = np.isnan(ground) & (c > .06); ground[m] = (a / np.maximum(c, 1e-6))[m]
    ground = np.nan_to_num(ground, nan=2.); dense = np.clip(nd.gaussian_filter(foot.astype(np.float32), 16) * 8 - .4, 0, 1)
    low = nd.grey_opening(ground, size=(13, 13)); ground = ground * (1 - dense) + nd.gaussian_filter(low, 3) * dense; ground = nd.gaussian_filter(ground, .8)
    lift = 2.0 + .06 * np.clip(sdf, 0, 40); ground = np.where(sdf < 60, np.maximum(ground, np.minimum(lift, 3.2)), np.maximum(ground, 2.)).astype(np.float32)
    ground = np.where(sdf < -8, -4, ground).astype(np.float32); near = nd.distance_transform_edt(sdf < -8, return_indices=True)[1] if False else None
    ys, xs = np.nonzero(sdf < 1); idx = nd.distance_transform_edt(sdf < 1, return_distances=False, return_indices=True); ground[ys, xs] = np.maximum(ground[idx[0][ys, xs], idx[1][ys, xs]], 1.9)      # it runs on under the sea, where it is cut off at the waterline
    H = lambda x, z: nd.map_coordinates(ground, [np.atleast_1d((np.asarray(z) - z0) / 2 - .5), np.atleast_1d((np.asarray(x) - x0) / 2 - .5)], order=1, mode='nearest')
    D = lambda x, z: nd.map_coordinates(sdf, [np.atleast_1d((np.asarray(z) - z0) / 2 - .5), np.atleast_1d((np.asarray(x) - x0) / 2 - .5)], order=1, mode='nearest')
    F = Faces(); info = []
    for id_, t, p in polys:
        P = Polygon(p)
        if not P.is_valid: P = P.buffer(0)
        if P.geom_type != 'Polygon': P = max(P.geoms, key=lambda q: q.area)
        P = P.simplify(.25); area = P.area
        if area < 6 or t.get('building') == 'ruins': continue
        P = shapely.geometry.polygon.orient(P, -1); c = np.array(P.centroid.coords[0]); e = np.array(P.exterior.coords)[:-1]; r = P.minimum_rotated_rectangle; q = np.array(r.exterior.coords)[:4]
        sides = q[1] - q[0], q[2] - q[1]; long = sides[0] if np.linalg.norm(sides[0]) >= np.linalg.norm(sides[1]) else sides[1]; L, W = max(map(np.linalg.norm, sides)), min(map(np.linalg.norm, sides)); ax = long / max(L, 1e-6); mid = q.mean(0); fill = area / max(L * W, 1e-6)
        h0 = H(e[:, 0], e[:, 1]); base, top0 = float(h0.min()), float(h0.max()); seed = (int(id_) * .6180339887) % 1; r2, r3 = (seed * 7.13) % 1, (seed * 3.71) % 1
        iy, ix = (e[:, 1] - z0) / 2, (e[:, 0] - x0) / 2; m = nd.map_coordinates(dsm, [np.r_[iy, (c[1] - z0) / 2], np.r_[ix, (c[0] - x0) / 2]], order=1, mode='nearest'); tall = float(np.percentile(m, 75)) - (base + top0) / 2
        name, kind = t.get('name', ''), t.get('building'); old = -60 < c[0] < 70 and -130 < c[1] < 60; spec = TING.get(id_[-5:]) if abs(c[0]) < 160 and abs(c[1]) < 200 else None
        if t.get('building:levels'): tall = max(tall, float(t['building:levels'].split(';')[0]) * 3. + 2)
        if t.get('height'): tall = float(t['height'].split()[0])
        slope = .92 if old else (.55 + .35 * r2); wallc, foot_, roofc = pick(HOUSES, seed), STONE if r3 < .4 else (.55, .55, .53), pick(ROOFS, r2)
        if old and spec is None: wallc, foot_, roofc = (BLACK, RED, (.28, .12, .05))[0 if seed < .74 else 1 if seed < .9 else 2], STONE, TURF if r2 < .72 else SLATE
        gable = area < 520 and fill > .62
        if spec: wallc, foot_, roofc, eave, ridge = spec; gable = True
        elif area < 28: eave, ridge = 2.3, 3.2
        elif gable: ridge = float(np.clip(tall + 1.2, 6.2, 11.)); eave = max(2.6, ridge - W / 2 * slope)
        else: eave = ridge = float(np.clip(tall + .5, 4.2, 26.)); wallc = pick([(WHITE, 40), (PALE, 30), ((.30, .30, .32), 16), (RED, 8), ((.62, .55, .40), 10)], seed); roofc = (.12, .12, .13) if seed < .7 else PALE
        flood = 0.
        if name == 'Havnar Kirkja': wallc, foot_, roofc, eave, ridge, gable, flood = WHITE, WHITE, SLATE, 7., 14.5, True, 1.
        elif name == 'Vesturkirkjan': wallc, roofc, eave, ridge, gable, flood = (.36, .13, .07), (.36, .13, .07), 6., 6., False, .5
        elif name == 'Hotel Føroyar': roofc, eave, ridge = TURF, 9., 9.
        elif name == 'Norðurlandahúsið': wallc, roofc, eave, ridge, gable = (.20, .22, .25), TURF, 7., 7., False
        y0 = base - .6; ye, yr = top0 * .5 + base * .5 + eave, top0 * .5 + base * .5 + ridge; nrm = np.array([-ax[1], ax[0]]); half = max(W / 2, .5); F.begin(); info.append((c[0], c[1], base, yr, area, seed))
        roofh = (lambda q: yr - (yr - ye) * np.abs((np.atleast_2d(q) - mid) @ nrm) / half) if gable else (lambda q: np.full(len(np.atleast_2d(q)), ye))
        k = len(e); col2 = tuple(foot_); lit = .62 if area < 520 else .45
        for i in range(k):                                                # walls, clockwise seen from above, so that they look outwards
            a, z = e[i], e[(i + 1) % k]; l = np.linalg.norm(z - a)
            if l < .3: continue
            s0, s1 = (a - mid) @ nrm, (z - mid) @ nrm; ha, hz = roofh(a)[0], roofh(z)[0]; Q = [(a[0], y0, a[1]), (z[0], y0, z[1]), (z[0], hz, z[1])]
            if gable and s0 * s1 < -.05: m = a + (z - a) * (s0 / (s0 - s1)); Q.append((m[0], yr, m[1]))
            Q.append((a[0], ha, a[1])); F.add(Q, WALL, wallc, col2, u=(z[0] - a[0], 0, z[1] - a[1]), o=(a[0], (base + top0) / 2, a[1]), length=l, height=ye - (base + top0) / 2, seed=seed * 50 + i, x=lit, y=flood, w=1. if spec or old else 0.)
        parts = [P]
        if gable:
            try: parts = list(split(P, LineString([mid - ax * (L + 9), mid + ax * (L + 9)])).geoms)
            except Exception: pass
        for g_ in parts:
            for tr in flat(g_):
                tr = np.asarray(tr)[:3]; tr = tr[::-1] if np.cross(np.r_[tr[1] - tr[0], 0], np.r_[tr[2] - tr[0], 0])[2] > 0 else tr; y = roofh(tr); F.add([(tr[j][0], y[j], tr[j][1]) for j in range(3)], ROOF if gable else FLAT, roofc, u=(ax[0], 0, ax[1]), o=(mid[0], yr, mid[1]), length=L, height=W, seed=seed)
        if gable and area > 40 and r3 < .5: p_ = mid + ax * L * (.22 if r2 < .5 else -.2); F.box((p_[0], yr - .8, p_[1]), (.45, 1.9, .45), math.atan2(ax[1], ax[0]), PLAIN, (.22, .10, .08) if seed < .5 else (.3, .3, .3), seed=seed)
        if not gable and area > 420:
            for j in range(int(min(5, area // 500 + 1))):
                p_ = mid + ax * L * (.7 * ((seed * (j + 3) * 5.3) % 1) - .35) + nrm * W * (.5 * ((seed * (j + 2) * 8.7) % 1) - .25)
                if P.contains(Point(p_)): F.box((p_[0], ye, p_[1]), (1.6 + 2 * r2, 1.6 + r3, 1.4 + 1.5 * r3), math.atan2(ax[1], ax[0]), PLAIN, (.32, .33, .35), seed=seed)
        if name == 'Havnar Kirkja':                                       # the tower stands on the end towards the harbour head, with a clock on each side
            end = mid + ax * (L / 2 - 2.6) * (1 if (mid + ax)[0] < mid[0] else -1); cathedral = end, math.atan2(ax[1], ax[0]), (base + top0) / 2
        if name == 'Vesturkirkjan': west = mid, ax, nrm, L, W, ye
    # the cathedral's tower
    e, yaw, y = cathedral; F.begin(); gold, dark = (.72, .48, .14), (.10, .12, .16)
    F.box((e[0], y + 8, e[1]), (3.1, 10.2, 3.1), yaw, PLAIN, WHITE, top=dark, seed=.3, x=1.); F.box((e[0], y + 18.2, e[1]), (2.6, 6.4, 2.6), yaw, CLOCK, WHITE, gold, top=dark, seed=.5, x=1.)
    d_, e_ = np.array([math.cos(yaw), 0, math.sin(yaw)]), np.array([-math.sin(yaw), 0, math.cos(yaw)]); c0 = np.array([e[0], y + 24.6, e[1]])
    ring = lambda r, h: [c0 + d_ * r * i + e_ * r * j + (0, h, 0) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]
    A, B, T_ = ring(2.7, 0), ring(1., 2.2), c0 + (0, 6.6, 0)
    for i in range(4): F.add([A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]], PLAIN, dark, x=.6); F.add([B[i], B[(i + 1) % 4], T_], PLAIN, dark, x=.6)
    F.box(c0 + (0, 6.4, 0), (.45, .9, .45), yaw, PLAIN, gold, top=gold, x=1.); F.box(c0 + (0, 7.3, 0), (.08, 2.2, .08), yaw, PLAIN, gold, top=gold, x=1.); clock = np.array([e[0], y + 21.6, e[1], yaw, 2.6])
    m_, ax, nr, L, W, ye = west; F.begin(); P0 = [m_ + ax * L * i + nr * W * j for i, j in ((-.34, -.36), (-.34, .36), (.34, .36), (.34, -.36))]; apex = m_ - ax * L * .20      # Vesturkirkjan: a leaning copper pyramid
    for i in range(4): a, z = P0[i], P0[(i + 1) % 4]; F.add([(a[0], ye - .5, a[1]), (z[0], ye - .5, z[1]), (apex[0], ye + 32, apex[1])], PLAIN, (.34, .12, .06), x=.55)
    print(len(info), 'buildings,', F.k, 'faces', flush=True)
    # quay walls and rocks along the water
    cseg = []
    for p in coast:
        for a, z in zip(p[:-1], p[1:]):
            l = np.linalg.norm(z - a)
            if l < .2 or not (abs(a[0]) < 3500 and abs(a[1]) < 3500): continue
            for j in range(int(math.ceil(l / 24))):
                q0, q1 = a + (z - a) * j / math.ceil(l / 24), a + (z - a) * (j + 1) / math.ceil(l / 24); cseg.append((q0, q1))
    port = lambda c: -1000 < c[0] < 900 and -260 < c[1] < 1100 and not (60 < c[0] < 150 and 40 < c[1] < 160)
    order = sorted(range(len(cseg)), key=lambda i: (int(cseg[i][0][0] // 60), int(cseg[i][0][1] // 60))); last = None
    for i in order:
        a, z = cseg[i]; key = int(a[0] // 60), int(a[1] // 60)
        if key != last: F.begin(); last = key
        ha, hz = H(*a)[0], H(*z)[0]; con = port((a + z) / 2); F.add([(a[0], -1.5, a[1]), (z[0], -1.5, z[1]), (z[0], hz + .02, z[1]), (a[0], ha + .02, a[1])], QUAY, (.34, .34, .33) if con else (.13, .12, .11), length=np.linalg.norm(z - a), height=3., x=1. if con else 0.)
    lamps, boats = [], []
    # pontoons, with boats on both sides
    for e in o:
        t = e.get('tags', {})
        if e['type'] != 'way' or t.get('man_made') != 'pier': continue
        p = pts(e['geometry'])
        if len(p) > 3 and np.allclose(p[0], p[-1]):
            P = Polygon(p).buffer(0); r = np.array(P.minimum_rotated_rectangle.exterior.coords)[:4]; s = [r[1] - r[0], r[2] - r[1]]; k_ = int(np.linalg.norm(s[1]) > np.linalg.norm(s[0])); m = r.mean(0); p = np.array([m - s[k_] / 2, m + s[k_] / 2]); wd = min(np.linalg.norm(s[1 - k_]), 6)
        else: wd = 2.4
        F.begin()
        for a, z in zip(p[:-1], p[1:]):
            l = np.linalg.norm(z - a)
            if l < 2: continue
            m, u = (a + z) / 2, (z - a) / l; yaw = math.atan2(u[1], u[0]); F.box((m[0], -.4, m[1]), (l / 2, 1.3, wd / 2), yaw, PLAIN, (.30, .27, .23), top=(.42, .38, .32)); nr = np.array([-u[1], u[0]])
            for s in np.arange(6, l - 2, 15.): lamps.append((*(a + u * s), 3.4, 1.0, 1))
            for side in (-1, 1):
                s = 3.
                while s < l - 2.5:
                    wb = rng.uniform(2.3, 3.4)
                    if rng.random() < .86:
                        lb = wb * rng.uniform(2.6, 3.5); c = a + u * (s + wb / 2) + nr * side * (wd / 2 + lb / 2 + .5)
                        if D(*c)[0] < -2: boats.append((c[0], c[1], yaw + side * math.pi / 2, lb, wb, rng.random(), 1 if rng.random() < .34 else 0))
                    s += wb + rng.uniform(.5, 1.)
    F.boat_from = len(F.start)
    for x, z, yaw, lb, wb, r, mast in boats: boat(F, x, z, yaw, lb, wb, r, mast)
    # the ferry at the eastern quay, and three ships across the harbour
    ferry(F, 255., 335., math.atan2(-375 + 0., 160.) if False else math.radians(113.), 165., 28.)
    trawler(F, -112., 210., math.radians(54.), 58., 11., (.06, .10, .22)); trawler(F, -62., 282., math.radians(56.), 74., 13., (.05, .05, .06)); trawler(F, 25., 470., math.radians(100.), 46., 9.5, (.38, .05, .05))
    # Skansin: the lighthouse in white and red
    for e in o:
        if e.get('tags', {}).get('man_made') == 'lighthouse':
            g_ = e.get('geometry') or [e]; p = pts(g_).mean(0)
            print('lighthouse', p.round(), H(*p).round(1), e.get('tags')); lighthouse(F, p[0], float(H(*p)[0]), p[1], 13.6, 1.75)
    # roads, squares, playing fields: the ground at one metre, 4 km across
    G = 4096; half = G // 2; kind = Image.new('L', (G, G), 0); kd = ImageDraw.Draw(kind); T = lambda p: [(a + half, c + half) for a, c in p]
    area_of = {('leisure', 'pitch'): 4, ('leisure', 'stadium'): 4, ('leisure', 'track'): 8, ('natural', 'bare_rock'): 3, ('landuse', 'industrial'): 5, ('landuse', 'commercial'): 5, ('landuse', 'cemetery'): 9, ('natural', 'water'): 10, ('landuse', 'forest'): 11, ('natural', 'wood'): 11}
    for want in ('landuse', 'natural', 'leisure'):
        for e in o:
            t = e.get('tags', {}); k_ = area_of.get((want, t.get(want)))
            if e['type'] == 'way' and k_ and len(e['geometry']) > 3 and e['geometry'][0] == e['geometry'][-1]: kd.polygon(T(pts(e['geometry'])), fill=k_)
    K = np.asarray(kind).copy(); xs = np.arange(G) - half + .5; ZZ, XX = np.meshgrid(xs, xs, indexing='ij'); s_ = nd.map_coordinates(sdf, [(ZZ - z0) / 2 - .5, (XX - x0) / 2 - .5], order=1)
    K[(s_ < 14) & (K == 0) & (XX > -1000) & (XX < 900) & (ZZ > -260) & (ZZ < 1100)] = 2; K[(s_ < 9) & (K == 0)] = 3; K[(XX > 98) & (XX < 150) & (ZZ > 96) & (ZZ < 150)] = 3
    kind = Image.fromarray(K); kd = ImageDraw.Draw(kind); width = dict(primary=9, primary_link=7, secondary=8, tertiary=7, residential=6, unclassified=6, service=5, pedestrian=5, living_street=5, cycleway=2, footway=2, path=1, steps=2, track=2); roads = []
    for q in ('path', 'track', 'steps', 'footway', 'cycleway', 'service', 'pedestrian', 'living_street', 'unclassified', 'residential', 'tertiary', 'secondary', 'primary'):
        for e in o:
            if e['type'] == 'way' and e.get('tags', {}).get('highway') == q:
                p = pts(e['geometry']); kd.line(T(p), fill=1 if width[q] > 3 else 6, width=width[q], joint='curve')
                if width[q] >= 5: roads.append((q, p))
    K = np.asarray(kind).copy(); seen = {}
    def lamp(x, z, h, e, c):
        key = int(x // 13), int(z // 13)
        if any((key[0] + i, key[1] + j) in seen for i in (-1, 0, 1) for j in (-1, 0, 1) if (i, j) == (0, 0)) or D(x, z)[0] < .6: return
        seen[key] = 1; lamps.append((x, z, h, e, c))
    for e in o:
        if e['type'] == 'node' and e.get('tags', {}).get('highway') == 'street_lamp': x, z = loc(e['lon'], e['lat']); lamp(x[0], z[0], 5.5, 1., 0)
    for q, p in roads:
        step = dict(primary=30, secondary=28, tertiary=27, residential=27, unclassified=32, service=36, pedestrian=20, living_street=24)[q]; run, side = step * .5, 1
        for a, z in zip(p[:-1], p[1:]):
            l = np.linalg.norm(z - a)
            if l < .1: continue
            u = (z - a) / l
            while run < l:
                c = a + u * run + np.array([-u[1], u[0]]) * side * (width[q] / 2 + .8); side = -side; run += step; lamp(c[0], c[1], 7.5 if q == 'primary' else 5.6, 1.25 if q in ('primary', 'secondary') else 1., 2 if q in ('primary', 'secondary') else 0)
            run -= l
    P = np.array(lamps, np.float32); Lm = np.zeros((G // 2, G // 2, 3), np.float32); TINT = np.array([(1., .62, .26), (.86, .94, 1.), (1., .78, .48)], np.float32)
    yy, xx = np.mgrid[-24:25, -24:25] * 2.
    for x, z, h, e, c in lamps:
        R = max(5.5, h * 1.05); i, j = int((x + half) / 2), int((z + half) / 2)
        if not (25 < i < G // 2 - 26 and 25 < j < G // 2 - 26): continue
        f = e * (h / 5.6) ** .3 / (1 + (xx ** 2 + yy ** 2) / R ** 2) ** 1.6; f = np.maximum(f - .012, 0); Lm[j - 24:j + 25, i - 24:i + 25] += f[..., None] * TINT[int(c)]
    lampy = H(P[:, 0], P[:, 1]); lampy[P[:, 4] == 1] = np.where(D(P[P[:, 4] == 1, 0], P[P[:, 4] == 1, 1]) < 0, .9, lampy[P[:, 4] == 1]); LP = np.stack([P[:, 0], lampy + P[:, 2], P[:, 1], P[:, 3], P[:, 4]], 1).astype(np.float32)
    print(len(LP), 'lamps,', len(boats), 'boats', flush=True); a = F.arrays()
    save('town', h=ground, sdf=sdf.astype(np.float32), kind=K.astype(np.uint8), lamp=np.clip(np.sqrt(Lm / 3) * 255, 0, 255).astype(np.uint8), lamps=LP, info=np.array(info, np.float32), clock=clock.astype(np.float32), **a); json.dump(dict(x0=x0, z0=z0, cell=2., half=half, boats=F.boat_from), open(OUT + 'town.json', 'w'))

def boat(F, x, z, yaw, L, W, r, mast):
    F.begin(); d, e = np.array([math.cos(yaw), 0, math.sin(yaw)]), np.array([-math.sin(yaw), 0, math.cos(yaw)]); c = np.array([x, 0, z]); col = [(.85, .85, .86), (.85, .85, .86), (.80, .82, .84), (.10, .20, .42), (.50, .07, .06), (.08, .09, .11)][int(r * 6)]; fb = .55 + .06 * L
    low = [c + d * L * i + e * W * j + (0, -.2, 0) for i, j in ((-.46, -.38), (-.46, .38), (.18, .40), (.44, 0), (.18, -.40))]; up = [c + d * L * i + e * W * j + (0, fb + max(0, i) * .5, 0) for i, j in ((-.5, -.46), (-.5, .46), (.18, .5), (.5, 0), (.18, -.5))]
    for i in range(5): F.add([low[i], low[(i + 1) % 5], up[(i + 1) % 5], up[i]], HULL, col, (.12, .22, .45) if r < .5 else (.5, .08, .06), length=L, height=fb, seed=r)
    F.add(up, PLAIN, (.55, .50, .42))
    F.box(c + d * L * (.02 if mast else .05) + (0, fb, 0), (L * .17, .9 + .05 * L, W * .30), yaw, WINDOWS, (.82, .83, .85), (.05, .07, .10), top=(.75, .76, .78), seed=r, x=.25)
    if mast: F.box(c + d * L * .05 + (0, fb, 0), (.07, L * 1.15, .07), yaw, PLAIN, (.75, .77, .80), top=(.8, .8, .8)); F.box(c - d * L * .16 + (0, fb + 1.5, 0), (L * .21, .10, .07), yaw, PLAIN, (.75, .77, .80), top=(.8, .8, .8))

def hull(F, c, d, e, L, W, fb, col, stripe, seed):
    F.begin(); shape = ((-.5, -.42), (-.5, .42), (.30, .5), (.42, .30), (.5, 0), (.42, -.30), (.30, -.5)); lo = [c + d * L * i * .96 + e * W * j * .86 + (0, -1.5, 0) for i, j in shape]; up = [c + d * L * i + e * W * j + (0, fb * (1 + max(0, i) * .30), 0) for i, j in shape]
    for i in range(7): F.add([lo[i], lo[(i + 1) % 7], up[(i + 1) % 7], up[i]], HULL, col, stripe, length=np.linalg.norm(up[i] - up[(i + 1) % 7]), height=fb, seed=seed, x=1.)
    for q in ((0, 1, 2, 6), (2, 3, 5, 6), (3, 4, 5)): F.add([up[i] for i in q], PLAIN, (.30, .34, .32))

def ferry(F, x, z, yaw, L, W):
    d, e = np.array([math.cos(yaw), 0, math.sin(yaw)]), np.array([-math.sin(yaw), 0, math.cos(yaw)]); c = np.array([x, 0, z]); hull(F, c, d, e, L, W, 11., (.86, .87, .88), (.06, .14, .42), .11)
    for a, b, h0, h, w in ((-.46, .33, 11., 6., .48), (-.44, .27, 17., 5.6, .46), (-.36, .24, 22.6, 5.4, .42), (.10, .25, 28., 3.4, .50)): F.begin(); F.box(c + d * L * (a + b) / 2 + (0, h0, 0), (L * (b - a) / 2, h, W * w), yaw, WINDOWS, (.86, .87, .88), (1., .80, .48), top=(.42, .46, .46), seed=h0 * .37, x=.86)
    F.begin(); F.box(c - d * L * .24 + (0, 28, 0), (7., 9.5, 4.2), yaw, PLAIN, (.07, .16, .46), top=(.05, .05, .05), x=.5); F.box(c + d * L * .16 + (0, 31.4, 0), (.5, 9., .5), yaw, PLAIN, (.8, .8, .8), top=(.8, .8, .8), x=.5)

def trawler(F, x, z, yaw, L, W, col):
    d, e = np.array([math.cos(yaw), 0, math.sin(yaw)]), np.array([-math.sin(yaw), 0, math.cos(yaw)]); c = np.array([x, 0, z]); hull(F, c, d, e, L, W, 4.6, col, (.60, .08, .06), .6); F.begin()
    F.box(c - d * L * .22 + (0, 4.6, 0), (L * .13, 5.5, W * .38), yaw, WINDOWS, (.85, .86, .86), (1., .84, .55), top=(.5, .5, .5), seed=.2, x=.9); F.box(c - d * L * .20 + (0, 10.1, 0), (L * .08, 3., W * .32), yaw, WINDOWS, (.85, .86, .86), (.95, .92, .75), top=(.5, .5, .5), seed=.4, x=.95)
    F.box(c - d * L * .30 + (0, 10, 0), (1.6, 5., 1.6), yaw, PLAIN, (.62, .34, .06), top=(.1, .1, .1), x=.4)
    for s in (.10, .30): F.box(c + d * L * s + (0, 4.6, 0), (.35, 12., .35), yaw, PLAIN, (.75, .72, .40), top=(.7, .7, .4), x=.4)

def lighthouse(F, x, y, z, h, r, bands=True):
    """a round tower of twelve sides with a gallery and a lantern"""
    F.begin(); n = 12; ang = np.arange(n) * 2 * math.pi / n; ring = lambda R, Y: np.stack([x + R * np.cos(ang), np.full(n, y + Y), z + R * np.sin(ang)], 1); red, white = (.62, .035, .03), (.86, .86, .84)
    lv = [(0, 1.0, white), (.34, .93, white), (.36, .93, red if bands else white), (.62, .86, red if bands else white), (.63, .86, white), (.76, .82, white), (.77, 1.28, white), (.80, 1.28, (.4, .4, .4))]
    for (a, ra, ca), (b, rb, cb) in zip(lv[:-1], lv[1:]):
        A, B = ring(ra * r, a * h), ring(rb * r, b * h)
        for i in range(n): j = (i + 1) % n; F.add([A[j], A[i], B[i], B[j]], PLAIN, cb, x=1.)
    A, B, C = ring(.62 * r, .80 * h), ring(.62 * r, .92 * h), np.array([x, y + 1.02 * h, z]); D_ = ring(.80 * r, .92 * h)
    for i in range(n): j = (i + 1) % n; F.add([A[j], A[i], B[i], B[j]], GLOW, (1., .86, .55), x=1.); F.add([D_[j], D_[i], C], PLAIN, red, x=1.)

if __name__ == '__main__': town()
