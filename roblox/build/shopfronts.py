"""Step 2a: sixteen shopfronts on one picture (four rows of four), from the Blender model's shopfront code."""
from photo import *
import importlib, common, bpy
bpy.ops.wm.read_factory_settings(use_empty=True); import streets as ST; ST.mats(); s = scene(8, 2, False); cam = camera(s); k = ST.K("shops"); w, h = 3.4, 3.8; f = ST.Fr(np.array([-w, 0.]), np.array([5*w, 0.]))
for r in range(4):
    for c in range(-1, 5): ST.shop(k, f, (c+1)*w, (c+2)*w, r*h, h, f"r{r}{c%4}", blind=(r+c) % 5 == 0)
    k.add([f(0, r*h-.02, .0), f(6*w, r*h-.02, .0), f(6*w, r*h-.02, -4), f(0, r*h-.02, -4)], [(0, 1, 2, 3)], "sh_floor"); k.add([f(0, r*h, -3.4), f(6*w, r*h, -3.4), f(6*w, r*h+h, -3.4), f(0, r*h+h, -3.4)], [(0, 1, 2, 3)], "st_cream" if r % 2 else "sh_grey")
col = bpy.data.collections.new("w"); s.collection.children.link(col); k.finish(col); os.makedirs(f"{WORK}/walls", exist_ok=True)
c, A = shoot(s, cam, (2*w, 0, 2*h), (1., 0.), 4*w, 4*h, 1024, 1024, 4., 5., f"{WORK}/walls/shop.exr"); np.save(f"{WORK}/walls/shop.npy", srgb8(c*np.minimum(1, A[..., None])+.03*(1-A[..., None]))); print("shops")
