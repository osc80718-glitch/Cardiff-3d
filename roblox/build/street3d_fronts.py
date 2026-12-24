"""Castle Street in 3D, step 2a: the shops and pubs from Womanby Street to High Street, drawn from photographs (geograph / Wikimedia Commons, looked at only) and the Cadw descriptions."""
from core import *
import pickle, shapely, zlib
from shapely.geometry import Polygon, LineString, Point, box as sbox
import streets as ST_
from streets import *
from cathays import *
IDS = street3d_ids(); full = lambda e: next(k for k in IDS if k.endswith(e)); plot = lambda e: shapely.geometry.polygon.orient(IDS[full(e)][2], 1.0); pi = math.pi
COL3 = {"cs_cream": (224,214,188), "cs_offwhite": (222,217,204), "cs_white": (232,230,222), "cs_oldstone": (188,168,130), "cs_paint": (221,209,176), "cs_pink": (226,202,186), "cs_angel": (236,226,196), "cs_plinth": (150,138,128), "cs_shop": (64,68,74), "cs_iron": (34,36,40), "cs_green": (70,148,52),
 "hi_a": (198,166,120), "hi_b": (182,150,106), "hi_c": (210,186,146), "hi_d": (168,160,142), "hi_white": (228,230,230), "hi_blue": (146,166,182), "window2": (74,86,98), "window3": (150,146,136), "flag_w": (238,238,234), "flag_g": (40,128,70), "flag_r": (196,40,44), "bush": (58,92,46), "granite2": (52,50,52), "lampshade": (236,234,226), "cs_grey": (164,162,157), "arc_pave": (170,156,138), "shelter": (38,72,66)}
_g = ST_.glaze
def glaze(k, f, op, rev=.38, nx=3, nz=4, m="window", fr="white_wood", rm="bath", bar=.045):
    """a few windows have a blind or curtain drawn, so that they are not all one dark colour"""
    if m == "window": r = zlib.crc32(repr([round(float(q), 1) for q in f(op[0], op[1], 0)]).encode()) % 100; m = "window" if r < 62 else "window2" if r < 86 else "window3"
    _g(k, f, op, rev, nx, nz, m, fr, rm, bar)
ST_.glaze = glaze
base = lambda f: float(ground_z(*f(f.L/2, 0, 1.5)[:2]))+.42
def bars(k, f, a0, a1, z0, z1, nx, nz, fr, o, b=.035, t=.05):
    for i in range(1, nx): x = a0+(a1-a0)*i/nx; rbox(k, f, x-b/2, x+b/2, z0, z1, o, o+t, fr, False, False)
    for j in range(1, nz): z = z0+(z1-z0)*j/nz; rbox(k, f, a0, a1, z-b/2, z+b/2, o, o+t, fr, l=False, r=False)
def cot(k, f, op, rev, n, fr, rm, top=.36, small=2):
    """casement with small panes above a transom"""
    a, z, w, h, ar = op; glaze(k, f, op, rev, n, 1, "window", fr, rm, .09); zt = z+h*(1-top); rbox(k, f, a-w/2, a+w/2, zt-.05, zt+.05, -rev, -rev+.09, fr)
    for i in range(n): x = a-w/2+w*i/n; bars(k, f, x+.05, x+w/n-.05, zt+.05, z+h-.06, small, 2, fr, -rev)
def bow(k, f, a, w, z0, z1, out, fr, sill, roof="lead", n=5, top=.36):
    """shallow curved window standing out from the wall, with small panes on top and a lead hood"""
    r = (w*w/4+out*out)/(2*out); t = math.asin(w/2/r); P = [(a+r*math.sin(q), r*math.cos(q)-r+out) for q in np.linspace(-t, t, n+1)]
    for (x0, o0), (x1, o1) in zip(P, P[1:]):
        e = Fr(f(x0, 0, o0)[:2], f(x1, 0, o1)[:2]); k.add([e(0, z0), e(e.L, z0), e(e.L, z1), e(0, z1)], [(0,1,2,3)], "window"); zt = z0+(z1-z0)*(1-top)
        for x in (0, e.L): rbox(k, e, max(x-.05, 0), min(x+.05, e.L), z0, z1, 0, .06, fr, False, False)
        for z, b in ((z0+.05, .1), (zt, .1), (z1-.05, .1)): rbox(k, e, 0, e.L, z-b/2, z+b/2, 0, .07, fr, l=False, r=False)
        bars(k, e, .05, e.L-.05, zt, z1-.08, 2, 2, fr, 0)
    Q = [f(x, 0, o)[:2] for x, o in P]; S = shapely.geometry.polygon.orient(Polygon(Q)); k.prism(S.buffer(.1, join_style=2), z0-.22, z0, sill, sill, True); T = [f(x, 0, o+.16)[:2] for x, o in P]
    v = [(*p, z1) for p in T]+[f(a+(x-a)*.92, z1+.42, .0) for x, _ in P]; m = len(T); k.add(v, [(i, i+1, i+1+m, i+m) for i in range(m-1)], roof); k.add([(*p, z1-.12) for p in T]+[(*p, z1) for p in T], [(i, i+1, i+1+m, i+m) for i in range(m-1)], sill)
def quoins(k, f, a, side, z0, z1, m, h=.36, o=.06, w=(.55, .34)):
    n = int((z1-z0)/h); h = (z1-z0)/n
    for i in range(n): L = w[i % 2]; rbox(k, f, a if side > 0 else a-L, a+L if side > 0 else a, z0+i*h+.015, z0+(i+1)*h-.015, 0, o, m)
def shell(k, P, fronts, zt, mw, roof="roof_flat", drop=.8, zb=None, arc=None):
    """the walls that are not street fronts, and a flat roof behind the parapet"""
    zb = zb if zb is not None else float(ground_z(*P.centroid.coords[0]))-1.2; L = [LineString([f(0,0)[:2], f(f.L,0)[:2]]).buffer(.35) for f in fronts]
    for e in edges([c[:2] for c in P.exterior.coords][:-1]):
        if e.L < .05 or any(l.contains(LineString([e(0,0)[:2], e(e.L,0)[:2]])) for l in L): continue
        lo = zb+6.2 if arc is not None and arc.intersection(LineString([e(0,0)[:2], e(e.L,0)[:2]])).length > .5 else zb    # an arcade runs through here
        k.add([e(0,lo), e(e.L,lo), e(e.L,zt), e(0,zt)], [(0,1,2,3)], mw); k.add([e(0,zt-drop,-.3), e(e.L,zt-drop,-.3), e(e.L,zt,-.3), e(0,zt,-.3)], [(0,3,2,1)], mw); k.add([e(0,zt), e(e.L,zt), e(e.L,zt,-.3), e(0,zt,-.3)], [(0,1,2,3)], mw)
    k.flat(P, zt-drop, roof)
