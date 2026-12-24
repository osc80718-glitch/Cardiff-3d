"""Cathays Park: City Hall, National Museum, Law Courts, university and county buildings, war memorial and gardens.
Every building is written in its own local frame (u along the main front, -v = the way the front faces) taken from the
Overture footprint, then rotated into place. Heights are metres above local ground G. Dimensions marked EST are estimates."""
import os, sys, math, json, functools
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point
pi=math.pi; ST="portland"

# =====================================================================  toolkit
class K(MB):
    """MB in a rotated local frame, with fast stamping of repeated parts and per-face smoothing"""
    def __init__(s,name,o=(0,0),deg=0.0,z0=0.0):
        MB.__init__(s,name); s.o=o; s.a=math.radians(deg); s.z0=z0; s.V=[]; s.n=0; s.sm=[]; s.smooth=False
    def add(s,verts,faces,m):
        V=np.asarray(verts,float).reshape(-1,3); o=s.n; s.V.append(V); s.n+=len(V); k=s._mi(m)
        if isinstance(faces,np.ndarray): faces=faces.tolist()
        for f in faces: s.f.append([i+o for i in f])
        s.m+=[k]*len(faces); s.sm+=[s.smooth]*len(faces)
    def arr(s):
        if len(s.V)>1: s.V=[np.vstack(s.V)]
        return s.V[0]
    def stamp(s,t,x,y,z,rot=0.0,sc=1.0):
        """copy template t here (turned rot, scaled sc)"""
        V=t.arr()*sc; c,si=math.cos(rot),math.sin(rot); o=s.n
        s.V.append(np.column_stack([x+V[:,0]*c-V[:,1]*si,y+V[:,0]*si+V[:,1]*c,z+V[:,2]])); s.n+=len(V)
        mm=[s._mi(m) for m in t.mats]; s.f+=[[i+o for i in f] for f in t.f]; s.m+=[mm[k] for k in t.m]; s.sm+=t.sm
    def loc(s,g):
        c,si=math.cos(s.a),math.sin(s.a); ox,oy=s.o
        return shapely.transform(g,lambda a:np.column_stack([(a[:,0]-ox)*c+(a[:,1]-oy)*si,-(a[:,0]-ox)*si+(a[:,1]-oy)*c]))
    def wxy(s,u,v):
        c,si=math.cos(s.a),math.sin(s.a); return s.o[0]+u*c-v*si,s.o[1]+u*si+v*c
    def gz(s,u,v): return ground_z(*s.wxy(u,v))-s.z0
    def drape(s,poly,offset,m,cell=8.0):
        """lay a local polygon on the ground"""
        for p in grid_split(poly,cell):
            v,t=earcut(p); s.add(np.column_stack([v,s.gz(v[:,0],v[:,1])+offset]),t,m)
    def bx(s,cx,cy,z0,lx,ly,h,m,rot=0.0,tx=1.0,ty=1.0,top=None):
        """fast box; tx,ty shrink the top (tapered block)"""
        c,si=math.cos(rot),math.sin(rot); P=lambda x,y,z:(cx+x*c-y*si,cy+x*si+y*c,z); a,b=lx/2,ly/2
        v=[P(-a,-b,z0),P(a,-b,z0),P(a,b,z0),P(-a,b,z0),P(-a*tx,-b*ty,z0+h),P(a*tx,-b*ty,z0+h),P(a*tx,b*ty,z0+h),P(-a*tx,b*ty,z0+h)]
        s.add(v,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(3,2,1,0)],m); s.add(v[4:],[(0,1,2,3)],top or m)
    def finish(s,col,smooth=False):
        import bpy
        V=s.arr(); c,si=math.cos(s.a),math.sin(s.a)
        W=np.column_stack([s.o[0]+V[:,0]*c-V[:,1]*si,s.o[1]+V[:,0]*si+V[:,1]*c,V[:,2]+s.z0])
        me=bpy.data.meshes.new(s.name); me.from_pydata(W.tolist(),[],s.f)
        for m in s.mats: me.materials.append(mat(m) if isinstance(m,str) else m)
        me.polygons.foreach_set("material_index",s.m); me.polygons.foreach_set("use_smooth",s.sm); me.update(); me.validate()
        o=bpy.data.objects.new(s.name,me); col.objects.link(o); return o

class Fr:
    """a wall from p to q, outside on the right (CCW outline). f(a,z,o) = a metres along, height z, o metres out"""
    def __init__(s,p,q):
        s.p=np.array(p[:2],float); s.q=np.array(q[:2],float); d=s.q-s.p; s.L=float(np.hypot(*d)); s.d=d/s.L; s.n=np.array([s.d[1],-s.d[0]]); s.r=math.atan2(s.d[1],s.d[0])
    def __call__(s,a,z,o=0.0): x=s.p+s.d*a+s.n*o; return (x[0],x[1],z)
def edges(ring):
    """frames of a CCW outline; c0/c1 = 1 at outward corners so rustication can wrap them"""
    n=len(ring); E=[Fr(ring[i],ring[(i+1)%n]) for i in range(n)]
    for i,f in enumerate(E): b=E[(i+1)%n]; f.c1=b.c0=float(f.d[0]*b.d[1]-f.d[1]*b.d[0]>.2)
    return E
def circ(x,y,r,n=48,rot=0.0): return [(x+r*math.cos(rot+2*pi*i/n),y+r*math.sin(rot+2*pi*i/n)) for i in range(n)]
def disc(k,f,a,z,prof,m,n=32,smooth=True):
    """turned moulding on a wall: profile [(radius, out)..]"""
    T=2*pi*np.arange(n)/n; old=k.smooth
    for p,q in zip(prof,prof[1:]):
        k.smooth=smooth and p[0]>.01 and q[0]>.01 and p[1]!=q[1]
        k.add([f(a+p[0]*math.cos(t),z+p[0]*math.sin(t),p[1]) for t in T]+[f(a+q[0]*math.cos(t),z+q[0]*math.sin(t),q[1]) for t in T],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
    k.smooth=old

_jn=[0]
def jit():
    """tiny repeatable offset so that overlapping parts never share an exact plane (coincident faces render black)"""
    _jn[0]=(_jn[0]*37+11)%101; return _jn[0]*.00012
def rbox(k,f,a0,a1,z0,z1,o0,o1,m,bot=True,top=True,l=True,r=True):
    """block standing out from a wall"""
    if a1-a0<.01: return
    v=[f(a0,z0,o0),f(a1,z0,o0),f(a1,z1,o0),f(a0,z1,o0),f(a0,z0,o1),f(a1,z0,o1),f(a1,z1,o1),f(a0,z1,o1)]
    F=[(4,5,6,7)]
    if l: F.append((0,4,7,3))
    if r: F.append((5,1,2,6))
    if top: F.append((7,6,2,3))
    if bot: F.append((0,1,5,4))
    k.add(v,F,m)
def rel(k,f,poly,o0,o1,m,back=False,sides=True):
    """any (a,z) polygon standing out from a wall, holes ok"""
    for p in polys(poly):
        v,t=earcut(p); k.add([f(a,z,o1) for a,z in v],t,m)
        if back: k.add([f(a,z,o0) for a,z in v],t[:,::-1],m)
        if sides:
            p=shapely.geometry.polygon.orient(p,1.0)
            for r in [p.exterior,*p.interiors]:
                c=np.asarray(r.coords)[:-1]; n=len(c)
                k.add([f(a,z,o0) for a,z in c]+[f(a,z,o1) for a,z in c],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
def off(ring,d,closed=True):
    """mitred outward offset of a CCW ring (or open path, outside on the right)"""
    r=np.asarray(ring,float); n=len(r); out=[]
    for i in range(n):
        N=[]
        if closed or i>0: e=r[i]-r[i-1]; e/=np.hypot(*e); N.append((e[1],-e[0]))
        if closed or i<n-1: e=r[(i+1)%n]-r[i]; e/=np.hypot(*e); N.append((e[1],-e[0]))
        if len(N)==2: a,b=np.array(N[0]),np.array(N[1]); w=(a+b)/max(.35,1+a@b)
        else: w=np.array(N[0])
        out.append(r[i]+w*d)
    return out
def sweep(k,ring,prof,m,closed=True):
    """moulding: profile [(out,z)..] listed bottom to top, run round a ring with mitred corners"""
    R=[off(ring,o,closed) for o,z in prof]; n=len(ring); e=n if closed else n-1
    v=[(*R[j][i],prof[j][1]) for j in range(len(prof)) for i in range(n)]
    k.add(v,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(prof)-1) for i in range(e)],m)
def lathe(k,x,y,z,prof,n,m,rot=0.0,merge=False,sx=1.0,sy=1.0,cap=True,smooth=True,mod=None):
    """turned shape: profile [(radius,z)..] bottom to top; merge=True shades it as one smooth surface"""
    A=rot+2*pi*np.arange(n)/n; w=np.ones(n) if mod is None else mod(A)
    ring=lambda r,h:np.column_stack([x+r*w*np.cos(A)*sx,y+r*w*np.sin(A)*sy,np.full(n,z+h)]); old=k.smooth; k.smooth=smooth
    q=lambda o:[(o+i,o+(i+1)%n,o+(i+1)%n+n,o+i+n) for i in range(n)]
    if merge: k.add(np.vstack([ring(*p) for p in prof]),[f for j in range(len(prof)-1) for f in q(j*n)],m)
    else:
        for a,b in zip(prof,prof[1:]): k.add(np.vstack([ring(*a),ring(*b)]),q(0),m)
    k.smooth=False
    if cap:
        if prof[-1][0]>.01: k.add(ring(*prof[-1]),[tuple(range(n))],m)
        if prof[0][0]>.01: k.add(ring(*prof[0]),[tuple(range(n))[::-1]],m)
    k.smooth=old
def ell(k,c,r,m,n=10,rg=6,yaw=0.0,tilt=0.0):
    """smooth ellipsoid, tilted about its x axis then turned"""
    P=[]; 
    for j in range(rg+1):
        p=-pi/2+pi*j/rg
        for i in range(n): t=2*pi*i/n; P.append((r[0]*math.cos(p)*math.cos(t),r[1]*math.cos(p)*math.sin(t),r[2]*math.sin(p)))
    P=np.array(P); a,b=math.cos(tilt),math.sin(tilt); y=P[:,1]*a-P[:,2]*b; z=P[:,1]*b+P[:,2]*a; x=P[:,0]; a,b=math.cos(yaw),math.sin(yaw)
    old=k.smooth; k.smooth=True
    k.add(np.column_stack([c[0]+x*a-y*b,c[1]+x*b+y*a,c[2]+z]),[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(rg) for i in range(n)],m); k.smooth=old
def tube(k,pts,rad,m,n=8):
    """smooth limb through points with a radius at each"""
    P=[np.array(p,float) for p in pts]; V=[]; u0=None
    for i,p in enumerate(P):
        d=P[min(i+1,len(P)-1)]-P[max(i-1,0)]; d/=np.linalg.norm(d)
        if u0 is None: u0=np.cross(d,[0,0,1] if abs(d[2])<.9 else [1,0,0])
        u=u0-d*(u0@d); u/=np.linalg.norm(u); u0=u; w=np.cross(d,u); r=rad[i] if hasattr(rad,"__len__") else rad
        V+=[p+r*(math.cos(2*pi*j/n)*u+math.sin(2*pi*j/n)*w) for j in range(n)]
    L=len(P); old=k.smooth; k.smooth=True
    k.add(V,[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(L-1) for j in range(n)],m); k.smooth=False
    k.add(V[:n],[tuple(range(n))[::-1]],m); k.add(V[-n:],[tuple(range(n))],m); k.smooth=old

# ---------------------------------------------------------------------  openings
def opoly(a,z,w,h,arch=None,g=0.0,n=12):
    """outline (a,z) of an opening centred on a, sill z; arch None | 'round' | 'seg' | 'full' (oculus); g grows it. CCW from bottom left"""
    if arch=="full": return [(a+(w/2+g)*math.cos(t),z+h/2+(h/2+g)*math.sin(t)) for t in 2*pi*np.arange(20)/20]
    w2=w/2+g; b=[(a-w2,z-g),(a+w2,z-g)]
    if arch=="round": s=z+h-w/2; return b+[(a+w2*math.cos(t),s+w2*math.sin(t)) for t in pi*np.arange(n+1)/n]
    if arch=="pt":                                                             # pointed, equilateral
        s=z+h-w*.866; R=w+g; t1=math.acos((w/2)/R); T=np.linspace(0,t1,7); return b+[(a-w/2+R*math.cos(t),s+R*math.sin(t)) for t in T]+[(a+w/2-R*math.cos(t),s+R*math.sin(t)) for t in T[::-1][1:]]
    if arch=="seg":
        r=w*.62; c=z+h-r; t0=math.asin(min(1,(w/2)/r)); R=r+g; T0=math.asin(min(1,w2/R)); return b+[(a+R*math.sin(t),c+R*math.cos(t)) for t in np.linspace(T0,-T0,9)]
    return b+[(a+w2,z+h+g),(a-w2,z+h+g)]
def halfw(op,z0,z1,g):
    """half width of an opening (plus margin g) over a course z0..z1; 0 if clear of it"""
    a,z,w,h,arch=op
    if z1<=z-g or z0>=z+h+g: return 0
    if arch=="round":
        s=z+h-w/2; R=w/2+g
        if z0>s: return math.sqrt(max(0,R*R-(z0-s)**2))
    if arch=="full": R=w/2+g; c=z+h/2; d=0 if z0<c<z1 else min(abs(z0-c),abs(z1-c)); return math.sqrt(max(0,R*R-d*d))
    return w/2+g
def wall(k,f,z0,z1,ops,m=ST,a0=0.0,a1=None):
    """wall face with real holes"""
    p=Polygon([(a0,z0),(a1 if a1 is not None else f.L,z0),(a1 if a1 is not None else f.L,z1),(a0,z1)],[opoly(*o) for o in ops]); v,t=earcut(p); k.add([f(a,z,0) for a,z in v],t,m)
def courses(k,f,z0,z1,ops=(),m=ST,h=.46,gap=.06,out=.08,g=.28,a0=0.0,a1=None):
    """channelled rustication: courses standing out from the wall with open joints, stopping at the openings"""
    a0=-out*getattr(f,"c0",0) if a0==0 else a0; a1=f.L+out*getattr(f,"c1",0) if a1 is None else a1; l,r=a0>=0,a1<=f.L+1e-6; n=max(1,round((z1-z0)/h)); h=(z1-z0)/n
    for i in range(n):
        lo,hi=z0+i*h+gap/2,z0+(i+1)*h-gap/2; x=a0
        for op in sorted(ops):
            w=halfw(op,lo,hi,g)
            if w: 
                if op[0]-w-x>.08: rbox(k,f,x,op[0]-w,lo,hi,0,out,m,l=l or x>a0)
                x=max(x,op[0]+w)
        if a1-x>.08: rbox(k,f,x,a1,lo,hi,0,out,m,l=l or x>a0,r=r)
