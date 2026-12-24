"""Step 3: write the files for Studio: models (map/*.glb) and the set-up package's data (work/data/*.json).   pack.py [part ...]"""
from core import *
import pickle, shapely, hashlib
from PIL import Image
from collections import defaultdict
OUT = os.path.join(RBX, "map"); os.makedirs(OUT, exist_ok=True); os.makedirs(f"{WORK}/tex", exist_ok=True); os.makedirs(f"{WORK}/data", exist_ok=True)
# group -> (Roblox material, colour); names of meshes start with the group, so the set-up script can find its look
LOOK = {"asphalt": ("Asphalt", (74,74,77)), "asphalt2": ("Asphalt", (92,91,91)), "setts": ("Pavement", (158,151,142)), "pave": ("Pavement", (146,142,134)), "path": ("Asphalt", (118,114,107)), "cycle": ("Asphalt", (118,80,68)), "dirt": ("Ground", (132,118,96)), "grass": ("Grass", (92,116,62)), "garden": ("Grass", (100,116,72)), "hard": ("Concrete", (134,131,125)),
 "ballast": ("Pebble", (104,97,90)), "kerb": ("Concrete", (166,162,154)), "bank": ("Cobblestone", (110,104,95)), "water": ("Glass", (58,74,70)), "steel": ("Metal", (120,124,124)), "wall": ("Brick", (122,110,98)), "concrete": ("Concrete", (150,147,140)), "white": ("SmoothPlastic", (222,221,214)), "yellow": ("SmoothPlastic", (212,172,60)),
 "r_slate": ("RoofShingles", (92,96,105)), "r_tile": ("ClayRoofTiles", (134,88,70)), "r_brown": ("ClayRoofTiles", (108,92,84)), "r_felt": ("Concrete", (108,108,106)), "r_pale": ("Concrete", (146,143,137)), "r_metal": ("Metal", (156,160,162)), "r_copper": ("Metal", (118,160,142)), "p_white": ("SmoothPlastic", (222,220,213)), "p_grey": ("Metal", (128,138,144)), "p_dark": ("SmoothPlastic", (52,55,60)), "p_stone": ("Concrete", (184,177,162))}
MARKS = (("MARK_O", (0., 0.)), ("MARK_E", (700., 0.)), ("MARK_N", (0., 700.))); MARKZ = 60.
def cube(c, s): x, y, z = c; v = np.array([(a, b, d) for d in (-1, 1) for b in (-1, 1) for a in (-1, 1)])*s/2+(x, y, z); return v[np.array([(0,2,1),(1,2,3),(4,5,6),(5,7,6),(0,1,4),(1,5,4),(2,6,3),(3,6,7),(0,4,2),(2,4,6),(1,3,5),(3,7,5)])]
def marks(g):
    """three corner cubes; their names carry a short code of the contents, so that the set-up script can tell an old copy of a file from the new one"""
    m = g.material("mark", (255, 0, 255)); tag = hashlib.md5(bytes(g.bin)).hexdigest()[:6]
    for n, (x, y) in MARKS: P = cube((x, y, MARKZ), 1.); g.add(f"{n}_{tag}", P, np.zeros((12, 3, 2)), m)
REPORT = {}
def big(P): return float(np.ptp(P.reshape(-1, 3), axis=0).max()) > 2040*STUD
def put(g, group, P, uv, m, smooth=False, tile=TILE):
    P, uv = clean(P, uv); n = 0
    parts = split(P, uv, tile)
    if any(big(p) for _, p, _ in parts): parts = split(P, uv, 320)             # a mesh may be at most 2048 studs across
    for t, p, u in parts:
        if big(p): raise SystemExit(f"{group} {t} is too large")
        g.add(f"{group}__{t}", p, u, m, smooth); n += 1
    REPORT[group] = (len(P), n)
def finish(g, f): marks(g); n = g.write(f"{OUT}/{f}"); print(f, f"{n/1e6:.1f} MB", len(g.mesh)-3, "meshes", sum(a for a, _ in REPORT.values()), "triangles"); print("   ", dict(REPORT)); REPORT.clear()
def tex(name):
    f = f"{WORK}/tex/{name}.jpg"
    if name[:2] != "f_": a = np.load(f"{WORK}/walls/{name}.npy"); Image.fromarray(a[-1024:]).save(f, quality=90)
    return f
def ground():
    o = load("ground"); g = GLB()
    for k in sorted(o.v): P, uv = o.get(k); put(g, k, P, uv, g.material(k, LOOK[k][1]))
    finish(g, "1_ground.glb")
