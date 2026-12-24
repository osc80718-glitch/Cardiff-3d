"""Shared pieces for turning the Cardiff model into a light Roblox map.
Everything is worked out in local metres (x east, y north, z up, same origin as the Blender model) and only turned into
Roblox studs when files are written:  X = east/0.28,  Y = up/0.28,  Z = -north/0.28."""
import os, sys, json, struct, io, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); RBX = os.path.dirname(HERE); BL = os.path.join(os.path.dirname(RBX), "blender")
WORK = os.environ.get("RBX_WORK", os.path.join(HERE, "work")); os.makedirs(WORK, exist_ok=True)
for p in (BL, os.path.join(BL, "city"), os.path.join(BL, "landmarks")):
    if p not in sys.path: sys.path.insert(0, p)
AREA = (-800., -400., 800., 1200.)                  # the drivable square
STUD = .28; CELL = 16.; TILE = 400.; LIFT = .30      # roads lie LIFT above the bare ground, as in the Blender model
KERB = .08; MAXTRI = 18000

# ---------------------------------------------------------------- one simple ground that everything shares
import common
from scipy import ndimage as nd
def _tin():
    z, x0, y0, c = common._ground(); z = nd.gaussian_filter(z.astype(float), 1.1); gx = np.arange(math.ceil(x0/CELL)*CELL, x0+(z.shape[1]-2)*c, CELL); gy = np.arange(math.ceil(y0/CELL)*CELL, y0+(z.shape[0]-2)*c, CELL)
    X, Y = np.meshgrid((gx-x0)/c, (gy-y0)/c); return nd.map_coordinates(z, [Y, X], order=1), gx[0], gy[0]
GZ, GX0, GY0 = _tin(); true_ground = common.ground_z
def ground_z(x, y):
    """height on the simplified ground: every CELL square is two flat triangles meeting in a valley, so that two tilted slabs per square make an exact floor"""
    X = np.clip((np.asarray(x, float)-GX0)/CELL, 0, GZ.shape[1]-1.001); Y = np.clip((np.asarray(y, float)-GY0)/CELL, 0, GZ.shape[0]-1.001); i = X.astype(int); j = Y.astype(int); u = X-i; v = Y-j
    a, b, d, e = GZ[j,i], GZ[j,i+1], GZ[j+1,i], GZ[j+1,i+1]; r = np.minimum(np.where(u >= v, a+(b-a)*u+(e-b)*v, a+(e-d)*u+(d-a)*v), np.where(u+v <= 1, a+(b-a)*u+(d-a)*v, e+(d-e)*(1-u)+(b-e)*(1-v))); return float(r) if np.ndim(r) == 0 else r
common.ground_z = ground_z                           # before any other module of the model is imported

# ---------------------------------------------------------------- triangle store
class Out:
    """triangles by group: corner positions (n,3,3) in metres and optional texture coordinates (n,3,2)"""
    def __init__(s): s.v = {}; s.t = {}
    def tri(s, g, P, uv=None):
        P = np.asarray(P, float).reshape(-1, 3, 3)
        if len(P): s.v.setdefault(g, []).append(P); s.t.setdefault(g, []).append(np.zeros((len(P), 3, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 3, 2))
    def quad(s, g, a, b, c, d, uv=None):
        """corners counter-clockwise from outside; uv = (n,4,2)"""
        a, b, c, d = [np.asarray(q, float).reshape(-1, 3) for q in (a, b, c, d)]; P = np.stack([a, b, c, a, c, d], 1).reshape(-1, 3, 3)
        s.tri(g, P, None if uv is None else np.asarray(uv, float)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 2))
    def get(s, g): return np.concatenate(s.v[g]), np.concatenate(s.t[g])
    def count(s): return {g: sum(map(len, v)) for g, v in s.v.items()}
    def save(s, f): np.savez(os.path.join(WORK, f), **{"v|"+g: np.concatenate(v).astype("f4") for g, v in s.v.items()}, **{"t|"+g: np.concatenate(v).astype("f4") for g, v in s.t.items()})
