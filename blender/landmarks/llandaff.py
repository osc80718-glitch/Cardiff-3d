"""Llandaff Cathedral and its close. Footprints/orientation: OSM via Overture. Heights are estimates unless noted (spire ~59 m published).
The church is built in its own frame: u = along the nave from the west front (east positive), v = towards the north side, then turned into place."""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from shapely.ops import unary_union
from shapely.geometry import Point, LineString

# ---- frame of the church (fitted to the footprint, see module docstring) ----
TH = math.radians(-12.45); E = np.array([math.cos(TH), math.sin(TH)]); N = np.array([-E[1], E[0]])
_o = math.radians(-13.65); ORG = np.array([-2796.4, 2091.2]) + np.array([-math.sin(_o), math.cos(_o)]) * -0.35
F = 19.45         # church floor / west door sill, m AOD (laser survey outside the door)
def W2(u, v): p = ORG + E*u + N*v; return float(p[0]), float(p[1])

# ---- colours ----
def _masonry(name, rgb, w, h, lo, hi, warm=.0, mortar=.010):
    """ashlar material re-sized to the smaller, uneven, weather-blotched blocks of the real walls"""
    import bpy
    if bpy.data.materials.get(name): return
    m = mat(name, rgb, .92, kind="ashlar"); nt = m.node_tree; base = np.array([srgb(c) for c in rgb])
    for n in nt.nodes:
        if n.type == "TEX_BRICK":
            q = n.inputs; q["Brick Width"].default_value = w; q["Row Height"].default_value = h; q["Mortar Size"].default_value = mortar; n.offset = .43
            q["Color1"].default_value = (*np.minimum(base*hi*np.array([1+warm, 1, 1-warm]), 1), 1); q["Color2"].default_value = (*(base*lo), 1); q["Mortar"].default_value = (*(base*.72), 1)
            # blotches of lichen and soot over the courses
            tn = nt.nodes.new("ShaderNodeTexNoise"); tn.inputs["Scale"].default_value = .55; tn.inputs["Detail"].default_value = 8; tn.inputs["Roughness"].default_value = .68
            g = nt.nodes.new("ShaderNodeNewGeometry"); nt.links.new(g.outputs["Position"], tn.inputs["Vector"]); r = nt.nodes.new("ShaderNodeMapRange")
            for i, v in ((1, .34), (2, .68), (3, .74), (4, 1.16)): r.inputs[i].default_value = v
            nt.links.new(tn.outputs[0], r.inputs[0]); sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; to = [l.to_socket for l in n.outputs["Color"].links]
            for t in to: nt.links.new(sc.outputs[0], t)
            nt.links.new(n.outputs["Color"], sc.inputs[0]); nt.links.new(r.outputs[0], sc.inputs["Scale"])
def _mats():
    _masonry("ll_stone", (156,149,133), .52, .235, .80, 1.10, .04); _masonry("ll_spire", (160,153,137), .62, .30, .88, 1.05, .02, .007)
    mat("ll_rubble",(134,128,114),.92,kind="rubble")
    mat("ll_dress",(168,161,144),.85,kind="plain"); mat("ll_dress_dk",(136,129,113),.9,kind="plain"); mat("ll_paving",(150,144,132),.9,kind="slabs")
    mat("ll_glass",(38,43,50),.22,.0,kind="plain"); mat("ll_lead",(122,125,126),.6,.15,kind="ribs"); mat("ll_ironblack",(28,29,30),.6,.4)
    mat("ll_pebble",(148,140,126),.95,kind="render"); mat("ll_oak",(72,56,42),.75,kind="boards"); mat("ll_louvre",(84,82,78),.85)
    mat("ll_gr1",(140,136,126),.92); mat("ll_gr2",(108,106,102),.9); mat("ll_gr3",(160,152,136),.92); mat("ll_gr4",(84,84,86),.7); mat("ll_marble",(172,170,163),.7)
    mat("ll_lichen",(134,132,104),.95); mat("ll_tuft",(92,108,60),.95,kind="leaf"); mat("ll_tile",(98,72,60),.88,kind="slate")

# ---- helpers ----
class Loc(MB):
    def finish(s, col, smooth=False):
        if s.v:
            a = np.asarray(s.v); xy = ORG + a[:, :1]*E + a[:, 1:2]*N; s.v = [tuple(p) for p in np.column_stack([xy, a[:, 2]+F])]
        return MB.finish(s, col, smooth)
    def octa(s, x, y, z, r, m, h=None):
        h = h or r
        s.add([(x+r,y,z),(x,y+r,z),(x-r,y,z),(x,y-r,z),(x,y,z+h),(x,y,z-h)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)],m)

def arch(cx, z0, w, spring, k=1.0, n=7):
    """outline (CCW) of an arched opening: k=.5 round, 1 equilateral, >1 lancet, <1 drop arch"""
    r = k*w; h = math.sqrt(max(r*r-(r-w/2)**2, 1e-9)); c = cx+w/2-r; a1 = math.atan2(h, r-w/2)
    R = [(c+r*math.cos(a1*i/n), spring+r*math.sin(a1*i/n)) for i in range(n+1)]
    return [(cx-w/2, z0), (cx+w/2, z0)] + R + [(2*cx-x, z) for x, z in R[:-1][::-1]]
def arch_h(w, k): r = k*w; return math.sqrt(max(r*r-(r-w/2)**2, 0))

class Face:
    """vertical plane from A to B (outside on the right-hand side): x along it, z up, d outwards"""
    def __init__(s, mb, A, B):
        s.mb = mb; s.A = np.array(A, float); B = np.array(B, float); s.L = float(np.linalg.norm(B-s.A)); s.t = (B-s.A)/s.L; s.n = np.array([s.t[1], -s.t[0]])
    def P(s, x, z, d=0.0): p = s.A+s.t*x+s.n*d; return (p[0], p[1], z)
    def skin(s, g, d, m, flip=False):
        for p in polys(g):
            if p.area < 1e-5: continue
            v, t = earcut(p); s.mb.add([s.P(x, z, d) for x, z in v], t[:, ::-1] if flip else t, m)
    def rims(s, g, d0, d1, m, holes_only=False):
        for p in polys(g):
            p = shapely.geometry.polygon.orient(p, 1.0)
            for r in ([] if holes_only else [p.exterior])+list(p.interiors):
                a = list(r.coords)[:-1]; n = len(a)
                s.mb.add([s.P(x, z, d0) for x, z in a]+[s.P(x, z, d1) for x, z in a], [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], m)
    def plate(s, g, d0, d1, m, back=False):
        s.rims(g, d0, d1, m); s.skin(g, d1, m)
        if back: s.skin(g, d0, m, True)
    def loft(s, a, da, b, db, m):
        """splay between two opening outlines with equal vertex counts, seen from outside (opening faces inwards)"""
        n = len(a); s.mb.add([s.P(x, z, da) for x, z in a]+[s.P(x, z, db) for x, z in b], [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], m)
    def wall(s, outline, wins, m):
        """outline (polygon or (z0,z1)) with the outer openings of wins cut out"""
        if isinstance(outline, tuple): outline = sbox(0, outline[0], s.L, outline[1])
        if wins: outline = outline.difference(unary_union([Polygon(w["outer"]) for w in wins]))
        s.skin(outline, 0, m)
        for w in wins: s.window(w)
    def window(s, w):
        """splayed, moulded reveal in two orders, tracery, glass or louvres, hood mould and shafts"""
        dep = w["depth"]; m = w["m"]; k = w["k"]; cx, z0, ww, sp = w["cx"], w["z0"], w["w"], w["sp"]; sy = w["splay"]
        def ar(f, dz=1.0): e = sy*f; return arch(cx, z0-e*dz, ww+2*e, sp, k, w["n"])
        a0, a1, a2, a3 = w["outer"], ar(.62), ar(.34), ar(0)
        s.loft(a0, 0, a1, -dep*.38, m); s.loft(a1, -dep*.38, a2, -dep*.42, m); s.loft(a2, -dep*.42, a3, -dep, m)
        op = Polygon(a3)
        if w["fill"] == "louvre":
            s.skin(op, -dep-.25, "ll_ironblack"); top = sp+arch_h(ww, k); z = z0+.15
            while z < top-.2:
                hw = ww/2 if z < sp else max(0, ww/2*(1-((z-sp)/(top-sp))**1.7))
                if hw > .12: s.mb.quad(s.P(cx-hw, z, -dep+.12), s.P(cx+hw, z, -dep+.12), s.P(cx+hw, z+.24, -dep-.12), s.P(cx-hw, z+.24, -dep-.12), "ll_louvre")
                z += .34
        elif w["fill"] == "blind": s.skin(op, -dep, w["mw"])
        elif w["fill"] == "door":
            s.skin(op, -dep, "ll_oak")
            for x in np.linspace(cx-ww/2, cx+ww/2, 7)[1:-1]: s.plate(sbox(x-.025, z0, x+.025, sp), -dep, -dep+.03, "ll_oak")
            for zz in (z0+.5, z0+1.7): s.plate(sbox(cx-ww/2+.05, zz, cx+ww/2-.05, zz+.09), -dep, -dep+.045, "ll_ironblack")
            s.plate(sbox(cx-.05, z0, cx+.05, sp), -dep, -dep+.08, "ll_oak")
        else: s.skin(op, -dep, "ll_glass")
        nl = w["lights"]
        if nl >= 1 and w["fill"] in ("glass", "louvre"):
            t = .10 if ww < 2 else .13; inner = op.buffer(-t*.7, join_style=2); holes = []
            if nl > 1:
                lw = (ww-t*(nl+1)*1.0)/nl; k2 = max(k, .85)
                for i in range(nl):
                    x = cx-ww/2+t+lw/2+i*(lw+t); mid = 1-abs((i-(nl-1)/2)/((nl-1)/2 or 1))
                    zs = sp-lw*.55+(mid*lw*.75 if nl > 2 else 0); holes.append(Polygon(arch(x, z0+t, lw, zs, k2, 5)))
                L = unary_union(holes); H = arch_h(ww, k)
                if nl == 2: ct = [(cx, sp+H*.42, ww*.17)]
                elif nl == 3: ct = [(cx-ww*.17, sp+H*.34, ww*.115), (cx+ww*.17, sp+H*.34, ww*.115), (cx, sp+H*.70, ww*.075)]
                else: ct = [(cx, sp+H*.60, ww*.13), (cx-ww*.21, sp+H*.34, ww*.10), (cx+ww*.21, sp+H*.34, ww*.10)]
                for x, z, r in ct:    # quatrefoils
                    q = unary_union([Point(x+r*.5*c, z+r*.5*c2).buffer(r*.56, 4) for c, c2 in ((1,0),(-1,0),(0,1),(0,-1))]); holes.append(q.difference(L.buffer(t*.7)))
                tr = op.difference(unary_union(holes).intersection(inner))
            else: tr = op.difference(inner)
            s.plate(tr, -dep, -dep+.16, w["mt"])
            if w["fill"] == "glass":      # iron saddle bars in front of the leaded lights
                z = z0+.55
                while z < sp-.1: s.plate(sbox(cx-ww/2+.05, z-.013, cx+ww/2-.05, z+.013), -dep, -dep+.05, "ll_ironblack"); z += .55
        if w["hood"]:
            o = Polygon(arch(cx, z0, ww+2*sy+.36, sp, k, w["n"])).difference(Polygon(arch(cx, z0-1, ww+2*sy+.06, sp, k, w["n"]))); o = o.intersection(sbox(cx-9, sp-.12, cx+9, sp+30))
            s.plate(o, 0, .13, w["mt"])
            for sg in (-1, 1): x = cx+sg*(ww/2+sy+.105); s.plate(sbox(x-.13, sp-.36, x+.13, sp-.1), 0, .17, w["mt"])
        if w["shafts"]:
            for sg in (-1, 1):
                x = cx+sg*(ww/2+sy*.80); q = s.P(x, 0, -dep*.16); r = .055+.02*(ww > 1.4)
                s.mb.beam((q[0], q[1], z0-sy*.6), (q[0], q[1], sp-.2), r, w["mt"], 8); s.mb.frustum(q[0], q[1], sp-.24, sp+.02, r*1.1, r*2.3, w["mt"], 8); s.mb.frustum(q[0], q[1], z0-sy*.6, z0-sy*.6+.16, r*2, r*1.2, w["mt"], 8)