def flag_(k, f, a, z, cols=("flag_w", "flag_g", "flag_r")):
    """short pole leaning out from the wall with a hanging flag"""
    p0, p1 = f(a, z, .05), f(a+.35, z+1.5, 1.25); tube(k, [p0, p1], .025, "white_wood", 5); q = lambda t, d: (p0[0]+(p1[0]-p0[0])*t+f.d[0]*d*.25, p0[1]+(p1[1]-p0[1])*t+f.d[1]*d*.25, p0[2]+(p1[2]-p0[2])*t-d)
    A, B, C, D = q(.98,0), q(.45,0), q(.45,.75), q(.98,.75); M, N = q(.98,.38), q(.45,.38)
    for s in (1, -1): k.add([A, B, N, M], [(0,1,2,3)[::s]], cols[0]); k.add([M, N, C, D], [(0,1,2,3)[::s]], cols[1])
    c = q(.71, .36); u = np.array(p1)-p0; u /= np.linalg.norm(u); w = np.array([0, 0, 1.]); nrm = np.cross(u, w); nrm /= np.linalg.norm(nrm)
    for s in (1, -1): k.add([np.array(c)+u*x+w*y+nrm*s*.012 for x, y in ((-.24,-.12),(.2,-.14),(.26,.05),(.1,.16),(-.05,.06),(-.22,.12))], [tuple(range(6))[::s]], cols[2])
def cshop(k, f, a0, a1, z0, h, fr, seed, m, arch="round", deep=2.4):
    """an arched shop window in a masonry wall, with goods behind it; returns the opening"""
    o = ((a0+a1)/2, z0+.5, a1-a0, h, arch); glaze(k, f, o, .3, 1, 1, None, None, m); v, t = earcut(Polygon(opoly(*o))); k.add([f(*p, -.3) for p in v], t, "st_clear"); a, z, w = o[0], o[1], o[2]; zs = z+h-(w/2 if arch == "round" else 0)
    rbox(k, f, a-w/2, a+w/2, zs-.05, zs+.05, -.3, -.2, fr); rbox(k, f, a-w/2, a+w/2, z, z+.1, -.3, -.2, fr); rbox(k, f, a-.035, a+.035, z, z+h-.02, -.3, -.22, fr, False, False)
    I, J = opoly(*o), opoly(*o, g=-.08); n = len(I); k.add([f(*p, -.21) for p in I]+[f(*p, -.21) for p in J]+[f(*p, -.3) for p in J], [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)]+[(i+n, (i+1) % n+n, (i+1) % n+2*n, i+2*n) for i in range(n)], fr)
    if arch == "round": [k.add([f(a+.05*math.cos(t), zs+.05*math.sin(t), -.24), f(a+(w/2-.05)*math.cos(t-.03), zs+(w/2-.05)*math.sin(t-.03), -.24), f(a+(w/2-.05)*math.cos(t+.03), zs+(w/2-.05)*math.sin(t+.03), -.24)], [(0,1,2)], fr) for t in (pi*.27, pi*.73)]
    display(k, f, a-w/2-.15, a+w/2+.15, z0+.45, deep, seed, True); return o

# ---------------------------------------------------------------- Dempseys: stone pilasters, bowed windows, round attic windows, black pub front
def dempseys():
    k = K("dempseys"); P = plot("9e61a0"); f = Fr((-248.0,449.1), (-258.9,447.3)); s = Fr((-258.9,447.3), (-255.4,428.0)); z0 = base(f); L = f.L; X = [.42, 3.83, 7.27, L-.42]; gf = 4.25; E = z0+10.75; d = "bath"; O = []
    for i in range(3):
        a = (X[i]+X[i+1])/2
        if i == 1: o = (a, z0+gf+.7, 2.0, 2.4, None); cot(k, f, o, .2, 3, "white_wood", "cs_white"); O.append(o); rbox(k, f, a-1.2, a+1.2, z0+gf+.56, z0+gf+.7, 0, .16, d)
        else: O.append((a, z0+gf+.62, 1.9, 2.4, None)); rbox(k, f, a-.95, a+.95, z0+gf+.62, z0+gf+3.02, -.12, -.1, "window"); bow(k, f, a, 2.25, z0+gf+.62, z0+gf+2.95, .42, "white_wood", d)
        o = (a, z0+gf+4.05, 1.95, 1.75, "round"); O.append(o); cot(k, f, o, .24, 3, "white_wood", "cs_white", .5, 2); rbox(k, f, a-1.12, a+1.12, z0+gf+3.9, z0+gf+4.05, 0, .14, d)
        R = Polygon(opoly(a, z0+gf+(3.5 if i == 1 else .1), 2.5, (2.75 if i == 1 else 6.15), "round")); rel(k, f, R.difference(R.buffer(-.16)).difference(sbox(a-2, z0, a+2, z0+gf+(3.7 if i == 1 else .3))), 0, .1, "cs_white"); t = z0+gf+6.25; rel(k, f, Polygon([(a-.14, t-.42), (a+.14, t-.42), (a+.24, t+.2), (a-.24, t+.2)]), 0, .26, d)
    wall(k, f, z0+gf-.05, E, O, "cs_white")
    for x in X: rbox(k, f, x-.4, x+.4, z0+gf-.1, E, 0, .26, d); rbox(k, f, x-.47, x+.47, E-.55, E-.4, 0, .34, d); rbox(k, f, x-.47, x+.47, z0+gf+3.35, z0+gf+3.55, 0, .32, d)
    cornice(k, f, E, .5, .55, d); top = E+.5; rbox(k, f, 0, L, top, top+.85, -.4, .02, d); rbox(k, f, -.02, L+.02, top+.85, top+1.0, -.46, .12, d); [rbox(k, f, x-.45, x+.45, top, top+1.12, -.44, .14, d) for x in X]
    # pub front
    c = "sh_black"; fz = z0+3.2; rbox(k, f, 0, L, fz, z0+gf-.12, -.2, .14, c); rbox(k, f, -.05, L+.05, z0+gf-.12, z0+gf+.02, -.2, .42, c); rbox(k, f, 0, L, fz-.1, fz, -.2, .2, c)
    for i, w in enumerate(("SLAINTE", "DEMPSEYS", "SLAINTE")): words(k, f, w, (X[i]+X[i+1])/2, fz+.24, 1, "sh_gold", .17, size=.44)
    for x in X: rbox(k, f, max(x-.45, 0), min(x+.45, L), z0-1.5, fz, -.25, .16, "granite2"); rbox(k, f, max(x-.5, 0), min(x+.5, L), z0-1.5, z0+.45, -.2, .24, c); q = f(x, 0, .55); ell(k, (q[0], q[1], fz+.25), (.17, .17, .17), "sh_letter", 10, 6); rbox(k, f, x-.02, x+.02, fz+.4, fz+.45, .1, .55, c)
    for i in range(3):
        a0, a1 = X[i]+.45, X[i+1]-.45; a = (a0+a1)/2
        if i == 0: a0, dr = a0+1.05, a0+.5; rbox(k, f, X[0]+.45, a0, z0-1, z0+.02, -1.1, .05, "granite"); rbox(k, f, X[0]+.5, a0-.05, z0+.02, z0+2.35, -1.0, -.92, "sh_wood"); rbox(k, f, X[0]+.45, a0, z0+2.35, fz, -1.0, -.9, "window"); [k.add([f(x, z0, 0), f(x, z0, -1.0), f(x, fz, -1.0), f(x, fz, 0)], [(0,1,2,3), (3,2,1,0)], c) for x in (X[0]+.45, a0)]; a = (a0+a1)/2
        o = (a, z0+.95, a1-a0, fz-z0-.95, None); cot(k, f, o, .12, 3 if i else 2, c, c, .3, 3); rbox(k, f, a0, a1, z0-1.5, z0+.38, -.12, .1, c); rbox(k, f, a0, a1, z0+.38, z0+.95, -.12, .02, "sh_cream"); rbox(k, f, a0, a1, z0+.88, z0+.97, -.1, .12, c)
    # red brick side along Womanby Street
    Z = top+.85; O = []
    for j in range(2):
        for a in (3.6, 7.2, 10.8, 14.4, 17.6): o = (a, z0+gf+.8+j*3.4, 1.05, 1.75, "seg"); O.append(o); sash(k, s, o, d, "st_red", False)
    wall(k, s, z0-1.5, Z, O, "st_red"); rbox(k, s, 0, .75, z0+gf-.1, Z, 0, .06, d); rbox(k, s, -.02, s.L, Z, Z+.15, -.42, .1, d); strg(k, s, E, .4, .3, d); rbox(k, s, 0, 8.6, z0-1.5, fz, -.05, .1, c); rbox(k, s, 0, 8.6, fz, z0+gf-.12, 0, .16, c); words(k, s, "LIVE MUSIC", 4.4, fz+.26, 1, "sh_gold", .19, size=.4)
    for x in (2.2, 5.0, 7.4): rbox(k, s, x-.75, x+.75, z0+1.0, z0+2.9, .1, .12, "window"); bars(k, s, x-.75, x+.75, z0+1.0, z0+2.9, 3, 3, c, .12, .05)
    q = s(1.25, 0, .12); k.frustum(q[0], q[1], z0+gf, Z-.3, .06, .06, "st_terra", 8)
    shell(k, P, [f, s], Z, "st_red"); q = f(.75, 0, -3.4); chimney(k, q[0], q[1], Z, f.r+pi/2, 7, "st_red", 2.6); q = f(8.0, 0, -9); chimney(k, q[0], q[1], Z, f.r, 4, "st_red", 1.6); return k
