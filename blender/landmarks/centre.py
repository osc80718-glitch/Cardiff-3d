"""The city centre's own landmarks: St John's church, the Old Library, the Market, St David's Hall, St David's Centre with the Hayes flats, John Lewis,
the Central Library and its Alliance sculpture, the New Theatre, Tabernacle, St David's Cathedral, Capital Tower, Queens Arcade, and the furniture of the Hayes.
Outlines are Overture/OSM; appearance follows photographs and the Cadw texts. Heights not in the map data are estimated from storeys and photographs."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cathays import *
import bay as BY, streets as T
from station import words, dial, pilaster, glyphs
from streets import D, shop, strg, sash, R_, B, PO
from shapely.geometry import box as sbox
from shapely.ops import substring
IDS="1e7b6 498ba 08191 bdd9e 3ca14 448e2 5c715 be890 aaaf1 9a47d d4fd4 fb915 8c4a8 9333d ce05c 38374 f5d92 a81ef a50fc".split()
NEAR={"8c4a8":(78,322),"1e7b6":(68,316),"498ba":(80,304)}                                                        # two ids begin alike
@functools.lru_cache(None)
def RAW(i,t="building"):
    c=[p for r in table(t) if r["id"].startswith(i) for p in polys(geom_xy(r["geometry"])) if -300<p.centroid.x<600 and 0<p.centroid.y<800 and (i not in NEAR or p.distance(Point(NEAR[i]))<9)]; return max(c,key=lambda p:p.area)
def ring(i,tol=.8): return [c[:2] for c in shapely.geometry.polygon.orient(RAW(i).simplify(tol),1.0).exterior.coords][:-1]
def G_(x,y): return float(ground_z(x,y))+.45
def mats():
    T.mats()
    for n,c,r,kd in(("cc_lime",(198,190,170),.85,"ashlar"),("cc_rub",(150,138,120),.9,"rubble"),("cc_tile",(98,86,72),.85,"slate"),("cc_pink",(204,180,156),.8,"slabs"),("cc_white",(228,226,218),.7,"plain"),("cc_buff",(206,190,150),.7,"plain"),("cc_dark",(52,54,60),.5,"plain"),("cc_bronze",(74,58,56),.45,"plain"),("cc_rib",(150,146,136),.9,"render"),("cc_tower",(74,65,59),.7,"plain"),
        ("cc_red",(166,66,48),.85,"brick"),("cc_grey",(116,110,106),.9,"rubble"),("cc_steel",(196,200,202),.25,"plain"),("cc_yel",(214,208,40),.35,"plain"),("cc_enam",(50,110,180),.35,"plain"),("cc_rust",(140,92,62),.6,"plain"),("cc_door",(34,44,96),.5,"plain"),("cc_mag",(188,30,110),.4,"plain"),("cc_mkt",(34,84,66),.45,"plain"),("cc_floor",(62,50,44),.38,"plain"),("cc_brass",(176,134,62),.3,"plain"),("cc_v1",(222,112,28),.5,"plain"),("cc_v2",(160,34,30),.35,"plain"),("cc_v3",(104,140,48),.5,"plain"),("cc_v4",(228,190,58),.5,"plain"),("cc_v5",(72,36,64),.3,"plain"),("cc_v6",(158,122,80),.8,"plain"),("cc_v7",(184,124,64),.7,"plain")): mat(n,c,r,.6 if n=="cc_steel" else .9 if n=="cc_brass" else 0,kind=kd)
    for n,c in(("cc_green",(96,150,138)),("cc_g1",(44,96,150)),("cc_g2",(92,164,186)),("cc_g3",(38,64,92)),("cc_g4",(118,150,160)),("cc_g5",(58,128,186)),("cc_smoke",(82,92,96))): mat(n,c,.07,.3,kind="glass")
def quad4(k,a,b,c,d,m): k.add([a,b,c,d],[(0,1,2,3)],m)

# ================================================================= St John's
def tracery(k,f,o,n,m,rev=.34,glass="window",transom=False):
    """pointed window with mullions running up into intersecting curved bars"""
    a,z,w,h,ar=o; I=opoly(*o); P=Polygon(I); N=len(I); k.add([f(*p,0) for p in I]+[f(*p,-rev) for p in I],[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)],m); v,t=earcut(P); k.add([f(*p,-rev) for p in v],t,glass)
    s=z+h-(w*.866 if ar=="pt" else w*.3); L=[]
    for i in range(1,n):
        x=a-w/2+w*i/n; L.append(LineString([(x,z),(x,s)])); t=np.linspace(0,1.05,8)
        if ar=="pt": L+=[LineString(np.column_stack([x+w-w*np.cos(t),s+w*np.sin(t)])),LineString(np.column_stack([x-w+w*np.cos(t),s+w*np.sin(t)]))]
        else: L.append(LineString([(x,s),(x,z+h)]))
    if ar!="pt": q=w/n; L+=[LineString([(a-w/2+q*i+q*j/6,s-.1+.28*math.sin(pi*j/6)) for j in range(7)]) for i in range(n)]
    if transom: L.append(LineString([(a-w/2,(z+s)/2),(a+w/2,(z+s)/2)]))
    U=shapely.union_all([l.buffer(.055,cap_style="flat") for l in L]+[P.difference(P.buffer(-.11))]).intersection(P); rel(k,f,U,-rev,-rev+.16,m); surround(k,f,o,.2,.1,m if m!="cc_rub" else "cc_lime",key=False)
def spirelet(k,x,y,z,h,m,s=.5,yaw=0.0):
    """crocketed pinnacle"""
    k.bx(x,y,z,s,s,h*.42,m,yaw); k.bx(x,y,z+h*.42,s*1.25,s*1.25,h*.04,m,yaw); k.bx(x,y,z+h*.46,s*.86,s*.86,h*.5,m,yaw,.08,.08)
    for j in range(4):
        r=s*.43*(1-.22*j-.1); q=z+h*(.5+.1*j)
        for a in range(4): t=yaw+pi/4+a*pi/2; k.bx(x+r*1.35*math.cos(t),y+r*1.35*math.sin(t),q,s*.2,s*.2,s*.2,m,yaw)
    k.bx(x,y,z+h*.95,s*.3,s*.3,s*.3,m,yaw+.78)
def st_johns(col):
    k=K("st_johns",(-41.6,409.0),28.5); G=G_(-41,409)-.15; L="cc_lime"; W="cc_rub"; h=4.35
    def side(i,h): c=[(-h,-h),(h,-h),(h,h),(-h,h)]; return Fr(c[i],c[(i+1)%4])            # 0 south, 1 east, 2 north, 3 west
    st=[(0,13.6,4.4),(13.6,20.6,4.25),(20.6,27.0,4.1),(27.0,33.6,3.95)]
    for i in range(4):
        for j,(a,b,hh) in enumerate(st):
            f=side(i,hh); O=[]
            if j==0 and i==3: O=[(hh,G,1.7,2.9,"pt"),(hh,G+3.9,4.3,8.4,"pt")]
            if j==1: O=[(hh,G+16.8,1.0,2.9,"pt")]
            if j==2: O=[(hh,G+22.2,1.3,3.2,"pt")]
            if j==3: O=[(hh,G+28.2,1.7,4.0,"pt")]
            wall(k,f,G+a-(1.5 if j==0 else 0),G+b,O,L)
            for o in O:
                if o[3]==2.9: glaze(k,f,o,.8,2,1,"wood_dark","wood_dark",L); surround(k,f,o,.35,.15,L,key=False,sill=False)
                else: tracery(k,f,o,5 if o[2]>2 else 2,L,.4,"window" if j!=3 else "sh_black",o[2]>2)
            rbox(k,f,-.12,f.L+.12,G+b-.25,G+b,-.2,.14,L)
            if j==1: dial(k,Fr(f(0,0,.05)[:2],f(f.L,0,.05)[:2]),G+15.1,.95) if i in(0,3,2) else None
        rbox(k,side(i,4.4),-.2,9.0,G-1.5,G+.9,0,.2,L)
        q=(i*pi/2+pi/4); 
        for a,b,s in((0,13.6,1.5),(13.6,20.6,1.25),(20.6,27.0,1.0)): c=4.4*1.414-.35-a*.012; k.bx(c*math.cos(q),c*math.sin(q),G+a-(1.5 if a==0 else 0),s,1.0,b-a-.8+(1.5 if a==0 else 0),L,q); k.bx(c*math.cos(q),c*math.sin(q),G+b-.8,s,1.0,.8,L,q,.5,1)
        f=side(i,3.95); z=G+33.6; n=7; w=f.L/n                                   # openwork crown
        rel(k,f,sbox(0,z,f.L,z+2.0).difference(shapely.union_all([Polygon(opoly(w*(j+.5),z+.35,w*.62,1.35,"pt")) for j in range(n)])),-.3,.05,L,back=True); rbox(k,f,0,f.L,z+2.0,z+2.18,-.38,.12,L)
        for x in(.33,.67): p=f(f.L*x,0,-.12); spirelet(k,p[0],p[1],z+1.2,3.4,L,.42)
        c=3.95; x,y=(c-.1)*(1 if i in(0,3) else -1),(c-.1)*(1 if i in(0,1) else -1)
        for u in(-.52,.52):
            for v in(-.52,.52): k.bx(x+u,y+v,z-.2,.24,.24,4.2,L)
        for e in(1.2,2.7,3.9): k.bx(x,y,z+e,1.42,1.42,.18,L)
        spirelet(k,x,y,z+4.0,4.4,L,.8); [spirelet(k,x+u,y+v,z+3.9,2.0,L,.24) for u in(-.6,.6) for v in(-.6,.6)]
    k.flat(sbox(-3.9,-3.9,3.9,3.9),G+33.7,"lead")
    def gab(t0,t1,n0,n1,ze,zr,end=None,m="cc_tile",wm=W,both=False):             # ridge along t, gable at the east end
        c=(n0+n1)/2; e=.25; quad4(k,(t0,n0-e,ze-.15),(t1,n0-e,ze-.15),(t1,c,zr),(t0,c,zr),m); quad4(k,(t1,n1+e,ze-.15),(t0,n1+e,ze-.15),(t0,c,zr),(t1,c,zr),m); k.beam((t0,c,zr+.05),(t1,c,zr+.05),.12,L,6)
        f=Fr((t1,n0),(t1,n1)); w=f.L; P=Polygon([(0,G-1.5),(w,G-1.5),(w,ze),(w/2,zr+.45),(0,ze)])
        if end: P=P.difference(Polygon(opoly(*end[:5]))); tracery(k,f,end[:5],end[5],W,.5,"window",True)
        v,t=earcut(P); k.add([f(a,z,0) for a,z in v],t,wm); E=Polygon([(-.35,ze-.25),(0,ze-.25),(w/2,zr+.1),(w,ze-.25),(w+.35,ze-.25),(w/2,zr+.62)]); rel(k,f,E,-.5,.18,L,back=True); p=f(w/2,0,-.15); k.bx(p[0],p[1],zr+.5,.16,.16,1.3,L); k.bx(p[0],p[1],zr+1.15,.16,.75,.16,L)
        for a in(0,w): p=f(a,0,.1); k.bx(p[0],p[1],G-1.5,1.3,.9,ze-G+.6,L); k.bx(p[0],p[1],ze-.9,1.3,.9,1.2,L,0,.4,.8)
    gab(3.9,41,-4.3,4.3,G+9.4,G+14.6,(4.3,G+3.2,4.6,8.2,"pt",5)); gab(28.5,46,-10.2,-3.8,G+6.6,G+10.6,(3.2,G+2.4,3.0,5.4,"pt",3))
    spirelet(k,41,4.6,G+9.8,5.2,L,.8); spirelet(k,46.1,-10.3,G+6.9,4.4,L,.7)
    for f in(Fr((30,-4.3),(41,-4.3)),Fr((41,4.3),(4,4.3)),Fr((4,-4.3),(30,-4.3))): wall(k,f,G-1.5,G+9.4,[],W)
    def aisle(f,ze,zt,back,nb,mw=W):                                            # wide low aisle: windows of three lights between buttresses
        w=f.L/nb; O=[(w*(i+.5),G+1.3,2.5,2.9,"seg") for i in range(nb)]; wall(k,f,G-1.5,ze,O,mw); [tracery(k,f,o,3,L,.35) for o in O]; rbox(k,f,0,f.L,ze-.1,ze+.1,-.2,.2,L); quad4(k,f(0,ze+.05,.3),f(f.L,ze+.05,.3),f(f.L,zt,-back),f(0,zt,-back),"cc_tile"); rbox(k,f,0,f.L,G-1.5,G+.6,0,.15,L)
        for i in range(nb+1): a=min(max(w*i,.35),f.L-.35); rbox(k,f,a-.35,a+.35,G-1.5,G+2.6,0,.95,L); k.add([f(a-.35,G+2.6,.95),f(a+.35,G+2.6,.95),f(a+.35,G+3.6,.4),f(a-.35,G+3.6,.4)],[(0,1,2,3)],L); rbox(k,f,a-.35,a+.35,G+2.6,ze-.3,0,.4,L)
        for a,s in((0,-1),(f.L,1)): k.add([f(a,G-1.5,0),f(a,ze,0),f(a,zt,-back),f(a,G-1.5,-back)],[(0,1,2,3)],mw)
    aisle(Fr((5.5,-17.6),(29.5,-17.6)),G+5.4,G+9.3,13.4,6); aisle(Fr((36,8.6),(29.5,8.6)),G+5.6,G+8.6,4.4,1); aisle(Fr((29.5,12.0),(9.5,12.0)),G+5.4,G+8.9,7.8,5); aisle(Fr((9.5,11.2),(4.4,11.2)),G+5.0,G+7.4,7.0,1)
    wall(k,Fr((29.5,-10.2),(46,-10.2)),G-1.5,G+6.6,[],W); f=Fr((29.5,-10.2),(46,-10.2)); [tracery(k,f,o,2,L,.3) for o in((4.5,G+2,1.8,3.2,"pt"),(9.5,G+2,1.8,3.2,"pt"))]
    f=Fr((16.6,-22.0),(20.6,-22.0)); o=(2.0,G,1.9,2.9,"pt"); P=Polygon([(0,G-1.5),(4,G-1.5),(4,G+3.4),(2,G+5.6),(0,G+3.4)]).difference(Polygon(opoly(*o))); rel(k,f,P,-.5,0,L); k.add([f(0,G+3.4,.2),f(2,G+5.7,.2),f(2,G+5.7,-5),f(0,G+3.4,-5),f(4,G+3.4,.2),f(4,G+3.4,-5)],[(0,1,2,3),(1,4,5,2)],"cc_tile"); [wall(k,g,G-1.5,G+3.4,[],W) for g in(Fr((20.6,-22),(20.6,-17.6)),Fr((16.6,-17.6),(16.6,-22)))]; quad4(k,f(.4,G,-4),f(3.6,G,-4),f(3.6,G+4,-4),f(.4,G+4,-4),"wood_dark")
    for f in(Fr((3,-24.5),(47,-24.5)),Fr((47,-24.5),(50,-3))):                  # churchyard railings
        n=int(f.L/.16); z=G-.1; [rbox(k,f,a,a+.02,z,z+1.35,-.01,.01,"black_metal",False,False) for a in np.linspace(0,f.L,n)]; [rbox(k,f,0,f.L,z+y,z+y+.04,-.02,.02,"black_metal") for y in(.12,1.2)]
    k.finish(col)

# ================================================================= Old Library, market, hall
def old_library(col):
    k=K("old_library"); R=ring("bdd9e",1.0); G=G_(64,322); m="st_sand"; H0=6.4; hs=[]
    for i,f in enumerate(edges(R)):
        south=f.L>15 and f.n[1]<-.5; hall=south
        if south:                                                              # the Hayes front: Ionic colonnade over a tall windowed base, raised centre with lunettes
            T.stoneg(k,f,0,f.L,G,H0,B,dict(garch=None,gbay=2.9,door=-1),None); z=G+H0; w=(f.L-1.4)/6; tc=t_column(6.4,.72,"ionic",PO,20,True); O=[(.7+w*(j+.5),z+.7,w*.56,5.0,None) for j in range(6)]; wall(k,f,z,z+6.6,O,B)
            for o in O: glaze(k,f,o,.5,2,3,"window","dark_frame",B,.05); surround(k,f,o,.16,.08,B,key=False)
            for j in range(7): q=f(.7+w*j,0,.42); k.stamp(tc,q[0],q[1],z+.2,f.r); rbox(k,f,.7+w*j-.5,.7+w*j+.5,z-.5,z+.2,0,.95,B)
            rbox(k,f,0,f.L,z+6.6,z+6.7,-.2,.8,B); entab(k,[f(0,0,.75)[:2],f(f.L,0,.75)[:2]],z+6.6,1.7,.6,B,False,sp=.6); rbox(k,f,0,f.L,z+6.6,z+8.3,-.3,.75,B); y=z+8.3
            rbox(k,f,0,f.L,y,y+1.7,-.5,.2,B); strg(k,f,y+1.7,.3,.35,B); a=f.L/2; rbox(k,f,a-4.4,a+4.4,y,y+3.4,-.8,.4,B); 
            for x in(a-2.9,a,a+2.9): o=(x,y+.5,2.1,1.05,"round"); rel(k,f,Polygon(opoly(*o,g=.22)).difference(Polygon(opoly(*o))),.4,.55,B); rel(k,f,Polygon(opoly(*o)),.35,.41,"st_grit")
            rbox(k,f,a-4.7,a+4.7,y+3.4,y+3.8,-.9,.7,B); [k.bx(*f(x,0,.1)[:2],y+3.8,1.0,1.0,.25,B,f.r) for x in(a-3.7,a+3.7)]; rbox(k,f,a-1.8,a+1.8,y+3.8,y+5.6,-.7,.3,B); hood(k,f,a,y+5.6,4.4,B,"seg",.5); [urn_(k,*f(x,0,-.1)[:2],y+3.8,1.9,B) for x in(a-3.7,a+3.7)]; [urn_(k,*f(x,0,-.1)[:2],y+2.0,2.4,B) for x in(.6,f.L-.6)]; p=f(a,0,0); fig(k,p[0],p[1],y+6.7,2.0,f.r-pi/2,"robed",B)
        else:
            n=max(1,int(round(f.L/3.4))); w=f.L/n; O=[]; lo=[(w*(j+.5),G+1.6,min(1.9,w*.6),3.4,None) for j in range(n)] if f.L>2 else []; up=[(w*(j+.5),G+H0+1.1,min(1.9,w*.6),4.2,("round",None)[(j+i)%2]) for j in range(n)] if f.L>2 else []; O=lo+up; wall(k,f,G-1.6,G+H0+6.6,O,B); [ (glaze(k,f,o,.4,2,3,"window","white_wood",B,.06),surround(k,f,o,.2,.1,B)) for o in O]
            if f.L>4: 
                for j in range(n+1): a=min(max(w*j,.4),f.L-.4); pilaster(k,f,a,G+H0,G+H0+6.6,.6,.2,B); rbox(k,f,a-.4,a+.4,G-1.5,G+H0-.4,0,.18,B)
            strg(k,f,G+H0-.4,.45,.35,B); T.cornice(k,f,G+H0+6.6,.6,.6,B); rbox(k,f,0,f.L,G+H0+7.2,G+H0+8.6,-.4,0,B); strg(k,f,G+H0+8.5,.25,.2,B)
            if f.L>9: T.gable_(k,f,f.L/2,min(6.5,f.L*.5),G+H0+8.7,2.6,"oc",B,B,(1.5,1.5,"full"))
            if f.L>9: rbox(k,f,0,f.L,G-1.6,G+.8,0,.2,"st_grit")
    P=Polygon(R); k.flat(P,G+H0+7.4,"lead"); sloped(k,P.buffer(-1.6,join_style=2),G+H0+7.4,.7,1.5,3.0,"slate","lead"); f=next(f for f in edges(R) if f.n[0]<-.6 and f.L>10)   # glass entrance pavilion on Trinity Street
    e=Fr(f(0,0,3.2)[:2],f(f.L,0,3.2)[:2]); BY.curtain(k,e,G,G+4.2,"st_clear",1.6,2,.05,0,"cs_metal",.08); quad4(k,f(0,G+4.25,0),f(f.L,G+4.25,0),e(f.L,G+4.25,.2),e(0,G+4.25,.2),"st_clear"); k.finish(col)
MK=["FRUIT & VEG","LLYSIAU","FISHMONGER","PYSGOD","BUTCHER","CIGYDD","CHEESE","CAWS","BAKERY","BARA","FLORIST","BLODAU","RECORDS","LLYFRAU","SWEETS","CAFFI","DELI","WATCHES","KEYS CUT","SPICES","PET FOODS","WOOL","TEAS","CAKES"]
@functools.lru_cache(None)
def crates():
    """goods for the market stalls: crates of fruit and vegetables, loaves, jars, bunches of flowers, boxes"""
    O=[]
    for q,(m,r,sq) in enumerate((("cc_v1",.05,1),("cc_v2",.045,1),("cc_v3",.05,1),("cc_v4",.042,1.5),("cc_v5",.045,1.7),("cc_v6",.05,1.2),("cc_v7",.085,1.5))):
        t=K("crate%d"%q); t.bx(0,0,0,.56,.5,.1,"sh_wood"); n=int(.5/(r*2*sq)); u=int(.44/(r*2))
        for l in range(2):
            for i in range(n-l):
                for j in range(u-l): s=("cr",q,l,i,j); ell(t,(-.25+(i+.5+l*.5)*.5/n+.012*(R_(s)-.5),-.22+(j+.5+l*.5)*.44/u+.012*(R_(s,1)-.5),.1+r*.6+l*r*1.35),(r*sq,r,r),m,6,4,R_(s,2)*.7 if sq>1 else 0)
        O.append(t)
    for q in range(3):
        t=K("jars%d"%q); t.bx(0,0,0,.56,.5,.06,"cc_white")
        for i in range(4):
            for j in range(3): x,y,s=-.2+i*.133,-.16+j*.16,("jar",q,i,j); lathe(t,x,y,.06,[(.05,0),(.05,.13+.04*(j==2)),(.035,.16+.04*(j==2)),(.045,.17+.04*(j==2)),(.045,.2+.04*(j==2))],8,"d_%d"%(1+int(R_("jar",q,i)*6.99)))
        O.append(t)
    for q in range(3):
        t=K("flow%d"%q)
        for i in range(2):
            x=-.14+.28*i; lathe(t,x,0,0,[(.09,0),(.12,.24)],8,"cc_dark"); [ell(t,(x+.13*R_("fl",q,i,j)*math.cos(j*2.4),.13*R_("fl",q,i,j)*math.sin(j*2.4),.34+.12*R_("fl",q,i,j,1)),(.045,.045,.035),("cc_v3" if j%3==0 else ("cc_v4","d_1","d_5","d_7")[(q+i)%4]),6,4) for j in range(20)]
        O.append(t)
    for q in range(3):
        t=K("box%d"%q); [t.bx(-.21+.105*i,0,0,.09,.38,.2+.1*R_("bx",q,i),"d_%d"%(1+int(R_("bx",q,i,1)*6.99))) for i in range(5)]; O.append(t)
    return O
def market(col):
    """Cardiff Market: glazed iron hall with gallery and stalls behind a brick and stone front on Trinity Street"""
    c0=(-41.4,353.5); k=K("cardiff_market",c0,36.2); G=G_(-20,360); gr="cc_mkt"; u0,u1,v0,v1=-38,33.0,-12.6,12.7; vn=7.0
    P=k.loc(RAW("3ca14").simplify(.5)); R=[c[:2] for c in shapely.geometry.polygon.orient(P,1.0).exterior.coords][:-1]; H=8.6
    for f in edges(R):
        if f.n[0]>.8 and f.L>15: F0=f; continue
        wall(k,f,G-1.5,G+H,[],"st_yel")
    k.flat(P,G+.02,"sh_floor"); [k.flat(q,G+H,"lead") for q in polys(P.difference(sbox(u0,v0,u1,v1)))]
    roof=[(v0,H),(-vn,H+2.6),(-vn,H+3.9),(0,H+7.4),(vn,H+3.9),(vn,H+2.6),(v1,H)]
    for (a,za),(b,zb) in zip(roof,roof[1:]):
        if a==b: BY.curtain(k,Fr((u1,a),(u0,a)) if a>0 else Fr((u0,a),(u1,a)),G+za if za<zb else G+zb,G+max(za,zb),"st_clear",1.2,1,.04,0,"cc_white",.06); continue
        n=int((u1-u0)/2.4); w=(u1-u0)/n
        eave=abs(a)>vn or abs(b)>vn                                                                             # slates over the galleries, boarded and painted white below; glass over the nave
        for i in range(n): x=u0+i*w; quad4(k,(x,a,G+za),(x+w,a,G+za),(x+w,b,G+zb),(x,b,G+zb),"slate" if eave else "st_clear"); k.beam((x,a,G+za-.1*eave),(x,b,G+zb-.1*eave),.05,gr if eave else "cc_white",4); k.beam((x+w/2,a,G+za),(x+w/2,b,G+zb),.025,"cc_white",4) if not eave else quad4(k,(x,a,G+za-.12),(x+w,a,G+za-.12),(x+w,b,G+zb-.12),(x,b,G+zb-.12),"white_wood")
        if eave: [k.beam((u0,a+(b-a)*q,G+za+(zb-za)*q-.18),(u1,a+(b-a)*q,G+za+(zb-za)*q-.18),.06,gr,4) for q in(.25,.5,.75)]
    for f,s in((Fr((u0,vn),(u0,-vn)),1),): Pn=Polygon([(0,G+H),(2*vn,G+H),(2*vn,G+H+3.9),(vn,G+H+7.4),(0,G+H+3.9)]); rel(k,f,Pn,-.02,0,"st_clear",sides=False); [rel(k,f,sbox(a-.04,G,a+.04,G+40).intersection(Pn),-.05,.05,"cc_white") for a in np.arange(.6,2*vn,1.2)]; rel(k,f,Pn.difference(Pn.buffer(-.2)),-.1,.15,gr)
    nb=8; w=(u1-u0-2)/nb
    for i in range(nb+1):
        x=u0+1+w*i
        for s in(1,-1):
            lathe(k,x,s*vn,G,[(.2,0),(.2,.5),(.12,.6),(.11,4.0),(.17,4.2),(.12,4.3),(.11,H+2.0),(.2,H+2.4),(.2,H+2.7)],10,gr)
            for q in(1,-1): 
                if u0<x+q*1.4<u1: tube(k,[(x,s*vn,G+H+.8),(x+q*.5,s*vn,G+H+1.9),(x+q*1.5,s*vn,G+H+2.55)],.05,gr,5)
            if i<nb: k.beam((x,s*vn,G+H+2.6),(x+w,s*vn,G+H+2.6),.12,gr,6); g=Fr((x,vn-.1),(x+w,vn-.1)) if s>0 else Fr((x+w,-vn+.1),(x,-vn+.1)); rbox(k,g,0,g.L,G+4.0,G+4.35,-5.4,0,"cc_white"); quad4(k,g(0,G+4.36,0),g(g.L,G+4.36,0),g(g.L,G+4.36,-5.4),g(0,G+4.36,-5.4),"cc_floor"); rbox(k,g,0,g.L,G+4.35,G+5.2,-.12,0,"cc_white"); rbox(k,g,0,g.L,G+5.2,G+5.3,-.2,.1,"cc_white"); rbox(k,g,0,g.L,G+4.36,G+5.0,-1.0,-.12,"cc_white",False); quad4(k,g(0,G+5.27,-.2),g(g.L,G+5.27,-.2),g(g.L,G+5.12,-1.0),g(0,G+5.12,-1.0),"st_clear"); nc=max(2,round(g.L/1.4)); [k.beam(g(g.L*q/nc,G+5.28,-.2),g(g.L*q/nc,G+5.13,-1.0),.035,"cc_white",4) for q in range(nc+1)]; rbox(k,g,0,g.L,G+5.0,G+5.14,-1.03,-.97,"cc_white"); [k.stamp(crates()[7+int(R_("dc",i,s,q)*8.99)] if R_("dc",i,s,q)<.35 else crates()[13+int(R_("dc",i,s,q,1)*2.99)],*g(g.L*(q+.5)/(nc*2),0,-.6)[:2],G+5.0,g.r,.42) for q in range(nc*2)]; tube(k,[g(0,G+5.62,.05),g(g.L,G+5.62,.05)],[.035,.035],"cc_brass",8); [lathe(k,*g(g.L*q/4,0,.05)[:2],G+5.3,[(.04,0),(.025,.05),(.025,.28),(.045,.32)],8,"cc_brass") for q in range(4)]; h=Fr(g(0,0,-3.4)[:2],g(g.L,0,-3.4)[:2]); shop(k,h,.1,h.L-.1,G+4.36,3.3,("mkg",i,s),"cc_white",MK[int(R_("mkn",i,s)*len(MK))],"old",False); BY.curtain(k,h,G+7.66,G+9.45,"st_clear",.62,1,.03,0,"cc_white",.05); shop(k,Fr(g(0,0,-2.1)[:2],g(g.L,0,-2.1)[:2]),0,g.L,G,3.9,("mk",i,s),gr,None,"old",False)
        k.beam((x,-vn,G+H+3.9),(x,0,G+H+7.3),.09,gr,6); k.beam((x,vn,G+H+3.9),(x,0,G+H+7.3),.09,gr,6); k.beam((x,-vn,G+H+4.0),(x,vn,G+H+4.0),.03,gr,4)
        if 0<i<nb: k.beam((x,0,G+H+7.2),(x,0,G+6.2),.015,"black_metal",4); ell(k,(x,0,G+6.0),(.3,.3,.18),"st_lamp",10,6)
    for i in range(14):
        x=u0+5+i*(u1-u0-9)/13.5
        if abs(x-1)<4: continue
        for j,v in enumerate((-4.4,0,4.4)):
            sd=("stall",i,j); c="d_%d"%(1+int(R_(sd)*6.99)); k.bx(x,v,G,3.8,2.2,.95,gr); k.bx(x,v,G+.95,4.0,2.5,.06,"cc_white"); [k.bx(x+a,v+b,G,.08,.08,2.6,gr) for a in(-1.85,1.85) for b in(-1.05,1.05)]; k.bx(x,v,G+2.55,4.1,2.6,.5,gr); k.bx(x,v,G+3.05,4.1,2.6,.12,c); [k.bx(x,v+q,G+2.51,3.3,.07,.035,"st_lamp") for q in(-.7,.7)]
            kd=int(R_(sd,"kind")*5); C=crates()
            for q in range(6):
                for y in(-.85,.85): e=R_(sd,q,y); j=int(e*6.99) if kd<2 else 7+int(e*2.99) if kd==2 else 10+int(e*2.99) if kd==3 else 13+int(e*2.99); k.stamp(C[j],x-1.6+q*.64,v+y,G+1.0,pi if y>0 else 0)
                k.stamp(C[7+int(R_(sd,q,"m")*8.99)],x-1.6+q*.64,v,G+1.0+.18*(kd<2))
            for s in(1,-1): g=Fr((x-2,v-1.31),(x+2,v-1.31)) if s>0 else Fr((x+2,v+1.31),(x-2,v+1.31)); words(k,g,MK[int(R_(sd,s)*len(MK))],2,G+2.68,1,"sh_letter",.02,size=.26)
    c=(1,0); W=4.4; k.bx(*c,G,W,W,5.7,"cc_white"); k.bx(*c,G+5.7,W+.5,W+.5,.14,"cc_white"); k.bx(*c,G+5.84,W+.4,W+.4,1.05,"slate",0,.36,.36)          # the superintendent's office: white painted timber, clock and copper cupola above
    for t in range(4):
        a=t*pi/2; n_=np.array([math.cos(a),math.sin(a)]); e=np.array([-n_[1],n_[0]]); g=Fr(np.array(c)+n_*W/2-e*W/2,np.array(c)+n_*W/2+e*W/2)
        for q in range(5): rbox(k,g,q*W/4-.07*(q>0),q*W/4+.07*(q<4),G,G+5.7,0,.06,"cc_white")
        for z in(0,2.6,3.55,5.55): rbox(k,g,0,W,G+z,G+z+.15,0,.07,"cc_white")
        for q in range(4):
            x=q*W/4; k.beam(g(x+.07,G+2.75,.03),g(x+W/4-.07,G+3.55,.03),.05,"cc_white",4)
            if q in(1,2) or t%2: rbox(k,g,x+.16,x+W/4-.16,G+3.85,G+5.35,.0,.02,"window"); rbox(k,g,x+W/8-.02,x+W/8+.02,G+3.85,G+5.35,.02,.05,"cc_white"); rbox(k,g,x+.16,x+W/4-.16,G+4.75,G+4.8,.02,.05,"cc_white")
            if q!=1: rbox(k,g,x+.16,x+W/4-.16,G+1.0,G+2.45,.0,.02,"window")
            else: rbox(k,g,x+.12,x+W/4-.12,G+.02,G+2.4,.0,.05,gr)
    k.bx(*c,G+6.6,1.5,1.5,1.75,"cc_white"); k.bx(*c,G+8.35,1.8,1.8,.14,"cc_white"); lathe(k,*c,G+8.49,[(.86,0),(.84,.3),(.62,.75),(.3,1.02),(.12,1.12),(.1,1.45),(.03,1.8)],16,"copper_green",merge=True,cap=False)
    for t in range(4): a=t*pi/2; n_=np.array([math.cos(a),math.sin(a)]); e=np.array([-n_[1],n_[0]]); o=np.array(c)+n_*.76; dial(k,Fr(o-e,o+e),G+7.55,.58)
    f=F0; g=Fr(f(f.L/2-vn,0,-.8)[:2],f(f.L/2+vn,0,-.8)[:2]); Pn=Polygon([(0,G+H),(2*vn,G+H),(2*vn,G+H+3.9),(vn,G+H+7.4),(0,G+H+3.9)]); rel(k,g,Pn,-.02,0,"st_clear",sides=False); [rel(k,g,sbox(a-.04,G,a+.04,G+40).intersection(Pn),-.05,.05,"cc_white") for a in np.arange(.6,2*vn,1.2)]; rel(k,g,Pn.difference(Pn.buffer(-.3)),-.2,.25,gr); [rel(k,g,sbox(0,G+H+z-.05,2*vn,G+H+z+.05).intersection(Pn),-.05,.05,gr) for z in(2.6,4.0)]; k.add([g(0,G+H+3.9,.2),g(vn,G+H+7.45,.2),g(vn,G+H+7.45,-9),g(0,G+H+3.9,-9),g(2*vn,G+H+3.9,.2),g(2*vn,G+H+3.9,-9)],[(0,1,2,3),(1,4,5,2)],"slate")
    L=f.L; w=L/3; d="st_grit"; y="st_yel"; O=[(w*.5,G+.6,3.6,5.4,"round"),(L/2,G,6.4,8.0,"round"),(w*2.5,G+.6,3.6,5.4,"round")]; wall(k,f,G-1.5,G+10.6,O,y)      # Trinity Street front
    for i,o in enumerate(O):
        surround(k,f,o,.75 if i==1 else .45,.3,d); I=Polygon(opoly(*o)); a=o[0]; n=len(opoly(*o)); Q=opoly(*o); k.add([f(*p,0) for p in Q]+[f(*p,-1.2) for p in Q],[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],d)
        if i==1:
            up=I.intersection(sbox(a-9,G+4.6,a+9,G+20)); rel(k,f,up,-.6,-.55,"st_clear",sides=False); bars=[LineString([(a,G+4.8),(a+5*math.cos(t),G+4.8+5*math.sin(t))]) for t in np.linspace(.2,pi-.2,11)]+[LineString([(a+r*math.cos(t),G+4.8+r*math.sin(t)) for t in np.linspace(0,pi,17)]) for r in(1.1,2.1,3.05)]; rel(k,f,shapely.union_all([b.buffer(.05) for b in bars]).intersection(up),-.6,-.45,gr); rbox(k,f,a-3.15,a+3.15,G+2.9,G+4.75,-.6,-.02,gr); words(k,f,"CARDIFF MARKET",a,G+4.0,5.4,"sh_letter",.02); words(k,f,"MARCHNAD CAERDYDD",a,G+3.2,5.4,"sh_letter",.02); rbox(k,f,a-.55,a+.55,G+6.0,G+7.2,-.6,-.35,"sh_letter"); [rbox(k,f,a+x-.06,a+x+.06,G,G+3,-.65,-.45,gr) for x in(-3.1,-1.4,1.4,3.1)]
        else: glaze(k,f,o,.5,3,3,"window",gr,d,.07)
    for a in(0,w,2*w,L): a=min(max(a,.6),L-.6); pilaster(k,f,a,G-1.5,G+10.4,1.1,.4,d)
    T.cornice(k,f,G+10.6,.6,.7,d); [T.gable_(k,f,a,w*.9,G+11.2,2.3,"tri",d,y) for a in(w*.5,w*2.5)]; rbox(k,f,w,2*w,G+11.2,G+12.4,-.4,.1,d); k.finish(col)
def st_davids_hall(col):
    k=K("st_davids_hall"); P=RAW("448e2").simplify(.8); R=ring("448e2",.8); G=G_(96,330); 
    for f in edges(R):
        out=f.n[0]*-.7+f.n[1]*-.6>-.2
        if f.L>5 and out: n=max(1,int(f.L/7)); [shop(k,f,f.L*j/n,f.L*(j+1)/n,G,5.0,("sdh",round(f.L),j),"cc_dark",None,"mod") for j in range(n)]
        else: k.add([f(0,G-1.5),f(f.L,G-1.5),f(f.L,G+5),f(0,G+5)],[(0,1,2,3)],"cc_rib")
    z=G+5; Q=P
    for j,(h,b,i) in enumerate(((3.6,1.3,0),(3.4,1.3,2.2),(3.2,1.2,4.4))):     # stepped foyers: dark glass between bands of ribbed concrete
        Q=P.buffer(-i,join_style=2) if i else P; Q=max(polys(Q),key=lambda p:p.area); q=[c[:2] for c in shapely.geometry.polygon.orient(Q,1.0).exterior.coords][:-1]
        for f in edges(q):
            if f.L<.4: continue
            rbox(k,f,0,f.L,z,z+b,-.3,.35,"cc_rib"); m=int(f.L/.5); [rbox(k,f,f.L*(x+.5)/m-.09,f.L*(x+.5)/m+.09,z+.05,z+b-.05,.35,.45,"cc_rib",False,False) for x in range(m)] if m else None
            BY.curtain(k,Fr(f(0,0,-.5)[:2],f(f.L,0,-.5)[:2]),z+b,z+b+h-.4,"cc_smoke",1.5,2,.05,0,"cc_dark",.08); rbox(k,f,0,f.L,z+b+h-.4,z+b+h,-.6,.05,"cc_rib")
        k.flat(Q,z+b+h,"roof_flat"); z+=b+h-.0
    x,y,a,b,r=obb(P); H=Polygon(circ(x-.8,y+3,29.5,8,r+pi/8)).intersection(P.buffer(-1.6,join_style=2)); h=[c[:2] for c in shapely.geometry.polygon.orient(max(polys(H),key=lambda p:p.area),1.0).exterior.coords][:-1]
    for f in edges(h):
        if f.L<.5: continue
        wall(k,f,z-.2,z+9.2,[],"cc_rib"); m=max(1,int(f.L/1.1)); [rbox(k,f,f.L*(q+.5)/m-.25,f.L*(q+.5)/m+.25,z,z+9.2,0,.35,"cc_rib") for q in range(m)]
    sloped(k,Polygon(h),z+9.2,.3,2.0,4.4,"lead","lead"); BY.plant(k,Polygon(h).buffer(-16),z+13.6,5,3); f=max((f for f in edges(R) if f.n[0]<-.6),key=lambda f:f.L); words(k,f,"ST DAVID'S HALL",f.L/2,G+5.35,9.5,"sh_letter",.5); k.finish(col)

# ================================================================= the Hayes: flats and shops, John Lewis, library
def cells(k,ring_,z0,nf,fh,style,seed,skip=None,bal=None):
    """flats: narrow full-height windows and coloured panels in a shifting rhythm, balconies stacked at one corner"""
    w0,pan=style
    for e,f in enumerate(edges(ring_)):
        if f.L<.8: continue
        n=max(1,int(round(f.L/1.55))); w=f.L/n; O=[]
        for j in range(nf):
            for i in range(n):
                r=R_(seed,e,i//1,j); o=(w*(i+.5),z0+j*fh+.35,w*.62,fh-.7,None)
                if r<.66: O.append(o); I=opoly(*o); k.add([f(*p,0) for p in I]+[f(*p,-.22) for p in I],[(q,(q+1)%4,(q+1)%4+4,q+4) for q in range(4)],"cc_dark"); k.add([f(*p,-.22) for p in I],[(0,1,2,3)],"window"); rbox(k,f,o[0]-o[2]/2,o[0]+o[2]/2,o[1]+.95,o[1]+1.0,-.2,-.12,"cc_dark")
                elif r<.88: rbox(k,f,o[0]-o[2]/2,o[0]+o[2]/2,o[1],o[1]+o[3],0,.05,pan)
        wall(k,f,z0,z0+nf*fh+.6,O,w0)
        for j in range(1,nf): rbox(k,f,0,f.L,z0+j*fh-.02,z0+j*fh+.02,-.01,.012,"cc_dark") if j%2==0 else None
        if bal and f.L>9 and f.n[0]*bal[0]+f.n[1]*bal[1]>.5:
            for j in range(nf-1):
                for a in((.2,3.6),(f.L-3.8,f.L-.4)) if bal[2]==2 else ((f.L-3.8,f.L-.4),): z=z0+j*fh+.1; rbox(k,f,a[0],a[1],z,z+.16,0,1.5,"cc_dark"); g=Fr(f(a[0],0,1.46)[:2],f(a[1],0,1.46)[:2]); rbox(k,g,0,g.L,z+.16,z+1.15,-.02,.02,"cc_green"); rbox(k,g,0,g.L,z+1.15,z+1.21,-.04,.04,"cc_steel"); [k.add([f(x,z+.16,0),f(x,z+.16,1.46),f(x,z+1.15,1.46),f(x,z+1.15,0)],[(0,1,2,3)],"cc_green") for x in a]
def st_davids(col):
    k=K("st_davids_hayes"); W=[(119,279),(149,214),(175,154),(183,141),(194,131),(206,125),(218,122),(240,122)]; F=[Fr(a,b) for a,b in zip(W,W[1:])]; H1,H2,H=5.4,9.9,11.4; S="cc_pink"; z0=lambda f:G_(*f(f.L/2,0,2)[:2])
    for i,f in enumerate(F):                                                   # two-storey shop base in pinkish stone with big green panes and a glass canopy
        G=z0(f); n=max(1,int(round(f.L/8.6))); w=f.L/n
        for j in range(n):
            a,b=w*j,w*(j+1); shop(k,f,a+.65,b-.65,G,H1-.3,("sd",i,j),"cc_dark",None,"mod",False); BY.curtain(k,Fr(f(a+.65,0,-.35)[:2],f(b-.65,0,-.35)[:2]),G+H1+.1,G+H2,"cc_green",2.4,1,.05,0,"cc_dark",.1); rbox(k,f,a,a+.65,G-1.5,G+H2,-.6,.05,S); rbox(k,f,b-.65,b,G-1.5,G+H2,-.6,.05,S)
        rbox(k,f,0,f.L,G+H1-.3,G+H1+.1,-.6,.05,S); rbox(k,f,0,f.L,G+H2,G+H,-.6,.05,S)
        rbox(k,f,.3,f.L-.3,G+H1-.35,G+H1-.27,.1,2.3,"st_clear"); [rbox(k,f,a-.04,a+.04,G+H1-.27,G+H1-.05,0,2.3,"cc_steel") for a in np.arange(1,f.L,2.9)]
    A=shapely.union_all([RAW("ce05c"),RAW("38374")]).buffer(.05); G=G_(150,240); inner=[p for p in polys(A)]
    for p in inner:
        k.flat(p,G+H-.4,"roof_flat"); back=p.difference(LineString(W).buffer(13.6))
        [k.prism(q,G+H-.5,G+16.6,S,"roof_flat") for q in polys(back) if q.area>20]
        for q in edges([c[:2] for c in shapely.geometry.polygon.orient(p.simplify(.5),1.0).exterior.coords][:-1]):
            if not any(abs(q.d@f.d)>.9 and LineString([f.p,f.q]).distance(Point((q.p+q.q)/2))<2 for f in F): wall(k,q,G-1.5,G+H,[],S)
    def blk(f,a0,a1,nf,kind,dep=14.5,o=-.9,bal=1,z=None):
        r=[f(a0,0,o)[:2],f(a1,0,o)[:2],f(a1,0,o-dep)[:2],f(a0,0,o-dep)[:2]]; r=[c[:2] for c in shapely.geometry.polygon.orient(Polygon(r),1.0).exterior.coords][:-1]; zz=z0(f)+H-.1 if z is None else z; t=kind=="t"; cells(k,r,zz,nf,3.05,(S,"cc_buff") if t else ("cc_white","cc_buff"),(round(f.L),round(a0)),bal=(*f.n,bal)); zt=zz+nf*3.05+.6; P=Polygon(r)
        k.flat(P,zt-.3,"roof_flat")
        if t: Q=P.buffer(-1.8,join_style=2); q=[c[:2] for c in shapely.geometry.polygon.orient(Q,1.0).exterior.coords][:-1]; [BY.curtain(k,g,zt-.3,zt+2.6,"window",1.5,1,.05,0,"cc_dark",.08) for g in edges(q)]; k.prism(P.buffer(.9,join_style=2),zt+2.6,zt+2.95,"cc_dark","roof_flat",True)
    blk(F[0],0,17,6,"t",45,bal=2); blk(F[0],17,38,5,"w",12.5,-1.6); blk(F[0],38,56,8,"t",45,bal=2); blk(F[0],56,F[0].L,5,"w",12.5,-1.6); blk(F[1],1,18.6,5,"w",12.5,-1.6); blk(F[1],18.6,36.6,8,"t",45,bal=2); blk(F[1],36.6,F[1].L-1,5,"w",12.5,-1.6); blk(F[2],1,F[2].L,8,"t",13); blk(F[3],0,F[3].L,8,"t",13); blk(F[4],0,F[4].L,8,"t",13); blk(F[5],0,F[5].L,5,"w",12.5); blk(F[6],0,F[6].L,5,"w",12.5,-1.4); k.finish(col)
def st_davids_centre(col):
    """the shopping centre behind: plain stone-clad volumes, its three public fronts and the long glazed roof of Grand Arcade"""
    k=K("st_davids_centre"); P=RAW("9333d").buffer(0); A=shapely.union_all([RAW("ce05c"),RAW("38374"),RAW("448e2")]).buffer(.3); g=P.difference(A); Z=G_(200,330); H=13.2; gl=RAW("a50fc"); PB=[p for i,p,_,_ in T.plots()]
    for p in polys(g):
        if p.area<60: continue
        p=p.simplify(.4); k.flat(p.difference(gl.buffer(.2)),Z+H,"roof_flat") if p.intersects(gl) else k.flat(p,Z+H,"roof_flat"); BY.plant(k,p.difference(gl.buffer(3)).buffer(-4),Z+H,11,26) if p.area>3000 else None
        for r in [p.exterior,*p.interiors]:
            for f in edges([c[:2] for c in r.coords][:-1] if r.is_ccw else [c[:2] for c in r.coords][:-1][::-1]):
                if f.L<.3: continue
                m=(f.p+f.q)/2; pub=(f.L>16 and ((m[1]>548 and f.n[1]>.5) or (m[0]<86 and 396<m[1]<430 and f.n[0]<0)))
                if pub: T.modern(k,f,dict(mod="clad",w="cc_pink",d="st_sand",nf=2,at=(.2,.5,.8),shop=["cc_dark"],gf=5.0),G_(*f(f.L/2,0,2)[:2]),("sdc",round(f.L))); wall(k,Fr(f(0,0,-.4)[:2],f(f.L,0,-.4)[:2]),Z+9,Z+H+.8,[],"cc_pink"); words(k,f,"ST DAVID'S",f.L/2,G_(*m)+10.2,6,"cc_dark",.1)
                else: wall(k,f,Z-3,Z+H+.8,[],"cc_rib" if R_(round(f.L*10))<.5 else "cc_pink")
    ax=LineString([(181,319),(205,262),(219,232),(240,187),(256,135)]); c=[np.array(p) for p in ax.coords]; r=5.6; zb=Z+19.6   # barrel of glass over Grand Arcade
    for a,b in zip(c,c[1:]):
        f=Fr(a,b); Q=[(r*math.cos(t),zb+.62*r*math.sin(t)) for t in np.linspace(0,pi,11)]; n=int(f.L/2.6)
        for (o,z),(o2,z2) in zip(Q,Q[1:]): quad4(k,f(0,z,o),f(f.L,z,o),f(f.L,z2,o2),f(0,z2,o2),"st_clear"); k.beam(f(0,z,o),f(f.L,z,o),.035,"cc_white",4)
        for i in range(n+1): tube(k,[f(f.L*i/n,z,o) for o,z in Q],.07,"cc_white",5)
        for s in(r,-r): rbox(k,f,0,f.L,Z+H-.2,zb,s-.3,s+.3,"cc_white")
        k.add([f(0,Z+5.5,-r),f(f.L,Z+5.5,-r),f(f.L,Z+5.5,r),f(0,Z+5.5,r)],[(0,1,2,3)],"sh_floor")
    k.finish(col)
def john_lewis(col):
    """glass prow rising to a point over the Hayes, stone-panelled store behind"""
    k=K("john_lewis"); P=RAW("f5d92").simplify(.5); G=G_(205,112); A=np.array([200.2,107.0]); B1=np.array([243.0,112.8]); B2=np.array([227.0,85.0]); C=np.array([241.0,68.0]); zt,zb=31.5,20.5; H=20.5; m="st_sand"
    wedge=Polygon([A,B2,C,B1]).buffer(0); body_=P.difference(Polygon([A+np.array([-9,9]),A+np.array([-9,-9]),B2-np.array([6,6]),C-np.array([5,3]),C,B1,B1+np.array([0,6])])); body_=max(polys(body_),key=lambda p:p.area)
    k.flat(body_,G+H-.5,"roof_flat"); BY.plant(k,body_.buffer(-6),G+H-.5,3,9)
    for f in edges([c[:2] for c in shapely.geometry.polygon.orient(body_,1.0).exterior.coords][:-1]):
        if f.L<.4: continue
        O=[]; wall(k,f,G-2,G+H,O,"cc_pink")
        for z in np.arange(G+5.2,G+H,1.55): rbox(k,f,0,f.L,z-.03,z+.03,-.02,.02,"cc_dark")
        if f.L>14: n=int(f.L/7.5); [shop(k,f,f.L*j/n+.3,f.L*(j+1)/n-.3,G,4.8,("jl",round(f.L),j),"cc_dark","","mod") for j in range(n)] if G-1.5<G_(*f(f.L/2,0,2)[:2])<G+1.5 else None; [ (rbox(k,f,f.L*(j+.35)/n,f.L*(j+.35)/n+1.1,G+7+3.1*((j*7)%3),G+9.2+3.1*((j*7)%3),-.0,.03,"window")) for j in range(n)]
        rbox(k,f,0,f.L,G+H-.1,G+H+.2,-.4,.12,m)
    top=lambda p:zb+(zt-zb)*max(0,1-np.hypot(*(np.array(p[:2])-A))/43.0)
    for f in(Fr(B1,A),Fr(A,B2),Fr(B2,C)):
        t0,t1=top(f.p),top(f.q); Pn=Polygon([(0,G+4.6),(f.L,G+4.6),(f.L,G+t1),(0,G+t0)]); n=max(1,int(round(f.L/1.9))); w=f.L/n
        for i in range(n):
            for j in range(12):
                c=sbox(i*w+.03,G+4.6+j*2.6,(i+1)*w-.03,G+4.6+(j+1)*2.6-.02).intersection(Pn)
                if not c.is_empty and c.area>.05: rel(k,f,c,-.05,0,("cc_smoke","cc_smoke","cc_g3","cc_g4")[int(R_("jl",i,j)*3.99)] if f.L>30 else "cc_smoke",sides=False)
            rel(k,f,sbox(i*w-.04,G+4,i*w+.04,G+60).intersection(Pn),0,.1,"cc_dark")
        for j in range(13): c=sbox(0,G+4.5+j*2.6,f.L,G+4.95+j*2.6).intersection(Pn); rel(k,f,c,-.05,.32,"cc_dark") if not c.is_empty else None
        k.add([f(0,G+t0,.35),f(f.L,G+t1,.35),f(f.L,G+t1+.5,.35),f(0,G+t0+.5,.35),f(0,G+t0+.5,-.6),f(f.L,G+t1+.5,-.6)],[(0,1,2,3),(3,2,5,4)],"cc_dark")
        BY.curtain(k,Fr(f(1 if f.q is not A else 0,0,-1.6)[:2],f(f.L,0,-1.6)[:2]),G,G+4.6,"cc_smoke",2.2,2,.06,0,"cc_dark",.1); [k.frustum(*f(x,0,-.6)[:2],G-1,G+4.6,.28,.28,"cc_steel",12) for x in np.arange(3,f.L,7.5)]
    k.add([(*A,G+zt),(*B2,G+top(B2)),(*C,G+top(C)),(*B1,G+top(B1))],[(0,1,2),(0,2,3)],"lead"); n=(A-(B1+B2)/2); n/=np.hypot(*n); e=np.array([-n[1],n[0]]); k.flat(wedge,G+4.6,"cc_dark")
    k.add([(*(A+n*1.1),G+4.4),(*(A+n*1.1),G+zt+1.8),(*(A-n*.4+e*.5),G+zt+1.2),(*(A-n*.4+e*.5),G+4.4),(*(A-n*.4-e*.5),G+zt+1.2),(*(A-n*.4-e*.5),G+4.4)],[(0,1,2,3),(1,0,5,4)],"cc_dark")   # leading edge fin
    for f,a in((Fr(B1,A),-3.0),(Fr(A,B2),2.6)): g=glyphs("John Lewis",.02); s=8.2/(g.bounds[2]-g.bounds[0]); a=f.L+a if a<0 else a; rel(k,f,shapely.transform(g,lambda v:np.column_stack([a-(v[:,1])*s,G+16.8+v[:,0]*s])),.33,.45,"sh_letter"); words(k,f,"John Lewis",f.L*.5,G+5.3,5.0,"sh_letter",.36)
    k.finish(col)
def library(col):
    """Central Library: six storeys of blue, turquoise and grey glass strips, bronze end wall with upright lettering, thin roof with a rail"""
    k=K("central_library"); R=ring("a81ef",.5); G=G_(180,104); H=25.0; fh=(H-5.0)/5; P=Polygon(R); m=["cc_g1","cc_g2","cc_g3","cc_g4","cc_g5","cc_smoke","cc_smoke","cc_g3"]
    for e,f in enumerate(edges(R)):
        if f.L<.3: continue
        bz=f.n[0]>.55 and f.n[1]>.2                                             # bronze-clad side facing John Lewis
        if bz:
            wall(k,f,G-1.5,G+H,[],"cc_bronze"); [rbox(k,f,0,f.L,G+z-.02,G+z+.02,0,.02,"cc_dark") for z in np.arange(2,H,1.6)]; n=int(f.L/3.2); [rbox(k,f,f.L*(i+.5)/n-.5,f.L*(i+.5)/n+.5,G+5.8+j*fh,G+7.8+j*fh,0,.03,"window") for i in range(1,n) for j in range(5) if R_(e,i,j)<.5]
            if f.L>12: g=glyphs("Llyfrgell Caerdydd",.02); s=11.0/(g.bounds[2]-g.bounds[0]); [rel(k,f,shapely.transform(glyphs(t,.02),lambda v:np.column_stack([a-v[:,1]*s,G+10+v[:,0]*s])),.02,.12,"sh_letter") for t,a in(("Llyfrgell Caerdydd",f.L-1.4),("Cardiff Library",f.L-3.0))]
            continue
        n=max(1,int(round(f.L/.95))); w=f.L/n; k.add([f(0,G+4.6,-.25),f(f.L,G+4.6,-.25),f(f.L,G+H,-.25),f(0,G+H,-.25)],[(0,1,2,3)],"cc_dark")
        for j in range(5):
            z=G+5.0+j*fh; i=0
            while i<n:
                q=min(n-i,1+int(R_("lib",e,i,j)*2.2)); r=R_("lb",e,i,j); c=m[int(r*7.99)]; up=1 if R_("lu",e,i,j)<.75 or j==4 else 1.5; o=.03+.1*R_("lo",e,i,j); rbox(k,f,i*w+.03,(i+q)*w-.03,z+.05,z+fh*up-.05,-.2,o,c); i+=q
            rbox(k,f,0,f.L,z-.07,z+.05,-.2,.02,"cc_dark")
        for i in range(0,n,2): rbox(k,f,i*w-.02,i*w+.02,G+5,G+H,.0,.22,"cc_g5" if R_(e,i)<.5 else "cc_g2",False,False)
        if f.L>6: u=max(1,int(f.L/6)); [shop(k,f,f.L*q/u,f.L*(q+1)/u,G,4.9,("lib",e,q),"cc_dark",("CAFFI","","LLYFRGELL")[q%3],"mod",q%3==0) for q in range(u)]
        else: BY.curtain(k,f,G-1,G+5,"cc_smoke",1.2,2,.05,0,"cc_dark",.08)
    k.prism(P.buffer(1.5,quad_segs=4),G+H,G+H+.35,"cc_dark","roof_flat",True); Q=[c[:2] for c in shapely.geometry.polygon.orient(P.buffer(1.1),1.0).simplify(.3).exterior.coords][:-1]
    for f in edges(Q): [k.beam(f(0,G+H+.35+h),f(f.L,G+H+.35+h),.035,"cc_steel",5) for h in(.5,1.05)]; [k.beam(f(a,G+H+.35),f(a,G+H+1.4),.03,"cc_steel",4) for a in np.arange(0,f.L,1.8)]
    BY.plant(k,P.buffer(-5),G+H+.35,4,5); k.finish(col)
def alliance(col):
    """Alliance (2009): a great leaning hoop of steel with yellow and blue enamel, and a tapering column"""
    k=K("alliance"); c=np.array([179.5,117.5]); G=G_(*c); e=np.array([.94,-.34]); n=np.array([.34,.94]); r=8.3; tl=math.radians(9); N=72; V=[]
    P=[(*(c+e*r*math.cos(t)+n*math.sin(tl)*(r*math.sin(t))),G+r-.35+r*math.sin(t)*math.cos(tl)) for t in 2*pi*np.arange(N+1)/N]
    for i in range(N): a=360*i/N; m="cc_yel" if 300<=a<352 else "cc_enam" if a<14 or a>=352 or 176<a<196 else "cc_steel"; tube(k,[P[i],P[i+1]],.26,m,10)
    q=c+e*-2.6-n*.6; lathe(k,q[0],q[1],G-.5,[(.36,0),(.5,2.5),(.62,6.5),(.6,9.5)],20,"cc_rust",merge=True); lathe(k,q[0],q[1],G+9.0,[(.6,0),(.52,3),(.38,7),(.2,12),(.05,17),(.01,18)],20,"cc_steel",merge=True,cap=False); [lathe(k,q[0],q[1],G+z,[(.64,0),(.64,.25)],20,"cc_dark") for z in(3.2,5.6,8.0)]; k.finish(col)

# ================================================================= theatre, chapel, cathedral, tower, Queens Arcade
def new_theatre(col):
    """red-brick drum with a stone colonnade between two domed turrets, iron and glass canopy, long white side wings"""
    k=K("new_theatre"); R=ring("5c715",1.2); G=G_(196,716); P=Polygon(R); rb="st_red"; c=np.array([186.2,731.0]); r=12.7; A=np.radians(np.linspace(-101,2,8)); C=[c+r*np.array([math.cos(a),math.sin(a)]) for a in A]; drum=Polygon([*C,c]).buffer(.01)
    for f in edges(R):
        if f.L<8.5: continue
        n=max(1,int(round(f.L/3.6))); w=f.L/n; O=[(w*(i+.5),G+z,1.2,h,None) for z,h in((5.3,2.2),(9.4,1.9)) for i in range(n) if i%3]; wall(k,f,G-1.6,G+13.2,O,"st_white"); [sash(k,f,o,"st_white","st_white") for o in O]; strg(k,f,G+4.6,.35,.25,"st_white"); T.cornice(k,f,G+12.6,.6,.6,"st_white"); rbox(k,f,0,f.L,G-1.6,G+.9,0,.1,"st_grit"); [rbox(k,f,w*(i+.5)-.7,w*(i+.5)+.7,G+1.2,G+3.4,0,.1,"sh_red") for i in range(1,n,3)]
    k.flat(P.difference(Point(c).buffer(r+7).difference(Point(c).buffer(r-.6))),G+13.2,"roof_flat"); X=P.buffer(-6); x,y,a,b,ro=obb(P); k.bx(x-10,y,G+13,24,20,7.5,"st_red2",ro); k.bx(x-10,y,G+20.5,24.6,20.6,.4,"roof_metal",ro)          # fly tower
    TC=t_column(4.6,.5,"ionic",B,16); ZC=G+10.0; h_=(A[1]-A[0])/2; U=[np.array([math.cos(a),math.sin(a)]) for a in A]
    def band(o0,o1,z0,z1,m=B): k.prism(Polygon([c+(r+o1/math.cos(h_))*u for u in U]+[c+(r+o0/math.cos(h_))*u for u in U[::-1]]),z0,z1,m,m,True)      # one mitred ring round the drum
    [band(-.1,o,z,z+h) for z,h,o in((G+4.4,.35,.2),(G+8.0,.3,.22),(ZC-.55,.6,.75),(ZC+4.6,.6,.72),(ZC+5.2,.3,1.05))]; band(-.4,-.2,ZC+5.2,ZC+6.0)
    for i,(p,q) in enumerate(zip(C,C[1:])):
        f=Fr(p,q); L=f.L; a=L/2; o1=(a,G+5.6,1.2,2.2,None); o2=(a,ZC+.7,1.3,3.0,None); d=(a,G+.05,L-.7,3.1,None); wall(k,f,G-1.5,G+4.4,[d],B); glaze(k,f,d,.3,3,1,"sh_red" if i%2 else "window","sh_red",B,.09); wall(k,f,G+4.4,ZC-.6,[o1],rb); sash(k,f,o1,B,rb,nx=2,nz=4); wall(k,f,ZC-.6,ZC+5.2,[o2],rb); sash(k,f,o2,B,rb,nx=2,nz=4)
        for x in(-.02,.42): g=f(x+.0,0,.42); k.stamp(TC,g[0],g[1],ZC,f.r)
        [rbox(k,f,x-.09,x+.09,ZC+5.0,ZC+5.2,.7,1.0,B) for x in np.arange(.2,L,.55)]; balus(k,f,ZC+5.5,1.15,o=.35,bay=L,m=B,sp=.36)
        cp=[f(0,G+4.25,0),f(L,G+4.25,0),f(L*1.24,G+4.0,2.9),f(-L*.24,G+4.0,2.9)]; k.add(cp,[(0,1,2,3)],"st_clear"); g=Fr(cp[3][:2],cp[2][:2]); rbox(k,g,0,g.L,G+3.75,G+4.35,-.06,.06,"black_metal"); rbox(k,g,0,g.L,G+4.35,G+4.55,-.02,.02,"black_metal"); [k.beam(f(x*L,G+4.2,0),g(x*g.L,G+4.02,0),.04,"black_metal",4) for x in(0,.5,1)]; k.beam(f(0,G+7.2,.05),g(0,G+4.3,0),.02,"black_metal",4); lathe(k,*g(g.L/2,0,.1)[:2],G+4.5,[(.04,0),(.04,.45),(.13,.5),(.17,.8),(.04,.95)],8,"sh_cream")
    f=Fr(c+r*np.array([math.cos(math.radians(-49.5)-.38),math.sin(math.radians(-49.5)-.38)]),c+r*np.array([math.cos(math.radians(-49.5)+.38),math.sin(math.radians(-49.5)+.38)])); g=glyphs("NEW THEATRE",.0); b=g.bounds; s=8.8/(b[2]-b[0])   # letters bent round the drum
    ph=lambda v:math.radians(-49.5)+(v[:,0]-(b[0]+b[2])/2)*s/(r+.3)
    for q,o,m in((g.buffer(.1/s),.36,"sh_letter"),(g,.40,"sh_red")):
        for p in polys(q):
            v,t=earcut(p.segmentize(.3)); a=ph(v); k.add(np.column_stack([c[0]+(r+o)*np.cos(a),c[1]+(r+o)*np.sin(a),G+8.4+v[:,1]*s]),t,m)
    k.flat(drum,ZC+5.4,"lead")
    for a in(A[0]-.17,A[-1]+.17):                                              # turrets
        x,y=c+(r-.6)*np.array([math.cos(a),math.sin(a)]); lathe(k,x,y,G-1.5,[(2.2,0),(2.2,ZC-G+7.0)],8,rb,pi/8,smooth=False); [lathe(k,x,y,z,[(2.2,0),(2.45,.15),(2.45,.4),(2.2,.5)],8,B,pi/8,smooth=False) for z in(G+4.4,G+9.5,ZC+5.0)]; z=ZC+5.5
        lathe(k,x,y,z,[(2.3,0),(2.3,.5),(1.35,.55),(1.35,2.4)],16,B); [k.stamp(t_column(2.1,.3,"doric",B,10),x+1.72*math.cos(t),y+1.72*math.sin(t),z+.5) for t in 2*pi*np.arange(8)/8]; lathe(k,x,y,z+2.6,[(2.0,0),(2.25,.2),(2.25,.4)],20,B); lathe(k,x,y,z+3.0,[(1.95,0),(1.85,.7),(1.45,1.4),(.8,1.9),(.2,2.1),(.18,2.7),(.02,3.4)],20,"lead",merge=True,cap=False)
    k.finish(col)
def tabernacle(col):
    k=K("tabernacle"); R=ring("d4fd4",1.0); G=G_(146,176); P=Polygon(R); cr="st_cream"; wh="st_white"; E=G+11.4
    f=next(f for f in edges(R) if f.n[0]>.6 and f.L>15); L=f.L; e=3.6; w=(L-2*e)/4; lo=[(e+w*(i+.5),G+.1,1.5,3.6,"round") for i in range(4)]+[(e/2,G+1.0,1.0,2.4,"round"),(L-e/2,G+1.0,1.0,2.4,"round")]; up=[(e+w*(i+.5),G+6.2,1.8,3.8,"round") for i in range(4)]+[(e/2,G+6.4,1.1,2.4,None),(L-e/2,G+6.4,1.1,2.4,None)]
    wall(k,f,G-1.5,E,lo+up,cr); [ (glaze(k,f,o,.4,2,1 if i<4 else 3,"cc_door" if i<4 else "cc_g1","cc_door" if i<4 else "dark_frame",wh,.06),surround(k,f,o,.24,.12,wh,sill=i>3)) for i,o in enumerate(lo)]; [(sash(k,f,o,wh,cr,nx=3 if i<4 else 2,nz=4,fr="dark_frame")) for i,o in enumerate(up)]
    for i in range(5): pilaster(k,f,e+w*i,G+5.2,E,.5,.16,wh); pilaster(k,f,min(max(e+w*i,e),L-e),G,G+4.6,.5,.2,wh)
    for a0,a1 in((0,e),(L-e,L)): rbox(k,f,a0,a1,E+.5,E+1.9,-1.0,.25,cr); rbox(k,f,a0-.1,a1+.1,E+1.9,E+2.15,-1.1,.45,wh); [rbox(k,f,x-.25,x+.25,G,E,0,.22,wh) for x in(a0+.3,a1-.3)]
    strg(k,f,G+4.6,.5,.35,wh); balus(k,f,G+5.1,.95,e,L-e,o=.12,m=wh,sp=.34); T.cornice(k,f,E,.55,.6,wh); rbox(k,f,e,L-e,E+.5,E+1.5,-.5,.1,cr); words(k,f,"TABERNACLE",L/2,E+.75,5.4,"cc_dark",.12)
    for g in edges(R):
        if g is f or (abs(g.d@f.d)>.95 and g.n@f.n>0 and g.L>15) or g.L<.3: continue
        n=int(g.L/3.6); O=[(g.L*(i+.5)/n,G+z,1.2,2.6,"round") for i in range(n) for z in(1.2,6.4)] if n else []; wall(k,g,G-1.5,E+.6,O,cr); [sash(k,g,o,wh,cr,False) for o in O]
    k.flat(P,E+.45,"lead"); sloped(k,P.buffer(-.8,join_style=2),E+.5,.5,1.5,3.4,"slate","lead"); g=Fr(f(-1,0,5.0)[:2],f(L+1,0,5.0)[:2]); z=G-.1; [rbox(k,g,a,a+.025,z,z+1.5,-.01,.015,"black_metal",False,False) for a in np.arange(0,g.L,.16) if abs(a-g.L/2)>1.4]; [rbox(k,g,a,b,z+h,z+h+.05,-.02,.02,"black_metal") for h in(.15,1.3) for a,b in((0,g.L/2-1.4),(g.L/2+1.4,g.L))]; [k.bx(*g(g.L/2+x,0)[:2],z,.5,.5,1.9,wh,g.r) for x in(-1.6,1.6)]; k.finish(col)
def cathedral(col):
    """St David's Cathedral (Charles Street): grey Pennant with red brick dressings, steep slates, corner tower with green copper spire"""
    P=RAW("9a47d"); x,y,a,b,ro=obb(P); k=K("st_davids_cathedral",(x,y),math.degrees(ro)); G=G_(300,446); g="cc_grey"; d="cc_red"; hu=a/2-1; hv=8.0; ze=G+9.5; zr=G+20.0; Q=k.loc(P); cv=0.6
    f=Fr((hu,cv-hv),(hu,cv+hv)); L=f.L; o=(L/2,G+6.2,4.2,8.4,"pt"); ops=[o,(L/2,G+.1,2.4,3.8,"pt"),(3.0,G+1.8,1.1,3.0,"pt"),(L-3.0,G+1.8,1.1,3.0,"pt")]; W=Polygon([(0,G-1.5),(L,G-1.5),(L,ze),(L/2,zr+.4),(0,ze)]).difference(shapely.union_all([Polygon(opoly(*q)) for q in ops])); v,t=earcut(W); k.add([f(p,z,0) for p,z in v],t,g)
    tracery(k,f,o,4,d,.45); [ (glaze(k,f,q,.4,2,1,"sh_red" if q[2]>2 else "window","sh_red" if q[2]>2 else "dark_frame",d),surround(k,f,q,.3,.12,d,key=False,sill=False)) for q in ops[1:]]; surround(k,f,o,.4,.16,d,key=False)
    rel(k,f,Polygon([(-.4,ze-.4),(0,ze-.4),(L/2,zr+.05),(L,ze-.4),(L+.4,ze-.4),(L/2,zr+.6)]),-.5,.2,d,back=True); [rbox(k,f,0,L,G+z,G+z+.16,0,.05,d) for z in(1.4,5.2)]; [rbox(k,f,p-.5,p+.5,G-1.5,ze-.6,0,.8,g) for p in(.4,L-.4,L/2-3.6,L/2+3.6)]; [rbox(k,f,p-.55,p+.55,ze-.6,ze-.2,0,.9,d) for p in(.4,L-.4,L/2-3.6,L/2+3.6)]
    quad4(k,(-hu,cv-hv-.4,ze-.4),(hu,cv-hv-.4,ze-.4),(hu,cv,zr),(-hu,cv,zr),"slate"); quad4(k,(hu,cv+hv+.4,ze-.4),(-hu,cv+hv+.4,ze-.4),(-hu,cv,zr),(hu,cv,zr),"slate")
    for s in(-1,1):
        q=Fr((-hu,cv-hv),(hu,cv-hv)) if s<0 else Fr((hu,cv+hv),(-hu,cv+hv)); n=8; w=q.L/n; O=[(w*(i+.5),G+3.0,1.5,5.0,"pt") for i in range(n)]; wall(k,q,G-1.5,ze,O,g)
        for i,o2 in enumerate(O): tracery(k,q,o2,2,d,.35); rbox(k,q,w*i-.4,w*i+.4,G-1.5,G+6.4,0,1.0,g); k.add([q(w*i-.4,G+6.4,1),q(w*i+.4,G+6.4,1),q(w*i+.4,G+8,0),q(w*i-.4,G+8,0)],[(0,1,2,3)],d)
        rbox(k,q,0,q.L,G+2.4,G+2.6,0,.06,d); rbox(k,q,0,q.L,ze-.3,ze,0,.15,d)
    e=Fr((-hu,cv+hv),(-hu,cv-hv)); W=Polygon([(0,G-1.5),(L,G-1.5),(L,ze),(L/2,zr),(0,ze)]); v,t=earcut(W); k.add([e(p,z,0) for p,z in v],t,g)
    s=2.9; tx,ty=hu-s+.6,cv-hv-1.4; zt=G+25.5; c=[(tx-s,ty-s),(tx+s,ty-s),(tx+s,ty+s),(tx-s,ty+s)]                       # tower
    for q in edges(c):
        O=[(s,G+19.2,1.0,3.6,"pt"),(s-1.4,G+19.2,.8,3.2,"pt"),(s+1.4,G+19.2,.8,3.2,"pt"),(s,G+8,.8,2.6,"pt")]; wall(k,q,G-1.5,zt,O,g); [ (glaze(k,q,o2,.3,1,1,"sh_black",None,d),surround(k,q,o2,.2,.08,d,key=False)) for o2 in O]; [rbox(k,q,-.1,2*s+.1,G+z,G+z+.3,-.1,.12,d) for z in(5,13,18.3,24.4)]; [rbox(k,q,p-.45,p+.45,G-1.5,G+23,0,.35,g) for p in(.45,2*s-.45)]; rbox(k,q,0,2*s,zt,zt+.9,-.4,.05,g); rbox(k,q,-.05,2*s+.05,zt+.9,zt+1.05,-.45,.12,d)
    lathe(k,tx,ty,zt+.2,[(2.5,0),(2.35,.5),(.05,9.5)],8,"copper_green",pi/8,smooth=False); k.beam((tx,ty,zt+9.5),(tx,ty,zt+11.6),.05,"copper_green",5); k.beam((tx-.5,ty,zt+10.9),(tx+.5,ty,zt+10.9),.05,"copper_green",5)
    r=[c_[:2] for c_ in shapely.geometry.polygon.orient(Q.simplify(.8),1.0).exterior.coords][:-1]; low=Q.simplify(.8).difference(sbox(-hu,cv-hv,hu+9,cv+hv))                                                    # chapels and sacristy
    for p in polys(low):
        if p.area>8: k.walls(p,G-1.5,G+4.6,g); sloped(k,p,G+4.6,.6,1.0,2.6,"slate","lead")
    k.finish(col)