def load(f):
    d = np.load(os.path.join(WORK, f+".npz")); o = Out()
    for k in d.files: q, g = k.split("|"); (o.v if q == "v" else o.t)[g] = [d[k].astype(float)]
    return o
def clean(P, uv, eps=2e-4):
    """drop slivers and broken triangles"""
    a = np.linalg.norm(np.cross(P[:,1]-P[:,0], P[:,2]-P[:,0]), axis=1); k = np.isfinite(P).all((1, 2)) & (a > eps); return P[k], uv[k]
def split(P, uv, tile=TILE):
    """[(tile name, P, uv)]: by map tile, and into pieces of at most MAXTRI triangles"""
    c = P.mean(1); nt = max(1, round((AREA[2]-AREA[0])/tile)); i, j = [np.clip(np.floor((c[:,q]-AREA[q])/(AREA[2]-AREA[0])*nt).astype(int), -1 if tile < 0 else 0, nt-1) for q in (0, 1)]; key = (i+50)*1000+(j+50); out = []
    for k in np.unique(key):
        w = np.where(key == k)[0]; n = int(math.ceil(len(w)/MAXTRI)); w = w[np.lexsort((c[w,1], c[w,0]))] if n > 1 else w
        for m, q in enumerate(np.array_split(w, n)): out.append((f"{k//1000-50}_{k%1000-50}"+("" if n == 1 else "abcdefghijkl"[m]), P[q], uv[q]))
    return out

# ---------------------------------------------------------------- glTF
def creased(V, N, deg):
    """corner normals averaged over the faces that meet there at less than deg"""
    q = np.unique(np.round(V*100).astype(int), axis=0, return_inverse=True)[1].ravel(); A = np.linalg.norm(np.cross(V[1::3]-V[0::3], V[2::3]-V[0::3]), axis=1).repeat(3); o = np.argsort(q, kind="stable"); c = np.bincount(q); st = np.concatenate([[0], np.cumsum(c)[:-1]]); M = N.copy(); t = math.cos(math.radians(deg))
    for k in np.unique(c):
        if k < 2 or k > 400: continue
        I = o[st[c == k][:, None]+np.arange(k)]; n = N[I]; w = (np.einsum("aij,akj->aik", n, n) > t)*A[I][:, None, :]; m = np.einsum("aik,akj->aij", w, n); L = np.linalg.norm(m, axis=-1, keepdims=True); M[I] = np.where(L > 1e-9, m/np.maximum(L, 1e-12), n)
    return M