def surround(k,f,op,w=.24,o=.12,m=ST,key=True,sill=True,base=0.0):
    """moulded architrave, keystone and sill"""
    a,z,ww,h,arch=op; I=opoly(*op); O=opoly(*op,g=w)
    if arch!="full": I=I[1:]+I[:1]; O=O[1:]+O[:1]; O[0]=(O[0][0],z); O[-1]=(O[-1][0],z); C=range(len(I)-1)
    else: C=range(len(I))
    n=len(I); v=[f(*p,base+o) for p in I]+[f(*p,base+o) for p in O]+[f(*p,base) for p in O]+[f(*p,base-.02) for p in I]
    k.add(v,[(i,n+i,n+(i+1)%n,(i+1)%n) for i in C]+[(n+i,2*n+i,2*n+(i+1)%n,n+(i+1)%n) for i in C]+[(3*n+i,i,(i+1)%n,3*n+(i+1)%n) for i in C],m)
    if key and arch!="full":
        t=z+h; rel(k,f,Polygon([(a-.13,t-.06),(a+.13,t-.06),(a+.24,t+w+.28),(a-.24,t+w+.28)]),base,base+o+.13,m)
    if sill: rbox(k,f,a-ww/2-w-.08,a+ww/2+w+.08,z-.2,z,base,base+o+.12,m)
def glaze(k,f,op,rev=.38,nx=3,nz=4,m="window",fr="white_wood",rm=ST,bar=.045):
    """reveals, a pane set back, frame and glazing bars"""
    a,z,w,h,arch=op; I=opoly(*op); n=len(I); k.add([f(*p,0) for p in I]+[f(*p,-rev) for p in I],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],rm)
    if m is None: return
    v,t=earcut(Polygon(I)); k.add([f(*p,-rev) for p in v],t,m)
    if fr is None: return
    J=opoly(*op,g=-.09); k.add([f(*p,-rev+.07) for p in I]+[f(*p,-rev+.07) for p in J]+[f(*p,-rev) for p in J],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[(i+n,(i+1)%n+n,(i+1)%n+2*n,i+2*n) for i in range(n)],fr)
    top=lambda x:(z+h) if arch!="round" else z+h-w/2+math.sqrt(max(0,(w/2)**2-(x-a)**2))
    if arch=="full": top=lambda x:z+h/2+math.sqrt(max(0,(w/2)**2-(x-a)**2))
    if arch=="pt": top=lambda x:z+h-w*.866+math.sqrt(max(0,w*w-(abs(x-a)+w/2)**2))
    if arch=="seg": top=lambda x:z+h-w*.62+math.sqrt(max(0,(w*.62)**2-(x-a)**2))
    for i in range(1,nx): x=a-w/2+w*i/nx; b=.075 if nx%2==0 and i==nx//2 else bar; rbox(k,f,x-b/2,x+b/2,z if arch!="full" else 2*z+h-top(x),top(x),-rev,-rev+.055,fr,False,False)
    zt=z+h-(w/2 if arch=="round" else w*.866 if arch=="pt" else w*.253 if arch=="seg" else 0)
    for j in range(1,nz+(arch=="round")): y=z+(zt-z)*j/nz; b=.12 if j==nz else bar; hw=w/2 if arch!="full" else math.sqrt(max(0,(w/2)**2-(y-z-h/2)**2)); rbox(k,f,a-hw,a+hw,y-b/2,y+b/2,-rev,-rev+.05,fr,False,False)
def hood(k,f,a,z,w,m=ST,kind="tri",o=.42,h=None):
    """small pediment over an opening, z = its underside"""
    h=h or w*.2; rbox(k,f,a-w/2,a+w/2,z,z+.16,0,o,m); rbox(k,f,a-w/2+.1,a+w/2-.1,z-.12,z,0,o*.6,m); y=z+.16
    if kind=="tri": T=[(a-w/2,y),(a+w/2,y),(a,y+h)]; I=[(a-w/2+.55,y),(a+w/2-.55,y),(a,y+h-.22)]
    else:
        r=(w*w/4+h*h)/(2*h); t=math.asin(w/2/r); T=[(a+r*math.sin(s),y+h-r+r*math.cos(s)) for s in np.linspace(t,-t,11)]; r2=r-.18; t=math.acos(min(1,(r-h)/r2)); I=[(a+r2*math.sin(s),y+h-r+r2*math.cos(s)) for s in np.linspace(t,-t,11)]
    rel(k,f,Polygon(T).difference(Polygon(I)),0,o,m); rel(k,f,Polygon(I),0,o*.35,m,sides=False)

# ---------------------------------------------------------------------  classical parts (templates)
@functools.lru_cache(None)
def t_baluster(h=.8,r=.115,m=ST):
    t=K("t"); lathe(t,0,0,0,[(r*.95,0),(r*.55,.12*h),(r*1.0,.36*h),(r*.48,.8*h),(r*.95,h)],6,m,cap=False,rot=pi/6); return t
@functools.lru_cache(None)
def t_column(h,d,order="doric",m=ST,n=20,flute=False,base=True):
    """column of total height h, lower diameter d, with base, entasis and capital"""
    t=K("t"); r=d/2; b=0
    if base:
        t.bx(0,0,0,d*1.42,d*1.42,d*.17,m); lathe(t,0,0,d*.17,[(r*1.36,0),(r*1.42,d*.07),(r*1.36,d*.14),(r*1.12,d*.17),(r*1.12,d*.22),(r*1.22,d*.27),(r*1.14,d*.33),(r*1.03,d*.36),(r,d*.42)],n,m,cap=False); b=d*.59
    c={"doric":d*.5,"ionic":d*.42,"corinthian":d*1.12}[order]; H=h-b-c; mod=None
    if flute: n=40; mod=lambda A:1-.045*(np.arange(len(A))%2)
    lathe(t,0,0,b,[(r*(1-.155*max(0,(s-.25)/.75)**1.55),H*s) for s in (0,.25,.4,.55,.7,.85,1)],n,m,merge=not flute,cap=False,mod=mod,smooth=not flute); z=b+H; q=r*.845
    if order=="doric":
        lathe(t,0,0,z,[(q*1.1,0),(q*1.1,d*.045),(q,d*.05),(q,d*.18),(q*1.12,d*.2),(q*1.2,d*.24),(q*1.38,d*.31),(q*1.42,d*.34)],n if not flute else 24,m,cap=False); t.bx(0,0,z+d*.34,d*1.27,d*1.27,d*.16,m)
    elif order=="ionic":
        lathe(t,0,0,z,[(q*1.08,0),(q*1.08,d*.05),(q*1.22,d*.16)],n,m,cap=False); t.bx(0,0,z+d*.3,d*1.22,d*1.22,d*.12,m); t.bx(0,0,z+d*.14,d*1.2,d*.92,d*.17,m)
        for sx in(-1,1):
            for sy in(-1,1): x=sx*d*.56; tube(t,[(x,sy*d*.52,z+d*.1),(x,sy*d*.18,z+d*.1)],[d*.21,d*.14],m,12); tube(t,[(x,sy*d*.55,z+d*.1),(x,sy*d*.5,z+d*.1)],[d*.07,d*.07],m,8)
    else:
        lathe(t,0,0,z,[(q*1.1,0),(q*1.1,d*.05),(q,d*.06),(q*1.0,d*.5),(q*1.18,d*.85),(q*1.42,d*.98)],16,m,cap=False)
        for row,(z0,hh,rr,nn) in enumerate(((.06,.38,1.03,8),(.3,.45,1.05,8))):
            for i in range(nn):
                a=2*pi*(i+.5*row)/nn; R=np.array([math.cos(a),math.sin(a)]); T=np.array([-R[1],R[0]]); P=lambda o,s,zz:(*(R*q*o+T*s*d),z+zz*d)
                w=.15; t.add([P(rr,-w,z0),P(rr,w,z0),P(rr+.06,w*1.05,z0+hh*.7),P(rr+.06,-w*1.05,z0+hh*.7),P(rr+.42,w*.6,z0+hh),P(rr+.42,-w*.6,z0+hh),P(rr+.5,0,z0+hh*.8)],[(0,1,2,3),(3,2,4,5),(5,4,6),(3,5,6),(2,6,4)],m)
        for i in range(4):
            a=pi/4+i*pi/2; c_,s_=math.cos(a),math.sin(a); tube(t,[(c_*q*1.1,s_*q*1.1,z+d*.6),(c_*q*1.55,s_*q*1.55,z+d*.9),(c_*q*1.85,s_*q*1.85,z+d*.93),(c_*q*1.8,s_*q*1.8,z+d*.8)],[d*.05,d*.06,d*.08,d*.05],m,6)
        t.bx(0,0,z+d*.98,d*1.34,d*1.34,d*.14,m)
    return t
def ENT(z,h,proj,arch=True):
    """entablature profile (out,z) of height h: architrave, frieze, bed mould, corona, cyma"""
    p=[(0,0),(.05,0),(.05,.13),(.09,.13),(.09,.27),(.17,.29),(.17,.33),(.05,.33),(.05,.58),(.16,.62),(.2,.7),(.62*proj,.72),(.72*proj,.74),(.72*proj,.86),(.78*proj,.87),(.92*proj,.95),(proj,.97),(proj,1.0),(-.3,1.02)]
    if not arch: p=[(0,0)]+[(o,(t-.55)/.45) for o,t in p[8:]]
    return [(o,z+h*t) for o,t in p]
def entab(k,ring,z,h,proj=.95,m=ST,closed=True,mod=True,sp=.62,arch=True):
    """entablature with modillions/dentils under the corona"""
    sweep(k,ring,ENT(z,h,proj,arch),m,closed); E=edges(ring) if closed else edges(ring)[:-1]
    if mod:
        for f in E:
            if f.L<.9: continue
            n=max(1,round(f.L/sp)); w=sp*.42
            for i in range(n): a=f.L*(i+.5)/n; z_=(z+h*.615,z+h*.725) if arch else (z+h*.15,z+h*.38); rbox(k,f,a-w/2,a+w/2,*z_,.05,proj*.62,m,True,False)
def string(k,ring,z,h=.42,o=.22,m=ST,closed=True): sweep(k,ring,[(0,z),(o*.4,z+h*.12),(o*.55,z+h*.4),(o,z+h*.5),(o,z+h*.85),(0,z+h)],m,closed)
def balus(k,f,z,h=1.15,a0=0.0,a1=None,o=-.32,bay=None,m=ST,sp=.36,ends=True,urn=False):
    """balustrade along a wall frame: plinth, turned balusters, coping and dies"""
    a1=f.L if a1 is None else a1; L=a1-a0
    if L<.4: return
    e_=jit(); z+=e_; o+=e_; n=max(1,round(L/(bay or 4.2))); w=.52+2*e_; T=t_baluster(round(h*.62,3),.12,m)
    for i in range(n+1):
        if ends or 0<i<n:
            a=a0+w/2+(L-w)*i/n; rbox(k,f,a-w/2,a+w/2,z,z+h-.16,o-.2,o+.2,m,False); x=f(a,0,o); k.bx(x[0],x[1],z+h-.16,w+.14,.54,.2,m,f.r)
            if urn: urn_(k,x[0],x[1],z+h+.04,1.2,m)
    rbox(k,f,a0,a1,z,z+h*.2,o-.16,o+.16,m,False); rbox(k,f,a0,a1,z+h*.82,z+h,o-.17,o+.17,m)
    for i in range(n):
        s=a0+w+(L-w)*i/n; e=a0+(L-w)*(i+1)/n; c=int((e-s)/sp)
        for j in range(c): x=f(s+(e-s)*(j+.5)/c,0,o); k.stamp(T,x[0],x[1],z+h*.2)
def urn_(k,x,y,z,h,m=ST): lathe(k,x,y,z,[(.2*h,0),(.2*h,.06*h),(.09*h,.12*h),(.08*h,.2*h),(.22*h,.34*h),(.29*h,.55*h),(.27*h,.62*h),(.18*h,.68*h),(.24*h,.74*h),(.14*h,.84*h),(.05*h,.92*h),(.07*h,.96*h),(.01,h)],12,m,cap=False)
def sloped(k,P,z,pitch=.62,step=1.3,hmax=3.4,m="slate",top="lead",ridge=True):
    """hipped roof over any polygon (insets of the plan), flat leads where it is cut off at hmax"""
    P=P.buffer(0); d=0
    while True:
        s=min(step,(hmax/pitch)-d); done=s<=1e-6
        if done: k.flat(P,z+d*pitch,top); return
        Q=P.buffer(-s,join_style=2,mitre_limit=4); g=P.difference(Q) if not Q.is_empty else P; b=Q.boundary
        for p in polys(g):
            if p.area<1e-3: continue
            v,t=earcut(p); on=shapely.distance(shapely.points(v),b)<1e-5 if not Q.is_empty else np.zeros(len(v),bool)
            hh=np.where(on,z+(d+s)*pitch,z+d*pitch)
            if Q.is_empty: # last sliver: lift its middle line
                hh[:]=z+d*pitch
            k.add(np.column_stack([v,hh]),t,m)
        if Q.is_empty: return
        P=Q; d+=s
def volute(k,x,y,z,h,w,yaw,m=ST,out=1.0):
    """scroll buttress leaning on something behind it, facing yaw"""
    c,s=math.cos(yaw),math.sin(yaw); T=[(0,0),(1.05,0),(1.12,.12),(1.05,.26),(.85,.33),(.66,.36),(.5,.5),(.4,.72),(.34,.9),(.2,1.0),(0,1.0)]
    f=Fr((x+s*w/2,y-c*w/2),(x+s*w/2+c,y-c*w/2+s)); rel(k,f,Polygon([(a*out,z+b*h) for a,b in T]),-w,0,m,back=True)
    for sd in(0,-w-.04): 
        p=f(.88*out,z+.17*h,sd+.02); q=f(.88*out,z+.17*h,sd+.1 if sd==0 else sd-.06); tube(k,[p,q],[.15*h*min(1,out),.1*h*min(1,out)],m,12)

# ---------------------------------------------------------------------  sculpture
def _drape(k,m,z0,z1,prof,sx=1.15,sy=.85,amp=.09,x=0,y=0,w=9):
    lathe(k,x,y,z0,[(r,t*(z1-z0)) for r,t in prof],18,m,merge=True,sx=sx,sy=sy,mod=lambda A:1+amp*np.cos(w*A)*.6+amp*np.sin(4*A+1)*.5)
def _head(k,m,x,y,z,r=.062,helm=False,hair=True,yaw=0):
    ell(k,(x,y,z),(r*.82,r*.98,r*1.2),m,9,6); tube(k,[(x,y+.005,z-.12),(x,y,z-.03)],[r*.62,r*.55],m,7)
    if hair: ell(k,(x,y+r*.35,z+r*.35),(r*.98,r*.95,r*1.0),m,8,5)
    if helm: lathe(k,x,y,z+r*.25,[(r*1.9,0),(r*1.2,r*.25),(r*1.05,r*.6),(r*.5,r*1.15),(.002,r*1.25)],12,m,merge=True,cap=False)
