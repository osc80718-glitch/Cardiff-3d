"""Step 1: flat outlines of everything on the ground (streets, pavements, grass, water ...), without gaps or overlaps; bridges, railway and paint."""
from core import *
import time, shapely, roads, ground as GR
from shapely.geometry import box as sbox, Polygon
from collections import defaultdict
T0 = time.time(); say = lambda *a: print(f"{time.time()-T0:6.1f}s", *a, flush=True)
O = Out(); BOX = sbox(*AREA); arr = GR.arr; U = lambda *g: shapely.union_all(np.array([q for q in g if q is not None], object), grid_size=.01); D = lambda a, b: shapely.difference(a, b, grid_size=.01)
def tidy(g, tol, least=1.5):
    g = shapely.make_valid(shapely.simplify(g, tol)); return shapely.multipolygons([q for q in shapely.get_parts(g) if q.geom_type == "Polygon" and q.area > least] or [Polygon()])
# ---------------------------------------------------------------- streets
C = roads.chunks(); star = roads.star_arms(C); H = roads.holes(); H = Polygon() if H is None else H
for c in C: c.bb = (*c.xy.min(0), *c.xy.max(0))
C = [c for c in C if c.bb[0] < AREA[2]+60 and c.bb[2] > AREA[0]-60 and c.bb[1] < AREA[3]+60 and c.bb[3] > AREA[1]-60]; star = {n: A for n, A in star.items() if BOX.buffer(30).contains(shapely.points(roads.network.xy[n]))}
G = roads.Geo("raised"); cut = roads.raised(C, G); nr = len(G.F); roads.track(C, G); roads.platforms(C, G, BOX); say(len(C), "street pieces, raised", G.tris())
S = roads.surfaces([c for c in C if c.st == "g" and c.net != roads.RAIL], BOX, cut, star); say("street outlines")
W = [b for b in GR.water_bodies()[0] if b.poly.intersects(BOX)]; WU = tidy(shapely.intersection(U(*[b.poly for b in W]), BOX), .3, 6); say("water", len(W), round(WU.area))
hole = shapely.intersection(GR.ground_holes(), BOX); no = U(WU, hole) if not hole.is_empty else WU
done = no; layer = {}
for name, tol, src in (("asphalt", .15, ("main",)), ("asphalt2", .15, ("res", "svc")), ("setts", .2, ("ped", "steps")), ("pave", .15, ("pave",)), ("path", .2, ("foot",)), ("cycle", .2, ("cycle",)), ("dirt", .2, ("path",))):
    g = tidy(U(*[S[k] for k in src]), tol); g = D(g, done); layer[name] = g; done = U(done, g)
rows = GR.land_rows(AREA); green = [g for g, c, r in rows if c in ("park","dog_park","recreation_ground","grass","garden","flowerbed","allotments","orchard","meadow","nature_reserve","pitch","wood","forest","scrub","heath","shrubbery","grassland","cemetery","grave_yard","religious","greenfield") and not (c == "pitch" and GR.pitch_mat(r, g) != "g_pitch")]
green += GR.seen_green(AREA); ballast = [g for g, c, r in rows if c == "railway"]; carpark = [g for g, c, r in rows if c == "parking"]; hard = [g for g, c, r in rows if c == "pedestrian"]; say("land use")
for name, tol, g in (("setts2", .4, hard), ("grass", .5, green), ("asphalt3", .4, carpark), ("ballast", .5, ballast)):
    g = D(shapely.intersection(tidy(U(*g), tol, 12), BOX), done) if g else Polygon(); layer[name] = g; done = U(done, g)
# what is left: gardens where there are houses, paved ground in the rest of the town
from scipy.spatial import cKDTree
b = [q["bbox"] for q in common.table("building") if q["subtype"] == "residential"]; hx, hy = common.ll2xy([(q["xmin"]+q["xmax"])/2 for q in b], [(q["ymin"]+q["ymax"])/2 for q in b]); KT = cKDTree(np.column_stack([hx, hy]))
rest = D(BOX, done); q20 = arr([sbox(x, y, x+20, y+20) for x in np.arange(AREA[0], AREA[2], 20) for y in np.arange(AREA[1], AREA[3], 20)]); cc = shapely.get_coordinates(shapely.centroid(q20)); home = (np.array([len(k) for k in KT.query_ball_point(cc, 32)]) >= 4) & (np.hypot(cc[:,0], cc[:,1]-250) > 480)
garden = shapely.intersection(rest, shapely.union_all(q20[home])); layer["garden"] = garden; layer["hard"] = D(rest, garden); say("partition")
water = []
for b in W:
    g = shapely.intersection(b.poly, WU)
    if g.is_empty or g.area < 6: continue
    g = tidy(g, .3, 3); a = shapely.get_coordinates(shapely.segmentize(g, 10)); lx = np.concatenate([a, shapely.get_coordinates(shapely.point_on_surface(shapely.get_parts(g)))]); water.append(dict(kind=b.kind, poly=g, river=b.kind == "river", xy=lx, z=b.z(lx[:,0], lx[:,1])))
print([(w["kind"], round(w["poly"].area), round(float(np.median(w["z"])), 2), round(float(np.ptp(w["z"])), 2)) for w in water])
solid_ = roads._solid; roads._solid = lambda L, gaps, st=8.: solid_(L, gaps, 20.)               # longer pieces of yellow line
GM = roads.Geo("m"); roads.markings(C, star, GM); sig, bel = roads.crossings(C, star, GM, BOX)
pack = lambda G: [(G.mats[int(M[0])], V[F-b0]) for V, F, M, b0 in zip(G.V, G.F, G.M, np.cumsum([0]+[len(v) for v in G.V[:-1]]))]
deck = []
for c in C:                                                                   # bridges and ramps
    if c.st == "g" or c.net == roads.RAIL: continue
    a, z = roads.clean(c); w = c.w/2+(c.pw if c.net == roads.VEH else .15)
    for p, q, z0, z1 in zip(a[:-1], a[1:], z[:-1], z[1:]):
        if BOX.contains(shapely.Point(p)) and np.hypot(*(q-p)) > .2: deck.append((*p, z0, *q, z1, w*2))
lines = [(roads.kind(c.l) if c.net == roads.VEH else "", c.l.name if hasattr(c.l, "name") else "", c.w, c.pw if c.net == roads.VEH else 0, c.st, c.xy, c.z, bool(getattr(c.l, "oneway", 0))) for c in C if c.net == roads.VEH]
import pickle; pickle.dump(dict(layer=layer, water=water, WU=WU, hole=hole, H=H, raised=pack(G), paint=pack(GM), signals=sig, beacons=bel, deck=deck, lines=lines), open(f"{WORK}/outline.pkl", "wb")); say("saved")
