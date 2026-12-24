"""Check: drive along the middle of every street on the invisible parts made by the set-up test, looking for holes, steps, walls in the way.   check_drive.py floor_made.json"""
from core import *
import pickle, shapely
F = np.array(json.load(open(sys.argv[1]))); s = F[F[:, 8] == 0]; W = np.array(json.load(open(sys.argv[1]+".walls"))); D = np.array(json.load(open(f"{WORK}/data/deck.json"))).reshape(-1, 7); OL = pickle.load(open(f"{WORK}/outline.pkl", "rb"))
from scipy.spatial import cKDTree
T = cKDTree(s[:, [0, 2]]); WT = shapely.STRtree(shapely.linestrings(W[:, :4].reshape(-1, 2, 2))); DT = shapely.STRtree([shapely.linestrings([(q[0], q[2]), (q[3], q[5])]).buffer(q[6]/2+.1, cap_style="square") for q in D])
def under(x, z, y):
    """height of the highest floor or deck not more than 5 studs above y"""
    d, n = T.query((x, z), k=10); f = s[n]; i = (np.abs(x-f[:,0]) <= f[:,6]/2+.1) & (np.abs(z-f[:,2]) <= f[:,7]/2+.1); h = list((f[:,1]-(f[:,3]*(x-f[:,0])+f[:,5]*(z-f[:,2]))/f[:,4])[i])
    for k in DT.query(shapely.Point(x, z), predicate="intersects"): q = D[k]; dx, dz = q[3]-q[0], q[5]-q[2]; u = np.clip(((x-q[0])*dx+(z-q[2])*dz)/max(dx*dx+dz*dz, 1e-6), 0, 1); h.append(q[1]+(q[4]-q[1])*u)
    h = [v for v in h if v < y+5]; return max(h) if h else None
hole, step, block, n, km = [], [], [], 0, 0
for kind, name, wd, pw, st, xy, z, ow in OL["lines"]:
    if len(xy) < 2: continue
    g = shapely.linestrings(xy); zl = np.broadcast_to(np.asarray(z, float), (len(xy),)) if np.ndim(z) <= 1 and np.size(z) in (1, len(xy)) else None; y = None
    for v in np.arange(0, g.length, 2.):
        p = shapely.get_coordinates(g.interpolate(v))[0]
        if not (AREA[0]+2 < p[0] < AREA[2]-2 and AREA[1]+2 < p[1] < AREA[3]-2): y = None; continue
        x, zz = p[0]/STUD, -p[1]/STUD; y0 = y if y is not None else max(ground_z(*p), float(np.ravel(z)[0]) if v == 0 and np.size(z) else -99)/STUD+1; h = under(x, zz, y0); n += 1
        if h is None: hole.append((name, kind, *p.round())); y = None; continue
        if y is not None and abs(h-y)*STUD > .75: step.append((name, kind, *p.round(), round((h-y)*STUD, 1)))
        for k in WT.query(shapely.Point(x, zz).buffer(1.0/STUD), predicate="intersects"):
            if W[k, 4] < h+4 and W[k, 5] > h+1: block.append((name, kind, *p.round())); break
        y = h
    km += g.length/1000
say = lambda t, L: print(t, len(L), sorted({(str(q[0]), q[1]) for q in L}, key=str)[:14], [tuple(float(a) for a in q[2:]) for q in L[:: max(1, len(L)//14)]][:14])
print("streets", round(km, 1), "km, points", n); [print("   ", t, q[0], q[1], *(float(v) for v in q[2:])) for t, L in (("step", step), ("wall", block)) for q in L if q[0] or q[1] in ("main", "res")]; say("no floor", hole); say("steps over 75 cm", step); say("wall within 1 m of the middle", block)