@functools.lru_cache(None)
def t_fig(kind,m=ST):
    """unit-height figures facing -y"""
    t=K("t")
    if kind in("robed","raise","wreath","lean"):
        _drape(t,m,0,.56,[(.185,0),(.165,.25),(.145,.55),(.135,.8),(.125,1)]); _drape(t,m,.54,.84,[(.125,0),(.1,.3),(.108,.6),(.112,.8),(.06,1)],amp=.03); _head(t,m,0,-.01,.93)
        L={"robed":[(-.13,.8),(-.17,-.02,.64),(-.05,-.13,.6)],"raise":[(-.13,.8),(-.2,-.03,.66),(-.08,-.14,.58)],"wreath":[(-.12,.8),(-.17,-.12,.92),(-.08,-.18,1.08)],"lean":[(-.13,.8),(-.24,0,.68),(-.26,-.1,.55)]}[kind]
        R={"robed":[(.13,.8),(.17,-.02,.64),(.04,-.14,.66)],"raise":[(.13,.8),(.24,-.04,.92),(.27,-.08,1.1)],"wreath":[(.12,.8),(.17,-.12,.92),(.08,-.18,1.08)],"lean":[(.13,.8),(.16,-.1,.66),(.0,-.16,.7)]}[kind]
        for A in(L,R): tube(t,[(A[0][0]*.8,0,A[0][1]),A[1],A[2]],[.05,.042,.028],m,7); ell(t,A[2],(.03,.03,.035),m,6,4)
        _drape(t,m,.12,.8,[(.05,0),(.075,.4),(.06,.8),(.03,1)],x=.09,y=.07,amp=.2)
        if kind=="wreath": lp=[(.1*math.cos(a),-.2,1.12+.1*math.sin(a)) for a in np.linspace(0,2*pi,13)]; tube(t,lp,.024,m,6)
    elif kind=="seated":
        t.bx(0,.09,0,.36,.3,.34,m); _drape(t,m,0,.38,[(.17,0),(.15,.4),(.14,.8),(.12,1)],y=-.17,sy=.7)
        for s in(-1,1): tube(t,[(s*.07,.06,.4),(s*.09,-.2,.42),(s*.085,-.24,.2)],[.085,.075,.06],m,8)
        _drape(t,m,.36,.72,[(.135,0),(.105,.35),(.112,.65),(.115,.8),(.05,1)],amp=.03,y=.05); _head(t,m,0,.03,.82)
        tube(t,[(-.11,.05,.67),(-.18,-.03,.52),(-.1,-.17,.47)],[.05,.042,.028],m,7); tube(t,[(.11,.05,.67),(.2,-.02,.56),(.2,-.16,.62)],[.05,.042,.028],m,7)
    elif kind=="man":   # frock-coated statesman
        for s in(-1,1): tube(t,[(s*.055,-.03*s,.0),(s*.055,-.02*s,.25),(s*.05,0,.5)],[.042,.045,.06],m,8); ell(t,(s*.055,-.035-.03*s,.02),(.035,.07,.022),m,7,4)
        _drape(t,m,.3,.58,[(.125,0),(.115,.5),(.105,1)],amp=.03); _drape(t,m,.56,.86,[(.105,0),(.105,.3),(.118,.65),(.118,.85),(.05,1)],amp=.01); _head(t,m,0,-.01,.93)
        tube(t,[(-.115,0,.81),(-.17,.0,.64),(-.12,-.1,.55)],[.048,.04,.028],m,7); tube(t,[(.115,0,.81),(.18,-.02,.65),(.16,-.14,.62)],[.048,.04,.028],m,7)
    elif kind=="soldier":
        for s in(-1,1): tube(t,[(s*.06,-.05*s-.02,.0),(s*.06,-.03*s-.02,.25),(s*.05,0,.48)],[.04,.045,.065],m,8); ell(t,(s*.06,-.07-.05*s,.02),(.035,.07,.022),m,7,4)
        _drape(t,m,.4,.62,[(.12,0),(.1,.6),(.095,1)],amp=.03); _drape(t,m,.6,.86,[(.095,0),(.115,.6),(.115,.85),(.05,1)],amp=.01); _head(t,m,0,-.03,.93,helm=True,hair=False)
        for s in(-1,1): tube(t,[(s*.11,0,.81),(s*.18,-.1,.9),(s*.09,-.17,1.06)],[.046,.04,.028],m,7)
        tube(t,[(.1*math.cos(a),-.19,1.12+.1*math.sin(a)) for a in np.linspace(0,2*pi,13)],.022,m,6)
    elif kind=="putto":
        ell(t,(0,0,.5),(.17,.15,.26),m,9,6); ell(t,(0,-.03,.86),(.13,.14,.15),m,9,6)
        for s in(-1,1): tube(t,[(s*.08,0,.35),(s*.13,-.08,.18),(s*.12,.0,.0)],[.1,.08,.05],m,7); tube(t,[(s*.13,0,.66),(s*.3,-.04,.62),(s*.36,-.06,.82)],[.07,.055,.04],m,7)
    return t
def fig(k,x,y,z,h,yaw,kind="robed",m=ST): k.stamp(t_fig(kind,m),x,y,z,yaw,h)
def rock(k,x,y,z,r,h,m=ST,seed=1,sx=1.0,sy=1.0,yaw=0.0):
    g=np.random.RandomState(abs(int(seed))); w=g.uniform(.82,1.12,9); lathe(k,x,y,z,[(r,0),(r*.96,h*.35),(r*.86,h*.7),(r*.7,h)],9,m,rot=yaw,sx=sx,sy=sy,mod=lambda A:w,smooth=False)
def group(k,x,y,z,s,yaw,m=ST,centre="seated",sides="seated",seed=1):
    """allegorical group about 2.4 s wide: a main figure on a rocky seat, two leaning attendants, drapery and a shield"""
    c,si=math.cos(yaw),math.sin(yaw); P=lambda a,b:(x+a*c-b*si,y+a*si+b*c)
    rock(k,x,y,z,1.05*s,.5*s,m,seed,1.35,.8,yaw); q=P(0,.12*s); fig(k,*q,z+.42*s,(2.5 if centre=="seated" else 2.1)*s,yaw,centre,m)
    for sd in(-1,1): q=P(sd*.95*s,-.1*s); fig(k,*q,z+.12*s,(1.9 if sides=="seated" else 1.7)*s,yaw+sd*.6,sides,m)
    q=P(.0,-.72*s); lathe_shield(k,*q,z+.1*s,.62*s,yaw,m)
def lathe_shield(k,x,y,z,h,yaw,m=ST):
    ell(k,(x,y,z+h/2),(h*.38,h*.13,h*.52),m,12,6,yaw); f=Fr((x-math.cos(yaw)*h,y-math.sin(yaw)*h),(x+math.cos(yaw)*h,y+math.sin(yaw)*h))
    tube(k,[f(h+h*.44*math.cos(t),z+h/2+h*.6*math.sin(t),.03) for t in np.linspace(0,2*pi,15)],h*.075,m,6)
def dragon(k,x,y,z,s,yaw,m="lead"):
    """Welsh dragon passant, s = height to the wing tips, facing -y before yaw"""
    t=K("t")
    tube(t,[(0,.4,.40),(0,.3,.42),(0,.1,.43),(0,-.1,.48),(0,-.2,.54),(0,-.3,.66),(0,-.33,.78),(0,-.37,.88),(0,-.44,.91)],[.06,.125,.115,.135,.13,.09,.066,.062,.05],m,12)
    ell(t,(0,-.42,.905),(.062,.085,.062),m,9,6); tube(t,[(0,-.45,.925),(0,-.55,.92),(0,-.6,.905)],[.05,.038,.024],m,8); tube(t,[(0,-.43,.875),(0,-.52,.84),(0,-.56,.835)],[.034,.026,.014],m,7)
    tube(t,[(0,-.5,.875),(0,-.62,.86),(0,-.68,.89)],[.012,.012,.02],m,5)
    for sd in(-1,1):
        tube(t,[(sd*.035,-.39,.95),(sd*.07,-.33,1.04)],[.02,.003],m,5)
        tube(t,[(sd*.09,.3,.40),(sd*.14,.22,.26),(sd*.13,.36,.12),(sd*.13,.27,.02),(sd*.13,.2,.015)],[.1,.075,.042,.032,.03],m,8)
        T=[(sd*.1,-.03,.56),(sd*.24,.02,1.0),(sd*.46,.12,.96),(sd*.62,.26,.78),(sd*.6,.36,.55),(sd*.1,.2,.5)]
        for q in T[1:5]: tube(t,[T[0],q],[.026,.008],m,5)
        for a,b in zip(T[1:],T[2:]):
            mid=tuple(np.array(a)*.42+np.array(b)*.42+np.array(T[0])*.16); t.add([T[0],a,mid],[(0,1,2),(2,1,0)],m); t.add([T[0],mid,b],[(0,1,2),(2,1,0)],m)
    tube(t,[(.09,-.17,.46),(.13,-.25,.28),(.12,-.17,.12),(.12,-.25,.02),(.12,-.32,.015)],[.08,.055,.036,.03,.028],m,8)
    tube(t,[(-.09,-.2,.5),(-.13,-.38,.45),(-.12,-.5,.56),(-.12,-.58,.6)],[.08,.052,.034,.036],m,8)
    for i in range(9): p=[(0,.36,.54),(0,.26,.56),(0,.16,.55),(0,.05,.56),(0,-.08,.6),(0,-.17,.67),(0,-.23,.75),(0,-.27,.83),(0,-.31,.92)][i]; t.add([(p[0]-.012,p[1]-.05,p[2]-.015),(p[0]+.012,p[1]-.05,p[2]-.015),(p[0]+.012,p[1]+.05,p[2]-.015),(p[0]-.012,p[1]+.05,p[2]-.015),(0,p[1]+.05,p[2]+.05)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],m)
    tl=[(0,.38,.42),(.05,.52,.34),(.16,.62,.3),(.24,.62,.42),(.16,.6,.56),(.04,.62,.68),(.02,.68,.82),(.06,.72,.92)]; tube(t,tl,[.07,.052,.042,.036,.03,.026,.02,.014],m,8)
    t.add([(-.02,.7,.9),(.14,.74,.9),(.06,.74,1.04),(.06,.72,.9)],[(0,1,2),(2,1,0)],m); k.stamp(t,x,y,z,yaw,s)
def lion(k,x,y,z,s,yaw,m=ST):
    """couchant lion, s = length"""
    t=K("t"); tube(t,[(0,.45,.2),(0,.25,.24),(0,0,.24),(0,-.2,.32)],[.13,.17,.15,.17],m,10); ell(t,(0,-.3,.44),(.19,.17,.2),m,10,7); ell(t,(0,-.43,.46),(.1,.11,.11),m,9,6); ell(t,(0,-.52,.43),(.055,.06,.05),m,8,5)
    for sd in(-1,1): tube(t,[(sd*.13,-.15,.18),(sd*.14,-.35,.07),(sd*.14,-.6,.05)],[.09,.065,.055],m,8); tube(t,[(sd*.15,.35,.22),(sd*.21,.15,.12),(sd*.2,0,.05)],[.13,.09,.055],m,8)
    tube(t,[(0,.5,.12),(.2,.55,.06),(.32,.3,.05)],[.04,.03,.04],m,6); k.stamp(t,x,y,z,yaw,s)

# =====================================================================  CITY HALL (Lanchester, Stewart & Rickards, 1906)
CH_ID="6007dfdc-c339-44d4-b5b3-93b9580e6b73"
CH_RING=[(-40.8,-43.3),(-39.6,-43.3),(-38.1,-44.95),(-33.5,-44.95),(-32.2,-43.5),(-31.0,-43.5),(-31.0,-42.45),(-13.0,-42.45),(-13.0,-49.7),(11.3,-49.7),(11.3,-42.45),(29.6,-42.45),
 (29.6,-43.2),(30.6,-43.2),(31.9,-44.7),(36.1,-44.7),(37.5,-43.1),(39.4,-43.1),(39.4,-13.0),(42.3,-13.0),(42.3,14.8),(39.5,14.8),(39.5,44.9),(31.2,44.9),(31.2,50.65),(24.3,50.65),(24.3,49.8),
 (2.9,49.8),(1.4,51.0),(-1.6,51.0),(-3.1,49.8),(-24.8,49.8),(-24.8,50.65),(-31.45,50.65),(-31.45,45.3),(-41.0,45.3),(-41.0,24.2),(-42.05,23.2),(-42.05,5.6),(-44.4,3.1),(-44.4,-2.0),(-42.05,-4.5),(-42.05,-21.4),(-40.8,-22.6)]
ZS,ZE,ZP=7.6,14.6,16.4     # EST string course, entablature, parapet base
def ch_bay(k,f,a,ops,grand=False):
    """one bay: basement light, square-headed ground-floor window, tall round-headed first-floor window"""
    o=[(a,.7,1.3,1.1,"seg"),(a,3.05,1.85,3.3,None),(a,8.95,2.1,4.95,"round")]; ops+=o
    glaze(k,f,o[0],.45,2,1); glaze(k,f,o[1],.45,2,4); glaze(k,f,o[2],.5,4,5)
    surround(k,f,o[1],.2,.12); surround(k,f,o[2],.27,.17,sill=False)
    rbox(k,f,a-1.4,a+1.4,8.62,8.82,0,.46,ST)                            # balcony slab, brackets and balusters
    for s in(-1,1):
        rbox(k,f,a+s*1.0-.13,a+s*1.0+.13,8.1,8.62,0,.36,ST); rbox(k,f,a+s*1.3-.11,a+s*1.3+.11,8.82,9.62,.0,.44,ST); rbox(k,f,a+s*1.24-.17,a+s*1.24+.17,12.55,12.95,0,.28,ST)
    for i in range(6): p=f(a-1.0+.4*i,0,.3); k.stamp(t_baluster(.62,.1),p[0],p[1],8.82)
    rbox(k,f,a-1.4,a+1.4,9.44,9.62,.12,.46,ST)
def ch_wall(k,f,nb,plain=False,door=False):
    """a street front between two corners, nb bays"""
    ops=[]; w=f.L/max(nb,1)
    for i in range(nb):
        a=w*(i+.5)
        if door and i==nb//2:
            o=[(a,.35,2.3,4.9,"round"),(a,9.0,1.85,4.75,"round")]; ops+=o; glaze(k,f,o[0],.9,2,3,"glass_dark","wood_dark"); surround(k,f,o[0],.4,.28,sill=False); glaze(k,f,o[1],.5,4,5); surround(k,f,o[1],.3,.2)
            for s in(-1,1): p=f(a+s*1.75,0,.55); k.stamp(t_column(4.6,.5,"doric"),p[0],p[1],.6); rbox(k,f,a+s*1.75-.42,a+s*1.75+.42,-1.4,.6,0,.98,ST)
            rbox(k,f,a-2.35,a+2.35,5.2,5.75,0,1.05,ST); hood(k,f,a,5.75,5.1,kind="seg",o=1.2,h=1.1)
            for j in range(4): rbox(k,f,a-1.6-.3*j,a+1.6+.3*j,-1.4,.35-.17*j,0,1.2+.38*j,"pennant")
        else: ch_bay(k,f,a,ops)
    wall(k,f,-1.6,ZE,ops); courses(k,f,-1.4,2.3,ops,h=.62,out=.24,gap=.09,g=.05); courses(k,f,2.62,ZS-.02,ops,h=.45,out=.1,g=.24)
    if nb==0: courses(k,f,8.1,ZE,h=.46,out=.1); return
    n=nb+1
    for i in range(n):                                                    # channelled piers between the first-floor windows
        a=w*i; e=.62 if 0<i<nb else .8; lo=a-e if i>0 else -.16*f.c0; hi=a+e if i<nb else f.L+.16*f.c1
        if hi-lo>.25: courses(k,f,8.15,ZE,h=.46,out=.16,a0=lo if lo else 1e-6,a1=hi)
