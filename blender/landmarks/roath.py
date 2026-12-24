"""Roath Park: the lake's dam and promenade, the Scott Memorial lighthouse, the spillway cascade, the café, the boathouses and boats, the botanic
garden with its conservatory and rose garden, the brook's bridges, and the birds. Outlines are Overture/OSM (even the planters, weirs and benches);
appearance follows photographs and the Cadw text for the lighthouse. Heights not in the map data are estimated from photographs."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cathays import *
import bay as BY, streets as T
from station import words
from shapely.geometry import box as sbox
from shapely.ops import substring
from scipy.interpolate import LinearNDInterpolator
class K(K):
    def prism(s,p,*a,**q): return super().prism(p if hasattr(p,"exterior") else Polygon(p),*a,**q)
import survey
LAKE=20.1; PZ=21.78; CZ=21.05; DZ=20.45                               # surveyed: lake level; promenade; cafe floor; quay by the boathouses
def pz(x): return np.interp(x,[112,118,125,131,137,250,262,284],[23.3,22.95,22.5,22.1,PZ,PZ,21.88,21.93])      # the promenade climbs to its gates
def PZF(d=0.): return lambda x,y:pz(np.asarray(x,float))+d
IDS="ecec2 00b28 171ef e81b4 4666f 8a616 cff54 14a22 15c26 e592f 48de9 0328f 31312 a9a3c 1032b".split()
BOX=sbox(-60,2450,620,4350)
@functools.lru_cache(None)
def RAW(i,t="building"):
    c=[p for r in table(t) if r["id"].startswith(i) for p in polys(geom_xy(r["geometry"])) if p.intersects(BOX)]; return max(c,key=lambda p:p.area)
def ring(i,tol=.3,t="building"): return [c[:2] for c in shapely.geometry.polygon.orient(RAW(i,t).simplify(tol),1.0).exterior.coords][:-1]
@functools.lru_cache(None)
def rows(t): return [(r,g) for r in table(t) for g in [geom_xy(r["geometry"])] if g.intersects(BOX)]
def find(t,c,box=None): return [g for r,g in rows(t) if r["class"]==c and (box is None or g.intersects(sbox(*box)))]

# ---------------------------------------------------------------- the dam's own ground
FENCE_S=[(112.6,3279.4),(136,3280),(173,3282),(258,3285),(262,3282.6),(265,3285.2),(268,3283.4),(284.4,3283.6)]
FENCE_N=[(143.6,3289.5),(148.4,3289.6),(218.4,3291.7),(257.7,3292.9),(262,3293.1),(266.2,3294.2),(271.7,3297.1),(276.0,3300.0)]
TOE=[(143.2,3290.9),(148.3,3291.2),(189.4,3292.6),(233,3294.1),(244.6,3295.6),(255.4,3297.7),(260.6,3297.9),(264.3,3298.6),(267.9,3300.2),(270.7,3301.7),(273.9,3302.4)]
FORE=[(136.3,3289.3),(136.0,3304.4),(139.6,3304.6),(141.5,3304.2),(142.4,3303.2),(142.8,3301.8),(143.2,3290.6),(143.2,3289.4)]     # the weir's forebay
@functools.lru_cache(None)
def casc(): return RAW("356df","water")
@functools.lru_cache(None)
def cmain():
    """the stepped channel alone, without the little side drain that joins it at the foot of the dam (the ground layer draws that)"""
    m=casc().difference(Polygon([(162,3266),(168,3266),(177.6,3233.6),(175.9,3233.0),(166,3254)])); return max(polys(m.buffer(.01)),key=lambda p:p.area)
@functools.lru_cache(None)
def hole():
    """the ground and water this file supplies itself: promenade, grass bank, forebay and cascade"""
    lake=RAW("4bf8e","water"); top=Polygon([(112.6,3291),(127,3291.4),(127,3289.2),(136.2,3289),*TOE,(276.6,3301),(284.4,3290.2),(284.4,3276),(268,3268),(258,3265),(166.8,3264),(150,3264.4),(112.6,3264)])
    top=shapely.union_all([top,RAW('d6e2f','land'),RAW('4bf8e','water').intersection(sbox(143,3289,277,3300)).difference(Polygon(TOE+[(277,3310),(143,3310)]))]); c=cmain(); low=c.intersection(sbox(100,3213,300,3300)).buffer(.9,join_style="mitre")
    g=shapely.union_all([top,Polygon(FORE),low]); g=max(polys(g.buffer(.2).buffer(-.2)),key=lambda p:p.area); return Polygon(g.exterior)
def _sv(x,y):
    """surveyed ground averaged over a 3 m patch"""
    x=np.asarray(x,float); y=np.asarray(y,float); v=np.stack([survey.dtm(x+a,y+b) for a in(-1,0,1) for b in(-1,0,1)]); return np.nanmean(v,0)
@functools.lru_cache(None)
def _tin():
    """the dam: level promenade between its two railings, the real bank below it"""
    h=hole(); a=shapely.get_coordinates(shapely.segmentize(h.exterior,1.0)); lk=RAW("4bf8e","water").exterior; pro=Polygon(FENCE_S+FENCE_N[::-1]).buffer(1.0)
    n=((shapely.distance(lk,shapely.points(a))<.6)|(a[:,1]>3286))&(a[:,0]>136); z=np.where(n,pz(a[:,0])-.03,ground_z(a[:,0],a[:,1])); P=[np.column_stack([a,z])]
    s_=shapely.get_coordinates(shapely.segmentize(LineString(FENCE_S),1.5)); P.append(np.column_stack([s_,pz(s_[:,0])-.03])); e=shapely.get_coordinates(shapely.segmentize(LineString(off(FENCE_S,.9,False)),1.5)); P.append(np.column_stack([e,pz(e[:,0])-.12]))
    b=h.bounds; X,Y=[v.ravel() for v in np.meshgrid(np.arange(b[0]+1,b[2],2.),np.arange(b[1]+1,b[3],2.))]; k=shapely.contains_xy(h.buffer(-1.2),X,Y)&~shapely.contains_xy(pro.buffer(.8),X,Y)&~shapely.contains_xy(cmain().buffer(1.6),X,Y)&(Y<3282.5); P.append(np.column_stack([X[k],Y[k],np.minimum(_sv(X[k],Y[k]),pz(X[k])+.2)]))
    P=np.vstack(P); P=P[np.isfinite(P[:,2])]; _,i=np.unique(np.round(P[:,:2],2),axis=0,return_index=True); return LinearNDInterpolator(P[i,:2],P[i,2])
def gz(x,y):
    """ground height anywhere in the park, with the dam's bank inside hole()"""
    x=np.asarray(x,float); y=np.asarray(y,float); g=np.asarray(ground_z(x,y),float).copy(); m=shapely.contains_xy(hole(),x,y)
    if np.any(m): t=_tin()(x,y); g=np.where(m&~np.isnan(t),t,g)
    return float(g) if g.ndim==0 else g
def mats():
    T.mats()
    for n,c,r,kd in(("rp_white",(236,234,226),.72,"plain"),("rp_blue",(14,120,196),.45,"plain"),("rp_iron",(22,24,27),.5,"plain"),("rp_gold",(206,164,72),.35,"plain"),("rp_bronze",(120,112,96),.6,"plain"),("rp_rubble",(112,104,92),.92,"rubble"),("rp_cope",(150,142,128),.88,"slabs"),
        ("rp_brick",(146,74,52),.85,"brick"),("rp_tile",(128,100,78),.88,"slate"),("rp_red",(112,24,32),.5,"plain"),("rp_green",(26,58,46),.5,"plain"),("rp_tar",(118,114,109),.93,"asphalt"),("rp_pave",(172,146,128),.88,"brick"),("rp_foam",(226,232,234),.6,"plain"),("rp_deck",(122,104,84),.85,"boards"),("rp_mesh",(70,74,76),.6,"plain"),
        ("rp_boat1",(126,56,30),.35,"plain"),("rp_boat2",(170,98,40),.35,"plain"),("rp_boat3",(196,34,30),.35,"plain"),("rp_pale",(214,206,190),.7,"plain"),("rp_oar",(216,180,122),.6,"plain"),("rp_ped1",(206,40,30),.35,"plain"),("rp_ped2",(30,142,96),.35,"plain"),("rp_ped3",(232,176,40),.35,"plain"),("rp_ped4",(40,150,196),.35,"plain"),
        ("rp_pot",(176,132,98),.85,"plain"),("rp_box",(120,128,48),.9,"leaf"),("rp_f1",(202,44,84),.7,"plain"),("rp_f2",(230,150,168),.7,"plain"),("rp_f3",(238,206,98),.7,"plain"),("rp_f4",(242,236,220),.7,"plain"),("rp_f5",(168,18,30),.7,"plain"),("rp_f6",(238,166,104),.7,"plain"),("rp_rock",(116,104,86),.92,"rubble"),
        ("rp_stone",(190,180,158),.85,"ashlar"),("rp_wood",(98,58,40),.7,"plain"),("rp_wframe",(222,226,224),.5,"plain"),("rp_pur",(78,44,84),.7,"plain"),("rp_stain",(72,60,50),.85,"boards"),("rp_stain2",(52,50,48),.7,"boards"),("rp_bark",(128,112,92),.95,"plain"),("rp_soil",(70,54,42),.95,"ground"),("rp_teal",(58,128,108),.5,"plain"),("rp_duck",(120,100,80),.8,"plain"),("rp_goose",(138,126,110),.85,"plain"),("rp_slime",(74,76,56),.95,"rubble")): mat(n,c,r,.6 if n=="rp_gold" else 0,kind=kd)
    for n,c,r in(("rp_cane",(84,82,48),.6),("rp_leaf1",(86,112,54),.45),("rp_leaf2",(122,88,54),.48),("rp_faded",(168,134,92),.85),("rp_silver",(158,170,146),.7)): mat(n,c,r,0,kind="plain")
    mat("rp_glass",(196,214,214),.12,0.0,kind="glass")

# ================================================================= shared small things
def railing(k,pts,z,h=1.15,gap=2.6,ball="rp_gold",hoops=True,m="rp_iron",bars=.125,skip=()):
    """the park's iron railing: ball-topped posts, two top rails with rings between them, plain bars below. z is a number or a function of x, y"""
    Z=z if callable(z) else (lambda x,y:z); l=LineString(pts)
    for p,q in zip(pts,pts[1:]):
        f=Fr(p,q)
        if f.L<.3: continue
        n=max(1,round(f.L/gap)); s=f.L/n
        for i in range(n+1):
            x,y,_=f(i*s,0); g=float(Z(x,y)); k.bx(x,y,g-.1,.075,.075,h+.2,m,f.r); k.bx(x,y,g+h+.1,.1,.1,.03,m,f.r)
            if ball: ell(k,(x,y,g+h+.185),(.062,.062,.062),ball,8,5)
        for i in range(n):
            a,b=f(i*s,0),f((i+1)*s,0)
            if any(math.hypot((a[0]+b[0])/2-x,(a[1]+b[1])/2-y)<r for x,y,r in skip): continue
            ga,gb=float(Z(a[0],a[1])),float(Z(b[0],b[1])); P=lambda t,u,o=0:(a[0]+(b[0]-a[0])*t+f.n[0]*o,a[1]+(b[1]-a[1])*t+f.n[1]*o,ga+(gb-ga)*t+u)
            for u in([h,h-.17,.12] if hoops else [h,.12]): k.beam(P(0,u),P(1,u),.02,m,4)
            c=int(s/bars); [k.beam(P(j/c,.12),P(j/c,h-(.17 if hoops else 0)),.0085,m,4) for j in range(1,c)]
            if hoops:
                for t in(.2,.5,.8): [k.beam(P(t+.062/s*math.cos(e),h-.085+.062*math.sin(e)),P(t+.062/s*math.cos(e+pi/4),h-.085+.062*math.sin(e+pi/4)),.009,m,3) for e in np.arange(0,2*pi,pi/4)]
def estate(k,pts,Z,h=1.1,gap=2.4,m="rp_iron",rails=4):
    """low park fence: slim posts and level rails"""
    for p,q in zip(pts,pts[1:]):
        f=Fr(p,q); n=max(1,round(f.L/gap)); s=f.L/n; A=[f(i*s,0) for i in range(n+1)]; g=[float(Z(a[0],a[1])) for a in A]
        for a,u in zip(A,g): k.bx(a[0],a[1],u-.1,.05,.05,h+.12,m,f.r)
        for i in range(n): [k.beam((A[i][0],A[i][1],g[i]+u),(A[i+1][0],A[i+1][1],g[i+1]+u),.014,m,4) for u in np.linspace(.22,h,rails)]
def bars(k,pts,Z,h=1.2,gap=2.6,m="rp_iron",step=.14):
    """plain upright-bar fence with pointed tops"""
    for p,q in zip(pts,pts[1:]):
        f=Fr(p,q); n=max(1,round(f.L/gap)); s=f.L/n; A=[f(i*s,0) for i in range(n+1)]; g=[float(Z(a[0],a[1])) for a in A]
        for a,u in zip(A,g): k.bx(a[0],a[1],u-.1,.06,.06,h+.16,m,f.r)
        for i in range(n):
            P=lambda t,u:(A[i][0]+(A[i+1][0]-A[i][0])*t,A[i][1]+(A[i+1][1]-A[i][1])*t,g[i]+(g[i+1]-g[i])*t+u)
            [k.beam(P(0,u),P(1,u),.018,m,4) for u in(.14,h-.12)]; c=int(s/step); [k.beam(P(j/c,.05),P(j/c,h+.03),.009,m,3) for j in range(1,c)]
@functools.lru_cache(None)
def t_bench(m="rp_green",l=1.8,frame="rp_iron"):
    t=K("t")
    for s in(-l/2+.12,0,l/2-.12): t.bx(s,.18,0,.05,.05,.44,frame); t.bx(s,-.2,0,.05,.05,.44,frame); t.beam((s,-.2,.42),(s,-.33,.9),.025,frame,4); t.bx(s,0,.4,.05,.46,.04,frame)
    for s in(-l/2+.12,l/2-.12): t.bx(s,-.03,.62,.05,.5,.04,frame); t.bx(s,.2,.42,.045,.045,.2,frame)
    for i in range(5): t.bx(0,-.16+.092*i,.44,l,.075,.03,m)
    for i in range(4): y=-.225-.028*i; t.bx(0,y,.54+.095*i,l,.028,.075,m)
    return t
def bench(k,x,y,yaw,m="rp_green",l=1.8,frame="rp_iron",z=None): k.stamp(t_bench(m,l,frame),x,y,(gz(x,y) if z is None else z),yaw-pi/2)
BL={}; SH=[]; TREE=[]                                                    # bedding tufts, shrubs and trees gathered while building, instanced at the end
def blooms(k,P,z,cols,n,seed,h=.3,r=.075):
    """bedding plants: overlapping tufts of leaves and flowers, one colour to a tuft"""
    g=np.random.default_rng(seed); f=(lambda x,y:np.full(np.shape(x),float(z))) if not callable(z) else z; x0,y0,x1,y1=P.bounds; s=h*.62; X,Y=np.meshgrid(np.arange(x0,x1+s,s),np.arange(y0,y1+s,s)); X=X.ravel()+g.uniform(-.3,.3,X.size)*s; Y=Y.ravel()+g.uniform(-.3,.3,Y.size)*s; m=shapely.contains_xy(P,X,Y); X,Y=X[m],Y[m]; Z=np.asarray(f(X,Y))
    for x,y,u in zip(X,Y,Z): BL.setdefault(cols[int(g.integers(len(cols)))],[]).append((x,y,float(u),g.uniform(0,6.28),h/.3*g.uniform(.8,1.2)))