def win(cx, z0, w, sp, k=1.0, lights=1, depth=.55, splay=.28, hood=True, shafts=False, fill="glass", m="ll_dress", mt="ll_dress", mw="ll_stone", n=7):
    d = dict(cx=cx, z0=z0, w=w, sp=sp, k=k, lights=lights, depth=depth, splay=splay, hood=hood, shafts=shafts, fill=fill, m=m, mt=mt, mw=mw, n=n)
    d["outer"] = arch(cx, z0-splay*(0 if fill == "door" else 1), w+2*splay, sp, k, n); return d

def boxfaces(mb, u0, u1, v0, v1):
    return {"W": Face(mb, (u0,v1), (u0,v0)), "S": Face(mb, (u0,v0), (u1,v0)), "E": Face(mb, (u1,v0), (u1,v1)), "N": Face(mb, (u1,v1), (u0,v1))}
def offs(pts, d, closed=True):
    """mitred offset of a CCW outline (or open path, outside on the right)"""
    a = np.asarray(pts, float); n = len(a); out = []
    for i in range(n):
        p = a[i]; e1 = p-a[i-1] if (closed or i > 0) else a[i+1]-p; e2 = a[(i+1) % n]-p if (closed or i < n-1) else e1
        n1 = np.array([e1[1], -e1[0]])/np.hypot(*e1); n2 = np.array([e2[1], -e2[0]])/np.hypot(*e2); b = n1+n2; b /= max(b@n1, .25); out.append(p+b*d)
    return np.array(out)
def mould(mb, pts, prof, m, closed=True):
    """run a moulding profile [(out,z)] (listed bottom to top) along an outline"""
    R = [offs(pts, d, closed) for d, _ in prof]; n = len(pts); V = [(p[0], p[1], z) for r, (_, z) in zip(R, prof) for p in r]; g = n if closed else n-1
    mb.add(V, [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(len(prof)-1) for i in range(g)], m)
    if not closed:
        k = len(prof); mb.add([V[j*n] for j in range(k)], [tuple(range(k))[::-1]], m); mb.add([V[j*n+n-1] for j in range(k)], [tuple(range(k))], m)
def string(mb, pts, z, m="ll_dress", p=.14, h=.26, closed=True): mould(mb, pts, [(-.02, z), (p*.55, z+.02), (p, z+h*.35), (p, z+h*.55), (-.02, z+h*1.15)], m, closed)
def plinth(mb, pts, closed=True, big=False):
    """battered base: coursed stone below, two dressed chamfers above"""
    if big: mould(mb, pts, [(0, -4.5), (.36, -4.5), (.36, .6)], "ll_stone", closed); mould(mb, pts, [(.36, .6), (.26, .8), (.14, .95)], "ll_dress", closed); mould(mb, pts, [(.14, .95), (.14, 1.35)], "ll_stone", closed); mould(mb, pts, [(.14, 1.35), (0, 1.5)], "ll_dress", closed)
    else: mould(mb, pts, [(0, -4.5), (.32, -4.5), (.32, .35)], "ll_stone", closed); mould(mb, pts, [(.32, .35), (.24, .5), (.12, .62)], "ll_dress", closed); mould(mb, pts, [(.12, .62), (.12, .95)], "ll_stone", closed); mould(mb, pts, [(.12, .95), (0, 1.1)], "ll_dress", closed)
def rc(u0, u1, v0, v1): return [(u0,v0), (u1,v0), (u1,v1), (u0,v1)]

def buttress(mb, P, nrm, w, z0, stages, m="ll_stone", mc="ll_dress", gab=False):
    """stages [(projection, top z)] from the bottom; each ends in a weathered set-off with a projecting drip"""
    nrm = np.array(nrm, float); P = np.array(P, float); f = Face(mb, P, P+nrm); z = z0
    for i, (p, zt) in enumerate(stages):
        q = stages[i+1][0] if i+1 < len(stages) else -.02; rise = (p-q)*1.25; wi = w*(1-.06*i)
        f.plate(Polygon([(-.1, z), (p, z), (p, zt), (-.1, zt)]), -wi/2, wi/2, m, True)
        f.plate(Polygon([(-.1, zt-.02), (p+.07, zt-.02), (p+.07, zt+.09), (q, zt+.09+rise), (-.1, zt+.09+rise)]), -wi/2-.06, wi/2+.06, mc, True)
        z = zt+.05
def crockets(mb, p, q, n, r, m, out):
    p, q = np.array(p, float), np.array(q, float)
    for i in range(n):
        a = p+(q-p)*((i+.6)/n); s = r*(1.15-.5*i/n); mb.octa(a[0]+out[0]*s*.7, a[1]+out[1]*s*.7, a[2], s, m, s*1.25)
def pinnacle(mb, x, y, z0, w, hs, hp, m="ll_dress", rot=0.0, nc=6, panel=True):
    """square shaft with sunk panels, gablets, crocketed spirelet and finial"""
    c, s = math.cos(rot), math.sin(rot); R = lambda a, b: (x+a*c-b*s, y+a*s+b*c); mb.box(x, y, z0, w, w, hs, m, rot); h = w/2
    mould(mb, [R(-h,-h), R(h,-h), R(h,h), R(-h,h)], [(0, z0+hs-.02), (.09, z0+hs+.05), (.09, z0+hs+.13), (0, z0+hs+.18)], m)
    P4 = [R(-h,-h), R(h,-h), R(h,h), R(-h,h)]
    for i in range(4):
        f = Face(mb, P4[i], P4[(i+1) % 4])
        if panel and hs > w*1.2:
            b = Polygon(arch(w/2, z0+.18, w*.52, z0+hs-w*.75, .9, 3)); f.skin(b, .004, "ll_dress_dk"); f.plate(sbox(w*.08, z0+.05, w*.92, z0+hs-.05).difference(b), 0, .05, m)
        f.plate(Polygon([(-.03, z0+hs+.1), (w+.03, z0+hs+.1), (w/2, z0+hs+.1+w*1.05)]), -w*.3, .1, m); q = f.P(w/2, z0+hs+.14+w*1.1, .05); mb.octa(*q, w*.09, m, w*.14)
    mb.frustum(x, y, z0+hs+.1, z0+hs+hp, w*.66, .035, m, 4, rot+math.pi/4)
    for i in range(4):
        a = rot+math.pi/4+i*math.pi/2; o = (math.cos(a), math.sin(a)); crockets(mb, (x+o[0]*w*.64, y+o[1]*w*.64, z0+hs+.25), (x+o[0]*.04, y+o[1]*.04, z0+hs+hp), nc, w*.13, m, o)
    mb.octa(x, y, z0+hs+hp+.06, w*.17, m, w*.22); mb.octa(x, y, z0+hs+hp+w*.35, w*.09, m, w*.2)
def rake(face, half, z0, z1, m="ll_dress", cx=None, d0=-.45, d1=.12, w=.30, kneel=True):
    """gable coping along both slopes, with kneelers and an apex cross base"""
    cx = face.L/2 if cx is None else cx; sl = math.hypot(half, z1-z0); nx, nz = (z1-z0)/sl, half/sl
    for sg in (-1, 1): face.plate(Polygon([(cx+sg*half, z0-.05), (cx+sg*(half+nx*w), z0-.05+nz*w), (cx+sg*nx*w*.0, z1+w*1.35), (cx, z1)]).buffer(0), d0, d1, m, True)
    if kneel:
        for sg in (-1, 1): x = cx+sg*half; face.plate(sbox(min(x, x+sg*w*1.1), z0-.55, max(x, x+sg*w*1.1), z0+.12), d0, d1+.04, m, True)
def cross(mb, x, y, z, h, m="ll_dress", ax=(0, 1)):
    r = h*.075; mb.box(x, y, z, r*2.6, r*2.6, h*.18, m); mb.beam((x, y, z), (x, y, z+h), r, m, 8); a = np.array(ax)*h*.27; zc = z+h*.68
    mb.beam((x-a[0], y-a[1], zc), (x+a[0], y+a[1], zc), r, m, 8)
    P = [(x+ax[0]*math.cos(t)*h*.19, y+ax[1]*math.cos(t)*h*.19, zc+math.sin(t)*h*.19) for t in np.linspace(0, 2*math.pi, 13)]
    for i in range(12): mb.beam(P[i], P[i+1], r*.6, m, 5)