def city_hall(col):
    b,g=building(CH_ID); G=base_z(g)+.1; o,d=(-53,920),37.2; k=K("city_hall_walls",o,d,G); r=K("city_hall_roofs",o,d,G); t=K("city_hall_clock_tower",o,d,G); q=K("city_hall_dome",o,d,G)
    holes=[p for p in [k.loc(Polygon(h)).simplify(.45) for h in g.interiors]]; body=Polygon(CH_RING)
    E=edges(CH_RING); centre=sbox(-13.0,-49.7,11.3,-27)
    for i,f in enumerate(E):
        if i in(7,8,9): continue                                          # centre block is done separately
        nb=0 if f.L<2.1 else max(1,round(f.L/4.35)); door=(i==39)
        ch_wall(k,f,nb,door=door)
    # ---- centre block with the Council Chamber behind three great windows
    C=[(-13.0,-42.45),(-13.0,-49.7),(11.3,-49.7),(11.3,-42.45)]; I=[(-13.0+.95,-42.45),(-13.0+.95,-48.7),(11.3-.95,-48.7),(11.3-.95,-42.45)]
    for j in range(3):
        f=Fr(C[j],C[j+1]); f.c0,f.c1=(0,1) if j==0 else ((1,1) if j==1 else (1,0)); u=Fr(I[j],I[j+1]); u.c0,u.c1=f.c0,f.c1
        A=[3.6] if j!=1 else [2.6,6.4,17.9,21.7]; ops=[(a,3.05,1.8,3.3,None) for a in A]+[(a,.7,1.3,1.1,"seg") for a in A]
        if j==1: ops+=[(12.15,.55,3.0,5.4,"round")]
        for q_ in ops:
            if q_[2]==3.0: glaze(k,f,q_,1.0,4,4,"glass_dark","wood_dark"); surround(k,f,q_,.4,.2,sill=False)
            else: glaze(k,f,q_,.45,2,4 if q_[3]>2 else 1); surround(k,f,q_,.2,.12) if q_[3]>2 else None
        wall(k,f,-1.6,8.1,ops); courses(k,f,-1.4,2.3,ops,h=.62,out=.24,gap=.09,g=.05); courses(k,f,2.62,ZS-.02,ops,h=.45,out=.1,g=.24)
        H=[(u.L/2-.2,8.75,2.3,5.2,"round")] if j!=1 else [(u.L/2,8.75,3.1,5.45,"round"),(u.L/2-7.0,8.75,2.4,5.2,"round"),(u.L/2+7.0,8.75,2.4,5.2,"round")]
        for h in H: glaze(k,u,h,.6,4,5); surround(k,u,h,.36,.2); rbox(k,u,h[0]-h[2]/2-.62,h[0]-h[2]/2-.36,8.4,12.1,0,.16,ST); rbox(k,u,h[0]+h[2]/2+.36,h[0]+h[2]/2+.62,8.4,12.1,0,.16,ST)
        wall(k,u,8.0,ZE,H); X=[1.0,5.6] if j!=1 else [1.05,2.35,7.75,9.05,15.25,16.55,21.95,23.25]
        for a in X:                                                       # coupled Ionic columns on pedestals
            p=f(a if j!=2 else f.L-a,0,-.52); k.bx(p[0],p[1],8.1,.98,.98,.75,ST,f.r); k.stamp(t_column(ZE-8.85,.68,"ionic"),p[0],p[1],8.85,f.r)
            rel(k,u,sbox((a if j!=2 else f.L-a)-.95-.33,8.1,(a if j!=2 else f.L-a)-.95+.33,ZE),0,.1,ST)
        balus(k,f,8.1,.95,o=-.16,bay=3.2) if j!=1 else None
    k.flat(Polygon(C),8.1,ST)
    string(k,CH_RING,ZS,.5,.26); string(k,CH_RING,2.3,.34,.3); entab(k,CH_RING,ZE,ZP-ZE,1.0,sp=.6)
    k.flat(body.buffer(-.28).difference(shapely.unary_union(holes)),ZP,"lead")
    for i,f in enumerate(E):
        if i in(0,1,2,3,4,5,7,8,9,12,13,14,15,16) or f.L<1.3: continue
        a0=.3 if i==6 else 0; balus(k,f,ZP,1.2,a0=a0,bay=4.35)
    # ---- inner courts: plain ashlar and sash windows
    for h in holes:
        R=list(shapely.geometry.polygon.orient(h,-1.0).exterior.coords)[:-1]
        for i in range(len(R)):
            if math.dist(R[i],R[(i+1)%len(R)])<.3: continue
            f=Fr(R[i],R[(i+1)%len(R)]); n=int(f.L/3.6); ops=[(f.L*(j+.5)/n,z,1.3,hh,None) for j in range(n) for z,hh in((2.6,2.6),(7.6,2.9),(12.0,2.0))]
            for q_ in ops: glaze(k,f,q_,.22,2,3); rbox(k,f,q_[0]-.8,q_[0]+.8,q_[1]-.16,q_[1],0,.1,ST)
            wall(k,f,-1.5,ZP+.7,ops); rbox(k,f,0,f.L,ZP+.55,ZP+.75,-.4,.1,ST)
        k.drape(h,.45,"asphalt_light")
    # ---- porte-cochere
    U0,U1,V0,V1=-4.45,2.75,-58.6,-49.7; pc=[(U0,V1),(U0,V0),(U1,V0),(U1,V1)]; zt=7.2
    for j in range(3):
        f=Fr(pc[j],pc[j+1]); f.c0,f.c1=float(j>0),float(j<2); op=(f.L/2,-.2,4.4 if j==1 else 5.0,6.0 if j==1 else 5.9,"round"); hole=Polygon(opoly(op[0],-1.6,op[2],op[3]+1.4,"round"))
        rel(k,f,sbox(.02 if j!=1 else 0,-1.6,f.L-.02 if j!=1 else f.L,zt).difference(hole),-.85,0,ST,back=True); courses(k,f,-1.4,zt-.05,[(op[0],-1.6,op[2],op[3]+1.4,"round")],h=.5,out=.14,g=.36)
        A=opoly(op[0],-1.4,op[2],op[3]+1.2,"round"); surround(k,f,(op[0],-1.4,op[2],op[3]+1.2,"round"),.36,.22,sill=False); lathe_shield(k,*f(op[0],0,.32)[:2],6.0,1.35,f.r)
        balus(k,f,zt+1.0,1.0,bay=2.6,urn=j==1)
    entab(k,pc,zt,1.0,.62,closed=False,sp=.45); k.flat(sbox(U0,V0,U1,V1),zt+1.0,"lead"); k.flat(sbox(U0,V0,U1,V1),zt-.1,ST,up=False)
    for s in(-1,1):                                                       # bronze lanterns by the arch
        x=-.85+s*5.6; k.bx(x,-51.2,-1.4,.9,.9,2.3,ST); lathe(k,x,-51.2,.9,[(.2,0),(.08,.3),(.07,1.9),(.16,2.0)],8,"bronze"); lathe(k,x,-51.2,2.9,[(.16,0),(.27,.15),(.27,.65),(.05,.95)],6,"glass",smooth=False)
    # ---- attic over the centre block
    AT=[(-12.3,-48.9),(10.6,-48.9),(10.6,-27.6),(-12.3,-27.6)]; za=19.5
    for f in edges(AT):
        n=5 if f.L>22 else 4; w=f.L/n; wall(k,f,ZP-.1,za,[])
        for i in range(n+1): a=min(max(w*i,.7),f.L-.7); rbox(k,f,a-.7,a+.7,ZP,za,0,.2,ST)
        for i in range(n): rbox(k,f,w*i+1.2,w*(i+1)-1.2,ZP+.9,za-.6,0,.1,ST)
    sweep(k,AT,[(0,za),(.1,za),(.15,za+.12),(.5,za+.2),(.55,za+.42),(.7,za+.55),(.7,za+.62),(-.4,za+.7)],ST); k.flat(Polygon(AT),za+.68,"lead")
    group(k,-10.2,-48.0,za+.7,1.0,0,centre="robed",sides="seated",seed=3); group(k,8.5,-48.0,za+.7,1.0,0,centre="raise",sides="seated",seed=4)
    f=Fr((-13,-49.7),(11.3,-49.7)); lathe_shield(k,-.85,-49.4,ZP+.2,2.7,0); [fig(k,-.85+s*1.9,-49.1,ZP+.1,2.5,s*.4,"robed") for s in(-1,1)]
    # ---- Council Chamber drum and dome (lead, ribbed) with lantern and dragon
    X,Y=-.85,-38.25; zb=za+.68; R=8.7; q.frustum(X,Y,zb-.1,zb+.5,R+.75,R+.75,ST,8,pi/8); c=circ(X,Y,R,48); lathe(q,X,Y,zb+.5,[(R,0),(R,2.7)],48,ST,cap=False)
    for i in range(16):
        a=2*pi*(i+.5)/16; f=Fr((X+R*math.cos(a)-.6*-math.sin(a),Y+R*math.sin(a)-.6*math.cos(a)),(X+R*math.cos(a)+.6*-math.sin(a),Y+R*math.sin(a)+.6*math.cos(a))); rbox(q,f,.15,1.05,zb+.5,zb+3.0,-.3,.24,ST)
        a=2*pi*i/16; T=np.array([-math.sin(a),math.cos(a)]); P=np.array([X,Y])+(R*math.cos(pi/16)+.13)*np.array([math.cos(a),math.sin(a)]); f=Fr(P-T*1.2,P+T*1.2)
        disc(q,f,1.2,zb+1.72,[(.86,-.2),(.86,.16),(.74,.2),(.6,.12),(.58,-.12)],ST,24); disc(q,f,1.2,zb+1.72,[(.6,-.1),(.001,-.1)],"window",24,False)
        for dx in(0,pi/2): tube(q,[f(1.2-.58*math.cos(dx),zb+1.72-.58*math.sin(dx),-.06),f(1.2+.58*math.cos(dx),zb+1.72+.58*math.sin(dx),-.06)],.03,"white_wood",4)
    zd=zb+3.1; sweep(q,c,[(.05,zd-.2),(.18,zd-.1),(.2,zd),(.62,zd+.1),(.66,zd+.36),(.8,zd+.48),(.8,zd+.55),(.1,zd+.62),(-.2,zd+.95)],ST)
    zd+=.9; Rd=8.35; hd=7.0; th=np.linspace(0,1.44,15); lathe(q,X,Y,zd,[(Rd+.25,0),(Rd+.25,.25),(Rd,.4)],64,"lead",cap=False); pr=[(Rd*math.cos(a),.4+hd*math.sin(a)) for a in th]; lathe(q,X,Y,zd,pr,64,"lead",merge=True)
    for i in range(24):
        a=2*pi*(i+.5)/24; tube(q,[(X+(r_+.02)*math.cos(a),Y+(r_+.02)*math.sin(a),zd+h_+.03) for r_,h_ in pr],[.17]*8+[.14]*4+[.1]*3,"lead",6)
    for r_,h_ in((pr[1][0],pr[1][1]),): tube(q,[(X+(r_+.03)*math.cos(a),Y+(r_+.03)*math.sin(a),zd+h_) for a in np.linspace(0,2*pi,49)],.13,"lead",6)
    zl=zd+hd+.3; lathe(q,X,Y,zl-.25,[(1.75,0),(1.75,.35),(1.4,.5),(1.3,.6)],24,"lead"); lathe(q,X,Y,zl+.35,[(.78,0),(.78,1.5)],16,"glass_dark",cap=False)
    for i in range(8): a=2*pi*(i+.5)/8; q.stamp(t_column(1.5,.2,"doric","lead",10),X+1.05*math.cos(a),Y+1.05*math.sin(a),zl+.35)
    lathe(q,X,Y,zl+1.85,[(1.2,0),(1.42,.14),(1.42,.26),(1.1,.34),(1.0,.55),(.72,.85),(.42,1.0),(.42,1.12),(.62,1.2),(.62,1.32)],24,"lead"); dragon(q,X,Y,zl+3.15,2.9,-.5,"lead")
    # ---- corner pavilions
    for (x0,x1,xc) in((-40.8,-31.0,-35.8),(29.6,39.4,34.0)):
        A=[(x0+.5,-42.9),(x1-.5,-42.9),(x1-.5,-34.2),(x0+.5,-34.2)]; z1=19.3
        for f in edges(A):
            o_=(f.L/2,ZP+.75,1.7,1.7,"full"); wall(k,f,ZP-.1,z1,[o_]); glaze(k,f,o_,.35,2,2); disc(k,f,f.L/2,ZP+1.6,[(1.15,0),(1.15,.16),(1.0,.22),(.85,.1)],ST,24); hood(k,f,f.L/2,z1-.35,3.6,kind="seg",o=.5,h=.6)
            for s in(0,1): courses(k,f,ZP,z1,a0=-.14 if s==0 else f.L-1.6,a1=1.6 if s==0 else f.L+.14,out=.14)
        sweep(k,A,[(0,z1),(.12,z1),(.18,z1+.14),(.52,z1+.22),(.56,z1+.42),(.7,z1+.52),(.7,z1+.6),(-.5,z1+.7)],ST)
        sloped(r,Polygon(A).buffer(-.35),z1+.66,.55,1.2,1.9,"lead","lead"); lathe(r,xc,-38.55,z1+2.5,[(.9,0),(.9,.3),(.5,.45),(.5,.9),(.62,1.0),(.2,1.5),(.06,1.9),(.02,2.6)],12,"lead")
        group(k,xc,-43.95,ZP+.05,1.22,0,centre="seated",sides="seated",seed=5+int(xc)); [urn_(k,x,-42.6,z1+.65,1.5) for x in(x0+.9,x1-.9)]
    # ---- slate roofs behind the balustrades (ranges read from the plan; ridge heights EST), rooflights, chimneys
    for x0,y0,x1,y1 in((-30.2,-41,-14.2,-32.2),(12.6,-41,28.6,-32.2),(-39.4,-33,-32.6,-5.4),(-39.4,6.2,-32.6,43.6),(31.4,-33,38,43.6),(-31.5,34.8,30.8,48.4),(-31.8,-1.8,16.2,9.6),(-10,-26.6,8.6,-3.2),(17,-1.8,41,9.6)):
        lx,ly=x1-x0,y1-y0; a=0 if lx>=ly else pi/2; L,W=max(lx,ly),min(lx,ly); hh=W*.3; cx,cy=(x0+x1)/2,(y0+y1)/2; r.hip(cx,cy,ZP+.12,L,W,hh,"slate",a)
        e=(L-W)/2; rd=[(cx-e*math.cos(a),cy-e*math.sin(a),ZP+.14+hh),(cx+e*math.cos(a),cy+e*math.sin(a),ZP+.14+hh)]; r.beam(*rd,.13,"lead")
        for sx in(-1,1):
            for sy in(-1,1): u_,v_=sx*L/2,sy*W/2; r.beam(rd[0] if sx<0 else rd[1],(cx+u_*math.cos(a)-v_*math.sin(a),cy+u_*math.sin(a)+v_*math.cos(a),ZP+.14),.1,"lead")
    for x,y,L,W,a in((-1,-15,12,4.6,pi/2),(0,41.6,20,3.6,0),(-14,3.9,14,3.2,0)):
        z=ZP+(3.4 if a==0 else 5.0); z+=0 if y!=41.6 else .5; r.bx(x,y,z-1.4,L,W,1.9,"lead",a); r.hip(x,y,z+.5,L,W,W*.28,"rooflight",a,.1)
        for i in range(int(L/1.2)+1): u_=-L/2+i*L/int(L/1.2); r.beam((x+u_*math.cos(a)+W/2*math.sin(a),y+u_*math.sin(a)-W/2*math.cos(a),z+.52),(x+max(min(u_,L/2-W/2),W/2-L/2)*math.cos(a),y+max(min(u_,L/2-W/2),W/2-L/2)*math.sin(a),z+.54+W*.28),.05,"lead",4); r.beam((x+u_*math.cos(a)-W/2*math.sin(a),y+u_*math.sin(a)+W/2*math.cos(a),z+.52),(x+max(min(u_,L/2-W/2),W/2-L/2)*math.cos(a),y+max(min(u_,L/2-W/2),W/2-L/2)*math.sin(a),z+.54+W*.28),.05,"lead",4)
    for x,y,a in((-27,-34.3,0),(-17,-34.3,0),(15.5,-34.3,0),(25.5,-34.3,0),(-33.2,-14,1),(-33.2,14,1),(33,-7,1),(33,22,1),(-12,36.5,0),(12,36.5,0),(-28,40,0),(29,36,0)):
        lx,ly=(2.2,1.0) if a==0 else (1.0,2.2); r.bx(x,y,ZP-.2,lx,ly,5.3,ST); r.bx(x,y,ZP+5.1,lx+.3,ly+.3,.22,ST); r.bx(x,y,ZP+5.32,lx+.1,ly+.1,.18,ST)
        for s in(-.6,0,.6): lathe(r,x+(s if a==0 else 0),y+(s if a else 0),ZP+5.5,[(.16,0),(.13,.5),(.17,.55),(.17,.62)],8,"terracotta")
    # small ventilation tower over the rear range (listed as 'smaller tower to rear'; position and size EST)
    A=[(-1.9,30.6),(2.9,30.6),(2.9,35.4),(-1.9,35.4)]; z1=25.2
    for f in edges(A):
        o_=(f.L/2,20.0,1.5,3.9,"round"); hole=Polygon(opoly(*o_)); rel(k,f,sbox(0,-1,f.L,z1).difference(hole),-.3,0,ST); surround(k,f,o_,.22,.12); [rbox(k,f,o_[0]-.75,o_[0]+.75,20.1+.4*j,20.25+.4*j,-.3,-.05,ST) for j in range(8)]
        for s in(0,1): courses(k,f,ZP,z1,a0=-.1 if s==0 else f.L-.9,a1=.9 if s==0 else f.L+.1,out=.1)
    entab(k,A,z1,1.0,.6,sp=.4); lathe(r,.5,33.0,z1+1.0,[(2.3,0),(2.25,.6),(1.9,1.4),(1.2,2.1),(.6,2.5),(.55,3.4),(.75,3.5),(.3,4.1),(.08,4.6),(.03,5.6)],16,"lead",merge=False)
    ch_tower(t); [x.finish(col) for x in(k,r,q,t)]
    return G