# ---------------------------------------------------------------- numbers 9-13: three sash windows a floor, quoins, grey shopfront
def number13():
    k = K("number13"); P = plot("6b5d15"); f = Fr((-237.9,450.6), (-248.0,449.1)); z0 = base(f); L = f.L; gf = 4.15; m = "cs_offwhite"; O = []
    for x in (1/6, .5, 5/6):
        a = L*x; o = (a, z0+gf+.62, 1.08, 1.98, None); O.append(o); glaze(k, f, o, .2, 2, 2, "window", "white_wood", m, .04); surround(k, f, o, .17, .09, m, key=False); [rbox(k, f, a+t*.72-.09, a+t*.72+.09, o[1]-.42, o[1]-.18, 0, .13, m) for t in (-1, 1)]
        o = (a, z0+gf+3.62, 1.02, 1.62, None); O.append(o); glaze(k, f, o, .2, 2, 2, "window", "white_wood", m, .04); surround(k, f, o, .15, .08, m, key=False); t = o[1]+o[3]+.15; rel(k, f, Polygon([(a-.2, t), (a+.2, t), (a+.3, t+.2), (a, t+.42), (a-.3, t+.2)]), 0, .13, m)
    E = z0+9.75; wall(k, f, z0+gf-.05, E, O, m); strg(k, f, z0+gf+3.0, .26, .16, m); strg(k, f, z0+gf-.05, .3, .26, m); quoins(k, f, 0, 1, z0+gf+.3, E-.1, m); quoins(k, f, L, -1, z0+gf+.3, E-.1, m); cornice(k, f, E, .38, .42, m); top = E+.38; rbox(k, f, 0, L, top, top+.5, -.35, 0, m); rbox(k, f, -.02, L+.02, top+.5, top+.62, -.4, .1, m); [k.stamp(T_ball(m), *f(x, 0, -.15)[:2], top+.62) for x in (.3, L-.3)]
    for x0, x1 in ((0, .42), (L-.42, L)): rbox(k, f, x0, x1, z0-1.5, z0+gf-.05, -.3, .16, m); rbox(k, f, x0-.02 if x0 else 0, x1, z0+gf-.95, z0+gf-.1, .1, .3, m)
    shop(k, f, .42, L-.42, z0, gf-.1, ("n13", 3), "cs_shop", "HAIR & BEAUTY", "mod", False); q = f(L-.5, 0, .12); k.frustum(q[0], q[1], z0+gf+.2, E, .05, .05, "cs_iron", 6); shell(k, P, [f], top+.5, m); return k
