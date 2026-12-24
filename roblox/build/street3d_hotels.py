"""Castle Street in 3D, step 2b: the Angel Hotel (from photographs on Wikimedia Commons / geograph, looked at only) and the hotel tower by Cardiff Bridge."""
from street3d_fronts import *
M = "cs_angel"
def ring_roof(k, P, steps, dz, m):
    """roof rising inwards from the outline: steps [(distance in, height)..]; dz(x,y) lowers part of it"""
    R = [P.buffer(-d, join_style=2) if d else P for d, _ in steps]
    for i in range(len(R)):
        A, z0 = R[i], steps[i][1]; B_ = R[i+1] if i+1 < len(R) else None; Q = A.difference(B_) if B_ is not None else A
        for half in (0, 1):
            C = Q.intersection(dz[1] if half else P.buffer(50).difference(dz[1])); off_ = dz[0] if half else 0
            for p in polys(C):
                if p.area < .02: continue
                v, t = earcut(p); pt = shapely.points(v)
                if B_ is not None and not B_.is_empty: a = shapely.distance(pt, A.boundary); b = shapely.distance(pt, B_.boundary); z = z0+(steps[i+1][1]-z0)*a/np.maximum(a+b, 1e-9)
                else: z = np.full(len(v), z0)
                k.add(np.column_stack([v, z+off_]), t, m)