def ch_tower(t):
    """59 m clock tower over the west entrance: plain shaft, open belfry, clock stage with the Four Winds, putti stage, cupola. Stage heights EST"""
    X,Y=-31.9,1.1; sq=lambda h:[(X-h,Y-h),(X+h,Y-h),(X+h,Y+h),(X-h,Y+h)]
    def cham(h,c): return [(X-h+c,Y-h),(X+h-c,Y-h),(X+h,Y-h+c),(X+h,Y+h-c),(X+h-c,Y+h),(X-h+c,Y+h),(X-h,Y+h-c),(X-h,Y-h+c)]
    H=4.45; z1=30.2
    for f in edges(sq(H)):
        ops=[(f.L/2,18.6,.9,2.6,"round"),(f.L/2,23.0,.9,2.6,"round"),(f.L/2,27.2,.9,1.5,None)]
        for o in ops: glaze(t,f,o,.6,1,3); surround(t,f,o,.18,.1)
        wall(t,f,14.0,z1,ops)
        for s in(0,1): courses(t,f,16.4,z1-.05,h=.5,out=.12,a0=-.12 if s==0 else f.L-1.75,a1=1.75 if s==0 else f.L+.12)
    string(t,sq(H),17.4,.5,.3); entab(t,sq(H),z1,1.5,.9,sp=.5); zb=z1+1.5; t.flat(Polygon(sq(H)),zb,ST)
    for f in edges(sq(H-.15)): balus(t,f,zb,1.05,o=-.1,bay=9,sp=.3)
    # belfry: open arches, diagonal coupled columns
    h=3.45; z2=zb+10.3
    for f in edges(cham(h,1.05)):
        if f.L>2:
            o=(f.L/2,zb+1.3,2.35,7.7,"round"); rel(t,f,sbox(0,zb,f.L,z2).difference(Polygon(opoly(*o))),-1.0,0,ST,back=True); surround(t,f,o,.3,.2); rbox(t,f,o[0]-1.55,o[0]-1.17,zb+7.75,zb+8.05,0,.26,ST); rbox(t,f,o[0]+1.17,o[0]+1.55,zb+7.75,zb+8.05,0,.26,ST)
            for i in range(6): p=f(o[0]-.98+.39*i,0,-.3); t.stamp(t_baluster(.8,.11),p[0],p[1],zb+1.3)
            rbox(t,f,o[0]-1.17,o[0]+1.17,zb+2.1,zb+2.3,-.5,-.1,ST)
        else: rel(t,f,sbox(0,zb,f.L,z2),-1.0,0,ST); 
    lathe(t,X,Y,zb+3.4,[(1.0,0),(.95,.15),(.72,.6),(.6,1.1),(.42,1.35),(.1,1.45),(.08,2.4)],20,"bronze"); t.beam((X-2.4,Y,zb+5.8),(X+2.4,Y,zb+5.8),.14,"wood_dark")
    parts=[Polygon(cham(h+.12,1.0))]
    for i in range(4):
        a=pi/4+i*pi/2; c,s=math.cos(a),math.sin(a); r=4.35
        for w in(-.62,.62): x,y=X+r*c-w*s,Y+r*s+w*c; t.bx(x,y,zb,1.05,1.05,1.35,ST,a); t.stamp(t_column(z2-zb-1.35,.78,"ionic"),x,y,zb+1.35,a+pi/2)
        parts.append(rect(X+(r-.55)*c,Y+(r-.55)*s,1.9,2.15,a))
    R=list(shapely.geometry.polygon.orient(shapely.unary_union(parts).simplify(.05),1.0).exterior.coords)[:-1]
    entab(t,R,z2,1.6,.75,sp=.42); t.flat(Polygon(R),z2+1.6,ST); t.flat(Polygon(R),z2,ST,up=False); zc=z2+1.6
    # clock stage
    h=3.05; z3=zc+6.1
    for f in edges(cham(h,1.0)):
        wall(t,f,zc-.1,z3,[])
        if f.L<2: rbox(t,f,.1,f.L-.1,zc+.4,z3-.3,0,.12,ST); continue
        a,z=f.L/2,zc+3.1; courses(t,f,zc+.1,z3,[(a,z-2.2,4.4,4.4,"full")],h=.46,out=.09,g=.0)
        disc(t,f,a,z,[(2.42,0),(2.42,.3),(2.3,.42),(2.12,.44),(2.02,.34),(1.9,.3),(1.86,.14)],ST,40); disc(t,f,a,z,[(1.88,.16),(1.80,.24),(1.72,.24),(1.68,.18)],"gold",40); disc(t,f,a,z,[(1.7,.17),(1.16,.17)],"dial_ivory",40,False); disc(t,f,a,z,[(1.18,.17),(1.14,.21),(1.08,.21),(1.06,.17)],"gold",40); disc(t,f,a,z,[(1.08,.165),(.001,.165)],"gold",40,False)
        for j in range(12):
            b=2*pi*j/12; T=np.array([math.cos(b),math.sin(b)]); N=np.array([-T[1],T[0]]); w=.075 if j%3 else .12; Q=[T*1.24-N*w,T*1.63-N*w*1.15,T*1.63+N*w*1.15,T*1.24+N*w]; rel(t,f,Polygon([(a+u[0],z+u[1]) for u in Q]),.17,.2,"black_metal",sides=False)
        for b,l,w in((pi/2-2*pi*10.15/12,1.0,.1),(pi/2-2*pi*9/60,1.55,.065)): T=np.array([math.cos(b),math.sin(b)]); N=np.array([-T[1],T[0]]); Q=[-T*.32-N*w,T*l*.7-N*w*1.2,T*l,T*l*.7+N*w*1.2,-T*.32+N*w]; rel(t,f,Polygon([(a+u[0],z+u[1]) for u in Q]),.2,.25,"black_metal")
        A=np.linspace(.33,pi-.33,17); band=lambda r0,r1:Polygon([(a+r1*math.cos(b),z+r1*math.sin(b)) for b in A]+[(a+r0*math.cos(b),z+r0*math.sin(b)) for b in A[::-1]]); rel(t,f,band(2.5,2.72),0,.62,ST); rel(t,f,band(2.72,2.95),0,.85,ST)
        lathe_shield(t,*f(a,0,.75)[:2],z+2.3,1.5,f.r); [rbox(t,f,a+s*1.25-.3,a+s*1.25+.3,zc,zc+.6,0,.5,ST) for s in(-1,1)]
    for i in range(4):                                                    # the Four Winds
        a=pi/4+i*pi/2; c,s=math.cos(a),math.sin(a); x,y=X+4.05*c,Y+4.05*s; lathe(t,x,y,zc,[(.85,0),(.85,.25),(.62,.4),(.6,.9),(.78,1.0),(.78,1.15)],12,ST); fig(t,x,y,zc+1.15,3.3,a+pi/2,("raise","lean","raise","robed")[i])
        for sd in(-1,1): w=[(0,0),(1.0,.55),(1.25,1.3),(1.0,1.9),(.75,1.2),(.3,.6)]; f=Fr((x-c*.35,y-s*.35),(x-c*.35-sd*s,y-s*.35+sd*c)); rel(t,f,Polygon([(p*.8,zc+3.0+q_*.8) for p,q_ in w]),-.06,.06,ST,back=True)
    entab(t,cham(h,1.0),z3,1.0,.62,sp=.36,arch=False); t.flat(Polygon(cham(h,1.0)),z3+1.0,ST); z4=z3+1.0
    # putti and cartouche stage, then the stone cupola
    O=circ(X,Y,2.5,8,pi/8); z5=z4+2.6
    for i,f in enumerate(edges(O)):
        wall(t,f,z4-.1,z5,[]); 
        if i%2==1: lathe_shield(t,*f(f.L/2,0,.15)[:2],z4+.45,1.75,f.r)
        else: a=math.atan2(f.n[1],f.n[0]); volute(t,X+2.2*math.cos(a),Y+2.2*math.sin(a),z4,2.5,.7,a,out=.95); 
    for i in range(4): a=i*pi/2+pi/4; [fig(t,X+3.0*math.cos(a+s*.27),Y+3.0*math.sin(a+s*.27),z4,1.55,a+pi/2,"putto") for s in(-1,1)] if False else None
    for i in range(4): a=i*pi/2; [fig(t,X+2.95*math.cos(a+s*.24),Y+2.95*math.sin(a+s*.24),z4,1.5,a+pi/2+s*.5,"putto") for s in(-1,1)]
    sweep(t,O,[(0,z5),(.1,z5),(.15,z5+.12),(.42,z5+.2),(.5,z5+.42),(-.3,z5+.5)],ST); lathe(t,X,Y,z5+.45,[(2.45,0),(2.4,.35),(2.3,.8),(2.05,1.35),(1.65,1.9),(1.15,2.3),(.7,2.5)],24,ST,merge=True)
    for i in range(8): a=2*pi*i/8; tube(t,[(X+r_*math.cos(a),Y+r_*math.sin(a),z5+.45+h_) for r_,h_ in((2.47,.05),(2.42,.4),(2.32,.85),(2.07,1.4),(1.67,1.95),(1.17,2.35),(.72,2.55))],[.16,.16,.15,.14,.13,.11,.1],ST,6)
    z6=z5+2.95; lathe(t,X,Y,z6,[(.8,-.05),(.8,.15),(.52,.25),(.5,.75),(.68,.85),(.68,.98),(.3,1.2),(.12,1.35)],16,ST); lathe(t,X,Y,z6+1.35,[(.05,0),(.26,.2),(.3,.42),(.2,.62),(.05,.72),(.035,1.5),(.002,2.2)],12,"gold",merge=True,cap=False)
    t.top=z6+3.55

# =====================================================================  NATIONAL MUSEUM CARDIFF (Smith & Brewer, 1910-27, later galleries)
MU_ID="61c79cbc-b8e2-4bc5-82d6-3480d17e5d6c"
MU_ARC=[(39.7,2.7),(43.8,4.1),(46.4,5.5),(50.3,9.9),(52.0,13.3),(53.0,17.1),(53.1,19.3),(52.2,24.2),(50.6,27.5),(48.1,30.5),(45.4,32.7),(42.2,34.2),(39.7,34.8)]
MU_RING=[(-41.35,-53.8),(-34.0,-53.8),(-34.0,-56.1),(-22.4,-56.1),(-22.4,-53.8),(17.6,-53.8),(17.6,-56.1),(29.2,-56.1),(29.2,-53.8),(36.5,-53.8),(36.5,-43.5),(35.5,-43.5),(35.5,-16.7),(37.8,-16.7),(37.8,-3.6),(39.7,-3.6),
 (39.7,40.5),(37.9,40.5),(37.9,54.0),(36.2,54.0),(36.2,58.95),(29.0,58.95),(29.0,61.1),(17.6,61.1),(17.6,55.3),(15.5,55.3),(15.5,38.9),(12.6,38.9),(12.6,36.6),(-12.8,36.6),(-12.8,39.6),(-20.5,39.6),(-20.5,55.8),(-22.5,55.8),(-22.5,61.2),(-34.1,61.2),(-34.1,58.9),
 (-41.35,58.9),(-41.35,54.2),(-43.0,54.2),(-43.0,39.2),(-41.35,39.2),(-41.35,-2.1),(-43.0,-2.1),(-43.0,-17.1),(-41.35,-17.1)]
MF,ME,MP=2.7,12.3,14.9     # EST portico floor, underside of entablature, parapet base (the 30 m dome height is published)
def mu_glaze(k,f,o,rev=.45,nx=3,nz=6): glaze(k,f,o,rev,nx,nz,"window","dark_frame",bar=.05)
def mu_bays(k,f,nb,m=ST,upper=True):
    """plain wing wall: tall gallery windows between shallow pilasters, attic lights above, banded plinth"""
    ops=[]; w=f.L/max(nb,1)
    for i in range(nb):
        a=w*(i+.5); o=[(a,3.5,2.15,5.3,None)]+([(a,10.0,1.9,1.25,None)] if upper else [])+[(a,.85,1.3,.95,None)]; ops+=o
        mu_glaze(k,f,o[0]); surround(k,f,o[0],.26,.14); rbox(k,f,a-1.6,a+1.6,9.05,9.27,0,.36,m); rbox(k,f,a-1.45,a+1.45,8.93,9.05,0,.2,m)
        for q in o[1:]: mu_glaze(k,f,q,.35,3,2)
        if upper: surround(k,f,o[1],.16,.08,key=False)
    wall(k,f,-5.2,ME,ops,m); courses(k,f,-1.5,MF-.3,ops,m,h=.55,out=.2,gap=.05,g=.04)
    n=nb+1
    for i in range(n if nb else 0):
        a=w*i; lo=a-.5 if i else 0; hi=a+.5 if i<nb else f.L
        rbox(k,f,lo,hi,MF,ME-.55,0,.16,m); rbox(k,f,lo-(.06 if i else 0),hi+(.06 if i<nb else 0),ME-.55,ME-.2,0,.26,m); rbox(k,f,lo-(.05 if i else 0),hi+(.05 if i<nb else 0),MF,MF+.45,0,.25,m)