def flush(col):
    import trees as TR, bpy
    tmp=bpy.data.collections.new("roath_protos")
    def inst(n,o,P,h0=1.): P=np.array(P); e=np.zeros((len(P),3)); e[:,2]=P[:,3]; TR.instancer("roath_"+n,o,P[:,:3],np.column_stack([P[:,4]*h0]*3),e,col)
    for i,(c,P) in enumerate(sorted(BL.items())):
        t=K("proto_tuft_"+c); g=np.random.default_rng(i)
        for j in range(64): a=g.uniform(0,6.28); d=g.uniform(0,.15); u=g.uniform(.03,.23); L=g.uniform(.06,.11); q=np.array([d*math.cos(a),d*math.sin(a),u]); o=np.array([math.cos(a),math.sin(a),g.uniform(-.2,.7)])*L; s=np.array([-math.sin(a),math.cos(a),0])*L*.45; t.add([q,q+o*.5+s,q+o,q+o*.5-s],[(0,1,2,3),(3,2,1,0)],"leaf")
        for j in range(9): a=g.uniform(0,6.28); d=.15*math.sqrt(g.uniform(0,1)); u=.25-2*d*d+g.uniform(-.03,.02); ell(t,(d*math.cos(a),d*math.sin(a),u),(.034,.034,.02),c,7,4,g.uniform(0,3),g.uniform(-.4,.4)); t.beam((d*.6*math.cos(a),d*.6*math.sin(a),0),(d*math.cos(a),d*math.sin(a),u),.004,"leaf",3)
        inst("tufts_"+c,t.finish(tmp),P)
    if SH: inst("shrubs",TR.TREES["shrub"][0](0),SH)
    for kd in sorted({t[0] for t in TREE}): inst("trees_"+kd,TR.TREES[kd][0](0),[t[1:] for t in TREE if t[0]==kd])
    BL.clear(); SH.clear(); TREE.clear()
def plane(k,P,f,m,cell=3.0,dz=0.0):
    """polygon laid on the height function f, cut on a grid so that it follows it"""
    for p in polys(P):
        for q in grid_split(p,cell):
            v,t=earcut(q)
            if len(t): k.add(np.column_stack([v,np.asarray(f(v[:,0],v[:,1]))+dz]),t,m)
def skirt(k,R,f0,f1,m,closed=True,flip=False):
    """vertical face down a line between two height functions, facing right of the direction of travel"""
    a=np.asarray(R,float); b=a if not closed else np.vstack([a,a[:1]]); n=len(b); x,y=b[:,0],b[:,1]; z0=np.broadcast_to(f0(x,y),n); z1=np.broadcast_to(f1(x,y),n)
    F=[(i,i+1,i+1+n,i+n) for i in range(n-1)]; k.add(np.vstack([np.column_stack([x,y,z0]),np.column_stack([x,y,z1])]),[q[::-1] for q in F] if flip else F,m)
const=lambda z:(lambda x,y:np.full(np.shape(x),float(z)))

# ================================================================= the Scott Memorial
def islet(): return shapely.geometry.polygon.orient(find("land","bare_rock",(200,3300,218,3314))[0].convex_hull.buffer(.7,4),1.0)
def ship(k,x,y,z,yaw,s=1.0):
    """the Terra Nova on the finial: gilded hull, three masts, spanker"""
    d=np.array([math.cos(yaw),math.sin(yaw)]); n=np.array([-d[1],d[0]]); P=lambda a,b,h:(x+d[0]*a*s+n[0]*b*s,y+d[1]*a*s+n[1]*b*s,z+h*s)
    S=[(-.44,.02,.03,.16),(-.40,.055,-.02,.15),(-.2,.075,-.04,.11),(.1,.075,-.04,.11),(.3,.05,-.03,.14),(.42,.008,.02,.18)]; V=[]; F=[]
    for a,b,z0,z1 in S: V+=[P(a,-b,z1),P(a,-b*.75,(z0+z1)/2),P(a,0,z0),P(a,b*.75,(z0+z1)/2),P(a,b,z1)]
    for i in range(len(S)-1): F+=[(5*i+j,5*i+5+j,5*i+6+j,5*i+1+j) for j in range(4)]+[(5*i,5*i+4,5*i+9,5*i+5)]
    k.add(V,F+[f[::-1] for f in F],"rp_gold"); k.beam(P(.40,0,.17),P(.62,0,.25),.008*s,"rp_gold",4)
    for a,h in((.22,.62),(0,.68),(-.24,.58)): k.beam(P(a,0,.08),P(a,0,h),.009*s,"rp_gold",5); [k.beam(P(a,-w,h*q),P(a,w,h*q),.005*s,"rp_gold",3) for w,q in((.12,.55),(.09,.78))] if a>-.1 else None; k.beam(P(a,0,h),P(a-.14,-.05,.12),.003,"rp_gold",3); k.beam(P(a,0,h),P(a-.14,.05,.12),.003,"rp_gold",3)
    k.beam(P(.22,0,.62),P(.6,0,.245),.003,"rp_gold",3); k.beam(P(0,0,.68),P(.22,0,.62),.003,"rp_gold",3); v=[P(-.25,.01,.2),P(-.44,.03,.22),P(-.42,.03,.42),P(-.25,.01,.46)]; k.add(v,[(0,1,2,3),(3,2,1,0)],"rp_gold"); k.frustum(*P(-.1,0,.1),P(0,0,.26)[2],.02,.02,"rp_gold",6)
def scott(col):
    k=K("scott_memorial"); W="rp_white"; x,y=208.75,3306.95; z=LAKE+.34; r=np.random.default_rng(3)
    ph,pr_=[-.5,0,.8,1.6,2.5,3.5,4.5,5.7,7.0,8.1,8.55],[1.96,1.86,1.71,1.57,1.44,1.32,1.22,1.13,1.06,1.0,.98]; H=np.unique(np.round(np.r_[np.arange(-.5,8.56,.15),.70,.72,2.97,2.99,8.55],3)); N=180; A=2*pi*np.arange(N)/N
    from scipy.interpolate import PchipInterpolator; RR=PchipInterpolator(ph,pr_)(H); X=RR[:,None]*np.cos(A); Y=RR[:,None]*np.sin(A); cut=(np.abs(X)<.5)&(Y<-1.40)&(H[:,None]>.71)&(H[:,None]<2.98); Y=np.where(cut,-1.40,Y)   # the doorway is cut into the foot of the tower
    V=np.column_stack([(x+X).ravel(),(y+Y).ravel(),np.repeat(z+H,N)]); F=[(r_*N+i,r_*N+(i+1)%N,(r_+1)*N+(i+1)%N,(r_+1)*N+i) for r_ in range(len(H)-1) for i in range(N)]; ct=cut.ravel(); fl=[ct[list(q)].any() for q in F]
    k.smooth=True; k.add(V,[q for q,c in zip(F,fl) if not c],W); k.smooth=False; k.add(V,[q for q,c in zip(F,fl) if c],W); lathe(k,x,y,z,[(1.0,8.5),(1.03,8.56),(1.03,8.64),(1.0,8.7)],40,W,merge=True,cap=False)
    # balcony: octagonal, on eight moulded brackets over a flared neck
    A=pi/8; O=lambda R:circ(x,y,R/math.cos(pi/8),8,A); lathe(k,x,y,z,[(.99,8.7),(1.03,9.0),(1.16,9.3),(1.36,9.5)],32,W,merge=True,cap=False)
    for i in range(16):
        a=i*pi/8; d=np.array([math.cos(a),math.sin(a)]); n=np.array([-d[1],d[0]])*.09; pr=[(.97,8.62),(1.06,8.7),(1.2,8.98),(1.46,9.26),(1.62,9.36),(1.62,9.56),(.97,9.56)]
        V=[(x+d[0]*u+n[0]*s,y+d[1]*u+n[1]*s,z+h) for s in(-1,1) for u,h in pr]; m=len(pr); k.add(V,[(j,(j+1)%m,(j+1)%m+m,j+m) for j in range(m)]+[tuple(range(m))[::-1],tuple(range(m,2*m))],W)
    k.prism(O(1.74),z+9.54,z+9.66,W); sweep(k,O(1.70),[(0,z+9.66),(.05,z+9.70),(.05,z+9.8),(-.04,z+9.86)],W)
    for i,f in enumerate(edges(O(1.66))):                                           # parapet: solid corners, short balusters in between, capping
        rbox(k,f,-.04,f.L+.04,z+9.84,z+10.0,-.16,0,W); rbox(k,f,-.05,f.L+.05,z+10.46,z+10.60,-.2,.045,W); rbox(k,f,0,.3,z+10,z+10.46,-.15,.012,W); rbox(k,f,f.L-.3,f.L,z+10,z+10.46,-.15,.012,W)
        for a in np.linspace(.42,f.L-.42,5): lathe(k,*f(a,0,-.08)[:2],z+10,[(.035,0),(.05,.12),(.03,.3),(.045,.46)],8,W,cap=False)
        rbox(k,f,.3,f.L-.3,z+9.98,z+10.03,-.15,.0,W)
    k.prism(O(1.5),z+9.84,z+9.88,"rp_cope")
    # square clock stage
    s=.86; sq=[(x-s,y-s),(x+s,y-s),(x+s,y+s),(x-s,y+s)]; k.prism(sq,z+9.8,z+12.4,W)
    sweep(k,sq,[(0,z+9.86),(.07,z+9.87),(.07,z+10.12),(.0,z+10.18)],W); sweep(k,sq,[(0,z+12.18),(.045,z+12.22),(.045,z+12.32),(.02,z+12.36),(.05,z+12.46),(.10,z+12.60),(.2,z+12.74),(.34,z+12.82),(.34,z+12.98),(.28,z+13.02)],W); k.prism(off(sq,.29),z+12.98,z+13.03,W)
    for f in edges(sq): skeleton_dial(k,f,z+11.28,.66)
    lathe(k,x,y,z,[(.98,13.0),(.96,13.1),(.86,13.24),(.66,13.38),(.4,13.47),(.12,13.5),(.12,13.56),(.0,13.6)],32,W,merge=True,cap=False)
    # blue wrought finial with scrolls, and the ship
    lathe(k,x,y,z,[(.11,13.5),(.07,13.6),(.035,13.72),(.03,14.6),(.05,14.63),(.02,14.7),(.02,14.78)],10,"rp_blue",merge=True,cap=False)
    for i in range(4):
        a=i*pi/2+pi/4; d=(math.cos(a),math.sin(a)); Q=lambda u,h:(x+d[0]*u,y+d[1]*u,z+h); tube(k,[Q(.03,13.75),Q(.15,13.85),Q(.21,13.98),Q(.15,14.08),Q(.1,14.0),Q(.14,13.95)],[.012]*5+[.018],"rp_blue",5); tube(k,[Q(.03,14.15),Q(.11,14.2),Q(.13,14.3),Q(.07,14.34)],[.01]*3+[.015],"rp_blue",5); tube(k,[Q(.02,14.4),Q(.07,14.46),Q(.09,14.56)],[.01,.01,.004],"rp_blue",4)
    ship(k,x,y,z+14.84,.35,.98)
    # door to the south, its plaque, and the narrow four-pane windows on the four sides
    f=Fr((x-1.0,y-1.75),(x+1.0,y-1.75)); a=1.0
    k2=lambda A0,A1,z0,z1,o0,o1,m:rbox(k,f,A0,A1,z+z0,z+z1,o0,o1,m)
    k2(a-.42,a+.42,.72,2.88,-.6,-.31,"rp_blue"); [k2(a-.42+.105*i-.005,a-.42+.105*i+.005,.74,2.86,-.31,-.304,"rp_iron") for i in range(1,8)]; k2(a+.26,a+.33,1.75,1.95,-.31,-.28,"rp_iron"); k2(a-.6,a+.6,.45,.72,-.4,.16,"rp_cope")
    R=lambda h:float(np.interp(h,[0,.8,1.6,2.5,3.5,4.5,5.7,7,8.1],[1.86,1.71,1.57,1.44,1.32,1.22,1.13,1.06,1.0]))
    N=28; E=[(1.0*math.cos(t)*(1+.05*math.cos(8*t)),.62*math.sin(t)*(1+.05*math.cos(8*t))) for t in 2*pi*np.arange(N)/N]; w=.82                             # cartouche plaque bent round the tower
    def onwall(u,h,o): q=R(h)+o; t=-pi/2+u/q; return (x+q*math.cos(t),y+q*math.sin(t),z+h)
    for o,sc in((.05,1.0),(.075,.9)): V=[onwall(u*w*sc,3.75+v*sc*.86,o) for u,v in E]; k.add(V+[onwall(0,3.75,o)],[(i,(i+1)%N,N) for i in range(N)],"rp_bronze")
    V=[onwall(u*w,3.75+v*.86,o) for o in(-.05,.05) for u,v in E]; k.add(V,[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)],"rp_bronze")
    for j,L in enumerate((.34,.5,.42,.62,.66,.7,.62,.66,.6,.46,.3)): h=4.12-.074*j; [k.add([onwall(-L+2*L*i/6,h,.08),onwall(-L+2*L*(i+1)/6,h,.08),onwall(-L+2*L*(i+1)/6,h+.034,.08),onwall(-L+2*L*i/6,h+.034,.08)],[(0,1,2,3)],"rp_pale") for i in range(6)]
    for i in range(4):
        t=-pi/2+i*pi/2; d=np.array([math.cos(t),math.sin(t)]); e=np.array([-d[1],d[0]])
        for h in(5.35,7.72):
            q=R(h+.3); g=Fr((x+d[0]*q-e[0]*.5,y+d[1]*q-e[1]*.5),(x+d[0]*q+e[0]*.5,y+d[1]*q+e[1]*.5)); rbox(k,g,.36,.64,z+h,z+h+.62,-.3,.012,"rp_iron"); [rbox(k,g,a0,a1,z+h+u0,z+h+u1,-.1,.03,"rp_blue") for a0,a1,u0,u1 in((.34,.375,0,.62),(.625,.66,0,.62),(.485,.515,0,.62),(.34,.66,0,.03),(.34,.66,.295,.325),(.34,.66,.59,.62))]; rbox(k,g,.30,.70,z+h-.06,z+h,-.1,.07,W)
    # loose-looking rocks round the foot, with weeds and a few gulls' perches
    plane(k,islet().difference(Point(x,y).buffer(2.3)),const(LAKE),"water_bay",30); k.prism(circ(x,y,2.35,24),LAKE-.6,LAKE+.16,"rp_rock")
    for i in range(46):
        t=2*pi*i/46*1.0+r.uniform(-.06,.06); q=r.uniform(2.25,2.85); s=r.uniform(.24,.42); rock(k,x+q*math.cos(t),y+q*math.sin(t),LAKE-.12,s,s*r.uniform(1.1,1.7),"rp_rock",int(r.integers(9999)),1.25,.8,t+pi/2)
    for i in range(20): t=r.uniform(0,2*pi); q=r.uniform(1.9,2.3); s=r.uniform(.2,.34); rock(k,x+q*math.cos(t),y+q*math.sin(t),LAKE+.05,s,s*1.1,"rp_rock",int(r.integers(9999)),1.2,.9,t)
    for i in range(150):
        t=r.choice([.3,2.6,3.9,5.6])+r.normal(0,.35); q=r.uniform(2.0,2.7); h=r.uniform(.25,.7); b=(x+q*math.cos(t),y+q*math.sin(t),LAKE+.2); e=(b[0]+r.normal(0,.16),b[1]+r.normal(0,.16),b[2]+h); c=.02; k.add([(b[0]-c,b[1],b[2]),(b[0]+c,b[1],b[2]),e],[(0,1,2),(2,1,0)],"leaf")
    k.finish(col)
