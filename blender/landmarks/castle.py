"""Cardiff Castle: Roman-style curtain wall, motte + shell keep, south gate towers, Burges west range, Clock Tower, Animal Wall.
Plans are the mapped footprints in data/; heights are relative to G (castle ground, ~12.3 m) and mostly estimates."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from shapely.geometry import Point
from shapely.ops import unary_union, substring
import random, shapely.affinity

G = 11.7
# ---- castle materials: name -> (sRGB, roughness, metallic, texture kind)
OWN = {
 "castle_lias": ((166,162,146),.93,0,"ashlar"), "castle_brown": ((112,97,76),.95,0,"rubble"), "castle_tile": ((150,66,48),.8,0,"plain"), "castle_shutter": ((84,86,104),.7,0,"boards"), "castle_roman": ((122,110,90),.95,0,"rubble"), "castle_red": ((136,82,68),.9,0,"ashlar"),
 "castle_ashlar": ((119,101,76),.88,0,"ashlar"), "castle_dress": ((146,130,102),.88,0,"plain"), "castle_keep": ((172,165,146),.95,0,"rubble"), "castle_keep_top": ((118,116,98),.95,0,"ground"),
 "castle_slate": ((78,80,86),.6,0,"slate"), "castle_lead": ((152,160,166),.42,.45,"ribs"), "castle_leadp": ((136,142,147),.5,.3,"plain"),
 "castle_oak": ((94,76,60),.8,0,"boards"), "castle_animal": ((172,164,146),.9,0,"plain"),
 "castle_blue": ((52,72,112),.6,0,"plain"), "castle_scarlet": ((136,54,46),.65,0,"plain"), "castle_green": ((62,96,70),.65,0,"plain"), "castle_white": ((214,208,192),.7,0,"plain"),
 "castle_gilt": ((190,150,72),.38,.75,"plain"), "castle_skin": ((190,156,130),.75,0,"plain"), "castle_turf": ((90,110,58),.95,0,"ground"), "castle_turf_d": ((80,98,52),.95,0,"ground"),
 "castle_moat": ((44,52,40),.08,0,"water"), "castle_void": ((24,23,22),.95,0,None),
}
def M(n):
    if n in OWN: c,r,m,k=OWN[n]; return mat(n,c,r,m,k)
    return mat(n)
rng = random.Random(1866)

# ---------------------------------------------------------------- geometry helpers
def ccw(p): return np.asarray(shapely.geometry.polygon.orient(p,1.0).exterior.coords)[:-1,:2]
def edges(p):
    a=ccw(p); return [(a[i],a[(i+1)%len(a)]) for i in range(len(a))]
def ngon(cx,cy,r,n=8,rot=None):
    rot=math.pi/n if rot is None else rot
    return Polygon([(cx+r*math.cos(rot+2*math.pi*i/n),cy+r*math.sin(rot+2*math.pi*i/n)) for i in range(n)])
def grow(p,d): return p.buffer(d,join_style="mitre",mitre_limit=3)
def unit(v): v=np.array(v,float); return v/np.linalg.norm(v)
def arch(w,h,k,n=6):
    """opening outline (CCW), centred on s=0, sill at 0"""
    a=w/2
    if k in("rect","loop"): return [(-a,0),(a,0),(a,h),(-a,h)]
    if k=="round": sp=h-a; return [(-a,0)]+[(a,0)]+[(a*math.cos(t),sp+a*math.sin(t)) for t in np.linspace(0,math.pi,2*n-1)]
    if k=="tudor": R=.3*w; s=h-R; return [(-a,0),(a,0),(a,s),(.8*a,s+.55*R),(0,h),(-.8*a,s+.55*R),(-a,s)]
    R=max(min(.87*w,.62*h),a*1.02); s=h-R; c=(R*R-a*a)/w; r=a+c; t1=math.atan2(R,c)
    right=[(-c+r*math.cos(t),s+r*math.sin(t)) for t in np.linspace(0,t1,n)]
    return [(-a,0),(a,0)]+right+[(-x,z) for x,z in right[-2::-1]]
MASS=[]   # (polygon, z top): stops windows opening into a neighbouring block
def blocked(x,y,z): return any(t>z+.2 and p.contains(Point(x,y)) for p,t in MASS)

class CB(MB):
    def finish(s,col,smooth=False):
        s.mats=[M(m) if isinstance(m,str) else m for m in s.mats]; return super().finish(col,smooth)
    # ---- plane-local frame: s along the wall, z up, o outwards
    def frame(s,p,q):
        p,q=np.array(p[:2],float),np.array(q[:2],float); d=unit(q-p); n=np.array([d[1],-d[0]])
        return lambda u,z,o=0.:(p[0]+d[0]*u+n[0]*o,p[1]+d[1]*u+n[1]*o,z)
    def lpoly(s,F,poly,o,m):
        for g in polys(poly): v,t=earcut(g); s.add([F(x,z,o) for x,z in v],t,m)
    def lrim(s,F,ring,o0,o1,m):
        """edge band of a CCW ring from o0 (front) to o1 (behind), facing the ring's inside; reverse the ring for outside"""
        n=len(ring); s.add([F(x,z,o0) for x,z in ring]+[F(x,z,o1) for x,z in ring],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
    def lbar(s,F,s0,s1,z0,z1,o0,o1,m):
        v=[F(s0,z0,o1),F(s1,z0,o1),F(s1,z1,o1),F(s0,z1,o1),F(s0,z0,o0),F(s1,z0,o0),F(s1,z1,o0),F(s0,z1,o0)]
        s.add(v,[(0,1,2,3),(1,5,6,2),(4,0,3,7),(3,2,6,7),(4,5,1,0)],m)
    def window(s,F,o,m):
        """one opening: splayed reveal, recessed panes (each its own island), tracery bars, dressed surround, sill and hood"""
        ring=[(x+o["s"],z+o["z"]) for x,z in arch(o["w"],o["h"],o["k"])]; P=Polygon(ring); loop=o["k"]=="loop"; d=o.get("d",.6 if loop else .28); f=o.get("f",.17); fm=o.get("fm","castle_dress")
        s.lrim(F,ring,0,-d,fm if f else m); L=o.get("l",1); b=.10; w,h=o["w"],o["h"]; x0=o["s"]-w/2
        trs=[o["z"]+t*h for t in o.get("t",())]; xs=[x0+w*i/L for i in range(L+1)]; zs=[o["z"]]+trs+[o["z"]+h]
        if loop and not o.get("g"): s.lpoly(F,P,-d,"castle_void")
        elif not o.get("open"):
            for a,c in zip(xs,xs[1:]):
                for e,g in zip(zs,zs[1:]): s.lpoly(F,P.intersection(sbox(a,e,c,g)),-d,o.get("g","window"))
        if f:
            Q=P.buffer(f,join_style="mitre",mitre_limit=1.6).intersection(sbox(o["s"]-9,o["z"],o["s"]+9,o["z"]+99))
            s.lpoly(F,Q.difference(P),.045,fm); r=[tuple(c) for c in ccw(Q)]; s.lrim(F,r[::-1],.045,0,fm); s.lrim(F,ring,.045,0,fm)
            if not loop and w>.6:
                s.lbar(F,x0-f-.05,x0+w+f+.05,o["z"]-.16,o["z"],0,.13,fm)
                if o.get("hood",o["k"]!="rect"):
                    H=P.buffer(f+.11,join_style="mitre",mitre_limit=1.5).difference(P.buffer(f,join_style="mitre",mitre_limit=1.6)).intersection(sbox(o["s"]-9,o["z"]+h*.55,o["s"]+9,o["z"]+99))
                    for g in polys(H): s.lpoly(F,g,.13,fm); s.lrim(F,[tuple(c) for c in ccw(g)][::-1],.13,0,fm)
        for i in range(1,L):
            x=xs[i]; top=P.intersection(LineString([(x,o["z"]-1),(x,o["z"]+h+1)])).bounds[3]; s.lbar(F,x-b/2,x+b/2,o["z"],top,-d-.02,-d+.14,fm)
        for tz in trs: s.lbar(F,x0,x0+w,tz-b/2,tz+b/2,-d-.02,-d+.12,fm)
        if L>1 and o["k"]=="pointed":     # small arched heads to each light: simple plate tracery in the arch
            lw=w/L; R=max(min(.87*w,.62*h),w*.51); zs0=o["z"]+h-R; hd=sbox(x0,zs0-lw*.15,x0+w,o["z"]+h).intersection(P)
            for i in range(L): hd=hd.difference(Polygon([(x+xs[i]+lw/2,z+zs0-lw*.9) for x,z in arch(lw-b,lw*1.75,"pointed",4)]))
            c=Point(o["s"],zs0+R*(.55 if L==2 else .62)); hd=hd.difference(c.buffer(min(.19*w,.42),quad_segs=3)); hd=unary_union([g for g in polys(hd) if g.area>.002])
            s.lpoly(F,hd,-d+.11,fm)
            for g in polys(hd):
                for r in g.interiors: s.lrim(F,[tuple(c) for c in ccw(Polygon(r))],-d+.11,-d,fm)
    def wface(s,p,q,z0,z1,m,ops=()):
        """wall face p->q (outside on the right) with real recessed openings"""
        L=float(np.hypot(q[0]-p[0],q[1]-p[1])); F=s.frame(p,q); face=sbox(0,z0,L,z1); cut=[]
        for o in ops:
            r=Polygon([(x+o["s"],z+o["z"]) for x,z in arch(o["w"],o["h"],o["k"])])
            if not sbox(.05,z0+.02,L-.05,z1-.02).contains(r) or any(c.distance(r)<.05 for c in cut): continue
            cut.append(r); s.window(F,o,m)
        s.lpoly(F,face.difference(unary_union(cut)) if cut else face,0,m)
    def batter(s,poly,z0,z1,out,m,top=None):
        """sloping masonry base: spreads by `out` at z0 and dies into the wall at z1"""
        lo,hi=grow(poly,out),poly; a,b=ccw(lo),ccw(hi)
        if len(a)!=len(b): s.walls(lo,z0,(z0+z1)/2,m); s.flat(lo.difference(hi),(z0+z1)/2,"castle_dress"); return
        k=min(range(len(b)),key=lambda i:np.hypot(*(b[i]-a[0]))); b=np.roll(b,-k,0); n=len(a)
        s.add([(*p,z0) for p in a]+[(*p,z1) for p in b],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
        if top: s.band(poly,z1-.08,.16,.09,top)
    def block(s,poly,z0,z1,m,rows=(),top=None,skip=()):
        """storeyed block: rows = [(z above G, w, h, kind, lights, pitch, {extras})] windows on every free edge"""
        for i,(p,q) in enumerate(edges(poly)):
            L=float(np.hypot(*(q-p))); d=(q-p)/L; n=np.array([d[1],-d[0]]); ops=[]
            if i not in skip:
                for z,w,h,k,l,pitch,*ex in rows:
                    if L<w+.7: continue
                    c=max(1,int((L-.4)/pitch))
                    for j in range(c):
                        u=L*(j+.5)/c; x,y=p+d*u+n*.6
                        if not blocked(x,y,G+z): ops.append(dict(s=u,z=G+z,w=w,h=h,k=k,l=l,**(ex[0] if ex else {})))
            s.wface(p,q,z0,z1,m,ops)
        s.flat(poly,z1,top or m)
    def band(s,poly,z,h,out,m="castle_dress"):
        """moulded string course: vertical fillet with a weathered (sloped) top"""
        a,b=ccw(grow(poly,out)),ccw(poly)
        if len(a)!=len(b): q=grow(poly,out); s.walls(Polygon(q.exterior),z,z+h,m); r=q.difference(poly); s.flat(r,z+h,m); s.flat(r,z,m,up=False); return
        k=min(range(len(b)),key=lambda i:np.hypot(*(b[i]-a[0]))); b=np.roll(b,-k,0); n=len(a); R=lambda c,zz:[(*p,zz) for p in c]
        s.add(R(b,z)+R(a,z)+R(a,z+h*.55)+R(b,z+h),[(i+t*n,(i+1)%n+t*n,(i+1)%n+(t+1)*n,i+(t+1)*n) for t in range(3) for i in range(n)],m)
    def merlon(s,F,a,b,z,h,t,m,cope,loop=False):
        h+=rng.uniform(-.02,.02)
        s.add([F(a,z,0),F(b,z,0),F(b,z,-t),F(a,z,-t),F(a,z+h,0),F(b,z+h,0),F(b,z+h,-t),F(a,z+h,-t)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
        e=.07; z=z+h; c=.10; k=min(.2,t*.45)
        s.add([F(a-e,z,e),F(b+e,z,e),F(b+e,z,-t-e),F(a-e,z,-t-e),F(a-e,z+c,e),F(b+e,z+c,e),F(b+e,z+c,-t-e),F(a-e,z+c,-t-e),F(a-e,z+c+k,-t/2),F(b+e,z+c+k,-t/2)],
              [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,9,8),(6,7,8,9),(5,6,9),(7,4,8),(3,2,1,0)],cope)
        if loop and b-a>.9: s.window(F,dict(s=(a+b)/2,z=z-h-.25,w=.13,h=h*.85,k="loop",d=.015,f=.10),m)
    def crenel(s,p,q,z,m,h0=.9,hm=.85,t=.45,mw=1.5,gw=.75,cope="castle_dress",loop=False,start=0.,end=0.,base=True):
        """battlemented parapet along p->q, outer face on the line"""
        L=float(np.hypot(q[0]-p[0],q[1]-p[1])); F=s.frame(p,q)
        if L<.3: return
        if base:
            s.add([F(0,z,0),F(L,z,0),F(L,z,-t),F(0,z,-t),F(0,z+h0,0),F(L,z+h0,0),F(L,z+h0,-t),F(0,z+h0,-t)],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
            s.lbar(F,0,L,z+h0-.02,z+h0+.07,-t-.05,.06,cope)
        a,b=start,L-end
        if b-a<.35 or hm<=0: return
        n=max(1,int(round((b-a+gw)/(mw+gw)))); w=(b-a-(n-1)*gw)/n
        if w<.35: n,w=1,b-a
        for i in range(n): s.merlon(F,a+i*(w+gw),a+i*(w+gw)+w,z+h0,hm,t,m,cope,loop)
    def battle(s,poly,z,m,floor="castle_leadp",**k):
        t=k.get("t",.45)
        for p,q in edges(poly): s.crenel(p,q,z,m,start=t,**k)
        if floor: s.flat(grow(poly,-t+.02),z+.15,floor)
    def corbels(s,poly,z,h,out,m,pitch=.75,w=.34):
        """machicolation: stepped brackets carrying a parapet that projects by out, dark slots between"""
        for p,q in edges(poly):
            L=float(np.hypot(*(q-p))); F=s.frame(p,q); n=max(1,int(L/pitch))
            for i in range(n+1):
                c=L*i/n; a,b=c-w/2,c+w/2
                for j in range(3): s.add([F(a,z+h*j/3,0),F(b,z+h*j/3,0),F(b,z+h*(j+.45)/3,out*(j+1)/3),F(a,z+h*(j+.45)/3,out*(j+1)/3),F(b,z+h*(j+1)/3,out*(j+1)/3),F(a,z+h*(j+1)/3,out*(j+1)/3),F(b,z+h*(j+1)/3,0),F(a,z+h*(j+1)/3,0)],[(0,1,2,3),(3,2,4,5),(5,4,6,7),(1,6,4,2),(0,3,5,7)],m)
        s.flat(grow(poly,out).difference(poly),z+h,m,up=False)
    def quoins(s,poly,z0,z1,m="castle_dress",h=.42,w=.62,only=None):
        a=ccw(poly); n=len(a)
        for i in range(n):
            if only and i not in only: continue
            p,c,q=a[i-1],a[i],a[(i+1)%n]; F1,F2=s.frame(p,c),s.frame(c,q); L1=float(np.hypot(*(c-p))); z=z0; k=0
            while z<z1-h*.6:
                j=rng.uniform(.88,1.12); w1,w2=(w*j,w*.55) if k%2 else (w*.55,w*j); hh=min(h,z1-z)-.025; o=.025
                s.add([F1(L1-w1,z,o),F1(L1+o,z,o),F1(L1+o,z+hh,o),F1(L1-w1,z+hh,o)],[(0,1,2,3)],m); s.add([F2(-o,z,o),F2(w2,z,o),F2(w2,z+hh,o),F2(-o,z+hh,o)],[(0,1,2,3)],m); z+=h; k+=1
    def slab(s,p,q,shape,depth,m,inner=None):
        """wall whose elevation is any (s,z) polygon with holes, extruded back by depth: gives through-arches"""
        F=s.frame(p,q)
        for g in polys(shape):
            v,t=earcut(g); s.add([F(x,z,0) for x,z in v],t,m); s.add([F(x,z,-depth) for x,z in v],t[:,::-1],m)
            s.lrim(F,[tuple(c) for c in ccw(g)][::-1],0,-depth,m)
            for r in g.interiors: s.lrim(F,[tuple(c) for c in ccw(Polygon(r))],0,-depth,inner or m)
    def quadroof(s,c4,z0,h,m,kind="hip",inset=.5,gm=None,over=0.,ridge=None):
        """steep roof over 4 corners (CCW) with the ridge parallel to edge 0-1"""
        c=[np.array(p,float) for p in c4]
        if over: k=c[0]; c=[np.array(p) for p in ccw(grow(Polygon(c),over))]; i=min(range(4),key=lambda i:np.hypot(*(c[i]-k))); c=c[i:]+c[:i]
        e0,e1=(c[0]+c[3])/2,(c[1]+c[2])/2; i=0 if kind=="gable" else inset; r0,r1=e0+(e1-e0)*i,e1+(e0-e1)*i
        v=[(*p,z0) for p in c]+[(*r0,z0+h),(*r1,z0+h)]; s.add(v,[(0,1,5,4),(2,3,4,5)],m); s.add(v,[(1,2,5),(3,0,4)],(gm or m) if kind=="gable" else m); s.add([(*p,z0) for p in c],[(3,2,1,0)],m)
        if ridge:
            s.beam((*r0,z0+h),(*r1,z0+h),.12,ridge,6)
            if kind!="gable": [s.beam((*c[a],z0),(*r,z0+h),.09,ridge,5) for a,r in((0,r0),(3,r0),(1,r1),(2,r1))]
        return (*r0,z0+h),(*r1,z0+h)
    def spire(s,poly,z0,z1,m,frac=0.,cap=True,rolls=None):
        """pyramid/frustum over any convex polygon, optional lead rolls on the hips"""
        a=ccw(poly); c=np.array(poly.centroid.coords[0]); n=len(a)
        for i in range(n):
            p,q=a[i],a[(i+1)%n]; s.add([(*p,z0),(*q,z0),(*c,z1)] if frac<=0 else [(*p,z0),(*q,z0),(*(c+(q-c)*frac),z1),(*(c+(p-c)*frac),z1)],[(0,1,2) if frac<=0 else (0,1,2,3)],m)
            if rolls: s.beam((*p,z0),(*(c+(p-c)*max(frac,.01)),z1),.06,rolls,5)
        if frac>0 and cap: s.add([(*(c+(p-c)*frac),z1) for p in a],[tuple(range(n))],m)
    def finial(s,x,y,z,h,m="castle_gilt",r=.05):
        s.frustum(x,y,z,z+h,r,r*.35,m,6); s.ell((x,y,z+h*.35),(r*2.6,r*2.6,r*2.2),m,8,5); s.ell((x,y,z+h*.62),(r*1.5,)*3,m,6,4)
    def ell(s,c,r,m,n=8,k=5,R=None):
        c=np.array(c,float); V=[(0,0,-1)]+[(math.cos(p)*math.cos(t),math.cos(p)*math.sin(t),math.sin(p)) for p in [-math.pi/2+math.pi*j/k for j in range(1,k)] for t in [2*math.pi*i/n for i in range(n)]]+[(0,0,1)]
        V=np.array(V)*np.array(r,float); V=V@np.array(R).T if R is not None else V; T=len(V)-1
        f=[(0,1+(i+1)%n,1+i) for i in range(n)]+[(1+j*n+i,1+j*n+(i+1)%n,1+(j+1)*n+(i+1)%n,1+(j+1)*n+i) for j in range(k-2) for i in range(n)]+[(T,T-n+i,T-n+(i+1)%n) for i in range(n)]
        s.add(V+c,f,m)
    def limb(s,p,q,r0,r1,m,n=6):
        p,q=np.array(p,float),np.array(q,float); d=q-p; L=np.linalg.norm(d); d=d/max(L,1e-6); u=np.cross(d,[0,0,1] if abs(d[2])<.95 else [1,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u)
        A=[(math.cos(2*math.pi*i/n),math.sin(2*math.pi*i/n)) for i in range(n)]
        s.add([p+r0*(a*u+b*w) for a,b in A]+[q+r1*(a*u+b*w) for a,b in A],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))],m)
    def tube(s,pts,r,m,n=6):
        for a,b,r0,r1 in zip(pts,pts[1:],r,r[1:]): s.limb(a,b,r0,r1,m,n)
    def chimney(s,x,y,z0,z1,w,d,rot,m,pots=2):
        s.box(x,y,z0,w,d,z1-z0,m,rot); s.box(x,y,z1-.55,w+.12,d+.12,.12,"castle_dress",rot); s.box(x,y,z1,w+.24,d+.24,.22,"castle_dress",rot)
        for i in range(pots): t=(i-(pots-1)/2)*(w/pots); h=rng.uniform(.7,.95); s.frustum(x+t*math.cos(rot),y+t*math.sin(rot),z1+.22,z1+.22+h,.17,.12,"terracotta",9)

# ---------------------------------------------------------------- curtain walls
# outer and inner face polylines read off the mapped wall outline (outside on the right of the outer line)
OUT_E=[(-185.4,499.6),(-149.6,509.0),(-144.1,510.6),(-104.6,521.7),(-105.8,525.2),(-116.7,568.0),(-118.2,573.2),(-129.0,616.1),(-130.3,621.8),(-142.0,664.2),(-143.3,669.4),(-155.6,715.0)]
OUT_N=[(-155.6,715.0),(-159.5,714.9),(-198.4,704.8),(-203.8,703.6),(-237.6,694.8)]
IN_E=[(-183.9,503.4),(-170.4,508.4),(-145.3,515.1),(-122.4,520.6),(-110.9,523.7),(-110.2,525.1),(-114.7,543.5),(-133.6,617.5),(-150.2,679.1),(-158.5,710.1),(-159.7,710.8),(-224.5,693.5),(-227.1,694.7),(-236.7,692.2)]
OUT_NW=[(-251.4,691.4),(-286.3,682.3),(-291.6,680.9),(-334.2,670.2),(-328.2,644.8)]
IN_NW=[(-250.6,688.7),(-294.1,677.0),(-330.0,668.0),(-324.8,645.6)]
OUT_W=[(-326.7,639.2),(-318.7,602.8),(-312.0,572.5),(-308.8,560.8)]; IN_W=[(-323.7,639.9),(-316.1,606.9),(-310.1,579.2),(-305.4,562.0)]
BASTIONS=[(-201.2,704.4),(-157.0,714.2),(-141.6,667.0),(-129.0,619.0),(-117.0,570.6),(-106.3,522.4),(-146.4,509.4),(-289.0,682.2),(-332.4,669.6)]
WALK=7.3     # wall-walk above ground (est.)

def curtain(mb,out,inn,walk=WALK,roman=True,gallery=True,seed=0,inner_h=.95,mw=1.9,gw=.95):
    r=random.Random(seed); body=Polygon(list(out)+list(inn)[::-1]).buffer(0); z0=base_z(body)-1; ztop=G+walk
    mb.flat(body,ztop,"paving_dark"); hr=r.uniform(1.4,2.6); d=.0
    for p,q in zip(out,out[1:]):
        p,q=np.array(p,float),np.array(q,float); L=float(np.hypot(*(q-p)))
        if L<.5: continue
        n=max(1,int(round(L/5.2))); F=mb.frame(p,q)
        for i in range(n):
            a,b=L*i/n,L*(i+1)/n; pa,pb=p+(q-p)*i/n,p+(q-p)*(i+1)/n; g=ground_z(*((pa+pb)/2)); old=hr
            if roman:      # surviving Roman facing, slightly proud and battered, under the red marker course
                hr=min(3.6,max(.9,hr+r.choice([-.7,-.4,0,0,.4,.7]))); zr=g+hr
                mb.add([F(a,z0,.34),F(b,z0,.34),F(b,zr,.05),F(a,zr,.05)],[(0,1,2,3)],"castle_roman"); mb.lbar(F,a,b,zr-.02,zr+.11,0,.075,"castle_red")
                if i and abs(old-hr)>.1:
                    lo,hi=sorted((g+old,zr)); mb.lbar(F,a-.06,a+.06,lo,hi+.11,0,.085,"castle_red")
            else: zr=z0
            ops=[dict(s=(b-a)/2,z=G+4.75,w=.8,h=1.4,k="round",f=.14,d=.7,g="castle_void")] if gallery and b-a>3 else []
            mb.wface(pa,pb,zr if roman else z0,ztop,"castle_lias",ops)
        if not roman: mb.lbar(F,0,L,z0,G+.9,0,.3,"castle_lias"); mb.lbar(F,0,L,G+.9,G+1.0,0,.24,"castle_dress")
        mb.lbar(F,0,L,ztop-.14,ztop+.08,0,.12,"castle_dress"); mb.crenel(p,q,ztop,"castle_lias",h0=.95,hm=.9,t=.5,mw=mw,gw=gw,loop=not roman)
    I=list(inn)[::-1]
    for p,q in zip(I,I[1:]):
        p,q=np.array(p,float),np.array(q,float); L=float(np.hypot(*(q-p)))
        if L<.3: continue
        n=max(1,int(L/5.2)); ops=[dict(s=L*(i+.5)/n,z=G+4.9,w=1.0,h=1.6,k="round",f=.16,d=.8,g="castle_void") for i in range(n)] if gallery and L>4 else []
        mb.wface(p,q,z0,ztop,"castle_lias",ops); mb.crenel(p,q,ztop,"castle_lias",h0=inner_h,hm=0,t=.35)
    return body

def bastion(mb,x,y,r=3.15,top=9.3,m="castle_lias"):
    g=ngon(x,y,r); z0=ground_z(x,y)-1.2
    mb.batter(g,z0,G+2.2,.5,"castle_roman"); mb.band(g,G+2.15,.13,.1,"castle_red")
    mb.block(g,z0,G+top,m,[(4.7,1.0,1.75,"round",1,3,{"d":.6,"g":"castle_void"})]); mb.quoins(g,G+2.4,G+top-.2,w=.5)
    mb.band(g,G+3.9,.16,.1); mb.band(g,G+top-.18,.24,.16); mb.battle(grow(g,.05),G+top,m,h0=.8,hm=.9,mw=.95,gw=.62)

def build_walls(col):
    mb=CB("castle_walls")
    curtain(mb,OUT_E+OUT_N[1:],IN_E,seed=3); curtain(mb,OUT_NW,IN_NW,seed=8)
    curtain(mb,OUT_W,IN_W,walk=6.0,roman=False,gallery=False,mw=1.5,gw=.8)
    for x,y in BASTIONS: bastion(mb,x,y)
    t=Polygon([(-329.6,644.4),(-328.4,638.7),(-321.5,640.4),(-322.9,646.0)]); mb.batter(t,G-2.4,G+2.0,.5,"castle_lias","castle_dress")
    mb.block(t,G-2.2,G+10.2,"castle_lias",[(3.2,.2,1.3,"loop",1,3),(7.2,.9,1.5,"pointed",2,3.2)]); mb.quoins(t,G+2,G+10); mb.band(t,G+10.05,.2,.14); mb.battle(t,G+10.2,"castle_lias",mw=1.2,gw=.65)
    # ---- North Gate: twin half-octagonal towers, round-arched passage, arcaded gallery over it
    a,b=np.array((-240.0,694.1)),np.array((-248.9,691.8)); u=unit(b-a); out=np.array([u[1],-u[0]]); out=out if out[1]>0 else -out; mid=(a+b)/2
    f0,f1=(mid-u*3+out*1.1,mid+u*3+out*1.1)
    if np.dot(np.array([(f1-f0)[1],-(f1-f0)[0]]),out)<0: f0,f1=f1,f0
    A3=lambda w,h:Polygon([(x+3,z+G-1.0) for x,z in arch(w,h,"round",9)])
    el=sbox(0,G-1.0,6,G+9.6).difference(unary_union([A3(3.3,5.2)]+[Polygon([(x+c,z+G+5.6) for x,z in arch(1.05,2.1,"round")]) for c in(1.35,3,4.65)]))
    mb.slab(f0,f1,el,5.4,"castle_lias","castle_dress"); F=mb.frame(f0,f1); mb.lpoly(F,A3(4.1,5.6).difference(A3(3.3,5.2)).intersection(sbox(0,G-1,6,G+9)),.05,"castle_dress")
    for c in(1.35,3,4.65): mb.window(F,dict(s=c,z=G+5.6,w=1.05,h=2.1,k="round",open=1,d=.1,f=.15),"castle_lias")
    pad=Polygon([f0,f1,f1-out*5.4,f0-out*5.4]); mb.lbar(F,0,6,G+4.95,G+5.12,0,.12,"castle_red"); mb.lbar(F,0,6,G+9.4,G+9.62,0,.14,"castle_dress")
    mb.crenel(f0,f1,G+9.6,"castle_lias",mw=1.25,gw=.7); mb.crenel(f1-out*5.4,f0-out*5.4,G+9.6,"castle_lias",mw=1.25,gw=.7); mb.flat(pad,G+9.7,"castle_leadp"); mb.flat(pad,G+5.35,"castle_oak",up=False); mb.flat(pad,G+5.4,"paving_dark"); mb.flat(pad,ground_z(*mid)+.46,"paving_dark")
    gs=[Polygon(ngon(*c,3.3,8).union(Polygon([c-u*2.9,c+u*2.9,c+u*2.9-out*4.0,c-u*2.9-out*4.0])).exterior).simplify(.05) for c in(a,b)]; MASS.extend((g,G+12) for g in gs)
    for g in gs:
        mb.batter(g,G-1.2,G+2.0,.45,"castle_roman"); mb.band(g,G+1.95,.13,.1,"castle_red")
        mb.block(g,G-1.2,G+11.8,"castle_lias",[(2.6,.4,1.4,"round",1,2.4,{"d":.5}),(5.6,.85,1.9,"round",1,2.0),(8.9,.7,1.4,"round",1,1.7)]); mb.band(g,G+4.95,.2,.12); mb.band(g,G+11.6,.25,.18); mb.battle(grow(g,.05),G+11.8,"castle_lias",h0=.8,hm=.9,mw=1.0,gw=.62)
    p=Polygon([(-97.1,539.8),(-103.7,535.6),(-103.0,534.6),(-96.4,538.7)]); ruin(mb,p,1.1,2.2,1.5,seed=2)
    mb.finish(col)

def ruin(mb,g,lo,hi,cell=1.6,m="castle_keep",seed=0,top="castle_keep_top",drop=.9,zf=None):
    """broken-down masonry: wall faces under a lumpy, turf-capped top that varies smoothly along its length"""
    r=random.Random(seed); ph=[r.uniform(0,6.3) for _ in range(4)]
    H=lambda x,y:lo+(hi-lo)*(.5+.27*math.sin(x*.9+y*.6+ph[0])+.23*math.sin(y*1.7-x*.5+ph[1])+.14*math.sin(x*3.1+ph[2]+y*2.3))
    base=zf or (lambda x,y:ground_z(x,y))
    for p in grid_split(g.buffer(0),cell):
        v,t=earcut(p); mb.add([(x,y,base(x,y)+H(x,y)) for x,y in v],t,top)
    for p in polys(g.buffer(0)):
        p=shapely.geometry.polygon.orient(p.segmentize(cell*.6),1.0)
        for rg in [p.exterior,*p.interiors]:
            a=np.asarray(rg.coords)[:-1]; n=len(a); mb.add([(x,y,base(x,y)-drop) for x,y in a]+[(x,y,base(x,y)+H(x,y)) for x,y in a],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)

# ---------------------------------------------------------------- ground works
def green_poly(): return Polygon(IN_E+[(-243.5,690)]+IN_NW+IN_W+[(-298,564.5),(-292.8,551.2),(-283.6,522.3),(-280,513.3),(-275.8,500.7),(-274.1,491.6),(-272.3,485.2),(-231.8,493.4),(-212.4,498.5),(-207.5,504.6),(-198.8,505.8),(-190.4,499),(-184.3,505.1)]).buffer(0)
KC=np.array((-271.0,632.6)); KTOP=G+10.5          # keep centre and motte top: ~10.7 m motte
STAIR0=np.array((-255.2,599.4)); GATE=np.array((-263.4,615.4)); SU=unit(STAIR0-GATE)
def stair_z(x,y):
    t=np.clip(np.dot(np.array((x,y))-STAIR0,-SU)/np.linalg.norm(GATE-STAIR0),0,1); return G+.45+t*(KTOP-G-.45)
def lump(x,y):
    """uneven ground: a few octaves of sines, about +-1"""
    return .42*math.sin(x*.31+1.3*math.sin(y*.17))+.3*math.sin(y*.43+x*.11+2)+.18*math.sin(x*.97-y*.71)+.10*math.sin(x*1.9+y*2.3)
def weld(mb):
    idx={}; new=[]; mp=[]
    for p in mb.v:
        k=(round(p[0],3),round(p[1],3),round(p[2],2))
        if k not in idx: idx[k]=len(new); new.append(p)
        mp.append(idx[k])
    F,Mm=[],[]
    for f,m in zip(mb.f,mb.m):
        g=[mp[i] for i in f]
        if len(set(g))==len(g): F.append(tuple(g)); Mm.append(m)
    mb.v,mb.f,mb.m=new,F,Mm
def moat_poly():
    return next(max(polys(geom_xy(r["geometry"])),key=lambda g:g.area) for r in table("water") if r["id"].startswith("af0e34a1"))
def build_ground(col):
    moat=moat_poly(); outer0=Polygon(moat.exterior); inner0=Polygon(max(moat.interiors,key=lambda r:Polygon(r).area))
    outer=outer0.buffer(4.6)          # laser survey: water at 8.5 m inside the mapped ring; the motte runs straight down into it, a turf bank climbs to the green (11.7 m) over 4 to 5 m on the other side
    # motte: steep, slightly slumped turf cone with a worn lip and terracettes
    mb=CB("castle_motte"); N,Rn=180,22; ring=[]; kb=ngon(*KC,16.4,40)
    for i in range(N):
        a=2*math.pi*i/N; d=np.array((math.cos(a),math.sin(a))); ray=LineString([KC,KC+d*80]); r0=ray.intersection(kb.exterior).distance(Point(KC)); r1=ray.intersection(inner0.exterior); r1=(r1 if r1.geom_type=="Point" else r1.geoms[0]).distance(Point(KC))
        for j in range(Rn+1):
            t=j/Rn; r=r0+(r1-r0)*t; x,y=KC+d*r; g=8.25; s=.86*t+.14*(t*t*(3-2*t)); amp=math.sin(math.pi*min(1,t*1.05))
            z=KTOP-(KTOP-g)*s+lump(x,y)*.42*amp+.10*math.sin((KTOP-g)*s*5.2+lump(x*.6,y*.6)*3)*amp
            q=np.array((x,y)); along=np.dot(q-STAIR0,-SU); lat=abs(np.dot(q-STAIR0,np.array((-SU[1],SU[0]))))
            if lat<3.0 and along>-1: z=min(z,stair_z(x,y)-.3)
            ring.append((x,y,z))
    mb.add(ring,[(i*(Rn+1)+j,i*(Rn+1)+j+1,((i+1)%N)*(Rn+1)+j+1,((i+1)%N)*(Rn+1)+j) for i in range(N) for j in range(Rn)],"castle_turf")
    mb.add([ring[i*(Rn+1)] for i in range(N)],[tuple(range(N))],"castle_turf"); weld(mb); mb.finish(col,smooth=True)
    # moat: turf banks inside the mapped ring and still, dark water between them
    mb=CB("castle_moat"); wz=8.5; RX=random.Random(4)
    for poly,sgn,prof in((outer,-1,((-.4,-1),(0,None),(1.6,.40),(2.6,.66),(3.6,.89),(4.5,.97),(5.6,1.15))),):
        e=shapely.geometry.polygon.orient(poly,1.0).segmentize(1.4).exterior; a=np.asarray(e.coords)[:-1]; n=len(a); rows=[]
        for k,(off,dz) in enumerate(prof):
            bx=poly.buffer(sgn*off).exterior if off else e; pts=[bx.interpolate(bx.project(Point(p))) for p in a]
            rows+=[(p.x+(RX.uniform(-.12,.12) if k>1 else 0),p.y+(RX.uniform(-.12,.12) if k>1 else 0),(lambda g:g+(.25 if sgn<0 else .11) if dz is None else g-.25 if dz<0 else g+.08-(g+.18-wz+.15)*dz)(ground_z(p.x,p.y))) for p in pts]
        f=[(i+k*n,(i+1)%n+k*n,(i+1)%n+(k+1)*n,i+(k+1)*n) for k in range(len(prof)-1) for i in range(n)]; mb.add(rows,f if sgn<0 else [q[::-1] for q in f],"castle_turf_d")
    mb.flat(outer0.buffer(.4).difference(inner0.buffer(-.4)),wz,"castle_moat"); mb.finish(col)
    # lawn, medieval earth bank against the E / NE / SE walls, path climbing it to the wall-walk
    mb=CB("castle_green"); gp=green_poly().difference(outer.buffer(-.02)).buffer(0); line=LineString([(-146,516.5)]+IN_E[2:-1])
    bank=line.buffer(18.5).intersection(gp).intersection(Polygon([(-146.6,500),(-90,500),(-90,730),(-236.1,730),(-236.1,600),(-146.6,560)]))
    def bz(x,y):
        t=min(line.distance(Point(x,y))/18,1); k=min(1,max(0,(x+146.5)/8)) if y<540 else min(1,max(0,(x+236)/8)) if y>680 else 1
        w=k*(1-t*t*(3-2*t)); return ground_z(x,y)+.25+4.1*w+lump(x,y)*.25*w*(1 if t>.05 else 0)
    for p in grid_split(gp.difference(bank),8): v,t=earcut(p); mb.add([(x,y,ground_z(x,y)+.25) for x,y in v],t,"castle_turf")
    for p in grid_split(bank,2.5): v,t=earcut(p); mb.add([(x,y,bz(x,y)) for x,y in v],t,"castle_turf")
    for p in grid_split(LineString([(-126.2,560),(-126.4,566),(-126.2,573.7),(-124.6,579),(-123.2,583)]).buffer(.9),1.5): v,t=earcut(p); mb.add([(x,y,bz(x,y)+.12) for x,y in v],t,"path")
    weld(mb); mb.finish(col,smooth=True)
    mb=CB("castle_paving"); mb.drape(Polygon([(-197.4,501.5),(-191.3,503),(-187.9,518.6),(-196.5,521.5),(-204,549),(-209.5,551),(-206.5,531),(-211.8,515.2),(-205.8,509.6),(-198.6,508)]),.45,"paving",5)
    for nm,p,q,w in(("w",(-318.6,525.4),(-337.5,530.2),3.0),("n",(-246.6,704.0),(-251.2,722.4),4.0)):   # footbridges at the West and North gates
        p,q=np.array(p),np.array(q); d=unit(q-p); n=np.array((-d[1],d[0])); z=max(ground_z(*p),ground_z(*q))+.42; m="castle_lias" if nm=="w" else "castle_oak"
        c=(p+q)/2; L=float(np.hypot(*(q-p))); r=math.atan2(d[1],d[0]); mb.box(*c,z-.45,L,w,.45,m,r,top="paving" if nm=="w" else "wood_dark")
        for s in(-1,1):
            e=c+n*s*(w/2-.15); o=n*s*(w/2-.15)
            if nm=="w": mb.box(*e,z,L,.3,1.0,m,r); mb.box(*e,z+1.0,L+.1,.42,.12,"castle_dress",r)
            else:
                for i in range(8): mb.box(*(p+(q-p)*(i+.5)/8+o),z,.14,.14,1.15,m,r)
                for h,rr in((1.1,.07),(.6,.05)): mb.beam((*(p+o),z+h),(*(q+o),z+h),rr,m)
    mb.finish(col)

# ---------------------------------------------------------------- keep
KO=[(-264.3,620.2),(-257.2,630.4),(-258.9,639.3),(-264.1,643.9),(-270.3,646.5),(-276.7,645.4),(-282.1,641.4),(-285.0,635.0),(-284.4,626.7),(-279.9,621.5),(-273.8,618.8),(-268.9,618.6)]
KI=[(-270.3,644.4),(-264.6,642.0),(-260.7,638.6),(-259.2,630.6),(-263.4,623.8),(-267.0,622.2),(-269.8,621.1),(-273.5,620.3),(-279.0,623.3),(-282.7,628.0),(-283.4,634.5),(-281.0,639.8),(-276.5,643.3)]
def rough_wall(mb,p,q,z0,z1,m,ops=(),amp=.07,cell=.9,seed=0):
    """old masonry: a gridded face pushed in and out by a few cm, leaving flat margins round the openings"""
    p,q=np.array(p,float),np.array(q,float); L=float(np.hypot(*(q-p))); F=mb.frame(p,q); r=random.Random(seed); cut=[]
    for o in ops:
        P=Polygon([(x+o["s"],z+o["z"]) for x,z in arch(o["w"],o["h"],o["k"])])
        if sbox(.05,z0,L-.05,z1).contains(P): cut.append(P); mb.window(F,o,m)
    keep=unary_union([c.buffer(.45,join_style="mitre") for c in cut]) if cut else Polygon(); nx,nz=max(2,int(L/cell)),max(2,int((z1-z0)/cell)); fa,fb=r.uniform(0,9),r.uniform(0,9)
    def off(x,z):
        if x<.02 or x>L-.02 or z<z0+.02 or z>z1-.02 or (cut and keep.buffer(.02).contains(Point(x,z))): return 0.
        return amp*(.6*math.sin(x*1.1+fa+math.sin(z*.8))+.5*math.sin(z*1.7+fb+x*.6)+.35*math.sin(x*3.7+z*2.9))
    solid=sbox(0,z0,L,z1).difference(keep)
    for i in range(nx):
        for j in range(nz):
            c=sbox(L*i/nx,z0+(z1-z0)*j/nz,L*(i+1)/nx,z0+(z1-z0)*(j+1)/nz); g=c if not cut or not keep.intersects(c) else c.intersection(solid)
            for h in polys(g):
                if h.area>1e-4: v,t=earcut(h); mb.add([F(x,z,off(x,z)) for x,z in v],t,m)
    if cut: mb.lpoly(F,keep.intersection(sbox(0,z0,L,z1)).difference(unary_union(cut)),0,m)
def build_keep(col):
    mb=CB("castle_keep"); O,I=Polygon(KO),Polygon(KI); z=KTOP; H=7.4; K="castle_keep"
    u=SU; v=np.array((-u[1],u[0])); c=GATE-u*3.6
    GH=Polygon([c+u*3.9-v*1.75,c+u*3.9+v*1.75,c+u*1.9+v*3.75,c-u*3.4+v*3.75,c-u*3.4-v*3.75,c+u*1.9-v*3.75]); MASS.append((GH,z+13))
    mb.batter(O,z-1.6,z+1.4,.75,K,"castle_dress")
    for i,(p,q) in enumerate(edges(O)):
        L=float(np.hypot(*(q-p))); d=(q-p)/L; n=np.array((d[1],-d[0])); mid=(p+q)/2+n*.6
        ops=[] if blocked(*mid,z+3) or L<5 else [dict(s=L*.28,z=z+2.6,w=.15,h=1.5,k="loop",f=.13),dict(s=L*.72,z=z+2.6,w=.15,h=1.5,k="loop",f=.13)]+([dict(s=L*.5,z=z+4.6,w=.95,h=1.5,k="pointed",l=2,f=.15,d=.5)] if i%3==1 else [])
        rough_wall(mb,p,q,z+1.2,z+H,K,ops,seed=i)
    mb.quoins(O,z+1.5,z+H+.7,w=.8,only=range(1,11)); mb.band(O,z+H-.15,.2,.1)
    for i,(p,q) in enumerate(edges(O)):    # battlements, worn: some merlons broken down
        L=float(np.hypot(*(q-p))); n=max(2,round((L+.8)/2.5)); w=(L-.8*(n-1))/n; F=mb.frame(p,q); mb.crenel(p,q,z+H,K,h0=.75,hm=0,t=.6,cope=K)
        for k in range(n):
            a=.6 if k==0 else k*(w+.8); b=k*(w+.8)+w; r=rng.random()
            if r<.12: mb.lbar(F,a,b,z+H+.8,z+H+.8+rng.uniform(.15,.45),-.55,-.02,K)
            else: mb.merlon(F,a,b,z+H+.75,.95-rng.uniform(0,.12),.6,K,"castle_dress",loop=True)
    mb.flat(I,z+.12,"castle_turf")
    for i,(p,q) in enumerate(edges(I)): rough_wall(mb,q,p,z-.2,z+H+.02,K,(),amp=.06,cell=1.3,seed=40+i)
    mb.flat(ngon(-271.3,632.6,10.2,40).difference(ngon(-271.3,632.6,8.6,40)),z+.2,"path"); mb.flat(O.difference(I),z+H+.02,"castle_keep_top")
    ruin(mb,unary_union([LineString([(-281.3,632),(-275.5,633.6),(-276.8,641)]).buffer(.45,cap_style="flat")]),.4,1.7,1.0,seed=9,zf=lambda x,y:z)
    # gatehouse tower: taller, half-octagonal front, pointed doorway at the head of the steps
    Hg=13.2
    mb.batter(GH,z-2.2,z+1.6,.5,K,"castle_dress")
    for i,(p,q) in enumerate(edges(GH)):
        L=float(np.hypot(*(q-p))); d=(q-p)/L; n=np.array((d[1],-d[0]))
        if np.dot(n,u)>.95: ops=[dict(s=L/2,z=z+.05,w=1.5,h=2.8,k="pointed",d=1.1,f=.3,g="wood_dark"),dict(s=L/2,z=z+5.0,w=1.35,h=2.3,k="pointed",l=2,t=(.5,)),dict(s=L/2,z=z+9.2,w=1.35,h=2.2,k="pointed",l=2)]
        elif np.dot(n,-u)>.95: ops=[dict(s=L/2,z=z+.05,w=1.7,h=2.9,k="pointed",d=.8,f=.25,g="wood_dark"),dict(s=L/2,z=z+8.6,w=1.2,h=2.0,k="pointed",l=2)]
        elif L<4: ops=[dict(s=L/2,z=z+3.2,w=.16,h=1.5,k="loop",f=.13),dict(s=L/2,z=z+9.2,w=.8,h=1.9,k="pointed")]
        else: ops=[dict(s=L*.5,z=z+9.2,w=1.2,h=2.0,k="pointed",l=2)]
        rough_wall(mb,p,q,z-2.0,z+Hg,K,ops,amp=.045,seed=70+i)
    mb.quoins(GH,z+1.6,z+Hg-.6,w=.7); mb.band(GH,z+4.3,.18,.1); mb.band(GH,z+8.6,.18,.1); mb.corbels(GH,z+Hg-.6,.6,.28,"castle_dress",pitch=.8,w=.3); P=grow(GH,.28)
    mb.battle(P,z+Hg,K,h0=.8,hm=.95,mw=1.15,gw=.65); mb.flat(P,z+Hg+.1,"castle_leadp")
    t=c-u*2.0-v*2.2; T=ngon(*t,1.45); mb.block(T,z+Hg-.5,z+Hg+3.0,K,[(z-G+Hg+1.0,.14,1.0,"loop",1,3,{"f":.1})]); mb.band(T,z+Hg+2.85,.2,.12); mb.battle(T,z+Hg+3.0,K,h0=.45,hm=.6,t=.3,mw=.55,gw=.4)
    # flagpole with the Welsh flag, rippling
    f=c+u*1.0+v*1.2; zt=z+Hg+8.5; mb.frustum(*f,z+Hg,zt,.07,.045,"white_wood",8); mb.ell((*f,zt),(.12,)*3,"castle_gilt",8,5); n=14; W=3.0
    A=lambda s,h,o=0.:(f[0]+.07+s*.93-o*.36,f[1]+s*.36+.16*math.sin(s*2.4+h*.6)*min(1,s)+o*.93,zt-2.1+h-.06*s*s*.4)
    for i in range(n):
        a,b=W*i/n,W*(i+1)/n
        for h0,h1,m in((0,.9,"castle_green"),(.9,1.8,"castle_white")): q=[A(a,h0),A(b,h0),A(b,h1),A(a,h1)]; mb.add(q,[(0,1,2,3)],m); mb.add(q[::-1],[(0,1,2,3)],m)
    dr=Polygon([(.5,.5),(.7,.28),(.9,.5),(1.2,.46),(1.4,.24),(1.62,.46),(2.05,.42),(2.28,.24),(2.42,.56),(2.56,.98),(2.72,1.2),(2.42,1.15),(2.2,.84),(1.76,.94),(1.9,1.5),(1.5,1.26),(1.16,1.55),(1.07,1.03),(.9,1.3),(.5,1.4),(.28,1.17),(.6,1.08),(.65,.8)])
    for g in grid_split(dr,.35): v2,t2=earcut(g); mb.add([A(s,h,.02) for s,h in v2],t2,"castle_scarlet"); mb.add([A(s,h,.02) for s,h in v2],t2[:,::-1],"castle_scarlet"); mb.add([A(s,h,-.02) for s,h in v2],t2,"castle_scarlet"); mb.add([A(s,h,-.02) for s,h in v2],t2[:,::-1],"castle_scarlet")
    # ---- steps, broken flanking walls, well-turret base, timber bridge
    L=float(np.linalg.norm(GATE-STAIR0)); k=54; w=1.35; F=lambda a,b,zz:(*(STAIR0-u*a+v*b),zz); rise=(KTOP-G-.45)/k
    for i in range(k):
        a0,a1=L*i/k,L*(i+1)/k; z1=G+.45+rise*(i+1); j=rng.uniform(-.015,.015); mb.add([F(a0-.03,-w,z1-rise-.02),F(a0-.03,w,z1-rise-.02),F(a0-.03,w,z1+j),F(a0-.03,-w,z1+j),F(a1,-w,z1+j),F(a1,w,z1+j)],[(1,0,3,2),(2,3,4,5)],"castle_dress")
    for s in(-1,1):
        g=Polygon([(STAIR0-u*a+v*b*s) for a,b in((.2,w),(L-.5,w),(L-.5,w+.65),(.2,w+.65))]).buffer(0); ruin(mb,g,.75,1.75,.8,seed=20+s,drop=3.2,zf=stair_z)
        mb.beam(F(.4,s*(w-.12),G+1.45),F(L-.6,s*(w-.12),KTOP+.95),.03,"black_metal",6); [mb.beam(F(a,s*(w-.12),stair_z(*(STAIR0-u*a))),F(a,s*(w-.12),stair_z(*(STAIR0-u*a))+1.0),.022,"black_metal",5) for a in np.linspace(.4,L-.6,9)]
    side=-v if -v[0]<0 else v; w0=STAIR0-u*5.0+side*3.4; W=ngon(*w0,2.0); zz=stair_z(*w0); ruin(mb,W.difference(ngon(*w0,1.25)),.5,1.5,.8,seed=31,drop=6.5,zf=lambda x,y:zz); mb.flat(ngon(*w0,1.3),zz-.6,"castle_void")
    b0,b1=np.array((-246.4,583.8)),STAIR0-u*.2; d=unit(b1-b0); Lb=float(np.hypot(*(b1-b0))); r=math.atan2(d[1],d[0]); n=np.array((-d[1],d[0])); zd=G+.42
    for s in(-1,0,1): mb.box(*((b0+b1)/2+n*s*.95),zd-.38,Lb,.2,.3,"castle_oak",r)
    for i in range(int(Lb/.2)): x=b0+d*(.1+.2*i); mb.box(*x,zd-.08+rng.uniform(-.006,.006),.185,2.5,.07,"wood_dark",r)
    for s in(-1,1):
        o=n*s*1.15
        for i in range(10): x=b0+(b1-b0)*(i+.3)/9.7+o; e=2.6 if i%3==0 else 0; mb.box(*x,zd-e,.14,.14,1.15+e,"castle_oak",r)
        for h in(.35,.7,1.1): mb.beam((*(b0+o),zd+h),(*(b1+o),zd+h),.05,"castle_oak")
    mb.finish(col)
    # ---- ward wall remains, Black Tower -> bridge
    mb=CB("castle_ward_wall"); bdl=lambda i:building(i)[1].buffer(0)
    w1=bdl("5633351b-5bb9-484b-9571-2da9928d1cba").intersection(sbox(-300,530,-200,585.0)).difference(sbox(-300,575,-250,600))
    ruin(mb,w1,.45,1.3,1.8,seed=11); ruin(mb,bdl("4dae75cd-a6a7-4a82-bf9f-9a8572a62742"),.8,2.3,1.6,seed=12); ruin(mb,bdl("ea7241cd-dc7e-45cb-b185-33b12055abc8"),1.8,2.7,1.4,seed=13)
    ruin(mb,LineString([(-205.0,509.0),(-210.0,520.8)]).buffer(1.1,cap_style="flat").difference(sbox(-209.4,513.2,-205.4,517.4)),1.0,2.6,1.4,seed=14); mb.finish(col)

# ---------------------------------------------------------------- south gate group
def shield(mb,F,s,z,w,h,c1,c2,o=.07):
    P=Polygon([(s-w/2,z+h),(s-w/2,z+h*.45),(s-w*.36,z+h*.2),(s,z),(s+w*.36,z+h*.2),(s+w/2,z+h*.45),(s+w/2,z+h)]); r=[tuple(c) for c in ccw(P)]
    mb.lpoly(F,P,o,c1); mb.lrim(F,r[::-1],o,0,"castle_dress"); mb.lpoly(F,P.intersection(LineString([(s-w,z+h*1.05),(s+w,z+h*.15)]).buffer(w*.13)),o+.012,c2)
    R=P.difference(P.buffer(-.055)); mb.lpoly(F,R,o+.03,"castle_gilt"); mb.lrim(F,r[::-1],o+.03,o,"castle_gilt")
def build_south(col):
    mb=CB("castle_south_gate"); S="castle_brown"
    blk=Polygon([(-205.7,495.1),(-196.8,497.1),(-198.8,505.8),(-207.6,503.7)]); wing=Polygon([(-211.4,493.7),(-205.7,495.1),(-207.2,501.5),(-212.8,500.2)]); ann=Polygon([(-204.7,504.4),(-198.8,505.8),(-199.8,509.2),(-205.5,509.0)])
    tur=ngon(-200.4,506.9,2.0); bar=Polygon([(-190.3,498.3),(-185.3,499.4),(-183.6,502.1),(-184.6,505.0),(-185.8,510.2),(-192.8,508.6)])
    MASS.extend([(blk,G+16.5),(wing,G+9),(ann,G+8),(tur,G+20),(bar,G+13.5),(Polygon([(-196.8,497.4),(-190.4,498.9),(-191.5,503.5),(-197.8,501.9)]),G+9.8)]); z0=G-.6
    def tower(p,h,rows,bt=.45,**k):
        mb.batter(p,z0,G+2.6,bt,S,"castle_dress"); mb.block(p,z0,G+h,S,rows); mb.quoins(p,G+2.7,G+h-.2); mb.band(p,G+h-.16,.24,.16); mb.battle(grow(p,.06),G+h,S,**k)
    tower(blk,17.4,[(4.2,.18,1.5,"loop",1,3.6),(7.6,.95,1.9,"pointed",2,4.2),(11.8,.95,1.9,"pointed",2,4.2)],mw=1.35,gw=.75,h0=.9,hm=1.0,loop=True)
    mb.band(blk,G+6.7,.18,.12); mb.band(blk,G+10.9,.18,.12)
    tower(wing,8.6,[(2.9,.8,1.5,"pointed",2,3.0),(5.9,.18,1.2,"loop",1,2.6)],mw=1.2,gw=.7); mb.block(ann,z0,G+8.0,S,[(2.6,.7,1.4,"pointed",1,3)]); mb.battle(ann,G+8.0,S,mw=1.1,gw=.7)
    mb.block(tur,z0,G+19.2,S,[(6,.14,1.2,"loop",1,3,{"f":.1}),(12,.14,1.2,"loop",1,3,{"f":.1}),(17.2,.4,1.3,"pointed",1,3,{"f":.1})]); mb.quoins(tur,G,G+19,w=.45); mb.band(tur,G+19.0,.24,.16); mb.battle(grow(tur,.05),G+19.2,S,h0=.6,hm=.75,t=.35,mw=.7,gw=.45)
    tower(bar,12.6,[(3.6,.18,1.5,"loop",1,3.4),(6.6,.8,1.7,"pointed",2,3.4),(9.8,.8,1.6,"pointed",2,3.4)],mw=1.2,gw=.7)
    # South Gate: pointed carriage arch with two orders, shield panel, portcullis, battlements
    p,q=np.array((-197.0,497.2)),np.array((-190.2,498.8)); L=float(np.hypot(*(q-p))); d=unit(q-p); o=np.array((d[1],-d[0])); ar=lambda w,h:Polygon([(x+L/2,z+G-.5) for x,z in arch(w,h,"pointed",9)])
    F0=mb.frame(p+o*.0,q+o*.0); mb.slab(p,q,sbox(0,G-.6,L,G+9.4).difference(ar(4.3,6.5)),.7,S,"castle_dress"); mb.slab(p-o*.7,q-o*.7,sbox(0,G-.6,L,G+9.4).difference(ar(3.6,6.0)),3.9,S,"castle_dress"); F=F0
    mb.lpoly(F,ar(4.9,6.95).difference(ar(4.3,6.5)).intersection(sbox(0,G,L,G+9)),.06,"castle_dress"); mb.lbar(F,0,L,G+6.75,G+6.95,0,.14,"castle_dress")
    for sx,c1,c2 in((L/2-1.5,"castle_blue","castle_gilt"),(L/2,"castle_scarlet","castle_gilt"),(L/2+1.5,"castle_green","castle_white")): shield(mb,F,sx,G+7.3,.9,1.15,c1,c2)
    pad=Polygon([p,q,q-o*4.6,p-o*4.6]); mb.flat(pad,G+6.4,S,up=False); mb.battle(pad,G+9.4,S,mw=1.3,gw=.7)
    for i in range(10): x=L/2-1.7+3.4*i/9; top=ar(3.6,6.0).intersection(LineString([(x,0),(x,99)])).bounds[3]; mb.beam(F(x,G+4.2,-1.0),F(x,top+.1,-1.0),.05,"castle_oak",4); mb.frustum(*F(x,0,-1.0)[:2],G+4.2,G+4.0,.05,0,"black_metal",4,caps=False)
    for zz in(4.45,4.95): mb.beam(F(L/2-1.75,G+zz,-1.0),F(L/2+1.75,G+zz,-1.0),.05,"castle_oak",4)
    mb.flat(Polygon([p+o*1.2,q+o*1.2,q-o*5,p-o*5]),ground_z(-194,499.5)+.46,"paving_dark")
    for a,b in(((-195.8,497.0),(-194.0,488.9)),((-190.6,496.9),(-189.5,490.1))):   # entrance railings
        a,b=np.array(a),np.array(b); g=ground_z(*a); [mb.beam((*a,g+h),(*b,g+h),.025,"black_metal",4) for h in(.25,1.15)]
        for i in range(48): x=a+(b-a)*(i+.5)/48; mb.beam((*x,g),(*x,g+1.32),.013,"black_metal",3)
    s=Polygon([(-183.7,489.4),(-185.7,488.8),(-185.6,488.3),(-183.5,488.9)]); mb.prism(s,base_z(s)-.3,base_z(s)+1.3,"castle_dress")
    # Interpretation Centre (2008) in the lee of the south wall
    hall=Polygon([(-187.8,518.4),(-185.4,508.2),(-178.9,509.6),(-171.2,511.9),(-159.3,515.1),(-146.7,519.0),(-147.5,526.4),(-152.3,527.8),(-173.8,522.1)])
    zt=G+6.0; g0=base_z(hall); mb.prism(hall,g0-.8,g0+.5,"castle_dress",top="paving"); hi=grow(hall,-.35); mb.prism(grow(hall,.6),zt-.35,zt,"castle_leadp",top="lead",bottom=True); mb.prism(grow(hall,.2),zt-.6,zt-.35,"castle_oak",bottom=True)
    for i,(p,q) in enumerate(edges(hi)):
        L=float(np.hypot(*(q-p))); F=mb.frame(p,q); n=max(1,int(L/1.7)); solid=L*.28 if L>9 else 0
        for k in range(n):
            a,b=L*k/n,L*(k+1)/n
            if a<solid: mb.lpoly(F,sbox(a,g0+.5,b,zt-.6),0,S); continue
            for za,zb in((g0+.5,g0+3.1),(g0+3.1,zt-.6)): mb.lpoly(F,sbox(a,za,b,zb),0,"glass_dark")
            mb.lbar(F,a-.07,a+.07,g0+.5,zt-.6,0,.22,"castle_oak"); mb.lbar(F,a,b,g0+3.03,g0+3.17,0,.1,"castle_leadp")
    mb.finish(col)

# ---------------------------------------------------------------- south and west curtain (Burges, medieval manner) with roofed wall-walk
def covered_wall(mb,out,inn,h=6.6,top=2.35):
    """battlemented wall with arrow loops; a slate-roofed timber gallery runs along the walk behind the merlons"""
    body=Polygon(list(out)+list(inn)[::-1]).buffer(0); z0=base_z(body)-1; z=G+h; mb.flat(body,z,"paving_dark"); S="castle_brown"
    for p,q in zip(out,out[1:]):
        p,q=np.array(p,float),np.array(q,float); L=float(np.hypot(*(q-p))); n=max(1,int(L/6.5)); F=mb.frame(p,q)
        mb.wface(p,q,z0,z,S,[dict(s=L*(i+.5)/n,z=G+2.9,w=.15,h=1.7,k="loop",f=.16) for i in range(n)])
        mb.add([F(0,z0,.75),F(L,z0,.75),F(L,G+2.3,0),F(0,G+2.3,0)],[(0,1,2,3)],S); mb.lbar(F,0,L,G+2.26,G+2.42,0,.09,"castle_dress"); mb.lbar(F,0,L,z-.15,z+.07,0,.14,"castle_dress")
        mb.wface(p,q,z,z+top,S,[])
        m=max(1,int(L/2.7)); mb.beam(F(0,z+top+.02,.42),F(L,z+top+.02,.42),.07,"black_metal",6)
        for i in range(m): x=L*(i+.5)/m; mb.add([F(x-.52,z+top-1.45,.34),F(x+.52,z+top-1.45,.34),F(x+.42,z+top-.02,.10),F(x-.42,z+top-.02,.10),F(x-.52,z+top-1.45,.26),F(x+.52,z+top-1.45,.26),F(x+.42,z+top-.02,.02),F(x-.42,z+top-.02,.02)],[(0,1,2,3),(1,0,4,5),(0,3,7,4),(2,1,5,6)],"castle_shutter")
    I=list(inn)[::-1]
    for p,q in zip(I,I[1:]):
        p,q=np.array(p,float),np.array(q,float); L=float(np.hypot(*(q-p))); mb.wface(p,q,z0,z,S,[]); F=mb.frame(p,q)
        if L<2: continue
        n=max(2,int(L/2.4)); mb.lbar(F,0,L,z,z+.95,-.15,-.03,"castle_oak"); mb.lbar(F,0,L,z+2.15,z+2.35,-.22,.02,"castle_oak")
        for i in range(n+1): x=L*i/n; mb.lbar(F,max(0,x-.09),min(L,x+.09),z,z+2.25,-.2,0,"castle_oak")
        t=float(LineString(out).distance(Point((p+q)/2)))-.6
        for i in range(n):
            a,b=L*i/n,L*(i+1)/n; mb.add([F(a,z+2.3,.3),F(b,z+2.3,.3),F(b,z+4.5,-t*.55),F(a,z+4.5,-t*.55),F(b,z+top,-t-1.05),F(a,z+top,-t-1.05)],[(0,1,2,3),(3,2,4,5),(1,0,5,4)],"castle_slate")
        mb.add([F(0,z+2.3,.3),F(0,z+4.5,-t*.55),F(0,z+top,-t-1.05)],[(0,1,2)],S); mb.add([F(L,z+2.3,.3),F(L,z+top,-t-1.05),F(L,z+4.5,-t*.55)],[(0,1,2)],S)
        mb.beam(F(0,z+4.5,-t*.55),F(L,z+4.5,-t*.55),.11,"castle_tile",6); [mb.box(*F(x,0,-t*.55)[:2],z+4.55,.3,.12,.2,"castle_tile",math.atan2(*(q-p)[::-1])) for x in np.arange(.3,L,.6)]; mb.beam(F(0,z+2.26,.36),F(L,z+2.26,.36),.06,"black_metal",6)

# ---------------------------------------------------------------- west range
def turret(mb,x,y,r,z0,h,m,cap=0.,rows=(),n=8,**k):
    T=ngon(x,y,r,n); mb.block(T,z0,G+h,m,list(rows) or [(j,.14,1.2,"loop",1,3,{"f":.1}) for j in range(3,int(h)-2,4)]); mb.quoins(T,G+.5,G+h-.3,w=.36) if n<=8 else None; mb.band(T,G+h-.2,.26,.16)
    if cap: Q=grow(T,.22); mb.corbels(T,G+h-.45,.45,.2,"castle_dress",pitch=.5,w=.2); mb.spire(Q,G+h,G+h+cap,"castle_slate",rolls="castle_leadp"); mb.finial(x,y,G+h+cap-.2,1.2,"castle_leadp")
    else: mb.battle(grow(T,.06),G+h,m,h0=k.get("h0",.55),hm=k.get("hm",.75),t=.32,mw=k.get("mw",.7),gw=k.get("gw",.45))
def downpipe(mb,p,n,z0,z1):
    x=np.array(p)+np.array(n)*.11; mb.beam((*x,z0),(*x,z1),.055,"black_metal",6); mb.box(*x,z1-.1,.3,.24,.34,"black_metal",math.atan2(n[1],n[0])+math.pi/2)
E5=[(-292.9,549.2,1.35),(-291.5,543.1,1.75),(-289.5,537.6,1.75),(-287.6,532.5,2.05),(-285.2,526.5,1.8)]   # polygonal turrets on the east front, from the outline
def build_west(col):
    A="castle_ashlar"; S="castle_lias"; T5=(.5,)
    clock=Polygon([(-281.5,478.4),(-272.1,481.0),(-274.8,490.4),(-284.1,487.9)])
    apt=Polygon([(-298.0,564.5),(-305.4,562.0),(-304.0,559.4),(-301.5,551.8),(-305.6,550.3),(-303.2,543.5),(-299.4,542.4),(-298.4,539.3),(-300.3,536.1),(-298.0,529.5),(-296.9,529.9),(-294.0,522.0),(-292.4,518.6),(-285.0,521.2),(-283.6,522.3),(-292.8,551.2),(-296.3,561.6)])
    bute=Polygon([(-313.6,556.2),(-311.0,548.4),(-301.5,551.8),(-304.0,559.4)]); butet=Polygon([(-308.8,560.8),(-307.7,557.6),(-304.2,558.8),(-305.4,562.0)])
    oct_=ngon(-302.8,539.4,4.45,8,math.radians(19+22.5)); herb=Polygon([(-302.7,527.8),(-300.1,520.6),(-294.2,522.7),(-296.9,529.9)])
    guest=Polygon([(-294.5,518.0),(-291.3,509.3),(-280.0,513.3),(-283.2,522.0)]); tank=Polygon([(-287.5,510.7),(-285.2,504.5),(-286.3,503.9),(-282.8,495.4),(-276.9,497.2),(-275.8,500.7),(-278.0,506.9),(-280.4,513.1)])
    H=dict(apt=14.8,bute=20.5,butet=26.5,oct=20.5,herb=17.0,guest=24.6,tank=11.5,clock=26.2); z0=G-2.0
    MASS.extend([(clock,G+H["clock"]),(apt,G+H["apt"]),(bute,G+H["bute"]),(butet,G+H["butet"]),(oct_,G+H["oct"]),(herb,G+H["herb"]),(guest,G+H["guest"]),(tank,G+H["tank"])]+[(ngon(x,y,r),G+17.6) for x,y,r in E5])
    # ---- main lodgings / Castle Apartments
    mb=CB("castle_apartments"); mb.batter(apt,z0,G+1.0,.35,S,"castle_dress")
    for p,q in edges(apt):
        L=float(np.hypot(*(q-p))); d=(q-p)/L; n=np.array((d[1],-d[0])); ops=[]
        if n[0]>.8 and L>20:      # long east front: bays between the polygonal turrets
            ts=sorted((float(np.dot(np.array((x,y))-p,d)),r) for x,y,r in E5); lim=[(0.,.2)]+ts+[(L,.2)]
            for (a,ra),(b,rb) in zip(lim,lim[1:]):
                a2,b2=a+ra,b-rb; w=b2-a2; c=(a2+b2)/2
                if w<1.5: continue
                ww=min(2.5,w-.75); l=3 if ww>1.9 else 2
                ops+=[dict(s=c,z=G+1.3,w=ww*.9,h=2.2,k="tudor",l=l,t=(.6,)),dict(s=c,z=G+5.0,w=ww,h=4.3,k="pointed",l=l,t=(.42,)),dict(s=c,z=G+10.7,w=ww*.9,h=2.5,k="tudor",l=l,t=(.55,))]
        else:
            for z,w,h,k,l,pitch in((1.3,1.1,1.9,"tudor",2,3.6),(5.0,1.5,3.2,"pointed",2,3.4),(10.6,1.3,2.4,"tudor",2,3.4)):
                if L<w+.9: continue
                c=max(1,int(L/pitch))
                for j in range(c):
                    u=L*(j+.5)/c; x,y=p+d*u+n*.6
                    if not blocked(x,y,G+z): ops.append(dict(s=u,z=G+z,w=w,h=h,k=k,l=l,t=T5))
        mb.wface(p,q,z0,G+H["apt"],S,ops)
    for z in(4.2,9.8): mb.band(apt,G+z,.2,.12)
    mb.band(apt,G+H["apt"]-.2,.28,.18); mb.battle(apt,G+H["apt"],S,mw=1.25,gw=.7,h0=.8,hm=.8)
    for x,y,r in E5:
        mb.batter(ngon(x,y,r),z0,G+1.0,.3,S)
        turret(mb,x,y,r,z0,17.4,S,rows=[(2.0,.5,1.5,"pointed",1,2,{"f":.1}),(6.0,.55,2.2,"pointed",1,2,{"f":.1}),(11.2,.5,1.6,"pointed",1,2,{"f":.1}),(15.0,.14,1.0,"loop",1,2,{"f":.08})])
        for z in(4.2,9.8,14.6): mb.band(ngon(x,y,r),G+z,.2,.12)
    ue=unit((-9.3,29.0)); rot=math.atan2(ue[1],ue[0]); c=np.array((-291.6,533.8)); mb.gable(*c,G+H["apt"]+.1,24.5,7.2,1.5,"castle_leadp",rot,end=S); mb.gable(-299.8,557.6,G+H["apt"]+.1,8.5,4.6,1.4,"castle_leadp",rot,end=S)
    e=np.array((ue[1],-ue[0]))
    for t in(3.2,17.5): downpipe(mb,np.array((-283.6,522.3))+ue*t+e*.0,e,G,G+14.2)
    mb.finish(col)

    mb=CB("castle_west_towers"); S="castle_brown"
    # ---- Bute Tower: arcade of statues on the west face, taller square turret to its north
    mb.batter(bute,z0,G+2.6,.5,S,"castle_dress")
    mb.block(bute,z0,G+H["bute"],S,[(2.8,.8,1.7,"pointed",2,4.0),(6.4,1.4,2.8,"pointed",2,4.0,{"t":T5}),(11.2,1.4,2.6,"pointed",2,4.0,{"t":T5}),(20.6,1.1,2.1,"pointed",2,3.2)])
    mb.quoins(bute,G+2.7,G+H["bute"]-.9); [mb.band(bute,G+z,.2,.12) for z in(5.4,10.2,14.8,19.4)]; mb.corbels(bute,G+H["bute"]-.8,.8,.35,"castle_dress",pitch=.8); mb.battle(grow(bute,.35),G+H["bute"],S,mw=1.2,gw=.7,h0=.9,hm=.95); mb.flat(grow(bute,.35),G+H["bute"]+.05,"castle_leadp")
    bc=np.array(bute.centroid.coords[0]); br=math.atan2(29.0,-9.3); mb.hip(*bc,G+H["bute"]+2.6,8.6,6.6,2.0,"castle_tile",br); mb.box(*bc,G+H["bute"],8.0,6.0,2.65,"castle_red",br); [mb.chimney(*(bc+unit((-9.3,29.0))*t+unit((29.0,9.3))*1.9),G+H["bute"],G+H["bute"]+6.6,1.3,.9,br,S,2) for t in(-3.2,.6)]      # roof garden with its red tiled shelter
    for p,q in edges(bute):   # statue arcade
        L=float(np.hypot(*(q-p))); d=(q-p)/L; n=np.array((d[1],-d[0]))
        if n[0]>-.8: continue
        F=mb.frame(p,q); c=5; w=L/c; nic=[Polygon([(x+w*(i+.5),z+G+15.5) for x,z in arch(w*.72,3.0,"pointed")]) for i in range(c)]; el=sbox(.1,G+15.1,L-.1,G+19.0).difference(unary_union(nic)); mb.lpoly(F,el,.35,"castle_dress")
        for g in nic: mb.lrim(F,[tuple(k) for k in ccw(g)],.35,0,"castle_dress")
        mb.lrim(F,[tuple(k) for k in ccw(Polygon(el.exterior))][::-1],.35,0,"castle_dress")
        for i in range(c): x,y,_=F(w*(i+.5),0,.18); figure(mb,x,y,G+15.55,2.1,math.atan2(n[1],n[0]),("castle_dress",)*4,None)
    mb.block(butet,z0,G+H["butet"],S,[(z,.14,1.2,"loop",1,2.2) for z in(4,9,14,19)]+[(23.6,.7,1.6,"pointed",1,2.4)]); mb.quoins(butet,G+2,G+H["butet"]-.3,w=.45); mb.band(butet,G+22.9,.2,.12); mb.band(butet,G+H["butet"]-.2,.28,.18); mb.battle(grow(butet,.08),G+H["butet"],S,mw=.8,gw=.5,h0=.7,hm=.8,t=.35)
    # ---- Beauchamp (Octagon) Tower with machicolated parapet and Burges's timber and lead fleche
    mb.batter(oct_,z0,G+3.4,.9,S,"castle_dress"); mb.block(oct_,z0,G+H["oct"],S,[(4.2,.8,1.7,"pointed",2,2.6),(8.4,1.0,2.4,"pointed",2,2.6),(13.6,1.0,2.2,"pointed",2,2.6)]); mb.quoins(oct_,G+3.5,G+H["oct"]-1.2,w=.55); [mb.band(oct_,G+z,.2,.12) for z in(7.2,12.6)]
    mb.corbels(oct_,G+H["oct"]-1.1,1.1,.6,"castle_dress",pitch=.72); P=grow(oct_,.6); mb.flat(P,G+H["oct"]+.05,"castle_leadp"); mb.battle(P,G+H["oct"],S,mw=1.2,gw=.65,h0=1.0,hm=1.05,loop=True)
    O=np.array((-302.8,539.4)); R8=math.radians(19+22.5); f=lambda r:ngon(*O,r,8,R8); z=G+H["oct"]
    for p,q in edges(f(2.5)):                       # open timber lantern under a tall lead spire, with gables and pinnacles round its foot
        L=float(np.hypot(*(q-p))); F=mb.frame(p,q); mb.wface(p,q,z,z+4.4,"castle_oak",[dict(s=L/2,z=z+1.0,w=L*.74,h=3.0,k="pointed",l=2,d=.16,f=.07,fm="castle_leadp",hood=False)]); mb.lbar(F,-.12,.12,z,z+4.4,0,.12,"castle_leadp")
    mb.band(f(2.5),z+4.2,.28,.3,"castle_leadp"); mb.spire(f(2.1),z+4.4,z+18.6,"castle_lead",rolls="castle_leadp")
    for p,q in edges(f(2.35)): m=(p+q)/2; n=unit(m-O); a=math.atan2(n[1],n[0]); mb.box(*(m-n*.45),z+4.4,.9,1.0,1.5,"castle_leadp",a); mb.gable(*(m-n*.5),z+5.9,1.2,1.0,1.7,"castle_lead",a,over=.06); mb.finial(*(m-n*.05),z+7.4,.8,"castle_leadp",.045)
    for p in ccw(f(2.75)): mb.limb((*p,z+2.6),(*p,z+6.4),.17,.10,"castle_leadp",6); mb.finial(*p,z+6.3,1.4,"castle_leadp",.07); mb.limb((*p,z+4.6),(*(O+(p-O)*.62),z+5.6),.07,.07,"castle_leadp",4)
    for p in ccw(f(2.1)):
        n=unit(p-O)
        for t in np.linspace(.18,.92,11): x=p+(O-p)*t; zz=z+4.4+14.2*t; mb.limb((*x,zz),(*(x+n*.24),zz+.2),.06,.03,"castle_leadp",4)   # crockets
    z+=1.2
    mb.finial(*O,z+17.0,2.0,"castle_gilt",.065); turret(mb,-301.3,532.9,1.75,z0,17.8,S,cap=3.2)
    # ---- Herbert Tower: square, raised by Burges, steep slate roof
    mb.batter(herb,z0,G+2.6,.5,S,"castle_dress"); mb.block(herb,z0,G+H["herb"],S,[(3.2,.8,1.7,"pointed",2,3.4),(7.6,1.3,2.6,"pointed",2,3.6,{"t":T5}),(12.2,1.3,2.4,"pointed",2,3.6,{"t":T5}),(16.4,1.0,2.0,"pointed",2,2.7)]); mb.quoins(herb,G+2.7,G+H["herb"]-.8); [mb.band(herb,G+z,.2,.12) for z in(6.6,11.3,15.6)]
    mb.corbels(herb,G+H["herb"]-.7,.7,.3,"castle_dress"); P=grow(herb,.3); mb.battle(P,G+H["herb"],S,mw=1.1,gw=.6,h0=.75,hm=.8,floor=None); mb.flat(P,G+H["herb"]+.05,"castle_leadp")
    def longfirst(p): a=ccw(p); k=0 if np.hypot(*(a[1]-a[0]))>np.hypot(*(a[2]-a[1])) else 1; return [a[(k+i)%4] for i in range(4)]
    hc=np.array(herb.centroid.coords[0]); ha=math.atan2(-7.2,2.6); zz=G+H["herb"]; o=lambda l,w:[tuple(np.array(c)) for c in rect(*hc,l,w,ha).exterior.coords[:-1]]     # huge broached chimney stack
    for (l0,w0,z0_),(l1,w1,z1_) in zip([(6.4,5.2,zz-.3),(6.2,5.0,zz+1.6),(3.3,2.6,zz+7.0),(3.1,2.4,zz+11.6)],[(6.2,5.0,zz+1.6),(3.3,2.6,zz+7.0),(3.1,2.4,zz+11.6),(3.1,2.4,zz+11.6)]):
        A0,A1=o(l0,w0),o(l1,w1); mb.add([(*p,z0_) for p in A0]+[(*p,z1_) for p in A1],[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]+[(4,5,6,7)],S)
    ck=rect(*hc,3.1,2.4,ha); [mb.band(ck,zz+h,.25,.16) for h in(7.0,10.9)]; mb.battle(grow(ck,.12),zz+11.6,S,h0=.5,hm=.6,t=.35,mw=.6,gw=.4); [mb.frustum(*(hc+np.array((math.cos(ha),math.sin(ha)))*t),zz+11.6,zz+13.4,.26,.2,"castle_tile",8) for t in(-.9,0,.9)]
    turret(mb,-294.6,526.1,1.35,z0,18.0,S)
    # ---- Guest Tower: tall gabled slate roof, polygonal stair turret with a cap
    mb.batter(guest,z0,G+2.4,.5,A,"castle_dress"); mb.block(guest,z0,G+H["guest"],A,[(2.9,.9,1.8,"pointed",2,3.8),(6.6,1.4,2.8,"pointed",2,3.9,{"t":T5}),(11.6,1.4,2.6,"pointed",2,3.9,{"t":T5}),(16.4,1.2,2.4,"pointed",2,3.6)]); mb.quoins(guest,G+2.5,G+H["guest"]-.6); [mb.band(guest,G+z,.2,.12) for z in(5.6,10.6,15.4)]
    mb.corbels(guest,G+H["guest"]-.9,.6,.3,"castle_dress",pitch=.6,w=.24); mb.band(guest,G+H["guest"]-.25,.25,.34); g4=longfirst(grow(guest,1.0)); zz=G+H["guest"]; hr=2.0
    mb.prism(grow(guest,.95),zz-.05,zz+.16,"castle_oak",bottom=True); mb.quadroof(g4,zz+.16,hr,"castle_lead","hip",.3,ridge="castle_leadp"); r0=np.array(g4[0]); r1=np.array(g4[1])
    for p,q in edges(guest):                        # arcaded wall-head below the eaves
        L=float(np.hypot(*(q-p))); F=mb.frame(p,q); n=max(3,int(L/1.45)); w=L/n
        for i in range(n): mb.window(F,dict(s=(i+.5)*w,z=zz-4.6,w=w*.6,h=2.7,k="pointed",l=1,d=-.02,f=.12),A)
        mb.band(guest,zz-5.0,.2,.12) if p[0]==edges(guest)[0][0][0] else None
    m=np.array(guest.centroid.coords[0]); ax=unit(np.array(g4[1])-np.array(g4[0])); rot=math.atan2(ax[1],ax[0]); nn=np.array((-ax[1],ax[0]))
    turret(mb,-281.9,520.6,2.0,z0,31.0,A,n=16,rows=[(j,.14,1.3,"loop",1,3,{"f":.1}) for j in(3,8,13,18,23)]+[(27.2,.6,1.6,"pointed",1,2,{"f":.1})]); mb.band(ngon(-281.9,520.6,2.0,16),G+26.4,.2,.12)
    # ---- Tank Tower: open gallery under a steep slate roof
    T=G+H["tank"]; mb.batter(tank,z0,G+2.2,.4,A,"castle_dress"); mb.block(tank,z0,T,A,[(2.7,.9,1.7,"pointed",2,3.2),(6.4,1.2,2.4,"pointed",2,3.2,{"t":T5})]); mb.band(tank,G+5.4,.2,.12); mb.band(tank,T-.2,.3,.2); mb.quoins(tank,G+2.4,T-.4)
    tk=[np.array(p,float) for p in((-276.5,498.4),(-280.4,513.1),(-287.5,510.7),(-283.6,496.4))]
    for p,q in zip(tk,tk[1:]+tk[:1]):
        L=float(np.hypot(*(q-p))); n=max(2,int(L/1.35)); w=L/n; el=sbox(0,T,L,T+2.5).difference(unary_union([Polygon([(x+w*(i+.5),z+T+.55) for x,z in arch(w*.74,1.75,"pointed")]) for i in range(n)])); mb.slab(p,q,el,.35,A,"castle_dress")
    mb.walls(grow(Polygon(tk),-1.2),T,T+2.5,"castle_oak"); mb.quadroof(tk,T+2.5,7.6,"castle_slate","gable",gm=A,over=.3,ridge="castle_leadp"); mb.chimney(*((tk[1]+tk[2])/2*.4+(tk[0]+tk[3])/2*.6),T+4,T+12.4,1.8,.9,rot,A,2)
    mb.finish(col)

    # ---- walls joining the towers, West Gate
    mb=CB("castle_lodging_walls")
    covered_wall(mb,[(-272.2,481.4),(-256.0,485.1),(-229.3,490.3),(-211.4,493.7)],[(-273.4,485.4),(-262.0,487.4),(-231.8,493.4),(-212.6,497.3)])
    covered_wall(mb,[(-291.2,509.4),(-283.5,488.0)],[(-287.7,510.4),(-280.1,489.4)],h=8.2)
    p,q=np.array((-317.5,528.8)),np.array((-318.6,523.1)); L=float(np.hypot(*(q-p))); d=unit(q-p); o=np.array((d[1],-d[0])); ar=lambda w,h:Polygon([(x+L/2,z+G-1.3) for x,z in arch(w,h,"pointed",8)])
    mb.slab(p,q,sbox(0,G-1.3,L,G+7.8).difference(ar(2.7,4.7)),5.0,S,"castle_dress"); F=mb.frame(p,q); mb.lpoly(F,ar(3.4,5.15).difference(ar(2.7,4.7)),.06,"castle_dress"); mb.lbar(F,0,L,G+4.7,G+4.9,0,.12,"castle_dress"); mb.lbar(F,0,L,G+7.65,G+7.85,0,.14,"castle_dress"); mb.battle(Polygon([p,q,q-o*5,p-o*5]),G+7.8,S,mw=1.2,gw=.7)
    mb.flat(Polygon([p,q,q-o*5,p-o*5]),ground_z(*p)+.46,"paving_dark"); shield(mb,F,L/2,G+5.4,1.0,1.3,"castle_blue","castle_gilt")
    lk=[(-301.0,532.9),(-313.3,529.4)]; li=[(-300.6,530.3),(-312.6,526.4)]
    mb.wface(lk[0],lk[1],z0,G+5.2,S,[dict(s=k,z=G+2.0,w=.15,h=1.4,k="loop",f=.12) for k in(3,6.4,9.8)]); mb.wface(li[1],li[0],z0,G+5.2,S); mb.flat(Polygon(lk+li[::-1]),G+5.2,"paving_dark"); mb.crenel(lk[0],lk[1],G+5.2,S,mw=1.3,gw=.7); mb.crenel(li[1],li[0],G+5.2,S,hm=0,t=.3)
    mb.finish(col); build_clock(col,clock,z0)

# ---------------------------------------------------------------- Clock Tower
def figure(mb,x,y,z,h,face,cols,kind):
    """robed standing figure, h tall, looking along angle face; cols = robe, cloak, trim, skin"""
    robe,cloak,trim,skin=cols; f=np.array((math.cos(face),math.sin(face))); l=np.array((-f[1],f[0])); c=np.array((x,y)); P=lambda a,b,zz:(*(c+f*a*h+l*b*h),z+zz*h); G_="castle_gilt"
    prof=[(0,.150),(.12,.132),(.30,.118),(.46,.108),(.565,.088),(.66,.108),(.78,.128),(.83,.095),(.855,.045)]; n=14
    ring=[]; 
    for k,(zz,r) in enumerate(prof):
        for i in range(n): a=face+2*math.pi*i/n; fl=1+(.10*math.cos(i*math.pi)*(1-zz/.6) if zz<.55 else 0); wd=1.0+.18*abs(math.sin(a-face)) if zz>.6 else 1.0; ring.append((x+r*h*fl*wd*math.cos(a),y+r*h*fl*wd*math.sin(a),z+zz*h))
    mb.add(ring,[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(prof)-1) for i in range(n)],robe)
    mb.frustum(x,y,z+.55*h,z+.585*h,.106*h,.106*h,trim,n,face); mb.frustum(x,y,z,z+.03*h,.17*h,.165*h,trim,n,face)
    for s in(-1,1): mb.tube([P(-.05,s*.13,.81),P(-.075,s*.165,.45),P(-.07,s*.17,.04)],(.05*h,.062*h,.07*h),cloak,7)
    mb.limb(P(-.08,0,.80),P(-.115,0,.04),.12*h,.13*h,cloak,8); mb.limb(P(0,0,.84),P(.005,0,.89),.036*h,.034*h,skin,8)
    mb.ell(P(.012,0,.925),(.055*h,.050*h,.068*h),skin,10,7); mb.ell(P(-.018,0,.938),(.060*h,.060*h,.068*h),trim if kind is None else "wood_dark",9,6); mb.ell(P(.066,0,.918),(.012*h,)*3,skin,5,4)
    mb.tube([P(0,.13,.79),P(.08,.17,.64),P(.17,.08,.62)],(.045*h,.042*h,.03*h),robe,7); mb.ell(P(.185,.07,.625),(.025*h,)*3,skin,6,4); mb.tube([P(0,-.13,.79),P(.05,-.20,.64),P(.15,-.19,.69)],(.045*h,.042*h,.03*h),robe,7); mb.ell(P(.165,-.19,.70),(.025*h,)*3,skin,6,4)
    if kind is None: return
    mb.frustum(*P(-.005,0,0)[:2],z+.965*h,z+1.0*h,.056*h,.062*h,G_,10)
    for i in range(8): a=2*math.pi*i/8; q=P(-.005+.058*math.cos(a),.058*math.sin(a),1.0); mb.limb(q,(q[0],q[1],q[2]+.045*h),.013*h,.003*h,G_,4)
    if kind=="sol":
        for i in range(16): a=2*math.pi*i/16; r=.17 if i%2 else .14; mb.limb(P(-.05,.07*math.cos(a),.93+.07*math.sin(a)),P(-.05,r*math.cos(a),.93+r*math.sin(a)),.012*h,.003*h,G_,4)
        mb.ell(P(.21,.08,.66),(.045*h,)*3,G_,9,6)
    elif kind=="luna": mb.tube([P(0,.10*math.cos(a),1.09+.10*math.sin(a)) for a in np.linspace(math.pi*.95,math.pi*2.05,10)],[.004*h,.010*h,.014*h,.018*h,.02*h,.02*h,.018*h,.014*h,.010*h,.004*h],"castle_white",6)
    elif kind=="mars": mb.beam(P(.17,-.19,.02),P(.17,-.19,1.08),.011*h,"wood_dark",6); mb.limb(P(.17,-.19,1.06),P(.17,-.19,1.17),.026*h,.002*h,"steel",4); mb.ell(P(.19,.1,.45),(.10*h,.10*h,.15*h),G_,12,7,[[.3*f[0],-f[1],0],[.3*f[1],f[0],0],[0,0,1]])
    elif kind=="mercury":
        mb.beam(P(.17,-.19,.45),P(.17,-.19,1.0),.010*h,G_,6); [mb.limb(P(.17,-.19,.96),P(.17,-.19+s*.1,1.03),.022*h,.005*h,"castle_white",5) for s in(-1,1)]; [mb.limb(P(-.02,s*.05,1.0),P(-.05,s*.13,1.08),.025*h,.005*h,"castle_white",5) for s in(-1,1)]
    elif kind=="venus": mb.ell(P(.21,.08,.66),(.035*h,)*3,"castle_scarlet",8,5); mb.beam(P(.17,-.19,.5),P(.18,-.2,.86),.009*h,G_,5); mb.ell(P(.18,-.2,.90),(.045*h,.045*h,.055*h),"castle_white",8,5)
    elif kind=="jupiter": mb.beam(P(.17,-.19,.3),P(.17,-.19,1.04),.012*h,G_,6); mb.ell(P(.17,-.19,1.07),(.036*h,)*3,G_,8,5); mb.ell(P(.05,0,.86),(.045*h,.045*h,.07*h),"castle_white",8,5)
    elif kind=="saturn": mb.beam(P(.17,-.19,.02),P(.17,-.19,1.12),.011*h,"wood_dark",6); mb.tube([P(.17,-.19+t*.28,1.12-.12*t*t) for t in(0,.25,.5,.75,1)],(.02*h,.018*h,.014*h,.009*h,.002*h),"steel",5); mb.ell(P(.05,0,.85),(.045*h,.045*h,.09*h),"castle_white",8,5)

def dial(mb,F,s,z,r):
    """painted and gilt clock face, 3D rim, twelve batons and hands, centred on (s,z) of a wall frame"""
    disc=lambda k:Polygon([(s+k*math.cos(t),z+k*math.sin(t)) for t in np.linspace(0,2*math.pi,41)[:-1]]); rg=lambda a:[tuple(c) for c in ccw(disc(a))]
    mb.lpoly(F,disc(r*1.16).difference(disc(r)),.24,"castle_dress"); mb.lrim(F,rg(r*1.16)[::-1],.24,0,"castle_dress"); mb.lrim(F,rg(r),.24,.08,"castle_gilt")
    mb.lpoly(F,disc(r).difference(disc(r*.68)),.10,"castle_white"); mb.lpoly(F,disc(r*.68).difference(disc(r*.62)),.12,"castle_gilt"); mb.lpoly(F,disc(r*.62),.10,"castle_blue")
    for i in range(12):
        a=math.pi*i/6; w=.05 if i%3 else .085; c,k=math.sin(a),math.cos(a); q=[(s+c*r*t+k*w*e,z+k*r*t-c*w*e) for t,e in((.71,-1),(.71,1),(.96,1),(.96,-1))]
        mb.lpoly(F,Polygon(q),.115,"black_metal"); mb.lpoly(F,Point(s+c*r*.42,z+k*r*.42).buffer(.06,quad_segs=2),.115,"castle_gilt")
    for a,l,w in((math.radians(305),.50,.075),(math.radians(48),.84,.05)):
        c,k=math.sin(a),math.cos(a); mb.lpoly(F,Polygon([(s+k*w-c*r*.14,z-c*w-k*r*.14),(s-k*w-c*r*.14,z+c*w-k*r*.14),(s+c*r*l,z+k*r*l)]),.15,"castle_gilt")
    mb.lpoly(F,Point(s,z).buffer(.12,quad_segs=3),.17,"castle_gilt")

def canopy(mb,x,y,z,a,w=1.15):
    """gabled stone canopy over a statue"""
    n=np.array((math.cos(a),math.sin(a))); t=np.array((-n[1],n[0])); c=np.array((x,y))
    mb.box(*(c-n*.05),z,.95,w,.22,"castle_dress",a); mb.gable(*(c-n*.05),z+.22,.95,w,.75,"castle_dress",a,end="castle_ashlar")
    for s in(-1,1): e=c+t*s*w*.46+n*.36; mb.limb((*e,z-.3),(*e,z),.03,.09,"castle_dress",6); mb.limb((*e,z+.2),(*e,z+1.0),.09,.02,"castle_dress",4)
    mb.finial(*(c+n*.36),z+.9,.6,"castle_dress",.05)

def build_clock(col,T,z0):
    mb=CB("castle_clock_tower"); A="castle_ashlar"; D="castle_dress"; T5=(.5,)
    mb.batter(T,z0,G+3.2,.75,A,D)
    # tall plain shaft: bachelor's rooms, small paired lights (heights estimated from the ~40 m total)
    mb.block(T,z0,G+19.2,A,[(4.4,.8,1.6,"pointed",2,5.0),(8.2,1.1,2.3,"pointed",2,4.8,{"t":T5}),(12.6,1.1,2.3,"pointed",2,4.8,{"t":T5}),(16.3,.6,1.3,"pointed",1,3.2)])
    mb.quoins(T,G+3.3,G+19.0); [mb.band(T,G+z,.22,.13) for z in(7.4,11.8,15.6)]
    # clock stage, after photographs: on every face two painted planet figures in niches with the dial between them
    C=grow(T,.12); mb.band(C,G+19.1,.3,.2); mb.block(C,G+19.2,G+24.6,A)
    planets=iter(["sol","luna","mars","mercury","jupiter","venus","saturn",None])
    coat=[("castle_blue","castle_scarlet"),("castle_scarlet","castle_white"),("castle_green","castle_gilt"),("castle_white","castle_blue"),("castle_scarlet","castle_gilt")]
    U=grow(T,.75)
    for fi,(p,q) in enumerate(edges(C)):
        L=float(np.hypot(*(q-p))); d=(q-p)/L; n=np.array((d[1],-d[0])); a=math.atan2(n[1],n[0]); F=mb.frame(p,q); s=L/2; dial(mb,F,s,G+22.1,1.15)
        for e in(-1,0,1): r_=[(x+s+e*2.75,y+G+20.1) for x,y in arch(2.0,3.9,"pointed",8)]; r2=[(x+s+e*2.75,y+G+20.1) for x,y in arch(1.6,3.6,"pointed",8)]; mb.lpoly(F,Polygon(r_).difference(Polygon(r2)),.16,D); mb.lpoly(F,Polygon(r2),.012,"castle_void" if e else D)
        for e in(-1,1):
            x,y,_=F(s+e*2.75,0,.32); mb.frustum(x,y,G+19.4,G+20.1,.12,.5,D,8); kind=next(planets); cols=("castle_scarlet","castle_white","castle_gilt","castle_skin") if (fi+(e>0))%2 else ("castle_white","castle_blue","castle_gilt","castle_skin"); figure(mb,x,y,G+20.1,2.9,a,cols,kind)
    # machicolated gallery: five deep arches on corbels, a painted shield hanging in each
    for fi,((p,q),(p0,q0)) in enumerate(zip(edges(U),edges(C))):
        L=float(np.hypot(*(q-p))); F=mb.frame(p,q); n=5; w=L/n; ar=unary_union([Polygon([(x+w*(i+.5),y+G+24.5) for x,y in arch(w*.66,2.3,"pointed",7)]) for i in range(n)]); mb.slab(p,q,sbox(0,G+25.1,L,G+28.0).difference(ar),.5,A,D)
        for i in range(n+1):
            u=min(max(i*w,.24),L-.24)
            for j,o in enumerate((-.62,-.42,-.2)): mb.lbar(F,u-.22,u+.22,G+23.5+.55*j,G+24.05+.55*j,-.8,o+.18,A)
        for i in range(n): shield(mb,mb.frame(p-np.array(unit((q-p)[::-1]*(1,-1)))*.35,q-np.array(unit((q-p)[::-1]*(1,-1)))*.35),w*(i+.5),G+24.9,.8,1.1,*coat[(i+fi)%5])
    mb.prism(U,G+26.9,G+28.0,A); mb.block(U,G+28.0,G+31.0,A,[(28.6,.42,1.2,"rect",1,1.15,{"f":.08})]); mb.band(U,G+27.9,.2,.1)
    mb.corbels(U,G+30.5,.4,.3,"castle_oak",pitch=.8,w=.18)
    # two flared lead roofs with a red timber gallery between, gilt finial, and a capped stair turret behind
    O=np.array(T.centroid.coords[0]); E=grow(U,1.15); scl=lambda P,k:shapely.affinity.scale(P,k,k,origin=tuple(O)); z=G+31.0
    def flare(P,z0_,z1_,k1,m,n=6):
        for i in range(n):
            t0,t1=i/n,(i+1)/n; R0,R1=[ccw(scl(P,1+(k1-1)*t)) for t in(t0,t1)]; h=lambda t:z0_+(z1_-z0_)*t**1.55; mb.add([(*c,h(t0)) for c in R0]+[(*c,h(t1)) for c in R1],[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)],m)
            for c0,c1 in zip(R0,R1): mb.beam((*c0,h(t0)+.03),(*c1,h(t1)+.03),.09,"castle_leadp",6)
    mb.prism(E,z-.1,z+.1,"castle_leadp",bottom=True); [mb.limb((*c,z),(*(c+unit(c-O)*1.0),z-.12),.06,.03,"castle_leadp",4) for c in ccw(E)]; flare(E,z+.1,z+2.4,.60,"castle_lead"); K=scl(E,.58)
    mb.block(K,z+1.9,z+4.1,"castle_scarlet",[(z-G+2.75,.62,1.0,"rect",1,.92,{"d":.08,"f":.05,"fm":"castle_dress","hood":False})]); K2=scl(E,.74); mb.prism(K2,z+4.0,z+4.18,"castle_leadp",bottom=True); [mb.limb((*c,z+4.1),(*(c+unit(c-O)*.8),z+4.0),.05,.03,"castle_leadp",4) for c in ccw(K2)]; flare(K2,z+4.18,z+10.2,.05,"castle_lead",9)
    mb.ball(*O,z+10.7,.42,"castle_leadp") if hasattr(mb,"ball") else mb.frustum(*O,z+10.2,z+11.0,.34,.34,"castle_leadp",12); mb.finial(*O,z+10.8,2.8,"castle_gilt",.1)
    c=ccw(U)[int(np.argmin([p[0]*.7-p[1] for p in ccw(U)]))]; c=c+(O-c)*.10; t=ngon(*c,1.15,10); mb.block(t,G+27,z+4.6,A); mb.band(t,z+4.4,.24,.16); mb.spire(grow(t,.14),z+4.6,z+8.2,A); mb.finial(*c,z+8.0,1.2,A,.09)
    mb.finish(col)