def mu_pavilion(k,f,groups=1,seed=1):
    """projecting bay: a tall window between two Doric columns in antis"""
    L=f.L; w=min(2.1,L*.17); r=Fr(f.p-f.n*1.25,f.q-f.n*1.25); T=t_column(ME-MF,1.32,"doric",ST,28,True)
    for a0,a1 in((0,w),(L-w,L)):                                          # antae with their returns
        wall(k,f,-5.2,ME,[],a0=a0,a1=a1); rbox(k,f,a0-(.0 if a0 else .1),a1+(.1 if a1==L else 0),ME-.6,ME-.22,0,.12,ST); x=a1 if a0==0 else a0; q=[f(x,z,o) for z,o in((-1.6,-1.25),(-1.6,0),(ME,0),(ME,-1.25))]; k.add(q if a0==0 else q[::-1],[(0,1,2,3)],ST)
    wall(k,f,-5.2,MF,[],a0=w,a1=L-w); courses(k,f,-1.5,MF-.3,h=.55,out=.2,gap=.05); k.add([f(w,MF,0),f(L-w,MF,0),f(L-w,MF,-1.25),f(w,MF,-1.25)],[(0,1,2,3)],ST); k.add([f(w,ME,0),f(L-w,ME,0),f(L-w,ME,-1.25),f(w,ME,-1.25)],[(3,2,1,0)],ST)
    c=L/2; ww=3.0 if L<13 else 3.8; o=[(c,MF+.75,ww,5.6,None),(c,ME-2.35,ww,1.6,None)]
    for q in o: mu_glaze(k,r,q,.4,4,6 if q[3]>3 else 2); surround(k,r,q,.3,.16,key=False)
    hood(k,r,c,MF+6.75,ww+1.3,o=.45,h=.01); wall(k,r,MF-.1,ME,o,a0=w,a1=L-w); d=ww/2+1.32
    for s in(-1,1): p=f(c+s*d,0,-.72); k.stamp(T,p[0],p[1],MF,f.r)
