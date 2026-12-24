"""Castle Street in 3D, step 3: everything along the street -> map/7_castle_street.glb.
Walls and roofs get sharp repeating textures with relief, small parts share one page of colours, windows are real glass."""
from core import *
import pickle, shapely, zlib
from PIL import Image
from scipy import ndimage as nd
OUT = f"{RBX}/map"; TX = f"{WORK}/tex3d"; os.makedirs(TX, exist_ok=True)
IDS = street3d_ids(); NEW = "0b37a0 ed2d13 477bc1 17e872 1ce145 85d12f f69b23 9e61a0 6b5d15 280fc3 3f62b3 518e53 e145fc".split(); OLD = "1e28aa d933a4 b3d605 d879d8 2a7632 ac57c8 9e9858 2c0eaf cffa9f 81711d".split(); G = {e: next(v[2] for k, v in IDS.items() if k.endswith(e)) for e in NEW+OLD}
CUT = [-400, -322.2, -260, -190, -140]             # the street in lengths of 60 to 80 m

# ---------------------------------------------------------------- textures: N pixels cover M metres and repeat
N, MET = 1024, 4.0
def noise(seed, *oct):
    r = np.random.default_rng(seed); a = np.zeros((N, N))
    for s, w in oct: q = nd.gaussian_filter(r.standard_normal((N, N)), s, mode="wrap"); a += w*q/q.std()
    return a
