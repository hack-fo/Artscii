#!/usr/bin/env python3
"""Packs Tórshavn and the Faroe Islands into data/world.bin (read back by src/world.c; docs/WORLD.md explains the format).

    python tools/pack_world.py <world folder> <raw folder> data/world.bin

world folder: the finished world of the films (town_h.npy, town_sdf.npy, isles_h.npy, ..., metres, sea at 0)
raw folder:   q1.json (buildings) and q2.json (coast, streets, piers), answers of the OpenStreetMap server, and
              dem_town.npz, the surface with its houses every 2 m, for their heights (docs/WORLD.md says how to get them)
Needs numpy, scipy, shapely, rasterio.   Map: (c) OpenStreetMap contributors, ODbL.   Terrain: ArcticDEM, Polar Geospatial Center.
x = east, y = north, z = up, in metres; (0, 0) is the middle of the old town."""
import json, math, sys
import numpy as np
from scipy import ndimage as nd
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import linemerge, polygonize, split, unary_union

E0, N0 = 616726.147227545, 6877132.7812506575                           # the origin, UTM zone 29
STEP_TOWN, STEP_ISLES = 2.6, 22.                                        # coarseness of the terrain: the one number that sets its size
TG = dict(x0=-3568, y0=-3424, n=448, cell=16)                           # the town's height grid
COAST, STREET = 1.0, 1.6                                                # how far a simplified line may be off (metres)
PRIM = {'primary': 0, 'secondary': 1, 'secondary_link': 1, 'tertiary': 2, 'residential': 3, 'unclassified': 3, 'service': 4, 'pedestrian': 4}
FEET = {'footway', 'path', 'steps', 'cycleway', 'track'}


# ---------------------------------------------------------------- the coder: adaptive bits, 32-bit arithmetic coding without carries
class Coder:
    def __init__(s): s.lo, s.hi, s.out, s.p, s.cost, s.key = 0, 0xffffffff, bytearray(), {}, {}, ''
    def raw(s, y, p):                                                   # p: chance of a 1 in 1/65536
        mid = s.lo + ((s.hi - s.lo) * p >> 16)
        if y: s.hi = mid
        else: s.lo = mid + 1
        while not (s.lo ^ s.hi) >> 24: s.out.append(s.hi >> 24); s.lo = s.lo << 8 & 0xffffffff; s.hi = s.hi << 8 & 0xffffffff | 255
        s.cost[s.key] = s.cost.get(s.key, 0.) - math.log2((p if y else 65536 - p) / 65536)
    def bit(s, c, y):
        """Two memories, a quick one and a slow one; their mean is the guess."""
        a, b = s.p.get(c, (32768, 32768)); s.raw(y, min(max((a + b) >> 1, 48), 65488))
        s.p[c] = (a + ((65535 - a) >> 4), b + ((65535 - b) >> 7)) if y else (a - (a >> 4), b - (b >> 7))
    def num(s, c, v):
        """v >= 0: first how many bits, then the bits; the first four of them are learnt as well."""
        v += 1; n = v.bit_length() - 1
        for i in range(n): s.bit((c, i), 1)
        s.bit((c, n), 0)
        for i in range(n - 1, -1, -1): q = v >> (i + 1); s.bit((c, 16 + n * 16 + (q & 15) if n - 1 - i < 4 else 15), v >> i & 1)
    def snum(s, c, v):
        s.num(c, abs(v))
        if v: s.bit((c, 14), v < 0)
    def tree(s, c, v, bits):
        q = 1
        for i in range(bits - 1, -1, -1): y = v >> i & 1; s.bit((c, 16 + q), y); q = q * 2 + y
    def finish(s): s.out += bytes([s.hi >> 24, s.hi >> 16 & 255, s.hi >> 8 & 255, s.hi & 255]); return bytes(s.out)


