"""Norwegian Church Arts Centre, Cardiff Bay (1868 seamen's mission, rebuilt on this site 1992).
Plan, position and bearing: OSM footprint. White shiplap boarding, black window frames, black sheet-steel roof, tower with octagonal broach
spire at the south-west corner, rose window in each nave gable (after the Cadw list entry). Heights are estimates from proportion."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
ID="90ab6e5d-7d6f-473b-9bc3-59f256c46f6c"
B0=np.array([1104.2,-1732.9]); _t=math.atan2(8.3,14.5); EA=np.array([math.cos(_t),math.sin(_t)]); EB=np.array([EA[1],-EA[0]])   # a: ENE along the nave, b: SSE
def W(a,b): return B0+a*EA+b*EB
G=9.05; FL=G+.45                                  # terrace level = floor level
# heights above FL
NE,NR=3.75,8.75; XE,XR=3.15,7.15; TE,TS=8.7,13.3   # nave eave/ridge, extension eave/ridge, tower eave, spire tip
NL,NW=16.7,7.3; TA0,TA1,TB1=.38,3.2,10.8; XA0,XA1,XB=2.95,13.55,16.68

class Pl:
    """flat working plane: pt(s,t,o) = origin + s*e1 + t*e2 + o*normal; polygons CCW in (s,t) face the normal"""
    def __init__(s,o,e1,e2): s.o=np.array(o,float); s.e1=np.array(e1,float); s.e2=np.array(e2,float); s.n=np.cross(s.e1,s.e2)
    def pt(s,a,b,c=0.0): return s.o+a*s.e1+b*s.e2+c*s.n
    def slab(s,mb,poly,d0,d1,m,side=None,back=False):
        for p in polys(poly):
            if p.area<1e-6: continue
            v,t=earcut(p); mb.add([s.pt(x,y,d1) for x,y in v],t,m)
            if back: mb.add([s.pt(x,y,d0) for x,y in v],t[:,::-1],side or m)
            p=shapely.geometry.polygon.orient(p,1.0)
            for r in [p.exterior,*p.interiors]:
                a=np.asarray(r.coords)[:-1]; n=len(a)
                mb.add([s.pt(x,y,d0) for x,y in a]+[s.pt(x,y,d1) for x,y in a],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],side or m)
    def boards(s,mb,poly,m,zw,h=.15,lip=.024):
        """overlapping horizontal boards; zw = world height of t=0, so courses line up all round the building"""
        x0,y0,x1,y1=poly.bounds; k=math.floor((y0+zw)/h)*h-zw
        while k<y1:
            for p in polys(poly.intersection(sbox(x0-1,k,x1+1,k+h))):
                if p.area<1e-5: continue
                f=lambda y:lip*(1-(y-k)/h)+.003
                v,t=earcut(p); mb.add([s.pt(x,y,f(y)) for x,y in v],t,m)
                a=np.asarray(shapely.geometry.polygon.orient(p,1.0).exterior.coords)
                for (xa,ya),(xb,yb) in zip(a[:-1],a[1:]):
                    if abs(ya-k)<1e-6 and abs(yb-k)<1e-6: mb.quad(s.pt(xa,ya,0),s.pt(xb,yb,0),s.pt(xb,yb,f(k)),s.pt(xa,ya,f(k)),m)
            k+=h
def wall(a0,b0,a1,b1,out,z=FL):
    p,q=W(a0,b0),W(a1,b1); d=(q-p)/np.linalg.norm(q-p); o=out[0]*EA+out[1]*EB
    if d[1]*o[0]-d[0]*o[1]<0: p,q=q,p; d=-d
    w=Pl((*p,z),(*d,0),(0,0,1)); w.L=float(np.linalg.norm(q-p)); return w
def arch(cx,z,w,h,k=1.0,n=9):
    """pointed (two-centred) arch outline, w wide, h to the point"""
    r=w*k; c=r-w/2; rise=math.sqrt(max(r*r-c*c,1e-6)); sp=z+h-rise
    a0=math.atan2(rise,c); L=[(cx+c-r*math.cos(t),sp+r*math.sin(t)) for t in np.linspace(0,a0,n)]; R=[(2*cx-x,y) for x,y in L[::-1][1:]]
    return Polygon([(cx-w/2,z)]+L+R+[(cx+w/2,z)]).buffer(0)
def gothic(mb,pl,cx,z,w,h,lights=2,louvre=False,sill=True,blk="church_black"):
    """black-framed pointed window: architrave, mullions, Y-tracery, glass set back"""
    out=arch(cx,z,w,h); f=.075; inn=out.buffer(-f,join_style=2); L=[]
    if lights==1: L=[inn]
    else:
        lw=(w-2*f-(lights-1)*.06)/lights; hh=h*.80
        for i in range(lights): L.append(arch(cx-w/2+f+lw/2+i*(lw+.06),z+f,lw,hh,1.05).intersection(inn))
        rest=inn-shapely.union_all(L).buffer(.055,join_style=2)
        L+=[q for q in polys(rest) if q.area>.012 and q.centroid.y>z+h*.5]
    lit=shapely.union_all(L)
    pl.slab(mb,out.buffer(.085,join_style=2)-out,0,.045,blk)            # architrave
    pl.slab(mb,out-lit,-.13,-.02,blk)                                     # frame and tracery
    pl.slab(mb,out-out.buffer(-.004),-.13,.02,blk)
    for q in L:
        if louvre:
            y0,y1=q.bounds[1],q.bounds[3]; k=y0
            while k<y1:
                for p in polys(q.intersection(sbox(q.bounds[0],k,q.bounds[2],k+.13))):
                    x0,_,x1,yt=p.bounds; mb.quad(pl.pt(x0,k,-.02),pl.pt(x1,k,-.02),pl.pt(x1,yt,-.12),pl.pt(x0,yt,-.12),blk)
                k+=.12
            continue
        v,t=earcut(q); mb.add([pl.pt(x,y,-.10) for x,y in v],t,"window")
        if lights<3 and q.area>.3:                                    # glazing bars
            x0,y0,x1,y1=q.bounds
            for y in np.arange(y0+.42,y1-.35,.42): pl.slab(mb,sbox(x0,y-.011,x1,y+.011).intersection(q),-.10,-.075,blk)
    if sill: pl.slab(mb,sbox(cx-w/2-.13,z-.09,cx+w/2+.13,z-.005),0,.09,blk)
    return out.buffer(.002)
def circle(cx,cy,r,n=20): return Polygon([(cx+r*math.cos(2*math.pi*i/n),cy+r*math.sin(2*math.pi*i/n)) for i in range(n)])
def rose(mb,pl,cx,z,R=.88):
    """seven circles in a round timber frame"""
    out=circle(cx,z,R,40); r=R*.285; ho=[circle(cx,z,r)]+[circle(cx+R*.62*math.cos(math.pi/2+k*math.pi/3),z+R*.62*math.sin(math.pi/2+k*math.pi/3),r) for k in range(6)]
    pl.slab(mb,circle(cx,z,R+.1,40)-out,0,.055,"church_black"); pl.slab(mb,out-shapely.union_all(ho),-.12,-.01,"church_black")
    for q in ho: v,t=earcut(q); mb.add([pl.pt(x,y,-.09) for x,y in v],t,"window")
    return out
def lettering(mb,pl,txt,cx,z,size,m,depth=.025):
    import bpy
    cu=bpy.data.curves.new("txt","FONT"); cu.body=txt; cu.size=size; cu.align_x="CENTER"; cu.resolution_u=3; o=bpy.data.objects.new("txt",cu)
    bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    V=[tuple(v.co[:2]) for v in me.vertices]; fs=[tuple(p.vertices) for p in me.polygons]
    mb.add([pl.pt(cx+x,z+y,.03+depth) for x,y in V],fs,m)
    bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bpy.data.curves.remove(cu)

def roof(mb,p,q,top,poly=None,th=.09,seam=.42,m="church_roof"):
    """sheet-steel slope. p,q = eave ends (3D, outside on the right), top = any point on the slope above; poly in (s along eave, t up slope)"""
    p,q,top=map(lambda v:np.array(v,float),(p,q,top)); L=np.linalg.norm(q-p); e1=(q-p)/L; u=top-p; u=u-e1*(u@e1); H=np.linalg.norm(u); pl=Pl(p,e1,u/H)
    if poly is None: poly=sbox(0,0,L,H)
    pl.slab(mb,poly,-th,0,m,back=True); x0,y0,x1,y1=poly.bounds
    for x in np.arange(x0+seam/2,x1,seam):
        g=shapely.intersection(LineString([(x,y0-1),(x,y1+1)]),poly)
        for l in ([g] if g.geom_type=="LineString" else getattr(g,"geoms",[])):
            if l.length>.05: a,b=l.coords[0],l.coords[-1]; pl.slab(mb,sbox(x-.014,min(a[1],b[1]),x+.014,max(a[1],b[1])),0,.032,m)
    return pl
P3=lambda a,b,z:(*W(a,b),FL+z)
def ridge(mb,p,q): mb.beam(p,q,.075,"church_roof",8)
def gutter(mb,p,q): mb.beam(p,q,.058,"church_black",8)
def pipe(mb,a,b,z,da=0,db=0):
    x=W(a,b); y=W(a+da,b+db); mb.beam((*y,FL+z),(*x,FL+z-.35),.036,"church_black",8); mb.beam((*x,FL+z-.35),(*x,FL-.35),.036,"church_black",8)
def barge(mb,pl,pts,drop=.26,out=.03):
    """bargeboard with a cut lower edge along a verge polyline (s,t) in the gable's plane"""
    for (x0,y0),(x1,y1) in zip(pts[:-1],pts[1:]):
        n=max(2,int(math.hypot(x1-x0,y1-y0)/.24)); L=[(x0+(x1-x0)*i/n,y0+(y1-y0)*i/n) for i in range(n+1)]; low=[]
        for i in range(n):
            (xa,ya),(xb,yb)=L[i],L[i+1]; xm,ym=(xa+xb)/2,(ya+yb)/2
            low+=[(xa,ya-drop),(xa*.7+xm*.3,ya*.7+ym*.3-drop-.055),(xm,ym-drop-.075),(xb*.7+xm*.3,yb*.7+ym*.3-drop-.055)]
        pl.slab(mb,Polygon(L+[(x1,y1-drop)]+low[::-1]).buffer(0),out,out+.045,"church_trim",back=True)