def museum(col):
    # G is the forecourt; the service yard behind lies 4.5 m lower, so the walls run on down
    b,g=building(MU_ID); G=13.3; o,d=(31,997),37.0; k=K("museum_walls",o,d,G); q=K("museum_dome",o,d,G); r=K("museum_roofs",o,d,G); st=K("museum_steps",o,d,G)
    E=edges(MU_RING); XC=-2.4; X0,X1=-15.2,10.4; courts=[Polygon(k.loc(Polygon(h)).simplify(.4)) for p in polys(g) for h in p.interiors]
    for i,f in enumerate(E):
        m=(f.p+f.q)/2; tn=f.n
        if i in(2,6): mu_pavilion(k,f); continue
        if i==4:                                                          # entrance front: wall, recessed portico, wall
            for a0,a1 in((0,X0+22.4),(X1+22.4,f.L)):
                h=Fr(f(a0,0)[:2],f(a1,0)[:2]); mu_bays(k,h,1)
            continue
        if i in(43,40): mu_pavilion(k,f); continue                       # Museum Avenue pavilions
        if f.L<2.4: wall(k,f,-5.2,ME,[]); courses(k,f,-1.5,MF-.3,h=.55,out=.2,gap=.05); continue
        if 16<=i<17:                                                      # Park Place side, with the lecture theatre against it
            for a0,a1,n in((0,6.3,1),(38.4,f.L,1)): mu_bays(k,Fr(f(a0,0)[:2],f(a1,0)[:2]),n)
            wall(k,f,8.0,ME,[],a0=6.3,a1=38.4); continue
        mu_bays(k,f,max(1,round(f.L/5.3)),upper=m[1]<45)
    # ---- portico: coupled fluted Doric columns in front of the bronze doors
    vb=-47.6; bk=Fr((X0,vb),(X1,vb)); L=X1-X0; T=t_column(ME-MF,1.45,"doric",ST,28,True)
    for u in(X0,X1): f=Fr((X0,-53.8),(X0,vb)) if u==X0 else Fr((X1,vb),(X1,-53.8)); wall(k,f,MF-.2,ME,[]); rbox(k,f,0 if u==X1 else .0,f.L,ME-.6,ME-.22,0,.12,ST); rbox(k,f,0,f.L,MF,MF+.5,0,.1,ST)
    ops=[(L/2,MF+.02,3.0,5.6,None),(L/2-8.2,MF+.9,2.5,4.7,None),(L/2+8.2,MF+.9,2.5,4.7,None),(L/2,MF+7.0,2.6,1.7,None),(L/2-8.2,MF+7.0,2.5,1.7,None),(L/2+8.2,MF+7.0,2.5,1.7,None)]; wall(k,bk,MF-.2,ME,ops)
    for j,o_ in enumerate(ops):
        if j==0: glaze(k,bk,o_,.6,2,4,"door_bronze","bronze"); surround(k,bk,o_,.55,.22,"granite",key=False,sill=False); hood(k,bk,L/2,MF+6.3,5.0,o=.5,h=.01)
        else: mu_glaze(k,bk,o_,.45,3,5 if j<3 else 2); surround(k,bk,o_,.28,.14,key=False)
    k.flat(sbox(X0,-53.8,X1,vb),MF,"paving"); k.flat(sbox(X0,-53.8,X1,vb),ME+.02,ST,up=False)
    for i in range(7): rbox(k,bk,X0-X0+L*i/7-.18 if i else 0,L*i/7+.18,ME-.5,ME+.02,0,6.2,ST)
    pr=1.95; gc=5.0; gs=(L-gc-4*pr-4*.0-2*1.5)/2
    for s in(-1,1):
        for a in(gc/2+.75,gc/2+.75+pr,L/2-.95-pr,L/2-.95): k.stamp(T,(X0+X1)/2+s*a,-52.95,MF)
    f=Fr((X0,-53.8),(X1,-53.8)); wall(k,f,-5.2,MF,[]); rbox(k,f,0,L,ME-.0,ME+.03,-1.7,0,ST)
    entab(k,MU_RING,ME,MP-ME,1.15,sp=.95); string(k,MU_RING,MF-.32,.32,.28); body=Polygon(MU_RING)
    # ---- steps: a double flight of granite between lamp pedestals
    def ground(u,v): return float(st.gz(u,v))
    zg=min(ground(u,-61.5) for u in(-12,8)); nr=max(8,round((MF-zg)/.155)); rs=(MF-zg)/nr; v=-53.8; z=MF
    v-=.9; st.bx((X0+X1)/2,-54.25,-1.5,L+.1,.95,MF+1.5-.005,"granite")
    for i in range(1,nr):
        z=MF-rs*i; t=.36+(1.3 if i==nr//2 else 0); w=L-1.0+(1.1 if i>nr//2 else 0); st.bx((X0+X1)/2,v-t/2,-1.6,w,t+.02,z+1.6,"granite"); v-=t
    for s in(-1,1):
        u=(X0+X1)/2+s*(L/2+.75); st.bx(u,-57.0,-1.6,1.9,6.6,1.6+MF-.35,ST); st.bx(u,-57.0,MF-.35,2.15,6.85,.3,ST); st.bx(u,-59.2,MF-.05,1.15,1.15,.9,ST)
        lathe(st,u,-59.2,MF+.85,[(.34,0),(.3,.15),(.12,.4),(.1,1.0),(.14,1.1),(.085,1.3),(.075,2.9),(.16,3.0),(.2,3.15)],12,"bronze"); lathe(st,u,-59.2,MF+4.0,[(.2,0),(.33,.2),(.33,.6),(.2,.85),(.05,1.0)],10,"lamp_glass")
    # ---- attics, sculpture groups, balustrades
    k.flat(body.buffer(-.28).difference(shapely.unary_union(courts)),MP,"lead")
    for i,f in enumerate(E):
        if f.L<1.6 or i in(2,6,40,43): continue
        balus(k,f,MP,1.2,bay=5.3,sp=.38)
    for n,i in enumerate((2,6,43,40)):
        f=E[i]; c=f.L/2; h=2.5; A=[f(1.5,0,-.75)[:2],f(f.L-1.5,0,-.75)[:2],f(f.L-1.5,0,-4.6)[:2],f(1.5,0,-4.6)[:2]]
        for u in edges(A): wall(k,u,MP-.1,MP+h,[]); 
        sweep(k,A,[(0,MP+h),(.1,MP+h+.05),(.32,MP+h+.15),(.36,MP+h+.38),(-.3,MP+h+.45)],ST); k.flat(Polygon(A),MP+h+.42,"lead"); u=edges(A)[0]; rbox(k,u,2.6,u.L-2.6,MP+.5,MP+h-.3,0,.1,ST)
        rbox(k,f,0,f.L,MP,MP+.75,-1.9,-.12,ST)
        for s in(-1,1): p=f(c+s*(f.L/2-2.1),0,-1.05); group(k,p[0],p[1],MP+.75,1.2,f.r,centre=("seated","robed","seated","raise")[(n+(s>0))%4],sides="seated",seed=11+n*2+(s>0))
    # ---- drum with concave corners, lunettes, heraldic beasts, lead dome
    X,Y=XC,-36.0; P=sbox(X-12.2,Y-11.4,X+12.2,Y+11.4); C=list(shapely.geometry.polygon.orient(P,1.0).exterior.coords)[:-1]; z0=MP+1.5
    for f in edges(C): wall(q,f,MP-.1,z0,[])
    sweep(q,C,[(0,z0),(.12,z0+.05),(.18,z0+.28),(-.4,z0+.32)],ST); q.flat(P,z0+.3,"lead"); h,c=9.7,4.7; D=[]; z0+=.3
    for cx,cy,t0 in((h,-h,pi),(h,h,3*pi/2),(-h,h,2*pi),(-h,-h,pi/2)): D+=[(X+cx+c*math.cos(t0-a),Y+cy+c*math.sin(t0-a)) for a in np.linspace(0,pi/2,9)]
    z1=z0+4.9
    for f in edges(D):
        if f.L>5:
            r0=3.5; op=(f.L/2,z0+.85,2*r0,r0+.0,"round"); lun=Polygon([(f.L/2-r0,z0+.8),(f.L/2+r0,z0+.8)]+[(f.L/2+r0*math.cos(a),z0+.8+r0*math.sin(a)*.96) for a in np.linspace(0,pi,21)])
            hole=lun; p=sbox(0,z0-.1,f.L,z1).difference(hole); rel(q,f,p,-.55,0,ST); v,t=earcut(hole); q.add([f(a,z,-.5) for a,z in v],t,"window"); q.smooth=False
            for a in np.linspace(0,pi,7)[1:-1]: rel(q,f,LineString([(f.L/2+1.1*math.cos(a),z0+.8+1.05*math.sin(a)),(f.L/2+r0*math.cos(a),z0+.8+r0*.96*math.sin(a))]).buffer(.05,cap_style=2),-.5,-.4,"dark_frame")
            band=lambda a0,a1:Polygon([(f.L/2+a1*math.cos(a),z0+.8+a1*.96*math.sin(a)) for a in np.linspace(0,pi,21)]+[(f.L/2+a0*math.cos(a),z0+.8+a0*.96*math.sin(a)) for a in np.linspace(pi,0,21)]); rel(q,f,band(1.02,1.14),-.5,-.38,"dark_frame"); rel(q,f,band(r0,r0+.42),0,.2,ST); rbox(q,f,f.L/2-r0-.55,f.L/2+r0+.55,z0+.52,z0+.8,-.5,.3,ST); rel(q,f,Polygon([(f.L/2-.25,z0+4.1),(f.L/2+.25,z0+4.1),(f.L/2+.4,z0+4.95),(f.L/2-.4,z0+4.95)]),0,.36,ST)
            for s in(0,1): rbox(q,f,0 if s==0 else f.L-.62,.62 if s==0 else f.L,z0,z1,0,.14,ST)
        else: wall(q,f,z0-.1,z1,[])
    sweep(q,D,[(0,z1),(.08,z1),(.12,z1+.2),(.2,z1+.28),(.62,z1+.36),(.66,z1+.62),(.8,z1+.74),(.8,z1+.82),(-.8,z1+.95)],ST); q.flat(Polygon(D).buffer(-.7),z1+.93,"lead"); z2=z1+.93
    for i,(sx,sy) in enumerate(((1,-1),(1,1),(-1,1),(-1,-1))):
        a=math.atan2(sy,sx); u,v=X+sx*8.35,Y+sy*8.35; q.bx(u,v,z0,2.0,1.7,1.7,ST,a+pi/2); q.bx(u,v,z0+1.7,2.2,1.9,.22,ST,a+pi/2); lion(q,u,v,z0+1.92,2.6,a+pi/2) if i%2 else dragon(q,u,v,z0+1.92,2.7,a+pi/2,ST)
    Rd=9.1; lathe(q,X,Y,z2,[(Rd+.75,0),(Rd+.75,.38),(Rd+.4,.42),(Rd+.4,.8),(Rd,.85)],64,"lead",cap=False); hd=30.0-z2-.85; pr=[(Rd*math.cos(a),.85+hd*math.sin(a)) for a in np.linspace(0,1.5,16)]; lathe(q,X,Y,z2,pr,64,"lead",merge=True)
    for i in range(32): a=2*pi*i/32; tube(q,[(X+(e+.01)*math.cos(a),Y+(e+.01)*math.sin(a),z2+w+.02) for e,w in pr[:-1 if i%2 else -4]],.075,"lead",5)
    lathe(q,X,Y,z2+.85+hd-.12,[(1.25,0),(1.25,.16),(.9,.3),(.3,.42)],32,"lead")
    # ---- lecture theatre apse
    A=MU_ARC; F=[Fr(A[i],A[i+1]) for i in range(len(A)-1)]; zt=9.0
    for i,f in enumerate(F):
        a=f.L/2; o_=(a,3.6,min(1.5,f.L*.42),3.6,None); wall(k,f,-5.2,zt,[o_]); mu_glaze(k,f,o_,.3,2,5); surround(k,f,o_,.2,.1,key=False); courses(k,f,-1.5,MF-.3,h=.55,out=.2,gap=.05); rbox(k,f,-.35,.35,MF,zt-.05,0,.2,ST)
    entab(k,A,zt,1.5,.7,closed=False,sp=.7); PA=Polygon(A); cc=PA.centroid; n=len(A); r.flat(PA.buffer(-.2),zt+1.45,"lead"); In=[(40.2+(x-40.2)*.93,18.8+(y-18.8)*.93) for x,y in A]; ap=(40.2,18.8,zt+4.2)
    r.add([(*p,zt+1.5) for p in In]+[ap],[(i,i+1,n) for i in range(n-1)],"lead")
    # ---- roofs: glazed gallery lanterns on leads, 1990s centre galleries
    def lantern(x,y,L,W,a,h=1.5):
        r.bx(x,y,MP-.1,L,W,h,"lead",a); r.hip(x,y,MP-.1+h,L,W,W*.3,"rooflight",a,.12); c_,s_=math.cos(a),math.sin(a); n=max(2,int(L/1.6))
        for i in range(n+1):
            u=-L/2+L*i/n; ur=max(min(u,L/2-W/2),W/2-L/2); hh=W*.3
            for sd in(-1,1): r.beam((x+u*c_-sd*W/2*s_,y+u*s_+sd*W/2*c_,MP+h-.08),(x+ur*c_,y+ur*s_,MP-.07+h+hh),.05,"lead",4)
    for a in((-31.8,18,62,9,pi/2),(27.5,30,46,9,pi/2),(-28.5,-46,20,6.5,0),(23.5,-46,20,6.5,0),(-31.8,-31,20,8,pi/2),(27,-29,20,7,pi/2),(27.5,-4,14,8,pi/2),(-2.4,-8,20,9,0)): lantern(*a)
    for y in(6,15,24,31): r.bx(-2.4,y,MP-.1,28,6.8,1.0,"roof_metal"); r.gable(-2.4,y,MP+.9,28,6.8,1.7,"roof_metal")
    for h in courts:
        for f in edges(list(shapely.geometry.polygon.orient(h,-1.0).exterior.coords)[:-1]):
            if f.L<.3: continue
            wall(k,f,-5.2,MP+.5,[]); rbox(k,f,0,f.L,MP+.35,MP+.55,-.4,.08,ST)
        k.drape(h,.45,"paving_dark")
    # the detached rotunda of 1993 (education/loading building) behind, low and plain
    for p in polys(k.loc(g)):
        if p.area<200: k.prism(p.simplify(.3),float(k.gz(p.centroid.x,p.centroid.y))-1,4.2,ST,"lead")
    [x.finish(col) for x in(k,q,r,st)]

# =====================================================================  the rest of the civic centre (world-axis frames: K at (0,0), heights above G)
def ringof(id8,tol=.6,drop=()):
    """simplified CCW outline of a footprint, without the listed vertices"""
    b=next(b for b in table("building") if b["id"].startswith(id8)); g=geom_xy(b["geometry"]); p=max(polys(g.simplify(tol)),key=lambda q:q.area)
    a=[c[:2] for c in shapely.geometry.polygon.orient(p,1.0).exterior.coords][:-1]; a=[c for c in a if not any(math.hypot(c[0]-x,c[1]-y)<.9 for x,y in drop)]
    return a,base_z(g),[Polygon(r) for r in p.interiors]
def on_front(f,n,cosmin=.9): return float(f.n[0]*n[0]+f.n[1]*n[1])>cosmin
def classic(k,ring,rows,eave,base=0.0,front=None,bay=4.3,ent=1.6,proj=.85,par=1.15,m=ST,pil=False,skip=(),mod=True,roof=("slate",.62,3.2)):
    """a masonry block: rusticated base, storeys of recessed windows [(sill,w,h,arch,hood)], cornice, parapet, hipped roof.
    The front (normal close to `front`) gets full mouldings and balusters, the other sides plainer ones."""
    for i,f in enumerate(edges(ring)):
        rich=front is None or on_front(f,front); n=int(round(f.L/bay)) if f.L>2.6 else 0; w=f.L/max(n,1); ops=[]
        if n and i not in skip:
            for j,(z,ww,h,arch,hd) in enumerate(rows):
                ww=min(ww,w-1.1)
                if ww<.6: continue
                for b in range(n):
                    o=(w*(b+.5),z,ww,h,arch); ops.append(o); glaze(k,f,o,.32,2 if ww<1.7 else 3,4 if h>2.4 else 3,bar=.05)
                    if rich: surround(k,f,o,.22,.12,m,key=arch is not None or j==1)
                    else: rbox(k,f,o[0]-ww/2-.15,o[0]+ww/2+.15,z-.18,z,0,.14,m); rbox(k,f,o[0]-ww/2-.2,o[0]+ww/2+.2,z+h,z+h+.24,0,.06,m)
                    if hd and rich: hood(k,f,o[0],z+h+.34,ww+1.1,m,"tri" if b%2 else "seg" if hd=="alt" else "tri",.36)
        wall(k,f,-1.6,eave,ops,m)
        if base>0: courses(k,f,-1.5 if rich else 0,base-.25,ops,m,h=.5,g=.26)
        else: rbox(k,f,0,f.L,-1.5,.7,0,.14,m)
        if pil and rich and n:
            for b in range(n+1):
                a=min(max(w*b,.42),f.L-.42); rbox(k,f,a-.4,a+.4,base,eave-.5,0,.2,m); rbox(k,f,a-.5,a+.5,eave-.5,eave,0,.3,m); rbox(k,f,a-.48,a+.48,base,base+.4,0,.28,m)
    if base>0: string(k,ring,base-.25,.34,.2,m)
    entab(k,ring,eave,ent,proj,m,mod=mod,sp=.8,arch=ent>1.3); top=eave+ent
    for f in edges(ring):
        if f.L<1.2: continue
        if front is None or on_front(f,front): balus(k,f,top,par,bay=bay,m=m,sp=.42)
        else: rbox(k,f,0,f.L,top,top+par*.72,-.5,-.14,m); rbox(k,f,0,f.L,top+par*.72,top+par*.86,-.58,-.06,m)
    P=Polygon(ring); k.flat(P.buffer(-.2),top+.02,"lead")
    if roof: sloped(k,P.buffer(-1.5,join_style=2),top+.03,roof[1],1.4,roof[2],roof[0],"lead")
    return top
def stairs(k,f,a0,a1,o0,zt,m="granite",r=.155,t=.36,cheek=1.1):
    """flight of steps running out from o0 down to the real ground, between cheek walls"""
    c=f((a0+a1)/2,0,o0+3); zg=float(k.gz(c[0],c[1])); n=max(2,int(round((zt-zg)/r))); r=(zt-zg)/n
    for i in range(n): z=zt-r*(i+1)+.0; rbox(k,f,a0,a1,-1.8,z+.002,o0+t*i,o0+t*(i+1),m)
    if cheek:
        for s in(a0-cheek,a1): rbox(k,f,s,s+cheek,-1.8,zt+.05,o0-.1,o0+t*n+.3,ST); rbox(k,f,s-.1,s+cheek+.1,zt+.05,zt+.3,o0-.1,o0+t*n+.42,ST)
    return o0+t*n
def portico(k,f,c,w,xs,z0,h,d,order,dep,ent=1.6,ped=0.0,square=False,flute=False,base_o=.9):
    """free-standing order dep metres in front of wall f, centred at c: podium, columns, entablature, optional pediment"""
    a0,a1=c-w/2,c+w/2; rbox(k,f,a0,a1,-1.8,z0,0,dep+base_o,ST); T=None if square else t_column(h,d,order,ST,22,flute)
    for x in xs:
        q=f(c+x,0,dep)
        if square: k.bx(q[0],q[1],z0,d*1.12,d*1.12,.35,ST,f.r); k.bx(q[0],q[1],z0+.35,d,d,h-.75,ST,f.r); k.bx(q[0],q[1],z0+h-.4,d*1.15,d*1.15,.4,ST,f.r)
        else: k.stamp(T,q[0],q[1],z0,f.r)
    R=[f(a0,0,-.05)[:2],f(a0,0,dep+d*.55)[:2],f(a1,0,dep+d*.55)[:2],f(a1,0,-.05)[:2]]; z=z0+h; entab(k,R,z,ent,.8,closed=False,sp=.7); rbox(k,f,a0+.05,a1-.05,z,z+ent-.05,0,dep+d*.5,ST)
    k.flat(Polygon(R).buffer(-.1),z+ent,"lead")
    if ped:
        o=dep+d*.55; T_=Polygon([(a0-.75,z+ent),(a1+.75,z+ent),(c,z+ent+ped)]); I=T_.buffer(-.42,join_style=2); rel(k,f,T_.difference(I),-.4,o+.7,ST); rel(k,f,I,-.4,o+.1,ST)
        k.add([f(a0-.8,z+ent,o+.75),f(c,z+ent+ped+.06,o+.75),f(c,z+ent+ped+.06,-3),f(a0-.8,z+ent,-3)],[(0,1,2,3)],"lead"); k.add([f(a1+.8,z+ent,o+.75),f(c,z+ent+ped+.06,o+.75),f(c,z+ent+ped+.06,-3),f(a1+.8,z+ent,-3)],[(3,2,1,0)],"lead")
    return z+ent
def cupola(k,x,y,z,s,h,yaw,m=ST,cap="lead",louvre=True):
    """square belfry stage with corner columns and arched openings, round drum, ribbed dome, finial; about h tall"""
    c,si=math.cos(yaw),math.sin(yaw); R=lambda q:[(x+a*c-b*si,y+a*si+b*c) for a,b in((-q,-q),(q,-q),(q,q),(-q,q))]; r=s/2; h1=h*.40; T=t_column(round(h1*.8,2),round(s*.11,2),"ionic",m,12)
    k.prism(Polygon(R(r+.25)),z-1.2,z+h1*.12,m)
    for f in edges(R(r*.80)):
        o=(f.L/2,z+h1*.2,f.L*.44,h1*.66,"round"); wall(k,f,z,z+h1,[o],m); glaze(k,f,o,.3,1,9,"wood_dark","wood_dark",m,.12); surround(k,f,o,.16,.1,m)
    for px,py in R(r*.92): k.stamp(T,px,py,z+h1*.12,yaw)
    entab(k,R(r),z+h1*.92,h1*.2,.5,m,sp=.45,arch=False); k.flat(Polygon(R(r)),z+h1*1.1,cap)
    for px,py in R(r*.86): urn_(k,px,py,z+h1*1.12,h1*.34,m)
    z2=z+h1*1.12; rd=r*.74; lathe(k,x,y,z2,[(rd*1.1,0),(rd*1.1,h*.03),(rd,h*.04),(rd,h*.15),(rd*1.14,h*.16),(rd*1.14,h*.185)],24,m)
    for i in range(8): a=yaw+pi/8+i*pi/4; k.bx(x+rd*math.cos(a),y+rd*math.sin(a),z2+h*.05,rd*.34,.14,h*.09,"window",a+pi/2)
    z3=z2+h*.185; D=[(rd*1.05*math.cos(a),h*.21*math.sin(a)) for a in np.linspace(0,1.36,10)]; lathe(k,x,y,z3,D,24,cap,merge=True)
    for i in range(12): a=2*pi*i/12; tube(k,[(x+(e+.02)*math.cos(a),y+(e+.02)*math.sin(a),z3+q) for e,q in D],.045,cap,4)
    e=D[-1][0]; z4=z3+D[-1][1]; lathe(k,x,y,z4-.05,[(e*1.15,0),(e*1.15,h*.02),(e*.8,h*.025),(e*.8,h*.09),(e*1.1,h*.1),(e*.7,h*.125),(.05,h*.17),(.03,h*.25)],14,cap)
def crown_court(col):
    """Law Courts, 1901-04: two storeys, columned centre between two cupola towers (EST: heights)"""
    arms=((-119.9,854.9),(-121.3,856.8),(-124.3,852.1),(-125.8,854.0),(-138.5,870.1),(-133.6,873.4),(-134.8,874.9),(-139.4,871.6)); R,G,_=ringof("50005139",.6,arms); n=(.785,.62); k=K("lawcourts",(0,0),0,G); r=K("lawcourts_roof",(0,0),0,G)
    top=classic(k,R,[(1.0,1.5,2.5,None,None),(5.9,1.9,4.2,"round",None)],12.6,4.9,n,4.6,1.8,1.0,1.3,pil=True)
    f=Fr((-119.8,846.3),(-143.5,876.9)); c=f.L/2; zt=portico(k,f,c,21.5,[s*x for x in(2.6,4.4,8.0,9.8) for s in(-1,1)],4.9,7.7,1.05,"ionic",2.4,1.8); stairs(k,f,c-8.6,c+8.6,3.3,4.9)
    rbox(k,f,c-8.5,c+8.5,zt,zt+2.2,.4,2.7,ST); rbox(k,f,c-8.9,c+8.9,zt+2.2,zt+2.55,.1,3.0,ST)
    for i in(-1,0,1): o=(c+i*5.6,4.95,2.3,5.2,"round"); glaze(k,f,o,.05,2,3,"door_bronze" if i==0 else "window","bronze"); surround(k,f,o,.4,.3)
    q=f(c,0,1.6); group(k,q[0],q[1],zt+2.55,1.5,f.r,centre="robed",seed=5)
    for s in(-1,1): q=f(c+s*(f.L/2-3.6),0,-3.6); cupola(k,q[0],q[1],top+.4,6.4,17.5,f.r); q=f(c+s*12.0,0,4.4); k.bx(q[0],q[1],-1.5,2.6,2.6,4.2,ST,f.r); group(k,q[0],q[1],2.7,.95,f.r,seed=9+s)
    for x in range(3): q=f(c+(x-1)*18,0,-22); r.bx(q[0],q[1],top,13,8,3.4,ST,f.r); r.hip(q[0],q[1],top+3.4,13,8,2.6,"rooflight",f.r,.3)
    k.finish(col); r.finish(col)
def glamorgan(col):
    """Glamorgan County Hall, 1912: giant Corinthian colonnade, sculpture groups of Mining and Navigation"""
    R,G,holes=ringof("db112f9a",.9); n=(.79,.61); k=K("glamorgan_building",(0,0),0,G)
    top=classic(k,R,[(.9,1.4,2.1,None,None),(4.7,1.6,3.3,None,"tri"),(9.0,1.4,1.7,None,None)],12.2,4.1,n,4.3,1.8,1.05,1.3)
    f=Fr((-222.3,980.7),(-246.7,1016.3)); c=f.L/2; portico(k,f,c,27.5,[-12.6,-9.0,-5.4,-1.8,1.8,5.4,9.0,12.6],4.1,8.1,1.05,"corinthian",1.5,1.8,flute=True); o=stairs(k,f,c-4.6,c+4.6,2.4,4.1)
    rbox(k,f,c-13.4,c+13.4,14.0,16.6,-1.2,1.3,ST); rbox(k,f,c-13.8,c+13.8,16.6,17.0,-1.4,1.7,ST)
    a=(c,4.15,2.5,4.6,"round"); glaze(k,f,a,.05,2,3,"door_bronze","bronze"); surround(k,f,a,.45,.35)
    for i,s in enumerate((-1,1)): q=f(c+s*9.4,0,5.6); k.bx(q[0],q[1],-1.6,5.4,3.6,3.7,ST,f.r); k.bx(q[0],q[1],2.1,5.8,4.0,.35,ST,f.r); group(k,q[0],q[1],2.45,1.75,f.r,centre=("raise","seated")[i],seed=21+i)
    k.finish(col)
def main_building(col):
    """University Main Building, W.D. Caroe 1905-09 and later wings: three storeys round an open court (EST: heights, detail)"""
    R,G,_=ringof("836abcb9",1.3); n=(-.8,-.6); k=K("university_main",(0,0),0,G); r=K("university_main_roof",(0,0),0,G)
    top=classic(k,R,[(1.1,1.7,2.4,None,None),(5.2,1.9,3.2,None,"alt"),(9.7,1.6,2.0,None,None)],13.0,4.4,n,4.7,1.5,.9,1.15,mod=False,roof=("slate",.85,4.6))
    f=Fr((-154.6,1224.5),(-61.8,1099.7)); c=f.L/2; zt=portico(k,f,c,17.0,[-7.4,-5.7,-2.6,2.6,5.7,7.4],4.4,8.6,.95,"ionic",1.5,1.5,ped=3.4); stairs(k,f,c-3.4,c+3.4,2.4,1.2); rbox(k,f,c-3.4,c+3.4,1.15,1.2,0,2.4,"granite")
    o=(c,1.2,3.0,3.0,"round"); rel(k,f,Polygon(opoly(*o)),2.38,2.44,"door_bronze"); surround(k,f,o,.45,.2,base=2.4,sill=False)
    for s in(-1,1): q=f(c+s*15.5,0,-6.0); cupola(r,q[0],q[1],top+3.2,4.2,12.5,f.r,cap="copper_green"); q=f(c+s*(f.L/2-9),0,-6.0); cupola(r,q[0],q[1],top+3.4,3.0,8.5,f.r,cap="copper_green")
    for a in np.arange(9,f.L-6,9.4):       # stacks and dormers along the front range
        if abs(a-c)<19: continue
        q=f(a,0,-3.4); r.bx(q[0],q[1],top+.2,1.9,2.2,2.3,ST,f.r); r.gable(q[0],q[1],top+2.5,2.4,1.9,1.1,"slate",f.r+pi/2,ST,.15); w=Fr(f(a-.95,0,-2.28)[:2],f(a+.95,0,-2.28)[:2]); rel(r,w,sbox(.35,top+.8,1.55,top+2.3),-.02,.02,"window")
        q=f(a+4.7,0,-8.6); r.bx(q[0],q[1],top+2,2.6,1.1,5.6,ST,f.r); r.bx(q[0],q[1],top+7.6,2.9,1.4,.3,ST,f.r); [r.frustum(q[0]+t*f.d[0],q[1]+t*f.d[1],top+7.9,top+8.8,.17,.13,"terracotta",8) for t in(-.8,0,.8)]
    k.finish(col); r.finish(col)
def bute_building(col):
    """Bute Building (Technical College), 1916: Doric centre with a dragon on the attic"""
    R,G,_=ringof("0bdd96af",1.0); n=(.79,.61); k=K("bute_building",(0,0),0,G)
    top=classic(k,R,[(.9,1.6,2.1,None,None),(4.6,1.7,3.0,None,None),(8.8,1.5,1.9,None,None)],12.0,4.0,n,4.4,1.6,.9,1.1,mod=False,roof=("slate",.5,2.4))
    f=Fr((-286.4,1068.0),(-301.4,1088.1)); c=f.L/2; portico(k,f,c,20.5,[-9.2,-5.6,-1.95,1.95,5.6,9.2],4.0,8.0,1.15,"doric",1.8,1.6); stairs(k,f,c-5.0,c+5.0,2.8,4.0); rbox(k,f,c-8,c+8,13.6,15.4,-.6,2.0,ST); rbox(k,f,c-8.3,c+8.3,15.4,15.75,-.8,2.3,ST)
    q=f(c,0,.7); dragon(k,q[0],q[1],15.75,3.6,f.r,ST); o=(c,4.05,2.4,4.4,None); glaze(k,f,o,.05,2,3,"door_bronze","bronze"); surround(k,f,o,.4,.3); k.finish(col)
def temple_peace(col):
    """Temple of Peace and Health, Percy Thomas 1938: stripped classical, tall square piers, red-tiled roofs"""
    R,G,_=ringof("70d3ced2",.8); n=(.79,.61); k=K("temple_of_peace",(0,0),0,G)
    top=classic(k,R,[(1.3,1.3,2.1,None,None),(4.9,1.3,2.5,None,None)],8.6,0,n,4.0,.8,.5,.7,mod=False,roof=("tile_red",.42,2.6))
    f=Fr((-350.9,1148.9),(-363.3,1165.3)); c=f.L/2; q=f(c,0,-7); H=11.4; k.bx(q[0],q[1],0,17.4,15,H+.9,ST,f.r); k.bx(q[0],q[1],H+.9,18.2,15.8,.4,ST,f.r); k.hip(q[0],q[1],H+1.3,17.4,15,2.4,"tile_red",f.r)
    portico(k,f,c,17.4,[-7.4,-2.6,2.6,7.4],1.6,H-1.9,1.5,"doric",2.6,1.2,square=True); stairs(k,f,c-7.6,c+7.6,4.3,1.6,cheek=0)
    for i in(-1,0,1): o=(c+i*5.0,1.65,2.0,6.0,None); w=Fr(f(0,0,.52)[:2],f(f.L,0,.52)[:2]); rel(k,w,Polygon(opoly(*o)),0,.05,"door_bronze" if i==0 else "window"); surround(k,w,o,.3,.16,key=False,sill=False)
    k.finish(col)
def registry(col):
    R,G,_=ringof("aa2c7a29",.7); k=K("university_registry",(0,0),0,G); top=classic(k,R,[(1.0,1.4,2.3,None,None),(5.2,1.5,2.9,None,"alt")],9.4,4.3,None,3.9,1.4,.8,1.1); c=Polygon(R).centroid; cupola(k,c.x,c.y,top+2.2,2.6,7.5,math.radians(37)); k.finish(col)
def memorial(col):
    """Welsh National War Memorial, Ninian Comper 1928: circular colonnade with three porticoes round a court, bronze servicemen, winged Victory"""
    x,y=-169.0,1066.0; G=ground_z(x,y); k=K("war_memorial",(0,0),0,G); fl=1.65; H=7.0; T=t_column(H,.70,"corinthian",ST,16); a0=math.radians(37+90); mat("verdigris",(52,68,62),.55,.55,kind="plain")
    ring=lambda r0,r1:Polygon(circ(x,y,r1,72)).difference(Polygon(circ(x,y,r0,72))); por=[a0+i*2*pi/3 for i in range(3)]; c=np.array((x,y)); D=lambda p:np.array((math.cos(p),math.sin(p)))
    bx=lambda p,u0,u1,v0,v1:Polygon([tuple(c+D(p)*u+np.array((-D(p)[1],D(p)[0]))*v) for u,v in((u0,v0),(u1,v0),(u1,v1),(u0,v1))])
    # high podium wall carrying the columns, open only at the three gates; the court inside lies lower (from photographs)
    wall_=ring(7.8,12.1); wall_=shapely.union_all([wall_]+[bx(p,10,14.6,-3.0,3.0) for p in por]).difference(shapely.union_all([bx(p,6,16,-1.05,1.05) for p in por]))
    for g in polys(wall_): k.prism(g,-1,fl-.28,ST); k.prism(g.buffer(.12,join_style=2),fl-.28,fl,ST,top="paving",bottom=True); k.prism(g.buffer(.18,join_style=2),-1,.35,ST)
    k.flat(Polygon(circ(x,y,7.9,72)),.12,"paving"); [k.flat(bx(p,7,14.8,-1.05,1.05),.13,"paving") for p in por]
    for r_,n in((11.0,30),(8.7,24)):
        for i in range(n):
            a=a0+2*pi*(i+.5)/n
            if min(abs(math.remainder(a-p,2*pi)) for p in por)<.19 : continue
            k.stamp(T,x+r_*math.cos(a),y+r_*math.sin(a),fl,a)
    z=fl+H; A=ring(8.15,11.45); k.prism(A,z,z+1.0,ST,bottom=True); entab(k,circ(x,y,11.45,72),z,1.35,.55,sp=.5); k.flat(ring(7.9,11.6),z+1.34,"lead"); inn=circ(x,y,8.15,72)[::-1]; entab(k,inn,z,1.35,.4,mod=False)
    for p in por:                                   # three projecting gateways
        d=D(p); t=np.array((-d[1],d[0])); W=2.55; q=[c+d*u+t*v for u,v in((10.8,-W),(14.2,-W),(14.2,W),(10.8,W))]; k.prism(Polygon(q),z,z+1.05,ST,bottom=True); entab(k,[tuple(e) for e in q],z,1.35,.55,closed=False,sp=.5); k.flat(Polygon(q),z+1.36,"lead"); k.prism(Polygon([c+d*u+t*v for u,v in((10.9,-W+.1),(14.1,-W+.1),(14.1,W-.1),(10.9,W-.1))]),z+1.35,z+1.75,ST,top="lead")
        for u,v in((13.65,-1.95),(13.65,1.95),(11.0,-1.95),(11.0,1.95),(8.7,-1.75),(8.7,1.75)): e=c+d*u+t*v; k.stamp(T,e[0],e[1],fl,p)
        f=Fr(c+d*14.3-t*1.05,c+d*14.3+t*1.05); [k.beam(f(v,.15,0),f(v,1.75,0),.02,"black_metal",4) for v in np.arange(.08,2.1,.13)]; [k.beam(f(0,h,0),f(2.1,h,0),.03,"black_metal",4) for h in(.3,1.6)]
    # sunk pool, tall pedestal with three wreath bearers, and winged Victory with raised sword
    b="verdigris"; k.prism(Polygon(circ(x,y,4.3,48)).difference(Polygon(circ(x,y,3.7,48))),-.2,.75,ST); k.flat(Polygon(circ(x,y,3.7,48)),.5,"water_river"); lathe(k,x,y,0,[(2.0,0),(1.9,.5),(1.35,1.2),(1.2,2.2),(1.5,2.4),(1.5,2.75),(1.3,2.8)],12,ST,smooth=False); lathe(k,x,y,2.8,[(1.15,0),(1.02,.2),(.98,3.6),(1.3,3.75),(1.42,4.05),(1.1,4.15),(.95,4.55),(.45,4.9),(.4,5.1)],12,ST,smooth=False); lathe(k,x,y,6.95,[(.95,0),(.8,.4),(.42,.68),(.4,.8)],18,b,merge=True)
    for p in por: e=c+D(p+pi/3)*1.28; fig(k,*e,2.8,2.35,p+pi/3-pi/2+pi,"raise",b); f=Fr(c+D(p+pi/3)*1.5+np.array((math.sin(p+pi/3),-math.cos(p+pi/3)))*.5,c+D(p+pi/3)*1.5-np.array((math.sin(p+pi/3),-math.cos(p+pi/3)))*.5); tube(k,[f(.5+.34*math.cos(q),5.55+.34*math.sin(q),0) for q in np.linspace(0,2*pi,17)],.075,b,6); ell(k,(*(c+D(p)*1.15),7.05),(.55,.2,.2),b,10,6,p)
    zf=7.75; fig(k,x,y,zf,2.7,a0+pi/2,"raise",b); s_=np.array((-D(a0)[1],D(a0)[0])); k.beam((*(c+s_*.45),zf+2.2),(*(c+s_*.75),zf+4.1),.035,b,5); k.beam((*(c+s_*.42),zf+2.75),(*(c+s_*.68),zf+2.7),.03,b,5)
    for s in(-1,1): e=c-D(a0)*.15; w=[(*(e+s_*s*o-D(a0)*q),zf+h) for o,q,h in((.12,.0,1.95),(.75,.25,2.75),(1.35,.4,2.95),(1.15,.35,2.35),(.75,.25,1.75),(.35,.1,1.35))]; k.add(w,[tuple(range(6)),tuple(range(6))[::-1]],b); [k.beam(w[0],w[i],.05,b,5) for i in(1,3,4)]
    k.finish(col)
def gardens(col):
    """statues on pedestals, City Hall pool and jets, lamp standards"""
    k=K("civic_statues",(0,0),0,0); up=pi/2
    for sx,sy,face in((83,925,-.93),(69,877,-.93),(116,831,2.2),(-172,1115,-.93)):
        z=float(ground_z(sx,sy)); yaw=face+up; k.bx(sx,sy,z-.6,3.4,3.4,.9,"granite",yaw); k.bx(sx,sy,z+.3,2.6,2.6,.3,"granite",yaw); k.bx(sx,sy,z+.6,1.6,1.6,2.5,"granite",yaw,.94,.94); k.bx(sx,sy,z+3.1,1.85,1.85,.25,"granite",yaw); fig(k,sx,sy,z+3.35,2.7,yaw,"robed","bronze")
    x,y=-123,1050; z=float(ground_z(x,y)); k.bx(x,y,z-.5,5.2,1.6,.9,"granite",math.radians(127)); k.bx(x,y,z+.4,4.2,.7,2.0,"granite",math.radians(127))     # Falklands memorial
    # the pool and jets on City Hall Lawn, both from the map
    W=[geom_xy(r["geometry"]) for r in table("water")]; W=[g for g in W if g.geom_type=="Polygon" and 100<g.area<400 and g.distance(Point(-.6,842.5))<5]; r=np.random.RandomState(3)
    for g in W:
        z=max(float(ground_z(*c)) for c in g.exterior.coords); k.prism(g.buffer(.55,join_style=2).difference(g),z-1,z+.6,ST); k.flat(g,z+.42,"water_river"); k.prism(g.buffer(2.4,join_style=2).difference(g.buffer(.5,join_style=2)),z-.8,z+.2,"paving")
        J=[geom_xy(q["geometry"]) for q in table("infrastructure") if q["class"]=="fountain"]
        for q in [np.array((q.x,q.y)) for q in J if q.geom_type=="Point" and g.buffer(1).contains(q)]:
            lathe(k,q[0],q[1],z+.3,[(.3,0),(.3,.2),(.1,.25),(.07,.5)],10,"bronze")
            for j in range(14): a=r.uniform(0,2*pi); o=r.uniform(.04,.3); h=r.uniform(1.8,3.4); e=q+np.array((math.cos(a),math.sin(a)))*o; tube(k,[(q[0],q[1],z+.75),((q[0]+e[0])/2,(q[1]+e[1])/2,z+.6+h),(e[0]+(e[0]-q[0])*1.1,e[1]+(e[1]-q[1])*1.1,z+.45)],[.03,.025,.012],"spray",4)
    k.finish(col)

def _mats():
    mat("dial_ivory",(206,192,150),.45,0,kind="plain"); mat("dark_frame",(62,58,50),.5,.3,kind="plain"); mat("door_bronze",(74,58,40),.45,.6,kind="plain"); mat("granite",(168,165,160),.7,0,kind="slabs"); mat("lamp_glass",(214,210,196),.3,0,kind="plain"); mat("spray",(226,232,236),.3,0,kind="plain"); mat("rooflight",(120,130,132),.25,.1,kind="glass")

# =====================================================================
PARTS={"cityhall":city_hall,"museum":museum,"court":crown_court,"glamorgan":glamorgan,"main":main_building,"bute":bute_building,"temple":temple_peace,"registry":registry,"memorial":memorial,"gardens":gardens}
def build(col):
    _mats(); only=os.environ.get("CATHAYS_ONLY")
    for n,fn in PARTS.items():
        if not only or n in only.split(","): fn(col)
    fitted(col)
def fitted(col):
    """heights from the laser survey: the list pairs what was modelled from photographs with what was measured"""
    import fit
    g=dict(g=12.8); u=dict(g=14.8)
    fit.refit(col,[dict(only=("city_hall_walls","city_hall_roofs"),pts=[(0,0),(8,6.9),(16.5,13.1),(17.7,14.3),(20.5,17.4),(26.2,22.6),(31,25.6)],**g),dict(only=("city_hall_dome",),pts=[(17,14.3),(20.2,17.0),(31.5,27.6),(37.1,32.0)],**g),
        dict(only=("city_hall_clock_tower",),pts=[(0,0),(17.7,14.3),(31,29.6),(59.3,58.3)],**g),dict(only=("museum_walls","museum_roofs"),pts=[(-9,-9),(0,0),(3.1,3.1),(15.3,14.7),(17.8,17.3)],g=12.9),dict(only=("museum_dome",),pts=[(12,11.6),(15.3,14.8),(30.3,31.0)],g=12.9),
        dict(only=("lawcourts_roof",),pts=[(14,14.5),(18,17.4),(23.9,20.5)],g=12.7),dict(only=("lawcourts",),pts=[(0,0),(14,12.9),(18.4,15.2),(33.8,29.4)],g=12.7),
        dict(only=("university_main",),pts=[(0,0),(14,11.6),(19,14.0),(31,26.2)],**u),dict(only=("temple_of_peace",),pts=[(0,0),(10.4,13.0),(14.7,15.7)],id="70d3ce",all=1),dict(only=("university_registry",),pts=[(0,0),(12.3,8.7),(13.9,10.6),(21,18.1)],id="aa2c7a",all=1)])
    if any(o.name.startswith("museum_roofs") for o in col.all_objects): fit.upper(col,fit.foot("61c79c").buffer(-1.1,join_style=2).difference(Point(50.5,967).buffer(17)),16.4,ST,start=14.0,name="museum_attics",least=80)
    if any(o.name.startswith("lawcourts") for o in col.all_objects): fit.restep(col,"500051",12.9,ST,"lead",only=("lawcourts",),edge=9.5,keep=Polygon([(-109,868),(-135,900),(-146,891),(-120,859)]).buffer(1))
    if any(o.name.startswith("university_main") for o in col.all_objects): fit.upper(col,"836abc",15.6,ST,"slate",start=9.0,least=60)
