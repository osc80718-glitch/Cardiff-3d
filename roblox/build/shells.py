"""Step 2: every ordinary building as a light shell. Sizes, heights, roofs and materials are chosen by the Blender model's own code;
only the last step differs: windows, doors and shopfronts are pictures on flat walls instead of modelled ones."""
from core import *
import time, pickle, shapely, buildings as B, common
T0 = time.time(); say = lambda *a: print(f"{time.time()-T0:6.1f}s", *a, flush=True); B.VERBOSE = False
O = Out(); N = B.NAMES; MI = B.MI
# wall material -> picture for old sash-windowed fronts, picture for newer fronts
WALL = {}
for names, a, b in (("bl_red1 bl_red2 bl_red3 bl_terra", "s_red", "m_red"), ("bl_brown1 bl_brown2", "s_brown", "m_red"), ("bl_buff1 bl_buff2 bl_buff3", "s_buff", "m_buff"), ("bl_stone bl_port", "s_stone", "m_buff"), ("bl_pen1 bl_pen2 bl_pen3 pennant", "s_pen", "s_pen"),
        ("bl_white1 bl_white2 bl_cream1 bl_cream2 bl_dash1 bl_dash2 bl_yellow bl_pink bl_green bl_blue bl_grey1 bl_grey2", "s_white", "m_white"), ("bl_conc1 bl_conc2", "m_conc", "m_conc"), ("bl_clad1 bl_clad2 bl_clad3 bl_clad4", "m_clad", "m_clad"), ("bl_shed1 bl_shed2 bl_shed3 bl_shed4 bl_shed5", "shed", "shed")):
    for n in names.split(): WALL[MI[n]] = (a, b)
PLAIN = {}
for names, g in (("bl_slate1 bl_slate2 bl_slate3 bl_slate4", "r_slate"), ("bl_tile1 bl_tile2 bl_tile5 bl_pot", "r_tile"), ("bl_tile3 bl_tile4", "r_brown"), ("bl_felt1 bl_felt2", "r_felt"), ("bl_felt3 bl_gravel lead", "r_pale"), ("bl_sroof1 bl_sroof2 bl_sroof3", "r_metal"), ("copper_green", "r_copper"),
        ("bl_frame bl_paint bl_garage", "p_white"), ("bl_frame_grey bl_glz1 bl_glz2 bl_glz3 bl_glz4", "p_grey"), ("bl_frame_dark bl_gutter bl_void bl_shopglass window glass_dark", "p_dark")):
    for n in names.split(): PLAIN[MI[n]] = g
FL = np.array([N[i] in ("bl_stone", "bl_port", "bl_conc1", "bl_conc2", "bl_clad1", "bl_clad2", "bl_clad3", "bl_clad4") for i in range(len(N))])
BAY = 2.8; E1 = .004                                # one bay of the pictures in metres; margin against bleeding between rows
def paint(fam, row, p, q, z0, z1, n, s=0):
    """wall quads p->q (outside on the right) showing n bays of one row (0,1 upper floors, 2 ground floor, 3 plain); rows may be 2 high"""
    if not len(p): return
    n = np.asarray(n, float); s = np.asarray(s, float)*np.ones(len(p)); r0 = np.asarray(row[0] if isinstance(row, tuple) else row, float)*np.ones(len(p)); r1 = np.asarray(row[1] if isinstance(row, tuple) else row, float)*np.ones(len(p))+1
    u0, u1, v0, v1 = s/4, (s+n)/4, r0/4+E1, r1/4-E1; uv = np.stack([np.stack([u0, v0], 1), np.stack([u1, v0], 1), np.stack([u1, v1], 1), np.stack([u0, v1], 1)], 1)
    for f in set(fam): k = np.array([g == f for g in fam]); O.quad("w_"+f, *[B.V3(a[k], z[k]) for a, z in ((p, z0), (q, z0), (q, z1), (p, z1))], uv[k])
