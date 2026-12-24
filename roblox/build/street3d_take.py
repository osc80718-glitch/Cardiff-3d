"""Castle Street in 3D, step 1: take the fully modelled buildings along the street out of the detailed Blender scenes.   street3d_take.py out.npz SCENE.blend ..."""
from core import *
import bpy, pickle, shapely
ids = street3d_ids(); skip = ("ed2d13", "0b37a0"); G = {k: v[2] for k, v in ids.items() if not k.endswith(skip)}; names = list(G); Z = shapely.union_all([g.buffer(1.6) for g in G.values()]); x0, y0, x1, y1 = Z.bounds; R = {}; near = shapely.STRtree(list(G.values()))
for blend in sys.argv[2:]:
    bpy.ops.wm.open_mainfile(filepath=blend); src = os.path.basename(blend)[:-6]
    for o in bpy.data.objects:
        if o.type != "MESH" or not len(o.data.polygons): continue
        B = np.array([o.matrix_world @ __import__("mathutils").Vector(c) for c in o.bound_box]); lo, hi = B.min(0), B.max(0)
        if hi[0] < x0 or lo[0] > x1 or hi[1] < y0 or lo[1] > y1: continue
        m = o.data; m.calc_loop_triangles(); n = len(m.loop_triangles); t = np.empty(n*3, "i4"); m.loop_triangles.foreach_get("vertices", t); mi = np.empty(n, "i4"); m.loop_triangles.foreach_get("material_index", mi); v = np.empty(len(m.vertices)*3, "f4"); m.vertices.foreach_get("co", v); M = np.array(o.matrix_world); V = v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; T = V[t.reshape(-1, 3)]; c = T.mean(1); w = (c[:,0] > x0) & (c[:,0] < x1) & (c[:,1] > y0) & (c[:,1] < y1); w[w] = shapely.contains_xy(Z, c[w][:,0], c[w][:,1])
        if not w.any(): continue
        for k in np.unique(mi[w]): R.setdefault((src, o.name, m.materials[k].name if m.materials[k] else "none"), []).append(T[w & (mi == k)])
        for k in m.materials:
            if k: R.setdefault("colours", {})[k.name] = [float(q) for q in k.diffuse_color[:3]]
col = R.pop("colours"); np.savez(sys.argv[1], **{"|".join(k): np.concatenate(v).astype("f4") for k, v in R.items()}); json.dump(col, open(sys.argv[1]+".json", "w")); by = {}
for (s, o, m), v in R.items(): by.setdefault((s, o), []).append((sum(map(len, v)), m))
for k, v in sorted(by.items(), key=lambda q: -sum(a for a, _ in q[1])): print(k, sum(a for a, _ in v), sorted(v, reverse=True)[:7])