# ---------------------------------------------------------------- Animal Wall
def beast(mb,x,y,z,a,k,m="castle_animal"):
    """stone animal climbing over the parapet, looking along a. Stylised silhouettes of the fifteen carvings."""
    f=np.array((math.cos(a),math.sin(a))); l=np.array((-f[1],f[0])); c=np.array((x,y)); P=lambda u,v,h:(*(c+f*u+l*v),z+h); R=lambda t:[[f[0]*math.cos(t),l[0],-f[0]*math.sin(t)],[f[1]*math.cos(t),l[1],-f[1]*math.sin(t)],[math.sin(t),0,math.cos(t)]]
    E=lambda u,v,h,ru,rv,rh,t=0.,n=10,j=7:mb.ell(P(u,v,h),(ru,rv,rh),m,n,j,R(t))
    eye=lambda u,v,h:[mb.ell(P(u,s*v,h),(.028,)*3,"black_metal",5,4) for s in(-1,1)]
    if k in("pelican","vulture"):
        E(-.05,0,.62,.40,.27,.33,.35); [mb.tube([P(-.05,s*.24,.78),P(-.32,s*.27,.52),P(-.62,s*.12,.30)],(.15,.17,.05),m,7) for s in(-1,1)]; [mb.tube([P(.02,s*.12,.36),P(.05,s*.13,0)],(.06,.05),m,6) for s in(-1,1)]
        mb.tube([P(.22,0,.78),P(.40,0,1.0),P(.28,0,1.22),P(.40,0,1.36)] if k=="pelican" else [P(.24,0,.80),P(.44,0,.95),P(.52,0,1.08)],(.15,.09,.075,.09) if k=="pelican" else (.17,.10,.09),m,8)
        if k=="pelican": E(.44,0,1.38,.13,.10,.10); mb.tube([P(.52,0,1.36),P(.95,0,1.05)],(.075,.025),m,6); E(.68,0,1.16,.22,.05,.12,-.6); eye(.50,.085,1.42)
        else: E(.56,0,1.12,.13,.10,.10); mb.tube([P(.64,0,1.12),P(.78,0,1.07),P(.80,0,.96)],(.06,.045,.012),m,6); eye(.60,.085,1.16)
        return
    if k=="seal": mb.tube([P(-.75,0,.10),P(-.35,0,.24),P(.05,0,.42),P(.30,0,.72),P(.42,0,.98)],(.08,.25,.30,.21,.15),m,10); E(.50,0,1.04,.19,.13,.13); [mb.limb(P(.12,s*.22,.32),P(.36,s*.46,.02),.11,.05,m,6) for s in(-1,1)]; [mb.limb(P(-.72,s*.03,.10),P(-1.0,s*.18,.06),.07,.03,m,5) for s in(-1,1)]; eye(.60,.10,1.10); return
    if k=="apes":     # a pair, hunched side by side, one with an arm round the other
        for o,tw in((-.29,.10),(.31,-.08)):
            E(-.10,o,.36,.27,.25,.34,.15); E(-.02,o,.66,.22,.27,.24,-.25); E(.07,o+tw*.4,.90,.13,.15,.15); E(.10,o+tw*.3,1.03,.16,.145,.13); E(.215,o+tw*.5,.93,.10,.095,.075); E(.21,o+tw*.5,1.035,.05,.115,.028)
            for s in(-1,1):
                E(.06,o+s*.155+tw*.3,1.0,.03,.045,.06); mb.ell(P(.245,o+s*.045+tw*.5,1.0),(.02,)*3,"black_metal",5,4)
                mb.tube([P(-.02,o+s*.24,.80),P(.10,o+s*.31,.50),P(.27,o+s*.21,.34),P(.36,o+s*.18,.30)],(.105,.085,.065,.055),m,8); mb.tube([P(-.05,o+s*.16,.20),P(.27,o+s*.21,.36),P(.33,o+s*.17,.06)],(.15,.105,.07),m,8); E(.42,o+s*.17,.05,.13,.065,.05)
        mb.tube([P(-.12,-.40,.78),P(-.27,-.02,.80),P(-.14,.36,.74)],(.09,.08,.06),m,7); return
    #            len  girth leg  neck head muzzle ear  tail mane rise
    q={"lion":(1.0,.29,.52,.34,.22,.16,.06,.8,1,.25),"lioness":(1.0,.27,.50,.32,.19,.15,.07,.8,0,.18),"lynx":(.80,.22,.46,.26,.16,.09,.15,.18,0,.2),"bear":(.92,.36,.46,.24,.23,.20,.07,.08,0,.12),
       "wolf":(.92,.21,.55,.34,.15,.24,.12,.6,0,.25),"hyena":(.88,.24,.52,.36,.17,.18,.12,.4,.4,.38),"leopard":(1.0,.22,.46,.28,.16,.11,.06,.95,0,.1),"anteater":(.95,.25,.40,.24,.11,.55,.05,.9,0,.0),"racoon":(.55,.20,.28,.16,.14,.12,.08,.5,0,.15),"beaver":(.62,.27,.18,.12,.16,.10,.05,.45,0,.3)}[k]
    Ln,g,leg,nk,hd,mz,ear,tl,mane,up=q; h=leg+g*.55; hs=h+up*.5; X=Ln/2
    E(0,0,(h+hs)/2,X*1.05,g*.86,g,math.atan2(up*.5,Ln)); E(X*.62,0,hs+.03,g*1.12,g*.98,g*1.16); E(-X*.66,0,h,g*1.10,g*.95,g*1.05)
    for s in(-1,1):
        mb.tube([P(X*.66,s*g*.62,hs-.05),P(X*.95,s*g*.66,leg*.55),P(X*.92+(.28 if s>0 else .10),s*g*.62,.05)],(g*.44,g*.30,g*.22),m,7); E(X*.98+(.32 if s>0 else .14),s*g*.62,.05,g*.36,g*.25,.06,0,7,5)
        mb.tube([P(-X*.66,s*g*.58,h-.05),P(-X*.42,s*g*.72,leg*.55),P(-X*.80,s*g*.68,leg*.24),P(-X*.66,s*g*.66,.04)],(g*.56,g*.40,g*.22,g*.2),m,7); E(-X*.58,s*g*.66,.05,g*.36,g*.25,.06,0,7,5)
    hu,hh=X*.75+nk*.85,hs+nk*.75; mb.tube([P(X*.62,0,hs+.05),P((X*.62+hu)/2,0,(hs+hh)/2+.05),P(hu,0,hh)],(g*.85,g*.66,hd*.85),m,9)
    E(hu+.04,0,hh+.02,hd*1.12,hd*.92,hd); mb.tube([P(hu+hd*.6,0,hh-.02),P(hu+hd*.8+mz,0,hh-.07-mz*(.5 if k=="anteater" else .12))],(hd*.62,hd*(.22 if k=="anteater" else .42)),m,8); E(hu+hd*.82+mz,0,hh-.05-mz*(.5 if k=="anteater" else .12),.05,.05,.04,0,6,4); eye(hu+hd*.85,hd*.55,hh+hd*.38)
    for s in(-1,1): mb.limb(P(hu-hd*.2,s*hd*.58,hh+hd*.65),P(hu-hd*.25,s*hd*.75,hh+hd*.75+ear),hd*.30,.02 if ear>.09 else hd*.2,m,5)
    if mane:
        r=random.Random(5)
        for i in range(26 if mane==1 else 9):
            t=math.pi*(.0+2.0*i/26) if mane==1 else math.pi*(.35+.3*i/9); e=.8+r.random()*.35; mb.limb(P(hu-hd*.15,math.cos(t)*hd*.75,hh+math.sin(t)*hd*.75),P(hu-hd*1.5*e,math.cos(t)*hd*1.7*e,hh-.08+math.sin(t)*hd*1.55*e),hd*.42,hd*.10,m,5)
        if mane==1: E(hu-hd*.75,0,hh-.03,hd*1.0,hd*1.42,hd*1.42)
    if k=="beaver": E(-X-.25,0,.08,.34,.17,.05)
    else: w=g*(.55 if k in("anteater","racoon","wolf") else .17); mb.tube([P(-X*.95,0,h+.06),P(-X-tl*.35,.05,h-.08),P(-X-tl*.55,.16,leg*.45),P(-X-tl*.75,.26,leg*.35)],(w*.8,w,w*.95,w*.5),m,7); (E(-X-tl*.78,.28,leg*.35,.09,.07,.09) if k in("lion","lioness") else None)

