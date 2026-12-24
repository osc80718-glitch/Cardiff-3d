"""Step 3c: the city beyond the drivable square, kept very light: satellite-coloured ground for 1.6 km and plain blocks of buildings for 700 m."""
from core import *
import shapely, pack, buildings as B
from PIL import Image
from shapely.geometry import box as sbox
f = np.load(f"{BL}/data/far.npz"); Z = f["z"]; W_, S_, E_, N_ = f["box"]; T3 = 1600/3; X0, Y0 = AREA[0]-3*T3, AREA[1]-3*T3; SPAN = 9*T3; R = np.random.default_rng(5); O = Out()
def far_ground(x, y):
    lon, lat = common.xy2ll(x, y); return nd.map_coordinates(np.nan_to_num(Z), [(N_-np.asarray(lat))/(N_-S_)*(Z.shape[0]-1), (np.asarray(lon)-W_)/(E_-W_)*(Z.shape[1]-1)], order=1)
# one picture for the ground: open satellite colours, a little stronger, softened up to size
im = Image.open(f"{BL}/data/far.jpg").convert("RGB"); g = (np.arange(1024)+.5)/1024; X, Y = np.meshgrid(X0+g*SPAN, Y0+(1-g)*SPAN); lon, lat = common.xy2ll(X, Y); a = np.array(im).astype(float); r, c = (N_-lat)/(N_-S_)*(a.shape[0]-1), (lon-W_)/(E_-W_)*(a.shape[1]-1)
t = np.stack([nd.map_coordinates(a[..., k], [r, c], order=3, mode="nearest") for k in range(3)], -1); t = t*1.25+R.normal(0, 5, t.shape[:2])[..., None]; Image.fromarray(np.clip(t, 0, 255).astype("u1")).save(f"{WORK}/tex/far.jpg", quality=88)
n = 8; s = T3/n; hole = lambda x, y: AREA[0]-1 < x < AREA[2]-1 and AREA[1]-1 < y < AREA[3]-1
xs = X0+np.arange(9*n)*s; ys = Y0+np.arange(9*n)*s; OL = __import__("pickle").load(open(f"{WORK}/outline.pkl", "rb"))
for x in xs:
    for y in ys:
        if hole(x+s/2, y+s/2): continue
        q = np.array([(x, y), (x+s, y), (x+s, y+s), (x, y+s)]); z = ground_z(q[:,0], q[:,1]); near = max(AREA[0]-x-s, x-AREA[2], AREA[1]-y-s, y-AREA[3]); z = z-(.25 if near < 1 else 0); P = np.column_stack([q, z]); u = np.column_stack([(q[:,0]-X0)/SPAN, (q[:,1]-Y0)/SPAN]); O.quad("far", *P[:, None], uv=np.broadcast_to(u, (1, 4, 2)))
# blocks of buildings
ring = sbox(AREA[0]-700, AREA[1]-700, AREA[2]+700, AREA[3]+700).difference(sbox(*AREA)); shapely.prepare(ring); feet = {}
for b in common.table("building"):
    if b["is_underground"]: continue
    p = common.geom_xy(b["geometry"])
    if p.area < 35 or not ring.contains(p.centroid): continue
    h = b["height"] if "height" in b and b["height"] else None; h = float(h) if h and h == h else (7.5 if p.area < 260 else 9.); feet.setdefault(min(60, round(h/2.5)*2.5) if h > 11 else 7.5, []).append(p)