def skeleton_dial(k,f,z,r):
    """open iron dial on the white wall: two rings, Roman numerals, a star of glazing bars, long hands"""
    a=f.L/2; m="rp_iron"
    for R0,R1 in((r,.94*r),(.655*r,.62*r)): disc(k,f,a,z,[(R0,.0),(R0,.035),(R1,.035),(R1,.0)],m,40,False)
    disc(k,f,a,z,[(.94*r,.012),(.655*r,.012)],"clock_white",40,False); disc(k,f,a,z,[(.62*r,.010),(.001,.011)],"clock_white",36,False); N=(4,1,2,3,3,2,3,4,4,3,2,3)
    def bar(e,q0,q1,w,o,side=0.): x,y=math.sin(e),math.cos(e); k.add([f(a+x*q+y*s,z+y*q-x*s,o) for q,s in((q0,side-w),(q0,side+w),(q1,side+w),(q1,side-w))],[(0,1,2,3),(3,2,1,0)],m)
    for i in range(12):
        for q0 in range(N[i]): bar(i*pi/6,r*.69,r*.91,r*.021,.028,(q0-(N[i]-1)/2)*r*.075)
        bar(i*pi/6+pi/12,.1*r,.63*r,r*.008,.02)
    for i in range(60): bar(i*pi/30,.93*r,.97*r,.004,.037)
    for e,l,w in((math.radians(318),r*.55,.035),(math.radians(62),r*.86,.024)): bar(e,-.16*r,l,w*r*1.6,.05); 
    disc(k,f,a,z,[(.07*r,.03),(.07*r,.06),(.001,.065)],m,10,False)

# ================================================================= the dam and promenade
def dam(col):
    k=K("roath_dam"); H=hole(); fs=[(p[0],p[1]) for p in FENCE_S]; C=cmain().buffer(.02)
    prom=Polygon(off(fs,.35,False)+[(284.4,3290.2),(276.4,3300.9)]+FENCE_N[::-1]+[(143.4,3289.4),(136.2,3289.2),(127,3289.4),(127,3291.2),(112.6,3291)]).buffer(0).intersection(H.buffer(.05)); bank=H.difference(prom).difference(C).difference(Polygon(FORE).buffer(.02))
    mid=LineString(FENCE_S[1:4]+[(268,3287.4)]); north=mid.buffer(5.5); inner=Polygon([(143.4,3282.4),(173,3284.2),(258,3287.2),(284.4,3286),(284.4,3289),(271,3294.2),(262,3290.8),(218.4,3289.4),(143.4,3287.2),(112.6,3289.4),(112.6,3281.6)])
    plane(k,prom.difference(inner),PZF(),"rp_pave",30); plane(k,inner,PZF(),"rp_tar",30)
    wet=H.intersection(Polygon(TOE+[(280,3304),(280,3312),(143.2,3312)])).difference(Polygon(FORE).buffer(.02)); plane(k,wet,const(LAKE),"water_bay",40); bank=bank.difference(wet).difference(Polygon(FENCE_N+TOE[::-1]).buffer(.03)); plane(k,bank,gz,"g_lawn_",2.0)
    # paths down the bank: from the café end beside the cascade, and at the east end to the playground
    for r,g in rows("segment"):
        if r.get("class") in("footway","path","steps") and g.intersects(H):
            q=g.buffer(1.05,cap_style="flat",join_style="round").intersection(bank); plane(k,q,gz,"rp_tar",1.5,.05)
    # sloping stone apron down to the lake, with the coping the railing stands on
    n=60; t=LineString(off(TOE,-.0,False)); u=LineString(FENCE_N); A=[u.interpolate(i/n,True).coords[0] for i in range(n+1)]; B=[t.interpolate(i/n,True).coords[0] for i in range(n+1)]
    k.add([(*p,PZ-.12) for p in A]+[(*p,LAKE-.12) for p in B]+[(*p,LAKE-1.3) for p in B],[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i)[::-1] for j in range(2) for i in range(n)],"rp_rubble")
    I=off(FENCE_N,.28,False); O=off(FENCE_N,-.14,False); plane(k,Polygon(O+I[::-1]).buffer(0),PZF(+.05),"rp_cope",20); skirt(k,O,PZF(-.3),PZF(+.05),"rp_cope",False,True); skirt(k,I,PZF(-.1),PZF(+.05),"rp_cope",False)
    railing(k,FENCE_N,PZ+.05); railing(k,FENCE_S[1:4],PZF()); railing(k,FENCE_S[3:],PZF(),skip=[(278.6,3283.6,2.2)])
    railing(k,[(127.2,3291.2),(127.2,3289.5),(136.1,3289.4)],PZF())
    # the mapped planters, alternately near the lake and near the bank, with benches between them
    G=np.random.default_rng(5); cols=(["rp_f1","rp_f5","rp_f2"],["rp_f2","rp_f4","rp_f1"],["rp_f3","rp_f6","rp_f5"])
    PL=sorted([g for g in find("land_use","flowerbed",(144,3280,262,3292))],key=lambda g:g.centroid.x)
    for i,g in enumerate(PL):
        c=g.centroid; f0=np.array(g.minimum_rotated_rectangle.exterior.coords)[:3]; e_=max((f0[1]-f0[0],f0[2]-f0[1]),key=lambda v:np.hypot(*v)); planter(k,c.x,c.y,PZ,math.atan2(e_[1],e_[0]),2.9,1.0,cols[i%3],i)
    for g in find("infrastructure","bench",(137,3281,276,3300)):
        q=min((LineString(FENCE_S),LineString(FENCE_N)),key=lambda l:l.distance(g)); p=q.interpolate(q.project(g)); d=(p.x-g.x,p.y-g.y); L=math.hypot(*d) or 1; bench(k,g.x,g.y,math.atan2(-d[1],-d[0]) if L<1.8 else math.atan2(d[1],d[0]),z=PZ)
    for x,y in((139.2,3287.6),(141.2,3286.4),(138.4,3281.6),(127.6,3286.8),(262.8,3288.0),(266,3291.2)): pot(k,x,y,float(pz(x)))
    finger(k,141.8,3281.4,PZ); [bin_(k,x,y,PZ) for x,y in((150.6,3289.3),(200.8,3284.2),(241.5,3292.0),(170.4,3289.9))]; k.finish(col)
    # gates at both ends
    k=K("roath_dam_gates")
    for i in("15c26","e592f","48de9"):
        c=RAW(i).centroid; pier(k,c.x,c.y,float(pz(c.x))-.4)
    q=[p for p in polys(shapely.union_all([g for r,g in rows("building") if 282<g.centroid.x<285 and 3284<g.centroid.y<3292]))]
    for p in q: pier(k,p.centroid.x,p.centroid.y,float(pz(p.centroid.x))-.4)
    k.finish(col)
def pier(k,x,y,z,h=2.6):
    k.bx(x,y,z,1.02,1.02,.5,"rp_stone"); k.bx(x,y,z+.5,.82,.82,h-.5,"rp_stone"); k.bx(x,y,z+h,1.06,1.06,.16,"rp_stone"); k.bx(x,y,z+h+.16,.9,.9,.3,"rp_stone",0,.25,.25)
def planter(k,x,y,z,yaw,l,w,cols,seed):
    """black iron trough: arched panels, gold rings at the corners, massed bedding"""
    k.bx(x,y,z,l,w,.12,"rp_iron",yaw); k.bx(x,y,z+.12,l-.14,w-.14,.62,"rp_iron",yaw); k.bx(x,y,z+.7,l,w,.09,"rp_iron",yaw); c,s=math.cos(yaw),math.sin(yaw); R=lambda u,v:(x+u*c-v*s,y+u*s+v*c)
    for q in edges([R(-l/2+.07,-w/2+.07),R(l/2-.07,-w/2+.07),R(l/2-.07,w/2-.07),R(-l/2+.07,w/2-.07)]):
        n=max(1,round(q.L/1.4)); b=q.L/n; ar=Polygon([(b*.5+(b*.5-.06)*math.cos(t),.14+.5*math.sin(t)) for t in np.linspace(0,pi,15)]+[(.06,.14)]); full=sbox(0,.12,b,.7)
        for i in range(n): rel(k,q,shapely.affinity.translate(full.difference(ar),i*b,z),0,.035,"rp_iron"); [rbox(k,q,i*b+a-.012,i*b+a+.012,z+.14,z+.6,0,.012,"rp_iron") for a in np.arange(.14,b-.1,.11)]; [disc(k,q,i*b+a,z+.58,[(.055,.036),(.055,.05),(.035,.05),(.035,.036)],"rp_gold",12,False) for a in(.1,b-.1)]
    P=Polygon([R(-l/2+.1,-w/2+.1),R(l/2-.1,-w/2+.1),R(l/2-.1,w/2-.1),R(-l/2+.1,w/2-.1)]); k.prism(list(P.exterior.coords)[:-1],z+.7,z+.8,"earth"); blooms(k,P,z+.8,cols,230,seed,.30,.075)
    g=np.random.default_rng(seed+50)
    U=lambda v:v/(np.linalg.norm(v)+1e-9); V={"rp_silver":[],"rp_leaf1":[],"rp_f4":[],cols[1]:[]}; E=edges(list(P.exterior.coords)[:-1])
    for i in range(int(16*(l+w))):                                            # trailing silver foliage and small flowers over the rim
        q=E[int(g.integers(4))]; a=g.uniform(0,q.L); A,B=np.array(q(a,0,0)[:2]),np.array(q(a,0,.1)[:2]); o=np.array([*U(B-A),0]); d=np.array([-o[1],o[0],0]); p=np.array([*A,z+.8]); drop=g.uniform(.06,.34); sil=g.random()<.55; pts=[p,p+o*.10+[0,0,.045],p+o*.15+[0,0,-.03]]; pts+=[p+o*(.15+.012*n)+d*g.normal(0,.012)+[0,0,-.03-.05*n] for n in range(1,int(drop/.05)+1)]
        for n in range(1,len(pts)):
            for _ in range(3):
                h=U(o*g.uniform(.1,1)+d*g.uniform(-1,1)+np.array([0,0,g.uniform(-.7,.35)])); t=U(np.cross(h,[0,0,1.])); b=pts[n]+g.normal(0,.008,3); L=g.uniform(.03,.05); V["rp_silver" if sil else "rp_leaf1"].append((b,b+h*L*.5+t*L*.36,b+h*L,b+h*L*.5-t*L*.36))
            if g.random()<.45:                                                # a five-petalled flower facing outwards
                m=cols[1] if g.random()<.4 else "rp_f4"; h=U(o+d*g.uniform(-.5,.5)+np.array([0,0,g.uniform(0,.6)])); t=U(np.cross(h,[0,0,1.])); u=np.cross(t,h); b=pts[n]+h*.035; f0=g.uniform(0,6); r_=g.uniform(.016,.024)
                for e in range(5): f=f0+e*2*pi/5; x_=t*math.cos(f)+u*math.sin(f); y_=-t*math.sin(f)+u*math.cos(f); V[m].append((b-h*.004,b+x_*r_*.7+y_*r_*.55,b+x_*r_*1.15+h*.004,b+x_*r_*.7-y_*r_*.55))
    for m,L in V.items():
        if L: n=len(L); k.add(np.array(L).reshape(-1,3),[(4*i,4*i+1,4*i+2,4*i+3) for i in range(n)],m)
def pot(k,x,y,z):
    lathe(k,x,y,z,[(.26,0),(.34,.3),(.4,.5),(.4,.58),(.36,.58),(.34,.52)],16,"rp_pot",merge=True,cap=False); k.frustum(x,y,z+.48,z+.54,.35,.35,"earth",14); SH.extend([(x,y,z+.34,x,.36),(x+.03,y,z+.62,x+2,.27)])
def finger(k,x,y,z):
    lathe(k,x,y,z,[(.14,0),(.14,.3),(.09,.4),(.06,.6),(.05,2.6),(.09,2.65),(.05,2.75),(.05,3.3),(.09,3.35),(.02,3.55),(0,3.7)],10,"rp_iron",merge=True,cap=False)
    for h,a in((3.12,.1),(2.98,3.2),(2.84,1.65),(2.72,.15)): k.beam((x,y,z+h),(x+.8*math.cos(a),y+.8*math.sin(a),z+h),.01,"rp_iron",4); k.bx(x+.45*math.cos(a),y+.45*math.sin(a),z+h-.05,.8,.03,.1,"rp_iron",a)
def bin_(k,x,y,z): k.bx(x,y,z,.5,.5,.95,"rp_iron"); k.bx(x,y,z+.95,.56,.56,.08,"rp_iron"); k.bx(x,y,z+1.03,.5,.5,.18,"rp_iron",0,.6,.6)