# ---------------------------------------------------------------- the wide white bar building: stone piers, tall windows with balcony rails, roof terrace
def bar():
    k = K("bar"); P = plot("280fc3"); f = Fr((-220.4,453.6), (-237.9,450.6)); z0 = base(f); L = f.L; m = "cs_white"; gf = 4.35; H = 8.75; O = []; c = "cs_iron"; A = (1.65, 4.4, 7.15, 10.45, 13.1, 15.8)
    def win(a, z, w=1.5, h=2.45):
        o = (a, z, w, h, None); O.append(o); glaze(k, f, o, .16, 2, 1, "window", c, m, .06); rbox(k, f, a-w/2, a+w/2, z+h*.72-.03, z+h*.72+.03, -.16, -.08, c); rbox(k, f, a-w/2-.06, a+w/2+.06, z-.1, z, 0, .08, c)
        for y in (.42, .68, .95): rbox(k, f, a-w/2-.28, a+w/2+.28, z+y-.02, z+y+.02, .16, .2, c)
        for x in (-w/2-.2, w/2+.2): rbox(k, f, a+x-.03, a+x+.03, z+.3, z+1.0, 0, .2, c)
        rbox(k, f, a-.06, a+.06, z-.55, z+1.02, .06, .24, c)
    for a in A: win(a, z0+gf+.95)
    for a in A[:3]: win(a, z0+gf+4.75, 1.4, 2.1)
    T = z0+gf+4.85; Z = z0+12.15; O1 = [o for o in O if o[0] < H]; O2 = [o for o in O if o[0] > H]; wall(k, f, z0+gf-.05, Z, O1, m, 0, H); wall(k, f, z0+gf-.05, T, O2, m, H, L); rbox(k, f, -.02, H+.02, Z, Z+.1, -.4, .06, "lead"); rbox(k, f, H, L, T, T+.1, -.35, .08, "lead")
    [rel(k, f, sbox(a-1.05, z0+gf+.6, a+1.05, z0+gf+4.0).difference(sbox(a-.95, z0+gf+.5, a+.95, z0+gf+3.9)), 0, .03, m) for a in A]
    k.add([f(H, T-.2, 0), f(H, T-.2, -9), f(H, Z, -9), f(H, Z, 0)], [(3,2,1,0)], m); g = Fr(f(H, 0, -2.6)[:2], f(L, 0, -2.6)[:2]); Q = [(1.6+i*2.75, T+.25, 1.7, 2.0, None) for i in range(3)]; wall(k, g, T-.3, Z-.25, Q, "bath"); [glaze(k, g, o, .1, 3, 1, "window", c, "bath", .06) for o in Q]; k.add([f(H, T, 0), f(L, T, 0), f(L, T, -2.6), f(H, T, -2.6)], [(0,1,2,3)], "sh_floor")
    for y in (.45, .75, 1.05): rbox(k, f, H, L, T+y-.02, T+y+.02, -.12, -.08, "galv")
    for x in (H+.6, H+3.5, H+6.4, L-.15): rbox(k, f, x-.09, x+.09, T-1.9, Z+.45, .02, .22, c)
    for i in range(9): o = .25-i*.34; rbox(k, f, H, L, Z+.3-i*.03, Z+.34-i*.03, o-.2, o, "galv")
    for x in (H+.6, H+3.5, H+6.4, L-.15): rbox(k, f, x-.04, x+.04, Z+.1, Z+.24, -2.7, .22, c)
    k.flat(P.intersection(Polygon([f(H,0,-2.6)[:2], f(L,0,-2.6)[:2], f(L,0,-60)[:2], f(H,0,-60)[:2]])), Z-.25, "roof_flat"); k.flat(P.intersection(Polygon([f(-1,0,0)[:2], f(H,0,0)[:2], f(H,0,-60)[:2], f(-1,0,-60)[:2]])), Z-.5, "roof_flat")
    zb = z0-1.6
    for e in edges([q[:2] for q in P.exterior.coords][:-1]):
        if LineString([e(0,0)[:2], e(e.L,0)[:2]]).distance(Point(f(L/2,0)[:2])) < .5 and e.L > 15: continue
        t = T if abs(LineString([e(0,0)[:2], e(e.L,0)[:2]]).distance(Point(f(L,0,-1)[:2]))) < .6 else Z-.25; k.add([e(0,zb), e(e.L,zb), e(e.L,t), e(0,t)], [(0,1,2,3)], m)
    n = 6; w = L/n; k.add([f(0, z0-1.5, -.95), f(L, z0-1.5, -.95), f(L, z0+gf, -.95), f(0, z0+gf, -.95)], [(0,1,2,3)], c); k.add([f(0, z0+.02, .05), f(L, z0+.02, .05), f(L, z0+.02, -.95), f(0, z0+.02, -.95)], [(0,1,2,3)], "sh_floor"); k.add([f(0, z0+3.75, 0), f(L, z0+3.75, 0), f(L, z0+3.75, -.95), f(0, z0+3.75, -.95)], [(3,2,1,0)], "bath"); rbox(k, f, 0, L, z0+3.75, z0+gf, -.3, .06, "bath"); strg(k, f, z0+gf-.1, .22, .22, "bath")
    for i in range(n+1): x = min(max(i*w, .4), L-.4); rbox(k, f, x-.4, x+.4, z0-1.5, z0+3.75, -.95, .1, "bath")
    for i in range(n):
        a = w*(i+.5); g = Fr(f(0,0,-.9)[:2], f(L,0,-.9)[:2]); W = w-.8; k.add([g(a-W/2, z0+.1), g(a+W/2, z0+.1), g(a+W/2, z0+3.7), g(a-W/2, z0+3.7)], [(0,1,2,3)], "window" if i % 3 else "window2"); bars(k, g, a-W/2, a+W/2, z0, z0+3.7, 3, 1, c, 0, .07, .08); rbox(k, g, a-W/2, a+W/2, z0+2.6, z0+2.68, 0, .08, c); rbox(k, g, a-W/2, a+W/2, z0, z0+.18, 0, .08, c); q = f(a, 0, -.3); lathe(k, q[0], q[1], z0+3.1, [(.3, 0), (.16, .22), (.05, .32), (.02, .65)], 12, "lampshade", cap=False)
        if 0 < i < 5: q = f(i*w, 0, .75); k.bx(q[0], q[1], z0-.5, .62, .62, 1.35, "cs_shop", f.r); ell(k, (q[0], q[1], z0+1.35), (.36, .36, .55), "bush", 9, 6)
    words(k, f, "BAR", w*3.5, z0+3.86, 1, "flag_r", .09, size=.34)
    for i in range(8): rbox(k, f, .1, L-.1, z0+gf+.02, z0+gf+.06, .2+i*.15, .27+i*.15, "galv")
    for i in range(n*2+1): x = min(max(i*w/2, .1), L-.1); rbox(k, f, x-.03, x+.03, z0+gf-.08, z0+gf+.02, .05, 1.42, c)
    for a in (3.0, 5.8, 9.0, 11.8, 14.5, 17.0): flag_(k, f, a, z0+gf+1.3)
    return k