wall = ("far_red", "far_stone", "far_pale"); cnt = 0
for h, L in feet.items():
    for p in shapely.get_parts(shapely.make_valid(shapely.union_all(np.array(L, object), grid_size=.05).buffer(1.6, join_style="mitre").buffer(-1.6, join_style="mitre"))):
        if p.geom_type != "Polygon" or p.area < 45: continue
        q = shapely.simplify(shapely.Polygon(p.exterior), 2.2); q = q if q.geom_type == "Polygon" and q.is_valid and q.area > 30 else p.minimum_rotated_rectangle; a = shapely.get_coordinates(shapely.orient_polygons(q))[:-1]; z = ground_z(a[:,0], a[:,1]); zb, zt = z.min()-1, z.mean()+h; b = np.roll(a, -1, 0); k = len(a); P = lambda v, w: np.column_stack([v, np.full(k, w)]); O.quad(wall[int(R.choice(3, p=(.5, .28, .22)))] if h < 14 else "far_pale", P(a, zb), P(b, zb), P(b, zt), P(a, zt))
        m = q.minimum_rotated_rectangle; mc = shapely.get_coordinates(m)[:4]; e = np.hypot(*(mc[1]-mc[0])), np.hypot(*(mc[2]-mc[1])); lo = min(e)
        if h < 14 and lo < 16 and q.area > .72*m.area:                         # a long narrow block gets a pitched roof
            if e[0] < e[1]: mc = np.roll(mc, -1, 0)
            r0, r1 = (mc[3]+mc[0])/2, (mc[1]+mc[2])/2; zr = zt+lo*.36; V = lambda v, w: np.array([*v, w]); C = [V(v, zt-.2) for v in mc]; A_, B_ = V(r0, zr), V(r1, zr); cc = shapely.is_ccw(shapely.linearrings(np.vstack([mc, mc[:1]]))); tr = [(C[0], C[1], B_), (C[0], B_, A_), (C[2], C[3], A_), (C[2], A_, B_), (C[1], C[2], B_), (C[3], C[0], A_)]; O.tri("far_slate", np.array(tr) if cc else np.array(tr)[:, ::-1])
        else:
            v, tt, _ = __import__("ground").triangulate(np.array([q], object)); t_ = v[tt]; e1, e2 = t_[:,1]-t_[:,0], t_[:,2]-t_[:,0]; w = e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0] < 0; t_[w] = t_[w][:, ::-1]; O.tri("far_slate" if h < 11 else "far_felt", np.concatenate([t_, np.full((*t_.shape[:2], 1), zt)], -1))
        cnt += 1
print("blocks", cnt, O.count(), sum(O.count().values())); O.save("ring")
G = GLB(); LK = {"far": ("Grass", (150, 150, 145)), "far_red": ("Brick", (128, 78, 64)), "far_stone": ("Limestone", (140, 130, 116)), "far_pale": ("Concrete", (188, 184, 174)), "far_slate": ("Slate", (92, 96, 104)), "far_felt": ("Concrete", (120, 120, 118))}
PAL = [k for k in LK if k != "far"]; sw = np.zeros((64, 64*len(PAL), 3), "u1")
for i, k in enumerate(PAL): sw[:, i*64:(i+1)*64] = LK[k][1]; sw[::16, i*64:(i+1)*64] = np.array(LK[k][1])*.86; sw[8:12, i*64+20:i*64+34] = np.array(LK[k][1])*(.45 if i < 3 else .9)
Image.fromarray(sw).save(f"{WORK}/tex/far_blocks.png"); BL_ = [[], []]
for k in O.v:
    P, uv = O.get(k)
    while k != "far":                                                          # halve very long triangles, so that no mesh is too wide
        e = np.linalg.norm(np.roll(P, -1, 1)-P, axis=2); w = e.max(1) > 160
        if not w.any(): break
        q = np.stack([np.roll(t, -i, 0) for t, i in zip(P[w], e[w].argmax(1))]); m = (q[:,0]+q[:,1])/2; P = np.concatenate([P[~w], np.stack([q[:,0], m, q[:,2]], 1), np.stack([m, q[:,1], q[:,2]], 1)]); uv = np.zeros((len(P), 3, 2))
    if k != "far": uv = np.tile(((PAL.index(k)+.12)/len(PAL), .28), (len(P), 3, 1)); BL_[0].append(P); BL_[1].append(uv)
for k, (P, uv) in dict(far=O.get("far"), farblocks=[np.concatenate(v) for v in BL_]).items():
    P, uv = clean(P, uv); m = G.material(k, image=f"{WORK}/tex/{'far.jpg' if k == 'far' else 'far_blocks.png'}"); cc = P.mean(1); ij = np.floor((cc[:, :2]-(X0, Y0))/(T3 if k == "far" else 384)).astype(int)
    for i, j in np.unique(ij, axis=0): w = (ij == (i, j)).all(1); G.add(f"{k}__{i}_{j}", P[w], uv[w], m); assert not pack.big(P[w]), (k, i, j)
pack.marks(G); print("6_beyond_the_edge.glb", round(G.write(f"{pack.OUT}/6_beyond_the_edge.glb")/1e6, 1), "MB", len(G.mesh), "meshes")
