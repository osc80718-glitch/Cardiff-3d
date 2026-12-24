"""Step 2c: light copies of the landmark models: the smallest parts dropped, the rest simplified, plain colours grouped to a few Roblox materials."""
from core import *
import time, bpy, pyfqmr
from collections import defaultdict
T0 = time.time(); bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); print("open", round(time.time()-T0, 1), flush=True)
# object name start: (smallest part kept in metres, allowed error in metres)
KEEP = {"castle_walls": (1.3, .2), "castle_west": (1.1, .16), "castle_apart": (1.1, .14), "castle_clock": (.8, .09), "castle_south": (.9, .1), "castle_keep": (1., .1), "castle_motte": (1, .12), "castle_lodging": (1., .1), "castle_animal": (.5, .07), "castle_moat": (1, .12), "castle_green": (1, .08), "castle_ward": (1, .08), "castle_paving": (1, .05),
 "war_memorial": (1., .12), "city_hall_clock": (.9, .09), "city_hall_dome": (.8, .09), "museum_dome": (.8, .09), "university_main_roof": (1.5, .15), "museum_steps": (1, .06), "civic_statues": (.6, .08),
 "st_johns": (.8, .09), "stadium_bowl": (3., .3), "stadium_shell": (1.2, .12), "stadium_frames": (1., .08), "stadium_trusses": (1.5, .12), "stadium_river": (1.2, .12), "stadium_masts": (1.2, .10), "stadium_roof_panels": (1.5, .1), "stadium_roof_fixed": (1.5, .12), "armspark_stands": (1.2, .1), "stadium_gates": (1, .08), "stadium_cables": (1, .06), "stadium_apron": (1, .06), "armspark": (1, .06), "stadium_pitch": (1, .05),
 "station_canopy": (3., .25), "station_buildings": (1.3, .12), "station_booking": (.9, .09), "central_square_bbc": (1.2, .1), "station_trains": (1., .1), "station_water": (1., .15), "station_platforms": (1.2, .1), "station_formation": (1, .08), "station_wings": (1., .08), "station_south": (1., .08), "station_overhead": (4., .12), "betty": (.4, .03), "central_square_furniture": (1., .1)}      # the other civic buildings and offices are shells with photographed fronts
def corners(o):
    m = o.data; m.calc_loop_triangles(); n = len(m.loop_triangles); t = np.empty(n*3, "i4"); m.loop_triangles.foreach_get("vertices", t); mi = np.empty(n, "i4"); m.loop_triangles.foreach_get("material_index", mi); v = np.empty(len(m.vertices)*3, "f4"); m.vertices.foreach_get("co", v); M = np.array(o.matrix_world); return (v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3])[t.reshape(-1, 3)], mi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def islands(P):
    c = P.reshape(-1, 3); u, inv = np.unique(np.round((c-c.min(0))*250).astype(int), axis=0, return_inverse=True); F = inv.reshape(-1, 3); g = coo_matrix((np.ones(len(F)*2), (np.r_[F[:,0], F[:,1]], np.r_[F[:,1], F[:,2]])), shape=(len(u), len(u))); return connected_components(g, False)[1][F[:,0]]
def lighten(P, least, err):
    lab = islands(P); k = lab.max()+1; lo = np.full((k, 3), 1e9); hi = -lo
    for q in range(3): np.minimum.at(lo, lab, P[:,q]); np.maximum.at(hi, lab, P[:,q])
    d = np.sort(hi-lo, 1); ok = (d[:,2] > least) & (d[:,1] > .12) | (d[:,2] > 4*least); P = P[ok[lab]]
    if not len(P): return P
    c = P.reshape(-1, 3).mean(0); u, inv = np.unique(np.round((P.reshape(-1, 3)-c)*500).astype(int), axis=0, return_inverse=True); F = inv.reshape(-1, 3); F = F[(F[:,0] != F[:,1]) & (F[:,1] != F[:,2]) & (F[:,0] != F[:,2])]
    if len(F) < 12: return (u/500.)[F]+c
    # solid pieces may be simplified freely; open sheets (walls, glass, lawns) must keep their outline, or they shrink away to nothing
    g = coo_matrix((np.ones(len(F)*2), (np.r_[F[:,0], F[:,1]], np.r_[F[:,1], F[:,2]])), shape=(len(u), len(u))); lab = connected_components(g, False)[1][F[:,0]]; e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); k, first, n = np.unique(e[:,0].astype("i8")*len(u)+e[:,1], return_inverse=True, return_counts=True); open_ = np.zeros(lab.max()+1, bool); open_[np.tile(lab, 3)[n[first.ravel()] == 1]] = True; w = open_[lab]; out = []
    for sel, border in ((F[~w], False), (F[w], True)):
        if not len(sel): continue
        old = (u/500.)[sel]; q = old if len(sel) < 12 else shrink(u/500., sel, err, border)
        if area(q) < .88*area(old): q = shrink(u/500., sel, err, True)
        q = q if area(q) > .88*area(old) else old
        if len(q) > 60: z = flat(q, 4 if err < .1 else 8); q = z if len(z) < len(q) and .9*area(q) < area(z) < 1.08*area(q) else q
        out.append(q)
    return np.concatenate(out)+c