def corbels(mb, A, B, z, step=.62, m="ll_dress", s=.2):
    f = Face(mb, A, B); n = max(1, int(f.L/step))
    for i in range(n): x = (i+.5)*f.L/n; f.plate(sbox(x-s*.45, z-s, x+s*.45, z), -.02, s*.95, m)

# ================= the church =================
HV = 4.8; HA = 11.2; EA = 14.0; RG = 20.9; UE = 60.0; UA = 69.0; US = 80.2   # clerestory/aisle half widths, eaves, ridge, high east gable, aisle end, Lady Chapel end
BAY = (UA-8.6)/11
CH = (45.6, 54.7, -20.9, -11.2)          # chapter house plan
DC = (17.2, 25.1, 11.0, 23.8)            # David (Welch Regiment) chapel plan, apse beyond

def nave(col):
    m = Loc("llandaff_nave"); S = "ll_stone"; D = "ll_dress"
    # high walls and clerestory: paired lancets in each bay
    for sg in (-1, 1):
        A, B = ((8.0, -HV), (UE, -HV)) if sg < 0 else ((UE, HV), (8.0, HV)); f = Face(m, A, B); w = []
        for i in range(10):
            uc = 8.6+BAY*(i+.5)
            if uc > UE-1.5: break
            x = uc-8.0 if sg < 0 else UE-uc
            w += [win(x-.78, 10.55, .72, 12.35, 1.25, 1, .5, .2, shafts=False), win(x+.78, 10.55, .72, 12.35, 1.25, 1, .5, .2)]
        f.wall((7.4, EA), w, S); string(m, [A, B], 10.0, D, .1, .2, False); corbels(m, A, B, EA-.12)
        mould(m, [A, B], [(0, EA-.14), (.24, EA-.1), (.28, EA+.02), (.28, EA+.1), (-.1, EA+.2)], D, False)
        for i in range(1, 10):      # flat pilaster buttresses and downpipes
            u = 8.6+BAY*i
            if u < UE-.5: buttress(m, (u, sg*HV), (0, sg), .62, 8.6, [(.28, 12.9)])
        for u in (8.6+BAY*2.12, 8.6+BAY*5.12, 8.6+BAY*8.12):
            y = sg*(HV+.13); m.beam((u, y, 9.0), (u, y, EA-.3), .055, "ll_ironblack", 6); m.box(u, y, EA-.42, .3, .24, .26, "ll_ironblack")
    # main roof with a slight ragged ridge of stone tiles
    o = .42; k = (RG-EA)/HV
    for sg in (-1, 1):
        q = [(.7, sg*(HV+o), EA+.16-o*k*.55), (UE-.35, sg*(HV+o), EA+.16-o*k*.55), (UE-.35, 0, RG), (.7, 0, RG)]
        m.quad(*(q if sg < 0 else q[::-1]), "slate"); m.quad(*[(a, b, c-.12) for a, b, c in (q[::-1] if sg < 0 else q)], "ll_oak")
        m.quad((.7, sg*(HV+o), EA+.04-o*k*.55), (UE-.35, sg*(HV+o), EA+.04-o*k*.55), (UE-.35, sg*(HV+o), EA+.16-o*k*.55), (.7, sg*(HV+o), EA+.16-o*k*.55), "slate")
        m.beam((.9, sg*(HV+o+.03), EA-.12), (UE-.4, sg*(HV+o+.03), EA-.12), .075, "ll_ironblack", 6)      # gutter
    for i in range(98): u = .9+i*.6; m.prism(rect(u+.29, 0, .57, .34), RG-.14, RG+.09+.012*((i*7) % 3), "ll_dress_dk")
    # west gable: Early English
    w = Face(m, (.25, 4.75), (.25, -4.75)); c = 4.75; z = EA
    wins = [win(c, 0, 2.3, 2.35, .5, 1, 1.15, .75, hood=True, shafts=True, fill="door", n=10)]
    wins += [win(c+x, 7.0, 1.35, 11.0, 1.05, 1, .8, .34, shafts=True) for x in (-2.55, 0, 2.55)]
    wins += [win(c, 14.7, .85, 16.7, 1.2, 1, .6, .2, shafts=True, n=5)]
    wins += [win(c+sg*1.32, 14.7, .72, 15.9, 1.2, 1, .28, .14, fill="blind", n=5) for sg in (-1, 1)]+[win(c+sg*2.42, 14.7, .62, 14.95, 1.2, 1, .28, .12, fill="blind", n=5) for sg in (-1, 1)]
    apex = RG+.35; w.wall(Polygon([(0, -5), (9.5, -5), (9.5, EA), (c, apex), (0, EA)]), wins, S)
    for r in (1.95, 2.25, 2.55):     # recessed orders of the round doorway
        ring = Polygon(arch(c, 0, 2*r-.1, 2.35, .5, 14)).difference(Polygon(arch(c, -1, 2*r-.42, 2.35, .5, 14))).intersection(sbox(0, 2.3, 9.5, 9)); w.plate(ring, 0, .06+.07*(r-1.95)/.3, D)
    m.box(-.35, 0, -.35, 1.6, 4.2, .33, D); m.box(-1.2, 0, -.62, 1.6, 5.0, .33, D)
    for zz in (6.15, 13.55): string(m, [(.25, 4.75), (.25, -4.75)], zz, D, .16, .3, False)
    rake(w, 4.75, EA, apex, d0=-.7); cross(m, .55, 0, apex+.42, 2.0)
    for r, zz in ((.62, 18.35),):     # Majesty niche in the gable head
        v = [(c+.38*math.sin(t)*abs(math.cos(t*.5))**.3, zz+r*-math.cos(t)) for t in np.linspace(0, 2*math.pi, 17)[:-1]]; vp = Polygon(v); w.skin(vp, .012, "ll_dress_dk"); w.plate(vp.buffer(.13).difference(vp), 0, .12, D)
        q = w.P(c, 0, .1); m.frustum(q[0], q[1], zz-.45, zz+.1, .2, .14, D, 8); m.octa(q[0], q[1], zz+.22, .12, D, .15)
    # high east gable over the Lady Chapel roof
    e = Face(m, (UE, -HV), (UE, HV)); e.wall(Polygon([(0, 7.4), (2*HV, 7.4), (2*HV, EA), (HV, apex), (0, EA)]), [win(HV+x, 14.9, .8, 16.4+(.7 if x == 0 else 0), 1.2, 1, .5, .2) for x in (-1.3, 0, 1.3)], S)
    rake(e, HV, EA, apex, d0=-.5); cross(m, UE-.2, 0, apex+.42, 1.7); string(m, [(UE, -HV), (UE, HV)], 14.2, D, .12, .24, False)
    m.finish(col)

def aisle_bay_wins(sg):
    out = []
    for i in range(11):
        uc = 8.6+BAY*(i+.5)
        if sg > 0 and 12.3 < uc < 25.6: continue
        if sg < 0 and CH[0]-1.4 < uc < CH[1]+1.4: continue
        out.append((i, uc))
    return out
def aisles(col):
    m = Loc("llandaff_aisles"); S = "ll_stone"; D = "ll_dress"
    for sg in (-1, 1):
        A, B = ((8.0, -HA), (UA, -HA)) if sg < 0 else ((UA, HA), (8.0, HA)); f = Face(m, A, B); w = []; X = lambda u: u-8.0 if sg < 0 else UA-u
        for i, uc in aisle_bay_wins(sg):
            if sg < 0 and i == 1: w.append(win(X(uc), .15, 1.5, 2.3, .5, 1, .9, .55, fill="door", shafts=True, n=9)); continue      # Norman south door
            w.append(win(X(uc), 2.0, 2.35 if i else 2.1, 4.1, .82, 3 if i % 3 else 2, .6, .26))
        f.wall((-4.5, 7.15), w, S)
        if sg < 0:
            x = X(8.6+BAY*1.5)
            for r in (1.62, 1.86):
                ring = Polygon(arch(x, 0, 2*r, 2.3, .5, 14)).difference(Polygon(arch(x, -1, 2*r-.3, 2.3, .5, 14))).intersection(sbox(0, 2.3, 99, 9)); f.plate(ring, 0, .1+(r-1.6)*.3, D)
        run = [A, B]; gapd = 8.6+BAY*1.5
        for r in ([[A, (gapd-1.42, -HA)], [(gapd+1.42, -HA), B]] if sg < 0 else [run]): plinth(m, r, False); string(m, r, 1.72, D, .1, .2, False)
        if sg < 0:
            for q in range(6): m.box(gapd, -HA-.55-.32*q-.0, -4.0, 2.9+.36*q*.0, 1.1, 4.1-.17*q, "ll_dress_dk")
        string(m, run, 6.0, D, .14, .26, False)
        mould(m, run, [(0, 7.0), (.13, 7.03), (.13, 7.16), (-.12, 7.27), (-.42, 7.16), (-.42, 6.3)], D, False)        # parapet coping
        for u in np.arange(9.4, UA-.4, 2.75):      # head stops along the parapet string
            if (sg > 0 and 12.4 < u < 25.4) or (sg < 0 and CH[0] < u < CH[1]): continue
            q = f.P(X(u), 5.95, .1); m.octa(*q, .15, D, .2)
        for i in range(12):
            u = 8.6+BAY*i+(.0 if i else .5)
            if (sg > 0 and 12.0 < u < 25.6) or (sg < 0 and CH[0]-.3 < u < CH[1]+.3): continue
            buttress(m, (u, sg*HA), (0, sg), .85, -4.5, [(1.45, 1.1), (1.2, 3.6), (.75, 5.7)])
        # lead roof, lower beside the Lady Chapel
        for u0, u1, zt in ((8.0, UE, 9.25), (UE, UA-.3, 8.35)):
            q = [(u0, sg*(HA-.42), 6.55), (u1, sg*(HA-.42), 6.55), (u1, sg*4.7, zt), (u0, sg*4.7, zt)]; m.quad(*(q if sg < 0 else q[::-1]), "ll_lead")
            for u in np.arange(u0+.4, u1, .8): m.beam((u, sg*(HA-.42), 6.57), (u, sg*4.72, zt+.02), .035, "ll_lead", 4)
        t = [(UE+.02, sg*(HA-.42), 6.5), (UE+.02, sg*4.6, 8.3), (UE+.02, sg*4.6, 9.3)]; m.add(t, [(0, 1, 2) if sg > 0 else (0, 2, 1)], "ll_dress_dk")      # step between the two roof slopes
        # east end of the aisle
        g = Face(m, (UA, -HA), (UA, -4.0)) if sg < 0 else Face(m, (UA, 4.0), (UA, HA)); L = g.L; zc = [7.15, 8.75] if sg < 0 else [8.75, 7.15]
        g.wall(Polygon([(0, -4.5), (L, -4.5), (L, zc[1]), (0, zc[0])]), [win(L/2+(-.3 if sg < 0 else .3), 2.2, 2.2, 4.3, .85, 3, .6, .26)], S)
        g.plate(Polygon([(0, zc[0]-.05), (L, zc[1]-.05), (L, zc[1]+.2), (0, zc[0]+.2)]), -.45, .1, D, True)
        plinth(m, [(UA, -HA), (UA, -4.6)] if sg < 0 else [(UA, 4.6), (UA, HA)], False)
        buttress(m, (UA, sg*(HA-.45)), (1, 0), .85, -4.5, [(1.3, 1.1), (1.05, 3.6), (.65, 5.7)])
        # west ends of the aisles close behind the towers
        h = Face(m, (8.0, HA) if sg > 0 else (8.0, -4.6), (8.0, 4.6) if sg > 0 else (8.0, -HA)); h.skin(sbox(0, -4, h.L, 9.2), 0, S)
    m.finish(col)