def studs(v): v = np.asarray(v, float); return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)/STUD
class GLB:
    def __init__(s): s.bin = bytearray(); s.views = []; s.acc = []; s.mesh = []; s.node = []; s.mat = []; s.img = []; s.tex = []; s.mi = {}
    def _view(s, b, target=None):
        while len(s.bin) % 4: s.bin.append(0)
        s.views.append(dict(buffer=0, byteOffset=len(s.bin), byteLength=len(b), **({"target": target} if target else {}))); s.bin += b; return len(s.views)-1
    def _acc(s, a, typ, ct, target, mm=False):
        d = dict(bufferView=s._view(a.tobytes(), target), componentType=ct, count=len(a), type=typ)
        if mm: d.update(min=[float(q) for q in a.min(0)], max=[float(q) for q in a.max(0)])
        s.acc.append(d); return len(s.acc)-1
    def material(s, name, rgb=(200, 200, 200), image=None, alpha=False, double=False, normal=None, rough=.9):
        if name in s.mi: return s.mi[name]
        lin = [common.srgb(c) for c in rgb]; m = dict(name=name, pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1] if image else [*lin, 1], metallicFactor=0, roughnessFactor=rough))
        def tex(f):
            s.img.append(dict(bufferView=s._view(open(f, "rb").read()), mimeType="image/png" if f.endswith("png") else "image/jpeg", name=name+("_normal" if f == normal else ""))); s.tex.append(dict(source=len(s.img)-1, sampler=0)); return dict(index=len(s.tex)-1)
        if image: m["pbrMetallicRoughness"]["baseColorTexture"] = tex(image)
        if normal: m["normalTexture"] = tex(normal)
        if alpha: m["alphaMode"] = "MASK"; m["alphaCutoff"] = .4
        if double: m["doubleSided"] = True
        s.mat.append(m); s.mi[name] = len(s.mat)-1; return s.mi[name]
    def add(s, name, P, uv, m, smooth=False, at=None, crease=None):
        """P (n,3,3) metres -> one mesh node, stored round its own middle; crease = edges up to so many degrees are shaded round"""
        V = studs(P).reshape(-1, 3); c = (V.min(0)+V.max(0))/2 if at is None else studs(np.asarray(at)); V = V-c; T = uv.reshape(-1, 2).copy()
        T -= np.floor(uv.min(1)+1e-6).repeat(3, 0) if crease is None else np.floor(T.min(0)); T[:, 1] = 1-T[:, 1]; N = np.cross(V[1::3]-V[0::3], V[2::3]-V[0::3]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); N = N.repeat(3, 0)
        if smooth:
            q = np.unique(np.round(V*50).astype(int), axis=0, return_inverse=True)[1].ravel(); S = np.zeros((q.max()+1, 3)); np.add.at(S, q, N); M = S[q]; k = np.linalg.norm(M, axis=1, keepdims=True); N = np.where(k > .2, M/np.maximum(k, 1e-12), N)   # two-sided leaves cancel out: they keep their own direction
        if crease is not None: N = creased(V, N, crease)
        R = np.concatenate([V, N, T], 1).astype("f4"); _, first, inv = np.unique(np.round(R, 3), axis=0, return_index=True, return_inverse=True); R = R[first]; small = len(R) < 65535; inv = inv.ravel().astype("u2" if small else "u4"); at_ = dict(POSITION=s._acc(R[:, :3], "VEC3", 5126, 34962, True), NORMAL=s._acc(R[:, 3:6], "VEC3", 5126, 34962))
        if np.ptp(uv) > 0: at_["TEXCOORD_0"] = s._acc(R[:, 6:8], "VEC2", 5126, 34962)
        pr = dict(attributes=at_, indices=s._acc(inv, "SCALAR", 5123 if small else 5125, 34963), material=m)
        s.mesh.append(dict(name=name, primitives=[pr])); s.node.append(dict(name=name, mesh=len(s.mesh)-1, translation=[float(q) for q in c])); return len(P)
    def write(s, f):
        while len(s.bin) % 4: s.bin.append(0)
        j = dict(asset=dict(version="2.0", generator="cardiff-3d"), scene=0, scenes=[dict(nodes=list(range(len(s.node))))], nodes=s.node, meshes=s.mesh, materials=s.mat, accessors=s.acc, bufferViews=s.views, buffers=[dict(byteLength=len(s.bin))])
        if s.img: j.update(images=s.img, textures=s.tex, samplers=[dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)])
        t = json.dumps(j, separators=(",", ":")).encode(); t += b" "*(-len(t) % 4); n = 12+8+len(t)+8+len(s.bin)
        with open(f, "wb") as o: o.write(struct.pack("<III", 0x46546C67, 2, n)+struct.pack("<II", len(t), 0x4E4F534A)+t+struct.pack("<II", len(s.bin), 0x004E4942)+bytes(s.bin))
        return n
def street3d_ids():
    """the buildings that are modelled in full for Castle Street: id -> (-, -, outline)"""
    w = set(json.load(open(f"{HERE}/street3d.json"))); return {r["id"]: (None, None, common.geom_xy(r["geometry"])) for r in common.table("building") if r["id"] in w}