# ================================================================= spillway and cascade
def spillway(col):
    k=K("roath_cascade"); F=Polygon(FORE); g=np.random.default_rng(8)
    LV=[LAKE,LAKE-.30,LAKE-.52,LAKE-.74]                                               # curved weir, then two L-shaped steps inside the forebay
    s1=Polygon([(136.3,3289.0),(136.4,3295.2),(141.35,3295.3),(141.7,3289.0)]); s2=Polygon([(136.4,3289.0),(136.5,3291.3),(140.2,3291.45),(140.32,3289.0)]); under=sbox(136.5,3279.6,143.0,3289.4)
    a=F.difference(s1); b=s1.difference(s2); c=s2
    for P,z in((a,LV[1]),(b,LV[2]),(c.union(sbox(137.0,3279.6,142.9,3289.1)),LV[3])): plane(k,P,const(z),"water_river",30)
    def fall(L,z1,z0,face,n=1,out=.16):
        """sheet of water over a stone lip, with foam where it lands. L runs with the downstream side on the right"""
        O=off(L,out,False); O2=off(L,out+.22,False); I=off(L,-.10,False)
        k.add([(*p,z1+.015) for p in I]+[(*p,z1+.015) for p in L]+[(*p,(z1+z0)/2+.05) for p in off(L,out*.8,False)]+[(*p,z0+.02) for p in O]+[(*p,z0+.012) for p in O2],[(j*len(L)+i+1,j*len(L)+i,(j+1)*len(L)+i,(j+1)*len(L)+i+1)[::-1] for j in range(4) for i in range(len(L)-1)],"rp_falls")
        for p,q in zip(L,L[1:]):
            f=Fr(p,q); rbox(k,f,0,f.L,z0-.4,z1-.03,-.4,.03,"rp_slime")
            for i in range(int(f.L*16)): u=g.uniform(0,f.L); o=out+abs(g.normal(0,.2)); x,y,_=f(u,0,o); r=g.uniform(.02,.055); ell(k,(x,y,z0+.015),(r*1.6,r,.02),"rp_foam",5,3,g.uniform(0,3))
    curved=[(136.2,3304.1),(139.6,3304.15),(140.55,3304.1),(141.4,3303.6),(141.9,3302.7),(142.6,3290.0)]
    rim=Polygon(curved+[(143.2,3290),(143.0,3302.2),(142.3,3303.9),(141.4,3304.6),(139.6,3304.75),(136.2,3304.7)]).buffer(0); k.prism(list(shapely.geometry.polygon.orient(rim,1.0).exterior.coords)[:-1],LAKE-1.4,LAKE-.02,"rp_cope")
    fall(curved,LV[0],LV[1],"rp_cope"); fall([(136.4,3295.2),(141.35,3295.3),(141.7,3289.4)],LV[1],LV[2],"rp_cope"); fall([(136.5,3291.3),(140.2,3291.45),(140.32,3289.4)],LV[2],LV[3],"rp_cope")
    mesh=off(curved,-.62,False); [k.beam((*p,LAKE-.5),(*p,LAKE+.62),.022,"rp_mesh",5) for p in shapely.get_coordinates(shapely.segmentize(LineString(mesh),1.6))]         # galvanised mesh fence keeps the birds and debris out
    M=shapely.get_coordinates(shapely.segmentize(LineString(mesh),1.6))
    for p,q in zip(M,M[1:]):
        [k.beam((*p,LAKE+u),(*q,LAKE+u),.008 if u<.6 else .016,"rp_mesh",3) for u in(.06,.17,.28,.39,.5,.6)]; n=max(2,int(np.hypot(*(q-p))/.13)); [k.beam((*(p+(q-p)*i/n),LAKE+.05),(*(p+(q-p)*i/n),LAKE+.6),.005,"rp_mesh",3) for i in range(1,n)]
    # walls of the forebay: high stone wall to the flower bed on the west, lower to the promenade on the east
    ww=[(136.25,3304.6),(136.25,3289.2),(136.95,3289.0),(136.95,3279.7)]; wt=lambda x,y:np.maximum(PZF(+.02)(x,y),np.where(np.asarray(y)>3289.3,np.asarray(gz(x,y))+.10,0.)); wq=shapely.get_coordinates(LineString(ww).segmentize(1.)); skirt(k,wq,const(LAKE-1.6),wt,"rp_rubble",False,True)
    wq=shapely.get_coordinates(LineString([(136.25,3304.7),(136.25,3289.4)]).segmentize(1.)); n=len(wq); h=wt(*wq.T); L=lambda dx,dz:np.column_stack([wq[:,0]+dx,wq[:,1],h+dz]); k.add(np.vstack([L(.06,-.14),L(.06,.02),L(-.34,.02),L(-.34,-.3)]),[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(3) for i in range(n-1)],"rp_cope")          # flat coping up to the lawn
    ew=[(142.95,3279.8),(142.95,3289.4),(143.3,3290.9)]; skirt(k,ew,const(LAKE-1.6),PZF(+.02),"rp_rubble",False,True)
    # the cascade proper: steps at the mapped weirs, levels falling to the brook
    WE=[]
    for r,q in rows("infrastructure"):
        if r["class"]=="weir" and q.centroid.y<3279 and q.centroid.y>3240: WE.append(q)
    WE.sort(key=lambda q:-q.centroid.y+q.centroid.x*.2); end=float(ground_z(180,3221))-.86; top=LV[3]; dz=(top-end)/len(WE); lev=[]
    main=cmain(); rest=[main]
    for w in WE:
        c0=np.asarray(w.coords)[:,:2]; d=(c0[-1]-c0[0])/np.hypot(*(c0[-1]-c0[0])); ln=LineString([c0[0]-d*.6,*c0,c0[-1]+d*.6]); pcs=polys(shapely.ops.split(rest[-1],ln)) if rest[-1].intersects(ln) else [rest[-1]]
        if len(pcs)<2: continue
        up=min(pcs,key=lambda p:p.distance(Point(140,3280))); dn=max((p for p in pcs if p is not up),key=lambda p:p.area); rest[-1]=up; rest.append(dn); lev.append((c0,d))
    dz=(top-end)/len(lev); zs=[top-dz*i for i in range(len(rest))]
    for P,z in zip(rest,zs): plane(k,P,const(z),"water_river",40)
    for (c0,d),z in zip(lev,zs):
        e=c0[::-1] if Fr(c0[0],c0[-1]).n@np.array([.55,-.85])<0 else c0; fall([tuple(p) for p in e],z,z-dz,"rp_cope")
    zw=lambda x,y:np.interp(np.asarray([LineString([(140,3280),(140,3270),(142,3263),(148,3255),(157,3246),(178,3226),(185,3215)]).project(Point(a,b)) for a,b in zip(np.ravel(x),np.ravel(y))]),[0,45,70],[top-.9,end-.9,end-.9])
    keep=[]
    main_=Polygon(main.exterior); R=np.asarray(shapely.segmentize(shapely.geometry.polygon.orient(main_.simplify(.05),1.0).exterior,1.0).coords)[:,:2]
    def runs():
        cur=[]
        for p in R:
            ok=p[1]<3279.2 and p[1]>3217.5+max(0,0)
            if ok: cur.append(p)
            elif cur: yield cur; cur=[]
        if cur: yield cur
    for cur in runs():                                                                   # retaining walls with a broad stone coping that rides down with the bank
        if len(cur)<4: continue
        cz=lambda x,y:np.maximum(gz(x,y),0)+.12; o=off([tuple(p) for p in cur],.52,False); i=[tuple(p) for p in cur]; skirt(k,i,zw,cz,"rp_rubble",False,True)
        n=len(i); zi=[float(cz(*q)) for q in o]; zi=np.array(zi); zi=np.convolve(np.pad(zi,2,mode="edge"),np.ones(5)/5,"valid")
        skirt(k,i,cz,lambda x,y:zi,"rp_cope",False,True); V=[(*p,z) for p,z in zip(i,zi)]+[(*p,z) for p,z in zip(o,zi)]+[(*p,z-.5) for p,z in zip(o,zi)]; k.add(V,[(j,j+n,j+1+n,j+1) for j in range(n-1)]+[(j+n,j+2*n,j+1+2*n,j+1+n) for j in range(n-1)],"rp_cope")
        keep.append((i,o,zi))
    # the promenade bridge over the top of the cascade: stone abutments, steel beam and slab
    k.bx(140,3280.3,PZ-.34,6.6,.7,.36,"rp_cope"); k.bx(140,3284.6,PZ-.5,6.3,8.2,.3,"rp_iron"); [k.bx(x,3279.9,LAKE-3.6,1.2,1.5,PZ-LAKE+3.62,"rp_stone") for x in(136.25,143.75)]; plane(k,sbox(136.2,3279.9,143.4,3289.3),PZF(+.012),"rp_pave",30); k.bx(140,3289.2,PZ-.34,6.6,.5,.36,"rp_cope")
    railing(k,[(136.3,3289.25),(143.4,3289.3)],PZ); 
    # park fences each side of the cascade, and shrubs and ivy along the east wall
    for i,(a_,o,zi) in enumerate(keep):
        q=[p for p in off([tuple(p) for p in a_],1.0,False) if p[1]>3224][::2]
        if len(q)>2: estate(k,q,gz,1.05)
    for o in keep:
        for p,z in zip(o[1],o[2]):
            if p[0]>142 and Fr((140,3280),(160,3243))(0,0)[0]<p[0] and (p[0]-140)*.88+(p[1]-3280)*.48>3.2 and p[1]>3243:
                SH.extend((p[0]+.75+q[0],p[1]+.35+q[1],z-.25,g.uniform(0,6),g.uniform(.45,.8)) for q in g.normal(0,.3,(2,2)))
    k.finish(col)
# ================================================================= the café, kiosk and park buildings
def hiproof(k,ring_,z,rise,ov=.7,m="rp_tile",fascia="rp_wood",vent=None):
    """pyramid roof over a convex outline, with overhanging eaves, fascia and soffit"""
    P=Polygon(ring_); c=P.centroid; O=off(ring_,ov); n=len(O); k.add([(*p,z) for p in O]+[(c.x,c.y,z+rise)],[(i,(i+1)%n,n) for i in range(n)],m)
    k.add([(*p,z-.2) for p in O]+[(*p,z+.01) for p in O],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],fascia); v,t=earcut(Polygon(O)); k.add(np.column_stack([v,np.full(len(v),z-.2)]),t[:,::-1],fascia)
    for p in O: k.beam((*p,z+.03),(c.x,c.y,z+rise+.03),.06,m,5)
    if vent: k.bx(c.x,c.y,z+rise-.5,vent,vent,1.0,"rp_pale"); [k.bx(c.x,c.y,z+rise-.02+.14*i,vent+.05,vent+.05,.05,"rp_mesh") for i in range(3)]; k.bx(c.x,c.y,z+rise+.5,vent+.24,vent+.24,.4,"lead",0,.08,.08)
def cafe(col):
    k=K("roath_cafe"); g=CZ; R=ring("4666f"); E=edges(R)
    P=Polygon(R); k.prism(off(R,.12),g-1.6,g+.1,"rp_rubble")
    for f in E:                                                                        # octagonal pavilion: wine-red panels below dark arched windows
        rbox(k,f,0,f.L,g,g+.95,-.2,0,"rp_red"); rbox(k,f,0,f.L,g+.95,g+1.02,-.2,.05,"white_wood"); rbox(k,f,0,f.L,g+2.75,g+3.1,-.2,.02,"rp_red"); n=max(2,round(f.L/1.25)); s=f.L/n
        for i in range(n):
            o=(s*(i+.5),g+1.02,s-.16,1.62,"round"); w=sbox(s*i,g+1.0,s*(i+1),g+2.78).difference(Polygon(opoly(*o))); rel(k,f,w,-.05,.0,"rp_red"); rel(k,f,Polygon(opoly(*o)),-.2,-.1,"window"); rel(k,f,Polygon(opoly(*o)).difference(Polygon(opoly(o[0],o[1]+.0,o[2]-.1,o[3]-.05,"round"))),-.1,-.03,"white_wood"); rel(k,f,sbox(s*i+.12,g+.16,s*(i+1)-.12,g+.84).difference(sbox(s*i+.18,g+.22,s*(i+1)-.18,g+.78)),0,.015,"rp_red")
        rbox(k,f,0,.09,g,g+3.1,-.1,.03,"rp_red"); rbox(k,f,f.L-.09,f.L,g,g+3.1,-.1,.03,"rp_red")
    hiproof(k,[p for p in Polygon(R).convex_hull.exterior.coords][:-1][::1] if Polygon(Polygon(R).convex_hull.exterior.coords).exterior.is_ccw else [p for p in Polygon(R).convex_hull.exterior.coords][:-1][::-1],g+3.15,3.3,1.05,vent=.62)
    # the glazed extension: steel frame, single-pitch roof rising to the lake, with a lower canopy over the terrace
    Q=shapely.geometry.polygon.orient(RAW("8a616").minimum_rotated_rectangle.intersection(RAW("8a616").buffer(.6)).simplify(.5),1.0); c=Q.centroid; a=math.atan2(-14.5,4.6)                                            # long side runs NNW to SSE
    M=RAW("8a616").minimum_rotated_rectangle; B=np.asarray(shapely.geometry.polygon.orient(M,1.0).exterior.coords)[:4]; e=max([(B[i],B[(i+1)%4]) for i in range(4)],key=lambda s:np.hypot(*(s[1]-s[0]))+.01*s[0][0]); ES=edges([tuple(p) for p in B])
    east=max(ES,key=lambda f:f.n[0]*.9+f.n[1]*.1); zr=lambda x,y:g+4.9-.13*float((np.array([x,y])-east.p)@(-east.n))-0.0
    for f in ES:
        n=max(3,round(f.L/1.5)); s=f.L/n; z0,z1=zr(*f.p),zr(*f.q); k.add([f(0,g,-.08),f(f.L,g,-.08),f(f.L,z1,-.08),f(0,z0,-.08)],[(0,1,2,3)],"st_clear"); rbox(k,f,0,f.L,g-.6,g+.12,-.2,.06,"rp_mesh")
        for i in range(n+1): h=z0+(z1-z0)*i/n; rbox(k,f,max(0,i*s-.045),min(f.L,i*s+.045),g,h,-.14,.03,"rp_mesh")
        for h in(g+1.1,g+2.35,g+3.3):
            if h<min(z0,z1)-.1: rbox(k,f,0,f.L,h-.03,h+.03,-.12,.0,"rp_mesh")
    O=off([tuple(p) for p in B],1.0); z=[zr(*p)+.12 for p in O]; k.add([(*p,u) for p,u in zip(O,z)]+[(*p,u+.2) for p,u in zip(O,z)],[(4,5,6,7),(3,2,1,0)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],"rp_mesh"); ic=off([tuple(p) for p in B],-.35); v=[(*p,g+.03) for p in ic]; k.add(v,[(0,1,2,3)],"rp_deck")
    inn=RAW("8a616").buffer(-1.4); r=np.random.default_rng(2)
    for i in range(16): x,y=r.uniform(inn.bounds[0],inn.bounds[2]),r.uniform(inn.bounds[1],inn.bounds[3]); table_(k,x,y,g+.03,r) if inn.contains(Point(x,y)) else None
    for i in range(3): p=c; k.bx(c.x+(-1)**i*1.5,c.y+i*3-3,g+3.6,.5,.5,.1,"st_lamp")
    # lakeside terrace with railings, parasols, tables
    T_=Polygon([(136.2,3304.8),(141.2,3311.6),(141.2,3315),(140.4,3320),(138.2,3327.4),(135,3323.2),(137.6,3312.6),(132.6,3311.6),(133.2,3308.7),(128.2,3307.6),(128.0,3305.0)]); k.prism(shapely.geometry.polygon.orient(T_,1.0),g-1.7,g+.05,"rp_cope"); plane(k,T_.buffer(-.02),const(g+.06),"rp_deck",20)
    bars(k,[(136.3,3305.1),(141.0,3311.7),(141.0,3315),(140.2,3319.9),(138.2,3327.2)],const(g+.05),1.05,2.2); bars(k,[(128.2,3305.2),(136.2,3305.1)],const(g+.05),1.05,2.2)
    for i in range(20):
        x,y=r.uniform(128,141),r.uniform(3305,3327); 
        if T_.buffer(-1.0).contains(Point(x,y)): table_(k,x,y,g+.06,r); parasol(k,x,y,g+.06,"rp_green" if i%3 else "rp_pale") if i%2==0 else None
    # lawn and circular flower bed behind the forebay wall
    b=find("land_use","flowerbed",(128,3294,134.5,3303.5))[0]; blooms(k,b.buffer(-.1),gz,["rp_f3","rp_f3","rp_f6"],620,4,.3,.07); k.finish(col)
    k=K("roath_kiosk")                                                                                              # brick kiosk by the bridge; the matching toilets; the little block at the east end
    for i,h,rise,ov in(("cff54",2.75,1.45,.75),("14a22",2.75,2.0,.8)): brick_pav(k,ring(i),{"cff54":22.2,"14a22":22.55}[i],h,rise,ov,i=="cff54")
    k.finish(col); k=K("roath_east_lodge"); R=ring("0328f",.5); brick_pav(k,R,gz(*np.mean(R,axis=0))-.1,2.8,2.2,.5,False); k.finish(col)
def brick_pav(k,R,g,h,rise,ov,serve):
    for i,f in enumerate(edges(R)):
        o=[(f.L/2,g+.95,min(1.5,f.L*.5),1.2,None)] if (serve or i%2==0) and f.L>1.8 else ([(f.L/2,g+.02,1.0,2.15,None)] if f.L>1.8 else [])
        wall(k,f,g-.8,g+h,o,"rp_brick")
        for q in o: glaze(k,f,q,.16,2,2,"window" if q[1]>g+.5 else "rp_green","rp_green","rp_brick"); rbox(k,f,q[0]-q[2]/2-.12,q[0]+q[2]/2+.12,q[1]-.09,q[1],-.05,.07,"rp_cope")
        rbox(k,f,0,f.L,g-.05,g+.12,-.1,.03,"rp_cope")
    O=Polygon(R); s=math.sqrt(O.area)
    if len(R)>=5: hiproof(k,R,g+h,rise,ov)
    else: hip4(k,R,g+h,rise,ov)
def hip4(k,R,z,rise,ov,m="rp_tile",fascia="rp_wood"):
    B=np.asarray(shapely.geometry.polygon.orient(Polygon(R).minimum_rotated_rectangle,1.0).exterior.coords)[:4]; B=[tuple(p) for p in B]
    if np.hypot(*(np.array(B[1])-B[0]))<np.hypot(*(np.array(B[2])-B[1])): B=B[1:]+B[:1]
    O=[np.array(p) for p in off(B,ov)]; L=np.hypot(*(O[1]-O[0])); W=np.hypot(*(O[2]-O[1])); d=(O[1]-O[0])/L; a=(O[0]+O[3])/2+d*W/2; b=(O[1]+O[2])/2-d*W/2
    V=[(*p,z) for p in O]+[(*a,z+rise),(*b,z+rise)]; k.add(V,[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],m); k.add([(*p,z-.2) for p in O]+[(*p,z+.01) for p in O],[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]+[(3,2,1,0)],fascia)
    for i,j in((0,4),(3,4),(1,5),(2,5),(4,5)): k.beam(V[i],V[j],.07,m,5)
def table_(k,x,y,z,r):
    k.frustum(x,y,z,z+.05,.22,.2,"rp_iron",8); k.frustum(x,y,z,z+.72,.03,.03,"rp_iron",6); k.frustum(x,y,z+.72,z+.75,.42,.42,"rp_pale",12); a0=r.uniform(0,3)
    for i in range(int(r.integers(2,5))): a=a0+i*pi/2; u,v=x+.72*math.cos(a),y+.72*math.sin(a); k.bx(u,v,z+.42,.4,.4,.04,"rp_mesh",a); k.bx(u+.19*math.cos(a),v+.19*math.sin(a),z+.46,.03,.38,.4,"rp_mesh",a); [k.bx(u+.17*math.cos(a+t),v+.17*math.sin(a+t),z,.03,.03,.42,"rp_mesh") for t in(.8,2.4,3.9,5.5)]
