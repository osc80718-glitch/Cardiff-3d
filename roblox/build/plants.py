"""Step 2d: where trees, bushes, hedges and lamps stand (the Blender model's own survey-based placing), and light models for them."""
from core import *
import time, bpy, trees
T0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); GOT = {}
def catch(name, proto, xyz, scale, rot, col): GOT.setdefault(name.replace("_far", "").replace("trees_", ""), []).append(np.column_stack([xyz, scale, np.asarray(rot)[:, 2]]))
trees.instancer = catch; trees.TREES = {k: (lambda far: None, *v[1:]) for k, v in trees.TREES.items()}
for f in ("lamp", "lantern", "person", "yacht", "cruiser", "dayboat"):
    if hasattr(trees, f): setattr(trees, f, lambda *a, **k: None)
c = bpy.data.collections.new("t"); trees.build(c, AREA); P = {k: np.concatenate(v) for k, v in GOT.items()}; np.savez(f"{WORK}/plants.npz", **P); print({k: len(v) for k, v in P.items()}, round(time.time()-T0), "s")
