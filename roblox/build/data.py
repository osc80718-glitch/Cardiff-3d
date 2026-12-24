"""Step 4: everything the set-up script places itself, in studs: driving floor, invisible walls, river, trees, lamps, start points, street names."""
from core import *
import pickle, shapely, common
from shapely.geometry import box as sbox, Point
F = json.load(open(f"{WORK}/floor.json")); OL = pickle.load(open(f"{WORK}/outline.pkl", "rb")); BOX = sbox(*AREA); S = STUD; r = lambda v, n=2: [round(float(a), n) for a in np.ravel(v)]
save = lambda n, d: (json.dump(d, open(f"{WORK}/data/{n}.json", "w"), separators=(",", ":")), print(n, os.path.getsize(f"{WORK}/data/{n}.json")//1000, "kB"))
# floor: middle of the top face, slopes to the east and north, size
f = np.array(F["floor"]); out = []
for x, y, z, gx, gy, c in f: out += [*r((x/S, z/S, -y/S)), *r((gx, gy), 4), *r(c/S, 1)]
save("floor", out)
E = np.array([q[a:a+3] for q in F["deck"] for a in (0, 3)]); E2 = E.copy()     # bridge pieces that meet end to end share one height, so that there is no lip
for i, (x, y, z) in enumerate(E): m = (np.hypot(E[:,0]-x, E[:,1]-y) < .6) & (np.abs(E[:,2]-z) < 1.2); E2[i, 2] = E[m, 2].mean()
F["deck"] = [[*E2[2*i], *E2[2*i+1], q[6]] for i, q in enumerate(F["deck"])]
d = []
for x0, y0, z0, x1, y1, z1, w in F["deck"]: d += r((x0/S, z0/S, -y0/S, x1/S, z1/S, -y1/S, w/S))
save("deck", d); w = []
for xa, xb, y, z in F["fill"]: w += r((xa/S, xb/S, -y/S, z/S), 1)
save("river", w)
# walls: outlines of blocks of buildings, castle, stadium and station
feet = [p for i, p, g, c in pickle.load(open(f"{WORK}/feet.pkl", "rb")) if c != 4]; ids = set(sum((json.load(open(f"{BL}/landmarks/{n}.json"))["exclude_ids"] for n in ("castle", "cathays", "stadium", "station", "centre", "streets")), [])) | set(json.load(open(f"{HERE}/street3d.json")))
for b in common.table("building"):
    if b["id"] in ids and b["class"] not in ("roof", "carport") and not b["is_underground"]:
        g = common.geom_xy(b["geometry"])
        if g.area > 40 and g.intersects(BOX): feet.append(g)
feet.append(shapely.Polygon([(-358.0,432.9), (-359.6,427.3), (-363.7,428.5), (-362.1,434.1)]))   # the Angel Hotel's porch
if not OL["hole"].is_empty: feet.append(OL["hole"])
arc = []                                                                       # arcades and covered streets stay open where a street runs through
roads_ = shapely.union_all([shapely.linestrings(l[5]).buffer(l[2]/2+.3, cap_style="flat") for l in OL["lines"] if len(l[5]) > 1]); U = shapely.union_all([shapely.make_valid(p).buffer(.8, join_style="mitre") for p in feet if p.area > 25], grid_size=.01).buffer(-.8, join_style="mitre"); hit = U.intersection(roads_).area; U = U.difference(roads_); n = 0; W = []
for p in shapely.get_parts(U):
    if p.geom_type != "Polygon" or p.area < 12: continue
    q = p.simplify(.9)
    for ring in [q.exterior]:
        a = shapely.get_coordinates(ring); z = ground_z(a[:,0], a[:,1])
        for i in range(len(a)-1):
            if np.hypot(*(a[i+1]-a[i])) > .5 and BOX.contains(Point((a[i]+a[i+1])/2)): W += r((a[i,0]/S, -a[i,1]/S, a[i+1,0]/S, -a[i+1,1]/S, min(z[i], z[i+1])/S-4, 40), 1); n += 1
# railway banks: solid along their foot, so that cars stay off the line as in real life; streets over or under it stay open
bank = []
for m, Q in OL["raised"]:
    if m in ("embank", "rail_ballast", "retaining"): Q = np.asarray(Q); h = (Q[...,2]-ground_z(Q[...,0], Q[...,1])).max(1) > .6; bank += list(shapely.polygons(Q[h][..., :2]))
bank = np.array(bank, object); bank = bank[shapely.area(bank) > .02]; way = [shapely.linestrings(l[5]).buffer(l[2]/2+l[3]*0+1.2, cap_style="flat") for l in OL["lines"] if len(l[5]) > 1]+[shapely.linestrings([q[:2], q[3:5]]).buffer(q[6]/2+.5) for q in np.array(F["deck"]) if np.hypot(*(q[3:5]-q[:2])) > .05]; way = shapely.union_all(way)
B = shapely.union_all(shapely.make_valid(shapely.buffer(bank, .3)), grid_size=.01).buffer(-.6).difference(way).difference(U.buffer(.5)); nb = 0
for p in shapely.get_parts(B):
    if p.geom_type != "Polygon" or p.area < 15: continue
    q = p.simplify(1.)
    for ring in [q.exterior, *[r_ for r_ in q.interiors if shapely.polygons(r_).area > 60]]:
        a = shapely.get_coordinates(shapely.segmentize(ring, 60)); z = ground_z(a[:,0], a[:,1])
        for i in range(len(a)-1):
            if np.hypot(*(a[i+1]-a[i])) > .5 and BOX.buffer(-1).contains(Point((a[i]+a[i+1])/2)): W += r((a[i,0]/S, -a[i,1]/S, a[i+1,0]/S, -a[i+1,1]/S, min(z[i], z[i+1])/S-4, 44), 1); nb += 1
# side rails on bridges where there is a drop
DK = np.array(F["deck"]); nr = 0; low = shapely.STRtree([shapely.linestrings([q[:2], q[3:5]]).buffer(q[6]/2-.05, cap_style="flat") for q in DK])
for k, q in enumerate(DK):
    a, b = q[:2], q[3:5]; L = np.hypot(*(b-a))
    if L < .4: continue
    t = (b-a)/L; o = np.array([-t[1], t[0]])
    for side in (-1, 1):
        cut = max(1, round(L/8)); e = [a+(b-a)*i/cut+o*side*(q[6]/2+.1) for i in range(cut+1)]
        for i in range(cut):
            m = (e[i]+e[i+1])/2+o*side*.5; z = q[2]+(q[5]-q[2])*(i+.5)/cut
            if z-ground_z(*m)-LIFT < .9 or any(j != k and abs((DK[j][2]+DK[j][5])/2-z) < 2.5 for v in (m, e[i]+o*side*.05, e[i+1]+o*side*.05, (e[i]+e[i+1])/2) for j in low.query(Point(v), predicate="intersects") if low.geometries[j].buffer(-.3).contains(Point(v))): continue
            W += r((e[i][0]/S, -e[i][1]/S, e[i+1][0]/S, -e[i+1][1]/S, z/S-2, 6), 1); nr += 1
print("bank walls", nb, "bridge rails", nr); save("walls", W); print("floor", len(f), "walls", n, "road under buildings", round(hit), "m2")
# trees and lamps: x, base height, z, width scale, height scale, turn
P = np.load(f"{WORK}/plants.npz"); T = {}; MAP = dict(oak="T_round", copper="T_round", plane="T_sycamore", sycamore="T_sycamore", lime="T_lime", birch="T_birch", cherry="T_cherry", cypress="T_cypress", poplar="T_cypress", pine="T_cypress", willow="T_sycamore", shrub="T_shrub", hedge="T_hedge", lamps_street="T_lamp", lamps_lantern="T_lantern"); Hn = dict(oak=(15, 7.6), copper=(15.8, 6.6), plane=(20.5, 8)); Tn = dict(T_round=(15.5, 6.6), T_sycamore=(16.5, 6.2))
wet = OL["WU"].buffer(.5); shapely.prepare(wet); drive = shapely.union_all([OL["layer"]["asphalt"], OL["layer"]["asphalt2"]]).buffer(-.3); shapely.prepare(drive); drop = 0
for k, v in P.items():
    t = MAP.get(k)
    if t is None: continue
    bad = shapely.contains_xy(wet, v[:,0], v[:,1]) | shapely.contains_xy(drive, v[:,0], v[:,1]); drop += int(bad.sum()); v = v[~bad]; h, q = Hn.get(k, Tn.get(t, (1, 1))); a, b = Tn.get(t, (1, 1)); sw, sh = v[:,3]*q/b, v[:,5]*h/a; base = ground_z(v[:,0], v[:,1])+(LIFT if "lamp" in k else .1)
    T.setdefault(t, []).extend(r(np.column_stack([v[:,0]/S, base/S, -v[:,1]/S, sw if t != "T_hedge" else v[:,3], sh, v[:,6]]), 2))
for x, y, z, yaw in F["signals"]: T.setdefault("T_signal", []).extend(r((x/S, (ground_z(x, y)+LIFT)/S, -y/S, 1, 1, yaw)))
for x, y, z, yaw in F["beacons"]: T.setdefault("T_beacon", []).extend(r((x/S, (ground_z(x, y)+LIFT)/S, -y/S, 1, 1, yaw)))
save("plants", T); print({k: len(v)//6 for k, v in T.items()}, "left out", drop)
# start points on Castle Street, facing along the left-hand lane; and the named streets for a sign or a map later on
names = {}
for kind, name, wd, pw, st, xy, z, ow in OL["lines"]:
    if name and len(xy) > 1: names.setdefault(name, []).append((xy, wd, ow, kind))
print(len(names), "named streets", [k for k in names if "Castle" in k or "Kings" in k or "Boulevard" in k]); start = []
L = [q for n in ("Castle Street", "Duke Street", "Boulevard de Nantes", "Kingsway") for q in names.get(n, [])]
for xy, wd, ow, kind in L:
    g = shapely.linestrings(xy)
    for v in np.arange(9, g.length-9, 11):
        p, q = [shapely.get_coordinates(g.interpolate(v+a))[0] for a in (-1, 1)]; t = (q-p)/np.hypot(*(q-p)); n_ = np.array([-t[1], t[0]]); c = (p+q)/2+n_*(0 if ow else wd/4)
        if len(start) < 24*4: start += r((c[0]/S, (ground_z(*c)+LIFT)/S, -c[1]/S, math.atan2(-t[0], t[1])), 3)
save("starts", start); save("streets", {k: [r(np.column_stack([shapely.get_coordinates(shapely.simplify(shapely.linestrings(xy), 1.5))/S])*(1, -1), 0) for xy, *_ in v] for k, v in names.items()}); print("starts", len(start)//4)