def buildings():
    o = load("shells"); a = GLB(); b = GLB()
    for k in sorted(o.v):
        P, uv = o.get(k)
        if k[0] == "f": put(b, k, P, uv, b.material(k, image=tex(k)), tile=533); continue
        put(a, k, P, uv, a.material(k, image=tex(k[2:])) if k[0] == "w" else a.material(k, LOOK[k][1], double=True), tile=533 if len(P) < 9000 else TILE)
    rb = {k: REPORT.pop(k) for k in list(REPORT) if k[0] == "f"}; finish(a, "2_buildings.glb"); REPORT.update(rb)
    if b.mesh: finish(b, "3_street_fronts.glb")
def landmarks():
    d = np.load(f"{WORK}/landmarks_raw.npz"); C = json.load(open(f"{WORK}/landmark_colours.json")); import materials, buildings as B
    s8 = lambda c: np.array([round(255*(v*12.92 if v <= .0031308 else 1.055*v**(1/2.4)-.055)) for v in c]); G = {}
    kind = {**{k: v[5] for k, v in B.M.items()}, **materials.KIND}; MAT = dict(brick="Brick", rubble="Cobblestone", ashlar="Limestone", slate="RoofShingles", render="Concrete", slabs="Pavement", asphalt="Asphalt", ground="Grass", glass="Glass", ribs="Metal", boards="WoodPlanks", leaf="LeafyGrass", water="Glass")
    word = (("turf", "Grass"), ("ivy", "LeafyGrass"), ("leaf", "LeafyGrass"), ("glass", "Glass"), ("window", "Glass"), ("void", "SmoothPlastic"), ("steel", "Metal"), ("galv", "Metal"), ("metal", "Metal"), ("lead", "Metal"), ("cable", "Metal"), ("lias", "Cobblestone"), ("rub", "Cobblestone"), ("keep", "Cobblestone"), ("dress", "Limestone"), ("ashlar", "Limestone"), ("lime", "Limestone"), ("stone", "Limestone"), ("portland", "Limestone"), ("granite", "Granite"), ("brick", "Brick"), ("tile", "ClayRoofTiles"), ("slate", "RoofShingles"), ("concrete", "Concrete"), ("paving", "Pavement"), ("wood", "WoodPlanks"), ("oak", "WoodPlanks"), ("clad", "Metal"), ("roof", "Metal"), ("bronze", "Metal"), ("copper", "Metal"))
    for k in sorted(d.files, key=lambda q: -len(d[q])):
        m = next((v for w, v in word if w in k), None) or MAT.get(kind.get(k), "SmoothPlastic"); c = s8(C[k][:3])
        m = m if len(d[k]) > 400 or m in ("Glass", "Metal") else "SmoothPlastic"; hit = min((g for g in G if g[0] == m), key=lambda g: np.abs(np.array(g[1])-c).sum(), default=None); lim = 26 if len(d[k]) > 2500 else 90 if len(d[k]) > 400 else 200
        if hit is not None and np.abs(np.array(hit[1])-c).sum() < lim: G[hit].append(d[k])
        else: G.setdefault((m, tuple(int(v) for v in c)), []).append(d[k])
    g = GLB()
    for i, ((m, c), v) in enumerate(sorted(G.items(), key=lambda q: -sum(map(len, q[1])))):
        n = f"l_{i:02d}"; LOOK[n] = (m, c); P = np.concatenate(v).astype(float); P = P[(P[...,0].mean(1) > AREA[0]-150)]; put(g, n, P, np.zeros((len(P), 3, 2)), g.material(n, c, double=True), tile=533)
    json.dump({k: v for k, v in LOOK.items() if k[:2] == "l_"}, open(f"{WORK}/landmark_look.json", "w")); finish(g, "4_landmarks.glb")
if __name__ == "__main__":
    for p in sys.argv[1:] or ("ground", "buildings", "landmarks"):
        if p != "look": globals()[p]()
    f = f"{WORK}/landmark_look.json"; LOOK.update({k: (m, tuple(c)) for k, (m, c) in json.load(open(f)).items()} if os.path.exists(f) else {}); f = f"{WORK}/street3d_look.json"; LOOK.update({k: (v[0], tuple(v[1:])) for k, v in json.load(open(f)).items()} if os.path.exists(f) else {}); json.dump({k: [m, *c] for k, (m, c) in LOOK.items()}, open(f"{WORK}/data/look.json", "w"))
