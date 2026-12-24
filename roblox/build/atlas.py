"""Step 2f: tidy the photographed fronts and lay them out on 1024-pixel sheets."""
from core import *
import pickle
from PIL import Image
from scipy import ndimage as nd
SIZE = 1024; PAD = 2; want = pickle.load(open(f"{WORK}/want.pkl", "rb")); items = []; miss = plain_ = 0; SCALE = float(os.environ.get("FRONT_SCALE", .8))
def tidy(rgb, a):
    """see-through parts: shop interiors become dark glass, open sky above a lower front becomes a slate mansard"""
    solid = a > 110; H = len(a); top = np.where(solid.any(0), solid.argmax(0), H); out = rgb.astype(float); row = np.arange(H)[:, None]; sky = row < top[None]; hole = ~solid & ~sky; out[hole] = out[hole]*.25+np.array((38, 41, 45))*.75
    r = np.random.default_rng(len(a)); sl = np.array((84, 88, 96))*(1+.10*nd.gaussian_filter(r.normal(size=a.shape), (.5, 2))[..., None]*2-.10*(row % 6 == 0)[..., None]); out[sky] = np.clip(sl, 0, 255)[sky]; return np.clip(out, 0, 255).astype("u1")
for key, zb, f0, zt, road, id_ in want:
    f = f"{WORK}/fronts/{'_'.join(f'{v:.2f}' for v in key)}.npz"
    if not os.path.exists(f): miss += 1; continue
    try: d = np.load(f); im = tidy(d["rgb"], d["a"]); z = d["z"]
    except Exception as e: print("unreadable", f, e); miss += 1; continue
    if (d["a"] > 110).mean() < .25: continue                                   # nothing modelled there: the ordinary wall picture is better
    lum = im@np.array((.3, .59, .11)); inner = d["a"] > 110
    if (lum[inner] < 85).mean() < .03: plain_ += 1; continue                   # a wall without windows or shops
    k = min(1, SCALE*(1 if zt-zb < 24 else 1.15)); im = np.array(Image.fromarray(im).resize((max(16, round(im.shape[1]*k)), max(16, round(im.shape[0]*k))), Image.LANCZOS)) if k < 1 else im
    items.append((key, im, z))
items.sort(key=lambda q: -q[1].shape[0]); sheets = []                         # shelves of similar height
for key, im, z in items:
    h, w = im.shape[0]+2*PAD, im.shape[1]+2*PAD
    for s in sheets:
        for sh in s["shelf"]:
            if h <= sh[1] and sh[2]+w <= SIZE and h > .55*sh[1]: x, y = sh[2], sh[0]; sh[2] += w; break
        else:
            if s["y"]+h <= SIZE: x, y = 0, s["y"]; s["shelf"].append([y, h, w]); s["y"] += h; break
            continue
        break
    else: s = dict(y=h, shelf=[[0, h, w]], img=np.full((SIZE, SIZE, 3), 110, "u1"), n=len(sheets)); sheets.append(s); x = y = 0
    s["img"][y:y+h, x:x+w] = np.pad(im, ((PAD, PAD), (PAD, PAD), (0, 0)), "edge"); s.setdefault("at", {})[key] = (s["n"], (x+PAD)/SIZE, 1-(y+h-PAD)/SIZE, (x+w-PAD)/SIZE, 1-(y+PAD)/SIZE, float(z[0]), float(z[1]))
os.makedirs(f"{WORK}/tex", exist_ok=True); at = {}
for s in sheets: at.update(s["at"]); Image.fromarray(s["img"]).save(f"{WORK}/tex/f_{s['n']:02d}.jpg", quality=88)
pickle.dump(at, open(f"{WORK}/fronts.pkl", "wb")); print("fronts", len(at), "missing", miss, "plain", plain_, "sheets", len(sheets), "filled", [round(float(s["y"]/SIZE), 2) for s in sheets])