def capital_tower(col):
    k=K("capital_tower"); R=ring("aaaf1",1.0); G=G_(36,675); fh=3.12; nf=25; P=Polygon(R)
    for e,f in enumerate(edges(R)):
        n=max(1,int(round(f.L/1.5))); w=f.L/n
        for j in range(1,nf):
            z=G+1.5+j*fh; k.add([f(0,z+1.2,-.3),f(f.L,z+1.2,-.3),f(f.L,z+fh,-.3),f(0,z+fh,-.3)],[(0,1,2,3)],"cc_dark")
            for i in range(n): k.add([f(i*w+.1,z+1.25,-.26),f((i+1)*w-.1,z+1.25,-.26),f((i+1)*w-.1,z+fh-.08,-.26),f(i*w+.1,z+fh-.08,-.26)],[(0,1,2,3)],("cc_g3","window","cc_smoke")[int(R_("cap",e,i,j)*2.99)])
            rbox(k,f,0,f.L,z-.05,z+1.2,-.3,.0,"cc_tower")
        for i in range(n+1): a=min(max(i*w,.1),f.L-.1); rbox(k,f,a-.1,a+.1,G+fh+1.4,G+1.5+nf*fh,-.05,.38,"cc_tower",True,True)
        rbox(k,f,0,f.L,G+1.5+nf*fh,G+3.0+nf*fh,-.4,.4,"cc_tower"); BY.curtain(k,Fr(f(0,0,-.8)[:2],f(f.L,0,-.8)[:2]),G-1,G+4.6,"cc_smoke",2,2,.06,0,"cc_dark",.1)
    z=G+1.5+nf*fh; k.flat(P,z+.4,"roof_flat"); k.prism(P.buffer(-6),z+.4,z+4.4,"cc_tower","roof_flat"); [k.beam((36+x,675+y,z+4.4),(36+x,675+y,z+4.4+h),.05,"cc_steel",5) for x,y,h in((-3,2,7),(2,-3,5),(4,3,9))]; k.finish(col)
