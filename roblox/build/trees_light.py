"""Step 3b: light trees, bushes, hedges, lamps, traffic lights and beacons: one model of each, set out by the set-up script."""
from core import *
import pack
from PIL import Image, ImageDraw
R = np.random.default_rng(4)
def leaves():
    """one 512 picture: solid foliage and a loose spray with see-through gaps, in a light and a dark green"""
    S = 512; big = Image.new("RGBA", (S*2, S*2), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    for q, (x0, y0, base, card) in enumerate(((0, 0, (96, 122, 58), 0), (S, 0, (100, 128, 60), 1), (0, S, (66, 90, 46), 0), (S, S, (70, 96, 48), 1))):
        if not card: d.rectangle((x0, y0, x0+S, y0+S), fill=tuple(int(v*.45) for v in base)+(255,))
        for i in range(5200 if not card else 2300):
            if card: a = R.uniform(0, 6.283); r = S*.46*R.uniform(0, 1)**.55*(.8+.2*np.sin(a*5+q)); cx, cy = x0+S/2+r*np.cos(a), y0+S/2+r*np.sin(a)
            else: cx, cy = x0+R.uniform(0, S), y0+R.uniform(0, S)
            t = R.uniform(0, 6.283); L = R.uniform(9, 17); w = L*.42; k = R.uniform(.55, 1.3)*(.75+.5*i/5200); c = tuple(int(np.clip(v*k*(1+R.uniform(-.08, .08)), 0, 255)) for v in base)+(255,); ax, ay = np.cos(t), np.sin(t); P = [(cx+ax*L*.6, cy+ay*L*.6), (cx-ay*w*.6, cy+ax*w*.6), (cx-ax*L*.6, cy-ay*L*.6), (cx+ay*w*.6, cy-ax*w*.6)]
            P = [(min(max(x, x0+1), x0+S-2), min(max(y, y0+1), y0+S-2)) for x, y in P]; d.polygon(P, fill=c)
    im = np.array(big.resize((S, S), Image.LANCZOS)).astype(float); a = im[..., 3:]/255; im[..., :3] = np.where(a > .02, im[..., :3], (78, 100, 50)); im[:14, :14] = (98, 86, 74, 255); Image.fromarray(im.astype("u1"), "RGBA").save(f"{WORK}/tex/leaves.png")
PH = (1+5**.5)/2; V0 = np.array([(-1,PH,0),(1,PH,0),(-1,-PH,0),(1,-PH,0),(0,-1,PH),(0,1,PH),(0,-1,-PH),(0,1,-PH),(PH,0,-1),(PH,0,1),(-PH,0,-1),(-PH,0,1)])/np.hypot(1, PH); F0 = np.array([(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)])
def lobe(c, r, dark):
    v = V0*(1+R.uniform(-.16, .16, (12, 1)))*r+c; t = v[F0]; e = t[:,1]-t[:,0]; L = np.linalg.norm(e, axis=1); f = t[:,2]-t[:,0]; x = (f*e).sum(1)/L; y = np.sqrt(np.maximum((f*f).sum(1)-x*x, 0)); m = max(L.max(), y.max())*1.05; q = .5/max(m, 5.); o = R.uniform(.004, .5-np.minimum(.49, np.c_[np.maximum(L, x), y]*q)-.0, (20, 2)); uv = np.stack([o, o+np.c_[L*q, 0*L], o+np.c_[x*q, y*q]], 1).clip(.035, .495); uv[..., 1] += 0 if dark else .5; return t, uv
def card(c, n, s, dark):
    n = n/np.linalg.norm(n); a = np.cross(n, (0, 0, 1.)); a /= np.linalg.norm(a)+1e-6; b = np.cross(n, a); P = [c+(-a-b)*s/2, c+(a-b)*s/2, c+(a+b)*s/2, c+(-a+b)*s/2]; u0, v0 = .5, 0 if dark else .5; U = [(u0+.004, v0+.004), (u0+.496, v0+.004), (u0+.496, v0+.496), (u0+.004, v0+.496)]; i = [0, 1, 2, 0, 2, 3]; j = [0, 2, 1, 0, 3, 2]; return np.array([P[k] for k in i+j]).reshape(-1, 3, 3), np.array([U[k] for k in i+j]).reshape(-1, 3, 2)
def tube(p, q, r0, r1, n=5):
    p, q = np.array(p, float), np.array(q, float); d = q-p; d /= np.linalg.norm(d); a = np.cross(d, (0, 1., 0)) if abs(d[1]) < .9 else np.cross(d, (1., 0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a); t = np.arange(n)*2*np.pi/n; c = np.cos(t)[:,None]*a+np.sin(t)[:,None]*b; A, B = p+c*r0, q+c*r1; k = np.roll(np.arange(n), -1); return np.concatenate([np.stack([A, A[k], B[k]], 1), np.stack([A, B[k], B], 1)])
def tree(h, r, lobes, dark, base, cards=8, trunk=.03):
    T = [];  U = []; L = []
    if trunk: L = [tube((0, 0, -.4), (0, 0, h*base+.8), h*trunk, h*trunk*.55)]
    for (x, y, z, s) in lobes: t, u = lobe(np.array((x*r, y*r, z*h)), np.array((s*r, s*r, s*r*1.0 if h < 3*r else s*h*.32)), dark); T.append(t); U.append(u)
    for i in range(cards): a = i*2.4; z = R.uniform(-.25, .75); n = np.array((np.cos(a)*np.sqrt(1-z*z), np.sin(a)*np.sqrt(1-z*z), z)); x, y, zz, s = lobes[i % len(lobes)]; t, u = card(np.array((x*r, y*r, zz*h))+n*s*r*.82, n+R.normal(0, .5, 3), s*r*1.5, dark); T.append(t); U.append(u)
    return np.concatenate(T), np.concatenate(U), (np.concatenate(L) if L else None)
def main():
    leaves(); g = GLB(); lm = g.material("leaves", image=f"{WORK}/tex/leaves.png", alpha=True, double=False); META = {}
    def add(name, P, uv, m, smooth): n = g.add(name, P, uv, m, smooth); V = studs(P).reshape(-1, 3); META[name] = [*(np.ptp(V, axis=0)).round(4).tolist(), *((V.min(0)+V.max(0))/2).round(4).tolist()]; pack.REPORT[name] = (n, 1)
    rnd = [(0, 0, .72, .62), (.42, .12, .56, .55), (-.32, .36, .55, .55), (-.1, -.42, .52, .55)]
    for n, h, r, lo, dark, base, cards in (("T_round", 15.5, 6.6, rnd, 1, .34, 9), ("T_sycamore", 16.5, 6.2, [(0,0,.74,.6),(.4,-.2,.5,.6),(-.42,.1,.48,.58)], 0, .28, 9), ("T_lime", 19, 4.9, [(0,0,.80,.55),(.22,.1,.55,.78),(-.2,-.15,.38,.8)], 0, .22, 9), ("T_birch", 13.8, 3.2, [(0,0,.76,.62),(.1,.1,.48,.85)], 0, .3, 7), ("T_cherry", 7.4, 2.6, [(0,0,.74,.72),(.25,-.2,.52,.75)], 0, .34, 6), ("T_cypress", 14.8, 2.9, [(0,0,.24,.95),(0,0,.52,.72),(0,0,.82,.42)], 1, .08, 3), ("T_shrub", 2.8, 1.9, [(0,0,.42,.72),(.4,.2,.34,.55)], 1, 0, 3)):
        t, u, w = tree(h, r, lo, dark, base, cards, .0 if n == "T_shrub" else .022); 
        if w is not None: t = np.concatenate([t, w]); u = np.concatenate([u, np.tile((.013, .987), (len(w), 3, 1))])   # the trunk uses a patch of bark in the picture's corner
        add(n, t, u, lm, True)
    P = pack.cube((0, 0, .6), 1.)*0; b = np.array([(x, y, z) for z in (-.3, 1.42) for y in (-.42, .42) for x in (-1.5, 1.5)]); P = b[np.array([(0,2,1),(1,2,3),(4,5,6),(5,7,6),(0,1,4),(1,5,4),(2,6,3),(3,6,7),(0,4,2),(2,4,6),(1,3,5),(3,7,5)])]; ax = np.array([[0,1],[0,1],[0,1],[0,1],[0,2],[0,2],[0,2],[0,2],[1,2],[1,2],[1,2],[1,2]]); uv = np.stack([P[np.arange(12)[:,None], np.arange(3)[None], ax[:, :1]], P[np.arange(12)[:,None], np.arange(3)[None], ax[:, 1:]]], -1); uv = (uv-uv.min((0, 1)))/3.2*.49+.004; add("T_hedge", P, uv, lm, False)
    def box(c, s): x = pack.cube((0, 0, 0), 1.); return x*np.array(s)+np.array(c)
    add("T_lamp", np.concatenate([tube((0,0,-.3),(0,0,8),.09,.045,6), tube((0,0,7.95),(.8,0,8.08),.035,.03,4), box((1.02,0,8.04),(.62,.26,.09))]), np.zeros((12+8+12, 3, 2)), g.material("lamp", (150, 154, 156)), False)
    ln = np.concatenate([tube((0,0,-.3),(0,0,.95),.17,.09,6), tube((0,0,.95),(0,0,3.7),.055,.045,5), tube((0,0,3.74),(0,0,4.25),.13,.22,6), tube((0,0,4.25),(0,0,4.6),.26,.03,6)]); add("T_lantern", ln, np.zeros((len(ln), 3, 2)), g.material("lantern", (44, 46, 48)), False)
    # traffic light facing -X (drivers going +X see it) and a zebra-crossing beacon
    sg = np.concatenate([tube((0,0,-.3),(0,0,3.3),.057,.057,6), box((.02,0,2.75),(.22,.34,1.05))]); add("T_signal", sg, np.zeros((len(sg), 3, 2)), g.material("signal", (38, 40, 42)), False)
    for n, z, c in (("T_signal_red", 3.08, (214, 48, 38)), ("T_signal_amber", 2.75, (150, 104, 30)), ("T_signal_green", 2.42, (40, 110, 72))): q = tube((-.10,0,z), (-.16,0,z), .1, .1, 8); cap = np.stack([np.broadcast_to((-.16, 0, z), (8, 3)), q[8:, 2], q[8:, 1]], 1); q = np.concatenate([q, cap]); add(n, q, np.zeros((len(q), 3, 2)), g.material(n, c), False)
    q = tube((0,0,-.3),(0,0,2.5),.05,.05,6); add("T_beacon", q, np.zeros((len(q), 3, 2)), g.material("beacon", (225, 225, 222)), False); q = V0[F0]*.19+(0, 0, 2.68); add("T_beacon_globe", q, np.zeros((20, 3, 2)), g.material("globe", (240, 160, 40)), True)
    pack.finish(g, "5_trees_and_lamps.glb"); json.dump(META, open(f"{WORK}/data/templates.json", "w"))
main()
