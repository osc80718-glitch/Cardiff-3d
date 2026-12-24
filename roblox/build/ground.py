"""Ground, streets, pavements, paint, bridges, railway and water, all cut to the simplified ground; plus the invisible driving floor."""
from core import *
import time, pickle, shapely, ground as GR
from shapely.geometry import box as sbox, Polygon
from collections import defaultdict
T0 = time.time(); say = lambda *a: print(f"{time.time()-T0:6.1f}s", *a, flush=True)
O = Out(); BOX = sbox(*AREA); arr = GR.arr; U = lambda *g: shapely.union_all(np.array([q for q in g if q is not None], object), grid_size=.01); D = lambda a, b: shapely.difference(a, b, grid_size=.01)
def tidy(g, tol, least=1.5):
    g = shapely.make_valid(shapely.simplify(g, tol)); return shapely.multipolygons([q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > least] or [Polygon()])
P_ = pickle.load(open(f"{WORK}/outline.pkl", "rb")); layer, water, WU, H = [P_[k] for k in ("layer", "water", "WU", "H")]; no = U(WU, P_["hole"]) if not P_["hole"].is_empty else WU
# ---------------------------------------------------------------- triangles of the simplified ground
xs = np.arange(AREA[0], AREA[2], CELL); X, Y = [q.ravel() for q in np.meshgrid(xs, np.arange(AREA[1], AREA[3], CELL))]; c4 = [np.column_stack([X+a*CELL, Y+b*CELL]) for a, b in ((0,0),(1,0),(1,1),(0,1))]
h4 = [ground_z(q[:,0], q[:,1]) for q in c4]; swne = h4[0]+h4[2] <= h4[1]+h4[3]; pt = lambda k, w: c4[k][w]
TRI = shapely.polygons(np.concatenate([np.stack([pt(i, w), pt(j, w), pt(k, w)], 1) for w, T in ((swne, ((0,1,2), (0,2,3))), (~swne, ((0,1,3), (1,2,3)))) for i, j, k in T])); TT = shapely.STRtree(TRI)
def drape(group, g, off, zf=ground_z):
    """cut a flat shape along the ground triangles and lay it on them"""
    P = arr([q for q in shapely.get_parts(g) if q.area > .02]) if not g.is_empty else arr([])
    if not len(P): return
    for S, ST in ((T4, T4T), (SQ, SQT)):                                       # big squares first, then small ones, then triangles
        i, j = ST.query(P, predicate="intersects"); P = shapely.get_parts(shapely.intersection(P[i], S[j])); P = P[(shapely.get_type_id(P) == 3) & (shapely.area(P) > .005)]
    i, j = TT.query(P, predicate="intersects"); q = shapely.get_parts(shapely.intersection(P[i], TRI[j])); q = q[(shapely.get_type_id(q) == 3) & (shapely.area(q) > .004)]
    v, t, _ = GR.triangulate(shapely.normalize(q)); a = v[t]; e, f = a[:,1]-a[:,0], a[:,2]-a[:,0]; w = e[:,0]*f[:,1]-e[:,1]*f[:,0] < 0; a[w] = a[w][:, ::-1]; a = a[~shapely.contains_properly(UNDER, shapely.polygons(a))]; O.tri(group, np.concatenate([a, (zf(a[...,0], a[...,1])+off)[..., None]], -1))
UNDER = shapely.union_all([shapely.buffer(q, -.3) for r in common.table("building") for q in [common.geom_xy(r["geometry"])] if q.area > 60 and not r["is_underground"] and r["class"] not in ("roof", "parking", "carport", "stadium", "train_station") and q.intersects(BOX)]); shapely.prepare(UNDER)
T4 = arr([sbox(x, y, x+320, y+320) for x in np.arange(AREA[0], AREA[2], 320) for y in np.arange(AREA[1], AREA[3], 320)]); T4T = shapely.STRtree(T4)
SQ = arr([sbox(x, y, x+80, y+80) for x in np.arange(AREA[0], AREA[2], 80) for y in np.arange(AREA[1], AREA[3], 80)]); SQT = shapely.STRtree(SQ)
def skirt(group, g, top, bottom, keep=None, step=8, zf=ground_z):
    """upright strip along the edge of a flat shape, facing outwards"""
    for r in shapely.get_parts(g):
        for k, q in enumerate([r.exterior, *r.interiors]):
            a = shapely.get_coordinates(shapely.segmentize(q, step)); a = a if shapely.is_ccw(q) == (k == 0) else a[::-1]; m = (a[1:]+a[:-1])/2; d = a[1:]-a[:-1]; n = np.column_stack([d[:,1], -d[:,0]])/np.maximum(np.hypot(*d.T), 1e-6)[:, None]
            w = (m[:,0] > AREA[0]+.05) & (m[:,0] < AREA[2]-.05) & (m[:,1] > AREA[1]+.05) & (m[:,1] < AREA[3]-.05); w &= True if keep is None else shapely.contains_xy(keep, *(m+n*.3).T); z = zf(a[:,0], a[:,1])
            p = lambda s, h: np.column_stack([a, z+h])[s][w]; f, b = slice(None, -1), slice(1, None); O.quad(group, p(f, bottom), p(b, bottom), p(b, top), p(f, top))