def fams(m, old): return [WALL.get(int(a), ("s_brown", "m_conc"))[0 if o else 1] for a, o in zip(m, old)]
class Light(B.Emit):
    def _put(s, P, m):
        """any flat piece: roofs and trim as plain colours, wall materials as the plain row of their picture"""
        m = np.broadcast_to(np.asarray(m), (len(P),)); P = np.asarray(P, float); k = P.shape[1]
        nrm = np.cross(P[:,1]-P[:,0], P[:,2]-P[:,0]); L = np.linalg.norm(nrm, axis=1); up = np.abs(nrm[:,2])/np.maximum(L, 1e-9); f = [0, 1, 2, 0, 2, 3] if k == 4 else [0, 1, 2]
        for i in np.unique(m):
            w = m == i
            for v, g in ((up > .5, None), (up <= .5, 1)):
                q = w & v & (L > .02)
                if not q.any(): continue
                T = P[q][:, f].reshape(-1, 3, 3)
                if int(i) in PLAIN: O.tri(PLAIN[int(i)], T)
                elif g is None: O.tri("p_stone" if FL[i] else "r_felt", T)
                else:
                    Q = P[q]; h = np.stack([-nrm[q][:,1], nrm[q][:,0]], 1); h /= np.maximum(np.linalg.norm(h, axis=1, keepdims=True), 1e-9); u = (Q[...,:2]*h[:,None]).sum(-1)/(4*BAY); z = Q[...,2]; z0 = z.min(1, keepdims=True); H = np.maximum(np.ptp(z, axis=1, keepdims=True), 3.2); v_ = .75+E1+(z-z0)/H*(.25-2*E1); O.tri("w_"+WALL[int(i)][0], T, np.stack([u, v_], -1)[:, f].reshape(-1, 3, 2))
    def quad(s, a, b, c, d, m, t):
        if len(a): s._put(np.stack([a, b, c, d], 1), m)
    def tri(s, a, b, c, m, t):
        if len(a): s._put(np.stack([a, b, c], 1), m)
    def wall(s, p, q, z0, z1, m, t):
        n = len(p); z0 = np.asarray(z0, float)*np.ones(n); z1 = np.asarray(z1, float)*np.ones(n); m = np.broadcast_to(np.asarray(m), (n,)); L = np.linalg.norm(q-p, axis=1); w = (z1-z0 > .03) & (L > .03); iw = np.array([int(a) in WALL for a in m], bool) if n else w
        k = w & ~iw; s.quad(*[B.V3(a[k], z[k]) for a, z in ((p, z0), (q, z0), (q, z1), (p, z1))], m[k], 0); k = np.where(w & iw)[0]
        if len(k): c = np.maximum(1, np.ceil((z1-z0)[k]/6)).astype(int); r = np.repeat(k, c); j = np.arange(len(r))-np.repeat(B._starts(c), c); h = ((z1-z0)[k]/c).repeat(c); paint(fams(m[r], np.ones(len(r), bool)), 3, p[r], q[r], z0[r]+j*h, z0[r]+(j+1)*h, L[r]/BAY)
    def box(s, c, ex, ey, lx, ly, z0, z1, m, t, top=None, bottom=False):
        n = len(c); lx = np.asarray(lx, float)*np.ones(n); ly = np.asarray(ly, float)*np.ones(n); z0 = np.asarray(z0, float)*np.ones(n); z1 = np.asarray(z1, float)*np.ones(n); m = np.broadcast_to(np.asarray(m), (n,)); top = m if top is None else np.broadcast_to(np.asarray(top), (n,)); k = (np.minimum(lx, ly) > .3) & (z1-z0 > .25)
        super().box(c[k], ex[k], ey[k], lx[k], ly[k], z0[k], z1[k], m[k], 0, top[k])
    def bar(s, *a, **k): pass
    def cells(s, *a, **k): pass
    def stuck(s, o, d, a0, a1, b0, b1, mg, mf, t, frame=.07):
        """a window or door as one picture just off the wall"""
        n = len(o)
        if not n or mf is None: return
        K = np.ones(n); a0, a1, b0, b1 = [np.asarray(v, float)*K for v in (a0, a1, b0, b1)]; mg = np.broadcast_to(np.asarray(mg), (n,)); nn = np.stack([d[:,1], -d[:,0]], 1); k = (a1-a0 > .5) & (b1-b0 > .5); glass = np.isin(mg, [MI["window"], MI["bl_shopglass"], MI["bl_glz1"], MI["bl_glz2"], MI["bl_glz3"]]); c = np.where(mg == MI["glass_dark"], 3, np.where(glass, np.where((a1-a0) > 1.4, 1, 0), 2))
        P = lambda u, z: B.V3(o+d*u[:,None]+nn*.05, z); uv = np.stack([np.stack([(c+a)/4+(.004 if a == 0 else -.004), K*b], 1) for a, b in ((0,0),(1,0),(1,1),(0,1))], 1); O.quad("w_window", *[v[k] for v in (P(a0-.08, b0-.08), P(a1+.08, b0-.08), P(a1+.08, b1+.08), P(a0-.08, b1+.08))], uv[k])