def parasol(k,x,y,z,m):
    k.frustum(x,y,z,z+2.5,.025,.025,"rp_pale",6); c=circ(x,y,1.45,8); k.add([(*p,z+2.1) for p in c]+[(x,y,z+2.6)],[(i,(i+1)%8,8) for i in range(8)]+[(8,(i+1)%8,i) for i in range(8)],m)

# ================================================================= boathouses, landing stage, boats
def deck(col):
    """the raised viewing deck over the landing stage: cast-iron columns and brackets, boarded floor, railings, stairs, a Welsh flag"""
    k=K("roath_boat_deck"); g=DZ; z=g+2.95; B=np.asarray(shapely.geometry.polygon.orient(RAW("00b28").minimum_rotated_rectangle,1.0).exterior.coords)[:4]; E=edges([tuple(p) for p in B]); lng=[f for f in E if f.L>20]
    P=RAW("00b28").simplify(.4); R=[c[:2] for c in shapely.geometry.polygon.orient(P,1.0).exterior.coords][:-1]; plane(k,P,const(z),"rp_deck",60); v,t=earcut(P); k.add(np.column_stack([v,np.full(len(v),z-.1)]),t[:,::-1],"rp_deck")
    for f in edges(R): rbox(k,f,0,f.L,z-.42,z,-.12,.04,"rp_iron"); rbox(k,f,0,f.L,z-.02,z+.03,-.1,.1,"rp_deck")
    q=Polygon(B); I=q.buffer(-.45); A=[f for f in edges([tuple(p) for p in np.asarray(shapely.geometry.polygon.orient(I.minimum_rotated_rectangle,1.0).exterior.coords)[:4]]) if f.L>20]; n=11
    for f in A:
        for i in range(n+1):
            a=f.L*i/n; x,y,_=f(a,0)
            if not P.buffer(.2).contains(Point(x,y)): continue
            lathe(k,x,y,g-.3,[(.16,0),(.16,.35),(.1,.42),(.085,.5),(.07,2.2),(.09,2.24),(.12,2.36),(.12,2.42)],12,"rp_iron",merge=True,cap=False); k.bx(x,y,g+2.1,.22,.22,.36,"rp_iron",f.r)
            for s in(-1,1): C=[(a+s*.09,g+1.55),(a+s*.2,g+2.05),(a+s*.45,g+2.32),(a+s*.95,g+2.42)]; tube(k,[f(u,w) for u,w in C],[.03]*4,"rp_iron",5); [k.beam(f(a+s*(.28+.05*math.cos(e)),g+2.27+.05*math.sin(e)),f(a+s*(.28+.05*math.cos(e+pi/4)),g+2.27+.05*math.sin(e+pi/4)),.012,"rp_iron",4) for e in np.arange(0,2*pi,pi/4)]
    for i in range(n+1): a=A[0].L*i/n; p=A[0](a,z-.3); r=A[1](A[1].L-a,z-.3); k.beam(p,r,.09,"rp_iron",4)
    for a in np.linspace(.6,lng[0].L-.6,60): p,r=lng[0](a,z-.16,-.2),lng[1](lng[1].L-a,z-.16,-.2); k.beam(p,r,.05,"rp_deck",4) if P.buffer(.3).contains(LineString([p[:2],r[:2]])) else None
    F=P.buffer(-.12,join_style="mitre"); railing(k,[c[:2] for c in F.exterior.coords],z,1.1,2.4,None,True,skip=[(110.0,3380.2,1.4),(120.8,3334.2,1.2)])
    # stairs down at the north end and to the café at the south
    for (a,b,w,up) in(((110.9,3379.9),(108.4,3384.6),1.3,2.85),((121.0,3334.8),(122.0,3330.4),1.1,2.85)):
        a,b=np.array(a),np.array(b); L=np.hypot(*(b-a)); d=(b-a)/L; nn=np.array([-d[1],d[0]]); ns=16
        for i in range(ns): p=a+d*(L*(i+.5)/ns); k.bx(p[0],p[1],z-(i+1)*up/ns,.3,w,.05,"rp_deck",math.atan2(d[1],d[0]))
        for s in(-1,1):
            q0=a+nn*s*w/2; q1=b+nn*s*w/2; k.beam((*q0,z-.12),(*q1,g-.05),.1,"rp_iron",4); k.beam((*q0,z+1.05),(*q1,g+1.0),.022,"rp_iron",5); [k.beam((*(q0+(q1-q0)*t),z-up*t-.05),(*(q0+(q1-q0)*t),z-up*t+1.03),.01,"rp_iron",3) for t in np.linspace(0,1,24)]
    for i,a in enumerate(np.arange(6,44,7.5)): p=lng[1 if lng[1].n[0]>0 else 0]; x,y,_=p(a,0,-1.0); bench(k,x,y,math.atan2(p.n[1],p.n[0]),z=z)
    pave=P.buffer(1.2,join_style="mitre").intersection(Polygon([(108.9,3330),(121,3330),(126.2,3337),(107.5,3406),(98,3384)])); plane(k,pave,gz,"rp_cope",4,.1); W=lng[0] if lng[0].n[0]<0 else lng[1]
    for a in np.arange(3,W.L-3,2.3): x,y,_=W(a,0,-1.7); hull(k,x,y,DZ+.26,W.r+pi/2+.12,3.9,1.4,.46,"rp_iron","rp_boat1",None,False,3)                                    # spare boats laid up under the deck
    for a in np.arange(.5,W.L,1.15): x,y,_=W(a,0,1.5+.25*math.sin(a*7)); SH.append((x,y,DZ-.1,a*3.1,.42+.12*math.sin(a*11)))
    c=P.centroid; flagpole(k,c.x+2.0,c.y-3,z,7.5); k.finish(col)
def flagpole(k,x,y,z,h):
    """white and green flag with a red dragon"""
    k.frustum(x,y,z,z+h,.055,.03,"white_wood",8); ell(k,(x,y,z+h+.05),(.07,.07,.07),"rp_gold",8,5); W,H,n=2.0,1.2,14; d=(math.cos(-.5),math.sin(-.5)); O=lambda t:.16*t*math.sin(t*7.5)
    def cloth(P,m,o=0):
        for sgn in(1,-1): v,t=earcut(P); k.add([(x+d[0]*u-d[1]*(O(u/W)*1.0+o*sgn),y+d[1]*u+d[0]*(O(u/W)+o*sgn),z+h-.15-H+w-.28*(u/W)**1.3) for u,w in v],t if sgn>0 else t[:,::-1],m)
    for i in range(n): cloth(sbox(W*i/n,H/2,W*(i+1)/n,H),"rp_f4"); cloth(sbox(W*i/n,0,W*(i+1)/n,H/2),"rp_ped2")
    D=Polygon([(.42,.22),(.60,.24),(.62,.42),(.86,.40),(.92,.2),(1.08,.2),(1.06,.42),(1.24,.5),(1.42,.3),(1.62,.34),(1.5,.44),(1.6,.62),(1.72,.6),(1.6,.8),(1.44,.62),(1.26,.66),(1.3,.98),(1.12,.86),(1.0,1.04),(.92,.8),(.8,.86),(.72,.72),(.62,.98),(.44,1.0),(.3,.86),(.46,.84),(.44,.66),(.3,.6),(.46,.52)])
    for i in range(n): 
        for p in polys(D.intersection(sbox(W*i/n,0,W*(i+1)/n,H))): cloth(p,"rp_f5",.012)
def boathouse(col):
    """the old boathouse standing in the lake: hipped tiled roof, iron columns, dark panels and wire mesh"""
    k=K("roath_boathouse"); R=ring("e81b4"); B=np.asarray(shapely.geometry.polygon.orient(Polygon(R).minimum_rotated_rectangle,1.0).exterior.coords)[:4]; B=[tuple(p) for p in B]; g=DZ+.03; k.prism(off(B,.25),LAKE-1.3,g,"rp_cope"); h=2.75
    for f in edges(off(B,-.55)):
        n=round(f.L/1.6); s=f.L/n
        for i in range(n+1): rbox(k,f,i*s-.07,i*s+.07,g,g+h,-.12,.02,"rp_iron")
        rbox(k,f,0,f.L,g,g+1.05,-.08,-.02,"rp_iron"); rbox(k,f,0,f.L,g+1.05,g+1.13,-.12,.02,"rp_iron"); rbox(k,f,0,f.L,g+2.35,g+2.75,-.1,0,"rp_iron")
        for i in range(n): [rbox(k,f,i*s+.12,(i+1)*s-.12,g+u,g+u+.05,-.03,-.005,"rp_mesh") for u in(.1,.9)]; [rbox(k,f,i*s+a,i*s+a+.05,g+.1,g+.95,-.03,-.005,"rp_mesh") for a in(.12,s-.17)]
        [k.beam(f(a,g+1.13,-.05),f(a,g+2.35,-.05),.006,"rp_mesh",3) for a in np.arange(.1,f.L,.14)]; [k.beam(f(0,g+u,-.05),f(f.L,g+u,-.05),.006,"rp_mesh",3) for u in np.arange(1.2,2.35,.14)]
    for f in edges(B):
        n=max(2,round(f.L/4.4))
        for i in range(n+1):
            a=f.L*i/n; x,y,_=f(a,0,-.12); lathe(k,x,y,g,[(.12,0),(.12,.7),(.08,.78),(.065,.9),(.06,2.2),(.1,2.28),(.06,2.34),(.1,2.62)],12,"rp_iron",merge=True,cap=False)
            for s in(-1,1):
                if 0<a+s*.3<f.L: tube(k,[f(a+s*.06,g+2.1,-.12),f(a+s*.3,g+2.3,-.12),f(a+s*.42,g+2.62,-.12)],[.022]*3,"rp_iron",5); [k.beam(f(a+s*(.2+.08*math.cos(e)),g+2.48+.08*math.sin(e),-.12),f(a+s*(.2+.08*math.cos(e+pi/4)),g+2.48+.08*math.sin(e+pi/4),-.12),.012,"rp_iron",4) for e in np.arange(0,2*pi,pi/4)]
        rbox(k,f,0,f.L,g+2.6,g+2.85,-.2,-.04,"rp_iron")
    hip4(k,B,g+2.9,1.65,.75,fascia="rp_pale")
    # the long low boat store against the bank behind the landing (its look is not documented: plain dark boarding, felt roof)
    B=np.asarray(shapely.geometry.polygon.orient(RAW("171ef").minimum_rotated_rectangle,1.0).exterior.coords)[:4]; B=[tuple(p) for p in B]
    for f in edges(B):
        rbox(k,f,0,f.L,g-.4,g+2.55,-.12,0,"rp_stain"); rbox(k,f,0,f.L,g-.4,g+.2,-.1,.02,"rp_cope")
        if f.L>20 and f.n[0]>0:
            for a in np.arange(3,f.L-2,4.4): rbox(k,f,a-1.3,a+1.3,g+.05,g+2.2,-.1,.03,"rp_stain2"); rbox(k,f,a-.015,a+.015,g+.05,g+2.2,0,.04,"rp_iron"); [rbox(k,f,a+s*1.33-.05,a+s*1.33+.05,g+.05,g+2.3,-.1,.05,"rp_pale") for s in(-1,1)]; rbox(k,f,a-1.4,a+1.4,g+2.2,g+2.3,-.1,.05,"rp_pale")
    hip4(k,B,g+2.65,.9,.35,"rp_iron","rp_iron")
    # stone edge of the landing stage
    q=[(126.0,3337.7),(105.0,3415.2),(99.9,3434.3)]; skirt(k,q,const(LAKE-1.2),const(DZ+.06),"rp_rubble",False,False); W=Polygon(q+off(q,-2.6,False)[::-1]).buffer(0); plane(k,W,const(DZ+.07),"rp_cope",30); skirt(k,off(q,-2.6,False),PZF(-.1),PZF(+.07),"rp_cope",False,True); k.finish(col)
def hull(k,x,y,z,yaw,L,W,H,out,inn,cover=None,oars=True,seats=3,clinker=True,bl=.5):
    """a small open boat lofted from sections; yaw = the way the bow points"""
    c,s=math.cos(yaw),math.sin(yaw); P=lambda a,b,h:(x+a*c-b*s,y+a*s+b*c,z+h); n=12; V=[]; m=7
    for i in range(n+1):
        t=i/n; a=(t-.42)*L; w=W/2*max(.03,(1-max(0,(t-.42)/.58)**2.4))*(1-.22*max(0,(.42-t)/.42)**2); sh=H*(1+.28*max(0,(t-.5)*2)**2+.08*max(0,.4-t)); kz=-.12+.16*max(0,(t-.72)/.28)**2*H/.5
        for j in range(m): u=j/(m-1)*2-1; V.append(P(a,w*math.copysign(abs(u)**.62,u),kz+(sh-kz)*abs(u)**2.6))
    F=[(i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1) for i in range(n) for j in range(m-1)]; o=k.smooth; k.smooth=True; k.add(V,[f[::-1] for f in F],out); k.smooth=o
    c0=np.mean(V,axis=0); V2=[(p[0]+(c0[0]-p[0])*.035,p[1]+(c0[1]-p[1])*.035,p[2]+.012) for p in V]; k.add(V2,F,inn); G=[(i*m,(i+1)*m) for i in range(n)]+[(i*m+m-1,(i+1)*m+m-1) for i in range(n)]; [k.beam(V[a],V[b],.022,inn,4) for a,b in G]
    k.add([V[j] for j in range(m)],[tuple(range(m))],out); k.add([V[j] for j in range(m)],[tuple(range(m))[::-1]],inn)
    for i in range(seats): a=(-.26+.24*i)*L; w=W*(.9 if i else .8)*.5; k.add([P(a-.13,-w,H*.68),P(a+.13,-w,H*.68),P(a+.13,w,H*.68),P(a-.13,w,H*.68)],[(0,1,2,3),(3,2,1,0)],inn)
    k.add([P(-.3*L,-.3*W,.02),P(.25*L,-.3*W,.02),P(.25*L,.3*W,.02),P(-.3*L,.3*W,.02)],[(0,1,2,3)],"rp_pale" if clinker else inn)
    if oars==1:
        for q in(-1,1): k.beam(P(-.32*L,q*.1*W,H*.8),P(.22*L,q*.55*W,H*1.25),.022,"rp_oar",5); k.beam(P(.22*L,q*.55*W,H*1.25),P(.34*L,q*.64*W,H*1.35),.05,"rp_oar",4)
    if oars==2:
        for q in(-1,1): k.beam(P(-.05*L,q*.12*W,H*1.35),P(-.02*L,q*.9*W,H*1.0),.02,"rp_oar",5); k.beam(P(-.02*L,q*.9*W,H*1.0),P(.10*L,q*1.75*W,-.02),.022,"rp_oar",5)
    if cover: ell(k,P(-.02*L,0,H*.95),(L*.33,W*.38,.16),cover,12,6,yaw)