# ---------------------------------------------------------------- Castle Arcade: Dutch Renaissance front with a shaped gable
def castle_arcade():
    k = K("castle_arcade"); P = plot("3f62b3"); f = Fr((-210.5,455.1), (-220.4,453.6)); z0 = base(f); L = f.L; m = d = "cs_oldstone"; gf = 4.55; O = []; cor = corridor().intersection(LineString([f(0,0)[:2], f(L,0)[:2]]).buffer(.6)); c = loc_(f, cor) if not cor.is_empty else None; g0, g1 = (c.bounds[0], c.bounds[2]) if c is not None else (3.6, 6.4); print("arcade way in", round(g0,1), round(g1,1), "of", round(L,1)); g0, g1 = max(g0, 2.4), min(g1, L-2.4); X = [.3, L*.27, L*.5, L*.73, L-.3]
    for i in range(4):
        a = (X[i]+X[i+1])/2
        for z, h in ((z0+gf+.75, 2.35), (z0+gf+4.35, 2.05)): o = (a, z, 1.32, h, "seg"); O.append(o); glaze(k, f, o, .22, 2, 1, "window", "white_wood", d, .06); surround(k, f, o, .17, .1, d); rbox(k, f, a-.66, a+.66, z+h*.66-.04, z+h*.66+.04, -.22, -.13, "white_wood")
        rel(k, f, Polygon([(a-.6, z0+gf+3.62), (a+.6, z0+gf+3.62), (a+.45, z0+gf+4.02), (a-.45, z0+gf+4.02)]), 0, .08, d)
    E = z0+11.35; wall(k, f, z0+gf-.05, E, O, m); strg(k, f, z0+gf-.05, .34, .3, d); strg(k, f, z0+gf+3.35, .28, .2, d); cornice(k, f, E, .5, .6, d); top = E+.5
    for x in X:
        for a, b in ((z0+gf+.3, z0+gf+3.35), (z0+gf+3.65, E)): rbox(k, f, x-.22, x+.22, a, b, 0, .16, d); rbox(k, f, x-.29, x+.29, a, a+.28, 0, .22, d); rbox(k, f, x-.3, x+.3, b-.3, b-.12, 0, .26, d); rel(k, f, sbox(x-.1, a+.5, x+.1, b-.55), .16, .2, d)
    c = L/2; Y = [(3.35,0), (3.35,.5), (3.0,.62), (2.72,.95), (2.62,1.35), (2.62,1.75), (2.35,1.85), (2.05,2.15), (1.9,2.6), (1.9,2.85), (1.6,3.0), (1.2,3.35), (1.05,3.9), (1.05,4.1)]; G = Polygon([(c+x, top+y) for x, y in Y]+[(c-x, top+y) for x, y in Y[::-1]]); W = [(c+t*.85, top+.45, 1.0, 1.75, "seg") for t in (-1, 1)]; rel(k, f, G.difference(shapely.union_all([Polygon(opoly(*o)) for o in W])), -.45, 0, m, back=True); e = G.difference(G.buffer(-.22, join_style=2)).difference(sbox(0, top-1, L, top+.2)); rel(k, f, e, -.5, .16, d, back=True)
    for o in W: glaze(k, f, o, .2, 2, 1, "window", "white_wood", d, .06); surround(k, f, o, .14, .09, d)
    for x in (-1.85, 0, 1.85): rbox(k, f, c+x-.16, c+x+.16, top+.1, top+2.5, 0, .16, d)
    strg_ = lambda x, z, h, o: rbox(k, f, c-x, c+x, z, z+h, -.5, o, d); strg_(2.5, top+2.5, .22, .28); strg_(1.75, top+2.85, .12, .22); disc(k, f, c, top+3.5, [(.42,.12),(.42,.02),(.28,.0),(.001,.02)], d, 16); strg_(1.25, top+4.1, .16, .3); rel(k, f, Polygon([(c-1.1, top+4.26), (c+1.1, top+4.26), (c, top+5.15)]), -.5, .2, d, back=True); [k.add([f(c+s*1.15, top+4.2, .24), f(c, top+5.22, .24), f(c, top+5.22, -.55), f(c+s*1.15, top+4.2, -.55)], [(0,1,2,3)[::s]], "lead") for s in (1, -1)]
    for x in (.35, L-.35): q = f(x, 0, -.15); k.stamp(T_pin(d), q[0], q[1], top, f.r)
    for s in (-1, 1): q = f(c+s*2.95, 0, -.15); k.stamp(T_ball(d), q[0], q[1], top+.75)
    # roof behind the gable, and party walls
    q = f(0, 0); D_ = 10.6; R = lambda a, z, o: f(a, z, -o); k.add([R(0, top-.2, .3), R(c, top+3.7, .3), R(c, top+3.7, D_), R(0, top-.2, D_)], [(3,2,1,0)], "slate"); k.add([R(L, top-.2, .3), R(c, top+3.7, .3), R(c, top+3.7, D_), R(L, top-.2, D_)], [(0,1,2,3)], "slate"); k.add([R(0, top-.3, D_), R(L, top-.3, D_), R(c, top+3.7, D_)], [(1,0,2)], "st_red"); rbox(k, f, c-.1, c+.1, top+3.66, top+3.86, -D_, -.4, "st_pot"); shell(k, P, [f], top-.2, "st_red", "slate", .05, arc=corridor())
    for x, o in ((.7, 6), (L-.7, 6)): q = f(x, 0, -o); chimney(k, q[0], q[1], top+.6, f.r+pi/2, 4, "st_yel", 2.6)
    # way in, and a shop on each side
    shop(k, f, .0, g0, z0, gf-.1, ("ca", 1), "sh_grey", "GIFTS", "old", False); shop(k, f, g1, L, z0, gf-.1, ("ca", 2), "sh_plum", "COFFEE", "old", False); rbox(k, f, g0, g1, z0+gf-1.0, z0+gf-.05, -.5, .2, "sh_cream"); words(k, f, "CASTLE ARCADE", (g0+g1)/2, z0+gf-.72, min(3.1, (g1-g0)*.92), "cs_iron", .22)
    e = Fr(f(0,0,-13.4)[:2], f(L,0,-13.4)[:2]); c = (g0+g1)/2+.35; rbox(k, e, c-2.6, c+2.6, z0-.4, z0+7, -.1, 0, "sh_cream"); rbox(k, e, c-1.1, c+1.1, z0, z0+2.9, 0, .04, "st_lit"); bars(k, e, c-1.1, c+1.1, z0, z0+2.9, 4, 3, "sh_wood", .04, .07); [rbox(k, e, c+t-.14, c+t+.14, z0+3.2, z0+3.6, .02, .3, "st_lit") for t in (-1.6, 1.6)]
    for x in (g0+.15, g1-.15): rbox(k, f, x-.15, x+.15, z0-1.5, z0+gf-1.0, -.5, .14, "sh_cream")
    return k