def floors(fam, p, q, z, fh, n, L, bays, start, seed):
    """n upper floors from height z, two to a quad where possible"""
    pairs = n//2; k = np.arange(len(p)); r = np.repeat(k, pairs); j = np.arange(len(r))-np.repeat(B._starts(pairs), pairs); f = np.array(fam, object); paint(list(f[r]), (0, 1), p[r], q[r], z[r]+2*j*fh[r], z[r]+2*(j+1)*fh[r], bays[r], start[r]); w = n % 2 == 1; paint(list(f[w]), seed[w] % 2, p[w], q[w], z[w]+2*pairs[w]*fh[w], z[w]+n[w]*fh[w], bays[w], start[w])
def under(p, q, f0, zb, mats, old):
    """a strip of plain wall where the street falls away below the ground floor"""
    lo = np.minimum(ground_z(p[:,0], p[:,1]), ground_z(q[:,0], q[:,1]))+LIFT; k = lo < f0-.03; L = np.linalg.norm(q-p, axis=1); paint(fams(mats[k], old[k]), 3, p[k], q[k], np.maximum(lo[k]-.4, zb[k]), f0[k], L[k]/BAY)
SHOPS = lambda k: ["shop"]*int(k)
def facades(E, F):
    global CUR; cur = np.array(CUR[:len(F)]); CUR = []; b = BAKED(F, cur) if BAKED else np.zeros(len(F), bool); F = F[~b]
    p, q = F[:,0:2], F[:,2:4]; zb, f0, zt, gf, fh = F[:,4:9].T; nf = F[:,9].astype(int); S = F[:,10].astype(int); wall = F[:,11].astype(int); trim = F[:,14].astype(int); shop = F[:,17].astype(int); sp = F[:,18]; seed = F[:,24].astype(int); old = F[:,25] > 0; L = np.linalg.norm(q-p, axis=1); Y = B.STY; f0 = np.maximum(f0, zb)
    under(p, q, f0, zb, wall, old); body = f0+gf+(nf-1)*fh; plain = np.isin(S, [Y["blank"], Y["church"]]); E.wall(p[plain], q[plain], f0[plain], zt[plain], wall[plain], 0)
    k = np.where((S == Y["church"]) & (L > 4))[0]
    if len(k): n = np.maximum(1, np.floor(L[k]/3.6)).astype(int); r = np.repeat(k, n); c = np.arange(len(r))-np.repeat(B._starts(n), n); d = (q-p)/L[:,None]; m = (c+.5)*L[r]/n.repeat(n); zh = (zt-f0)[r]; E.stuck(p[r], d[r], m-.5, m+.5, f0[r]+zh*.28, f0[r]+zh*.85, MI["glass_dark"], 1, 0)
    fam = np.array(fams(wall, old), object); br = np.isin(fam, ["m_red", "s_red", "s_brown", "m_buff", "s_buff"]); fam[S == Y["ribbon"]] = np.where(br, "ribbon2", "ribbon")[S == Y["ribbon"]]; fam[S == Y["curtain"]] = "curtain"; fam[S == Y["deck"]] = "deck"; fam[S == Y["shed"]] = "shed"
    w = ~plain; bays = np.where(np.isin(S, [Y["ribbon"], Y["curtain"]]), np.round(L/3.2), np.where(S == Y["deck"], np.round(L/3.75), np.where(S == Y["shed"], np.round(L/5), np.floor((L-.3)/sp)))); bays = np.maximum(bays, 0); no = w & (bays < 1); E.wall(p[no], q[no], f0[no], zt[no], wall[no], 0); w &= bays >= 1; start = seed % 4
    # ground floor
    s = w & (shop > 0) & (L > 2.6) & (S != Y["shed"]); paint(SHOPS(s.sum()), (seed//7)[s] % 4, p[s], q[s], f0[s], np.where(nf[s] > 1, (f0+gf)[s], zt[s]), np.maximum(1, np.round(L[s]/3.4)), start[s])
    top1 = np.where(nf > 1, f0+gf, zt); s = w & ~((shop > 0) & (L > 2.6) & (S != Y["shed"])); paint(list(fam[s]), 2, p[s], q[s], f0[s], top1[s], bays[s], (start//2*2)[s])
    # upper floors; a parapet of any height is a plain strip
    hi = zt-body > .55; s = w & (nf > 1) & (S != Y["clad"]); fh2 = np.where(hi, fh, (zt-f0-gf)/np.maximum(nf-1, 1)); floors(list(fam[s]), p[s], q[s], (f0+gf)[s], fh2[s], nf[s]-1, L[s], bays[s], start[s], seed[s]); s = w & (nf > 1) & hi & (S != Y["clad"]); paint(list(fam[s]), 3, p[s], q[s], body[s], zt[s], L[s]/BAY)
    s = w & (nf > 1) & (S == Y["clad"]); E.wall(p[s], q[s], (f0+gf)[s], zt[s], wall[s], 0)
def fronts(E, F):
    p, q, zb, f0, gf, fh, st, ze, wall, shop, h = [F[k] for k in ("o", "q", "zb", "f0", "gf", "fh", "st", "ze", "wall", "shop", "h")]; old = F["vic"] | F["ci"]; L = np.linalg.norm(q-p, axis=1); under(p, q, f0, zb-1, wall, old); seed = (h % 997).astype(int); fam = fams(wall, old); n = np.maximum(1, np.round(L/2.55)); st = np.asarray(st).astype(int)
    paint(SHOPS(shop.sum()), seed[shop] % 4, p[shop], q[shop], f0[shop], (f0+gf)[shop], np.maximum(1, np.round(L[shop]/3.4)), seed[shop] % 4); s = ~shop; f_ = np.array(fam, object); flip = np.where(F["left"], 0, np.where(n % 2 == 0, 1, 0)); paint(list(f_[s]), 2, p[s], q[s], f0[s], np.where(st > 1, f0+gf, ze)[s], n[s], (seed % 2*2+flip)[s])
    k = st > 1; floors(list(f_[k]), p[k], q[k], (f0+gf)[k], ((ze-f0-gf)/np.maximum(st-1, 1))[k], st[k]-1, L[k], n[k], (seed % 4)[k], seed[k])
CUR = []; cur_i = None; BAKED = None
class F_(list):
    def append(s, x): CUR.append(cur_i); super().append(x)
class Rec(B.Rec):
    def __init__(s): super().__init__(); s.f = F_()
one = B.one_block
def one_block(D, R, i, *a):
    global cur_i; cur_i = D.id[i]; one(D, R, i, *a)
import roofs, pyfqmr
def light_roof(f):
    """surveyed roof planes with far fewer triangles: small steps along ridges and valleys are straightened"""
    def mesh(pl, over=.3):
        m = f(pl, over)
        if m is None: return None
        Q, sq, T, ts, peak = m; P = np.concatenate([Q[:, [0,1,2]], Q[:, [0,2,3]], T]) if len(Q) else T; c = P.reshape(-1, 3).mean(0); u, inv = np.unique(np.round((P.reshape(-1, 3)-c)*200).astype(int), axis=0, return_inverse=True); F_t = inv.reshape(-1, 3); F_t = F_t[(F_t[:,0] != F_t[:,1]) & (F_t[:,1] != F_t[:,2]) & (F_t[:,0] != F_t[:,2])]
        if len(F_t) > 24:
            s = pyfqmr.Simplify(); s.setMesh(u/200., F_t); s.simplify_mesh(target_count=max(16, int(len(F_t)*.05)), aggressiveness=4, preserve_border=False, max_iterations=60, verbose=False); v, f_, _ = s.getMesh(); P = np.asarray(v)[np.asarray(f_)]+c
        else: P = (u/200.)[F_t]+c
        n = np.cross(P[:,1]-P[:,0], P[:,2]-P[:,0]); k = np.linalg.norm(n, axis=1) > 1e-3; P, n = P[k], n[k]; P[n[:,2] < 0] = P[n[:,2] < 0][:, ::-1]; return np.zeros((0, 4, 3)), np.zeros(0), P, np.hypot(n[:,0], n[:,1])/np.maximum(np.abs(n[:,2]), 1e-6), peak
    return mesh
PC = next(c for c in vars(roofs).values() if isinstance(c, type) and hasattr(c, "mesh")); PC.mesh = light_roof(PC.mesh)
B.Rec, B.one_block, B.facades, B.fronts, B.Emit = Rec, one_block, facades, fronts, Light

if __name__ == "__main__":
    # the shopping streets and the big shops get shells too; their fronts are pictures of the detailed Blender models
    J = lambda n: json.load(open(f"{BL}/landmarks/{n}.json")); J_ST = set(J("station")["exclude_ids"]); res = common.reserved; allround = set(J("cathays")["exclude_ids"])
    for r in common.table("building"):                                        # offices round Central Square and south of the station
        if r["id"] in J_ST:
            g = common.geom_xy(r["geometry"]); c = g.representative_point()
            if g.area > 300 and (r["height"] or 0) > 9 and ((-252 < c.x < 32 and -100 < c.y < 102 and not (-154 < c.x < -61 and -82 < c.y < 17)) or (-217 < c.x < -106 and -239 < c.y < -196)): allround.add(r["id"]); print("office", r["id"][:8], round(g.area), r["height"], common.pname(r), round(c.x), round(c.y))
    baked = set(J("streets")["exclude_ids"]) | set(J("centre")["exclude_ids"]) | allround; KEEP3D = set(json.load(open(f"{HERE}/keep3d.json"))) if os.path.exists(f"{HERE}/keep3d.json") else set(); S3D = set(json.load(open(f"{HERE}/street3d.json"))); KEEP3D |= S3D; baked -= KEEP3D;   # street3d: modelled in full, see street3d*.py
    BIG = allround; own = {r["id"]: common.geom_xy(r["geometry"]) for r in common.table("building") if r["id"] in allround}
    B.reserved = lambda: (lambda r: ([i for i in r[0] if i not in baked]+sorted(S3D), r[1]))(res()); cl = B.classify
    def classify(D): cl(D); D.cat[np.isin(D.id.astype(str), list(baked)) & (D.A > 20)] = 3
    B.classify = classify; atlas = f"{WORK}/fronts.pkl"; want = []; pic = pickle.load(open(atlas, "rb")) if os.path.exists(atlas) else None
    def BAKED(F, cur):
        """fronts of the detailed buildings: first run lists the walls to photograph, later runs put the pictures on"""
        hit = np.zeros(len(F), bool); L = np.hypot(F[:,2]-F[:,0], F[:,3]-F[:,1])
        for i in np.where(np.isin(cur.astype(str), list(baked)) & (L > 2.2) & (F[:,6]-F[:,5] > 2.5) & ((F[:,26] > 0) | np.isin(cur.astype(str), list(BIG))))[0]:
            if str(cur[i]) in own:                                             # walls round closed courtyards stay plain
                d = (F[i,2:4]-F[i,:2])/L[i]; m = (F[i,2:4]+F[i,:2])/2; look = shapely.linestrings([m+np.array([d[1], -d[0]])*.6, m+np.array([d[1], -d[0]])*45])
                if look.intersects(own[str(cur[i])]): continue
            key = tuple(np.round(F[i,:4], 2)); want.append((key, float(F[i,4]), float(F[i,5]), float(F[i,6]), int(F[i,26]), str(cur[i])))
            if pic and key in pic: a, u0, v0, u1, v1, z0, z1 = pic[key]; p, q = F[i:i+1,:2], F[i:i+1,2:4]; O.quad(f"f_{a:02d}", B.V3(p, z0), B.V3(q, z0), B.V3(q, z1), B.V3(p, z1), [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]]); hit[i] = True
        return hit
    simp = shapely.simplify; shapely.simplify = lambda g, tol, **k: simp(g, .5 if tol == .12 else tol, **k); D = B.load(AREA); shapely.simplify = simp; say("loaded", D.n); B.roads(D); B.party(D); B.classify(D); say("classes", np.bincount(D.cat)); E = Light(); STAT = {}; B.houses(D, E); a = sum(O.count().values()); say("houses", a); B.small(D, E); b = sum(O.count().values()); say("small", b-a); B.blocks(D, E); say("blocks", sum(O.count().values())-b)
    pickle.dump(want, open(f"{WORK}/want.pkl", "wb")); O.save("shells"); c = O.count(); say("total", sum(c.values()), sorted(c.items(), key=lambda k: -k[1])); L = np.array([np.hypot(k[2]-k[0], k[3]-k[1]) for k, *_ in want]); say("detailed walls", len(want), round(L.sum()), "m; area", round(sum(l*(w[3]-w[2]) for l, w in zip(L, want))))
    # outlines for invisible walls
    pickle.dump([(str(D.id[i]), D.poly[i], float(D.g0[i]) if hasattr(D, "g0") else 0, int(D.cat[i])) for i in range(D.n) if D.emit[i]], open(f"{WORK}/feet.pkl", "wb"))