def boats(col):
    k=K("roath_boats"); r=np.random.default_rng(12); Q=LineString([(126.3,3339),(105.2,3416)]); d=np.array([-.264,.9645]); yaw=math.atan2(d[1],d[0]); e=np.array([.9645,.264]); seats=[]
    a=3.0; i=0
    while a<Q.length-3:                                                               # moored two abreast along the landing stage: rowing boats first, then pedalos
        p=np.array(Q.interpolate(a).coords[0])
        if i<9: [hull(k,*(p+e*(1.05+1.95*j)),LAKE-.06,yaw+r.normal(0,.05),4.3,1.5,.48,"rp_boat1" if (i+j)%2 else "rp_boat2","rp_boat2" if (i+j)%2 else "rp_boat1",oars=1) for j in range(2)]; a+=4.8
        else: [hull(k,*(p+e*(1.15+2.2*j)),LAKE-.02,yaw+r.normal(0,.06),3.3,1.75,.55,("rp_ped1","rp_boat3","rp_ped3","rp_ped1")[(i+j)%4],"rp_ped3" if (i+j)%3==0 else "rp_boat3",("rp_ped2","rp_ped3","rp_ped4","rp_ped1")[(i*2+j)%4],False,2,False) for j in range(2)]; a+=3.7
        i+=1
    hull(k,104.6,3424.5,LAKE-.02,yaw+.05,4.4,1.8,.5,"rp_boat3","rp_f6",None,False,2,False); k.bx(105.25,3422.1,LAKE+.2,.35,.5,.7,"rp_iron",yaw)
    for x,y,w,t in((176,3372,1.9,0),(214,3430,-2.6,0),(163,3455,.4,0),(232,3352,2.6,0),(188,3520,1.2,0),(150,3402,2.2,1),(204,3390,-.7,1),(168,3335,.6,1),(222,3500,2.9,1)):
        if t==0: hull(k,x,y,LAKE-.10,w,4.6,1.55,.48,"rp_boat1","rp_boat2",oars=2); seats+=[(x+math.cos(w)*u,y+math.sin(w)*u,LAKE-.66,w+(pi/2 if u<.2 else -pi/2)) for u in(-1.05,.05,1.0)]
        else: hull(k,x,y,LAKE-.04,w,3.0,1.8,.55,("rp_ped1","rp_ped3","rp_ped4")[int(x)%3],"rp_pale",None,False,1,False); seats+=[(x+math.cos(w)*.1-math.sin(w)*u,y+math.sin(w)*.1+math.cos(w)*u,LAKE-.72,w-pi/2) for u in(-.38,.38)]
    for i in range(52): t=i/51; ell(k,(98+t*210,3518+16*math.sin(t*3)+t*14,LAKE+.02),(.14,.14,.12),"rp_f4",8,5)              # float line keeping boats off the islands
    for x,y in((150,3352),(176,3400),(140,3430),(230,3400),(200,3460)): ell(k,(x,y,LAKE+.08),(.28,.28,.26),"rp_f4",12,8)
    k.finish(col); people(seats,"boat",col)
def people(P,tag,col,seed=4):
    import trees as TR
    if not P: return
    P=np.array(P,float); r=np.random.default_rng(seed); w=r.integers(0,len(TR.PEOPLE),len(P))
    for i,n in enumerate(TR.PEOPLE):
        q=P[w==i]
        if len(q): e=np.zeros((len(q),3)); e[:,2]=q[:,3]; TR.instancer(f"roath_{tag}_{n}",TR.PEOPLE[n](),q[:,:3],np.ones((len(q),3))*r.uniform(.94,1.05,(len(q),1)),e,col)
# ================================================================= the botanic garden
def conservatory(col):
    """the glasshouse: brick plinth, steep glazed sides, shallower glazed roof; gabled entrance wing with its painted front"""
    k=K("roath_conservatory"); B=[(204.35,2954.2),(225.1,2954.8),(223.0,3000.4),(203.0,2999.5)]; f0=Fr(B[0],B[1]); g=float(np.min(gz(*np.array(B).T)))+.12; m=[np.array(p) for p in B]
    lat=[(0,.95),(.62,4.25),(3.3,5.55),(9.7,7.15)]; hu=lambda u:float(np.interp(u,*zip(*lat)))       # (in from the side, height) of the glazed section, fitted to the laser survey
    k.prism(off(B,.06),g-.9,g+.95,"rp_brick"); k.prism(off(B,.1),g+.9,g+1.0,"rp_cope"); W=f0.L; L=np.hypot(*(m[3]-m[0])); n=30
    P=lambda s,t,u,h:tuple((m[0]*(1-t)+m[3]*t if s==0 else m[1]*(1-t)+m[2]*t)+((m[1]-m[0])/W if s==0 else (m[0]-m[1])/W)*u)+(g+h,)
    for s in(0,1):
        for (u0,h0),(u1,h1) in zip(lat,lat[1:]):
            k.add([P(s,0,u0,h0),P(s,1,u0,h0),P(s,1,u1,h1),P(s,0,u1,h1)],[(0,1,2,3)] if s else [(3,2,1,0)],"rp_glaze")
            for i in range(n+1): k.beam(P(s,i/n,u0,h0+.02),P(s,i/n,u1,h1+.02),.032 if i%5 else .06,"rp_wframe",4)
        for u,h in lat: k.beam(P(s,0,u,h),P(s,1,u,h),.06,"rp_wframe",4)
        for j,(u,h) in enumerate(((.3,2.55),(1.9,hu(1.9)),(6.5,hu(6.5)))): k.beam(P(s,0,u,h+.02),P(s,1,u,h+.02),.025,"rp_wframe",4)
        for i in range(2,n-1,4): a,b=P(s,i/n,7.6,hu(7.6)+.03),P(s,(i+1.9)/n,7.6,hu(7.6)+.03); c,d=P(s,(i+1.9)/n,6.1,hu(6.1)+.3),P(s,i/n,6.1,hu(6.1)+.3); k.add([a,b,c,d],[(0,1,2,3),(3,2,1,0)],"rp_glaze"); [k.beam(p,q,.03,"rp_wframe",4) for p,q in((a,b),(b,c),(c,d),(d,a))]     # roof vents ajar
    k.beam(P(0,0,9.95,7.23),P(0,1,9.95,7.23),.1,"rp_wframe",6)
    for t,f in((0,Fr(B[0],B[1])),(1,Fr(B[2],B[3]))):                                                                     # glazed ends
        S_=[(u,h) for u,h in lat]+[(W-u,h) for u,h in lat[::-1]]; G=Polygon(S_); rel(k,f,shapely.affinity.translate(G,0,g),-.02,0,"rp_glaze")
        for a in np.arange(1.3,f.L-.3,1.3): h=G.intersection(LineString([(a,0),(a,9)])).bounds; rbox(k,f,a-.03,a+.03,g+.95,g+h[3],-.02,.05,"rp_wframe")
        for h in(2.4,4.25,5.55): q=G.intersection(LineString([(-1,h),(30,h)])).bounds; rbox(k,f,q[0],q[2],g+h-.03,g+h+.03,0,.05,"rp_wframe")
        c=f.L/2; rbox(k,f,c-1.1,c+1.1,g-.1,g+2.4,-.05,.1,"rp_wframe"); rbox(k,f,c-.98,c-.05,g,g+2.25,0,.12,"rp_glaze"); rbox(k,f,c+.05,c+.98,g,g+2.25,0,.12,"rp_glaze")
    # tropical planting seen through the panes
    r=np.random.default_rng(6); I=Polygon(B).buffer(-1.6)
    for i in range(210):
        x,y=r.uniform(I.bounds[0],I.bounds[2]),r.uniform(I.bounds[1],I.bounds[3]); d=I.exterior.distance(Point(x,y))
        if not I.contains(Point(x,y)): continue
        h=min(1.6+d*.42,5.0)*r.uniform(.45,.95); s=r.uniform(.4,1.0); ell(k,(x,y,g+h*.55),(s,s,h*.5),"leaf",7,5,r.uniform(0,3)) if i%3 else palm(k,x,y,g,h,r,6)
    k.prism(off(B,-.3),g-.1,g+.04,"earth")
    # the entrance wing to the west: gable end painted white, with roundel, leaves and flowers
    a,b=(198.4,2971.1),(198.9,2981.5); wd=math.hypot(b[0]-a[0],b[1]-a[1]); F=Fr(b,a); q=[a,(204.7,2971.0),(204.7,2981.6),b]; k.prism(q,g-.9,g+.75,"rp_brick"); e0,e1=2.35,4.6
    c0,c1=(np.array(a)+b)/2,np.array([204.7,2976.3]); T0=(*c0,g+e1); T1=(*c1,g+e1); prof=[(q[0],q[1]),(q[3],q[2])]
    for (u,v),fl in zip(prof,(0,1)):
        o=(np.array(u)-np.array(c0))/np.hypot(*(np.array(u)-c0))*-.35; X=[(*u,g+.75),(*v,g+.75),(v[0]+o[0],v[1]+o[1],g+e0),(u[0]+o[0],u[1]+o[1],g+e0)]; k.add(X,[(0,1,2,3)[::-1] if fl else (0,1,2,3)],"rp_glaze"); Y=[X[3],X[2],T1,T0]; k.add(Y,[(0,1,2,3)[::-1] if fl else (0,1,2,3)],"rp_glaze")
        for t in np.linspace(0,1,7):
            z=lambda A,B_:tuple(np.array(A)*(1-t)+np.array(B_)*t); k.beam(z(X[0],X[1]),z(X[3],X[2]),.035,"rp_wframe",4); k.beam(z(Y[0],Y[1]),z(Y[3],Y[2]),.035,"rp_wframe",4)
        k.beam(X[3],X[2],.05,"rp_wframe",4); k.beam(X[3],T0,.06,"rp_wframe",4); k.beam(X[0],X[3],.06,"rp_wframe",4)
    k.beam(T0,T1,.07,"rp_wframe",5); W2=F.L; G=Polygon([(0,g+.0),(W2,g+0),(W2-.0,g+.75),(W2-.35,g+e0),(W2/2,g+e1),(.35,g+e0),(0,g+.75)]); dr=sbox(W2/2-.95,g,W2/2+.95,g+2.15); rel(k,F,G.difference(dr),-.06,.03,"rp_f4"); rel(k,F,dr,-.06,-.02,"window"); rbox(k,F,W2/2-.03,W2/2+.03,g,g+2.15,-.02,.02,"rp_wframe"); [rbox(k,F,q0,q1,g-.1,g+.35,.0,.05,"rp_brick") for q0,q1 in((0,W2/2-1),(W2/2+1,W2))]
    disc(k,F,W2/2,g+3.25,[(.62,.03),(.62,.06),(.001,.061)],"rp_green",28,False); disc(k,F,W2/2,g+3.25,[(.5,.062),(.5,.07),(.001,.071)],"rp_f4",28,False); [rel(k,F,shapely.affinity.rotate(shapely.affinity.scale(Point(W2/2,g+3.25).buffer(1),.09,.36),an,origin=(W2/2,g+3.25)),0,.08,"rp_ped2") for an in(0,60,120)]
    words(k,F,"Croeso",W2/2+2.6,g+2.45,1.5,"rp_green",.04); words(k,F,"Welcome",W2/2-2.6,g+2.45,1.5,"rp_green",.04)
    for i in range(70):
        s=r.choice([-1,1]); u=W2/2+s*r.uniform(1.15,4.6); z0=g+.36; h=r.uniform(.4,1.25)*(1.15-abs(u-W2/2)/9); lean=r.uniform(-.25,.25); lf=Polygon([(u-.05,z0),(u+.05,z0),(u+lean+.09,z0+h*.6),(u+lean*1.6,z0+h),(u+lean-.07,z0+h*.6)]); rel(k,F,lf.intersection(G),.03,.034+i*.0002,("rp_ped2","rp_green","leaf")[i%3])
        if i%5==0: rel(k,F,Point(u+lean*1.6,z0+h).buffer(.13).intersection(G),.03,.05+i*.0002,("rp_ped3","rp_f2","rp_f1")[i%3])
    # beds, cabbage palm, notice board
    for b_ in find("land_use","flowerbed",(196,2948,216,2966)):
        C=b_.centroid; rr=math.sqrt(b_.area/pi)
        for i,(q0,q1,cs) in enumerate(((0,.45,["rp_f3"]),(.45,.75,["rp_f4","rp_f3"]),(.75,.98,["rp_pur","rp_f5"]))): z=b_.buffer(-rr*(1-q1)-.02).difference(b_.buffer(-rr*(1-q0)) if q0 else Polygon()); blooms(k,z,gz,cs,int(z.area*13),i+3,.22,.07) if z.area>.3 else None
    x,y=200.2,2988.5; palm(k,x,y,float(gz(x,y)),3.2,r,34,2.0,True); x,y=194.6,2968.6; [k.bx(x,y+s,gz(x,y)-.1,.09,.09,2.35,"rp_green") for s in(-.75,.75)]; k.bx(x,y,gz(x,y)+.95,.1,1.42,1.15,"rp_green"); k.bx(x-.06,y,gz(x,y)+1.05,.03,1.25,.9,"rp_f4"); k.bx(x,y,gz(x,y)+2.1,.13,1.5,.22,"rp_green"); k.finish(col)
    k=K("roath_garden_house"); k2=ring("a9a3c",.3); brick_pav(k,k2,float(gz(*np.mean(k2,axis=0))),2.3,1.2,.3,False); q=ring("1032b",.3); brick_pav(k,q,float(gz(*np.mean(q,axis=0))),2.2,.7,.2,False); k.finish(col)
def palm(k,x,y,z,h,r,n=8,L=1.3,trunk=False):
    tube(k,[(x,y,z-.1),(x+.05,y+.04,z+h*.5),(x,y,z+h)],[.17 if trunk else .06,.13 if trunk else .05,.1 if trunk else .04],"rp_bark" if trunk else "leaf",7); tops=[(x,y,z+h)]
    if trunk:
        for a in(.4,2.5,4.4): e=(x+.8*math.cos(a),y+.8*math.sin(a),z+h+.55); tube(k,[(x,y,z+h-.5),((x+e[0])/2,(y+e[1])/2,z+h),e],[.1,.08,.07],"rp_bark",6); tops.append(e)
    for t in tops:
        for i in range(n):
            a=r.uniform(0,2*pi); u=r.uniform(-.7,1.35); d=np.array([math.cos(a)*math.cos(u),math.sin(a)*math.cos(u),math.sin(u)]); s=np.array([-math.sin(a),math.cos(a),0])*.045*L; p=np.array(t); m_=p+d*L*.55; e=p+d*L-np.array([0,0,.22*L]); k.add([p-s*.6,p+s*.6,m_+s,m_-s,e],[(0,1,2,3),(3,2,4),(3,2,1,0),(4,2,3)],"leaf")
def rose_bush(t,g,c):
    """one bush after the photographs: a few thin arching canes, small glossy leaflets with bronze young ones, ruffled blooms well apart, buds and faded heads"""
    U=lambda v:v/(np.linalg.norm(v)+1e-9); V={"rp_leaf1":[],"rp_leaf2":[]}; tips=[]
    def leaflet(p,d,l,m):
        d=U(d); w=U(np.cross(d,U(g.normal(size=3)+np.array([0,0,1.4])))); n=np.cross(w,d); V[m].append((p,p+d*l*.5+w*l*.33+n*l*.07,p+d*l,p+d*l*.5-w*l*.33+n*l*.07))
    def cane(p,d,L,r,deep):
        q=p; m=max(3,int(L/.09)); young=g.random()<.25
        for i in range(m):
            e=q+U(d+g.normal(0,.13,3))*L/m; t.beam(tuple(q),tuple(e),r*(1-.45*i/m),"rp_cane",3); f=(i+1)/m
            if f>.3 or deep:
                for _ in range(2 if f>.5 else 1):                         # a leaf: stalk with five leaflets
                    a=g.uniform(0,2*pi); o=U(np.array([math.cos(a),math.sin(a),g.uniform(-.15,.6)])); s=g.uniform(.05,.085); k="rp_leaf2" if young and f>.7 else "rp_leaf1"
                    for u,b in((.45,-1),(.45,1),(.8,-1),(.8,1),(1.05,0)): x=np.cross(o,[0,0,1.]); leaflet(q+o*s*1.5*u,o*.6+x*b*.9+np.array([0,0,-.15]),s*g.uniform(.75,1.05),k)
            if not deep and i>=m//2 and g.random()<.55: a=g.uniform(0,2*pi); cane(e,U(d+np.array([math.cos(a),math.sin(a),.4])*.7),L*g.uniform(.28,.45),r*.6,True)
            q=e
        tips.append((q,U(d)))
    for i in range(int(g.integers(5,8))): a=2*pi*i/6+g.uniform(-.4,.4); cane(np.array([.04*math.cos(a),.04*math.sin(a),0]),U(np.array([math.cos(a)*g.uniform(.12,.55),math.sin(a)*g.uniform(.12,.55),1])),g.uniform(.42,.8),.0075,False)
    for m,L in V.items():
        if L: A=np.array(L).reshape(-1,3); n=len(L); t.add(A,[f for i in range(n) for f in((4*i,4*i+1,4*i+2),(4*i,4*i+2,4*i+3))],m)
    for p,d in tips:
        h=g.random()
        if h>.72: continue
        x=U(np.cross(d,[.3,.9,.1])); y=np.cross(d,x); size=g.uniform(.040,.058); col=c if h>.05 else "rp_faded"
        if h>.60: t.frustum(*p,p[2]+.03,.010,.004,c,6); continue                 # a bud
        k0=t.smooth; t.smooth=True
        for N,op,l,w in((6,1.15,1.0,.62),(5,.72,.92,.58),(5,.36,.8,.5),(3,.12,.66,.42)):       # rings of cupped petals, open outside and closed at the heart
            a0=g.uniform(0,6)
            for i in range(N):
                a=a0+2*pi*i/N+g.normal(0,.1); o=x*math.cos(a)+y*math.sin(a); b=-x*math.sin(a)+y*math.cos(a); L=size*l*g.uniform(.9,1.1); P=[]
                for v in(0,.4,.75,1.):
                    th=op*(.55+.65*v)+(.35 if v==1. and N>3 else 0); q=p+(d*math.cos(th*.8)+o*math.sin(th*.8))*L*v; W=size*w*math.sin(pi*(.12+.68*v))
                    for u in(-1,0,1): P.append(q+b*W*u-o*W*.35*u*u*math.cos(th)+d*W*.30*u*u*math.sin(th)+g.normal(0,.0016,3))
                t.add(np.array(P),[(3*r+e,3*r+e+1,3*r+e+4,3*r+e+3) for r in range(3) for e in(0,1)],col)
        t.smooth=k0