def lady_chapel(col):
    m = Loc("llandaff_lady_chapel"); S = "ll_stone"; D = "ll_dress"; h = 4.55; ea = 8.5; rg = 14.0; apex = rg+.3
    for sg in (-1, 1):
        A, B = ((UE, -h), (US, -h)) if sg < 0 else ((US, h), (UE, h)); f = Face(m, A, B); L = f.L; X = lambda u: u-UE if sg < 0 else US-u
        us = [UA+(US-UA)*(i+.5)/3 for i in range(3)]
        f.wall((-4.5, ea), [win(X(u), 2.5, 1.75, 5.6, 1.05, 2, .6, .24, shafts=True) for u in us], S)
        run = [((UA, -h), (US, -h)), ((US, h), (UA, h))][sg > 0]; plinth(m, list(run), False)
        string(m, list(run), 2.05, D, .1, .2, False); corbels(m, *run, ea-.12); mould(m, list(run), [(0, ea-.14), (.24, ea-.1), (.28, ea+.02), (.28, ea+.1), (-.1, ea+.2)], D, False)
        for i in range(1, 3): u = UA+(US-UA)*i/3; buttress(m, (u, sg*h), (0, sg), .7, -4.5, [(1.05, 1.1), (.85, 4.4), (.5, 7.4)])
        buttress(m, (US-.4, sg*h), (0, sg), .75, -4.5, [(1.05, 1.1), (.85, 4.4), (.5, 7.6)]); buttress(m, (US, sg*(h-.42)), (1, 0), .75, -4.5, [(1.05, 1.1), (.85, 4.4), (.5, 7.6)])
        k = (rg-ea)/h; o = .38; q = [(UE, sg*(h+o), ea+.16-o*k*.55), (US-.35, sg*(h+o), ea+.16-o*k*.55), (US-.35, 0, rg), (UE, 0, rg)]; m.quad(*(q if sg < 0 else q[::-1]), "slate")
        m.quad(*[(a, b, c-.1) for a, b, c in (q[::-1] if sg < 0 else q)], "ll_oak")
    for i in range(33): m.prism(rect(UE+.3+i*.6, 0, .57, .32), rg-.14, rg+.09+.012*((i*5) % 3), "ll_dress_dk")
    e = Face(m, (US, -h), (US, h)); e.wall(Polygon([(0, -4.5), (2*h, -4.5), (2*h, ea), (h, apex), (0, ea)]), [win(h, 2.6, 4.0, 6.4, .95, 5, .75, .36, shafts=True, n=9)], S)
    plinth(m, [(US, -h), (US, h)], False); string(m, [(US, -h), (US, h)], 2.05, D, .1, .2, False)
    rake(e, h, ea, apex, d0=-.5); cross(m, US-.2, 0, apex+.42, 1.6); m.finish(col)

def louv(cx, z0, w, sp, k, lights, **kw): return win(cx, z0, w, sp, k, lights, .7, kw.pop("splay", .34), fill="louvre", **kw)
def jasper_tower(col):
    """north-west tower, late 15th c.: three stages, stepped buttresses, stair turret, pierced crown"""
    m = Loc("llandaff_jasper_tower"); S = "ll_stone"; D = "ll_dress"; u0, u1, v0, v1 = 0.0, 8.6, 4.55, 12.9; Z = (11.2, 19.4, 27.6); fs = boxfaces(m, u0, u1, v0, v1); R = rc(u0, u1, v0, v1)
    for k, f in fs.items():
        c = f.L/2+(-.45 if k == "W" else 0); w = []
        if k == "W": w.append(win(c-.2, 4.2, 3.0, 7.0, .72, 4, .85, .4, n=8))
        if k == "N": w.append(win(c, 3.8, 2.6, 6.6, .72, 3, .8, .36, n=8))
        if k in "WN": w.append(win(c, 13.2, 1.5, 15.7, .75, 2, .6, .26))
        elif k == "E": w.append(win(c+1.6, 14.6, 1.1, 16.4, .75, 1, .5, .22))
        w += [louv(f.L/2+x, 21.2, 1.75, 24.2, .74, 2) for x in (-1.75, 1.75)]
        f.wall((-4.5, Z[2]), w, S)
    plinth(m, R, True, True)
    for z in (3.3, Z[0], 20.45): string(m, R, z, D, .16, .3)
    string(m, R, Z[1], D, .2, .34); mould(m, R, [(0, Z[2]-.35), (.14, Z[2]-.28), (.34, Z[2]-.02), (.34, Z[2]+.14), (.1, Z[2]+.3), (-.3, Z[2]+.3)], D); m.flat(sbox(u0-.1, v0-.1, u1+.1, v1+.1), Z[2]+.1, "ll_lead")
    # gargoyles at the cornice
    for x, y, a in ((u0, v1, 135), (u1, v1, 45), (u1, v0, -45), (u0, v0, 225), (4.3, v1, 90), (u0, 8.7, 180)):
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]); m.beam((x, y, Z[2]-.12), (x+d[0]*1.05, y+d[1]*1.05, Z[2]+.02), .13, D, 6); m.octa(x+d[0]*1.1, y+d[1]*1.1, Z[2]+.05, .19, D)
    st = [(2.35, 1.4), (2.0, 7.4), (1.6, 13.6), (1.15, 19.8), (.7, 25.2)]
    for P, n, w in (((u0, v1-.75), (-1, 0), 1.25), ((.95, v1), (0, 1), 1.25), ((u1-1.35, v1), (0, 1), 1.25)): buttress(m, P, n, w, -4.5, st)
    for P, n in (((u1, v1-.75), (1, 0)), ((u1, v0+.75), (1, 0)), ((u1-.75, v0), (0, -1)), ): buttress(m, P, n, 1.1, 8.0, [(.95, 13.6), (.8, 19.8), (.5, 25.2)])
    # octagonal stair turret on the west face, beside the gable
    tu = (u0+.15, v0+.95); r = 1.42; a0 = math.pi/8; O = [(tu[0]+r*math.cos(a0+i*math.pi/4), tu[1]+r*math.sin(a0+i*math.pi/4)) for i in range(8)]; m.prism(Polygon(O), -4.5, 28.6, S)
    for z in (3.3, Z[0], Z[1], 24.2, 28.3): string(m, O, z, D, .13, .28)
    mould(m, O, [(0, -4.5), (.2, -4.5), (.2, .6), (.1, .95), (0, 1.4)], D)
    for i, z in enumerate((2.2, 5.6, 8.4, 12.6, 15.6, 18.0, 21.6, 25.6)):
        f = Face(m, O[3+(i % 2)], O[4+(i % 2)]); x = f.L/2; f.skin(sbox(x-.07, z, x+.07, z+.95), .012, "ll_ironblack"); f.plate(sbox(x-.17, z-.1, x+.17, z+1.05).difference(sbox(x-.07, z, x+.07, z+.95)), 0, .05, D)
    for i in range(8):
        f = Face(m, O[i], O[(i+1) % 8]); b = sbox(0, 28.6, f.L, 30.5).union(Polygon([(0, 30.4), (f.L, 30.4), (f.L/2, 31.3)])); f.plate(b.difference(Polygon(arch(f.L/2, 28.95, .48, 29.7, .9, 4))), -.14, .02, D, True); m.octa(O[i][0], O[i][1], 30.8, .13, D, .5)
    m.frustum(*tu, 30.4, 34.2, 1.28, .04, D, 8, a0); m.octa(*tu, 34.3, .2, D, .26)
    for i in range(8): a = a0+i*math.pi/4; o = (math.cos(a), math.sin(a)); crockets(m, (tu[0]+o[0]*1.24, tu[1]+o[1]*1.24, 30.7), (tu[0], tu[1], 34.2), 7, .13, D, o)
    # pierced, battlemented crown
    zb = Z[2]+.28; hp = 1.75
    for k, f in fs.items():
        L = f.L; x0, x1 = 1.0, L-1.0; n = 7; st_ = (x1-x0)/n; body = [sbox(x0, zb, x1, zb+hp)]; cut = []
        for i in range(n):
            xc = x0+st_*(i+.5)
            if i % 2 == 0: body.append(Polygon([(xc-st_/2+.02, zb+hp-.01), (xc+st_/2-.02, zb+hp-.01), (xc+st_/2-.02, zb+hp+.95), (xc, zb+hp+1.45), (xc-st_/2+.02, zb+hp+.95)])); cut.append(Polygon(arch(xc, zb+hp+.22, st_*.36, zb+hp+.65, .9, 4)))
            for j in (-1, 1):
                xx = xc+j*st_*.24; cut.append(Polygon(arch(xx, zb+.22, st_*.34, zb+1.12, .95, 4)))
        f.plate(unary_union(body).difference(unary_union(cut)), -.28, 0, D, True); f.plate(sbox(x0, zb+hp-.1, x1, zb+hp+.08), -.34, .08, D, True)
        for i in range(1, n, 2):
            for xx in (x0+st_*i, x0+st_*(i+1)): q = f.P(xx, 0, -.12); pinnacle(m, q[0], q[1], zb, .3, hp+.9, 1.3, D, TH*0, 4, False)
    for x, y in ((u0+.62, v1-.62), (u1-.62, v1-.62), (u1-.62, v0+.62)):       # openwork corner turrets
        s = .72; fc = boxfaces(m, x-s, x+s, y-s, y+s)
        for f in fc.values():
            b = sbox(0, zb, 2*s, zb+3.7).union(Polygon([(.1, zb+3.68), (2*s-.1, zb+3.68), (s, zb+4.75)])); f.plate(b.difference(unary_union([Polygon(arch(s+j*.3, zb+.3, .4, zb+2.6, 1, 4)) for j in (-1, 1)]+[Point(s, zb+3.35).buffer(.16, 3), Point(s, zb+4.05).buffer(.13, 3)])), -.2, 0, D, True)
        for dx in (-s, s):
            for dy in (-s, s): pinnacle(m, x+dx, y+dy, zb, .34, 3.6, 1.7, D, 0, 4, False)
        m.frustum(x, y, zb+3.7, zb+7.4, .92, .04, D, 4, math.pi/4)
        for i in range(4): a = math.pi/4+i*math.pi/2; o = (math.cos(a), math.sin(a)); crockets(m, (x+o[0]*.9, y+o[1]*.9, zb+3.9), (x, y, zb+7.4), 8, .13, D, o)
        m.octa(x, y, zb+7.5, .2, D, .28); m.beam((x, y, zb+7.4), (x, y, zb+8.3), .025, "ll_ironblack", 4); m.octa(x, y, zb+8.3, .09, "gold")
    m.finish(col)