# ---------------------------------------------------------------- terrain: CDF 9/7 wavelet, one quantiser step, contexts from the neighbours
LIFT = (-1.586134342, -.05298011854, .8829110762, .4435068522); K = 1.149604398
def lift(a, sign):
    """along axis 0; even rows are the smooth half"""
    n = len(a); r = lambda i: np.where(i < 0, -i, np.where(i >= n, 2 * n - 2 - i, i))
    for q, c in (list(enumerate(LIFT)) if sign > 0 else list(enumerate(LIFT))[::-1]):
        i = np.arange(1 - q % 2, n, 2); a[i] += sign * c * (a[r(i - 1)] + a[r(i + 1)])
    return a
def levels(h, w):
    out = []
    while min(h, w) > 8: out.append((h, w)); h, w = (h + 1) // 2, (w + 1) // 2
    return out
def forward(a):
    a = a.astype(float).copy()
    for h, w in levels(*a.shape):
        q = a[:h, :w].copy()
        for _ in range(2): q = lift(q, 1); q[::2] *= K; q[1::2] /= K; q = np.concatenate([q[::2], q[1::2]]).T
        a[:h, :w] = q
    return a
def inverse(a):
    a = a.astype(float).copy()
    for h, w in levels(*a.shape)[::-1]:
        q = a[:h, :w].copy()
        for _ in range(2):
            q = q.T; m = (len(q) + 1) // 2; z = np.empty_like(q); z[::2] = q[:m] / K; z[1::2] = q[m:] * K; q = lift(z, -1)
        a[:h, :w] = q
    return a