# ---------------------------------------------------------------- numbers 1 and 3: the 1930s copy of the Georgian Angel Hotel (Cadw 13664)
def georgian():
    k = K("georgian"); m = "cs_paint"; P = plot("518e53"); P2 = plot("e145fc"); f1 = Fr((-183.6,460.7), (-191.6,458.9)); f = Fr((-191.6,458.9), (-210.5,455.1)); z0 = min(base(f), base(f1)); L = f.L; gf = 4.45; Z1 = z0+gf; Z2 = z0+9.25; E = z0+11.35; fr = "cs_iron"
    def common_(f, O, U, a0=0, a1=None):
        a1 = a1 or f.L; wall(k, f, z0-1.5, E, O+U, m, a0, a1)
        for z, h, o in ((Z1-.12, .26, .16), (Z2, .24, .14)): rbox(k, f, a0, a1, z, z+h, 0, o, m); rbox(k, f, a0, a1, z+h, z+h+.06, 0, o+.06, m)
        strg(k, f, E, .5, .55, m) if a0 == 0 and a1 == f.L else None; rbox(k, f, a0, a1, z0-1.5, z0+.42, 0, .05, m)
    A = (2.35, 5.15, 14.13, 16.93); c = L/2; O = []; U = []
    for i, a in enumerate(A):
        o = (a, Z1+.55, 1.42, 3.7, "round"); O.append(o); cot(k, f, o, .26, 2, fr, m, .42, 2); surround(k, f, o, .17, .07, m, key=False); o = (a, Z2+.5, 1.1, 1.15, None); O.append(o); glaze(k, f, o, .2, 3, 2, "window", "white_wood", m, .035); rbox(k, f, a-.68, a+.68, o[1]-.12, o[1], 0, .1, m)
        U.append(cshop(k, f, a-1.0, a+1.0, z0, 3.15, fr, ("ge", i), m))
    big = (c, Z1+.2, 3.0, E-Z1-.45, "round"); O.append(big); g = Fr(f(0,0,-.3)[:2], f(L,0,-.3)[:2]); I = opoly(*big); n = len(I); k.add([f(*p, 0) for p in I]+[f(*p, -.3) for p in I], [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], m); w = (c, Z1+.6, 1.35, 2.75, None); r = 1.25; l = (c, big[1]+big[3]-1.5-.02, 2*r, r, "round"); v, t = earcut(Polygon(I).difference(Polygon(opoly(*w))).difference(Polygon(opoly(*l)))); k.add([g(*p) for p in v], t, m); cot(k, g, w, .2, 2, fr, m, .4, 2); surround(k, g, w, .16, .08, m, key=False); glaze(k, g, l, .2, 4, 1, "window", "white_wood", m, .07); rbox(k, g, c-1.5, c+1.5, l[1]-.2, l[1], 0, .16, m); rel(k, f, Polygon(opoly(*big, g=.2)).difference(Polygon(I)).difference(sbox(0, 0, L, Z1+.3)), 0, .09, m)
    dr = (c, z0+.02, 2.1, 3.3, None); O.append(dr); glaze(k, f, dr, .7, 2, 1, "window", fr, m, .09); rbox(k, f, c-1.05, c+1.05, z0+2.35, z0+2.45, -.7, -.58, fr); surround(k, f, dr, .24, .14, m, key=False, sill=False); rbox(k, f, c-1.5, c+1.5, z0+3.62, z0+3.8, 0, .4, m); common_(f, O, U)
    # link bay and the Venetian-window block towards High Street
    L1 = f1.L; b = 5.5; O = []; U = []; a = b/2; big = (a, Z1+.35, 3.6, 4.3, "round"); O.append(big); g = Fr(f1(0,0,-.22)[:2], f1(L1,0,-.22)[:2]); I = opoly(*big); n = len(I); k.add([f1(*p, 0) for p in I]+[f1(*p, -.22) for p in I], [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], m); V = [(a, Z1+.7, 1.3, 3.3, "round"), (a-1.2, Z1+.7, .72, 2.35, None), (a+1.2, Z1+.7, .72, 2.35, None)]; v, t = earcut(Polygon(I).difference(shapely.union_all([Polygon(opoly(*o)) for o in V]))); k.add([g(*p) for p in v], t, m)
    for o in V: cot(k, g, o, .18, 2 if o[2] > 1 else 1, "white_wood", m, .42, 2)
    [rbox(k, g, a+t*.75-.09, a+t*.75+.09, Z1+.7, Z1+3.05, 0, .14, m) for t in (-1, 1)]; [rbox(k, g, a+t*1.2-.5, a+t*1.2+.5, Z1+3.05, Z1+3.25, 0, .18, m) for t in (-1, 1)]; rbox(k, g, a-1.7, a+1.7, Z1+.55, Z1+.7, 0, .16, m); rel(k, f1, Polygon(opoly(*big, g=.18)).difference(Polygon(I)).difference(sbox(-1, 0, L1, Z1+.45)), 0, .08, m)
    for x in (a-1.25, a+1.25): o = (x, Z2+.5, 1.0, 1.1, None); O.append(o); glaze(k, f1, o, .2, 3, 2, "window", "white_wood", m, .035); rbox(k, f1, x-.62, x+.62, o[1]-.12, o[1], 0, .1, m)
    x = (b+L1)/2; o = (x, Z1+.75, 1.05, 2.5, None); O.append(o); cot(k, f1, o, .2, 2, "white_wood", m, .4, 2); surround(k, f1, o, .14, .07, m, key=False); o = (x, Z2+.5, .95, 1.1, None); O.append(o); glaze(k, f1, o, .2, 3, 2, "window", "white_wood", m, .035)
    for i, (p, q) in enumerate(((.4, 1.85), (2.05, 3.45), (3.65, 5.1), (b+.45, L1-.4))): U.append(cshop(k, f1, p, q, z0, 3.15, fr, ("gv", i), m))
    common_(f1, O, U); [rbox(k, f1, x-.2, x+.2, z0+.42, E, 0, .08, m) for x in (.2, b)]; rbox(k, f, 0, .3, z0+.42, E, 0, .08, m)
    T = E+.5
    for q in (f, f1): rbox(k, q, 0, q.L, T, T+.7, -.4, 0, m); rbox(k, q, -.02, q.L+.02, T+.7, T+.82, -.45, .1, m)
    for q, xs in ((f, (.35, L-.35)), (f1, (.35, b))):
        for x in xs: rbox(k, q, x-.35, x+.35, T, T+.98, -.45, .12, m)
    for x in (4.0, 9.64, 15.3): flag_(k, f, x, Z1+.35)
    shell(k, P, [f], T+.7, m); shell(k, P2, [f1], T+.7, m)
    for x, o in ((3, 8), (14, 12)): q = f(x, 0, -o); chimney(k, q[0], q[1], T+.4, f.r, 5, "st_yel", 1.8)
    return k