def roses(col):
    """seventy mapped beds: dark crumbly soil almost level with the lawn and bushes in bloom, one or two varieties to a bed"""
    import trees as TR, bpy
    k=K("roath_rose_beds"); C=["rp_f1","rp_f2","rp_f3","rp_f4","rp_f5","rp_f6"]; r=np.random.default_rng(31); by={(c,v):[] for c in C for v in range(3)}; beds=[g for g in find("land_use","flowerbed",(110,2935,195,3146)) if g.area>4]; clod=[]
    for g in beds:
        for p in polys(g):
            plane(k,p.buffer(-.05),gz,"rp_soil",4,.145); Q=[c[:2] for c in shapely.geometry.polygon.orient(shapely.segmentize(p.buffer(-.05),2.0),1.0).exterior.coords][:-1]; skirt(k,Q,gz,lambda x,y:np.asarray(gz(x,y))+.145,"rp_soil",flip=True)
            # the lawn swells a little towards the bed and is cut off sharply with a half-moon iron
            e=shapely.geometry.polygon.orient(shapely.segmentize(Polygon(p.exterior),1.5),1.0).exterior; a=np.asarray(e.coords)[:-1,:2]; o=shapely.line_interpolate_point(p.buffer(.55).exterior,shapely.line_locate_point(p.buffer(.55).exterior,shapely.points(a))); o=shapely.get_coordinates(o); n=len(a); u=p.buffer(-.05).exterior; b=shapely.get_coordinates(shapely.line_interpolate_point(u,shapely.line_locate_point(u,shapely.points(a)))) if u else a
            if len(b)==n: k.add(np.vstack([np.column_stack([o,np.asarray(gz(*o.T))+.06]),np.column_stack([a,np.asarray(gz(*a.T))+.185]),np.column_stack([b,np.asarray(gz(*b.T))+.12])]),[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],"g_lawn"); k.add(np.vstack([np.column_stack([a,np.asarray(gz(*a.T))+.185]),np.column_stack([b,np.asarray(gz(*b.T))+.12])]),[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],"rp_soil")
            q=p.buffer(-.38)
            if not q.is_empty: x0,y0,x1,y1=q.bounds; X,Y=np.meshgrid(np.arange(x0,x1,.62),np.arange(y0,y1,.62)); m=shapely.contains_xy(q,X,Y); clod+=[(x,y,float(gz(x,y))+.145,r.uniform(0,2*pi),r.uniform(.85,1.15)) for x,y in zip(X[m],Y[m])]
        c=r.choice(6,2,replace=False); q=g.buffer(-.3)
        if q.is_empty: continue
        x0,y0,x1,y1=q.bounds; X,Y=np.meshgrid(np.arange(x0,x1,.66),np.arange(y0,y1,.66)); X=X.ravel()+r.uniform(-.16,.16,X.size); Y=Y.ravel()+r.uniform(-.16,.16,Y.size); m=shapely.contains_xy(q,X,Y); half=r.random()<.35; cx=g.centroid.x
        for x,y in zip(X[m],Y[m]): by[C[int(c[1 if half and x>cx else 0])],int(r.integers(3))].append((x,y,float(gz(x,y))+.13,r.uniform(0,2*pi),r.uniform(.8,1.25)))
    k.finish(col); tmp=bpy.data.collections.new("tmp_roses")
    def scatter(n,t,P): o=t.finish(tmp); P=np.array(P); e=np.zeros((len(P),3)); e[:,2]=P[:,3]; TR.instancer(n,o,P[:,:3],np.column_stack([P[:,4]]*3),e,col)
    for i,((c,v),P) in enumerate(by.items()):
        if P: t=K(f"proto_rose_{c}_{v}"); rose_bush(t,np.random.default_rng(i),c); scatter(f"roath_roses_{c}_{v}",t,P)
    if clod:                                                                      # crumbs of soil and bark
        t=K("proto_clods"); g=np.random.default_rng(9)
        for _ in range(150): s=g.uniform(.006,.024); ell(t,(g.uniform(-.33,.33),g.uniform(-.33,.33),s*.25),(s,s*g.uniform(.6,1.1),s*.7),"rp_soil" if g.random()<.75 else "rp_bark",5,3,g.uniform(0,3))
        scatter("roath_soil",t,clod)
def turf(col):
    """real blades of mown grass on the lawns people walk past: rose garden, conservatory and the way between them"""
    import trees as TR, bpy
    for n,cc in(("rp_blade1",(112,138,58)),("rp_blade2",(142,150,82))): mat(n,cc,.6,0,kind="plain")
    box=sbox(104,2930,222,3214); M=TR.Mask(box); L=shapely.union_all([shapely.make_valid(g) for g in find("land_use","park",(104,2930,222,3214))]).intersection(box); beds=shapely.union_all([g.buffer(-.02) for g in find("land_use","flowerbed",(100,2930,225,3220))]); shapely.prepare(beds); shapely.prepare(L); r=np.random.default_rng(77)
    X,Y=np.meshgrid(np.arange(104,222,.27),np.arange(2930,3214,.27)); P=np.column_stack([X.ravel(),Y.ravel()])+r.uniform(-.08,.08,(X.size,2)); P=P[M.at(P)==0]; P=P[shapely.contains_xy(L,*P.T)]; P=P[~shapely.dwithin(beds,shapely.points(P),.12)]; n=len(P)
    rim=shapely.distance(beds,shapely.points(P)); z=np.asarray(gz(*P.T))+np.maximum(.085,np.interp(rim,[0,.55],[.20,.085])); tmp=bpy.data.collections.new("tmp_turf"); v=r.integers(0,3,n); print("turf",n)
    for q in range(3):
        g=np.random.default_rng(q); t=K(f"proto_turf_{q}")
        for m,c in(("rp_blade1",52),("rp_blade2",16)):
            b=g.uniform(-.17,.17,(c,2)); a=g.uniform(0,2*pi,c); h=g.uniform(.022,.046,c); w=.0022; s=np.column_stack([np.cos(a),np.sin(a)])*w; l=np.column_stack([np.cos(a+1.3),np.sin(a+1.3)])*(h*g.uniform(.1,.8,c))[:,None]
            V=np.stack([np.column_stack([b-s,np.zeros(c)-.01]),np.column_stack([b+s,np.zeros(c)-.01]),np.column_stack([b+s*.8+l*.4,h*.65]),np.column_stack([b-s*.8+l*.4,h*.65]),np.column_stack([b+l,h])],1).reshape(-1,3); t.add(V,[f for i in range(c) for f in((5*i,5*i+1,5*i+2,5*i+3),(5*i+3,5*i+2,5*i+4))],m)
        i=v==q; e=np.zeros((i.sum(),3)); e[:,2]=r.uniform(0,2*pi,i.sum()); TR.instancer(f"roath_turf_{q}",t.finish(tmp),np.column_stack([P[i],z[i]]),np.ones((i.sum(),3))*r.uniform(.85,1.15,(i.sum(),1)),e,col)
def bridges(col):
    """balustraded stone bridge below the lake, green lattice bridge with the city's chevrons, iron bridge by the conservatory; the rocky weir"""
    k=K("roath_brook_bridges"); d=np.array([.913,.407]); n=np.array([-d[1],d[0]]); c=np.array([187.0,3211.45]); Z=lambda x,y:np.maximum(np.asarray(gz(x,y)),19.75)
    A=[c-d*6.6-n*4.6,c+d*6.6-n*4.6,c+d*6.6+n*4.6,c-d*6.6+n*4.6]; z=float(max(gz(*p) for p in A))+.35; k.prism([tuple(p) for p in A],z-.55,z,"rp_stone"); k.prism(off([tuple(p) for p in A],-.55),z,z+.02,"rp_tar")
    for s in(-1,1): q=c+d*s*4.3; k.bx(q[0],q[1],z-2.2,1.0,9.0,2.0,"rp_rubble",math.atan2(d[1],d[0]))                      # abutments
    for f in(Fr(tuple(A[0]),tuple(A[1])),Fr(tuple(A[2]),tuple(A[3]))):
        rbox(k,f,0,f.L,z-.1,z+.22,-.42,.04,"rp_stone"); rbox(k,f,0,f.L,z+.92,z+1.1,-.44,.06,"rp_stone"); X=[0,.33,.67,1]
        for t in X: a=.42+(f.L-.84)*t; rbox(k,f,a-.42,a+.42,z+.2,z+.95,-.44,.06,"rp_stone"); rbox(k,f,a-.28,a+.28,z+.32,z+.84,.05,.08,"rp_stone")
        for t0,t1 in zip(X,X[1:]): a0,a1=.84+(f.L-.84)*t0,(f.L-.84)*t1; [lathe(k,*f(a,0,-.19)[:2],z+.22,[(.09,0),(.09,.06),(.05,.1),(.11,.28),(.1,.36),(.05,.52),(.05,.58),(.09,.63),(.09,.7)],10,"rp_stone",merge=True,cap=False) for a in np.linspace(a0+.22,a1-.22,max(3,round((a1-a0)/.36)))]
    for s in(-1,1):
        for u in(-1,1): p=c+d*s*6.7+n*u*4.4; q=p+d*s*5; bars(k,[tuple(p),tuple(q)],gz,1.1,2.4)
    # green lattice bridge
    R=find("infrastructure","bridge",(203,3152,213,3160)); P=next(g for g in R if g.geom_type=="Polygon"); B=np.asarray(shapely.geometry.polygon.orient(P.minimum_rotated_rectangle,1.0).exterior.coords)[:4]; E=[f for f in edges([tuple(p) for p in B]) if f.L>5]; z=float(max(gz(*p) for p in B))+.22; k.prism([tuple(p) for p in B],z-.4,z,"rp_cope"); k.prism(off([tuple(p) for p in B],-.3),z,z+.02,"rp_tar")
    for f in E:
        rbox(k,f,0,f.L,z-.02,z+.2,-.3,.03,"rp_cope"); n_=4; s=f.L/n_
        for i in range(n_+1): rbox(k,f,max(0,i*s-.05),min(f.L,i*s+.05),z+.2,z+1.2,-.19,-.09,"rp_green")
        for h in(.24,1.1): rbox(k,f,0,f.L,z+h,z+h+.07,-.18,-.1,"rp_green")
        rbox(k,f,0,f.L,z+1.17,z+1.23,-.22,-.05,"rp_teal")
        for i in range(n_):
            q=i*s+.05; w=s-.1; m=max(2,round(w/.36)); w0=w/m
            if i in(1,2): sh=Polygon([(q+w/2-.24,z+1.02),(q+w/2+.24,z+1.02),(q+w/2+.24,z+.6),(q+w/2,z+.36),(q+w/2-.24,z+.6)]); rel(k,f,sh,-.17,-.09,"rp_green"); [rel(k,f,Polygon([(q+w/2-.2,z+h),(q+w/2,z+h+.12),(q+w/2+.2,z+h),(q+w/2+.2,z+h+.09),(q+w/2,z+h+.21),(q+w/2-.2,z+h+.09)]),-.09,-.075,"rp_gold") for h in(.5,.66,.82)]
            for j in range(m):
                for a,b in(((q+j*w0,z+.3),(q+(j+1)*w0,z+1.1)),((q+(j+1)*w0,z+.3),(q+j*w0,z+1.1))): k.beam(f(*a,-.14),f(*b,-.14),.018,"rp_green",4)
                k.beam(f(q+(j+.5)*w0,z+.28,-.13),f(q+(j+.5)*w0,z+.62,-.13),.016,"rp_green",4); [k.beam(f(q+(j+.5)*w0,z+.36,-.13),f(q+(j+.5)*w0+u,z+.55,-.13),.012,"rp_green",4) for u in(-.09,.09)]
    # iron bridge at the south gate: piers with caps, bowed iron railings
    for ln in [g for g in find("infrastructure","bridge",(241,2939,250,2944)) if g.geom_type=="LineString"]:
        a,b=[np.array(c[:2]) for c in np.asarray(ln.coords)[[0,-1]]]; e=(b-a)/np.hypot(*(b-a)); a=a-e*1.0; b=b+e*1.0; m=np.array([-e[1],e[0]]); z=float(max(gz(*a),gz(*b)))+.2; k.prism(shapely.geometry.polygon.orient(Polygon([a-m*1.7,b-m*1.7,b+m*1.7,a+m*1.7]),1.0),z-.4,z+.02,"rp_tar")
        for s in(-1,1):
            p,q=a+m*s*1.7,b+m*s*1.7
            for w in(p,q): k.bx(w[0],w[1],z-.6,.34,.34,2.0,"rp_iron"); k.bx(w[0],w[1],z+1.4,.46,.46,.1,"rp_iron"); k.bx(w[0],w[1],z+1.5,.4,.4,.14,"rp_iron",0,.2,.2)
            N=18; H=lambda t:.95+.22*math.sin(pi*t); Q=lambda t,h:(*(p+(q-p)*t),z+h); [k.beam(Q(i/N,H(i/N)),Q((i+1)/N,H((i+1)/N)),.03,"rp_iron",5) for i in range(N)]; k.beam(Q(0,.12),Q(1,.12),.025,"rp_iron",4); [k.beam(Q(t,.1),Q(t,H(t)),.012,"rp_iron",4) for t in np.linspace(.03,.97,40)]; [k.beam(Q(t,.7),Q(t+.06,H(t+.06)),.01,"rp_iron",4) for t in np.linspace(.03,.9,14)]
    BR=shapely.union_all([RAW("d59f0","water"),RAW("959b6","water")]); av=shapely.union_all([P.buffer(1.5),Polygon([tuple(p) for p in A]).buffer(1.5)]); r=np.random.default_rng(41)       # ferns and low shrubs down the banks
    for p in polys(BR.buffer(.55)):
        for a_ in np.arange(0,p.exterior.length,1.15):
            q=p.exterior.interpolate(a_+r.uniform(-.4,.4))
            if r.random()<.72 and not av.contains(q): SH.append((q.x+r.normal(0,.2),q.y+r.normal(0,.2),float(gz(q.x,q.y))-.35,r.uniform(0,6),r.uniform(.16,.42)))
    # rocks and broken water at the weir just above the green bridge
    g=np.random.default_rng(3); a,b=np.array([202.7,3161.4]),np.array([208.5,3163.2]); dn=np.array([.29,-.957]); w=float(gz(205.6,3162))-.9
    for i in range(46): t=g.uniform(.02,.98); u=g.uniform(-.3,3.6); p=a+(b-a)*t+dn*u; s=g.uniform(.22,.55); rock(k,p[0],p[1],w-.25,s,s*g.uniform(.8,1.3)*(1.0 if u<1.2 else .7),"rp_rock",int(g.integers(9999)),1.3,.9,g.uniform(0,3))
    for t0 in(.12,.36,.6,.83):
        p=a+(b-a)*t0; e=(b-a)/np.hypot(*(b-a)); V=[(*(p-e*.55),w+.34),(*(p+e*.55),w+.34),(*(p+e*.62+dn*.5),w+.22),(*(p-e*.62+dn*.5),w+.22),(*(p+e*.75+dn*1.0),w+.03),(*(p-e*.75+dn*1.0),w+.03),(*(p+e*1.0+dn*1.7),w+.02),(*(p-e*1.0+dn*1.7),w+.02)]; k.add(V,[(3,2,1,0),(5,4,2,3),(7,6,4,5)],"rp_falls")
    k.finish(col)
