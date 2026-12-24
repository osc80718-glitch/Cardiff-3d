"""Step 3: the invisible floor cars drive on, the river as rows of Terrain water, and what else the set-up script needs."""
from core import *
import time, pickle, shapely, ground as GR
from shapely.geometry import box as sbox, Polygon
from collections import defaultdict
T0 = time.time(); say = lambda *a: print(f"{time.time()-T0:6.1f}s", *a, flush=True)
O = Out(); BOX = sbox(*AREA); arr = GR.arr; U = lambda *g: shapely.union_all(np.array([q for q in g if q is not None], object), grid_size=.01); D = lambda a, b: shapely.difference(a, b, grid_size=.01)
def tidy(g, tol, least=1.5):
    g = shapely.make_valid(shapely.simplify(g, tol)); return shapely.multipolygons([q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > least] or [Polygon()])
P_ = pickle.load(open(f"{WORK}/outline.pkl", "rb")); WU = P_["WU"]; xs = np.arange(AREA[0], AREA[2], CELL)
# ---------------------------------------------------------------- invisible floor: tilted slabs within 4 cm of the drawn ground
solid = shapely.union_all([shapely.buffer(q, -1.5) for r in common.table("building") for q in [common.geom_xy(r["geometry"])] if q.area > 250 and q.intersects(BOX)]); solid = solid.difference(shapely.union_all([shapely.linestrings(l[5]).buffer(l[2]/2+3) for l in P_["lines"] if len(l[5]) > 1])); shapely.prepare(solid); shapely.prepare(WU); floor = []
def planes(x, y, c):
    """one slab if the square is flat to 4 cm, else one for each of its two triangles"""
    p = np.array([(x, y), (x+c, y), (x+c, y+c), (x, y+c), (x+c/2, y+c/2)]); z = ground_z(p[:,0], p[:,1])+LIFT; A = np.column_stack([p-p[4], np.ones(5)]); s = np.linalg.lstsq(A, z, rcond=None)[0]
    if np.abs(A@s-z).max() < .04: return [s]
    T = ((0,1,2), (0,2,3)) if z[0]+z[2] <= z[1]+z[3] else ((0,1,3), (1,2,3)); return [np.linalg.solve(A[list(t)], z[list(t)]) for t in T]
def cover(x, y, c):
    b = sbox(x, y, x+c, y+c)
    if solid.contains(b): return
    if WU.intersects(b):
        if c > 4: [cover(x+a*c/2, y+b_*c/2, c/2) for a in (0, 1) for b_ in (0, 1)]; return
        if WU.contains(shapely.Point(x+c/2, y+c/2)): return
    for s in planes(x, y, c): floor.append((x+c/2, y+c/2, s[2], s[0], s[1], c))
for x in xs:
    for y in np.arange(AREA[1], AREA[3], CELL): cover(x, y, CELL)
say("floor slabs", len(floor)); fill = []                                    # river water in 4-stud rows, for Terrain
from scipy.spatial import cKDTree
for w_ in P_["water"]:
    if not w_["river"]: continue
    g = w_["poly"]; T = cKDTree(w_["xy"]); x0, y0, x1, y1 = g.bounds; st = 4*STUD; gb = g.buffer(1.2); shapely.prepare(gb)
    for y in np.arange(math.floor(y0/st)*st, y1, st):
        for r in shapely.get_parts(shapely.intersection(gb, shapely.linestrings([(x0-5, y+st/2), (x1+5, y+st/2)]))):
            if r.length > 1: c = shapely.get_coordinates(r); xa, xb = c[:,0].min(), c[:,0].max(); fill.append((xa, xb, y+st/2, float(w_["z"][T.query([((xa+xb)/2, y+st/2)])[1]][0])))
R3 = lambda L: [[round(float(v), 4) for v in f] for f in L]
json.dump(dict(floor=R3(floor), deck=R3(P_["deck"]), fill=R3(fill), signals=R3(P_["signals"]), beacons=R3(P_["beacons"])), open(f"{WORK}/floor.json", "w")); say("deck", len(P_["deck"]), "river rows", len(fill), "signals", len(P_["signals"]), len(P_["beacons"]))