# ---------------------------------------------------------------- three small rendered houses west of Womanby Street
def houses():
    k = K("houses"); R_1 = ("1ce145", (-276.3,444.5), (-283.2,442.9), D("cs_cream", "cs_cream", [(3.0,"s-"),(2.6,"s")], n=3, gf=3.55, cor=.3, par="wall", pil="ends", shop=["sh_red"], names=["PIZZERIA"], units=1, style="old")); R_2 = ("85d12f", (-270.6,446.0), (-276.3,444.5), D("cs_white", "cs_white", [(3.0,"s"),(2.7,"s")], n=2, gf=3.6, cor=.3, par=None, gab=[(.5,.62,2.1,"dutch",(.7,.7,"full"))], shop=["sh_navy"], names=["BARBERS"], units=1, style="old"))
    for i, p, q, s in (R_1, R_2):
        f = Fr(p, q); z0 = base(f); E, top = front(k, f, s, z0, i); P = plot(i); shell(k, P, [f], top+(.75 if s["par"] else .1), s["w"], "slate", .5 if s["par"] else .05); q = f(.4, 0, -4.5); chimney(k, q[0], q[1], top+.3, f.r+pi/2, 5, "st_red", 2.0)
    P = plot("f69b23"); f = Fr((-264.9,447.5), (-270.6,446.0)); c = Fr((-263.4,446.6), (-264.9,447.5)); s = Fr((-260.9,432.5), (-263.4,446.6)); z0 = base(f); gf = 3.7; m = "cs_pink"; z = z0+gf; E = z0+8.55; O = []
    for j in range(2): oriel(k, f, 2.55, 3.7, z+j*2.2+.75, z+(j+1)*2.2+.7, m, m, j == 0, j == 1, "dark_frame", .75)
    o = (f.L/2, E+.35, .8, 1.05, None); G = Polygon([(0, E-.2), (f.L, E-.2), (f.L/2, E+2.7)]); rel(k, f, G.difference(Polygon(opoly(*o))), -.35, 0, m, back=True); sash(k, f, o, m, m, False); [k.add([f(f.L/2+t*(f.L/2+.2), E-.25, .22), f(f.L/2, E+2.85, .22), f(f.L/2, E+2.85, -14.4), f(f.L/2+t*(f.L/2+.2), E-.25, -14.4)], [(0,1,2,3)[::t]], "slate") for t in (1, -1)]; [rel(k, f, Polygon([(f.L/2+t*(f.L/2+.2), E-.3), (f.L/2+t*(f.L/2-.15), E-.3), (f.L/2, E+2.5), (f.L/2, E+2.85)]), .0, .24, "white_wood") for t in (1, -1)]
    o = (5.05, z+.8, .75, 1.6, None); q = (5.05, z+3.35, .75, 1.4, None); [sash(k, f, w, m, m, False) for w in (o, q)]; wall(k, f, z-.05, E-.2, [o, q], m); wall(k, c, z0-1.5, E-.2, [(c.L/2, z+.8, .7, 1.6, None), (c.L/2, z+3.35, .7, 1.4, None)], m); [sash(k, c, (c.L/2, w, .7, h, None), m, m, False) for w, h in ((z+.8, 1.6), (z+3.35, 1.4))]
    W = [(1.8+i*2.6, z+.8+j*2.6, .85, 1.5, None) for i in range(5) for j in range(2)]+[(1.8+i*2.6, z0+1.0, .95, 1.7, None) for i in range(4)]; wall(k, s, z0-1.5, E-.2, W, m); [sash(k, s, w, m, m, False) for w in W]; strg(k, s, E-.3, .2, .2, "white_wood"); shell(k, P, [f, c, s], E-.2, m, "slate", .05); shop(k, f, 0, f.L, z0, gf, ("h3", 1), "sh_teal", "CAFFI", "old", False)
    for o in (3.4, 10.5): q = f(f.L-.4, 0, -o); chimney(k, q[0], q[1], E+1.3, f.r+pi/2, 4, m, 2.4)
    return k
# ---------------------------------------------------------------- the lodge at the park gate: grey stone, battlements, pointed gateway, turret
def crenel(k, f, z, m, d, h=.95, t=.45, n=None):
    """battlements with a corbel table under them"""
    rbox(k, f, 0, f.L, z, z+.35, -t, .14, m); rbox(k, f, -.02, f.L+.02, z-.14, z, -.1, .2, d); n = n or max(2, round(f.L/1.25)); w = f.L/(n-.45)
    for i in range(int(f.L/.42)): x = .2+i*.42; rbox(k, f, x-.08, x+.08, z-.36, z-.14, 0, .14, d)
    for i in range(n): a, b = i*w, min(i*w+w*.55, f.L); rbox(k, f, a, b, z+.35, z+h, -t, .14, m, False); rbox(k, f, a-.04, b+.04, z+h, z+h+.12, -t-.05, .2, d)