def prichard_tower(col):
    """south-west tower and spire, John Prichard, 1869; top at about 59 m"""
    m = Loc("llandaff_prichard_spire"); S = "ll_spire"; D = "ll_dress"; u0, u1, v0, v1 = 0.0, 8.1, -12.25, -4.55; Z = (9.6, 18.6, 30.0); fs = boxfaces(m, u0, u1, v0, v1); R = rc(u0, u1, v0, v1)
    for k, f in fs.items():
        c = f.L/2; w = []
        if k in "WS":
            w += [win(c+x, 3.0, .95, 6.3, 1.15, 1, .7, .28, shafts=True) for x in (-.95, .95)]
            w += [win(c+x, 11.4, .95, 15.2+(.7 if x == 0 else 0), 1.15, 1, .6 if x == 0 else .3, .24, shafts=True, fill="glass" if x == 0 else "blind", mw=S) for x in (-1.65, 0, 1.65)]
        else: w += [win(c, 14.4, .9, 16.2, 1.15, 1, .5, .2)]
        w += [louv(c+x, 20.3, 1.55, 25.6, 1.1, 2, splay=.5, shafts=True, n=9) for x in (-1.42, 1.42)]
        f.wall((-4.5, Z[2]), w, S)
        # gable-headed hood with roundel above the paired bell openings
        g = Polygon([(c-2.95, 25.9), (c+2.95, 25.9), (c, 29.7)]).difference(Polygon([(c-2.62, 25.9), (c+2.62, 25.9), (c, 29.28)])); f.plate(g, 0, .16, D)
        f.skin(Point(c, 28.0).buffer(.42, 5), .01, "ll_ironblack"); f.plate(Point(c, 28.0).buffer(.6, 6).difference(unary_union([Point(c+.2*a, 28.0+.2*b).buffer(.23, 4) for a, b in ((1,0),(-1,0),(0,1),(0,-1))])), 0, .12, D)
    plinth(m, R, True, True)
    for z in (2.35, Z[0], 19.55): string(m, R, z, D, .16, .3)
    string(m, R, Z[1], D, .2, .36); string(m, R, 25.4, D, .08, .18)
    st = [(1.75, 1.4), (1.5, 6.8), (1.2, 12.6), (.95, 18.9), (.6, 26.6)]
    for P, n in (((u0, v1-.95), (-1, 0)), ((u0, v0+.95), (-1, 0)), ((u0+1.2, v0), (0, -1)), ((u1-.75, v0), (0, -1))): buttress(m, P, n, 1.55, -4.5, st, S)
    for P, n in (((u1, v0+.95), (1, 0)), ((u1, v1-.95), (1, 0)), ((u0+1.2, v1), (0, 1)), ((u1-.95, v1), (0, 1))): buttress(m, P, n, 1.35, 8.0, [(.95, 18.9), (.6, 26.6)], S)
    for a, b in ((R[0], R[1]), (R[1], R[2]), (R[2], R[3]), (R[3], R[0])): corbels(m, a, b, Z[2]-.1, .5, D, .3)
    mould(m, R, [(0, Z[2]-.2), (.3, Z[2]-.1), (.42, Z[2]+.12), (.42, Z[2]+.3), (.1, Z[2]+.55), (-.3, Z[2]+.55)], D); m.flat(sbox(u0, v0, u1, v1), Z[2]+.5, D)
    for f in fs.values():       # low pierced parapet between the corner turrets
        b = sbox(1.2, Z[2]+.5, f.L-1.2, Z[2]+1.75); cut = [Point(x, Z[2]+1.1).buffer(.27, 3) for x in np.arange(1.75, f.L-1.4, .78)]; f.plate(b.difference(unary_union(cut)), -.25, .05, D, True); f.plate(sbox(1.2, Z[2]+1.7, f.L-1.2, Z[2]+1.9), -.32, .12, D, True)
    # octagonal spire: flat-to-flat 6.9 m at the base
    cx, cy = (u0+u1)/2, (v0+v1)/2; z0 = Z[2]+.5; z1 = 58.2; r0 = 3.45/math.cos(math.pi/8); a0 = math.pi/8; rr = lambda z: r0*(1-(z-z0)/(z1-z0)); nb = 11
    for i in range(nb):
        a, b = z0+(z1-z0)*i/nb, z0+(z1-z0)*(i+1)/nb; m.frustum(cx, cy, a, b-.0, rr(a), rr(b) if i < nb-1 else 0.0, S, 8, a0, caps=False)
        if i and i < nb-1:
            O = [(cx+rr(a)*math.cos(a0+j*math.pi/4), cy+rr(a)*math.sin(a0+j*math.pi/4)) for j in range(8)]; mould(m, O, [(-.02, a-.14), (.09, a-.06), (.09, a+.06), (-.03, a+.2)], D)
            if i % 2 == 1 and i < 9:     # bands of sunk trefoil panels between the ribs
                for j in range(8):
                    zc = a+.95; O2 = [(cx+rr(zc)*math.cos(a0+q*math.pi/4), cy+rr(zc)*math.sin(a0+q*math.pi/4)) for q in (j, j+1)]; f = Face(m, *O2)
                    f.plate(Polygon(arch(f.L/2, zc-.45, f.L*.42, zc, 1, 4)).difference(Polygon(arch(f.L/2, zc-.38, f.L*.28, zc, 1, 4))), -.12, .07, D)
    for j in range(8):          # edge ribs with crockets
        a = a0+j*math.pi/4; o = (math.cos(a), math.sin(a)); m.beam((cx+o[0]*r0, cy+o[1]*r0, z0), (cx, cy, z1), .11, D, 6); crockets(m, (cx+o[0]*rr(z0+6.5), cy+o[1]*rr(z0+6.5), z0+6.5), (cx+o[0]*rr(z1-.4), cy+o[1]*rr(z1-.4), z1-.4), 22, .15, D, o)
    m.octa(cx, cy, z1+.05, .36, D, .42); m.octa(cx, cy, z1+.55, .2, D, .3); m.beam((cx, cy, z1), (cx, cy, 60.4), .035, "ll_ironblack", 5); m.beam((cx-.45, cy, 59.5), (cx+.45, cy, 59.5), .025, "ll_ironblack", 4); m.octa(cx, cy, 60.4, .13, "gold")
    m.add([(cx-.4, cy, 60.1), (cx+.5, cy, 60.15), (cx+.55, cy, 60.6), (cx+.1, cy, 60.3), (cx-.3, cy, 60.62)], [(0, 1, 2, 3, 4)], "gold")
    def lucarne(a, z, w, h, k2, back):
        o = np.array([math.cos(a), math.sin(a)]); t = np.array([-o[1], o[0]]); ap = rr(z)*math.cos(math.pi/8)+.28; A = np.array([cx, cy])+o*ap-t*w/2; f = Face(m, A, A+t*w); gz = z+h; top = gz+w*1.35
        op = unary_union([Polygon(arch(w/2+j*w*.2, z+.35, w*.27, z+h*.62, 1.1, 4)) for j in (-1, 1)]+[Point(w/2, z+h+.05*w).buffer(w*.12, 3)])
        f.plate(Polygon([(0, z), (w, z), (w, gz), (w/2, top), (0, gz)]).difference(op), -back, 0, S); f.skin(sbox(.1, z+.2, w-.1, gz+w*.3), -.4, "ll_ironblack")
        for zz in np.arange(z+.5, z+h*.9, .36): f.skin(sbox(w*.14, zz, w*.86, zz+.17), -.3, "ll_louvre")
        rake(f, w/2, gz, top, D, d0=-back, d1=.14, w=.16, kneel=True)
        for j in (-1, 1):
            q0, q1 = f.P(w/2+j*(w/2+.1), gz+.1, 0), f.P(w/2+j*.1, top, 0); oo = (t[0]*j, t[1]*j); crockets(m, q0, q1, 5, .12, D, oo); q = f.P(w/2+j*w/2, 0, 0); m.beam((q[0], q[1], z), (q[0], q[1], gz), .09, D, 6)
        q = f.P(w/2, 0, -.05); m.octa(q[0], q[1], top+.5, .15, D, .35); m.beam((q[0], q[1], top), (q[0], q[1], top+.5), .05, D, 5)
    for j in range(4): lucarne(j*math.pi/2, z0+.35, 1.9, 3.7, 1, 2.3)
    for j in range(4): lucarne(math.pi/4+j*math.pi/2, z0+10.2, 1.1, 1.8, 1, 1.4)
    for j in range(4): lucarne(j*math.pi/2, z0+16.6, .75, 1.2, 1, .9)
    for x in (u0+.72, u1-.72):    # octagonal corner turrets
        for y in (v0+.72, v1-.72):
            r = .82; O = [(x+r*math.cos(a0+i*math.pi/4), y+r*math.sin(a0+i*math.pi/4)) for i in range(8)]; m.prism(Polygon(O), Z[2]+.3, z0+1.3, D)
            m.frustum(x, y, z0+1.3, z0+4.4, .5, .5, "ll_dress_dk", 8, a0)
            for p in O: m.beam((x+(p[0]-x)*.9, y+(p[1]-y)*.9, z0+1.3), (x+(p[0]-x)*.9, y+(p[1]-y)*.9, z0+3.9), .085, D, 6)
            for i in range(8):
                f = Face(m, O[i], O[(i+1) % 8]); f.plate(Polygon([(0, z0+3.6), (f.L, z0+3.6), (f.L, z0+4.5), (f.L/2, z0+5.25), (0, z0+4.5)]).difference(Polygon(arch(f.L/2, z0+3.5, f.L*.7, z0+3.75, .9, 4))), -.12, .03, D, True)
            mould(m, O, [(0, z0+1.2), (.12, z0+1.28), (.12, z0+1.4), (0, z0+1.5)], D); m.frustum(x, y, z0+4.35, z0+9.6, .84, .04, S, 8, a0)
            for i in range(8): a = a0+i*math.pi/4; o = (math.cos(a), math.sin(a)); crockets(m, (x+o[0]*.82, y+o[1]*.82, z0+4.7), (x, y, z0+9.6), 7, .11, D, o)
            m.octa(x, y, z0+9.7, .2, D, .3)
    m.finish(col)