def angel():
    k = K("angel"); P = plot("17e872"); W = Fr((-358.0,423.0), (-321.5,393.9)); N2 = Fr((-283.2,442.9), (-321.1,437.8)); N1 = Fr((-322.6,438.8), (-354.1,436.0)); A = Fr((-354.1,436.0), (-358.0,432.9)); B = Fr((-358.0,432.9), (-359.6,427.3)); C = Fr((-359.6,427.3), (-358.0,423.0)); z0 = float(ground_z(-352, 434))+.42
    H = dict(g=4.5, a=4.25, b=3.6, c=.75); LO = -1.15; pl = "cs_plinth"
    def win(f, O, a, z, w, h, rich=1, apron=False, nx=2):
        o = (a, z, w, h, "seg"); O.append(o); glaze(k, f, o, .24, nx, 2, "window", "white_wood", M, .045)
        if rich: surround(k, f, o, .15, .08, M, key=rich > 1); rbox(k, f, a-w/2-.3, a+w/2+.3, z+h+.2, z+h+.3, 0, .16, M)
        rbox(k, f, a-w/2-.15, a+w/2+.15, z-.14, z, 0, .14, M)
        if apron: rel(k, f, Polygon([(a-w/2-.1, z-.14), (a-w/2-.1, z-.42)]+[(a-w/2-.1+(w+.2)*(i+.5)/5, z-.42-(.16 if i % 2 == 0 else 0)) for i in range(5)]+[(a+w/2+.1, z-.42), (a+w/2+.1, z-.14)]), 0, .07, M)
    def strips(f, X, z1, z2):
        for x in X:
            lo, hi = max(x-.32, 0), min(x+.32, f.L); n = int((z2-z1)/.42); h = (z2-z1)/n
            for i in range(n): rbox(k, f, lo, hi, z1+i*h+.02, z1+(i+1)*h-.02, 0, .1, M)
    def bands(f, zz, E, plz):
        for z in zz: strg(k, f, z-.14, .3, .17, M)
        rbox(k, f, 0, f.L, plz-3.2, plz, 0, .1, pl); strg(k, f, plz-.02, .14, .15, M); cornice(k, f, E, .7, .62, M)
    def basket(f, a, z): q = f(a, 0, .42); ell(k, (q[0], q[1], z), (.3, .3, .24), "bush", 8, 5); [ell(k, (q[0]+.2*math.cos(t), q[1]+.2*math.sin(t), z+.1), (.1, .1, .09), ("d_1", "d_7", "d_5")[i % 3], 6, 4) for i, t in enumerate(np.linspace(0, 5.2, 5))]; tube(k, [f(a, z+.75, 0), f(a, z+.75, .42), f(a, z+.15, .42)], .018, "cs_iron", 4)
    def attic(f, a, w, z, n, kind, seed):
        """stone dormer standing on the cornice"""
        g = Fr(f(0,0,-.35)[:2], f(f.L,0,-.35)[:2]); h = 2.25 if n > 1 else 1.95; O = [(a+(i-(n-1)/2)*1.45, z+.45, .85, h-.75, None) for i in range(n)]; wall(k, g, z-.2, z+h, O, M, a-w/2, a+w/2); [glaze(k, g, o, .16, 2, 2, "window", "white_wood", M, .045) for o in O]
        for x in [a-w/2+.16, a+w/2-.16]+([a] if n > 1 else []): rbox(k, g, x-.15, x+.15, z, z+h, 0, .1, M)
        rbox(k, g, a-w/2-.12, a+w/2+.12, z+h, z+h+.2, -.2, .26, M); [k.add([g(x, z-.2, 0), g(x, z+h, 0), g(x, z+h, -2.4), g(x, z-.2, -2.4)], [(0,1,2,3), (3,2,1,0)], "slate") for x in (a-w/2, a+w/2)]; t = z+h+.2
        if kind == "seg": pts = [(a+(w/2+.05)*math.cos(q), t+w*.3*math.sin(q)) for q in np.linspace(0, pi, 13)]
        elif kind == "twin": pts = [(a+w/2+.05, t), (a+w/4, t+.62), (a, t+.12), (a-w/4, t+.62), (a-w/2-.05, t)]
        else: pts = [(a+w/2+.05, t), (a, t+w*.42), (a-w/2-.05, t)]
        G = Polygon(pts); rel(k, g, G, -.2, .02, M, back=True); rel(k, g, G.difference(G.buffer(-.16, join_style=2)), 0, .2, M); rt = max(p[1] for p in pts); k.add([g(a-w/2, t, -.2), g(a+w/2, t, -.2), g(a+w/2, t+.25, -2.6), g(a-w/2, t+.25, -2.6)], [(0,1,2,3)], "lead")
        if n > 1: q = g(a, 0, -.05); k.stamp(T_ball(M), q[0], q[1], rt-.02, 0, .8)
    def side(f, units, low, seed):
        dz = LO if low else 0; g, a_, b_ = H["g"], H["a"]+dz*.45, H["b"]+dz*.55; Z = [z0, z0+g, z0+g+a_, z0+g+a_+b_]; E = Z[3]; O = []; tot = sum(3.9 if u == "P" else 2.75 for u in units); sc = f.L/tot; x = 0; X = {0, f.L}
        for i, u in enumerate(units):
            w = (3.9 if u == "P" else 2.75)*sc; a = x+w/2
            for t in ((-.8, .8) if u == "P" else (0,)):
                win(f, O, a+t, Z[0]+1.25, .98, 2.2, 0); win(f, O, a+t, Z[1]+.75, .95, a_-1.5, 1 if u == "S" else 2); win(f, O, a+t, Z[2]+.7, .92, b_-1.45, 0, True)
                o = (a+t, z0-.42, .8, .8, "seg"); O.append(o) if False else None; rbox(k, f, a+t-.42, a+t+.42, z0-.25, z0+.4, .1, .13, "window")
            if u == "P": X |= {x, x+w}; attic(f, a, 3.3, E+H["c"], 2, ("twin", "seg")[(i//4+seed) % 2], i); basket(f, a, Z[0]+3.1)
            else: attic(f, a, 1.5, E+H["c"], 1, ("tri", "seg")[i % 2], i)
            if u == "P" or i % 4 == 2: q = f(x+.02, 0, -2.6); chimney(k, q[0], q[1], E+3.9, f.r+pi/2, 5, "st_red", 1.7)
            x += w
        wall(k, f, z0-3, E, O, M); strips(f, sorted(X), z0+.75, E-.5); bands(f, Z[1:3], E, z0+.75)
        for j in range(5): 
            y = z0+1.3+j*.62; xs = sorted([(o[0]-.62, o[0]+.62) for o in O if o[1] < z0+2])+[(f.L, f.L)]; p = 0
            for u, v in xs: rbox(k, f, p, u, y, y+.05, 0, .045, M) if u-p > .3 else None; p = v
        for y in sorted(X)[1:-1:2]: q = f(y+.42, 0, .12); k.frustum(q[0], q[1], z0-.5, E-.2, .055, .055, "black_metal", 6)
        return E
    side(W, "PSSSPSSSPSSSP", False, 0); side(N1, "PSSSPSSSP"[:9], False, 1); side(N2, "PSSSPSSSPSS", True, 0)
    # the rounded-off corner: two angled faces and the entrance between them
    Z1, Z2, E = z0+H["g"], z0+H["g"]+H["a"], z0+H["g"]+H["a"]+H["b"]; T = E+H["c"]
    for f in (A, C):
        O = []; a = f.L/2
        for t in (-.95, .95): win(f, O, a+t, z0+1.25, 1.0, 2.2, 0); win(f, O, a+t, Z2+.7, .98, 2.0, 1, True)
        o = (a, Z1+.7, 2.5, 2.75, None); O.append(o); glaze(k, f, o, .24, 3, 2, "window", "white_wood", M, .16); surround(k, f, o, .2, .1, M, key=False); [rbox(k, f, a+t-.11, a+t+.11, o[1], o[1]+2.75, -.24, .05, M) for t in (-.55, .55)]; strg(k, f, o[1]+3.0, .2, .3, M); basket(f, a, z0+3.2)
        wall(k, f, z0-3, E, O, M); strips(f, (0, f.L), z0+.75, E-.5); bands(f, (Z1, Z2), E, z0+.75); O = [(a+t, T+.6, 1.0, 1.75, None) for t in (-.95, .95)]; wall(k, f, T, T+2.75, O, M); [(glaze(k, f, o, .2, 2, 2, "window", "white_wood", M, .045), rbox(k, f, o[0]-.65, o[0]+.65, o[1]-.12, o[1], 0, .12, M)) for o in O]; strg(k, f, T+2.7, .3, .32, M); [rbox(k, f, x-.2, x+.2, T, T+2.7, 0, .12, M) for x in (.2, a, f.L-.2)]
        G = Polygon([(a+(f.L/2)*math.cos(q), T+3.0+1.25*math.sin(q)) for q in np.linspace(0, pi, 15)]); rel(k, f, G, -.4, .02, M, back=True); rel(k, f, G.difference(G.buffer(-.22, join_style=2)), 0, .26, M); disc(k, f, a, T+3.5, [(.34,.12),(.34,.02),(.2,.0),(.001,.03)], M, 14); q = f(a, 0, -.15); k.stamp(T_ball(M), q[0], q[1], T+4.2)
    f = B; a = f.L/2; O = []; [win(f, O, a+t, Z2+.75, 1.0, 2.0, 1) for t in (-.75, .75)]; o = (a, Z1+1.05, 1.5, 1.85, None); O.append(o); glaze(k, f, o, .24, 3, 3, "window", "white_wood", M, .04); l = (a, Z1+3.0, 1.9, .95, "round")
    for t in (-1.05, 1.05): q = f(a+t, 0, .2); k.frustum(q[0], q[1], Z1+1.05, Z1+2.85, .13, .11, M, 12); rbox(k, f, a+t-.2, a+t+.2, Z1+.55, Z1+1.05, 0, .4, M); rbox(k, f, a+t-.2, a+t+.2, Z1+2.82, Z1+2.98, 0, .4, M)
    rbox(k, f, a-1.3, a+1.3, Z1+2.95, Z1+3.08, 0, .42, M); G = Polygon(opoly(a, Z1+3.08, 2.4, 1.2, "round")); rel(k, f, G.difference(G.buffer(-.24)).union(sbox(a-1.2, Z1+3.08, a+1.2, Z1+3.2)), 0, .3, M); d0 = (a, z0+.02, 2.6, 3.4, "round"); O.append(d0); glaze(k, f, d0, .5, 4, 2, "window", "sh_wood", M, .1)
    wall(k, f, z0-3, E, O, M); strips(f, (0, f.L), Z1+.4, E-.5); [strg(k, f, z-.14, .3, .17, M) for z in (Z1, Z2)]; cornice(k, f, E, .7, .62, M); [rbox(k, f, x-.24, x+.24, Z2+.2, E-.1, 0, .18, M) for x in (.62, a, f.L-.62)]
    q = Fr(f(0,0,.66)[:2], f(f.L,0,.66)[:2]); words(k, q, "ANGEL HOTEL", a, E+.18, 4.6, "cs_iron", .07)
    # tall shaped gable over the entrance
    w = f.L/2; Y = [(w,0), (w,2.75), (w-.35,2.85), (w-.75,3.15), (w-1.0,3.65), (w-1.1,4.3), (w-1.1,5.5), (w-1.45,5.65), (1.35,5.7), (1.25,6.2), (.85,6.75), (.45,7.0), (0,7.1)]; G = Polygon([(a+x, T+y) for x, y in Y]+[(a-x, T+y) for x, y in Y[::-1][1:]]); O = [(a+t, T+.6, .8, 1.75, None) for t in (-1.35, 0, 1.35)]; ni = (a, T+3.35, 1.25, 1.95, "round"); rel(k, f, G.difference(shapely.union_all([Polygon(opoly(*o)) for o in O+[ni]])), -.55, 0, M, back=True); k.add([f(*p, -.25) for p in opoly(*ni)], [tuple(range(len(opoly(*ni))))], M); surround(k, f, ni, .18, .12, M)
    for o in O: glaze(k, f, o, .2, 2, 2, "window", "white_wood", M, .045); rbox(k, f, o[0]-.5, o[0]+.5, o[1]-.12, o[1], 0, .12, M)
    for x in (a-2.1, a-.68, a+.68, a+2.1): rbox(k, f, x-.17, x+.17, T, T+2.6, 0, .16, M)
    for x, z, h, o in ((w+.05, T+2.6, .28, .32), (w-1.0, T+5.45, .26, .3), (1.42, T+5.7, .1, .24)): rbox(k, f, a-x, a+x, z, z+h, -.55, o, M)
    e = G.difference(G.buffer(-.18, join_style=2)).difference(sbox(-9, 0, 99, T+2.9)); rel(k, f, e, -.6, .14, M, back=True); [rbox(k, f, a+t-.16, a+t+.16, T+3.1, T+5.4, 0, .14, M) for t in (-1.35, 1.35)]
    for t in (-1, 1): q = f(a+t*(w-.4), 0, -.25); urn_(k, q[0], q[1], T+2.85, 1.35, M)
    q = f(a, 0, -.25); k.stamp(T_ball(M), q[0], q[1], T+7.05, 0, .9)
    # porch over the pavement
    D_ = 4.3; x0, x1 = .05, f.L-.05; h = 5.35; F = [(Fr(f(x0,0,D_)[:2], f(x1,0,D_)[:2]), 3.5, 4.35), (Fr(f(x0,0,0)[:2], f(x0,0,D_)[:2]), 2.5, 4.1), (Fr(f(x1,0,D_)[:2], f(x1,0,0)[:2]), 2.5, 4.1)]
    for e, w, t in F:
        o = (e.L/2 if e.L > 5 else e.L/2, z0-1.5, w, t+1.5, "round"); rel(k, e, sbox(0, z0-1.5, e.L, z0+h).difference(Polygon(opoly(*o))), -.75, 0, M, back=True); s = z0+t-w/2; R = Polygon(opoly(o[0], s-.02, w, w/2+.02, "round")); rel(k, e, Polygon(opoly(o[0], s-.02, w, w/2+.02, "round", g=.28)).difference(R).difference(sbox(-9, 0, 99, s)), 0, .1, M); rel(k, e, Polygon([(o[0]-.16, z0+t-.1), (o[0]+.16, z0+t-.1), (o[0]+.26, z0+t+.55), (o[0]-.26, z0+t+.55)]), 0, .24, M)
        for x in (.5, e.L-.5): rbox(k, e, x-.5, x+.5, z0-1.5, z0+.75, 0, .16, M); rbox(k, e, x-.42, x+.42, s-.2, s+.05, 0, .16, M); rbox(k, e, x-.34, x+.34, z0+.75, s-.2, 0, .07, M); rbox(k, e, x-.42, x+.42, s+.05, z0+h, 0, .1, M)
        strg(k, e, z0+h-.35, .45, .4, M); rbox(k, e, 0, e.L, z0+h+.1, z0+h+.85, -.35, .04, M); rbox(k, e, -.05, e.L+.05, z0+h+.85, z0+h+1.0, -.4, .14, M); [rbox(k, e, x-.42, x+.42, z0+h+.1, z0+h+1.1, -.4, .12, M) for x in (.42, e.L-.42)]
        words(k, e, "ANGEL HOTEL", e.L/2, z0+h+.3, min(3.6, e.L*.62), "cs_iron", .08)
    Q = Polygon([f(x0,0,0)[:2], f(x0,0,D_)[:2], f(x1,0,D_)[:2], f(x1,0,0)[:2]]); Q = shapely.geometry.polygon.orient(Q); k.flat(Q, z0+h+.12, "lead"); k.flat(Q, z0+h-.35, M, up=False); k.flat(Q, z0+.0, "st_pave")
    S_ = Fr((-321.5,393.9), (-312.5,404.9)); shell(k, P, [W, N1, N2, A, B, C], E, "st_yel", "slate", .02) if False else None
    E2 = z0+H["g"]+H["a"]+H["b"]+LO
    for e in edges([c[:2] for c in P.exterior.coords][:-1]):
        if e.L < .05 or any(LineString([q(0,0)[:2], q(q.L,0)[:2]]).buffer(.3).contains(LineString([e(0,0)[:2], e(e.L,0)[:2]])) for q in (W, N1, N2, A, B, C)): continue
        lo = e(e.L/2,0)[0] > -321.9; zt = (E2 if lo else E)+H["c"]; rearwall(k, e, z0, zt, M, 5)
    low = sbox(-321.9, 380, -270, 460); k.add([(-321.9, y, z) for y, z in ((437.5, E2), (437.5, E+7), (424.5, E+7), (424.5, E2))], [(3,2,1,0)], "slate") if False else None
    ring_roof(k, P, [(0, T), (.35, T), (1.75, T+2.75), (6.2, T+5.0)], (LO, low), "slate"); return k
# ---------------------------------------------------------------- the hotel tower by Cardiff Bridge: sandstone panels, one side a white and blue-grey grid
def panels(k, f, z0, z1, ops, seed, cw=1.3, tones=("hi_a", "hi_b", "hi_c"), a0=0., a1=None):
    a1 = f.L if a1 is None else a1; n = max(1, round((a1-a0)/cw)); w = (a1-a0)/n; H_ = shapely.union_all([sbox(o[0]-o[2]/2, o[1], o[0]+o[2]/2, o[1]+o[3]) for o in ops]) if ops else Polygon(); rng = np.random.default_rng(zlib.crc32(repr(seed).encode())); wall(k, f, z0, z1, ops, "hi_d", a0, a1); acc = {}
    for i in range(n):
        z = z0
        while z < z1-.05:
            h = min(rng.choice([1.4, 2.1, 2.8]), z1-z); q = sbox(a0+i*w+.02, z+.02, a0+(i+1)*w-.02, z+h-.02).difference(H_); z += h
            for p in polys(q):
                if p.area > .05: acc.setdefault(tones[rng.choice(len(tones), p=(.5,.28,.22)[:len(tones)])], []).append(p)
    for m, ps in acc.items(): [rel(k, f, p, 0, .03, m, sides=False) for p in ps]
def tower():
    k = K("tower"); r = math.radians(-2.5); O0 = np.array([-472.5, 434.9]); U = np.array([math.cos(r), math.sin(r)]); V_ = np.array([-U[1], U[0]]); at = lambda u, v: tuple(O0+U*u+V_*v); poly = lambda *b: shapely.geometry.polygon.orient(Polygon([at(b[0],b[1]), at(b[2],b[1]), at(b[2],b[3]), at(b[0],b[3])])); z0 = float(ground_z(-460, 430))+.42; fl = 2.78; pod = 8.1; fr = "cs_iron"
    def small(f, z, xs, O, w=1.25, h=1.45): [(O.append(o), glaze(k, f, o, .14, 2 if w > 1 else 1, 1, "window", fr, "hi_d", .05)) for a in xs for o in [(a, z+.75, w, h, None)]]
    def grid(f, z1, n, seed):
        """white uprights with dark windows and blue-grey panels between them"""
        m = max(1, round(f.L/1.35)); w = f.L/m; k.add([f(0,z1,0), f(f.L,z1,0), f(f.L,z1+n*fl,0), f(0,z1+n*fl,0)], [(0,1,2,3)], "hi_white")
        for j in range(n):
            for i in range(m):
                c = R_(seed, i, j) < .62; z = z1+j*fl; rbox(k, f, i*w+.08, (i+1)*w-.08, z+.75, z+2.35, .0, .03, "window" if c else "hi_blue"); rbox(k, f, i*w+.08, (i+1)*w-.08, z+.08, z+.7, 0, .03, "hi_blue" if (i+j) % 3 else "hi_white")
        for i in range(m+1): x = min(max(i*w, .06), f.L-.06); rbox(k, f, x-.06, x+.06, z1, z1+n*fl, 0, .16, "hi_white", False)
        for j in range(n+1): rbox(k, f, 0, f.L, z1+j*fl-.05, z1+j*fl+.05, 0, .1, "hi_white")
    n = 5; ZT = z0+pod+n*fl; A = poly(1.2, -30.4, 21.6, -1.6); ea = edges([c[:2] for c in A.exterior.coords][:-1])      # S, E, N, W
    for e in ea:
        d = e.n@V_; u = e.n@U
        if d > .9: grid(e, z0+pod, n, 1)
        elif u > .9:
            O = []; [small(e, z0+pod+j*fl, [a for a in np.arange(1.6, e.L-10, 3.3)], O) or small(e, z0+pod+j*fl, [a+1.75 for a in np.arange(1.6, e.L-10, 3.3)], O, .7) for j in range(n)]; panels(k, e, z0+pod, ZT, O, "E"); words(k, e, "HOTEL", e.L-4.3, ZT-4.4, 5.2, "cs_green", .16); rbox(k, e, e.L-5.7, e.L-2.9, ZT-3.1, ZT-.6, .02, .18, "cs_green"); g = Fr(e(0,0,.18)[:2], e(e.L,0,.18)[:2]); words(k, g, "H", e.L-4.3, ZT-2.7, 1.5, "hi_white", .05)
        else: O = []; [small(e, z0+pod+j*fl, np.arange(1.9, e.L-1, 2.55), O) for j in range(n)]; panels(k, e, z0+pod, ZT, O, ("s", round(d), round(u)))
        rbox(k, e, -.05, e.L+.05, ZT, ZT+.55, -.4, .08, "hi_white" if d > .9 else "hi_d")
    k.flat(A, ZT+.1, "roof_flat"); C = poly(10.5, -30, 22.5, -15); k.prism(C, z0, ZT+5.2, "hi_d", "roof_flat")
    B_ = poly(21.6, -30.6, 47.5, -15.4)
    for e in edges([c[:2] for c in B_.exterior.coords][:-1]):
        if e.n@U < -.9: continue
        O = []; [small(e, z0+pod+j*fl, np.arange(1.9, e.L-1, 2.55), O) for j in range(n)]; panels(k, e, z0+pod-.5, ZT+.4, O, ("w", round(float(e.n[0])), round(float(e.n[1])))); rbox(k, e, -.05, e.L+.05, ZT+.4, ZT+.95, -.4, .08, "hi_d")
    k.flat(B_, ZT+.5, "roof_flat"); D2 = poly(47.0, -31.5, 58.8, -19.6)
    for e in edges([c[:2] for c in D2.exterior.coords][:-1]): O = []; [small(e, z0+pod+j*fl, np.arange(1.7, e.L-1, 2.9), O, 1.05) for j in range(6)]; panels(k, e, z0+pod-.5, ZT+3.4, O, ("d", round(float(e.n[0])), round(float(e.n[1])))); rbox(k, e, -.05, e.L+.05, ZT+3.4, ZT+3.9, -.4, .08, "hi_d")
    k.flat(D2, ZT+3.5, "roof_flat")
    # low building along the pavement and round the foot of the tower
    P = plot("477bc1"); L = shapely.union_all([p for p in polys(P.buffer(-1.2, join_style=2).buffer(1.2, join_style=2))]); L = shapely.geometry.polygon.orient(max(polys(L), key=lambda p: p.area).simplify(.3)); Zp = z0+pod
    for e in edges([c[:2] for c in L.exterior.coords][:-1]):
        if e.L < .05: continue
        north = e.n@V_ > .85; east = e.n@U > .85
        if north and e.L > 12:                                                # to Castle Street: panels on top, a strip of glass, white below, slender posts
            panels(k, e, z0+5.7, Zp, [], "n1", 1.6, ("hi_c", "hi_a", "hi_d")); rbox(k, e, 0, e.L, z0+4.0, z0+5.7, -.25, -.2, "window"); m = round(e.L/1.5); [rbox(k, e, min(max(i*e.L/m, .04), e.L-.04)-.04, min(max(i*e.L/m, .04), e.L-.04)+.04, z0+4.0, z0+5.7, -.22, .02, fr) for i in range(m+1)]; rbox(k, e, 0, e.L, z0+2.9, z0+4.0, -.25, .04, "hi_white"); m = round(e.L/3); Q = [(e.L*(i+.5)/m, z0+.35, e.L/m-.7, 2.3, None) for i in range(m)]; wall(k, e, z0-1.6, z0+2.9, Q, "hi_white"); [glaze(k, e, o, .3, 3, 1, "window", fr, "hi_white", .06) for o in Q]; [rbox(k, e, min(max(e.L*i/m, .12), e.L-.12)-.12, min(max(e.L*i/m, .12), e.L-.12)+.12, z0-1.6, z0+3.3, 0, .3, "hi_white") for i in range(m+1)]; rbox(k, e, 0, e.L, z0+3.3, z0+3.42, 0, .5, fr)
        elif e.L > 6 and not north:
            Q = [(a, z, 1.5, 2.0, None) for a in np.arange(2.4, e.L-1.5, 4.2) for z in (z0+.6, z0+4.6)]; [glaze(k, e, o, .2, 2, 1, "window", fr, "hi_d", .06) for o in Q]; panels(k, e, z0-1.6, Zp, Q, ("p", round(e.L, 1)), 1.4, ("hi_a", "hi_d", "hi_c"))
        elif north and e.L > 6:                                               # entrance side, glass behind a dark steel frame
            Q = [(e.L/2, z0+.1, e.L-1.6, 3.6, None), (e.L/2, z0+4.6, e.L-3, 1.6, None)]; glaze(k, e, Q[0], .3, int(e.L/1.5), 1, "window", fr, "hi_d", .08); glaze(k, e, Q[1], .2, int(e.L/1.7), 1, "window", fr, "hi_d", .06); panels(k, e, z0-1.6, Zp, Q, "ent", 1.4, ("hi_a", "hi_d", "hi_c")); rbox(k, e, .2, e.L-.2, z0+3.85, z0+4.2, 0, 3.4, fr); [rbox(k, e, x-.12, x+.12, z0-1, z0+3.9, 3.0, 3.24, fr) for x in (.7, e.L-.7)]
        else: panels(k, e, z0-1.6, Zp, [], ("q", round(e.L, 1)), 1.3, ("hi_a", "hi_d", "hi_c"))
        rbox(k, e, 0, e.L, Zp, Zp+.35, -.35, .06, "hi_d")
    k.flat(L, Zp+.05, "roof_flat")
    for i, c in enumerate((("flag_w", "flag_g", "flag_r"), ("flag_w", "cs_green", "flag_w"), ("sh_blue", "flag_w", "flag_r"))):
        x, y = at(33.5+i*3.0, -2.6); g = float(ground_z(x, y))+.3; k.frustum(x, y, g, g+8.6, .07, .045, "hi_white", 8); q = lambda u, z: (x+U[0]*u, y+U[1]*u+.25*math.sin(u*2.2), g+z)
        for a, b, zc, m in ((0, 1, 7.6, c[0]), (0, 1, 7.0, c[1])): v = [q(.05+t*.45, z) for t in range(4) for z in (zc-.12*t, zc+.6-.12*t)]; [k.add(v, [(2*j, 2*j+2, 2*j+3, 2*j+1)[::s] for j in range(3)], m) for s in (1, -1)]
    return k
if __name__ == "__main__":
    dump([angel(), tower()], f"{WORK}/cs_new2.npz"); C = json.load(open(f"{WORK}/cs_lm.npz.json")); C.update({k: [common.srgb(c) for c in v] for k, v in COL3.items()}); json.dump(C, open(f"{WORK}/cs_new2.npz.json", "w"))