def lodge():
    k = K("lodge"); m, d = "cs_grey", "bath"; ring = lambda *p: shapely.geometry.polygon.orient(Polygon(p)); z0 = float(ground_z(-459, 456.5))+.42
    A = ring((-459.6,457.5), (-451.9,456.8), (-451.6,466.9), (-454.3,467.5), (-459.8,467.5)); B_ = ring((-451.9,456.8), (-444.8,456.1), (-444.7,466.2), (-451.6,466.4)); T = ring((-470.2,457.3), (-468.1,457.2), (-468.0,459.3), (-470.1,459.4))
    def win(f, O, a, z, w=1.25, h=1.55): o = (a, z, w, h, None); O.append(o); glaze(k, f, o, .22, 2, 2, "window", "white_wood", d, .06); surround(k, f, o, .2, .05, d, key=False); rbox(k, f, a-w/2-.35, a+w/2+.35, z+h+.2, z+h+.3, 0, .16, d)
    for Q, H, up in ((A, 6.5, 1), (B_, 3.1, 0), (T, 7.6, 2)):
        for e in edges([c[:2] for c in Q.exterior.coords][:-1]):
            O = []; south = e.n[1] < -.8
            if up == 1 and south:                                              # stone oriel over the pavement
                win(e, O, 1.55, z0+1.1, 1.0, 1.7); a, w = 5.1, 1.9; Pq = [(a-w/2, 0), (a-w/2+.35, .62), (a+w/2-.35, .62), (a+w/2, 0)]; Pt = [e(x, 0, o)[:2] for x, o in Pq]
                for i in range(3): g = Fr(Pt[i], Pt[i+1]); o = (g.L/2, z0+3.85, max(g.L-.36, .3), 1.55, None); wall(k, g, z0+3.0, z0+6.0, [o], d); glaze(k, g, o, .12, 2 if i == 1 else 1, 2, "window", "white_wood", d, .05)
                for i in range(4): s_ = 1-.24*(i+1); k.prism(shapely.geometry.polygon.orient(Polygon([e(a+(x-a)*s_, 0, o*s_)[:2] for x, o in Pq])), z0+3.0-.2*(i+1), z0+3.0-.2*i, d, d, True)
                k.prism(shapely.geometry.polygon.orient(Polygon(Pt)), z0+6.0, z0+6.12, d, "lead")
            elif up == 1: [win(e, O, x, z) for x in np.arange(1.9, e.L-1, 3.2) for z in (z0+1.0, z0+4.0) if e.n[1] < .8]
            elif up == 0 and e.L > 4: [win(e, O, x, z0+1.0, 1.1, 1.4) for x in np.arange(1.8, e.L-1, 2.9)]
            elif up == 2: rbox(k, e, e.L/2-.09, e.L/2+.09, z0+5.3, z0+6.5, 0, .02, "cs_iron")
            wall(k, e, z0-1.6, z0+H, O, m); crenel(k, e, z0+H, m, d, .95 if up else .7); strg(k, e, z0+(5.0 if up == 2 else .5), .16, .12, d)
        k.flat(Q, z0+H+.1, "lead" if up != 1 else "slate")
    c = A.centroid; k.prism(A.buffer(-1.0, join_style=2), z0+6.5, z0+6.7, "slate"); I = shapely.geometry.polygon.orient(A.buffer(-1.0, join_style=2), 1.0); [k.add([(e(0,0)[0], e(0,0)[1], z0+6.7), (e(e.L,0)[0], e(e.L,0)[1], z0+6.7), (e(e.L*.72,0,-1.7)[0], e(e.L*.72,0,-1.7)[1], z0+7.9), (e(e.L*.28,0,-1.7)[0], e(e.L*.28,0,-1.7)[1], z0+7.9)], [(0,1,2,3)], "slate") for e in edges([q[:2] for q in I.exterior.coords][:-1])]; k.flat(A.buffer(-2.4, join_style=2), z0+7.9, "lead")
    for x, y in ((-458.7, 461.5), (-453.0, 462.5)): chimney(k, x, y, z0+7.6, 1.5, 2, "bath", 1.7)
    g = Fr((-468.1,457.6), (-459.6,457.6)); a = 4.5; R = sbox(0, z0-1.6, g.L, z0+5.1); o = (a, z0-1.6, 3.5, 5.7, "pt"); rel(k, g, R.difference(Polygon(opoly(*o))), -1.5, 0, m, back=True)
    for f_, s_ in ((g, 1),): G = Polygon(opoly(*o, g=.34)).difference(Polygon(opoly(*o))).difference(sbox(-9, z0-9, 99, z0-.2)); rel(k, f_, G, -.05, .1, d)
    crenel(k, g, z0+5.1, m, d, .8); k.add([g(0, z0+5.1, -1.5), g(g.L, z0+5.1, -1.5), g(g.L, z0+5.1, 0), g(0, z0+5.1, 0)], [(3,2,1,0)], "lead")
    for x in (a-1.7, a+.05): [rbox(k, g, x+.12+i*.26, x+.17+i*.26, z0-.2, z0+3.3-abs(x+i*.26-a+.1)*.6, -.9, -.84, "cs_iron") for i in range(7)]; [rbox(k, g, x, x+1.65, z, z+.07, -.92, -.82, "cs_iron") for z in (z0+.2, z0+1.5)]
    return k
def shelter():
    """the bus stop in front of the hotel: glass on three sides, open to the road"""
    k = K("shelter"); f = Fr((-301.3,443.5), (-306.9,442.9)); L = f.L; z = float(ground_z(-304, 442.5))+.38; c = "shelter"
    rbox(k, f, -.15, L+.15, z+2.45, z+2.6, -1.75, .25, c); rbox(k, f, -.15, L+.15, z+2.28, z+2.45, .1, .25, c)
    for x in (.05, L/3, 2*L/3, L-.05): rbox(k, f, x-.04, x+.04, z-.5, z+2.45, -1.6, -1.52, c)
    for x in (.05, L-.05): rbox(k, f, x-.04, x+.04, z-.5, z+2.45, -.5, -.42, c); [k.add([f(x, z+.25, -.46), f(x, z+.25, -1.56), f(x, z+2.3, -1.56), f(x, z+2.3, -.46)], [q], "st_clear") for q in ((0,1,2,3), (3,2,1,0))]
    [k.add([f(0, z+.25, -1.56), f(L, z+.25, -1.56), f(L, z+2.3, -1.56), f(0, z+2.3, -1.56)], [q], "st_clear") for q in ((0,1,2,3), (3,2,1,0))]; rbox(k, f, .5, L-1.6, z+.45, z+.52, -1.45, -1.1, "galv"); [rbox(k, f, x-.03, x+.03, z-.4, z+.45, -1.32, -1.24, "galv") for x in (.9, L-2.0)]
    rbox(k, f, L-1.3, L-.15, z+.5, z+2.2, -1.5, -1.4, "d_5"); q = f(-1.2, 0, .1); k.frustum(q[0], q[1], z-.4, z+3.0, .04, .04, "galv", 8); rbox(k, f, -1.45, -.95, z+2.4, z+3.0, .07, .12, "sh_blue"); words(k, f, "BUS", -1.2, z+2.62, .36, "sh_letter", .14); return k
def dump(ks, out):
    R = {}
    for k in ks:
        V = k.arr() if hasattr(k, "arr") else np.array(k.v)
        for fc, mi in zip(k.f, k.m):
            t = R.setdefault((k.name, k.mats[mi]), [])
            for i in range(1, len(fc)-1): t.append((fc[0], fc[i], fc[i+1]))
        for q in [q for q in R if q[0] == k.name]: R[q] = V[np.array(R[q])]
    np.savez(out, **{f"new|{a}|{b}": v.astype("f4") for (a, b), v in R.items()}); by = {}
    for (a, b), v in R.items(): by[a] = by.get(a, 0)+len(v)
    print(by, "materials", sorted({b for _, b in R})); return R
if __name__ == "__main__":
    dump([dempseys(), number13(), bar(), castle_arcade(), georgian(), houses(), lodge(), shelter()], f"{WORK}/cs_new1.npz"); C = json.load(open(f"{WORK}/cs_lm.npz.json")); C.update({k: [common.srgb(c) for c in v] for k, v in COL3.items()}); json.dump(C, open(f"{WORK}/cs_new1.npz.json", "w"))