def area(P): return float(np.linalg.norm(np.cross(P[:,1]-P[:,0], P[:,2]-P[:,0]), axis=1).sum()) if len(P) else 0.
import bmesh
def flat(P, angle):
    """merge neighbouring triangles that lie in one plane, and straight outlines, then cut into as few triangles as possible"""
    u, inv = np.unique(np.round(P.reshape(-1, 3)*500).astype(int), axis=0, return_inverse=True); b = bmesh.new(); vs = [b.verts.new(p) for p in u/500.]
    for f in inv.reshape(-1, 3):
        if len(set(f.tolist())) == 3:
            try: b.faces.new([vs[i] for i in f])
            except ValueError: pass                                            # the same triangle twice
    bmesh.ops.dissolve_limit(b, angle_limit=math.radians(angle), use_dissolve_boundaries=True, verts=b.verts[:], edges=b.edges[:]); bmesh.ops.triangulate(b, faces=b.faces[:]); q = np.array([[v.co[:] for v in f.verts] for f in b.faces]).reshape(-1, 3, 3); b.free(); return q
def shrink(V, F, err, border):
    k, F = np.unique(F, return_inverse=True); s = pyfqmr.Simplify(); s.setMesh(V[k], F.reshape(-1, 3)); s.simplify_mesh_lossless(epsilon=err*err, max_iterations=400, preserve_border=border, verbose=0) if hasattr(s, "simplify_mesh_lossless") else s.simplify_mesh(target_count=4, lossless=True, threshold_lossless=err*err, max_iterations=60, preserve_border=border, verbose=False); v, f, _ = s.getMesh(); return np.asarray(v)[np.asarray(f)]
R = {}; COL = {}; lost = []; tot = defaultdict(lambda: [0, 0])
for o in bpy.data.objects:
    if o.type != "MESH": continue
    key = max((k for k in KEEP if o.name.startswith(k)), key=len, default=None)
    if key is None: continue
    P, mi = corners(o); least, err = KEEP[key]
    for i in np.unique(mi):
        m = o.data.materials[i]
        if o.name.startswith("stadium_bowl") and m.name.startswith(("seat", "render_grey")): COL[m.name] = [float(v) for v in m.diffuse_color[:3]]+[0., .8]; continue   # single seats are too small to draw: the steps take the seats' colour
        old = P[mi == i]; q = lighten(old, least, err); lost.append((round((area(old)-area(q))/2), o.name, o.data.materials[i].name, round(area(old)/2), len(old), len(q))); tot[o.name][0] += int((mi == i).sum()); tot[o.name][1] += len(q); COL[m.name] = [float(v) for v in m.diffuse_color[:3]]+[float(m.metallic), float(m.roughness)]
        if len(q): R.setdefault("seat_red" if o.name.startswith("stadium_bowl") and m.name == "concrete_dark" and "seat_red" in bpy.data.materials else m.name, []).append(q)
print("simplified", round(time.time()-T0, 1), "s"); [print(f"{k:28s}{a:8d} -> {b}") for k, (a, b) in sorted(tot.items(), key=lambda q: -q[1][1])]; print("TOTAL", sum(a for a, _ in tot.values()), "->", sum(b for _, b in tot.values()))
np.savez(f"{WORK}/landmarks_raw.npz", **{k: np.concatenate(v).astype("f4") for k, v in R.items()}); json.dump(COL, open(f"{WORK}/landmark_colours.json", "w"))
print(sorted(((k, sum(map(len, v))) for k, v in R.items()), key=lambda q: -q[1])[:70])
print("MOST LOST"); [print("  ", *v) for v in sorted(lost, reverse=True)[:22]]