def build_animals(col):
    _,W=building("54bfefb2-3f90-4b2d-aa47-bee8ab94f27e"); mb=CB("castle_animal_wall"); an=CB("castle_animals"); S="castle_lias"; D="castle_dress"
    line=LineString([(-438.1,455.8),(-422.2,455.4),(-410.1,455.1),(-394.0,455.2),(-384.5,455.4),(-372.7,455.9),(-334.5,458.9),(-306.2,461.6),(-294.5,462.8)])
    kinds=["vulture","beaver","leopard","racoon","anteater","pelican","lynx","lioness","bear","seal","apes","wolf","hyena","lion","lion"]   # west -> east (order estimated)
    st=np.linspace(4.5,line.length-3.0,len(kinds)); at=lambda t:np.array(line.interpolate(float(np.clip(t,0,line.length))).coords[0]); gz=lambda t:float(ground_z(*at(t))); H=1.75
    ends=[0.]+list(st)+[line.length]; tops=[]
    for i,(t0,t1) in enumerate(zip(ends,ends[1:])):       # wall steps with the pavement only behind the piers
        p0,p1=at(t0),at(t1); t=(gz(t0)+gz(t1))/2+H; tops.append(t); bay=W.intersection(sbox(p0[0] if i else -440,440,p1[0] if i<len(st) else -286,490))
        mb.prism(bay,t-H-1.4,t,S,top=D); [mb.band(p,t-H+.32,.14,.07,D) for p in polys(bay)]
        d=unit(p1-p0); a0=p0+d*(.85 if i else 0); a1=p1-d*(.85 if i<len(st) else 0)
        if np.hypot(*(a1-a0))>.8: mb.crenel(a0,a1,t,S,h0=.25,hm=.55,t=.5,mw=1.15,gw=.6)
    for i,(t,k) in enumerate(zip(st,kinds)):
        d=unit(at(t+.5)-at(t-.5)); nr=np.array((-d[1],d[0])); a=math.atan2(-nr[1],-nr[0]); q=at(t)+nr*.42; top=max(tops[i],tops[i+1])+.62; z=gz(t)
        mb.box(*q,z-1.4,1.15,1.5,top-z+1.4,S,a); mb.box(*q,z-1.4,1.31,1.66,1.85,S,a); mb.box(*q,z+.45,1.40,1.75,.14,D,a); mb.box(*q,top,1.34,1.70,.17,D,a); beast(an,*q,top+.17,a+rng.uniform(-.35,.35),k)
    mb.finish(col); an.finish(col,smooth=True)

def build(col):
    build_ground(col); build_walls(col); build_keep(col); build_south(col); build_west(col); build_animals(col)
    import fit; w=dict(buf=.35,only=("castle_west_towers","castle_apartments","castle_clock_tower","castle_lodging_walls"))       # heights from the laser survey
    fit.refit(col,[dict(id="e0f9d1",pts=[(0,0),(9,9),(39.5,35.4),(42.3,37.6),(47,40.8)],**w),dict(id="fdbee2",pts=[(0,0),(8,8),(30.1,27.7),(38.4,32.6),(43,35.5)],**w),dict(id="2914d0",pts=[(0,0),(8,8),(25.7,22.8),(28.6,27.0)],**w),
        dict(id="7cb8b8",pts=[(0,0),(8,8),(26.5,24.2),(27.9,27.5)],**w),dict(id="e6abd9",pts=[(0,0),(4,4),(12,9.2),(16.5,11),(26,23)],**w),dict(id="9ebfe0",pts=[(0,0),(8,8),(15.5,14.1),(18.9,15.9)],**w)])