def queens_arcade(col):
    k=K("queens_arcade"); R=ring("fb915",.8); P=Polygon(R); G=G_(45,528); H=11.0; f=next(f for f in edges(R) if f.n[1]>.8 and f.L>25); L=f.L; a0,a1=L*.40,L*.62
    for g in edges(R):
        if g is f or g.L<.3 or (g.n[1]>.8 and g.L>25): continue
        m=g(g.L/2,0,3); st=T.streets_()["Working Street"].distance(Point(m[:2]))<10 and g.L>5
        if st: T.modern(k,g,dict(mod="clad",w="st_sand",d="cc_dark",nf=2,fh=3.0,gf=4.6,at=(.5,)),G_(*m[:2]),("qa",round(g.L)))
        else: wall(k,g,G-1.5,G+H,[],"st_buff")
    k.flat(P,G+H-.3,"roof_flat"); BY.plant(k,P.buffer(-6),G+H-.3,8,9)
    for b0,b1,s in((0,a0,1),(a1,L,2)):
        u=2 if s==1 else 1; [shop(k,f,b0+(b1-b0)*i/u,b0+(b1-b0)*(i+1)/u,G,4.6,("qf",s,i),"cc_dark",None,"mod") for i in range(u)]; rbox(k,f,b0,b1,G+4.6,G+5.1,-.6,.3,"st_sand"); BY.curtain(k,Fr(f(b0+.5,0,-.3)[:2],f(b1-.5,0,-.3)[:2]),G+5.1,G+8.6,"cc_smoke",1.7,1,.05,0,"cc_dark",.1); rbox(k,f,b0,b0+.5,G+5.1,G+H,-.6,.1,"st_sand"); rbox(k,f,b1-.5,b1,G+5.1,G+H,-.6,.1,"st_sand"); rbox(k,f,b0,b1,G+8.6,G+H,-.6,.1,"st_sand"); rbox(k,f,b0-.4,b1+.4,G+H,G+H+.25,-2.5,1.6,"cc_dark")
    c=(a0+a1)/2; w=a1-a0; Pn=Polygon([(a0,G),(a1,G),(a1,G+H),(c,G+H+4.2),(a0,G+H)]); rel(k,f,Pn.difference(sbox(a0,G,a1,G+3)),-1.2,-1.2,"st_clear",sides=False)
    for x in np.linspace(a0,a1,7): rel(k,f,sbox(x-.05,G,x+.05,G+40).intersection(Pn),-1.25,-1.1,"cc_white")
    for z in(3.0,5.4,7.8,10.2,12.6): q=sbox(a0,G+z-.05,a1,G+z+.05).intersection(Pn); rel(k,f,q,-1.25,-1.1,"cc_white") if not q.is_empty else None
    for s in(a0,a1): quad4(k,f(s,G+H,-1.2),f(c,G+H+4.2,-1.2),f(c,G+H+4.2,-34),f(s,G+H,-34),"st_clear"); [k.beam(f(s,G+H,-o),f(c,G+H+4.2,-o),.06,"cc_white",4) for o in np.arange(1.2,34,2.4)]
    words(k,f,"QUEENS",c,G+5.7,w*.6,"sh_letter",.0); words(k,f,"ARCADE",c,G+4.4,w*.6,"sh_letter",.0); disc(k,f,c+.2,G+9.0,[(1.35,-.1),(1.35,.08),(.8,.08),(.8,-.1)],"cc_mag",28); rbox(k,f,c+.9,c+1.5,G+7.6,G+8.2,-.1,.08,"cc_mag")
    quad4(k,f(a0,G+.03,-1),f(a1,G+.03,-1),f(a1,G+.03,-36),f(a0,G+.03,-36),"sh_floor"); L_,R__=Fr(f(a0,0,-8)[:2],f(a0,0,-36)[:2]),Fr(f(a1,0,-36)[:2],f(a1,0,-8)[:2])
    for g,s in((L_,1),(R__,2)):
        [shop(k,g,g.L*i/4,g.L*(i+1)/4,G,4.4,("qi",s,i),"cc_dark",None,"mod",False) for i in range(4)]; rbox(k,g,0,g.L,G+4.4,G+H,-.4,.05,"cc_white"); rbox(k,g,0,g.L,G+4.5,G+4.7,0,1.6,"cc_white"); [rbox(k,g,x-.02,x+.02,G+4.7,G+5.7,1.5,1.55,"cc_steel",False,False) for x in np.arange(0,g.L,.6)]; rbox(k,g,0,g.L,G+5.7,G+5.78,1.48,1.58,"cc_steel")
    for s,o in((a0,1),(a1,-1)): quad4(k,f(s+o*.02,G,-1),f(s+o*.02,G,-8),f(s+o*.02,G+H,-8),f(s+o*.02,G+H,-1),"cc_white")
    [rbox(k,f,a0,a1,G+3.6,G+4.1,-o-.3,-o,"cc_white") for o in(36,)]; quad4(k,f(a0,G,-36),f(a1,G,-36),f(a1,G+H+4,-36),f(a0,G+H+4,-36),"st_buff"); [ell(k,f(c,G+H-.6,-o),(.35,.35,.2),"st_lamp",10,6) for o in(8,16,24,32)]; k.finish(col)