def normal(h, k):
    """relief (metres) -> normal map, up in the picture is +green"""
    px = MET/N; dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))/(2*px)*k; dy = (np.roll(h, 1, 0)-np.roll(h, -1, 0))/(2*px)*k; n = np.stack([-dx, -dy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return ((n*.5+.5)*255+.5).astype("u1")
def courses_(rows, cols, stag, joint, seed, jit=0.):
    """masonry pattern: joint mask 0..1 and a number per block"""
    y, x = np.mgrid[0:N, 0:N]/N*MET; ch = MET/rows; j = (y//ch).astype(int); r = np.random.default_rng(seed); off = (j % 2)*stag+(r.random(rows)*jit)[j]; cw = MET/cols; u = (x+off*cw) % MET; i = (u//cw).astype(int); d = np.minimum(np.minimum(y % ch, ch-y % ch), np.minimum(u % cw, cw-u % cw)); return np.clip(d/joint, 0, 1), r.random((rows, cols))[j, i], r.random((rows, cols))[j, i], y % ch, ch
def save_(name, rgb, h, k):
    Image.fromarray(np.clip(rgb, 0, 255).astype("u1")).save(f"{TX}/{name}.jpg", quality=88, subsampling=0); Image.fromarray(normal(h, k)).save(f"{TX}/{name}_n.jpg", quality=90, subsampling=0)
def ashlar(name, c, seed, grime=1.):
    m, a, b, _, _ = courses_(10, 5, .5, .012, seed, .15); f = noise(seed, (1, .5), (3, .5), (14, .6)); st = nd.gaussian_filter(np.random.default_rng(seed+1).standard_normal((N, N)), (60, 5), mode="wrap"); st /= st.std(); t = np.array(c)*(1+(a[..., None]-.5)*.13+f[..., None]*.022-np.clip(st, 0, 3)[..., None]*.018*grime); t *= 1+(b[..., None]-.5)*np.array([.0, .02, .07]); t *= (.66+.34*m)[..., None]; save_(name, t, m*.006+f*.0006+(a-.5)*.002, 1.)
def paint(name, c, seed):
    f = noise(seed, (1.2, .4), (5, .5), (40, .8)); st = nd.gaussian_filter(np.random.default_rng(seed+1).standard_normal((N, N)), (90, 4), mode="wrap"); st /= st.std(); t = np.array(c)*(1+f[..., None]*.010-np.clip(st-.4, 0, 3)[..., None]*np.array([.016, .020, .028])); save_(name, t, f*.0011, 1.)
def brick(name, c, seed, spread=.26):
    m, a, b, _, _ = courses_(54, 18, .5, .007, seed); f = noise(seed, (1, .7), (4, .4)); t = np.array(c)*(1+(a[..., None]-.55)*spread+f[..., None]*.035); t = np.where((b > .9)[..., None], t*np.array([.72, .70, .74]), t); mo = np.array([176, 166, 150])*(1+f[..., None]*.03); m2 = np.clip(m*1.6-.5, 0, 1); save_(name, mo*(1-m2[..., None])+t*m2[..., None], m2*.006+f*.0007, 1.)
def slate(name, c, seed):
    m, a, b, y, ch = courses_(18, 16, .5, .004, seed); f = noise(seed, (1, .5), (6, .6)); t = np.array(c)*(1+(a[..., None]-.5)*.30+f[..., None]*.04); t *= (.55+.45*np.clip(((ch-y) if True else y)/.022, 0, 1))[..., None]*(.7+.3*m)[..., None]; save_(name, t, (y/ch)*.010+m*.002+f*.0005, 1.)
def rubble(name, c, seed):
    """squared grey stone in uneven courses"""
    m, a, b, _, _ = courses_(16, 9, .37, .014, seed, .6); f = noise(seed, (1.2, .5), (4, .6), (12, .5)); t = np.array(c)*(1+(a[..., None]-.5)*.34+f[..., None]*.05)*(1+(b[..., None]-.5)*np.array([.05, .02, -.04])); t *= (.62+.38*m)[..., None]; save_(name, t, m*.010+f*.0022, 1.)
TEXT = {"bath": (ashlar, (214,190,144), 1), "oldstone": (ashlar, (186,166,130), 2, 2.), "portland": (ashlar, (208,204,192), 3), "sand": (ashlar, (192,172,136), 4), "terra": (ashlar, (166,98,74), 5), "angel": (paint, (234,223,192), 11), "paint": (paint, (220,207,174), 12), "white": (paint, (228,226,218), 13), "offwhite": (paint, (219,213,198), 14), "pink": (paint, (224,200,184), 15), "redbrick": (brick, (158,78,58), 21), "yelbrick": (brick, (196,170,124), 22), "slate": (slate, (92,97,108), 31), "greystone": (rubble, (166,164,159), 41)}
USE = {"bath": "bath", "cs_oldstone": "oldstone", "portland": "portland", "st_sand": "sand", "st_grit": "sand", "st_terra": "terra", "cs_angel": "angel", "cs_paint": "paint", "st_cream": "paint", "cs_cream": "offwhite", "cs_white": "white", "st_white": "white", "cs_offwhite": "offwhite", "st_grey": "offwhite", "cs_pink": "pink", "st_red": "redbrick", "st_red2": "redbrick", "bl_red1": "redbrick", "st_yel": "yelbrick", "st_buff": "yelbrick", "slate": "slate", "cs_grey": "greystone"}
SOLID = {"hi_a": ("Limestone", (196,170,130)), "hi_b": ("Limestone", (178,152,114)), "hi_c": ("Limestone", (208,188,152)), "hi_d": ("Limestone", (168,161,146)), "roof_flat": ("Concrete", (112,113,113)), "window": ("Glass", (44,54,64)), "window2": ("Glass", (70,82,92)), "window3": ("Glass", (142,140,130)), "st_clear": ("Glass", (196,212,212)), "st_lit": ("Neon", (226,206,172)), "st_lamp": ("Neon", (255,232,190)), "st_lit2": ("Neon", (206,214,220))}
DROP = ("st_pave", "paving", "granite_setts")

# ---------------------------------------------------------------- gather
PASS = shapely.Polygon([(-218.9, 455.0), (-212.0, 456.0), (-209.0, 440.0), (-219.5, 438.0)])
def tris():
    ks = list(G); T = shapely.STRtree([G[k] for k in ks])
    for f in ("cs_lm", "cs_new1", "cs_new2"):
        d = np.load(f"{WORK}/{f}.npz"); C = json.load(open(f"{WORK}/{f}.npz.json"))
        for q in d.files:
            s, o, m = q.split("|"); P = d[q].astype(float)
            if m in DROP and f != "cs_lm": continue
            if f == "cs_lm":                                                  # only the buildings that were right already
                if o.startswith("arcades"):                                    # the passage of Castle Arcade behind its way in
                    c = P.mean(1); A = P[shapely.contains_xy(PASS, c[:, 0], c[:, 1])]
                    if len(A): yield s, o, "arc_pave" if m == "paving" else m, (.40, .33, .26) if m == "paving" else C.get(m, (.5, .5, .5)), A
                if m in DROP: continue
                c = P.mean(1); pt = shapely.points(c[:, :2]); D = np.stack([shapely.distance(pt, G[k])-(.5*shapely.contains(G[k], pt)) for k in ks]); w = np.array([k in OLD for k in ks])[D.argmin(0)]; P = P[w]
            if len(P): yield s, o, m, C.get(m, (.5, .5, .5)), P
def uvbox(P):
    """texture position in metres/MET from where a face lies and which way it looks"""
    n = np.cross(P[:,1]-P[:,0], P[:,2]-P[:,0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); h = np.hypot(n[:,0], n[:,1]); flat = h < .30; a = np.round(np.arctan2(n[:,1], n[:,0])/math.radians(3))*math.radians(3); t = np.stack([-np.sin(a), np.cos(a), 0*a], 1); t[flat] = (1, 0, 0); b = np.cross(n, t); b[flat] = (0, 1, 0); b[b[:,2] < -1e-6] *= -1; up = h > .97; b[up] = (0, 0, 1); return np.stack([np.einsum("nij,nj->ni", P, t), np.einsum("nij,nj->ni", P, b)], -1)/MET
def main():
    import multiprocessing as mp
    S = {}; pal = []; K_ = {}
    for s, o, m, c, P in tris():
        if m in USE: g = "s_"+USE[m]
        elif m in SOLID: g = "s_"+{"window": "glass1", "window2": "glass2", "window3": "glass3", "st_clear": "shopglass", "st_lit": "lamp1", "st_lamp": "lamp3", "st_lit2": "lamp2", "roof_flat": "roof"}.get(m, m.replace("hi_", "panel_"))
        else:
            rgb = tuple(int(round(255*(v*12.92 if v <= .0031308 else 1.055*v**(1/2.4)-.055))) for v in c[:3]); g = "s_small"
            if rgb not in K_: K_[rgb] = len(K_)
            i = K_[rgb]; uv = np.array([(i % 16+.5)/16, 1-(i//16+.5)/16])
        if m in ("sh_cream", "sh_floor", "st_lit", "st_lit2", "lampshade", "lead") or m[:2] == "d_":   # thin sheets inside the shops: give them a back as well
            w = np.linalg.norm(np.cross(P[:,1]-P[:,0], P[:,2]-P[:,0]), axis=1) > (0 if m == "lampshade" else .5); P = np.concatenate([P, P[w][:, ::-1]])
        P, uv = clean(P, np.broadcast_to(uv, (len(P), 3, 2)) if g == "s_small" else uvbox(P) if m in USE else np.zeros((len(P), 3, 2)), 1e-5); S.setdefault(g, []).append((P, uv))
    pg = np.zeros((256, 256, 3), "u1"); [pg.__setitem__((slice(i//16*16, i//16*16+16), slice(i % 16*16, i % 16*16+16)), c) for c, i in K_.items()]; Image.fromarray(pg).save(f"{TX}/small.png"); print(len(K_), "small colours")
    need = [k for k in TEXT if "s_"+k in S]; pr = [mp.Process(target=TEXT[k][0], args=(k, *TEXT[k][1:])) for k in need if not os.path.exists(f"{TX}/{k}_n.jpg") or "tex" in sys.argv]
    for i in range(0, len(pr), 3): [p.start() for p in pr[i:i+3]]; [p.join() for p in pr[i:i+3]]
    import pack; g = GLB(); look = {}; rep = {}; hidden = 0
    for k in sorted(S):
        P = np.concatenate([a for a, _ in S[k]]); uv = np.concatenate([b for _, b in S[k]]); key = k[2:]; u = np.unique(np.round(P.reshape(len(P), 9)/.002).astype(int), axis=0, return_index=True)[1]; P, uv = P[u], uv[u]
        if key in TEXT: m = g.material(k, image=f"{TX}/{key}.jpg", normal=f"{TX}/{key}_n.jpg", rough=.62 if key == "slate" else .9)
        elif key == "small": m = g.material(k, image=f"{TX}/small.png", rough=.7)
        else: r = {"glass1": "window", "glass2": "window2", "glass3": "window3", "shopglass": "st_clear", "lamp1": "st_lit", "lamp3": "st_lamp", "lamp2": "st_lit2", "roof": "roof_flat"}.get(key, key.replace("panel_", "hi_")); look[k] = SOLID[r]; m = g.material(k, SOLID[r][1], double=key == "shopglass")
        part = np.searchsorted(CUT, P.mean(1)[:, 0]); n0 = len(g.mesh)
        for i in np.unique(part):
            w = np.where(part == i)[0]; w = w[np.argsort(P[w].mean(1)[:, 0], kind="stable")]
            for j, q in enumerate(np.array_split(w, math.ceil(len(w)/MAXTRI))): g.add(f"{k}__{i}{'abcdefgh'[j]}", P[q], uv[q], m, crease=38)
        rep[k] = (len(P), len(g.mesh)-n0)
    json.dump({k: [m, *c] for k, (m, c) in look.items()}, open(f"{WORK}/street3d_look.json", "w")); pack.marks(g); n = g.write(f"{OUT}/7_castle_street.glb"); print(f"7_castle_street.glb {n/1e6:.1f} MB", len(g.mesh)-3, "meshes", sum(a for a, _ in rep.values()), "triangles"); print(rep)
if __name__ == "__main__": main()
