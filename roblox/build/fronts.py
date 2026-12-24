"""Step 2b: photograph the street fronts listed by shells.py.  fronts.py SCENE.blend [first last]"""
from photo import *
import pickle
want = pickle.load(open(f"{WORK}/want.pkl", "rb")); a, b = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (0, len(want)); os.makedirs(f"{WORK}/fronts", exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); s = scene(8, 3); cam = camera(s); t = time.time(); n = 0
for i in range(a, min(b, len(want))):
    key, zb, f0, zt, road, id_ = want[i]; f = f"{WORK}/fronts/{'_'.join(f'{v:.2f}' for v in key)}.npz"
    if os.path.exists(f): continue
    p, q = np.array(key[:2]), np.array(key[2:]); L = np.hypot(*(q-p)); z0 = max(zb, min(ground_z(*p), ground_z(*q))+LIFT-.15); h = zt-z0; d = 22 if h < 24 else 14; px, py = [int(np.clip(round(v*d), 24, 1000)) for v in (L, h)]
    c, A = shoot(s, cam, (*((p+q)/2), (z0+zt)/2), (q-p)/L, L, h, px, py, 3.5, 5., f"{WORK}/fronts/t{a}.exr"); np.savez_compressed(f, rgb=srgb8(c), a=(A*255).astype("u1"), z=(z0, zt), id=id_); n += 1
    if n in (1, 2, 5, 20) or n % 50 == 0: print(i, px, py, f"{time.time()-t:.0f}s", flush=True)
print("done", n, f"{time.time()-t:.0f}s")