def quantise(c, step): return (np.sign(c) * np.floor(np.abs(c) / step + .38)).astype(int)
def back(q, step): return (q - np.sign(q) * .04 * (np.abs(q) < 3)) * step
def band_ctx(q, j, i):
    f = lambda y, x: abs(int(q[y, x])) if y >= 0 and x >= 0 and x < q.shape[1] else 0
    parent = f(j // 2, i // 2) if j + i > 16 else 0
    m = 2 * (f(j, i - 1) + f(j - 1, i)) + f(j - 1, i - 1) + f(j - 1, i + 1) + parent
    return m if m < 4 else 4 if m < 6 else 5 if m < 10 else 6 if m < 20 else 7
def put_wavelet(C, name, a, step, care):
    """care: where the height matters. Elsewhere (sea) it may be anything, so it becomes whatever costs least."""
    g, w = np.where(care, a, 0.), care.astype(float); fill = np.full(a.shape, np.nan)
    for sg in (1, 2, 4, 8, 16, 32, 64): x, y = nd.gaussian_filter(g, sg), nd.gaussian_filter(w, sg); m = np.isnan(fill) & (y > .02); fill[m] = (x / np.maximum(y, 1e-9))[m]
    x = np.where(care, a, np.nan_to_num(fill, nan=0.))
    for k in range(24): x = np.where(care, a, inverse(back(quantise(forward(x), step * (3 - 2 * k / 23)), step * (3 - 2 * k / 23))))
    q = quantise(forward(x), step); C.key = name; H, W = q.shape
    for j in range(H):
        for i in range(W): C.snum((name, band_ctx(q, j, i)), int(q[j, i]))
    return inverse(back(q, step))


def put_mask(C, name, m):
    """yes or no for every cell, guessed from ten neighbours that are known already"""
    C.key = name; q = np.pad(m.astype(int), 2)
    for j in range(2, q.shape[0]):
        for i in range(2, q.shape[1] - 2):
            if j - 2 < m.shape[0]:
                c = 0
                for dy, dx in ((0, -1), (0, -2), (-1, -2), (-1, -1), (-1, 0), (-1, 1), (-1, 2), (-2, -1), (-2, 0), (-2, 1)): c = c * 2 + int(q[j + dy, i + dx])
                C.bit((name, c), int(q[j, i]))


# ---------------------------------------------------------------- lines and houses
def put_lines(C, name, lines, classes=None):
    """each: whole metres; the next point is guessed to go on like the last step. Lines are put in an order in which each starts near the end of the last."""
    lines = [(np.round(np.asarray(p)).astype(int), k) for p, k in zip(lines, classes or [0] * len(lines))]
    lines = [(p[np.r_[True, np.any(np.diff(p, axis=0) != 0, 1)]], k) for p, k in lines]; lines = [(p, k) for p, k in lines if len(p) > 1]
    C.key = name; C.num((name, 'n'), len(lines)); at = np.zeros(2, int); left = list(range(len(lines))); last = 0; ends = np.array([[p[0], p[-1]] for p, _ in lines])
    while left:
        d = np.abs(ends[left] - at).sum(2) + (np.array([lines[i][1] for i in left]) != last)[:, None] * 12
        if name == 'coast': d[:, 1] = 10 ** 9                            # the land lies to the left of the coast: it keeps its direction
        i, e = divmod(int(np.argmin(d)), 2); i = left.pop(i); p, k = lines[i]; p = p[::-1] if e else p
        if classes: C.tree((name, 'c', last), k, 3); last = k
        for c in range(2): C.snum((name, 'at', c), int(p[0][c] - at[c]))
        C.num((name, 'len'), len(p) - 2); v = np.zeros(2, int); m = 0
        for a, b in zip(p[:-1], p[1:]):
            s = b - a
            for c in range(2): C.snum((name, 'd', c, m), int(s[c])) if name != 'coast' else C.snum((name, 'd', c, m, 0 if v[c] == 0 else 1 if v[c] > 0 else 2), int(s[c]))
            v = s; m = min(int(np.abs(s).sum()).bit_length(), 7)
        at = p[-1]
    return [p for p, _ in lines]


def rectangles(P, depth=0):
    """a floor plan as one to six upright boxes: cut at a corner that points inwards wherever that wastes least"""
    r = np.array(P.minimum_rotated_rectangle.exterior.coords)[:4]; R = Polygon(r)
    if P.area / max(R.area, 1e-6) > .86 or depth > 2 or P.area < 40: return [r]
    best = None; c = np.array(shapely_orient(P).exterior.coords)[:-1]; u = r[1] - r[0]; u /= np.linalg.norm(u); n = len(c)
    for i in range(n):
        a, b, d = c[i - 1], c[i], c[(i + 1) % n]
        v, z = b - a, d - b
        if v[0] * z[1] - v[1] * z[0] >= -1e-3: continue
        for w in (u, np.array([-u[1], u[0]])):
            g = [q for q in split(P, LineString([b - w * 999, b + w * 999])).geoms if q.area > 6]
            if len(g) > 1:
                waste = sum(q.minimum_rotated_rectangle.area for q in g) + 8 * len(g)
                if best is None or waste < best[0]: best = waste, g
    if best is None or best[0] > .95 * R.area: return [r]
    return [q for g in sorted(best[1], key=lambda g: -g.area) for q in rectangles(g, depth + 1)]
def shapely_orient(P):
    from shapely.geometry.polygon import orient
    return orient(P)


def main(world, raw, out, quiet=False):
    from rasterio.warp import transform
    def pts(g): X, Y = transform('EPSG:4326', 'EPSG:32629', [p['lon'] for p in g], [p['lat'] for p in g]); return np.stack([np.array(X) - E0, np.array(Y) - N0], 1)
    load = lambda n: np.load(f'{world}/{n}.npy'); J = json.load(open(world + '/town.json')); I = json.load(open(world + '/places.json'))['isles']
    ways = [e for e in json.load(open(raw + '/q2.json'))['elements'] if e['type'] == 'way']; tag = lambda e, k: e.get('tags', {}).get(k); closed = lambda e: len(e['geometry']) > 3 and e['geometry'][0] == e['geometry'][-1]
    C = Coder(); report = {}; C.key = 'head'; C.num('head', round(STEP_TOWN * 10)); C.num('head', round(STEP_ISLES * 10))

    # 1. the town's ground (without houses), every 16 m
    h, sd = load('town_h')[::-1], load('town_sdf')[::-1]; c = J['cell']; X0, Y0 = J['x0'], -(J['z0'] + h.shape[0] * c)
    n = TG['n']; gx, gy = np.meshgrid(TG['x0'] + TG['cell'] * np.arange(n), TG['y0'] + TG['cell'] * np.arange(n)); at = lambda a, x, y: nd.map_coordinates(a, [(np.asarray(y) - Y0) / c - .5, (np.asarray(x) - X0) / c - .5], order=1, mode='nearest')
    H = at(nd.gaussian_filter(h, 2.5), gx, gy); care = at(sd, gx, gy) > -40; T = put_wavelet(C, 'town ground', H, STEP_TOWN, care)
    near = care & (abs(gx) < 1000) & (abs(gy) < 1000); e = T - H; report['town ground, error'] = f'{e[near].std():.2f} m in the middle, {e[care].std():.2f} m everywhere, at most {abs(e[care]).max():.1f} m'

    # 2. all the islands, every 160 m: where there is land, and how high it is
    z = load('isles_h'); k = 4; z = z[:z.shape[0] // k * k, :z.shape[1] // k * k]; b = z.reshape(z.shape[0] // k, k, z.shape[1] // k, k); land = (b > 0).mean((1, 3)) > .5; mean = np.where(b > 0, b, 0).sum((1, 3)) / np.maximum((b > 0).sum((1, 3)), 1)
    land, mean = land[::-1], mean[::-1]; put_mask(C, 'islands, coast', land); T2 = put_wavelet(C, 'islands, height', np.where(land, mean, 0), STEP_ISLES, land); e = (T2 - mean)[land]
    report['islands, error'] = f'{e.std():.1f} m, at most {abs(e).max():.0f} m'; report['islands, grid'] = f'{land.shape[1]} x {land.shape[0]} of {I["cell"] * k:.0f} m, first point ({I["x0"] + 2 * I["cell"]:.0f}, {-(I["z0"] + (land.shape[0] * k - 2) * I["cell"]):.0f})'

    # 3. the coast round the town, quays and breakwaters included; land to the left
    B = box(-4000, -4000, 4000, 4000); lines = [LineString(pts(e['geometry'])) for e in ways if tag(e, 'natural') == 'coastline']; big = box(-9000, -9000, 9000, 9000)
    right = {}                                                          # OpenStreetMap: land to the left of the line as well, so a point just left of each line is on land
    cells = list(polygonize(unary_union(lines + [B.exterior]))); seeds = []
    for l in lines:
        p = np.array(l.coords)
        for i in range(0, len(p) - 1, 3): d = p[i + 1] - p[i]; L = np.linalg.norm(d); m = (p[i] + p[i + 1]) / 2 + np.array([-d[1], d[0]]) / max(L, 1e-9) * .05; seeds.append(Point(m))
    from shapely.strtree import STRtree
    tr = STRtree(seeds); solid = [q for q in cells if len(tr.query(q, predicate='contains'))]
    solid += [Polygon(pts(e['geometry'])).buffer(0) for e in ways if tag(e, 'man_made') in ('breakwater', 'quay') and closed(e)]
    ground = unary_union(solid).intersection(B).buffer(.6).buffer(-.6); ground = [g for g in getattr(ground, 'geoms', [ground]) if g.area > 60]; coast = []; inner = box(-3999, -3999, 3999, 3999)
    for g in ground:
        g = shapely_orient(g.simplify(COAST))
        for r in [g.exterior, *g.interiors]:
            q = LineString(r.coords).intersection(inner); q = linemerge(q) if q.geom_type == 'MultiLineString' else q
            for l in getattr(q, 'geoms', [q]):
                if l.geom_type == 'LineString' and l.length > 8: coast.append(np.array(l.coords))
    N = put_lines(C, 'coast', coast); report['coast'] = f'{len(N)} lines, {sum(map(len, N))} points'

    # 4. streets: middle lines with a class; paths only in the middle of the town
    st, mid, cl = [], [], []
    for e in ways:
        q = tag(e, 'highway'); k = PRIM.get(q, 5 if q in FEET else None)
        if k is None or tag(e, 'tunnel') == 'yes': continue
        l = LineString(pts(e['geometry'])).intersection(box(-700, -600, 700, 700) if k == 5 else B)
        for g in getattr(l, 'geoms', [l]):
            if g.geom_type == 'LineString' and g.length > 12: st.append((k, g))
    for k in range(6):
        m = unary_union([g for q, g in st if q == k]); m = linemerge(m) if m.geom_type == 'MultiLineString' else m
        for g in getattr(m, 'geoms', [m]): mid.append(np.array(g.simplify(STREET).coords)); cl.append(k)
    N = put_lines(C, 'streets', mid, cl); report['streets'] = f'{len(N)} lines, {sum(map(len, N))} points, {sum(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() for p in N) / 1000:.0f} km'

    # 5. piers: two ends and a width
    piers = []
    for e in ways:
        if tag(e, 'man_made') != 'pier': continue
        p = pts(e['geometry'])
        if closed(e): r = np.array(Polygon(p).buffer(0).minimum_rotated_rectangle.exterior.coords)[:4]; s = [r[1] - r[0], r[2] - r[1]]; k = int(np.linalg.norm(s[1]) > np.linalg.norm(s[0])); m = r.mean(0); p = np.array([m - s[k] / 2, m + s[k] / 2]); w = int(round(min(np.linalg.norm(s[1 - k]), 6)))
        else: w = 2
        if np.abs(p).max() < 2000: piers += [(np.array([a, b]), max(w, 2)) for a, b in zip(p[:-1], p[1:]) if np.linalg.norm(b - a) > 4]
    put_lines(C, 'piers', [p for p, _ in piers], [w for _, w in piers]); report['piers'] = f'{len(piers)}'

    # 6. houses, in cells of 32 m: place, size, angle, height, wings
    HOUSES = houses(json.load(open(raw + '/q1.json'))['elements'], pts, at, load, J)
    put_houses(C, HOUSES); report['houses'] = f'{len(HOUSES)}, {sum(len(q["parts"]) for q in HOUSES)} boxes'
    data = C.finish(); open(out, 'wb').write(data)
    if not quiet:
        for k, v in C.cost.items(): print(f'{k:18} {v / 8 / 1024:7.2f} KB')
        for k, v in report.items(): print(f'{k}: {v}')
        print(out, len(data), 'bytes')
    return data, T, T2, HOUSES

# what stands on Tinganes and in front of it has its own colours (src/world.c, SPECIAL). The keys are the ends of the OpenStreetMap numbers
TINGANES = '28686 28684 65703 65701 28699 28691 28673 28676 28670 28672 28677 28693 28666 28681 28665 95947 28679 29617 95945 28695 32571 32572 32568 32574 32567 32564 32575'.split()
NAMED = {'Havnar Kirkja': 28, 'Vesturkirkjan': 29, 'Hotel Føroyar': 30, 'Norðurlandahúsið': 31}

def houses(el, pts, at, load, J):
    d = np.load(DEM); dsm = d['z'].astype(np.float32)[::-1] - 56.7 if DEM else None; h = load('town_h')[::-1]; out = []
    for e in el:
        t = e['tags']; g = e.get('geometry') or max((m['geometry'] for m in e.get('members', []) if m.get('role') == 'outer'), key=len); p = pts(g)
        if len(p) < 4 or t.get('building') == 'ruins': continue
        P = Polygon(p); P = P if P.is_valid else P.buffer(0); P = max(P.geoms, key=lambda q: q.area) if P.geom_type != 'Polygon' else P; P = Polygon(P.exterior).simplify(.4)
        if P.area < 14: continue
        c = np.array(P.centroid.coords[0]); id_ = str(e['id'])
        if not (-3560 < c[0] < 3580 and -3400 < c[1] < 3700): continue
        q = np.array(P.exterior.coords)[:-1]; g0 = at(h, q[:, 0], q[:, 1]); ground = (g0.min() + g0.max()) / 2; tall = float(np.percentile(at(dsm, np.r_[q[:, 0], c[0]], np.r_[q[:, 1], c[1]]), 75)) - ground
        if t.get('building:levels'): tall = max(tall, float(t['building:levels'].split(';')[0]) * 3 + 2)
        if t.get('height'): tall = float(t['height'].split()[0])
        special = TINGANES.index(id_[-5:]) + 1 if id_[-5:] in TINGANES and np.abs(c).max() < 200 else NAMED.get(t.get('name'), 0); parts = rectangles(P); r = Polygon(parts[0]); gable = P.area < 520
        top = 0 if P.area < 28 else np.clip(round((np.clip(tall + 1.2, 6.2, 11) if gable else np.clip(tall + .5, 4.2, 26)) - 4), 0, 22); boxes = []
        for r in parts:
            s0, s1 = r[1] - r[0], r[2] - r[1]; s0, s1 = (s0, s1) if np.linalg.norm(s0) >= np.linalg.norm(s1) else (s1, s0); boxes.append((r.mean(0), np.linalg.norm(s0), np.linalg.norm(s1), math.atan2(s0[1], s0[0]) % math.pi))
        out.append(dict(parts=boxes, top=int(top), special=special, flat=not gable))
    return out
DEM = ''
ANG = 64
def put_houses(C, hs):
    """Cell by cell, row by row, how many; then each. The angle is guessed from the last house (streets are straight), sizes from the kind of house."""
    C.key = 'houses'; cell = {}; q = lambda v: int(math.floor(v + .5))
    for h in hs:
        x, y = h['parts'][0][0]; x, y = q(x) + 3584, q(y) + 3584; cell.setdefault((y >> 5, x >> 5), []).append((y & 31, x & 31, h))
    N = 230; cnt = np.zeros((N + 1, N + 2), int); A = np.zeros((N + 1, N + 2), int); last = 0
    for j in range(N):
        for i in range(N):
            g = sorted(cell.get((j, i), []), key=lambda v: v[:2]); a = cnt[j - 1, i] + cnt[j, i - 1] + cnt[j - 1, i - 1] + cnt[j - 1, i + 1]; C.num(('n', min(int(a), 11)), len(g)); cnt[j, i] = len(g); y0 = 0
            guess = A[j, i - 1] if cnt[j, i - 1] else A[j - 1, i] if cnt[j - 1, i] else last
            for y, x, h in g:
                C.num(('y', min(len(g), 3)), y - y0); y0 = y; C.tree('x', x, 5); (_, L, W, an) = h['parts'][0]; an = q(an / math.pi * ANG) % ANG
                C.tree('a', (an - guess) % ANG, 6); guess = last = an; C.bit(('flat',), int(h['flat'])); f = int(h['flat']); w = max(2, q(W)); C.num(('w', f), w - 2); C.num(('l', f, min(w >> (1 + f), 9)), max(0, q(L) - w)); C.num(('top', f, min(w >> 2, 3)), h['top'])
                near = abs(j - 112) < 5 and abs(i - 112) < 5
                if near: C.num('special', h['special'])
                elif 1: C.bit(('named',), int(h['special'] > 0)); C.num('special', h['special']) if h['special'] else None
                C.num(('parts', f), len(h['parts']) - 1); m = np.array(h['parts'][0][0]); d = an * math.pi / ANG; u, v = np.array([math.cos(d), math.sin(d)]), np.array([-math.sin(d), math.cos(d)])
                for (c, L2, W2, a2) in h['parts'][1:]:                  # wings: placed along the axes of the main part, at the same angle or square to it
                    turn = int(abs(((a2 - d) / math.pi * 2 + .5) % 2 - .5) > .5); L2, W2 = (W2, L2) if turn else (L2, W2)
                    C.snum(('pu', f), q((c - m) @ u)); C.snum(('pv', f), q((c - m) @ v)); C.num(('pl', f), max(1, q(L2)) - 1); C.num(('pw', f), max(1, q(W2)) - 1)
            A[j, i] = last


if __name__ == '__main__':
    DEM = sys.argv[2] + '/dem_town.npz'
    main(*sys.argv[1:4])
