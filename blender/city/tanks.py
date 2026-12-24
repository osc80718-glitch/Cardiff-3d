"""Round storage tanks and silos (the fuel and chemical farm on the docks, and a few elsewhere): the map lists them as plain round buildings. Heights from the laser survey."""
import os, sys, functools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *

@functools.lru_cache(None)
def find():
    """id -> (x, y, radius, height) of every round, nameless shape that stands 3 to 30 m tall"""
    from survey import have, above
    if not have(): return {}
    ex, _ = reserved(); out = {}
    for r in table("building"):
        if r["id"] in ex or pname(r) or r.get("class") or r.get("subtype"): continue
        p = max(polys(geom_xy(r["geometry"])),key=lambda q:q.area); a = p.area
        if not 25<a<1300 or len(p.exterior.coords)<14 or 4*math.pi*a/p.length**2<.955: continue
        c = p.centroid; R = math.sqrt(a/math.pi); t = np.linspace(0,2*math.pi,24); h = float(np.percentile(above(c.x+R*.6*np.cos(t),c.y+R*.6*np.sin(t)),70))
        if 3<h<30: out[r["id"]] = (c.x,c.y,R,h)
    return out

def build(col, crop=None):
    for n,c in(("tk_white",(206,208,204)),("tk_grey",(150,156,158)),("tk_green",(150,166,152)),("tk_dark",(92,98,102))): mat(n,c,.45,.15,kind="plain")
    mb = MB("city_tanks"); N = 40
    for i,(x,y,R,h) in sorted(find().items()):
        if crop and not(crop[0]<x<crop[2] and crop[1]<y<crop[3]): continue
        s = sum(map(ord,i)); z = float(ground_z(x,y)); m = ("tk_white","tk_white","tk_grey","tk_green")[s%4]; ring = lambda r,q,n=N: [(x+r*math.cos(2*math.pi*k/n),y+r*math.sin(2*math.pi*k/n),q) for k in range(n)]
        def band(r0,z0,r1,z1,mm): V = ring(r0,z0)+ring(r1,z1); mb.add(V,[(k,(k+1)%N,(k+1)%N+N,k+N) for k in range(N)],mm)
        band(R+.25,z-1,R+.25,z+.15,"concrete"); band(R+.25,z+.15,R,z+.15,"concrete"); w = max(3,round(h/2.1))
        for k in range(w): a, b = z+.15+(h-.15)*k/w, z+.15+(h-.15)*(k+1)/w; band(R,a,R,b-.05,m); band(R+.018,b-.05,R+.018,b,"tk_dark" if k==w-1 else m)      # plates and weld seams
        if s%5!=0 or R<5: band(R+.06,z+h,R*.12,z+h+R*.13,m); mb.add(ring(R*.12,z+h+R*.13),[tuple(range(N))],m)       # cone roof
        else: band(R,z+h,R-.15,z+h-1.2,"tk_dark"); mb.add(ring(R-.15,z+h-1.2),[tuple(range(N))],"tk_grey")            # floating roof
        if R>4:                                                                  # handrail round the rim and a stair that winds up the side
            n = max(12,int(R*2.2))
            for k in range(n): u = 2*math.pi*k/n; mb.box(x+(R-.1)*math.cos(u),y+(R-.1)*math.sin(u),z+h,.05,.05,1.05,"tk_dark")
            for q in(.55,1.05): band(R-.12,z+h+q-.025,R-.12,z+h+q+.025,"tk_dark")
            st = int(h/.24); u0 = s%628/100
            for k in range(st): u = u0+k*.27/R; r = R+.4; mb.box(x+r*math.cos(u),y+r*math.sin(u),z+h*(k+1)/st-.05,.75,.27,.05,"tk_grey",u)
            for q in range(st//4): u = u0+q*4*.27/R; r = R+.78; mb.box(x+r*math.cos(u),y+r*math.sin(u),z+h*(q*4+1)/st,.04,.04,1.0,"tk_dark",u)
        else:
            u = s%628/100
            for d in(-.2,.2): mb.box(x+(R+.2)*math.cos(u)-d*math.sin(u),y+(R+.2)*math.sin(u)+d*math.cos(u),z,.05,.05,h+1,"tk_dark",u)
            for k in range(int(h/.3)): mb.box(x+(R+.2)*math.cos(u),y+(R+.2)*math.sin(u),z+.3*k,.03,.4,.03,"tk_dark",u)
    return mb.finish(col)