for k, g in layer.items(): drape({"asphalt3": "asphalt2", "setts2": "setts"}.get(k, k), g, LIFT+(KERB if k == "pave" else 0))
road = U(layer["asphalt"], layer["asphalt2"]); shapely.prepare(road); skirt("kerb", layer["pave"], LIFT+KERB, LIFT-.15, road); other = D(BOX, U(road, layer["pave"])); shapely.prepare(other); skirt("pave", layer["pave"], LIFT+KERB, LIFT-.15, other)
land = D(BOX, no); shapely.prepare(land); say("draped", sum(O.count().values()))
# ---------------------------------------------------------------- water: level surfaces, stone sides
from scipy.spatial import cKDTree
for w_ in water:
    g = w_["poly"]; T = cKDTree(w_["xy"]); lev = lambda x, y: w_["z"][T.query(np.column_stack([np.ravel(x), np.ravel(y)]))[1]].reshape(np.shape(x))
    if not w_["river"]: drape("water", g, 0, lev)
    for r in shapely.get_parts(g):                                            # sides from the ground down to below the water
        for k, q in enumerate([r.exterior, *r.interiors]):
            a = shapely.get_coordinates(shapely.segmentize(q, 8)); a = a if shapely.is_ccw(q) == (k == 0) else a[::-1]; m = (a[1:]+a[:-1])/2; d = a[1:]-a[:-1]; n = np.column_stack([d[:,1], -d[:,0]])/np.maximum(np.hypot(*d.T), 1e-6)[:, None]; w = shapely.contains_xy(land, *(m+n*.3).T)
            zt = ground_z(a[:,0], a[:,1])+LIFT+.01; zb = np.minimum(lev(a[:,0], a[:,1])-(2.5 if w_["river"] else .4), zt-.1); A, B_ = np.column_stack([a, zb]), np.column_stack([a, zt]); O.quad("bank", A[1:][w], A[:-1][w], B_[:-1][w], B_[1:][w])
say("water")
# ---------------------------------------------------------------- bridges, embankments, track (geometry of the Blender model, without its smallest parts)
RM = {"road_main":"asphalt","road_res":"asphalt2","road_svc":"asphalt2","granite_paving":"setts","pavement":"pave","tarpath":"path","cycle_red":"cycle","dirtpath":"dirt","setts":"setts","rail_ballast":"ballast","embank":"grass","retaining":"wall","concrete":"concrete","concrete_dark":"concrete","kerb":"kerb","bridge_steel":"steel","pavement_tar":"path","mark_white":"white","platform_edge":"kerb","rail_top":"steel","deck_wood":"dirt"}
keepbox = D(BOX, H) if not H.is_empty else BOX; shapely.prepare(keepbox); inside = lambda P: P[shapely.contains_xy(keepbox, *P.mean(1)[:, :2].T)]
for m, P in P_["raised"]:
    if m in RM: O.tri(RM[m], inside(P))
for m, P in P_["paint"]:                                                      # painted lines sit 4 cm above the road
    P = inside(P).copy(); flat = np.abs(P[...,2]-ground_z(P[...,0], P[...,1])-.36) < .02; P[...,2] += np.where(flat, LIFT-.32, 0); O.tri({"mark_white": "white", "mark_yellow": "yellow"}[m], P)
O.save("ground"); say("done", O.count(), "total", sum(O.count().values()))