def build(col):
    mat("church_black",(34,35,37),.45,.1); mat("church_roof",(43,45,49),.42,.35); mat("church_boards",(232,231,224),.6,0,kind="render"); mat("church_deckwood",(134,112,88),.85,0,kind="plain"); mat("church_trim",(232,232,226),.55,0,kind="plain"); mat("church_brick",(96,74,64),.9,0,kind="brick")
    wd="church_boards"; mb=MB("norwegian_walls"); rf=MB("norwegian_roof"); tr=MB("norwegian_joinery"); ex=MB("norwegian_terrace")
    zw=FL
    # ---- plinth
    nave=Polygon([W(0,0),W(NL,0),W(NL,NW),W(0,NW)]); tower=Polygon([W(TA0,NW-.5),W(TA1,NW-.5),W(TA1,TB1),W(TA0,TB1)])
    XP=[(XA0,NW-.5),(XA0,14.85),(5.06,XB),(11.56,XB),(XA1,15.2),(XA1,NW-.5)]; ext=Polygon([W(*p) for p in XP]); allp=shapely.union_all([p.buffer(0) for p in(nave,tower,ext)])
    mb.walls(allp.buffer(.03,join_style=2),G-1,FL+.04,"church_brick"); mb.flat(allp.buffer(.03,join_style=2),FL+.04,"concrete")
    corner=lambda a,b,z0,z1,s=.13: tr.box(*W(a,b),FL+z0,s*2,s*2,z1-z0,"church_trim",_t)
    # ---- nave gables
    for a,out,txt in((0,(-1,0),("NORWEGIAN CHURCH","ARTS CENTRE")),(NL,(1,0),("EGLWYS NORWYAIDD","CANOLFAN GELFYDDYDAU"))):
        pl=wall(a,0,a,NW,out); L=pl.L; c=L/2; g=Polygon([(0,0),(L,0),(L,NE),(c,NR),(0,NE)]); ho=[]
        west=a==0
        for x in((c-1.85,c,c+1.85) if west else (c-1.9,c+1.9)): ho.append(gothic(tr,pl,x,.85,1.05,2.35))
        if not west:                                                       # east door
            o=arch(c,0.0,1.25,2.75); pl.slab(tr,o.buffer(.09,join_style=2)-o,0,.05,"church_black"); pl.slab(tr,o-o.buffer(-.08),-.12,.0,"church_black"); pl.slab(tr,o.buffer(-.08),-.12,-.07,"church_black"); ho.append(o)
            for x in np.arange(c-.5,c+.51,.125): pl.slab(tr,sbox(x-.006,.1,x+.006,1.9).intersection(o.buffer(-.1)),-.07,-.055,"black_metal")
            for s in(-1,1):
                for q in polys(arch(c,1.98,1.02,.60,.8).intersection(sbox(c+(.04 if s>0 else -2),0,c+(2 if s>0 else -.04),9))): v,t=earcut(q); tr.add([pl.pt(x,y,-.06) for x,y in v],t,"window")
        ho.append(rose(tr,pl,c,5.75)); pl.boards(mb,g-shapely.union_all(ho),wd,zw)
        lettering(tr,pl,txt[0],c,4.28,.40 if west else .38,"church_black"); lettering(tr,pl,txt[1],c,3.78,.40 if west else .30,"church_black")
        # verge: bargeboards, apex post
        s0,s1=-.42,L+.42; k=(NR-NE)/(L/2); ex_=.42*k; bp=Pl(pl.pt(0,0,.42),pl.e1,pl.e2)
        barge(tr,bp,[(s0,NE-ex_+.02),(c,NR+.02)]); barge(tr,bp,[(c,NR+.02),(s1,NE-ex_+.02)])
        bp.slab(tr,sbox(c-.055,NR-1.15,c+.055,NR+.55),.02,.10,"church_trim",back=True); hw=.95/k; bp.slab(tr,sbox(c-hw,NR-1.02,c+hw,NR-.90),.03,.08,"church_trim",back=True)
    # ---- nave long walls
    kN=(NR-NE)/(NW/2); ov=.42
    pl=wall(0,0,NL,0,(0,-1)); ho=[gothic(tr,pl,x,.85,1.05,2.35) for x in np.linspace(1.9,NL-1.9,6)]; pl.boards(mb,sbox(0,0,NL,NE)-shapely.union_all(ho),wd,zw)
    pl=wall(XA1,NW,NL,NW,(0,1)); h=gothic(tr,pl,pl.L/2,.85,1.05,2.35); pl.boards(mb,sbox(0,0,pl.L,NE)-h,wd,zw)
    pl=wall(0,NW,TA0,NW,(0,1)); pl.boards(mb,sbox(0,0,pl.L,NE),wd,zw)
    for a,b in((0,0),(NL,0),(NL,NW),(0,NW)): corner(a,b,0,NE-.12)
    # nave roof
    ez=NE-ov*kN+.10; rz=NR+.10
    roof(rf,P3(NL+ov,-ov,ez),P3(-ov,-ov,ez),P3(NL+ov,NW/2,rz)); roof(rf,P3(-ov,NW+ov,ez),P3(NL+ov,NW+ov,ez),P3(-ov,NW/2,rz)); ridge(rf,P3(-ov,NW/2,rz),P3(NL+ov,NW/2,rz))
    gutter(rf,P3(-ov,-ov-.05,ez-.04),P3(NL+ov,-ov-.05,ez-.04)); gutter(rf,P3(XA1+.3,NW+ov+.05,ez-.04),P3(NL+ov,NW+ov+.05,ez-.04))
    pipe(rf,.35,-.07,ez-.05,0,-ov+.02); pipe(rf,NL-.35,-.07,ez-.05,0,-ov+.02); pipe(rf,NL-.3,NW+.07,ez-.05,0,ov-.02)
    # ---- south extension with canted end, roof ridge runs into the nave slope
    ring=[(XA0,TB1),(XA0,14.85),(5.06,XB),(11.56,XB),(XA1,15.2),(XA1,NW)]; mid=(XA0+XA1)/2
    outs=[(-1,0),(-.75,.66),(0,1),(.6,.8),(1,0)]
    for i,(p,q) in enumerate(zip(ring[:-1],ring[1:])):
        pl=wall(*p,*q,outs[i]); L=pl.L; ho=[]
        xs={0:[L*.5],2:[1.0,L-1.0],4:[1.2,3.1,5.0,6.8]}.get(i,[L/2])
        for x in xs: ho.append(gothic(tr,pl,x,.75,1.02 if i!=3 else .95,2.15))
        if i==2:                                                           # glazed cafe doors to the terrace
            o=sbox(L/2-1.25,0,L/2+1.25,2.55); pl.slab(tr,o.buffer(.09,join_style=2)-o,0,.05,"church_black"); ho.append(o)
            g=[sbox(L/2-1.17+j*.61,.25,L/2-1.17+j*.61+.52,2.05) for j in range(4)]+[sbox(L/2-1.17+j*.61,2.13,L/2-1.17+j*.61+.52,2.47) for j in range(4)]
            pl.slab(tr,o-shapely.union_all(g),-.12,-.03,"church_black")
            for w in g: v,t=earcut(w); tr.add([pl.pt(x,y,-.09) for x,y in v],t,"window")
        pl.boards(mb,sbox(0,0,L,XE)-shapely.union_all(ho),wd,zw)
    for a,b in ring[1:5]: corner(a,b,0,XE-.12,.10)
    kX=(XR-XE)/((XA1-XA0)/2); o2=.38; ez=XE-o2*kX+.1; rz=XR+.1; rb=XB-4.35; nb=NW/2+(NR-XR)/kN-.3   # ridge south end, north end inside nave
    def slope(e0,e1,top,pts):
        p,q,t=[np.array(P3(*v)) for v in(e0,e1,top)]; d=(q-p)/np.linalg.norm(q-p); u=t-p; u=u-d*(u@d); u/=np.linalg.norm(u)
        return roof(rf,p,q,t,Polygon([((np.array(P3(*v))-p)@d,(np.array(P3(*v))-p)@u) for v in pts]).buffer(0))
    ap=(mid,rb,rz); nr=(mid,nb,rz); L0=(XA0-o2,nb,ez); L1=(XA0-o2,14.85+.12,ez); C0=(5.06-.13,XB+o2,ez); C1=(11.56+.1,XB+o2,ez); R1=(XA1+o2,15.2+.17,ez); R0=(XA1+o2,nb,ez)
    L0b=(XA0-o2,TB1-.1,ez)
    slope(L0,L1,nr,[L0,L1,ap,nr]); slope(L1,C0,ap,[L1,C0,ap]); slope(C0,C1,ap,[C0,C1,ap]); slope(C1,R1,ap,[C1,R1,ap]); slope(R1,R0,nr,[R1,R0,nr,ap])
    ridge(rf,P3(*nr),P3(*ap))
    for q in(L1,C0,C1,R1): ridge(rf,P3(*q),P3(*ap))
    dn=lambda v:np.array(P3(*v))-(0,0,.05)
    for p,q in((L0b,L1),(L1,C0),(C0,C1),(C1,R1),(R1,(XA1+o2,NW+.45,ez))): gutter(rf,dn(p),dn(q))
    pipe(rf,XA1+.07,NW+.5,ez-.05,o2-.02,0); pipe(rf,XA0-.07,14.6,ez-.05,-o2+.02,0)
    rf.frustum(*W(mid,rb),FL+rz-.05,FL+rz+.75,.05,0,"church_black",8)
    # ---- tower
    A0,A1,T0,T1=TA0,TA1,NW,TB1; ca,cb=(A0+A1)/2,(T0+T1)/2
    faces=[((A0,T0,A0,T1),(-1,0)),((A0,T1,A1,T1),(0,1)),((A1,T1,A1,T0),(1,0)),((A1,T0,A0,T0),(0,-1))]
    for i,(f,o) in enumerate(faces):
        pl=wall(*f,o); L=pl.L; ho=[]; lo=[0,0,XE-.6,NE-.6][i]
        if i==0: ho+=[gothic(tr,pl,L/2,1.0,.95,2.2),gothic(tr,pl,L/2,TE-2.35,1.15,1.85,louvre=True)]
        if i==1:
            ho.append(gothic(tr,pl,L/2,TE-2.35,1.15,1.85,louvre=True)); d=arch(L/2,0,1.55,2.65); ho.append(d)
            pl.slab(tr,d.buffer(.1,join_style=2)-d,0,.05,"church_black"); lv=d.buffer(-.07)
            pl.slab(tr,d-lv,-.14,0,"church_black"); pl.slab(tr,lv,-.16,-.10,"church_black")      # double doors with planks and glazed heads
            for x in np.arange(L/2-.62,L/2+.7,.155): pl.slab(tr,sbox(x-.006,.1,x+.006,1.70).intersection(lv),-.10,-.092,"black_metal")
            for s in(-1,1):
                q=arch(L/2,1.80,1.32,.72,.8).intersection(sbox(L/2+(.04 if s>0 else -2),0,L/2+(2 if s>0 else -.04),9)); q=polys(q)[0]; v,t=earcut(q); tr.add([pl.pt(x,y,-.095) for x,y in v],t,"window")
                tr.beam(pl.pt(L/2+s*.12,.95,-.05),pl.pt(L/2+s*.12,1.2,-.05),.015,"steel")
        w=sbox(0,lo,L,TE); pl.boards(mb,w-(shapely.union_all(ho) if ho else Polygon()),wd,zw)
        for z in(5.55,TE-2.62): pl.slab(tr,sbox(-.05,z,L+.05,z+.13),0,.07,"church_trim")
        pl.slab(tr,sbox(-.25,TE-.12,L+.25,TE+.02),0,.25,"church_trim",back=True)
    for a,b in((A0,T1),(A1,T1),(A1,T0),(A0,T0)): corner(a,b,0,TE,.09)
    # broach spire: square eave -> octagon -> point
    ha,hb=(A1-A0)/2+.34,(T1-T0)/2+.34; z0,z1,z2=TE,TE+1.35,TS
    sq=[(-ha,-hb),(ha,-hb),(ha,hb),(-ha,hb)]; r=.80*min(ha,hb); oc=[(r*math.cos(math.pi/8+k*math.pi/4),r*math.sin(math.pi/8+k*math.pi/4)) for k in range(8)]
    V=[P3(ca+x,cb+y,z0) for x,y in sq]+[P3(ca+x,cb+y,z1) for x,y in oc]+[P3(ca,cb,z2)]
    # octagon edges: 7-0 faces +a, 1-2 faces +b, 3-4 faces -a, 5-6 faces -b. (a,b) is left-handed, so windings are reversed
    F=[(2,1,4+7,4+0),(3,2,4+1,4+2),(0,3,4+3,4+4),(1,0,4+5,4+6),(2,4+0,4+1),(3,4+2,4+3),(0,4+4,4+5),(1,4+6,4+7)]+[(4+(k+1)%8,4+k,12) for k in range(8)]
    rf.add(V,F,"church_roof"); rf.add(V[:4],[(0,1,2,3)],"church_trim")
    for k in range(8): rf.beam(V[4+k],V[12],.028,"church_roof",6)
    for i,(k0,k1) in enumerate(((5,4),(6,7),(0,1),(2,3))): rf.beam(V[i],V[4+k0],.028,"church_roof",6); rf.beam(V[i],V[4+k1],.028,"church_roof",6)
    for i in range(4): rf.beam(V[i],V[(i+1)%4],.05,"church_black",6)
    p=np.array(P3(ca,cb,z2-.15)); rf.beam(p,p+(0,0,1.35),.032,"church_black",8); rf.dome(p[0],p[1],p[2]+.22,.10,.10,"church_black",10,4); e=np.array((*EA,0)); rf.beam(p+(0,0,.98)-e*.28,p+(0,0,.98)+e*.28,.03,"church_black",8)
    # gabled porch canopy on the tower's south face
    pw,pd,pz,pr=1.28,1.35,2.75,4.25; pb=T1; kp=(pr-pz)/pw
    for s in(-1,1):
        e0=(ca+s*(pw+.22),pb,pz-.22*kp); e1=(ca+s*(pw+.22),pb+pd+.2,pz-.22*kp)
        if s<0: roof(rf,P3(*e0),P3(*e1),P3(ca,pb,pr))
        else: roof(rf,P3(*e1),P3(*e0),P3(ca,pb+pd+.2,pr))
        x=ca+s*(pw-.06); tr.box(*W(x,pb+pd-.08),FL,.13,.13,pz-.02,"church_trim",_t); tr.beam(P3(x,pb+pd-.08,pz-.75),P3(ca+s*(pw-.6),pb+pd-.08,pz+.02),.045,"church_trim"); tr.beam(P3(x,pb,pz-.05),P3(x,pb+pd,pz-.05),.06,"church_trim")
        tr.beam(P3(x,pb,.95),P3(x,pb+pd-.1,.95),.035,"church_trim")
        for j in range(7): tr.box(*W(x,pb+.14+j*.17),FL,.03,.05,.93,"church_trim",_t)
    pl=wall(ca-pw-.2,pb+pd+.2,ca+pw+.2,pb+pd+.2,(0,1)); c=pl.L/2; barge(tr,pl,[(0,pz-.2*kp),(c,pr+.02)],.2,-.05); barge(tr,pl,[(c,pr+.02),(pl.L,pz-.2*kp)],.2,-.05)
    q=Pl(pl.pt(0,0,-.25),pl.e1,pl.e2); ci=circle(c,pz+.50,.24); q.boards(mb,Polygon([(.2,pz),(pl.L-.2,pz),(c,pr-.05)])-ci,wd,zw)
    q.slab(tr,circle(c,pz+.50,.30)-circle(c,pz+.50,.2),-.03,.05,"church_black"); v,t=earcut(circle(c,pz+.50,.2)); tr.add([q.pt(x,y,-.02) for x,y in v],t,"window")
    # ---- terrace: paving, steps, rail towards the water, tables
    terr=Polygon([W(-7.2,1.6),W(-7.2,16.0),W(-1.0,20.6),W(13.2,20.6),W(15.4,16.0),W(15.4,NW),W(NL+1.7,NW),W(NL+1.7,-1.6),W(-1.6,-1.6),W(-1.6,1.6)])
    ex.prism(terr,G-.9,FL,"paving_dark",top="paving"); ex.prism(terr-terr.buffer(-.28,join_style=2),FL-.02,FL+.02,"paving_dark")
    for i in range(3): ex.prism(Polygon([W(-7.2-.34*(i+1),5.0),W(-7.2-.34*(i+1),9.5),W(-7.2,9.5),W(-7.2,5.0)]),G-.5,FL-.15*(i+1),"paving_dark",top="paving")
    rail=[W(-7.05,9.7),W(-7.05,15.9),W(-.95,20.42),W(13.1,20.42),W(15.2,16.0)]; rail2=[W(-7.05,1.8),W(-7.05,4.8)]
    for pts in(rail,rail2):
        for p,q in zip(pts[:-1],pts[1:]):
            L=float(np.linalg.norm(q-p)); n=max(1,round(L/1.6))
            for i in range(n+1): x=p+(q-p)*i/n; ex.box(x[0],x[1],FL,.08,.08,1.12,"black_metal",math.atan2(*(q-p)[::-1]))
            ex.beam((*p,FL+1.1),(*q,FL+1.1),.032,"church_deckwood",8)
            for h in(.18,.36,.54,.72,.90): ex.beam((*p,FL+h),(*q,FL+h),.008,"steel",6)
    rng=np.random.default_rng(4)
    for a,b in((-4.6,3.0),(-4.9,11.6),(-3.4,14.6),(.2,17.9),(3.6,18.6),(7.4,18.7),(11.0,18.5)):
        r=_t+rng.uniform(-.25,.25); c=W(a,b); P=lambda x,y,z:(c[0]+x*math.cos(r)-y*math.sin(r),c[1]+x*math.sin(r)+y*math.cos(r),FL+z)
        for j in range(5): x=P(0,-.32+j*.16,0); ex.box(x[0],x[1],FL+.70,1.7,.145,.04,"church_deckwood",r)
        for s in(-1,1):
            x=P(0,s*.72,0); ex.box(x[0],x[1],FL+.42,1.7,.26,.04,"church_deckwood",r)
            for e in(-.6,.6): ex.beam(P(e,s*.15,.70),P(e,s*.72,0),.035,"church_deckwood",4)
        for e in(-.6,.6): ex.beam(P(e,-.76,.40),P(e,.76,.40),.035,"church_deckwood",4)
    for m in(mb,rf,tr,ex): m.finish(col)
