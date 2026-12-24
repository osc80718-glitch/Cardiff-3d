"""St David's Hotel (voco), Cardiff Bay, 1999. Plan from the three OSM outlines (podium, main block, raised roof), which are symmetrical about
an axis running ESE into the bay: entrance court on the west, glazed prow on the east, balconied room wings facing north-east and south.
Storey heights, the profile of the crest roof and the mast are estimates; main roof data height is 29.3 m."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
IDS=["0a829b1e-bb5c-4abb-95b0-afedd660892b","36a728b9-283a-4433-84eb-fcef68dd8646","a5aa6f1d-45cd-48c8-bef0-83e575f03182"]
Q=np.array([738.,-1837.]); _a=math.radians(-17.45); X=np.array([math.cos(_a),math.sin(_a)]); Y=np.array([-X[1],X[0]])
W=lambda x,y:Q+x*X+y*Y
G=8.9; FL=G+.45; HG=4.6; HF=3.05; NF=8                      # ground storey, bedroom storeys
ZR=FL+HG+NF*HF                                             # main roof level
ZF=[FL+HG+i*HF for i in range(NF+1)]
def P(x,y,z): return (*W(x,y),z)
def poly(pts): return Polygon([W(*p) for p in pts])

class Pl:
    """flat working plane: pt(s,t,o) = origin + s*e1 + t*e2 + o*normal"""
    def __init__(s,o,e1,e2=(0,0,1)): s.o=np.array(o,float); s.e1=np.array(e1,float); s.e2=np.array(e2,float); s.n=np.cross(s.e1,s.e2)
    def pt(s,a,b,c=0.0): return s.o+a*s.e1+b*s.e2+c*s.n
    def box(s,mb,x0,x1,y0,y1,d0,d1,m):
        v=[s.pt(x,y,d) for d in(d0,d1) for x,y in((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        mb.add(v,[(4,5,6,7),(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def pane(s,mb,x0,x1,y0,y1,d,m): mb.quad(s.pt(x0,y0,d),s.pt(x1,y0,d),s.pt(x1,y1,d),s.pt(x0,y1,d),m)
def plane(p,q,z):
    """p,q world xy, outside on the right of p->q"""
    p,q=np.array(p,float),np.array(q,float); L=float(np.linalg.norm(q-p)); w=Pl((*p,z),(*((q-p)/L),0)); w.L=L; return w
def resample(pts,step):
    l=LineString(pts); n=max(1,round(l.length/step)); return [np.array(l.interpolate(i/n,normalized=True).coords[0]) for i in range(n+1)]
def curtain(mb,pts,z0,z1,step=1.5,trans=(),back=.12,frame="hotel_frame",glass="glass",w=.06):
    """glazed screen along a polyline (outside on the right): panes set back between projecting mullions and transoms"""
    R=resample(pts,step); lv=[z0]+[z0+t for t in trans]+[z1]
    for p,q in zip(R[:-1],R[1:]):
        pl=plane(p,q,0)
        for a,b in zip(lv[:-1],lv[1:]): pl.pane(mb,0,pl.L,a,b,-back,glass)
        for t in lv: pl.box(mb,0,pl.L,max(z0,t-w/2),min(z1,t+w/2),-back-.02,.0,frame)
        pl.box(mb,-w/2,w/2,z0,z1,-back-.02,.03,frame)
def rail(mb,pts,z,step=1.25,h=1.1,glass=True):
    """glass balustrade with steel posts and handrail along a polyline"""
    R=[np.array(p) for p in pts]
    for p,q in zip(R[:-1],R[1:]):
        L=float(np.linalg.norm(q-p)); 
        if L<.05: continue
        n=max(1,round(L/step)); pl=plane(p,q,z)
        for i in range(n+1): x=i*L/n; pl.box(mb,x-.02,x+.02,0,h-.02,-.02,.02,"steel")
        if glass:
            for i in range(n): pl.pane(mb,i*L/n+.05,(i+1)*L/n-.05,.09,h-.12,0,"hotel_balustrade")
        mb.beam((*p,z+h),(*q,z+h),.026,"steel",6)
def sail_z(x,y):
    """underside of the crest roof: it climbs from the entrance tip in one curve like a breaking wave, wing tips lifted a little (from photographs)"""
    t=np.minimum(np.abs(y)/18.0,1.1); u=np.clip((np.asarray(x,float)+3)/23,0,1); return ZR+2.2+6.6*np.sin(u*np.pi/2)**1.1-.012*np.maximum(x-22,0)**2+2.0*t**2*(1-.5*u)

def build(col):
    b=mat("hotel_balustrade",(176,198,198),.05,0,kind=None); n=next(k for k in b.node_tree.nodes if k.type=="BSDF_PRINCIPLED"); n.inputs["Alpha"].default_value=.32
    mat("hotel_white",(228,228,223),.6,0,kind="render"); mat("hotel_frame",(206,209,211),.4,.3,kind="plain"); mat("hotel_crest",(226,229,230),.35,.35,kind="ribs"); mat("hotel_grey",(92,96,100),.5,.3,kind="plain")
    mb=MB("hotel_body"); gl=MB("hotel_glazing"); bl=MB("hotel_balconies"); pod=MB("hotel_podium"); cr=MB("hotel_crest_roof")
    rng=np.random.default_rng(7); wh="hotel_white"
    S=lambda y,s:y*s
    # ================= bedroom wings (s=+1 north-east side, -1 south side)
    x0,y0,x1,y1=.8,22.6,50.1,9.1; Lw=math.hypot(x1-x0,y1-y0); dx,dy=(x1-x0)/Lw,(y1-y0)/Lw; nx,ny=-dy,dx   # along the wall, outward normal
    F=lambda u,o,s:W(x0+u*dx+o*nx,(y0+u*dy+o*ny)*s)                                                          # u along facade, o outwards
    REC=1.65; NB=10; E0,E1=1.9,2.2; bw=(Lw-E0-E1)/NB
    for s in(1,-1):
        def pl_(o,z):                                                             # working plane at offset o; s coordinate = u (or reversed)
            p,q=F(0,o,s),F(Lw,o,s); return plane(q,p,z) if s>0 else plane(p,q,z)
        U=(lambda u:Lw-u) if s>0 else (lambda u:u)
        # solid ends and back wall
        for a,c in((0,E0),(Lw-E1,Lw)): mb.prism(Polygon([F(a,0,s),F(c,0,s),F(c,-REC-.3,s),F(a,-REC-.3,s)]).buffer(0),FL+HG-.05,ZR,wh)
        for k in range(NF):
            z=ZF[k]; pl=pl_(-REC,z)
            # slab with a gently bowed edge per room
            edge=[(0,.12),(E0,.12)]
            for i in range(NB):
                for f in(.12,.3,.5,.7,.88): edge.append((E0+(i+f)*bw,.12+.42*math.sin(math.pi*f)**.8))
                edge.append((E0+(i+1)*bw,.12))
            edge.append((Lw,.12)); slab=Polygon([F(u,o,s) for u,o in edge]+[F(Lw,-REC-.1,s),F(0,-REC-.1,s)]).buffer(0)
            bl.prism(slab,z-.30,z,wh,top="paving",bottom=True)
            rl=[F(u,o-.09,s) for u,o in edge[1:-1]]
            if k>0 or True: rail(bl,rl if s<0 else rl[::-1],z,1.4)
            for i in range(NB+1):                                                  # party screens between balconies
                u=E0+i*bw; c=(F(u,-REC,s)+F(u,-.10,s))/2; d=F(u,-.1,s)-F(u,-REC,s); bl.prism(rect(*c,REC-.1,.14,math.atan2(d[1],d[0])),z,z+HF-.30,wh)
            for i in range(NB):
                a,c=U(E0+i*bw),U(E0+(i+1)*bw); a,c=min(a,c),max(a,c); g0=a+.42; g1=g0+3.3
                h=HF-.30; pl.box(mb,a,g0,0,h,-.25,0,wh); pl.box(mb,g1,c,0,h,-.25,0,wh); pl.box(mb,g0,g1,2.42,h,-.25,0,wh)
                n=3; gw=(g1-g0)/n
                for j in range(n):
                    dd=-.13 if j%2 else -.17; pl.pane(gl,g0+j*gw+.05,g0+(j+1)*gw-.05,.10,2.36,dd,"window")
                    for q0,q1 in((g0+j*gw,g0+j*gw+.055),(g0+(j+1)*gw-.055,g0+(j+1)*gw)): pl.box(gl,q0,q1,.04,2.42,-.21,-.08,"hotel_frame")
                pl.box(gl,g0,g1,2.35,2.43,-.21,-.06,"hotel_frame"); pl.box(gl,g0,g1,0,.10,-.21,-.06,"hotel_frame")
                if rng.random()<.42:                                               # chair and table
                    t=pl.pt(g0+rng.uniform(.5,2.4),0,rng.uniform(.6,.9)); bl.frustum(t[0],t[1],z+.68,z+.71,.3,.3,"hotel_grey",10); bl.beam((t[0],t[1],z),(t[0],t[1],z+.68),.025,"steel",6)
                    c_=pl.pt(g0+rng.uniform(.5,2.6),0,rng.uniform(.45,1.0)); bl.box(c_[0],c_[1],z+.40,.5,.5,.05,"wood_dark",rng.uniform(0,3)); bl.box(c_[0]-.2*nx,c_[1]-.2*ny,z+.4,.5,.05,.45,"wood_dark",math.atan2(pl.e1[1],pl.e1[0]))
        # roof slab over the top balconies: white cornice
        edge=[(-.2,.65),(Lw+.2,.65),(Lw+.2,-REC-.1),(-.2,-REC-.1)]; bl.prism(Polygon([F(u,o,s) for u,o in edge]).buffer(0),ZR-.30,ZR+.05,wh,bottom=True)
        # west end wall of the wing: strip of corridor windows between solid panels
        p,q=W(.8,22.6*s),W(-3.1,11.0*s); p=W(-.45,22.75*s); pl=plane(q,p,0) if s<0 else plane(p,q,0); L=pl.L
        pl.box(mb,0,L,FL,ZR,-.35,0,wh)
        for k in range(NF+1):
            z=FL+.2 if k==0 else ZF[k-1]+.55
            for f in(.30,.70):
                c=L*f; pl.box(gl,c-.62,c+.62,z+.0,z+1.95,-.10,.05,"hotel_frame"); pl.pane(gl,c-.55,c-.03,z+.07,z+1.88,.055,"window"); pl.pane(gl,c+.03,c+.55,z+.07,z+1.88,.055,"window"); pl.box(mb,c-.75,c+.75,z-.10,z,0,.12,wh)
            if k: pl.box(mb,0,L,ZF[k-1]-.02,ZF[k-1]+.02,0,.012,"hotel_grey")
    # ================= core: block behind the rooms, roof slab
    body=poly([(-3.1,-11.2),(-.1,-23.0),(.6,-22.9),(50.3,-9.6),(51.1,-8.1),(49.3,-.3),(51.0,7.5),(50.1,9.1),(.8,22.6),(-.2,22.8),(-3.1,11.0),(-.3,10.4),(1.0,9.1),(2.5,6.8),(3.5,4.0),(3.9,1.6),(3.9,-1.9),(3.5,-4.4),(2.9,-6.3),(1.4,-8.9),(-.8,-10.8)])
    mb.flat(body,ZR+.09,"roof_flat")
    mb.walls(body,ZR-.3,ZR+.62,wh); inn=body.buffer(-.28,join_style=2)
    for p in polys(body-inn): mb.flat(p,ZR+.62,wh)
    for p in polys(inn): mb.walls(Polygon(p.exterior.coords[::-1]),ZR+.05,ZR+.62,wh); a=np.asarray(p.exterior.coords); mb.add([(x,y,ZR+.05) for x,y in a]+[(x,y,ZR+.62) for x,y in a],[(i+1,i,i+len(a),i+1+len(a)) for i in range(len(a)-1)],wh)
    # ================= west: concave glazed entrance wall of the atrium, floor edges expressed
    arc=[(-3.1,11.0),(-.3,10.4),(1.0,9.1),(2.5,6.8),(3.5,4.0),(3.9,1.6),(3.9,-1.9),(3.5,-4.4),(2.9,-6.3),(1.4,-8.9),(-.8,-10.8),(-3.1,-11.5)]; arcw=[W(*p) for p in arc]
    curtain(gl,arcw,FL,FL+HG-.35,1.45,(2.6,),glass="glass_dark")
    for k in range(NF): curtain(gl,arcw,ZF[k],ZF[k]+HF-.30,1.45,(1.05,))
    for k in range(NF+1):
        z=ZF[k]; band=shapely.LineString(arcw).buffer(.16,cap_style=2); mb.prism(band,z-.32,z+.02,wh,bottom=True)
    # ================= east: glazed prow, V-shaped on plan
    pts=[W(50.3,-9.6),W(51.1,-8.1),W(49.3,-.3),W(51.0,7.5),W(50.1,9.1)]
    for k in range(NF+1):
        z0=FL if k==0 else ZF[k-1]; z1=(ZF[0] if k==0 else ZF[k])-.32; curtain(gl,pts[1:4],z0,z1,1.33,(1.05,) if k else (2.6,)); 
        for p,q in((pts[0],pts[1]),(pts[3],pts[4])): pl=plane(p,q,0); pl.box(mb,-.1,pl.L,z0,z1+.3,-.4,0,wh)
        band=shapely.LineString(pts).buffer(.42 if k else .3,cap_style=2,join_style=2); mb.prism(band,z1,z1+.34,wh,bottom=True)
        if 0<k<NF+1: r=[W(51.75,-8.1),W(49.85,-.3),W(51.6,7.5)]
    # ================= set-back top storey and gull-wing crest roof
    top=poly([(4.6,-1.5),(4.1,-5.0),(2.6,-8.3),(5.2,-11.5),(7.4,-16.2),(13.1,-15.2),(19.6,-13.4),(27.4,-10.2),(28.8,-4.4),(38.5,-.4),(28.4,4.4),(29.6,9.6),(25.6,11.9),(18.6,14.7),(11.3,16.2),(7.6,16.6),(5.6,11.0),(3.0,8.3),(4.2,4.4)])
    for r in [shapely.geometry.polygon.orient(top,1.0).exterior]:
        R=resample(list(r.coords),1.5)
        for p,q in zip(R[:-1],R[1:]):
            pl=plane(p,q,0); lz=lambda w:float(sail_z(*[(np.array(w)-Q)@X,(np.array(w)-Q)@Y])); a,c=lz(p),lz(q); zb=ZR+.05
            pl.pane(gl,.0,pl.L,zb+.35,zb+2.6,-.1,"glass"); pl.box(mb,0,pl.L,zb,zb+.35,-.2,.03,wh); pl.box(gl,-.035,.035,zb,a+.05,-.12,.06,"hotel_frame"); pl.box(gl,0,pl.L,zb+2.57,zb+2.65,-.12,.04,"hotel_frame")
            gl.quad(pl.pt(0,zb+2.6,-.1),pl.pt(pl.L,zb+2.6,-.1),pl.pt(pl.L,c+.1,-.1),pl.pt(0,a+.1,-.1),"glass")
    # crest outline smoothed from the OSM level-3 polygon
    half=[(3.9,0),(3.75,2.6),(3.0,5.9),(1.5,9.0),(-.4,11.2),(2.0,13.0),(4.4,15.4),(6.3,18.3),(9.0,18.35),(12.5,17.75),(16.5,16.95),(20.5,15.75),(24.5,14.2),(28.2,12.4),(31.2,10.5),(31.6,8.6),(31.9,6.6),(34.5,4.4),(38.8,2.2),(44.2,.0)]
    out=Polygon([W(x,y) for x,y in half]+[W(x,-y) for x,y in half[::-1][1:-1]]).buffer(0); lo=out.buffer(-1.1)
    loc=lambda v:((v-Q)@X,(v-Q)@Y)
    for pc in grid_split(out,1.5):
        v,t=earcut(pc); x,y=loc(v); d=np.array([out.exterior.distance(shapely.Point(p)) for p in v]); th=.16+.62*(1-np.exp(-d/2.2)); zz=sail_z(x,y)
        cr.add(np.column_stack([v,zz+th]),t,"hotel_crest"); cr.add(np.column_stack([v,zz]),t[:,::-1],wh)
    a=np.asarray(shapely.geometry.polygon.orient(shapely.segmentize(out,1.0),1.0).exterior.coords)[:-1]; x,y=loc(a); zz=sail_z(x,y); n=len(a)
    cr.add([(*p,z-.02) for p,z in zip(a,zz)]+[(*p,z+.18) for p,z in zip(a,zz)],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],wh)
    for s in(-1,1):                                                              # raking struts out to the wing tips
        for bx,by,tx,ty in((8,14.6,6.8,17.6),(8,14.6,13.5,17.2),(18,13.2,19.5,15.6),(18,13.2,25,13.4),(26.5,9.8,30.4,9.8)):
            cr.beam(P(bx,by*s,ZR),P(tx,ty*s,float(sail_z(tx,ty))+.05),.085,"steel_white",8)
    if 0: cr.frustum(*W(33.0,0),ZR,ZR+17.5,.27,.07,"steel_white",12)                  # mast at the tail of the crest
    for s in(): cr.beam(P(33,0,ZR+15.8),P(12,17.3*s,float(sail_z(12,17.3))+.2),.022,"steel",5); cr.beam(P(33,0,ZR+15.8),P(27,12.6*s,float(sail_z(27,12.6))+.2),.022,"steel",5)
    for x in np.arange(1.0,33,2.3):                                                # white lattice ribs carrying the roof past the walls
        ys=[y for y in np.arange(-18.4,18.5,.4) if out.contains(shapely.Point(*W(x,y)))]
        if len(ys)<4: continue
        for a,c in zip(ys[::3],ys[3::3]): z0=float(sail_z(x,a)); z1=float(sail_z(x,c)); cr.beam(P(x,a,z0-.55),P(x,c,z1-.55),.07,"steel_white",5); cr.beam(P(x,a,z0-.55),P(x,c,z1),.045,"steel_white",4)
    # curved corner balconies stacked at the prow, and the stepped glass wings either side of the entrance
    for s in(-1,1):
        for k in range(1,NF+1):
            z=ZF[k-1]; c=W(51.0,8.1*s); r=3.1 if k%2 else 2.7; D=Polygon([(c[0]+r*math.cos(t),c[1]+r*math.sin(t)) for t in np.linspace(0,2*math.pi,33)[:-1]]); D=max(polys(D.difference(body)),key=lambda g:g.area); bl.prism(D,z-.28,z,wh,top="paving",bottom=True); a=shapely.get_coordinates(D.exterior); a=[p for p in a if body.distance(shapely.Point(p))>.15]
            a=sorted(a,key=lambda p:(math.atan2(*(p-c)[::-1])-math.atan2(*(X))+math.pi)%(2*math.pi)); rail(bl,a,z,1.0)
        for x0_,x1_,y0_,y1_,k in((-2.2,10,17.5,30.0,3),(-2.8,8,14.5,25.0,5)):
            B=shapely.geometry.polygon.orient(poly([(x0_,y0_*s),(x1_,y0_*s),(x1_,y1_*s),(x0_,y1_*s)]),1.0); R=[np.array(q) for q in B.exterior.coords]; mb.prism(B.buffer(-.4),FL,ZF[k],"glass_dark",top="roof_flat")
            for j in range(k+1):
                z0=FL if j==0 else ZF[j-1]; z1=ZF[j]; [curtain(gl,[p,q],z0+(.0 if j==0 else .75),z1-.3,1.45,()) for p,q in zip(R,R[1:])]; mb.prism(B.buffer(.12,join_style=2),z1-.32,z1+.75,wh,bottom=True)
    # plant on the east roof
    for x,y,l,w_,h in((42,4.4,4.2,2.6,1.5),(42,-4.4,4.2,2.6,1.5),(46.5,0,1.8,3.0,1.1)): mb.box(*W(x,y),ZR,l,w_,h,"hotel_grey",_a,top="roof_metal")
    # ================= podium
    pod_=geom_xy(next(r for r in table("building") if r["id"]==IDS[0])["geometry"]); pp=max(polys(pod_.buffer(-1.05,join_style=2).buffer(1.05,join_style=2)),key=lambda g:g.area); fan=shapely.union_all([pp.buffer(.01),body.buffer(.01)]).buffer(0); fan=max(polys(fan),key=lambda g:g.area)
    fan=Polygon(shapely.geometry.polygon.orient(fan,1.0).exterior).simplify(.12)
    ring=[np.array(p) for p in fan.exterior.coords]; zt=FL+HG-.32
    mb.prism(fan.buffer(.12,join_style=2),G-1,FL+.02,"paving_dark")
    pods=[(51.35,7.55),(51.45,-8.3)]
    for p,q in zip(ring[:-1],ring[1:]):
        m_=(p+q)/2; x,y=loc(m_); L=np.linalg.norm(q-p)
        if L<.05 or (x<5 and abs(y)<11.6): continue                               # entrance arc is built above
        if any(math.hypot(x-a,y-c)<4.4 for a,c in pods): continue
        if x<2.5 and abs(y)<24 or (x<3 and L>6): pl=plane(p,q,0); pl.box(pod,0,pl.L,FL,zt,-.3,0,wh); pl.box(pod,pl.L*.4,pl.L*.4+1.1,FL,FL+2.3,0,.05,"hotel_grey"); continue
        curtain(pod,[p,q],FL+.35,zt,1.55,(2.35,),back=.14); pl=plane(p,q,0); pl.box(pod,0,pl.L,FL,FL+.35,-.25,.02,wh)
    roofp=fan-body.buffer(-REC); ov=fan.buffer(.75)-body.buffer(-.2)
    pod.prism(ov,zt,FL+HG,wh,top="paving",bottom=True)
    for s in(-1,1):                                                               # roof-terrace balustrade, planters
        line=[]
        for p in ring[:-1]:
            x,y=loc(p)
            if y*s>0 and x>3 and x<46.5 and abs(y)>11 and abs(y)>9.1+(50.1-x)*.2738+1.5: line.append(p)
        line.sort(key=lambda p:loc(p)[0]); line=[np.array(p) for p in line]
        if len(line)>2:
            in_=[p-(p-W(6,0))/np.linalg.norm(p-W(6,0))*.35 for p in line]; rail(pod,in_ if s<0 else in_[::-1],FL+HG,1.5)
            for i in range(3,len(in_)-1,2):
                c=in_[i]-(in_[i]-W(6,0))/np.linalg.norm(in_[i]-W(6,0))*1.1; d=in_[i]-in_[i-1]; r=math.atan2(d[1],d[0]); pod.box(*c,FL+HG,2.2,.7,.55,"hotel_grey",r,top="earth")
                for j in range(6): t=c+np.array([math.cos(r),math.sin(r)])*(-.9+j*.36); h=rng.uniform(.35,.7); pod.dome(t[0],t[1],FL+HG+.5,.25,h,"leaf_dark" if j%2 else "leaf",7,3)
    # ================= drum pavilions at the prow
    for a,c in pods:
        o=W(a,c); R=4.15; ci=[(o[0]+R*math.cos(2*math.pi*i/36),o[1]+R*math.sin(2*math.pi*i/36)) for i in range(37)]; H=5.4
        curtain(pod,ci,FL+.35,FL+H,.74,(2.5,4.3),back=.10); pod.prism(Polygon(ci).buffer(.05),G-1,FL+.35,wh)
        pod.prism(Polygon(ci).buffer(.85),FL+H,FL+H+.38,wh,top="roof_metal",bottom=True); pod.frustum(o[0],o[1],FL+H+.38,FL+H+1.1,3.4,.4,"roof_metal",36)
    # ================= entrance canopy, doors, sign
    can=poly([(4.0,2.6),(-1,3.0),(-4.6,2.5),(-6.2,1.2),(-6.5,-.2),(-6.2,-1.6),(-4.6,-2.9),(-1,-3.4),(4.0,-3.0)]); pod.prism(can,FL+3.55,FL+3.85,wh,bottom=True)
    for x,y in((-4.6,1.7),(-4.6,-2.1),(-.6,2.2),(-.6,-2.6)): pod.frustum(*W(x,y),FL-.05,FL+3.56,.11,.11,"steel",14)
    c=W(2.9,-.2); pod.frustum(*c,FL,FL+2.6,1.5,1.5,"glass_dark",24); pod.frustum(*c,FL+2.6,FL+2.85,1.6,1.6,"steel",24)
    for i in range(8): t=2*math.pi*i/8; pod.beam((c[0]+1.52*math.cos(t),c[1]+1.52*math.sin(t),FL),(c[0]+1.52*math.cos(t),c[1]+1.52*math.sin(t),FL+2.6),.04,"steel",6)
    import bpy
    for txt,size,z,o in(("voco",.62,FL+3.92,(-6.45,1.05,-6.45,-1.45)),):
        cu=bpy.data.curves.new("t","FONT"); cu.body=txt; cu.size=size*1.7; cu.align_x="CENTER"; cu.extrude=.04; ob=bpy.data.objects.new("t",cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); pl=plane(W(o[0],o[1]),W(o[2],o[3]),z)
        pod.add([pl.pt(pl.L/2+v.co[0],v.co[1],v.co[2]) for v in me.vertices],[tuple(f.vertices) for f in me.polygons],"hotel_grey"); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); bpy.data.curves.remove(cu)
    # garden walls west of the wings
    for p in polys(pod_-pp.buffer(.05)):
        if p.area>4 and abs(loc(np.array(p.centroid.coords[0]))[1])>20: pod.prism(p,G-.5,FL+2.1,wh)
    # forecourt kerb/paving round the building
    ap=fan.buffer(3.2)-fan; pod.flat(ap,FL-.12,"paving"); pod.walls(fan.buffer(3.2),G-.3,FL-.12,"paving_dark")
    for m in(mb,gl,bl,pod,cr): m.finish(col)
    import fit; fit.refit(col,[dict(only=("hotel_podium",),pts=[(0,0),(5.4,9.2),(7.1,10.4)],g=8.7),dict(only=("hotel_",),pts=[(0,0),(30.2,34.0),(39.6,45.2)],g=8.7)])      # heights from the laser survey