# ================================================================= street furniture
def statue(k,x,y,G,yaw,h=2.6,ped=2.6,m="cs_bronze" ,pm="st_grit",steps=2):
    for i in range(steps): s=4.6-1.2*i; k.bx(x,y,G-.5+.32*i,s,s,.5+.32,pm,yaw)
    z=G+.32*steps+.0; k.bx(x,y,z,1.7,1.7,.4,pm,yaw); k.bx(x,y,z+.4,1.35,1.35,ped-.8,pm,yaw,.94,.94); k.bx(x,y,z+ped-.4,1.6,1.6,.4,pm,yaw); fig(k,x,y,z+ped,h,yaw,"man",m)
def furniture(col):
    k=K("hayes_furniture"); S=T.streets_(); G=G_
    statue(k,105.6,283.6,G(105.6,283.6),math.radians(200),m="cc_bronze"); x,y=-38,514; g=G(x,y); [k.bx(x+a,y+b,g-.5,s,s*.8,h,"cc_rub",r,.8,.8) for a,b,s,h,r in((0,0,2.0,1.6,.3),(2.2,.8,1.2,1.2,1),(-2.0,-.9,1.1,1.0,.7),(.6,-2.1,1.0,.9,.2))]; fig(k,x,y,g+1.05,2.5,math.radians(190),"man","cc_bronze")   # Batchelor; Aneurin Bevan on his standing stones
    ax,ay,az=78,321.7,G(78,321.7); P=RAW("8c4a8"); r=[c[:2] for c in shapely.geometry.polygon.orient(P.simplify(.3),1.0).exterior.coords][:-1]                   # Hayes Island Snack Bar
    for f in edges(r):
        if f.L<1: continue
        n=max(1,int(f.L/1.6)); w=f.L/n; O=[(w*(i+.5),az+1.1,w*.8,1.4,None) for i in range(n)]; wall(k,f,az-1,az+3.0,O,"cc_mkt"); [glaze(k,f,o,.12,2,1,"window","sh_cream","cc_mkt",.04) for o in O]; rbox(k,f,.2,f.L-.2,az+.95,az+1.1,-.1,.35,"sh_cream"); g=Fr(f(-1.6,0,1.6)[:2],f(f.L+1.6,0,1.6)[:2]); rbox(k,g,0,g.L,az+2.75,az+3.3,-.08,.03,"sh_red"); words(k,g,"HAYES ISLAND SNACK BAR",g.L/2,az+2.88,g.L*.78,"sh_letter",.05); m=int(g.L/.32); [rel(k,g,Polygon(opoly(g.L*(i+.5)/m,az+2.5,.26,.28,None)).union(Point(g.L*(i+.5)/m,az+2.5).buffer(.13)),-.04,0,"cc_white") for i in range(m)]
    sloped(k,P.simplify(.3).buffer(1.6,join_style=2),az+3.25,.32,1.2,2.6,"cc_white","cc_white")
    for i,t in(("1e7b6","GENTLEMEN"),("498ba","LADIES")):                          # Victorian underground lavatories: glazed-brick well, stone kerb, iron railings and name arch
        P=RAW(i); r=[c[:2] for c in shapely.geometry.polygon.orient(P,1.0).exterior.coords][:-1]; g=G_(P.centroid.x,P.centroid.y); E=edges(r); end=min(E,key=lambda f:f.L+(0 if f.n[1]<0 else .5)); k.flat(P.buffer(-.2),g+.03,"st_grit")
        for f in E:
            if f is end: 
                for x in(.1,f.L-.1): k.bx(*f(x,0)[:2],g-.2,.16,.16,3.0,"cc_mkt",f.r); ell(k,f(x,g+2.95,0),(.16,.16,.2),"sh_cream",8,6)
                tube(k,[f(f.L/2+(f.L/2-.1)*math.cos(a),g+2.6+.55*math.sin(a),0) for a in np.linspace(0,pi,11)],.045,"cc_mkt",5); rbox(k,f,.15,f.L-.15,g+2.2,g+2.6,-.04,.04,"cc_mkt"); words(k,f,t,f.L/2,g+2.3,f.L*.7,"sh_letter",.05); continue
            rbox(k,f,0,f.L,g-.3,g+.42,-.3,0,"cc_lime"); [rbox(k,f,a-.012,a+.012,g+.42,g+1.5,-.16,-.13,"cc_mkt",False,False) for a in np.arange(.1,f.L,.14)]; [rbox(k,f,0,f.L,g+z,g+z+.045,-.17,-.12,"cc_mkt") for z in(.55,1.42)]; [ell(k,f(a,g+1.56,-.145),(.05,.05,.08),"cc_mkt",6,4) for a in np.arange(.1,f.L,1.12)]
    l=S["The Hayes"]; l=l if l.geom_type=="LineString" else max(l.geoms,key=lambda q:q.length); n=0
    for d in np.arange(12,l.length-6,24):                                      # tall bowed steel lamp arches with banners
        p=np.array(l.interpolate(d).coords[0][:2]); q=np.array(l.interpolate(d+1).coords[0][:2]); e=(q-p)/np.hypot(*(q-p)); nn=np.array([e[1],-e[0]]); s=1 if n%2 else -1; b=p+nn*s*5.5; g=G(*b)
        if any(b_.contains(Point(b)) for b_ in(RAW("8c4a8"),)): continue
        tube(k,[(*(b-nn*s*u),g+z) for u,z in((0,-.3),(-.25,2.5),(-.3,5),(0,7.2),(.9,9),(2.4,10.1),(4.2,10.3),(5.6,9.9))],[.16,.16,.15,.14,.12,.1,.08,.05],"cc_steel",8); ell(k,(*(b-nn*s*5.6),g+9.75),(.3,.3,.1),"st_lamp",8,4); c="d_%d"%(1+n%5); V=[(*(b-nn*s*1.0),g+8.6),(*(b-nn*s*2.6+e*.3),g+9.4),(*(b-nn*s*2.5+e*.4),g+6.4),(*(b-nn*s*1.0),g+5.4)]; k.add(V,[(0,1,2,3)],c); n+=1
    for (x,y) in((132,212),(120,240),(141,193),(150,172),(163,150),(170,128),(188,122),(60,545),(150,566),(215,590),(-20,522)):          # round black planters and drum seats
        g=G(x,y); lathe(k,x,y,g-.1,[(.55,0),(.95,.25),(1.1,.6),(1.05,.95),(.95,1.0),(.9,.85)],20,"cc_dark",merge=True,cap=False); k.frustum(x,y,g+.7,g+.8,.9,.9,"earth",16); [tube(k,[(x,y,g+.8),(x+.35*math.cos(t),y+.35*math.sin(t),g+1.5),(x+.9*math.cos(t),y+.9*math.sin(t),g+1.75)],[.05,.04,.01],"leaf",4) for t in 2*pi*np.arange(14)/14]
        [k.bx(x+2.4*math.cos(t),y+2.4*math.sin(t),g-.1,.9,.55,.55,"st_grit",t) for t in(1,2.6)]
    g=G(15,104); lathe(k,15,104,g-.3,[(1.5,0),(1.5,.5),(1.3,.6)],8,"st_grit",smooth=False); [k.bx(15+a,104+b,g+.2,.14,.14,6.4,"cc_mkt") for a in(-.95,.95) for b in(-.95,.95)]; k.bx(15,104,g+6.6,2.3,2.3,.3,"cc_mkt"); k.bx(15,104,g+.3,1.75,1.75,6.2,"st_clear"); k.bx(15,104,g+6.9,1.9,1.9,1.1,"cc_mkt",0,.2,.2); [dial(k,Fr((15+u[0],104+u[1]),(15+u[2],104+u[3])),g+4.6,.72) for u in((-.9,-.98,.9,-.98),(.98,-.9,.98,.9),(.9,.98,-.9,.98),(-.98,.9,-.98,-.9))]; [disc(k,Fr((14.2,104),(15.8,104)),.8,g+z,[(.5,-.1),(.5,.1),(.3,.1),(.3,-.1)],"sh_gold",14) for z in(1.4,2.5)]      # the old Pierhead clock works, St Mary Street
    for nme,off_,step in(("Queen Street",5.5,16),("Saint Mary Street",6.5,18),("High Street",4.5,16)):
        l=S[nme]
        for l in ([l] if l.geom_type=="LineString" else l.geoms):
            for j,d in enumerate(np.arange(8,l.length,step)):                    # benches, bins and bollards down the pedestrian streets
                p=np.array(l.interpolate(d).coords[0][:2]); q=np.array(l.interpolate(min(l.length,d+1)).coords[0][:2]); L=np.hypot(*(q-p))
                if L<.1: continue
                e=(q-p)/L; nn=np.array([e[1],-e[0]])*(1 if j%2 else -1); b=p+nn*off_*.62; g=G(*b); y_=math.atan2(e[1],e[0])
                if j%3==0: k.bx(b[0],b[1],g+.42,1.9,.5,.07,"cedar",y_); [k.bx(b[0]+e[0]*s,b[1]+e[1]*s,g,.08,.45,.42,"black_metal",y_) for s in(-.75,.75)]; k.bx(b[0]-nn[0]*.28,b[1]-nn[1]*.28,g+.55,1.9,.05,.4,"cedar",y_)
                elif j%3==1: lathe(k,b[0],b[1],g,[(.27,0),(.3,.1),(.3,.95),(.33,1.0),(.33,1.08),(.2,1.15)],12,"black_metal")
                else: [lathe(k,*(b+e*s)[:2],g,[(.1,0),(.1,.15),(.07,.2),(.07,.85),(.1,.9),(.06,1.05)],8,"black_metal") for s in(-1.6,0,1.6)]
    k.finish(col)