def chapter_house(col):
    m = Loc("llandaff_chapter_house"); S = "ll_stone"; D = "ll_dress"; u0, u1, v0, v1 = CH; h1, h2, top = 7.6, 11.2, 20.6; fs = boxfaces(m, u0, u1, v0, v1)
    for k, f in fs.items():
        if k == "N": continue
        c = f.L/2; w = []
        if k in "SEW": w = [win(c+x, 1.7, .8, 3.3, 1.1, 1, .6, .25) for x in (-1.6, 1.6)]+[win(c+x, 4.7, .6, 6.0, 1.1, 1, .5, .2) for x in (-1.6, 1.6)]
        f.wall((-4.5, h1), w, S)
    run = [(u0, v1), (u0, v0), (u1, v0), (u1, v1)]
    for z in (.9, 4.15): string(m, run, z, D, .13, .26, False)
    mould(m, run, [(0, -4.5), (.32, -4.5), (.32, .35), (.24, .5), (.12, .62), (0, .8)], D, False); mould(m, run, [(0, h1-.2), (.2, h1-.1), (.24, h1+.1), (0, h1+.25)], D, False)
    # square to octagon: weathered corner slopes
    cx, cy = (u0+u1)/2, v0+(u1-u0)/2; hf = (u1-u0)/2; ap = hf-.25; r = ap/math.cos(math.pi/8); a0 = math.pi/8; O = [(cx+r*math.cos(a0+i*math.pi/4), cy+r*math.sin(a0+i*math.pi/4)) for i in range(8)]
    m.flat(sbox(u0, v0, u1, v1), h1+.1, "ll_lead"); m.box(cx, (v1+cy)/2+1, h1, 2*hf-1.2, v1-cy+.6, 1.3, S, 0, "ll_lead")
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        a = (cx+sx*hf, cy+sy*hf, h1+.12); b = (cx+sx*hf, cy+sy*ap*math.tan(math.pi/8), h1+.12); c = (cx+sx*ap*math.tan(math.pi/8), cy+sy*hf, h1+.12); d = (cx+sx*ap*.707, cy+sy*ap*.707, h1+2.3)
        t = [(0, 1, 3), (2, 0, 3)]; m.add([a, b, c, d], t if sx*sy > 0 else [q[::-1] for q in t], D)
    for i in range(8):
        f = Face(m, O[i], O[(i+1) % 8]); f.wall((h1, h2), [win(f.L/2, h1+1.3, .75, h1+2.35, 1.0, 1, .45, .2)], S); corbels(m, O[i], O[(i+1) % 8], h2-.1, .5, D, .18)
        m.beam((*O[i], h1), (*O[i], h2), .1, D, 6)
    mould(m, O, [(0, h2-.15), (.2, h2-.08), (.3, h2+.05), (.3, h2+.16), (0, h2+.25)], D); R2 = r+.5
    m.frustum(cx, cy, h2+.02, top, R2, 0, "slate", 8, a0, caps=True)
    for i in range(8): a = a0+i*math.pi/4; m.beam((cx+R2*math.cos(a), cy+R2*math.sin(a), h2+.06), (cx, cy, top), .075, "ll_lead", 5)
    m.octa(cx, cy, top+.1, .26, "ll_lead", .4); m.beam((cx, cy, top), (cx, cy, top+1.5), .04, "ll_ironblack", 5); m.octa(cx, cy, top+1.5, .14, "gold")
    for x, n in ((u0, -1), (u1, 1)): buttress(m, (x, v0+2.2), (n, 0), 1.0, -4.5, [(1.1, 1.0), (.95, 3.8), (.55, 6.2)])
    for x in (u0+.55, u1-.55): buttress(m, (x, v0), (0, -1), 1.0, -4.5, [(1.1, 1.0), (.95, 3.8), (.55, 6.2)])
    m.finish(col)

def david_chapel(col):
    """Welch Regiment (David) Chapel, George Pace, 1950s: pebble-faced panels between pennant bands, apse to the north; processional way beside it"""
    m = Loc("llandaff_david_chapel"); u0, u1, v0, v1 = DC; h = 9.0; r = (u1-u0)/2; cx = (u0+u1)/2; ap = [(cx+r*math.cos(t), v1+r*math.sin(t)) for t in np.linspace(0, math.pi, 17)]; P = [(u0, v0), (u1, v0)]+ap
    fE, fW = Face(m, (u1, v0), (u1, v1)), Face(m, (u0, v1), (u0, v0))
    for f in (fE, fW):
        n = 5; w = []
        for i in range(n): x = 1.0+(f.L-2.0)*(i+.5)/n; w.append(win(x, 4.9, .62, 7.3, .5, 1, .5, .10, hood=False, m="concrete", mt="concrete", n=6))
        f.wall((-4.5, h), w, "ll_pebble")
    for i in range(16): Face(m, ap[i], ap[i+1]).skin(sbox(0, -4.5, float(np.hypot(ap[i+1][0]-ap[i][0], ap[i+1][1]-ap[i][1])), h), 0, "ll_pebble")
    path = [(u1, v0)]+ap+[(u0, v0)]
    for z, hh in ((-4.5, 5.3), (2.2, .45), (4.0, .45), (8.05, .45)): mould(m, path, [(0, z), (.05, z), (.05, z+hh), (0, z+hh)], "pennant", False)
    mould(m, path, [(0, h-.2), (.12, h-.2), (.12, h+.12), (-.35, h+.12), (-.35, h-.3)], "concrete", False)
    for i in (3, 8, 13):       # slit lights round the apse
        f = Face(m, ap[i], ap[i+1]); f.plate(sbox(f.L/2-.24, 5.0, f.L/2+.24, 7.6).difference(sbox(f.L/2-.13, 5.12, f.L/2+.13, 7.48)), 0, .07, "concrete"); f.skin(sbox(f.L/2-.13, 5.12, f.L/2+.13, 7.48), .01, "ll_glass")
    rz = h+1.35; m.quad((u0+.3, v0, h-.05), (cx, v0, rz), (cx, v1, rz), (u0+.3, v1, h-.05), "copper_green") if False else None
    m.add([(u0+.3, v0, h-.1), (u1-.3, v0, h-.1), (u1-.3, v1, h-.1), (u0+.3, v1, h-.1), (cx, v0, rz), (cx, v1, rz)], [(1, 2, 5, 4), (3, 0, 4, 5)], "ll_lead")
    q = [(cx+(r-.3)*math.cos(t), v1+(r-.3)*math.sin(t), h-.1) for t in np.linspace(0, math.pi, 13)]; m.add(q+[(cx, v1, rz)], [(i, i+1, 13) for i in range(12)], "ll_lead")
    # processional way along the west side
    a0, a1, b0, b1 = 12.5, 17.2, 11.2, 23.3; hh = 4.6; f = Face(m, (a0, b1), (a0, b0)); f.wall((-4.5, hh), [win(1.4+i*2.3, 1.3, 1.2, 3.2, .5, 1, .4, .1, hood=False, m="concrete", mt="concrete", n=6) for i in range(5)], "ll_pebble")
    Face(m, (a1, b1), (a0, b1)).skin(sbox(0, -4.5, a1-a0, hh), 0, "ll_pebble"); mould(m, [(a1, b1), (a0, b1), (a0, b0)], [(0, hh-.25), (.14, hh-.25), (.14, hh+.1), (-.3, hh+.1), (-.3, hh-.3)], "concrete", False)
    mould(m, [(a1, b1), (a0, b1), (a0, b0)], [(0, -4.5), (.05, -4.5), (.05, .8), (0, .8)], "pennant", False); m.flat(sbox(a0+.2, b0, a1, b1-.2), hh-.12, "ll_lead"); m.finish(col)
    # covered way on towards the Prebendal House (true outline)
    g = MB("llandaff_processional_way"); _, p = building(LINK); p = polys(p)[0]; z0 = base_z(p); zt = F+3.6; g.walls(p, z0-1.2, zt, "ll_pebble"); g.flat(p.buffer(.25, join_style=2), zt+.28, "ll_lead"); ring = p.buffer(.25, join_style=2).difference(p.buffer(-.2, join_style=2)); g.prism(ring, zt, zt+.32, "concrete", bottom=True)
    a = np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)
    for i in range(len(a)-1):
        L = np.hypot(*(a[i+1]-a[i]))
        if L > 5:
            f = Face(g, a[i], a[i+1]); n = int(L/2.2)
            for j in range(n):
                x = (j+.5)*L/n; zw = F+.9; f.plate(Polygon(arch(x, zw, 1.24, zw+1.3, .5, 6)).difference(Polygon(arch(x, zw+.12, 1.0, zw+1.3, .5, 6))), 0, .09, "concrete"); f.skin(Polygon(arch(x, zw+.12, 1.0, zw+1.3, .5, 6)), .015, "ll_glass")
    g.finish(col)