PINES=((79,3462),(83,3478),(78,3490),(88,3500),(84,3515),(95,3522),(90,3535),(101,3545)); WILLOWS=((89,3484),(300,3392),(304,3466))      # seen in photographs; city/trees.py gives the nearest surveyed tree this species
def trees(col): pass                                                  # every tree comes from the laser survey, see build_trees.py
def furniture(col):
    """mapped fences, benches, playground, notice boards, bins; people and birds"""
    k=K("roath_fences"); H=hole(); W=shapely.union_all([g for r,g in rows("water") if g.area>30]); seen=[]
    for r,g in rows("infrastructure"):
        if r["class"]!="fence" or g.geom_type!="LineString" or g.distance(sbox(90,2935,300,3500))>0: continue
        c=g.centroid
        if c.x<106 and c.y<3075 or g.intersection(H.buffer(.5)).length>g.length*.6: continue
        if RAW("00b28").buffer(1.5).contains(g) or g.length<4: continue
        for p in [q for q in shapely.get_parts(g.simplify(.25).difference(H.buffer(.6)))]:
            q=[c_[:2] for c_ in p.coords]
            if len(q)<2 or p.length<2: continue
            (bars if g.length>200 or c.y>3300 and c.x<106 else estate)(k,q,gz,1.15 if g.length>200 else 1.05)
    k.finish(col)
    k=K("roath_benches"); pth=shapely.union_all([g for r,g in rows("segment") if r.get("class") in("footway","path","pedestrian")])
    for r,g in rows("infrastructure"):
        if r["class"]=="bench" and g.geom_type=="Point" and not H.contains(g) and not RAW("00b28").buffer(.6).contains(g):
            p=shapely.ops.nearest_points(pth,g)[0]; d=(p.x-g.x,p.y-g.y); L=math.hypot(*d); garden=g.y<3200 and g.y>2930; yaw=math.atan2(d[1],d[0]) if L>.3 else 0.
            bench(k,g.x,g.y,yaw,"rp_wood" if garden else "rp_green",1.8,"rp_wood" if garden else "rp_iron",float(gz(g.x,g.y))+.12)
    k.finish(col); k=K("roath_playground")
    for x,y,yaw in((252.2,3228.5,.4),(255.5,3237.5,1.2)):                                                                      # swings
        z=float(gz(x,y))+.15; d=np.array([math.cos(yaw),math.sin(yaw)]); n=np.array([-d[1],d[0]]); k.beam((*(np.array([x,y])-d*2),z+2.3),(*(np.array([x,y])+d*2),z+2.3),.05,"rp_ped1",8)
        for s in(-2,2): [k.beam((*(np.array([x,y])+d*s),z+2.3),(*(np.array([x,y])+d*s*1.08+n*u),z-.1),.045,"rp_ped4",8) for u in(-.9,.9)]
        for s in(-.95,.95): p=np.array([x,y])+d*s; [k.beam((*(p+d*u),z+2.28),(*(p+d*u),z+.5),.008,"rp_mesh",3) for u in(-.2,.2)]; k.bx(p[0],p[1],z+.46,.46,.2,.05,"rp_iron",yaw)
    x,y=257.0,3246.5; z=float(gz(x,y))+.15                                                                                       # tower with slide and climbing net
    for i in(-.8,.8):
        for j in(-.8,.8): k.frustum(x+i,y+j,z-.1,z+3.1,.05,.05,"rp_ped4",8)
    k.bx(x,y,z+1.45,1.7,1.7,.08,"rp_ped3"); [k.bx(x+a,y+b,z+1.55,l,w,.75,m) for a,b,l,w,m in((-.82,0,.04,1.6,"rp_ped1"),(0,.82,1.6,.04,"rp_ped2"))]; k.add([(x-1.1,y-1.1,z+3.0),(x+1.1,y-1.1,z+3.0),(x+1.1,y+1.1,z+3.0),(x-1.1,y+1.1,z+3.0),(x,y,z+4.0)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(3,2,1,0)],"rp_ped1")
    for i in range(10): t0,t1=i/10,(i+1)/10; h=lambda t:1.5*(1-t)**1.15+.25; k.add([(x-.3,y-.85-3.2*t0,z+h(t0)),(x+.3,y-.85-3.2*t0,z+h(t0)),(x+.3,y-.85-3.2*t1,z+h(t1)),(x-.3,y-.85-3.2*t1,z+h(t1))],[(0,1,2,3),(3,2,1,0)],"rp_ped3"); [k.beam((x+s*.31,y-.85-3.2*t0,z+h(t0)+.12),(x+s*.31,y-.85-3.2*t1,z+h(t1)+.12),.05,"rp_ped1",5) for s in(-1,1)]
    for i in range(7): k.beam((x+.85+.13*i,y-.7,z+1.5-.21*i),(x+.85+.13*i,y+.7,z+1.5-.21*i),.02,"rp_ped2",5)
    x,y=247.8,3258; z=float(gz(x,y))+.15; k.frustum(x,y,z+.12,z+.2,1.2,1.2,"rp_ped2",24); k.frustum(x,y,z-.1,z+.9,.07,.07,"rp_ped3",8); [tube(k,[(x+.15*math.cos(a),y+.15*math.sin(a),z+.85),(x+.9*math.cos(a),y+.9*math.sin(a),z+.85),(x+1.1*math.cos(a),y+1.1*math.sin(a),z+.2)],[.025]*3,"rp_ped3",5) for a in np.arange(0,2*pi,pi/3)]
    for x,y,m in((250,3236,"rp_ped1"),(244.5,3261.5,"rp_ped4"),(253.5,3254.5,"rp_ped2")): z=float(gz(x,y))+.12; k.frustum(x,y,z,z+.4,.1,.1,"rp_iron",8); ell(k,(x,y,z+.62),(.42,.15,.2),m,10,6,x); ell(k,(x+.32*math.cos(x),y+.32*math.sin(x),z+.9),(.17,.12,.16),m,8,6,x)
    c=find("infrastructure","artwork",(250,3205,260,3220))
    if c: plane(k,c[0].buffer(.0) if c[0].area else c[0].convex_hull,gz,"rp_ped4",3,.28); plane(k,(c[0].convex_hull).buffer(-.5),gz,"rp_f4",3,.295); plane(k,(c[0].convex_hull).buffer(-.85),gz,"rp_ped2",3,.31)
    k.finish(col)
def swan(name,scale=1.0,body="rp_f4",neck=True,beak="rp_f6"):
    t=K("proto_"+name); s=scale; ell(t,(0,0,.1*s),(.19*s,.42*s,.19*s),body,12,8); ell(t,(-.09*s,-.06*s,.2*s),(.1*s,.34*s,.13*s),body,8,6); ell(t,(.09*s,-.06*s,.2*s),(.1*s,.34*s,.13*s),body,8,6); t.add([(-.09*s,-.36*s,.2*s),(.09*s,-.36*s,.2*s),(0,-.62*s,.24*s),(0,-.4*s,.1*s)],[(0,1,2),(1,3,2),(3,0,2)],body)
    if neck: tube(t,[(0,.34*s,.14*s),(0,.50*s,.32*s),(0,.44*s,.55*s),(0,.38*s,.70*s),(0,.44*s,.80*s),(0,.52*s,.80*s)],[.085*s,.055*s,.042*s,.04*s,.045*s,.04*s],body,8); ell(t,(0,.53*s,.79*s),(.045*s,.075*s,.05*s),body,8,6); t.beam((0,.58*s,.78*s),(0,.72*s,.73*s),.02*s,beak,5); ell(t,(0,.6*s,.80*s),(.018*s,.02*s,.02*s),"rp_iron",6,4)
    else: tube(t,[(0,.3*s,.2*s),(0,.38*s,.36*s),(0,.44*s,.42*s)],[.08*s,.055*s,.05*s],body if body!="rp_duck" else "rp_ped2",7); ell(t,(0,.45*s,.43*s),(.055*s,.08*s,.06*s),body if body!="rp_duck" else "rp_green",8,6); t.beam((0,.5*s,.42*s),(0,.62*s,.4*s),.022*s,beak,5)
    return t
def birds(col):
    import trees as TR, bpy
    r=np.random.default_rng(77); lake=RAW("4bf8e","water").buffer(-1.5).difference(hole()).difference(Point(208.75,3306.9).buffer(4)); tmp=bpy.data.collections.new("tmp_birds"); D={}
    def scatter(C,n,sd,land=False):
        P=[]
        while len(P)<n:
            c=C[int(r.integers(len(C)))]; x,y=c[0]+r.normal(0,sd),c[1]+r.normal(0,sd); p=Point(x,y)
            if lake.contains(p)!=land and not (land and (RAW("4bf8e","water").buffer(1).contains(p))): P.append((x,y,(float(gz(x,y))+.12 if land else LAKE-.03),r.uniform(0,2*pi)))
        return P
    D["swan"]=(swan("swan"),scatter([(150,3318),(132,3352),(180,3318),(122,3380),(160,3345),(92,3480),(200,3330)],26,9)); D["cygnet"]=(swan("cygnet",.62,"rp_mesh",True,"rp_iron"),scatter([(171,3322)],5,1.6)); D["gull"]=(swan("gull",.42,"rp_f4",False,"rp_f3"),scatter([(170,3315),(210,3325),(150,3330),(240,3340)],70,14))
    D["duck"]=(swan("duck",.5,"rp_duck",False,"rp_f3"),scatter([(150,3312),(128,3345),(240,3310),(290,3400),(100,3460)],60,8)); D["goose"]=(swan("goose",.85,"rp_goose",False,"rp_f6"),scatter([(84,3462),(90,3478),(296,3440)],26,5,True)); D["goosew"]=(swan("goosew",.85,"rp_goose",False,"rp_f6"),scatter([(100,3475),(280,3420)],18,8))
    for n,(t,P) in D.items(): o=t.finish(tmp); P=np.array(P); e=np.zeros((len(P),3)); e[:,2]=P[:,3]; TR.instancer("roath_"+n,o,P[:,:3],r.uniform(.9,1.08,(len(P),1))*np.ones((1,3)),e,col)
    P=[]                                                                                                                           # visitors: strolling the promenade, by the café, in the rose garden, on the deck
    for i in range(46): x=r.uniform(146,262); y=np.interp(x,[143,258],[3283.4,3287.2])+r.uniform(.4,5); P.append((x,y,PZ,(pi/2 if r.random()<.5 else -pi/2)+r.normal(0,.3)))
    PL=shapely.union_all([g.buffer(.7) for g in find("land_use","flowerbed",(144,3280,262,3292))]+[g.buffer(.8) for g in find("infrastructure","bench",(137,3281,276,3300))]); P=[p for p in P if not PL.contains(Point(p[:2]))]
    P+=[(x,y,float(pz(x)),r.uniform(0,6.28)) for x,y in((130,3284),(126,3286.5),(133.4,3283),(122,3282),(118,3285),(141,3283.2),(145.2,3285.5),(268,3288),(272,3290))]
    pth=[g for rr,g in rows("segment") if rr.get("class") in("footway","path") and g.intersects(sbox(100,2950,285,3270)) and g.length>20]
    for i in range(70):
        g=pth[int(r.integers(len(pth)))]; a=r.uniform(1,g.length-1); p,q=g.interpolate(a),g.interpolate(a+.5)
        if sbox(100,2950,285,3270).contains(p) and not hole().contains(p): P.append((p.x+r.uniform(-.5,.5),p.y+r.uniform(-.5,.5),float(gz(p.x,p.y))+.24,math.atan2(q.y-p.y,q.x-p.x)-pi/2+(pi if r.random()<.5 else 0)))
    beds=shapely.union_all([g.buffer(.5) for g in find("land_use","flowerbed",(110,2935,195,3146))]); n=0
    while n<16:
        x,y=r.uniform(135,185),r.uniform(3000,3115)
        if not beds.contains(Point(x,y)): P.append((x,y,float(gz(x,y))+.1,r.uniform(0,6.28))); n+=1
    d=RAW("00b28").buffer(-1.2); n=0
    while n<9:
        x,y=r.uniform(108,125),r.uniform(3335,3380)
        if d.contains(Point(x,y)): P.append((x,y,DZ+2.95,r.uniform(0,6.28))); n+=1
    people(P,"walk",col,9)
PARTS=dict(scott=scott,dam=dam,spillway=spillway,cafe=cafe,deck=deck,boathouse=boathouse,boats=boats,conservatory=conservatory,roses=roses,turf=turf,bridges=bridges,trees=trees,furniture=furniture,birds=birds)
def falls_mat():
    """broken white water: bright streaks over dark, finely divided across the fall"""
    import bpy
    if "rp_falls" in bpy.data.materials: return
    m=mat("rp_falls",(206,216,220),.3,0,kind="plain"); N,L=m.node_tree.nodes,m.node_tree.links; b=next(x for x in N if x.type=="BSDF_PRINCIPLED"); g=N.new("ShaderNodeNewGeometry"); s=N.new("ShaderNodeVectorMath"); s.operation="MULTIPLY"; s.inputs[1].default_value=(1,1,.18)
    n=N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=9; n.inputs["Detail"].default_value=5; r=N.new("ShaderNodeValToRGB"); e=r.color_ramp.elements; e[0].position=.36; e[0].color=(.035,.045,.04,1); e[1].position=.62; e[1].color=(.66,.70,.71,1)
    L.new(g.outputs["Position"],s.inputs[0]); L.new(s.outputs[0],n.inputs["Vector"]); L.new(n.outputs[0],r.inputs[0]); L.new(r.outputs[0],b.inputs["Base Color"])
def prep():
    mats(); sys.path.insert(0,ROOT+"/city"); import ground as GR
    import bpy
    for n,src in(("g_lawn_","g_lawn"),):
        if n not in bpy.data.materials: m=GR.gm(src).copy(); m.name=n
    falls_mat(); mat("rp_ivy",(62,82,40),.9,0,kind="leaf"); mat("rp_glaze",(206,218,214),.25,0,kind="glass")
def build(col):
    prep(); only=os.environ.get("RP_ONLY"); [f(col) for n,f in PARTS.items() if not only or n in only.split(",")]; flush(col)
if __name__=="__main__":
    I=[]
    for i in IDS:
        p=RAW(i); r=[b["id"] for b in table("building") if b["id"].startswith(i) and geom_xy(b["geometry"]).centroid.distance(p.centroid)<3]; I+=r; print(i,r,round(p.area))
    h=[[round(a,2),round(b,2)] for a,b in np.asarray(hole().exterior.coords)[:-1,:2]]
    isl=[[round(a,2),round(b,2)] for a,b in np.asarray(islet().exterior.coords)[:-1,:2]]
    json.dump({"exclude_ids":sorted(set(I)),"ground_holes_xy":[h,isl],"water_holes_xy":[h,isl],"grass_woods_xy":[[[round(a,1),round(b,1)] for a,b in np.asarray(RAW("ede05","land_use").simplify(1).exterior.coords)[:-1,:2]]],"tree_species_xy":[[x,y,"pine"] for x,y in PINES]+[[x,y,"willow"] for x,y in WILLOWS]+[[float(np.interp(y,[3285,3330,3360,3390,3420,3445],[108,103,97,90,83,81])),float(y),("plane","lime","sycamore")[int(y)%3]] for y in range(3300,3440,8)]},open(os.path.splitext(os.path.abspath(__file__))[0]+".json","w"),indent=0)