PARTS=dict(church=st_johns,oldlib=old_library,market=market,hall=st_davids_hall,hayes=st_davids,centre=st_davids_centre,johnlewis=john_lewis,library=library,alliance=alliance,theatre=new_theatre,tabernacle=tabernacle,cathedral=cathedral,capital=capital_tower,queens=queens_arcade,furniture=furniture)
def build(col):
    import cathays as CP
    mats(); only=os.environ.get("CC_ONLY"); [f(col) for n,f in PARTS.items() if not only or n in only.split(",")]
    import fit; has=lambda n:any(o.name==n for o in col.all_objects)                                 # heights from the laser survey: (modelled, measured)
    fit.refit(col,[dict(only=("john_lewis",),pts=[(0,0),(20,23.6),(30,28.4)],g=10.5),dict(only=("st_davids_cathedral",),pts=[(0,0),(14.4,16.4),(20,22.6),(37.4,33.6)],g=10.4),dict(only=("st_johns",),pts=[(0,0),(15,15),(42.6,40.3)],g=11.1),
        dict(only=("central_library",),fn=lambda x,y,z:z*(22.3+np.clip(x-166,-6,34)*.235)/26,g=9.8)])
    if has("st_davids_centre"): fit.restep(col,"9333d7",13.9,"cc_pink",only=("st_davids_centre",),P=RAW("9333d").buffer(0).difference(shapely.union_all([RAW("ce05c"),RAW("38374"),RAW("448e2")]).buffer(.3)),keep=RAW("a50fc"),bands=3.3,g=float(G_(200,330)))
    if has("queens_arcade"): fit.restep(col,"fb9156",11.6,"cc_buff",only=("queens_arcade",))
if __name__=="__main__":
    I=[]
    for i in IDS:
        p=RAW(i); r=[b["id"] for b in table("building") if b["id"].startswith(i) and geom_xy(b["geometry"]).centroid.distance(p.centroid)<3]; I+=r; print(i,r,round(p.area))
    json.dump({"exclude_ids":sorted(I)},open(os.path.splitext(os.path.abspath(__file__))[0]+".json","w"),indent=0)