# ================= the close =================
CATH = "f7cfc572-b511-4516-8aab-ded44f1ff03c"; LINK = "36a6b23c-1e9b-4b0b-9b44-15eb8b252651"; BELL = "cc1ff9b5-991b-434e-a7b5-ed072c803154"; CROSS = "d5324d58-dd0e-4363-bc82-27f00516dc2f"
LYCH = "498069c1-46d3-431d-81ce-8be3261139f7"; GATE = "2dca3bbc-7bf3-4cec-9880-8765789d6296"; CURT = ("bdd9b219-c4ec-4d9e-8946-a3ef99ddd4bd", "fb15941c-179e-4326-a810-30b7bc25a94e"); PHANTOM = "ee16e358-7c1d-42a0-b9da-e0a3d42d4987"
def feat(tab, pre):
    for b in table(tab):
        if b["id"].startswith(pre): return b, geom_xy(b["geometry"])
def pts_along(line, step):
    L = line.length; n = max(1, int(round(L/step))); return [np.array(line.interpolate(L*i/n).coords[0]) for i in range(n+1)]
def ruin(mb, poly, hf, m="limestone_old", cell=.9, zb=None):
    """broken masonry: an outline extruded to an uneven top height hf(x,y) above the ground"""
    z0 = base_z(poly)-1 if zb is None else zb
    for c in grid_split(poly, cell):
        c = shapely.geometry.polygon.orient(c, 1.0); a = np.asarray(c.exterior.coords)[:-1, :2]; n = len(a); z = [float(ground_z(*p))+hf(*p) for p in a]
        mb.add([(x, y, z0) for x, y in a]+[(x, y, q) for (x, y), q in zip(a, z)], [(i, (i+1) % n, (i+1) % n+n, i+n) for i in range(n)], m)
        v, t = earcut(c); mb.add([(x, y, float(ground_z(x, y))+hf(x, y)) for x, y in v], t, m)
def _n(x, y, s=1.0): return .5*math.sin(x*1.7*s+y*.9)+.3*math.sin(y*2.9*s-x*1.3)+.2*math.sin(x*5.3*s+y*4.1)
def rubble_wall(mb, line, h, t, m="ll_rubble", cope=True):
    P = pts_along(line, 2.2)
    for a, b in zip(P[:-1], P[1:]):
        d = b-a; L = np.hypot(*d); n = np.array([-d[1], d[0]])/L*t/2; za, zb = float(ground_z(*a)), float(ground_z(*b)); r = [a-n, b-n, b+n, a+n]
        hb = [za, zb, zb, za]; lo = [(*p, z-.6) for p, z in zip(r, hb)]; hi = [(*p, z+h) for p, z in zip(r, hb)]; mb.add(lo+hi, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], m)
        if cope:
            c1, c2 = (a, za+h), (b, zb+h); o = n*1.25; q = [(*(a-o), za+h), (*(b-o), zb+h), (*(b+o), zb+h), (*(a+o), za+h), (*(a-o), za+h+.1), (*(b-o), zb+h+.1), (*(b+o), zb+h+.1), (*(a+o), za+h+.1), (*a, za+h+.24), (*b, zb+h+.24)]
            mb.add(q, [(0, 1, 5, 4), (2, 3, 7, 6), (4, 5, 9, 8), (6, 7, 8, 9), (1, 2, 6, 9, 5), (3, 0, 4, 8, 7)], "ll_dress_dk")
def railing(mb, line, h=1.1, gap=.13, m="ll_ironblack"):
    P = pts_along(line, 2.0)
    for a, b in zip(P[:-1], P[1:]):
        za, zb = float(ground_z(*a)), float(ground_z(*b)); mb.beam((*a, za-.2), (*a, za+h+.1), .025, m, 5)
        for q in (.12, h-.06): mb.beam((*a, za+q), (*b, zb+q), .016, m, 4)
        n = int(np.hypot(*(b-a))/gap)
        for i in range(1, n): c = a+(b-a)*i/n; z = za+(zb-za)*i/n; mb.beam((*c, z+.12), (*c, z+h+.06), .008, m, 3)

def close(col):
    rnd = random.Random(7); m = MB("llandaff_close")
    # west forecourt, steps and apron
    fc = Polygon([W2(*p) for p in ((-7.6, -17.5), (-1.95, -17.5), (-1.95, -12.6), (-1.95, -4.3), (.1, -4.3), (.1, 4.3), (-1.4, 4.3), (-1.4, 7.4), (-.6, 7.6), (-.6, 11.2), (-2.6, 11.2), (-2.6, 14.5), (-8.4, 14.5), (-8.9, 2))])
    for a, b in ((.45, "ll_paving"), ): m.drape(fc, a, b, 5)
    edge = np.asarray(shapely.geometry.polygon.orient(fc, 1.0).exterior.coords)      # kerb stones round the paving
    for a, b in zip(edge[:-1], edge[1:]):
        P = pts_along(LineString([a, b]), 1.2)
        for q, r in zip(P[:-1], P[1:]): c = (q+r)/2; d = r-q; m.box(c[0], c[1], float(ground_z(*c))-.3, np.hypot(*d)*.985, .22, .78, "ll_dress_dk", math.atan2(d[1], d[0]))
    # stepped path down from the green, in stone, between its two rubble walls
    _, st = feat("segment", "8d6f7c38"); P = pts_along(st, .95)
    for i, (a, b) in enumerate(zip(P[:-1], P[1:])):
        d = b-a; L = np.hypot(*d); c = (a+b)/2; z = float(ground_z(*c)); rot = math.atan2(d[1], d[0]); m.box(c[0], c[1], z-.3, L*1.03, 2.5, .3+.42+.02*(i % 2), "paving", rot)
        e = a if ground_z(*a) > ground_z(*b) else b; m.box(e[0], e[1], z-.2, .3, 2.56, .68, "ll_dress_dk", rot)
    for pre, h in (("1da493e0", 1.35), ("5af88c59", 1.35), ("72647f02", 1.5), ("ab23cb51", 1.3)): rubble_wall(m, feat("infrastructure", pre)[1], h, .46)
    railing(m, feat("infrastructure", "36fcd4bb")[1], 1.2); m.finish(col)
    # ruined 13th c. bell tower
    b = MB("llandaff_bell_tower"); _, p = building(BELL); p = polys(p)[0]; c = p.centroid
    ruin(b, p, lambda x, y: max(1.2, 5.2+1.5*_n(x, y, .30)+.35*_n(x, y, 1.1)+1.5*math.exp(-((x-c.x+4)**2+(y-2036)**2)/14)-1.6*math.exp(-((x+2820)**2+(y-2046)**2)/9)), "limestone_old", .7)
    pr = np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords); zt = base_z(p)
    for i in range(len(pr)-1):
        f = Face(b, pr[i], pr[i+1])
        if f.L > 3: x = f.L*.5; a = Polygon(arch(x, zt+.2, .62, zt+3.1, 1.1, 5)); f.skin(a, .02, "ll_ironblack"); f.plate(Polygon(arch(x, zt+.05, .98, zt+3.1, 1.05, 5)).difference(a), 0, .07, "ll_dress_dk")
    b.finish(col)
    # City Cross: worn steps, socket stone, shaft and gabled head
    q = MB("llandaff_city_cross"); _, p = building(CROSS); p = polys(p)[0]; ob = obb(p); x, y, s, _, r = ob; z = float(ground_z(x, y))+.1
    for i, (w, h) in enumerate(((s, .30), (s*.76, .30), (s*.54, .30))): q.box(x, y, z-(.6 if i == 0 else 0), w, w, h+(.6 if i == 0 else 0), "limestone_old", r); z += h
    q.box(x, y, z, 1.05, 1.05, .55, "limestone_old", r); q.frustum(x, y, z+.55, z+.72, .72, .42, "limestone_old", 4, r+math.pi/4); q.frustum(x, y, z+.7, z+3.1, .21, .15, "limestone_old", 8, r); q.frustum(x, y, z+3.1, z+3.3, .16, .3, "ll_dress", 8, r)
    q.box(x, y, z+3.3, .52, .34, .75, "ll_dress", r); q.gable(x, y, z+4.05, .40, .62, .42, "ll_dress", r+math.pi/2, over=.03); 
    for k in (0, 1, 2, 3): a = r+k*math.pi/2; q.box(x+.27*math.cos(a), y+.2*math.sin(a+0), z+3.35, .07, .07, .6, "ll_dress_dk", r)
    q.beam((x, y, z+4.4), (x, y, z+4.95), .04, "ll_dress", 6); q.beam((x-.15*math.cos(r), y-.15*math.sin(r), z+4.75), (x+.15*math.cos(r), y+.15*math.sin(r), z+4.75), .035, "ll_dress", 6); q.finish(col)
    # Lych Gate: stone plinths, oak frame, steep tiled roof
    g = MB("llandaff_lych_gate"); _, p = building(LYCH); x, y, L, w, r = obb(polys(p)[0]); z = float(ground_z(x, y))+.1; w = max(w, 2.2); D2 = lambda a, b: (x+a*math.cos(r)-b*math.sin(r), y+a*math.sin(r)+b*math.cos(r)); hl = L/2
    for sg in (-1, 1):
        g.box(*D2(sg*(hl-.3), 0), z-.8, .5, w, 1.7, "ll_rubble", r); g.box(*D2(sg*(hl-.3), 0), z+.9, .6, w+.1, .1, "ll_dress", r)
        for e in (-1, 1): g.box(*D2(sg*(hl-.3), e*(w/2-.16)), z+1.0, .18, .18, 1.45, "ll_oak", r); g.beam((*D2(sg*(hl-.3), e*(w/2-.16)), z+1.8), (*D2(sg*(hl-1.0), e*(w/2-.16)), z+2.4), .06, "ll_oak", 5)
        g.box(*D2(sg*(hl-.3), 0), z+2.42, .2, w+.3, .2, "ll_oak", r)
    for e in (-1, 1): g.box(*D2(0, e*(w/2-.16)), z+2.44, L+.5, .2, .2, "ll_oak", r)
    g.gable(x, y, z+2.62, L+.1, w+.5, 1.75, "ll_tile", r, end="ll_oak", over=.3); g.beam((*D2(-hl-.4, 0), z+4.38), (*D2(hl+.4, 0), z+4.38), .08, "ll_tile", 6)
    for e in (-1, 1):
        for k in range(9): c = D2(-hl+.72+k*(L-1.44)/8, 0); g.beam((*c, z+.1), (*c, z+1.15), .02, "ll_oak", 4)
    g.finish(col)
    # Bishop's Palace: ruined gatehouse and curtain walls on their mapped outlines
    k = MB("llandaff_bishops_palace"); _, p = building(GATE); p = polys(p)[0]; zt = base_z(p); a = np.array([-2776.8, 1970.8]); e = np.array([-2768.6, 1961.2]); pas = LineString([a-(e-a)*.4, e+(e-a)*.4]).buffer(1.55, cap_style=2)
    body = p.difference(pas); arch_z = 3.6
    ruin(k, body, lambda x, y: 9.4+1.1*_n(x, y, .8)+zt-float(ground_z(x, y)), "limestone_old", 1.1, zt-1.2)
    top = p.intersection(pas); k.prism(top, zt+arch_z+1.2, zt+8.7, "limestone_old", bottom=True)
    pf = polys(top)[0]; dv = (e-a)/np.hypot(*(e-a)); lt = np.array([dv[1], -dv[0]])
    for t, sg in ((0.02, -1), (.98, 1)):      # pointed gate arches at each end of the passage
        s0 = LineString([a-(e-a)*.4, e+(e-a)*.4]).intersection(p); ends = np.array(s0.coords if s0.geom_type == "LineString" else s0.geoms[0].coords); c = ends[0 if sg < 0 else -1]+dv*(.35 if sg < 0 else -.35); A = c-lt*1.55*(-sg); B = c+lt*1.55*(-sg)
        f = Face(k, A, B)
        if f.n@dv*sg < 0: f = Face(k, B, A)
        f.plate(sbox(0, zt-.5, 3.1, zt+arch_z+1.25).difference(Polygon(arch(1.55, zt-.6, 2.5, zt+2.3, .85, 8))), -.5, .0, "ll_dress", True)
    pr = np.asarray(shapely.geometry.polygon.orient(p, 1.0).exterior.coords)
    for i in range(len(pr)-1):
        f = Face(k, pr[i], pr[i+1])
        if f.L > 2.3 and Point(*((pr[i]+pr[i+1])/2)).distance(pas) > .4:
            for zz in (3.1, 6.3): x = f.L/2; f.skin(sbox(x-.09, zt+zz, x+.09, zt+zz+1.25), .015, "ll_ironblack"); f.plate(sbox(x-.26, zt+zz-.16, x+.26, zt+zz+1.42).difference(sbox(x-.09, zt+zz, x+.09, zt+zz+1.25)), 0, .06, "ll_dress")
    for i, cid in enumerate(CURT):
        _, p = building(cid); p = p.buffer(0); tw = Point(-2710.3, 1951)
        ruin(k, p, lambda x, y: max(1.6, 4.3+.9*_n(x, y, .45)+(2.6 if tw.distance(Point(x, y)) < 4.5 else 0)), "limestone_old", 2.2)
    k.finish(col)
    # statue of James Rice Buckley on the green
    b = MB("llandaff_buckley_statue"); _, p = feat("infrastructure", "6e977376"); x, y = p.x, p.y; z = float(ground_z(x, y)); b.box(x, y, z-.3, 1.9, 1.9, .55, "ll_dress"); b.box(x, y, z+.25, 1.4, 1.4, .3, "ll_dress"); b.box(x, y, z+.55, 1.0, 1.0, 1.7, "ll_dress"); b.box(x, y, z+2.25, 1.2, 1.2, .16, "ll_dress")
    zz = z+2.4; b.frustum(x, y, zz, zz+1.15, .36, .22, "bronze", 12); b.frustum(x, y, zz+1.1, zz+1.55, .24, .27, "bronze", 12); b.frustum(x, y, zz+1.55, zz+1.66, .26, .08, "bronze", 12); b.dome(x, y, zz+1.74, .115, .14, "bronze", 10, 4); b.frustum(x, y, zz+1.62, zz+1.76, .07, .11, "bronze", 10)
    for sg in (-1, 1): b.beam((x+sg*.27, y, zz+1.5), (x+sg*.33, y-.08, zz+1.1), .07, "bronze", 6); b.beam((x+sg*.33, y-.08, zz+1.1), (x+sg*.12, y-.28, zz+1.05), .06, "bronze", 6)
    b.finish(col)

def graves(col):
    """churchyard: leaning headstones in loose rows, crosses, chest tombs and rough turf at their feet"""
    rnd = random.Random(1869); m = MB("llandaff_gravestones"); _, yard = feat("land_use", "c051aeb6"); yard = polys(yard)[0]
    keep = [building(CATH)[1].buffer(3.2), building(LINK)[1].buffer(2), building("9aa34a0d-7155-4510-95fd-7cc9eb29a569")[1].buffer(2.5), Polygon([W2(*p) for p in ((-24, -14), (0, -14), (0, 16), (-24, 16))]), building(LYCH)[1].buffer(2)]
    for b in table("segment"):
        bb = b["bbox"]; x0, y0 = ll2xy(bb["xmin"], bb["ymin"]); x1, y1 = ll2xy(bb["xmax"], bb["ymax"])
        if x1 > -2830 and x0 < -2690 and y1 > 1990 and y0 < 2175: g = geom_xy(b["geometry"]); keep.append(g.buffer(4.2 if b["class"] not in ("footway", "steps") else 1.9))
    ok = yard.buffer(-1.6).difference(unary_union(keep)); shapely.prepare(ok); th = TH; stones = ["ll_gr1", "ll_gr1", "ll_gr2", "ll_gr3", "ll_gr3", "ll_gr4", "ll_lichen", "ll_marble"]; pts = []
    for i in range(-14, 46):
        for j in range(-40, 40):
            u, v = i*2.75+rnd.gauss(0, .25), j*1.75+rnd.gauss(0, .22); x, y = W2(u, v)
            if rnd.random() < .50+.18*math.sin(i*.7)*math.cos(j*.31) or not shapely.contains_xy(ok, x, y): continue
            pts.append((x, y))
    def tilted(verts, faces, mt, x, y, z, yaw, lx, ly):
        c, s = math.cos(yaw), math.sin(yaw); out = []
        for a, b, h in verts: a += h*ly; b += h*lx; out.append((x+a*c-b*s, y+a*s+b*c, z+h)) 
        m.add(out, faces, mt)
    def slab(poly, t, mt, x, y, z, yaw, lx, ly, z0=0):
        """profile polygon in (b,h) with thickness t along the grave axis"""
        p = shapely.geometry.polygon.orient(Polygon(poly), 1.0); a = np.asarray(p.exterior.coords)[:-1]; n = len(a); v, tr = earcut(p)
        V = [(t/2, b, h+z0) for b, h in a]+[(-t/2, b, h+z0) for b, h in a]; Fc = [(i, i+n, (i+1) % n+n, (i+1) % n) for i in range(n)]
        tilted(V, Fc, mt, x, y, z, yaw, lx, ly); tilted([(t/2, b, h+z0) for b, h in v], tr, mt, x, y, z, yaw, lx, ly); tilted([(-t/2, b, h+z0) for b, h in v], tr[:, ::-1], mt, x, y, z, yaw, lx, ly)
    for x, y in pts:
        z = float(ground_z(x, y))+.05; yaw = th+rnd.gauss(0, .05); lx, ly = rnd.gauss(0, .035), rnd.gauss(0, .055); mt = rnd.choice(stones); w = rnd.uniform(.55, .85); h = rnd.uniform(.6, 1.35); t = rnd.uniform(.09, .16); k = rnd.random(); b = w/2
        if k < .34: top = [(b*math.cos(q), h-b*.55+b*.55*math.sin(q)) for q in np.linspace(0, math.pi, 8)]; slab([(-b, -.35), (b, -.35)]+top, t, mt, x, y, z, yaw, lx, ly)
        elif k < .58: slab([(-b, -.35), (b, -.35), (b, h-b*.8), (b*.55, h-b*.25), (0, h), (-b*.55, h-b*.25), (-b, h-b*.8)], t, mt, x, y, z, yaw, lx, ly)
        elif k < .74: slab([(-b, -.35), (b, -.35), (b, h-.18), (b*.72, h-.16), (b*.6, h), (-b*.6, h), (-b*.72, h-.16), (-b, h-.18)], t, mt, x, y, z, yaw, lx, ly)
        elif k < .90:      # cross on a stepped base
            for q, (s, hh) in enumerate(((.95, .22), (.68, .2), (.45, .2))): slab([(-s/2, -.2 if q == 0 else 0), (s/2, -.2 if q == 0 else 0), (s/2, hh), (-s/2, hh)], s, mt, x, y, z, yaw, lx, ly, [0, .22, .42][q])
            H = rnd.uniform(1.0, 1.7); a = .075; r = .27; slab([(-a, 0), (a, 0), (a*.85, H*.6), (r, H*.6), (r, H*.6+.15), (a*.85, H*.6+.15), (a*.85, H), (-a*.85, H), (-a*.85, H*.6+.15), (-r, H*.6+.15), (-r, H*.6), (-a*.85, H*.6)], .13, mt, x, y, z, yaw, lx, ly, .62)
        else:               # chest tomb
            m.box(x, y, z-.3, 1.95, .95, .42, mt, yaw); m.box(x, y, z+.1, 1.7, .72, .62, mt, yaw); m.box(x, y, z+.72, 2.0, 1.0, .11, "ll_gr1", yaw)
        if .34 < rnd.random() and k < .9 and rnd.random() < .45:        # kerbed grave
            c = np.array([x, y])+1.05*np.array([math.cos(yaw), math.sin(yaw)]); K = rect(c[0], c[1], 1.9, .85, yaw); m.prism(K.difference(K.buffer(-.09, join_style=2)), z-.15, z+.13, mt)
        for _ in range(7):   # tufts the mower misses
            a = rnd.uniform(0, 6.28); r = rnd.uniform(.12, .55); px, py = x+r*math.cos(a), y+r*math.sin(a); H = rnd.uniform(.12, .3); w2 = .05
            for q in range(3): e = rnd.uniform(0, 6.28); c, s = math.cos(e), math.sin(e); m.add([(px-c*w2, py-s*w2, z-.05), (px+c*w2, py+s*w2, z-.05), (px+s*H*.5, py-c*H*.5, z+H)], [(0, 1, 2)], "ll_tuft")
    m.finish(col); return len(pts)

def build(col):
    _mats(); nave(col); aisles(col); lady_chapel(col); jasper_tower(col); prichard_tower(col); chapter_house(col); david_chapel(col); close(col); graves(col)
    import fit; fit.refit(col,[dict(only=("llandaff_chapter_house",),pts=[(0,0),(7.6,7.1),(11.2,10.0),(20.6,16.6)],g=19.45)])      # heights from the laser survey
