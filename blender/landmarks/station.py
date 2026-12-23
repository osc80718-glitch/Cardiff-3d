"""Cardiff Central station (Great Western Railway, 1932-34, Grade II) and Central Square around it.
From the map (OSM): every outline, platform, canopy, stair, lift, track and shelter. From Cadw's listing: the order of the front (3-bay end blocks with
pediments, Doric pilasters and Roman-bath lunettes, incised lettering over a Greek-key band, tied canopy, clock cupola on a slate roof), the grilled
parapets, Tuscan columns, boarded valances, cream Doulton tile on granite, weatherboarded hipped lift housings and the ribbed water tower.
Estimates: all heights except the big office blocks, positions of the platform buildings, trains, masts and the facades of the new buildings on the square."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cathays as CP
from cathays import *
import bay as BY
from bay import text_poly, ring_, plant
LV=([-20,50],[14.6,15.75])                                                      # track level: flat through the station, then up to the Penarth Road bridge
def zr(x): return np.interp(x,*LV)
def zp(x): return zr(x)+1.1                                                     # platform surface, .9 above the rail
FORM=[(-259.5,-197.5),(-194.4,-196.0),(-138.9,-197.4),(-128.5,-197.4),(-86.3,-195.7),(-79.2,-194.8),(-79.3,-192.0),(-46.4,-189.0),(-42.7,-191.6),(-38.2,-191.2),(-19.7,-188.6),(4.2,-182.9),(34.2,-174.2),(33.4,-171.0),(44.4,-167.7),
      (47.6,-151.1),(51.6,-130.2),(53.6,-117.0),(54.4,-109.7),(40.1,-110.2),(32.7,-99.4),(9.0,-116.5),(-41.4,-118.8),(-41.4,-119.3),(-99.9,-122.0),(-103.3,-121.2),(-103.4,-117.2),(-120.1,-118.1),(-130.4,-119.0),(-193.9,-122.5),(-248.4,-132.1),(-252.0,-129.6),(-267.6,-129.3)]
def foot(i,tol=.15): return BY.foot(i,tol)
def row(t,i):
    r=next(r for r in table(t) if r["id"].startswith(i)); return geom_xy(r["geometry"])
def xlay(k,P,zf,m,cell=8.0,up=True):
    """lay a polygon on a surface whose height depends on x"""
    for p in grid_split(P,cell):
        v,t=earcut(p); k.add(np.column_stack([v,zf(v[:,0])]),t if up else t[:,::-1],m)
def xwall(k,a,lo,hi,m,step=5.0):
    """upright strip along a path (outside on the right), top and bottom heights given as functions of (x, y)"""
    a=np.asarray(shapely.segmentize(LineString(a),step).coords); L=np.column_stack([a,lo(a[:,0],a[:,1])]); H=np.column_stack([a,hi(a[:,0],a[:,1])]); n=len(a)
    k.add(np.vstack([L,H]),[(i,i+1,i+1+n,i+n) for i in range(n-1)],m)
def mats():
    P=lambda n,c,r,m=0,k="plain":mat(n,c,r,m,kind=k)
    P("doulton",(222,212,186),.28,0,"slabs"); P("doulton_brown",(98,62,42),.35); P("stn_steel",(196,192,176),.5,.2); P("stn_dark",(66,72,72),.55,.3); P("valance",(206,198,176),.6,0,"boards"); P("canopy_sheet",(132,134,130),.62,.35,"ribs"); P("canopy_glass",(150,164,166),.25,0,"glass")
    P("stn_brick",(86,65,56),.9,0,"brick"); P("stn_blue_brick",(74,72,78),.85,0,"brick"); P("weatherboard",(150,140,116),.8,0,"boards"); P("letter_cut",(112,105,92),.95); P("platform_tar",(84,84,84),.92,0,"asphalt"); P("tactile",(190,170,120),.85); P("edge_white",(224,222,214),.7)
    P("sign_white",(226,226,222),.4); P("sign_blue",(38,54,100),.4); P("sign_dark",(20,22,26),.3); P("led_amber",(230,150,50),.4); P("nr_red",(176,38,40),.45); P("galv",(150,154,156),.5,.7); P("gwr_cream",(198,180,138),.75,0,"render"); P("gwr_brown",(86,54,38),.75,0,"render")
    P("gwr_green",(26,70,58),.22,.15); P("train_glass",(20,24,28),.07,.1); P("train_grey",(120,122,124),.5,.2); P("train_dark",(38,39,41),.7,.2); P("train_white",(206,208,208),.28,.05); P("tfw_red",(172,32,40),.3); P("train_roof",(92,94,96),.6,.2); P("yellow_end",(222,176,40),.4); P("lamp_warm",(236,226,196),.3); P("lamp_red",(150,24,24),.3)
    P("cs_stone",(200,195,184),.78,0,"ashlar"); P("cs_stone2",(180,175,164),.8,0,"ashlar"); P("cs_precast",(186,182,172),.85); P("cs_granite",(96,94,96),.4,0,"slabs"); P("cs_bronze",(112,100,86),.42,.6); P("cs_champagne",(148,142,132),.42,.55); P("cs_dark",(58,60,64),.45,.5); P("cs_glass",(78,100,112),.06,.3,"glass"); P("cs_white",(214,212,206),.6); P("soffit_wood",(150,108,72),.6,0,"boards"); P("wm_brick",(166,156,142),.85,0,"brick"); P("cladding_grey",(150,154,156),.45,.4,"ribs"); P("rail_top_",(150,150,150),.3,.9)
    P("dome_copper",(116,134,124),.65,.1); P("betty_bronze",(96,68,44),.42,.75)
@functools.lru_cache(None)
def glyphs(body,tol): g=text_poly(body,1.0); return g.simplify(tol) if tol else g
def words(k,f,body,a,z,w,m,o=.02,size=None):
    """lettering w metres wide centred at a, standing o out from the wall"""
    g=glyphs(body,0); b=g.bounds; s=w/(b[2]-b[0]) if size is None else size; flat=s<.45; g=glyphs(body,.03 if flat else .012); g=shapely.transform(g,lambda v:np.column_stack([a+(v[:,0]-(b[0]+b[2])/2)*s,z+(v[:,1]-b[1])*s])); rel(k,f,g,.0,o,m,sides=not flat); return (b[3]-b[1])*s
def double_arrow(k,f,a,z,h,m,o=.03):
    """the national rail symbol"""
    t=h*.13; w=h*.8; bars=[Polygon([(a-w,z+h*.30-t/2),(a+w,z+h*.30-t/2),(a+w,z+h*.30+t/2),(a-w,z+h*.30+t/2)]),Polygon([(a-w,z+h*.70-t/2),(a+w,z+h*.70-t/2),(a+w,z+h*.70+t/2),(a-w,z+h*.70+t/2)])]
    L=lambda p:LineString([(a+x*w,z+y*h) for x,y in p]).buffer(t*.55,cap_style="flat",join_style="mitre"); rel(k,f,shapely.union_all(bars+[L([(-.05,1.0),(.62,.70),(-.62,.30),(.05,0)])]),0,o,m)

# ====================================================================== the front: booking hall and its wings
HG=11.3                                                                          # paving level at the front doors
NE,NW,SW,SE=(-42.0,-105.9),(-100.7,-108.5),(-99.9,-122.0),(-41.4,-119.3)
def parapet(k,f,z,h=1.15,m=ST,sp=3.6,a0=0.0,a1=None,t=.34,grille="stn_dark"):
    """stone parapet pierced by square openings with iron grilles (front and back faces, coping)"""
    a1=f.L if a1 is None else a1; n=max(1,int(round((a1-a0)/sp))); w=(a1-a0)/n; O=[(a0+w*(i+.5),z+.22,min(1.5,w*.5),h-.5,None) for i in range(n)]; wall(k,f,z,z+h,O,m,a0,a1); b=Fr(f(a1,0,-t)[:2],f(a0,0,-t)[:2]); wall(k,b,z,z+h,[(a1-o[0],*o[1:]) for o in O],m)
    for a,z0,ww,hh,_ in O:
        k.add([f(a+x*ww/2,y,o) for o in(0,-t) for x,y in((-1,z0),(1,z0),(1,z0+hh),(-1,z0+hh))],[(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],m)
        for i in range(1,6): x=a-ww/2+ww*i/6; rbox(k,f,x-.015,x+.015,z0,z0+hh,-t*.6,-t*.4,grille,False,False)
        for i in range(1,3): y=z0+hh*i/3; rbox(k,f,a-ww/2,a+ww/2,y-.015,y+.015,-t*.6,-t*.4,grille)
    rbox(k,f,a0-.02,a1+.02,z+h,z+h+.16,-t-.06,.07,m)
def pilaster(k,f,a,z0,z1,w=.8,o=.24,m=ST):
    rbox(k,f,a-w/2-.09,a+w/2+.09,z0,z0+.3,0,o+.09,m); rbox(k,f,a-w/2,a+w/2,z0+.3,z1-.62,0,o,m); rbox(k,f,a-w/2-.03,a+w/2+.03,z1-.62,z1-.54,0,o+.04,m); rbox(k,f,a-w/2,a+w/2,z1-.54,z1-.3,0,o,m); rbox(k,f,a-w/2-.08,a+w/2+.08,z1-.3,z1-.17,0,o+.09,m); rbox(k,f,a-w/2-.13,a+w/2+.13,z1-.17,z1,0,o+.14,m)
def lunette(k,f,a,z,r):
    """Roman-bath window: half circle with two stone mullions and a keystone"""
    n=16; T=pi*np.arange(n+1)/n; O=[(a+r*math.cos(t),z+r*math.sin(t)) for t in T]; W=Polygon(O); rev=.42
    k.add([f(*p,0) for p in O]+[f(*p,-rev) for p in O],[(i,(i+1)%(n+1),(i+1)%(n+1)+n+1,i+n+1) for i in range(n+1)],ST)
    for x0,x1 in((-r,-r*.36),(-r*.30,r*.30),(r*.36,r)):
        m=8; g=W.intersection(sbox(a+x0,z,a+x1,z+r));
        for i in range(m//2):
            c=g.intersection(sbox(a+x0+(x1-x0)*i*2/m,z,a+x0+(x1-x0)*(i+1)*2/m,z+r))
            for j in range(3): rel(k,f,c.intersection(sbox(a-r,z+r*j/3+.03,a+r,z+r*(j+1)/3-.02)).buffer(-.02),0,-rev,"window",sides=False)
        for i in range(m//2+1): x=a+x0+(x1-x0)*i*2/m; h=math.sqrt(max(0,r*r-(x-a)**2)); rbox(k,f,x-.03,x+.03,z,z+h,-rev,-rev+.07,"dark_frame",False,False)
    for j in(1,2): y=r*j/3; h=math.sqrt(r*r-y*y); rbox(k,f,a-h,a+h,z+y-.03,z+y+.03,-rev,-rev+.07,"dark_frame",False)
    for s in(-1,1): x=a+s*r*.33; rbox(k,f,x-.17,x+.17,z,z+math.sqrt(r*r-(r*.33)**2)+.02,-rev,-.05,ST,False,False)
    A=Polygon([(a+(r+.32)*math.cos(t),z+(r+.32)*math.sin(t)) for t in T]).difference(W.union(sbox(a-r,z-1,a+r,z+.001))); rel(k,f,A,0,.1,ST); rbox(k,f,a-r-.35,a+r+.35,z-.24,z,0,.18,ST)
    rel(k,f,Polygon([(a-.2,z+r-.08),(a+.2,z+r-.08),(a+.33,z+r+.62),(a-.33,z+r+.62)]),0,.24,ST)
def pediment(k,f,a,w,z,h,o=.55,m=ST):
    T=Polygon([(a-w/2,z),(a+w/2,z),(a,z+h)]); I=T.buffer(-.3,join_style=2); rel(k,f,T.difference(I),-.5,o,m,back=True); rel(k,f,I,-.5,o*.35,m,back=True,sides=False)
    for s in(-1,1): k.add([f(a+s*(w/2+.1),z-.02,o+.08),f(a,z+h+.1,o+.08),f(a,z+h+.1,-.6),f(a+s*(w/2+.1),z-.02,-.6)],[(0,1,2,3) if s<0 else (3,2,1,0)],"lead")
def greek_key(k,f,a0,a1,z,h,m,o=.05):
    s=h*1.15; n=int((a1-a0)/s); s=(a1-a0)/n; t=h*.13; G=[]
    for i in range(n):
        x=a0+i*s; P=[(0,0),(0,1),(.8,1),(.8,.28),(.38,.28),(.38,.62)]; G.append(LineString([(x+u*s,z+v*h) for u,v in P]).buffer(t/2,cap_style="square",join_style="mitre")); G.append(LineString([(x,z),(x+s,z)]).buffer(t/2,cap_style="flat"))
    for g in G: rel(k,f,g,0,o,m)
def shopfront(k,f,a0,a1,z0,z1,name=None,col="sign_dark"):
    rbox(k,f,a0,a1,z1-.7,z1,-.05,.1,col); BY.curtain(k,Fr(f(a0,0,-.16)[:2],f(a1,0,-.16)[:2]),z0+.35,z1-.7,"cs_glass",1.35,1,.04,0,"dark_frame",.1); rbox(k,f,a0,a1,z0,z0+.35,-.2,-.06,"granite")
    if name: words(k,f,name,(a0+a1)/2,z1-.48,min(2.6,(a1-a0)*.6),"sign_white",.12)
def dial(k,f,z,r):
    """white clock face with black numerals and hands in a plain rim"""
    a=f.L/2; disc(k,f,a,z,[(r*1.12,0),(r*1.12,.1),(r*1.02,.14),(r,.07)],"stn_dark",32); disc(k,f,a,z,[(r,.06),(.001,.061)],"clock_white",32,False)
    for i in range(12): e=i*pi/6; x,y=math.sin(e),math.cos(e); w=r*.05*(1.5 if i%3==0 else 1); k.add([f(a+x*q+y*s*w,z+y*q-x*s*w,.075) for q,s in((r*.72,-1),(r*.72,1),(r*.92,1),(r*.92,-1))],[(0,1,2,3),(3,2,1,0)],"black_metal")
    for e,l,w in((math.radians(305),r*.55,.07),(math.radians(60),r*.82,.05)): x,y=math.sin(e),math.cos(e); k.add([f(a-x*.2*r+y*w*r,z-y*.2*r-x*w*r,.09),f(a-x*.2*r-y*w*r,z-y*.2*r+x*w*r,.09),f(a+x*l,z+y*l,.09)],[(0,1,2),(2,1,0)],"black_metal")
def hall(col):
    k=K("station_booking_hall",(0,0),0,HG); R=[NE,NW,SW,SE]; E=edges(R); f=E[0]; L=f.L; w=L/11; zE,hE=9.0,1.5; zP=zE+hE; can=4.55; cx=lambda i:w*(i+.5)
    for bi,e in enumerate(E):
        n=11 if bi in(0,2) else 3; bw=e.L/n; ops=[]; lun=[]
        if bi==0:
            ops=[(cx(i),.05,w-1.25,can-.5,None) for i in range(11)]; lun=[cx(i) for i in(0,1,2,8,9,10)]
        P=Polygon([(0,-1.6),(e.L,-1.6),(e.L,zP),(0,zP)],[opoly(*o) for o in ops]+[[(a+1.95*math.cos(t),6.25+1.95*math.sin(t)) for t in pi*np.arange(17)/16] for a in lun]); v,t=earcut(P); k.add([e(a,z,0) for a,z in v],t,ST)
        for a in lun: lunette(k,e,a,6.25,1.95)
        rbox(k,e,-.1 if bi in(0,2) else 0,e.L+(.1 if bi in(0,2) else 0),-1.6,.85,0,.12,"granite") if bi!=0 else [rbox(k,e,max(0,cx(i)-w/2),cx(i)-w/2+.62,-1.6,.85,0,.12,"granite") for i in range(11)]+[rbox(k,e,cx(i)+w/2-.62,cx(i)+w/2,-1.6,.85,0,.12,"granite") for i in range(11)]
        blocks=[(0,3),(8,11)] if bi==0 else [(0,n)] if bi in(1,3) else []
        for b0,b1 in blocks:
            for i in range(b0,b1+1): pilaster(k,e,min(max(i*bw,.5),e.L-.5),.85,zE,.86)
        if bi==2:                                                                # blind panelling faces the platforms
            for i in range(11): rel(k,e,Polygon(opoly(bw*(i+.5),4.9,bw-1.3,2.7,None)).difference(Polygon(opoly(bw*(i+.5),5.1,bw-1.7,2.3,None))),0,.07,ST)
            for i in range(12): pilaster(k,e,min(max(i*bw,.5),e.L-.5),4.4,zE,.7,.14)
        if bi==3: a=e.L/2; rel(k,e,Polygon(opoly(a,.85,3.0,5.9,"round",g=.3)).difference(Polygon(opoly(a,.85,3.0,5.9,"round"))),0,.14,ST); rel(k,e,Polygon(opoly(a,.85,3.0,5.9,"round")),0,.03,"render_cream",sides=False)
    # shops and doors behind the canopy
    names={0:None,1:"WHSmith",2:None,8:"Burger King",9:None,10:"Coffee"}
    for i in range(11):
        a=cx(i); o=(a,.05,w-1.25,can-.5,None); g=opoly(*o); k.add([f(*p,0) for p in g]+[f(*p,-.6) for p in g],[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)],ST)
        if 3<=i<=7: BY.curtain(k,Fr(f(a-w/2+.62,0,-.45)[:2],f(a+w/2-.62,0,-.45)[:2]),.05,can-.45,"cs_glass",1.02,2,.035,0,"door_bronze",.1); rbox(k,f,a-w/2+.62,a+w/2-.62,2.5,2.72,-.5,-.25,"door_bronze")
        else: shopfront(k,f,a-w/2+.64,a+w/2-.64,.05,can-.5,None,"sign_dark" if i%2 else "sign_blue")
    # lettering, Greek key band with medallions
    a0,a1=3*w+.6,8*w-.6; rel(k,f,sbox(a0,7.42,a1,8.86).difference(sbox(a0+.16,7.58,a1-.16,8.7)),0,.07,ST); words(k,f,"GREAT  WESTERN  RAILWAY",(a0+a1)/2,7.72,a1-a0-4.4,"letter_cut",.012)
    rbox(k,f,a0,a1,6.2,6.32,0,.1,ST); rbox(k,f,a0,a1,7.08,7.2,0,.1,ST)
    for i in range(5):
        b0,b1=3*w+i*w+.15,3*w+(i+1)*w-.15; c=(b0+b1)/2; b0=max(b0,a0); b1=min(b1,a1); greek_key(k,f,b0+.1,c-.62,6.45,.5,ST); greek_key(k,f,c+.62,b1-.1,6.45,.5,ST); disc(k,f,c,6.7,[(.42,0),(.42,.1),(.34,.13),(.30,.06),(.12,.12),(.001,.13)],ST,20)
    # entablature, parapet, pediments
    entab(k,[NE,NW,SW,SE],zE+.05,hE-.05,.62,ST,mod=True,sp=.55)
    O=off([NE,NW,SW,SE],.0);
    for bi,e in enumerate(E): rbox(k,e,0,e.L,zP,zP+1.0,-.4,.03,ST); rbox(k,e,-.05,e.L+.05,zP+1.0,zP+1.16,-.47,.12,ST)
    for c in(1.5*w,9.5*w): pediment(k,f,c,w*1.55,zP+.02,1.5);
    pediment(k,E[3],E[3].L/2,5.6,zP+.02,1.35)
    for a in(0,3*w,8*w,L): rbox(k,f,max(0,a-.55),min(L,a+.55),zP,zP+1.42,-.45,.1,ST); rbox(k,f,max(0,a-.62),min(L,a+.62),zP+1.42,zP+1.55,-.52,.17,ST)
    P=Polygon(R).buffer(-1.0,join_style=2); k.flat(Polygon(R).buffer(-.3,join_style=2),zP+.1,"lead"); sloped(k,P,zP+.2,.60,1.2,3.6)
    # cupola with four clocks
    c=foot("421aea2e").centroid; yaw=E[0].r; s=4.3; z=zP+1.9; q=lambda h:[(c.x+x*math.cos(yaw)-y*math.sin(yaw),c.y+x*math.sin(yaw)+y*math.cos(yaw)) for x,y in((-h,-h),(h,-h),(h,h),(-h,h))]
    k.prism(Polygon(q(s/2+.15)),z-1.6,z+1.5,"white_wood"); sweep(k,q(s/2+.15),[(0,z+1.35),(.2,z+1.45),(.24,z+1.62),(-.3,z+1.66)],"white_wood")
    k.prism(Polygon(q(s/2-.25)),z+1.5,z+4.1,"white_wood",top="lead")
    for e in edges(q(s/2-.25)):
        dial(k,e,z+2.78,.92)
        for a in(.22,e.L-.22): rbox(k,e,a-.2,a+.2,z+1.6,z+3.95,0,.09,"white_wood")
    sweep(k,q(s/2-.25),[(0,z+3.9),(.16,z+4.0),(.42,z+4.12),(.46,z+4.3),(-.4,z+4.42)],"white_wood"); k.flat(Polygon(q(s/2)),z+4.36,"lead"); z2=z+4.36
    lathe(k,c.x,c.y,z2,[(1.55,0),(1.55,.3),(1.42,.34)],8,"white_wood",yaw+pi/8,smooth=False)
    for i in range(8): a=yaw+pi/8+i*pi/4; lathe(k,c.x+1.28*math.cos(a),c.y+1.28*math.sin(a),z2+.34,[(.15,0),(.13,.1),(.12,1.5),(.17,1.62)],10,"white_wood")
    lathe(k,c.x,c.y,z2+.34,[(.85,0),(.85,1.62)],8,"dark_frame",yaw+pi/8,smooth=False); lathe(k,c.x,c.y,z2+1.94,[(1.42,0),(1.62,.1),(1.68,.26),(1.4,.3)],24,"white_wood")
    lathe(k,c.x,c.y,z2+2.22,[(1.42*math.cos(a),1.35*math.sin(a)) for a in np.linspace(0,1.4,9)],24,"dome_copper",merge=True); lathe(k,c.x,c.y,z2+3.5,[(.26,0),(.2,.2),(.24,.35),(.05,.6),(.03,1.7)],10,"dome_copper"); k.beam((c.x-.45,c.y,z2+4.7),(c.x+.45,c.y,z2+4.7),.025,"black_metal"); ell(k,(c.x,c.y,z2+5.2),(.1,.1,.1),"gold")
    canopy(k,E,w,can); k.finish(col)
def canopy(k,E,w,z):
    """steel canopy on lattice brackets, tied back to the wall, along the front and round the east end"""
    p=foot("43a250b5",.05).buffer(.02); hallp=Polygon([NE,NW,SW,SE]); p=polys(p.difference(hallp.buffer(.02)))[0]; k.prism(p,z,z+.42,"cs_white",top="roof_metal",bottom=True); k.flat(p.buffer(-.18),z-.012,"valance",up=False)
    for e,n in((E[0],11),(E[3],3)):
        d=2.55; bw=e.L/n
        for i in range(n+1):
            a=min(max(i*bw,.5),e.L-.5); q=lambda o,h:e(a,h,o); k.beam(q(.1,z+.45),q(d-.1,z+.45),.05,"stn_dark",5); k.beam(q(.1,z+1.0),q(d-.2,z+.55),.04,"stn_dark",5)
            for j in range(4): o0,o1=.1+j*.58,.39+j*.58; h=lambda o:z+1.0-(o-.1)/(d-.3)*.45; k.beam(q(o0,z+.45),q(o1,h(o1)),.022,"stn_dark",4); k.beam(q(o1,h(o1)),q(min(o0+.58,d-.15),z+.45),.022,"stn_dark",4)
            k.beam(q(.2,z+2.9),q(d-.3,z+.62),.035,"stn_dark",6); k.add([q(.26,z+2.6),q(.26,z+3.2)]+[e(a+.2,z+2.6,.26),e(a+.2,z+3.2,.26),e(a-.2,z+2.6,.26),e(a-.2,z+3.2,.26)],[(4,2,3,5)],"stn_dark")
        for i in range(n*2): a=e.L*(i+.5)/(n*2); q=e(a,z-.03,1.4); k.bx(q[0],q[1],z-.05,.9,.14,.035,"lamp_warm",e.r)
    f=E[0]; g=Fr(f(0,0,2.62)[:2],f(f.L,0,2.62)[:2]); c=f.L/2; rbox(k,g,c-8.2,c+8.2,z-.02,z+.94,-.1,.03,"sign_white"); double_arrow(k,g,c-7.0,z+.16,.62,"nr_red",.05); words(k,g,"Caerdydd Canolog",c-3.0,z+.3,5.2,"sign_dark",.05); words(k,g,"Cardiff Central",c+3.9,z+.3,4.8,"sign_dark",.05)
def wings(col):
    """Portland wing with old shop openings curving west, and the grilled retaining walls either side"""
    k=K("station_wings",(0,0),0,0); p=foot("8762ea7f",.05); main=polys(p.buffer(-.75,join_style=2).buffer(.75,join_style=2)); main=max(main,key=lambda q:q.area); thin=p.difference(main.buffer(.05)); T=15.7
    r=ring_(shapely.geometry.polygon.orient(main.simplify(.12),1.0))
    for f in edges(r):
        m_=np.array(f(f.L/2,0,.6)[:2]); near=Polygon([NE,NW,SW,SE]).distance(Point(m_))<.4 or m_[1]<-117; zg=float(min(ground_z(*f(0,0)[:2]),ground_z(*f(f.L,0)[:2])))
        n=int(f.L//4.0) if not near else 0; ops=[(f.L*(i+.5)/n,zg+.45,2.5,3.1,None) for i in range(n)] if n else []; wall(k,f,zg-1.5,T,ops,ST); rbox(k,f,0,f.L,zg-1.5,zg+.9,0,.1,"granite") if not n else [rbox(k,f,a,b,zg-1.5,zg+1.0,0,.1,"granite") for a,b in zip([0]+[o[0]+1.25 for o in ops],[o[0]-1.25 for o in ops]+[f.L])]
        for i,o in enumerate(ops): glaze(k,f,o,.4,3,2,"window","dark_frame",ST); surround(k,f,o,.2,.07,ST,False,False); rbox(k,f,o[0]-1.25,o[0]+1.25,o[1]+2.45,o[1]+3.1,-.36,-.05,("sign_dark","doulton_brown","gwr_green")[i%3])
        rbox(k,f,-.06,f.L+.06,T-.75,T-.5,0,.2,ST); rbox(k,f,-.03,f.L+.03,T-.5,T-.3,0,.12,ST)
        if not near and f.L>1.2: parapet(k,f,T,1.15)
        elif f.L>.4: rbox(k,f,0,f.L,T,T+.3,-.3,.03,ST)
    k.flat(main.buffer(-.02),T-.05,"paving_dark")
    for q in polys(thin):                                                         # boundary wall behind One Central Square
        if q.area<.8: continue
        a=np.asarray(q.exterior.coords)[:,:2]; zg=ground_z(a[:,0],a[:,1]); k.prism(q,float(zg.min())-1,float(zg.max())+2.6,"stn_brick","concrete")
    # east retaining wall with panels for advertisements
    path=[(32.7,-99.4),(9.0,-116.5),(-41.4,-118.75)]
    for j,(a,b) in enumerate(zip(path,path[1:])):
        f=Fr(a,b); n=max(1,int(round(f.L/5.6))); w=f.L/n; top=17.15
        k.add([f(x,z) for x,z in((0,9.5),(f.L,9.5),(f.L,top),(0,top))],[(0,1,2,3)],ST); rbox(k,f,0,f.L,9.5,12.5,0,.14,"granite"); rbox(k,f,0,f.L,top-.7,top-.42,0,.24,ST); rbox(k,f,0,f.L,top-.42,top-.2,0,.13,ST); parapet(k,f,top,1.15,sp=w/1.0)
        for i in range(n+1): x=min(max(i*w,.45),f.L-.45); rbox(k,f,x-.42,x+.42,9.5,top+1.2,0,.26,ST)
        for i in range(n):
            c=w*(i+.5); rel(k,f,sbox(c-w/2+.75,12.9,c+w/2-.75,16.1).difference(sbox(c-w/2+.95,13.1,c+w/2-.95,15.9)),0,.09,ST)
            if i%3!=1 and j: rbox(k,f,c-w/2+1.15,c+w/2-1.15,13.25,15.75,0,.05,("sign_blue","render_cream","stn_brick","gwr_green","sign_dark")[(i*7+j)%5])
    f=Fr((40.1,-110.2),(32.7,-99.4)); wall(k,f,9.5,17.4,[],"stn_brick"); f=Fr((54.4,-109.7),(40.1,-110.2)); wall(k,f,9.5,17.6,[],"stn_brick"); rbox(k,f,0,f.L,17.6,17.8,-.3,.08,"concrete"); k.finish(col)

# ====================================================================== the railway: formation, platforms, canopies
def tracks():
    """[(polyline)] of every track through the station"""
    Z=sbox(-275,-200,60,-100); out=[]
    for r in table("segment"):
        if r["subtype"]=="rail" and r["class"]=="standard_gauge":
            for g in shapely.get_parts(geom_xy(r["geometry"]).intersection(Z)):
                if g.geom_type=="LineString" and g.length>40: out.append(g)
    return out
def formation(col):
    k=K("station_formation",(0,0),0,0); F=Polygon(FORM); xlay(k,F.buffer(-.05),lambda x:zr(x)-.47,"ballast",10); g=lambda x,y:ground_z(x,y)-1.2; a=FORM
    i=lambda p:a.index(p); S=a[:i((44.4,-167.7))+1]; W=a[i((-103.3,-121.2)):]+a[:1]
    up=lambda h:(lambda x,y:zr(x)+h)
    for path,m,h in((S,"stn_brick",.95),(W,"stn_blue_brick",.95),([(44.4,-167.7),(47.6,-151.1),(51.6,-130.2),(53.6,-117.0),(54.4,-109.7)],"stn_blue_brick",-.4)):
        xwall(k,path,g,up(h),m)
        if h<0: continue
        c=polys(LineString(path).buffer(.24,cap_style="flat",join_style="mitre")); [xlay(k,q,lambda x,h=h:zr(x)+h+.16,"concrete",6) for q in c]
        for q in c:
            r=[*shapely.geometry.polygon.orient(q,1.0).exterior.coords]; xwall(k,r,up(h-.02),up(h+.16),"concrete")
        L=LineString(path); xwall(k,[tuple(v) for v in np.asarray(LineString(path[::-1]).coords)],up(-.5),up(h),m)      # inner face
        n=int(L.length//5.5)
        for j in range(1,n):                                                      # buttress piers
            s=L.length*j/n; p=L.interpolate(s); d=L.interpolate(min(s+.3,L.length)); e=math.atan2(d.y-p.y,d.x-p.x); x,y=p.x+.2*math.sin(e),p.y-.2*math.cos(e); zg=float(ground_z(x,y))-1
            if Polygon([NE,NW,SW,SE]).distance(p)>1.5: k.bx(x,y,zg,.9,.5,float(zr(x))+h-.35-zg,m,e)
        for s in np.arange(1,L.length,2.4):                                       # safety rail along the top
            p=L.interpolate(s); k.bx(p.x,p.y,float(zr(p.x))+h+.14,.06,.06,.75,"galv")
        for u in(.45,.88): c=np.asarray(shapely.segmentize(L,6).coords); [k.beam((*p,float(zr(p[0]))+h+.14+u-.12),(*q,float(zr(q[0]))+h+.14+u-.12),.025,"galv",4) for p,q in zip(c,c[1:])]
    k.finish(col)
STEPS=[((-75.95,-132.95),(-89.3,-133.5)),((-75.95,-132.95),(-62.6,-132.5)),((-75.2,-159.8),(-90.7,-160.6)),((-75.2,-159.8),(-60.3,-159.1)),((-74.3,-178.2),(-89.8,-178.9)),((-74.3,-178.2),(-58.8,-177.2))]     # foot, head of each stair (from the map)
def islands():
    U=lambda *q:max(polys(shapely.union_all([row("infrastructure",i).buffer(.15) for i in q]).buffer(.9,join_style=2).buffer(-1.05,join_style=2)),key=lambda p:p.area)
    P={"12":U("8fc96553","c0459bdc"),"34":U("10f0cf36","e7fb312c"),"67":U("fa7e5cb8","20e2f9da"),"8":U("9b702f79"),"0":U("11b9f8bc")}
    return {n:Polygon(p.exterior) for n,p in P.items()}
def platforms_(col,I):
    k=K("station_platforms",(0,0),0,0); wells=[LineString(s).buffer(1.45 if i<4 else 1.1,cap_style="flat") for i,s in enumerate(STEPS)]; well=shapely.union_all([w.buffer(.02) for w in wells]); z=lambda o:(lambda x:zp(x)+o)
    for n,p in I.items():
        q=p.difference(well); xlay(k,q.buffer(-.62),z(0),"platform_tar"); e=polys(q)[0] if len(polys(q))==1 else max(polys(q),key=lambda g:g.area); rim=p.difference(p.buffer(-.62)); xlay(k,rim.difference(p.buffer(-.55)),z(0),"concrete",10); xlay(k,p.buffer(-.55).difference(p.buffer(-.66)),z(.004),"edge_white",10); xlay(k,p.buffer(-.75).difference(p.buffer(-1.15)).difference(well),z(.006),"tactile",10)
        r=[*shapely.geometry.polygon.orient(p,1.0).exterior.coords]; xwall(k,r,lambda x,y:zr(x)-.6,lambda x,y:zp(x)-.12,"stn_blue_brick" if n in("0","8") else "pennant"); xwall(k,[*shapely.geometry.polygon.orient(p.buffer(.07,join_style=2),1.0).exterior.coords],lambda x,y:zp(x)-.13,lambda x,y:zp(x)+.001,"concrete")
    for i,((ax,ay),(bx,by)) in enumerate(STEPS):                                  # stairs down to the subway, tiled walls, 1930s iron rail
        a,b=np.array((ax,ay)),np.array((bx,by)); d=(b-a)/np.hypot(*(b-a)); nn=np.array((-d[1],d[0])); hw=1.45 if i<4 else 1.1; L=np.hypot(*(b-a)); ZP=float(zp(bx)); nst=24; r=4.15/nst; t=(L-1.4)/nst; yaw=math.atan2(d[1],d[0])
        for j in range(nst): c=b-d*(t*(j+.5)); k.bx(c[0],c[1],ZP-r*(j+1)-.3,t,2*hw,.3,"paving_dark",yaw)
        c=a+d*.7; k.bx(c[0],c[1],ZP-4.45,1.5,2*hw,.3,"paving_dark",yaw)
        for s in(-1,1):
            p,q=a+nn*s*hw,b+nn*s*hw; f=Fr(p,q) if s>0 else Fr(q,p); wall(k,f,ZP-4.5,ZP,[],"doulton"); rbox(k,f,0,f.L,ZP-3.3,ZP-3.1,-.0,.02,"doulton_brown"); w=Fr(p,q);
            for x in np.arange(0,w.L+.01,w.L/7): c=w(x,0,0); k.bx(c[0],c[1],ZP,.07,.07,1.1,"stn_dark",yaw)
            for h in(.2,.62,1.06): k.beam(w(0,ZP+h),w(w.L,ZP+h),.028,"stn_dark",5)
            for x in np.arange(.4,w.L,.8): k.beam(w(x,ZP+.62),w(x,ZP+1.06),.014,"stn_dark",4)
    k.finish(col); return well
def slices(P,x):
    g=P.intersection(LineString([(x,-300),(x,0)])); b=g.bounds; return (b[1],b[3]) if not g.is_empty else None
ZB=(4.15,4.55,5.85)                                                               # above the platform: valley gutter, outer edge, ridge
def canopies(col,I):
    """each island: a double-pitched roof between two rows of Tuscan columns, cantilevered awnings outside them, boarded valances"""
    for n,i in(("12","ee0b953f"),("34","21ff1052"),("67","31d72898")):
        k=K("station_canopy_"+n,(0,0),0,0); P=foot(i,.1); x0,_,x1,_=P.bounds; x0+=.3; x1-=.4; nb=int(round((x1-x0)/6.7)); X=np.linspace(x0,x1,nb+1); S=[slices(P,x) for x in X]; S=[s if s else S[j-1] for j,s in enumerate(S)]; V=[]
        for x,(y0,y1) in zip(X,S):
            c=(y0+y1)/2; h=(y1-y0)/2; v=min(2.75,h*.5); z=float(zp(x)); V.append([(x,c-h,z+ZB[1]),(x,c-v,z+ZB[0]),(x,c,z+ZB[2]),(x,c+v,z+ZB[0]),(x,c+h,z+ZB[1])])
        T=t_column(3.55,.27,"doric","stn_steel",12)
        lerp=lambda p,q,t:tuple(np.array(p)*(1-t)+np.array(q)*t)
        for j in range(nb):
            A,B=V[j],V[j+1]
            for s in range(4):
                a,b,c,d=A[s],B[s],B[s+1],A[s+1]; u=(np.array((0,0,.09)))
                if s in(1,2) and j%2==1:                                          # rooflights in alternate bays
                    e0,e1=(.32,.9) if s==1 else (.1,.68); sg=[(0,e0,"canopy_sheet"),(e0,e1,"canopy_glass"),(e1,1,"canopy_sheet")]
                else: sg=[(0,1,"canopy_sheet")]
                for t0,t1,m in sg: q=[lerp(a,d,t0),lerp(b,c,t0),lerp(b,c,t1),lerp(a,d,t1)]; k.add([np.array(p)+u for p in q],[(0,1,2,3)],m); k.add(q,[(3,2,1,0)],"cs_white" if m!="canopy_glass" else m)
                for t in((0.0,) if s in(1,2) else (0.33,.66)): k.beam(np.array(lerp(a,d,t))-(0,0,.06),np.array(lerp(b,c,t))-(0,0,.06),.045,"stn_steel",4)
            for s,sg in((0,-1),(4,1)):                                            # valance: boards with a sawn lower edge
                a,b=np.array(A[s]),np.array(B[s]); m=24; q=[a+(b-a)*t for t in np.linspace(0,1,m+1)]; o=np.array((0,sg*.05,0))
                for p,r in zip(q,q[1:]):
                    mid=(p+r)/2; f_=[p+o+(0,0,.16),p+o-(0,0,.42),mid+o-(0,0,.5),r+o-(0,0,.42),r+o+(0,0,.16)]; k.add(f_,[(0,1,2,3,4) if sg<0 else (4,3,2,1,0)],"valance"); k.add([v-2*o for v in f_],[(4,3,2,1,0) if sg<0 else (0,1,2,3,4)],"valance")
                k.beam(a+(0,0,.12),b+(0,0,.12),.06,"stn_dark",5)
            for s in(1,3): k.beam(np.array(A[s])+(0,0,.1),np.array(B[s])+(0,0,.1),.1,"stn_dark",5)
            for s in(1,3):                                                        # elliptical arched girder between columns
                a,b=np.array(A[s]),np.array(B[s]); m=10; E=[(t,.95-.72*math.sqrt(max(0,1-(2*t-1)**2))) for t in np.linspace(0,1,m+1)]
                for (t0,h0),(t1,h1) in zip(E,E[1:]):
                    p,q=a+(b-a)*t0,a+(b-a)*t1; k.add([p-(0,0,.02),q-(0,0,.02),q-(0,0,h1),p-(0,0,h0)],[(0,1,2,3),(3,2,1,0)],"stn_steel")
        for j,x in enumerate(X):
            A=[np.array(p) for p in V[j]]; z=float(zp(x))
            for s in(1,3): k.stamp(T,x,A[s][1],z); k.bx(x,A[s][1],z+3.5,.34,.34,.62,"stn_steel")
            for s,e in((1,0),(3,4)):                                              # tapered cantilever
                a,b=A[s],A[e]; k.add([a-(0,0,.02),b-(0,0,.05),b-(0,0,.2),a-(0,0,.95)],[(0,1,2,3),(3,2,1,0)],"stn_steel"); k.beam(a-(0,0,.95),b-(0,0,.2),.04,"stn_steel",5)
            a,b=A[1],A[3]; k.beam(a-(0,0,.05),b-(0,0,.05),.05,"stn_steel",5); [k.beam(a-(0,0,.05),A[2]-(0,0,.05),.05,"stn_steel",5) for a in(A[1],A[3])]; m=8; Q=[a+(b-a)*t for t in np.linspace(0,1,m+1)]; H=lambda t:(1-abs(2*t-1))*(ZB[2]-ZB[0])-.05
            for u in range(m): p=Q[u]+(0,0,0 if u%2==0 else H(u/m)); q=Q[u+1]+(0,0,0 if u%2==1 else H((u+1)/m)); k.beam(p-(0,0,.04 if u%2==0 else 0),q-(0,0,.04 if u%2==1 else 0),.022,"stn_steel",4)
            arc=[a+(b-a)*t-(0,0,.95-.8*math.sqrt(max(0,1-(2*t-1)**2))) for t in np.linspace(0,1,11)]; [k.beam(p,q,.035,"stn_steel",4) for p,q in zip(arc,arc[1:])]
            if j%2==0:
                for s in(1,3): k.bx(x,A[2][1]+(A[s][1]-A[2][1])*.5,z+3.5,1.3,.14,.08,"lamp_warm")
        for j in(0,nb): A=V[j]; sg=-1 if j==0 else 1; k.add([(p[0]+sg*.04,p[1],p[2]+.05) for p in A]+[(p[0]+sg*.04,p[1],p[2]-(.5 if s in(0,4) else .55)) for s,p in enumerate(A)],[((s,s+1,s+6,s+5) if sg<0 else (s+5,s+6,s+1,s)) for s in range(4)]+[((s+5,s+6,s+1,s) if sg<0 else (s,s+1,s+6,s+5)) for s in range(4)],"valance")
        k.finish(col)
def block(k,x0,x1,w,P,h=3.6,up=None):
    """single-storey platform building: granite plinth, cream Doulton tile, brown poster frames, mullioned windows, doors with oval lights"""
    s0,s1=slices(P,x0),slices(P,x1); c0,c1=np.array((x0,sum(s0)/2)),np.array((x1,sum(s1)/2)); d=(c1-c0)/np.hypot(*(c1-c0)); n=np.array((-d[1],d[0]))*w/2; Z=float(zp((x0+x1)/2)); R=[tuple(p) for p in(c0-n,c1-n,c1+n,c0+n)]; H=up or h
    for bi,f in enumerate(edges(R)):
        ops=[]; m=int(f.L//2.9) if bi in(0,2) else 0
        for i in range(m):
            a=f.L*(i+.5)/m
            if i%4==1: ops.append((a,Z+.02,1.15,2.45,None,"d"))
            elif i%4==3: rel(k,f,sbox(a-.85,Z+.95,a+.85,Z+2.75).difference(sbox(a-.75,Z+1.05,a+.75,Z+2.65)),0,.05,"doulton_brown"); rel(k,f,sbox(a-.75,Z+1.05,a+.75,Z+2.65),0,.02,("render_cream","sign_blue","gwr_green","stn_brick")[(i+int(x0))%4],sides=False)
            else: ops.append((a,Z+1.0,1.75,1.75,None,"w"))
        wall(k,f,Z-.3,Z+h,[o[:5] for o in ops],"doulton"); rbox(k,f,0,f.L,Z-.3,Z+.45,0,.05,"granite") if not ops else [rbox(k,f,a,b,Z-.3,Z+.45,0,.05,"granite") for a,b in zip([0]+[o[0]+.6 for o in ops if o[5]=="d"],[o[0]-.6 for o in ops if o[5]=="d"]+[f.L])]
        rbox(k,f,0,f.L,Z+2.95,Z+3.08,0,.03,"doulton_brown")
        for o in ops:
            if o[5]=="w": glaze(k,f,o[:5],.14,3,3,"window","white_wood","doulton",.05)
            else: a=o[0]; glaze(k,f,o[:5],.16,1,1,"door_bronze",None,"doulton"); t=2*pi*np.arange(14)/14; k.add([f(a+.2*math.cos(q),Z+1.5+.34*math.sin(q),-.14) for q in t],[tuple(range(14))],"window")
    Q=Polygon(R); k.flat(Q,Z+h,"roof_flat")
    if up:                                                                        # upper floor of the platform 3 and 4 building, rising through the canopy
        q=foot("c548279f",.2); r=ring_(q); z0,z1=Z+h-.4,Z+8.6
        for f in edges(r):
            m=int(f.L//2.5) if f.L>8 else 1; ops=[(f.L*(i+.5)/m,Z+6.0,1.35,1.75,None) for i in range(m)]; wall(k,f,z0,z1,ops,"stn_brick" if False else "render_cream")
            for o in ops: glaze(k,f,o,.16,3,3,"window","white_wood","render_cream",.04); rbox(k,f,o[0]-.8,o[0]+.8,o[1]-.14,o[1],0,.1,"concrete")
            for i in range(m+1): a=min(max(f.L*i/m,.2),f.L-.2); rbox(k,f,a-.2,a+.2,z0,z1+.75,0,.1,"render_cream")
            rbox(k,f,0,f.L,z1,z1+.5,-.25,.04,"render_cream"); rbox(k,f,0,f.L,z1+.5,z1+.62,-.3,.1,"concrete")
        cx,cy,L,W,ro=obb(q); k.gable(cx,cy,z1+.05,L-.3,W-.3,1.5,"slate",ro,"render_cream")
def furniture(col,I):
    """platform buildings, lift housings, shelters, seats, signs, clocks, lamps"""
    k=K("station_buildings",(0,0),0,0); A,B,C=I["12"],I["34"],I["67"]
    block(k,-141,-104,6.0,A); block(k,-36,-11,6.0,A); block(k,-146,-106,5.0,B); block(k,-36.4,-14.2,4.5,B,up=8); block(k,-143,-122,3.9,C); block(k,-116,-98,3.9,C)
    for i in("75e7317b","8c635ea2","f8d6f972","847ada97","09175d71","2a5f062e"):
        p=foot(i,.1); c=p.centroid; Z=float(zp(c.x)); R=ring_(p); k.prism(p,Z-.2,Z+4.4,"cladding_grey"); k.prism(p.buffer(.12,join_style=2),Z+4.4,Z+7.5,"weatherboard"); cx,cy,L,W,ro=obb(p); k.hip(cx,cy,Z+7.5,L,W,1.5,"slate",ro,.45); k.prism(p.buffer(.5,join_style=2),Z+7.42,Z+7.52,"white_wood",bottom=True)
        for f in edges(R):
            if f.L>4.5 and abs(f.n[1])>.8: a=f.L/2; rbox(k,f,a-.75,a+.75,Z,Z+2.2,0,.05,"stn_dark"); rbox(k,f,a-.62,a-.02,Z+.02,Z+2.1,.03,.07,"galv"); rbox(k,f,a+.02,a+.62,Z+.02,Z+2.1,.03,.07,"galv"); words(k,f,"Lift",a,Z+2.35,.7,"sign_dark",.02)
    for i in("7b0e9a6b","9df2c2e9","a57cb749","e3f34f0a","8bd27ab6"):              # glazed waiting shelters
        p=foot(i,.1); Z=float(zp(p.centroid.x)); k.prism(p.buffer(.25,join_style=2),Z+2.45,Z+2.6,"stn_dark",bottom=True)
        for f in edges(ring_(p)):
            if f.L>4 and ((f.n[1]<0)==(i!="8bd27ab6")): continue
            BY.curtain(k,f,Z+.12,Z+2.45,"fin_glass",1.25,1,.03,0,"stn_dark",.06)
        cx,cy,L,W,ro=obb(p); k.bx(cx,cy,Z+.42,L*.8,.4,.06,"stn_dark",ro)
    r=np.random.default_rng(8); well=shapely.union_all([LineString(s).buffer(2.2) for s in STEPS])
    for n,P in I.items():
        x0,_,x1,_=P.bounds; can=n in("12","34","67")
        for j,x in enumerate(np.arange(x0+6,x1-4,7.6)):
            s=slices(P,x)
            if not s or s[1]-s[0]<4: continue
            c=sum(s)/2; Z=float(zp(x)); free=not well.contains(Point(x,c))
            if free and j%2==0:                                                   # back-to-back seats
                for sg in(-1,1): y=c+sg*(1.9 if can and s[1]-s[0]>8 else .5); k.bx(x,y,Z+.42,2.4,.42,.05,"stn_dark"); k.bx(x,y-sg*.24,Z+.5,2.4,.05,.45,"stn_dark"); [k.bx(x+q,y,Z,.07,.4,.42,"galv") for q in(-1,1)]
            elif free and j%4==1: k.frustum(x,c+1.2,Z,Z+.95,.25,.25,"stn_dark",10)
            if j%5==2:                                                            # station name on posts or hung from the canopy
                y=c if not can else (s[1]-1.6 if j%2 else s[0]+1.6); h=Z+2.75
                for sg in(-1,1): f=Fr((x-1.5,y-.05),(x+1.5,y-.05)) if sg<0 else Fr((x+1.5,y+.05),(x-1.5,y+.05)); rbox(k,f,0,3,h,h+.86,0,.02,"sign_white"); words(k,f,"Caerdydd Canolog",1.5,h+.52,2.15,"sign_blue",.03); words(k,f,"Cardiff Central",1.5,h+.14,1.85,"sign_dark",.03)
                if not can: [k.bx(x+q,y,Z,.08,.08,3.5,"stn_dark") for q in(-1.4,1.4)]
                else: [k.beam((x+q,y,h+.86),(x+q,y,Z+4.3),.02,"stn_dark",4) for q in(-1.2,1.2)]
            if can and j%6==4:                                                    # departure screens
                for sg in(-1,1):
                    f=Fr((x-.12,c+2.0),(x-.12,c+.6)) if sg<0 else Fr((x+.12,c+.6),(x+.12,c+2.0)); rbox(k,f,0,1.4,Z+2.7,Z+3.45,-.12,.0,"sign_dark")
                    for q in range(5): rbox(k,f,.12,.12+float(r.uniform(.5,1.1)),Z+2.8+q*.12,Z+2.86+q*.12,0,.012,"led_amber")
        for x in np.arange(x0+4,x1-2,16.0):                                       # concrete lamp standards where there is no canopy
            if can and -186<x<4: continue
            s=slices(P,x)
            if s: c=sum(s)/2; Z=float(zp(x)); k.frustum(x,c,Z,Z+5.6,.13,.08,"concrete",8); k.bx(x,c,Z+5.55,1.5,.16,.1,"concrete"); [k.bx(x+q,c,Z+5.45,.5,.24,.1,"lamp_warm") for q in(-.6,.6)]
    for n,q in(("1",(-52,-126.6)),("2",(-52,-137.3)),("3",(-52,-153.8)),("4",(-52,-164.0)),("6",(-72,-172.8)),("7",(-72,-183.0))):
        Z=float(zp(q[0]))+2.7; [(rbox(k,f,0,.8,Z,Z+.8,0,.02,"sign_blue"),words(k,f,n,.4,Z+.16,.0,"sign_white",.035,size=.62)) for f in(Fr((q[0]-.06,q[1]+.4),(q[0]-.06,q[1]-.4)),Fr((q[0]+.06,q[1]-.4),(q[0]+.06,q[1]+.4)))]; k.beam((*q,Z+.8),(*q,Z+1.6),.02,"stn_dark",4)
    k.finish(col)
def wires(col,T):
    """25 kV overhead line: portals at the ends and between the canopies, contact and catenary wires"""
    k=K("station_overhead_line",(0,0),0,0); el=[t for t in T if t.length>200]
    def mast(x,y,zb,h): k.bx(x,y,zb,.3,.3,h,"galv")
    def boom(x,y0,y1,z):
        n=max(2,int((y1-y0)/1.4)); Y=np.linspace(y0,y1,n+1); [k.beam((x+s,y0,z+q),(x+s,y1,z+q),.045,"galv",4) for s in(-.2,.2) for q in(0,.7)]; [k.beam((x+s,a,z+(0 if i%2 else .7)),(x+s,b,z+(.7 if i%2 else 0)),.025,"galv",4) for i,(a,b) in enumerate(zip(Y,Y[1:])) for s in(-.2,.2)]
        for t in el:
            g=t.intersection(LineString([(x,y0),(x,y1)]))
            if g.is_empty: continue
            y=g.centroid.y; zc=float(zr(x))+5.0; k.beam((x,y+.9,z),(x,y+.9,zc+1.1),.03,"galv",5); k.beam((x,y+.9,zc+1.1),(x,y,zc+1.05),.025,"galv",4); k.beam((x,y+.9,zc+.2),(x,y,zc),.02,"galv",4); k.beam((x,y+.9,zc+1.2),(x,y+.9,zc+.95),.06,"doulton_brown",6)
    X=[-236,-196,-150,-100,-50,12,42]
    for x in X:
        zb=float(zr(x)); y=sorted(g.centroid.y for t in el for g in [t.intersection(LineString([(x,-200),(x,-100)]))] if not g.is_empty)
        if not y: continue
        if x in(-150,-100,-50):
            spans=[(slices(foot("21ff1052"),x)[1]-.55,slices(foot("ee0b953f"),x)[0]+.55),(slices(foot("31d72898"),x)[1]-.55,slices(foot("21ff1052"),x)[0]+.55)]
            for a,b in spans: [mast(x,q,zb+1.0,6.6) for q in(a,b)]; boom(x,a,b,zb+6.7)
        else: a,b=y[0]-3,y[-1]+3; [mast(x,q,zb-.6,8.2) for q in(a,b)]; boom(x,a,b,zb+6.8)
    for t in el:
        P=[]
        for x in [-262]+X+[52]:
            g=t.intersection(LineString([(x,-205),(x,-100)]))
            if not g.is_empty: P.append((x,g.centroid.y))
        for a,b in zip(P,P[1:]):
            n=max(2,int((b[0]-a[0])/6)); q=[]
            for s in np.linspace(0,1,n+1): x=a[0]+(b[0]-a[0])*s; g=t.intersection(LineString([(x,-205),(x,-100)])); y=g.centroid.y if not g.is_empty else a[1]+(b[1]-a[1])*s; q.append((x,y,float(zr(x))+5.0,1.05-.75*4*s*(1-s)))
            for u,v in zip(q,q[1:]): k.beam(u[:3],v[:3],.012,"black_metal",3); k.beam((*u[:2],u[2]+u[3]),(*v[:2],v[2]+v[3]),.012,"black_metal",3); k.beam(u[:3],(*u[:2],u[2]+u[3]),.006,"black_metal",3)
    k.finish(col)
def water_tower(col):
    """1932 tower: six concrete ribs with brick between, bracketed tank, small drum on top; repainted in GWR brown and beige in 2012"""
    c=foot("dfd877b9").centroid; G=float(ground_z(c.x,c.y)); k=K("station_water_tower",(0,0),0,G); r=3.0; H=9.3
    lathe(k,c.x,c.y,-1.5,[(r-.25,0),(r-.25,H+1.6)],6,"stn_brick",smooth=False)
    for i in range(6):
        a=i*pi/3; e=np.array((math.cos(a),math.sin(a))); p=np.array((c.x,c.y))+e*r; k.bx(p[0],p[1],-1.5,.95,.7,H+1.5,"gwr_brown",a)
        F=Fr((c.x-e[1]*0,c.y),(c.x+e[0]*10,c.y+e[1]*10)); rel(k,F,Polygon([(r-.2,H-1.7),(r+.45,H-1.7),(r+1.15,H),(r-.2,H)]),-.3,.3,"gwr_brown",back=True)
    k.bx(c.x+.9*r*math.cos(-pi/6),c.y+.9*r*math.sin(-pi/6),0,.25,1.1,2.2,"wood_dark",-pi/6)
    lathe(k,c.x,c.y,H,[(4.1,0),(4.2,.12),(4.2,.45),(3.95,.5),(3.95,4.3),(4.1,4.35),(4.2,4.5),(4.2,4.75),(3.7,4.85),(1.5,5.05)],40,"gwr_cream"); lathe(k,c.x,c.y,H+.5,[(3.97,0),(3.97,.7)],40,"gwr_brown",cap=False); lathe(k,c.x,c.y,H+4.95,[(1.35,0),(1.35,1.9),(1.5,1.95),(1.5,2.1),(.2,2.35)],24,"gwr_cream"); k.finish(col)

# ====================================================================== trains
def carriage(L,cab=0,livery="gwr",pant=False):
    """one vehicle centred on 0, rails at z=0, along x; cab=+1/-1 puts the driver's end there"""
    k=K("t"); hw,zt,zb=(1.35,3.95,.95) if livery=="gwr" else (1.4,3.8,.95); body,band={"gwr":("gwr_green","train_glass"),"tfw":("train_white","train_glass")}[livery]
    sec=[(-1.0,zb),(-hw*.985,zb+.35),(-hw,2.0),(-hw*.975,2.95),(-hw*.86,3.5),(-hw*.55,zt-.08),(0,zt)]; sec=sec+[(-y,z) for y,z in sec[-2::-1]]; n=len(sec); nose=4.6 if livery=="gwr" else 1.5
    A={"gwr":[(0,.50,1.72,.62),(.10,.62,1.92,.52),(.35,.72,2.12,.48),(.9,.83,2.44,.48),(1.5,.90,2.86,.52),(2.1,.945,3.26,.60),(2.8,.975,3.62,.72),(3.6,.995,3.86,.86),(4.6,1,zt,zb)],"tfw":[(0,.86,3.05,.80),(.10,.92,3.22,.78),(.35,.965,3.46,.80),(.8,.99,3.68,.86),(1.5,1,zt,zb)]}[livery]
    V=[(-L/2+.12,1,zt,zb)]; ns=0
    if cab:
        from scipy.interpolate import PchipInterpolator as PI
        T=np.array(A); q=np.unique(np.r_[np.linspace(0,.4,5),np.linspace(.4,nose,13)]) if livery=="gwr" else np.linspace(0,nose,7); C=[PI(T[:,0],T[:,i])(q) for i in(1,2,3)]; V+=[(L/2-x,*(c[i] for c in C)) for i,x in reversed(list(enumerate(q)))]
    else: V.append((L/2-.12,1,zt,zb))
    rings=[[(x,y*w,lo+(z-zb)/(zt-zb)*(hi-lo)) for y,z in sec] for x,w,hi,lo in V]; o=k.n; P=np.array(rings).reshape(-1,3); k.V.append(P); k.n+=len(P)
    for i in range(len(rings)-1):
        t=L/2-(V[i][0]+V[i+1][0])/2                                              # metres back from the tip
        for j in range(n-1):
            m="train_roof" if 4<=j<=7 and (i==0 or livery=="tfw" and t>.9) else body
            if cab and i>0: m="train_glass" if livery=="gwr" and .95<t<2.45 and 3<=j<=8 else "tfw_red" if livery=="tfw" else m
            k.f.append([o+i*n+j,o+i*n+j+1,o+(i+1)*n+j+1,o+(i+1)*n+j]); k.m.append(k._mi(m)); k.sm.append(True)
    for q,s in((rings[0],1),(rings[-1],-1)): k.add(q,[tuple(range(n)) if s<0 else tuple(range(n))[::-1]],(body if not cab or s>0 else ("gwr_green" if livery=="gwr" else "train_glass")))
    x0,x1=-L/2+1.0,(L/2-1.0 if not cab else L/2-nose-1.2)
    for s in(-1,1):                                                              # sides: window band, single panes, doors
        F=Fr((x0,-hw-.004),(x1,-hw-.004)) if s<0 else Fr((x1,hw+.004),(x0,hw+.004)); W=F.L; d=[1.0,W-1.0] if livery=="gwr" else [W*.32,W*.68]; nw=int((W-3.4)//1.95)
        rbox(k,F,0,W,2.02,2.92,-.02,.012,band)
        for a in d: rbox(k,F,a-.52,a+.52,1.12,3.12,0,.03,"tfw_red" if livery=="tfw" else "gwr_green"); k.add([F(a+u,z,.036) for u,z in((-.3,1.95),(.3,1.95),(.3,2.9),(-.3,2.9))],[(0,1,2,3)],"train_glass"); rbox(k,F,a-.01,a+.01,1.12,3.12,.03,.036,"train_dark")
        for i in range(nw):
            a=1.9+(W-3.8)*(i+.5)/nw
            if min(abs(a-q) for q in d)>1.05: k.add([F(a+u,z,.02) for u,z in((-.72,2.1),(.72,2.1),(.72,2.84),(-.72,2.84))],[(0,1,2,3)],"window")
        rbox(k,F,0,W,1.0,1.12,-.02,.012,"train_grey" if livery=="gwr" else "tfw_red")
        if livery=="gwr" and cab: words(k,F,"GWR",W*.5 if s<0 else W*.5,1.28,1.9,"sign_white",.02)
        elif livery=="tfw" and cab: words(k,F,"Trafnidiaeth Cymru",W*.5,1.42,2.9,"sign_dark",.02)
    k.bx((x0+x1)/2,0,.35,(x1-x0)-7.5,2.45,.62,"train_dark"); k.bx((x0+x1)/2,0,zt-.05,(x1-x0)*.5,1.3,.22,"train_roof")
    for bx_ in(-L/2+4.0,L/2-4.0-(1.6 if cab and livery=="gwr" else 0)):
        k.bx(bx_,0,.38,3.4,2.1,.4,"train_dark")
        for w in(-1.3,1.3): [k.beam((bx_+w,y-.06,.44),(bx_+w,y+.06,.44),.44,"train_grey",14) for y in(-.76,.76)]
    if cab:
        xe=L/2-.35; [ell(k,(xe-(-.02 if livery=="gwr" else -.02),y*(.80 if livery=="gwr" else .95),1.42 if livery=="gwr" else 1.55),(.13,.17,.09),"lamp_warm",8,5) for y in(-1,1)]; k.bx(xe-(2.6 if livery=="gwr" else .5),0,.42,1.4 if livery=="gwr" else 1.0,1.9,.6,"train_dark")
        if livery=="tfw":
            F=Fr((L/2-.02,-1.15),(L/2-.02,1.15)); rbox(k,F,.12,2.18,2.0,2.95,0,.03,"train_glass"); rbox(k,F,.3,2.0,1.05,1.7,0,.03,"yellow_end")
    if pant: [k.beam((a[0],y*a[2],a[1]),(b[0],y*b[2],b[1]),.03,"stn_dark",5) for y in(-1,1) for a,b in(((0,zt+.1,.5),(1.3,zt+.55,.4)),((1.3,zt+.55,.4),(.2,5.0,.5)))]; k.bx(.2,0,4.97,.3,1.6,.05,"stn_dark")
    return k
def trains(col,T):
    k=K("station_trains",(0,0),0,0); at=lambda x,y:min(T,key=lambda t:t.distance(Point(x,y)))
    def rake(line,x,cars,livery,dirn=1):
        """cars = list of (length, cab) from the west end, starting at x"""
        for L,cab,pant in cars:
            a=line.intersection(LineString([(x+3,-205),(x+3,-100)])).centroid; b=line.intersection(LineString([(x+L-3,-205),(x+L-3,-100)])).centroid; yaw=math.atan2(b.y-a.y,b.x-a.x); t=carriage(L,abs(cab),livery,pant); z=float(zr((a.x+b.x)/2))+.2
            k.stamp(t,(a.x+b.x)/2,(a.y+b.y)/2,z,yaw+(pi if cab<0 else 0)); m=((a.x+b.x)/2+(L/2)*math.cos(yaw),(a.y+b.y)/2+(L/2)*math.sin(yaw))
            if cab<=0 and (L,cab)!=(cars[-1][0],cars[-1][1]): k.bx(m[0],m[1],z+1.0,.5,2.2,2.5,"train_dark",yaw)
            x+=L+.12
    iet=[(26,-1,0),(26,0,1),(26,0,0),(26,0,0),(26,1,0)]; rake(at(-100,-142.2),-176,iet,"gwr"); rake(at(-100,-153.4),-118,[(23.6,-1,0),(23.6,0,0),(23.6,1,0)],"tfw")
    rake(at(-100,-171.8),-150,[(23.6,-1,0),(23.6,1,0)],"tfw"); rake(at(-150,-128.4),-168,[(23.6,-1,0),(23.6,1,0)],"tfw"); rake(at(-100,-190.6),-160,[(23.6,-1,0),(23.6,0,0),(23.6,0,0),(23.6,1,0)],"tfw"); k.finish(col)
def passengers(col,I):
    """people waiting on the platforms and crossing the square"""
    sys.path.insert(0,os.path.join(ROOT,"city")); import trees as TR; r=np.random.default_rng(21); bad=shapely.union_all([LineString(s).buffer(1.9) for s in STEPS]+[foot(i).buffer(.5) for i in("75e7317b","8c635ea2","f8d6f972","847ada97","09175d71","2a5f062e")]+[sbox(-142,-143,-103,-128).intersection(I["12"].buffer(-3.0)),sbox(-37,-140,-10,-120).intersection(I["12"].buffer(-3.0)),I["34"].buffer(-3.1),I["67"].buffer(-2.7)]); P=[]
    for n,cnt in(("12",105),("34",95),("67",60),("8",22),("0",26)):
        g=I[n].buffer(-1.25).difference(bad); x0,y0,x1,y1=g.bounds; c=0
        while c<cnt:
            x=float(np.clip(r.normal((-85 if n!="0" else -170),48),x0,x1)); y=float(r.uniform(y0,y1))
            if g.contains(Point(x,y)): P.append((x,y,float(zp(x)),r.uniform(0,6.28))); c+=1
    P=np.array(P); w=r.choice(7,len(P),p=[.12,.26,.12,.14,.1,.21,.05])
    for i,n in enumerate(TR.PEOPLE):
        q=P[w==i]
        if len(q): e=np.zeros((len(q),3)); e[:,2]=q[:,3]; TR.instancer("station_"+n,TR.PEOPLE[n](),q[:,:3],np.ones((len(q),3))*r.uniform(.94,1.05,(len(q),1)),e,col)

# ====================================================================== south entrance and railway offices
def south(col):
    p=foot("756d55d2",.35); G=float(ground_z(-62,-212))+.3; k=K("station_south_entrance",(0,0),0,G); H=8.2; R=ring_(p)
    for f in edges(R):
        m=np.array(f(f.L/2,0,1.0)[:2]); street=f.n[1]<.25 and f.L>3.2 and m[1]<-196
        if street: wall(k,f,-1.5,H,[(f.L/2,.05,f.L-1.0,H-2.0,None)],"cs_white"); BY.curtain(k,Fr(f(.5,0,-.35)[:2],f(f.L-.5,0,-.35)[:2]),.05,H-1.95,"cs_glass",1.5,3,.04,0,"dark_frame",.14); rbox(k,f,0,f.L,H-1.7,H-.2,.0,.12,"cladding_grey")
        else: wall(k,f,-1.5,H,[],"cladding_grey")
        rbox(k,f,0,f.L,-1.5,.4,0,.06,"granite")
        if street and f.L>12: double_arrow(k,f,f.L/2-3.9,H-1.45,.95,"nr_red",.18); words(k,f,"Cardiff Central",f.L/2+.9,H-1.2,6.4,"sign_dark",.16)
    k.prism(p.buffer(1.1,join_style=2),H,H+.35,"cs_dark",top="roof_metal",bottom=True); k.flat(p.buffer(1.0),H-.01,"soffit_wood",up=False); plant(k,p,H+.35,3,5); k.finish(col)
    k=K("station_offices",(0,0),0,0)
    for i,nf,m in(("9724c8aa",2,"stn_brick"),("fa5962c5",1,"wm_brick"),("a686164a",3,"stn_brick")):
        q=foot(i,.5); q=max(polys(q.buffer(-1.2,join_style=2).buffer(1.2,join_style=2)),key=lambda g:g.area); z=base_z(q); s=K("t"); BY.office(s,ring_(shapely.geometry.polygon.orient(q,1.0)),nf,3.3,m,"concrete",1.5,1.5,3.4); k.stamp(s,0,0,z)
    k.finish(col)

# ====================================================================== Central Square
def front(k,ring,z0,floors,fh,bay=1.5,fin=.34,deep=.42,m="cs_stone",spandrel=.9,glass="cs_glass",frame="cs_dark",solid=0.0,seed=1,skip=None,ground=None,stagger=False,double=1,slab=.5):
    """office facade as real depth: stone or metal fins, floor bands and set-back panes, storey by storey. skip(f,j) hides walls inside the building"""
    r=np.random.default_rng(seed)
    for f in edges(ring):
        if f.L<.5: continue
        n=max(1,int(round(f.L/bay))); w=f.L/n; J=[j for j in range(floors) if not(skip and skip(f,j))]
        if not J: continue
        lo,hi=min(J),max(J)+1; k.add([f(0,z0+lo*fh,-deep),f(f.L,z0+lo*fh,-deep),f(f.L,z0+hi*fh,-deep),f(0,z0+hi*fh,-deep)],[(0,1,2,3)],frame)
        for j in J:
            z=z0+j*fh; g=ground if j==0 else None
            rbox(k,f,-.01,f.L+.01,z+fh-slab,z+fh,-deep,-.04 if not stagger else 0.0,m)
            for i in range(n):
                a0,a1=i*w+fin/2,(i+1)*w-fin/2
                if g is None and r.random()<solid: rbox(k,f,a0-.01,a1+.01,z,z+fh-slab,-deep,-.06,m,False,False); continue
                k.add([f(a0,z,-deep+.03),f(a1,z,-deep+.03),f(a1,z+fh-slab,-deep+.03),f(a0,z+fh-slab,-deep+.03)],[(0,1,2,3)],glass)
                if fh>3.2 and g is None: rbox(k,f,a0,a1,z+spandrel-.04,z+spandrel+.04,-deep+.03,-deep+.1,frame,False)
            if g is None:
                for i in range(n+1):
                    if double>1 and (i+j//2)%double and 0<i<n: a=i*w; rbox(k,f,a-.04,a+.04,z,z+fh-slab,-deep,-deep+.14,frame,False,False); continue
                    a=min(max(i*w,fin/2),f.L-fin/2); rbox(k,f,a-fin/2,a+fin/2,z,z+fh-slab,-deep,.0,m,False,False)
            else:
                for i in range(0,n+1,max(1,int(round(6/w)))): a=min(max(i*w,.35),f.L-.35); rbox(k,f,a-.35,a+.35,z,z+fh-slab,-deep,.05,g,False,False)
                for i in range(n+1): a=min(max(i*w,.05),f.L-.05); rbox(k,f,a-.05,a+.05,z,z+fh-slab,-deep,-deep+.12,frame,False,False)
def coping(k,P,z,m="cs_dark",h=1.1): k.prism(P.buffer(.06,join_style=2).difference(P.buffer(-.4,join_style=2)),z-.1,z+h,m); k.flat(P.buffer(-.3,join_style=2),z+.03,"roof_flat")
def bbc(col):
    """BBC Cymru Wales: stepped floors in pale stone fins round a glazed hall, thin oversailing roof"""
    G=11.9; k=K("central_square_bbc",(0,0),0,G); fh=4.1; Q=[]
    for b in table("building_part"):
        g=geom_xy(b["geometry"])
        if g.distance(Point(-107,-32))<45 and b["num_floors"] and foot("af1c7085").buffer(1).contains(g.representative_point()): p=shapely.geometry.polygon.orient(max(polys(g.simplify(.3)),key=lambda q:q.area),1.0); Q.append((p,b["num_floors"],b["id"][:4]))
    for q,nf,i in Q:
        hide=lambda f,j,q=q:any(o is not q and jf>j and o.buffer(.25).contains(Point(f(f.L/2,0,.7)[:2])) for o,jf,_ in Q); stone=nf==8
        front(k,ring_(q),0,nf,fh,1.55 if stone else 1.9,.34 if stone else .12,.6 if stone else .3,"cs_stone" if stone else "cs_white",.8,"cs_glass","cs_dark" if stone else "cs_bronze",.10 if stone else 0,nf+len(i),hide,"cs_stone"); coping(k,q,nf*fh,"cs_stone" if stone else "cs_dark",.6 if stone else 1.0); plant(k,q,nf*fh,nf*3,5)
    big=max((q for q,nf,_ in Q if nf==8),key=lambda q:q.area); z=8*fh
    S=foot("af1c7085",.6).buffer(-2,join_style=2).buffer(2,join_style=2); S=max(polys(S),key=lambda q:q.area); k.prism(S.buffer(1.1,join_style=2).difference(S.buffer(-2.6,join_style=2)),z+2.4,z+2.75,"cs_white",bottom=True)
    for c in np.asarray(shapely.segmentize(S.buffer(-.7,join_style=2).exterior,7.5).coords)[:-1]: k.frustum(c[0],c[1],z-8.2,z+2.4,.15,.15,"cs_white",8)
    f=max(edges(ring_(foot("af1c7085",.5))),key=lambda e:e.L*(e.n[0]>.6));
    for i,c in enumerate("BBC"): a=f.L*.5+(i-1)*2.35; rbox(k,f,a-1.0,a+1.0,fh*1.0+.35,fh*1.0+2.35,0,.2,"sign_white"); words(k,f,c,a,fh+.75,0,"sign_dark",.23,size=1.7)
    k.finish(col)
def offices(col):
    """One, Two and Four Central Square, the Interchange and its tower, and the government hub"""
    k=K("central_square_offices",(0,0),0,0); u=lambda i,t=.4:ring_(foot(i,t)); g=lambda P:float(np.mean(ground_z(*np.asarray(P.exterior.coords)[:,:2].T)))+.3
    def tower(i,h,nf,tol=.4,**kw):
        P=foot(i,tol); z=g(P); k.prism(P.buffer(-.45,join_style=2),z-2.5,z+.05,"cs_granite"); base=kw.pop("base",None); cm=kw.pop("cope","cs_dark"); fh=h/nf; front(k,ring_(P),z,nf,fh,**kw); coping(k,P,z+h,cm); plant(k,P,z+h,nf*7,8); pl=P.buffer(-6.5,join_style=2)
        if not pl.is_empty and h>30: q=max(polys(pl),key=lambda q:q.area); k.prism(q,z+h,z+h+3.0,"cladding_grey",top="roof_metal")
        if base:
            for f in edges(ring_(P)): rbox(k,f,0,f.L,z-2.5,z+1.0,-.2,.08,base)
        return z
    tower("d2b7a662",37.5,9,bay=1.5,fin=.2,deep=.38,m="cs_precast",solid=.42,seed=5,ground="cs_granite",stagger=True,base="cs_granite",slab=.42)
    tower("8ac38ba4",41,10,bay=1.5,fin=.42,deep=.65,m="cs_stone",solid=.0,seed=6,ground="cs_stone2",double=2,slab=.7)
    tower("bed4c4ff",42,10,tol=.12,bay=1.45,fin=.16,deep=.36,m="cs_champagne",glass="cs_glass",frame="cs_dark",ground="cs_champagne",slab=.85)
    tower("e6b45ec9",50,13,bay=1.6,fin=.55,deep=.5,m="wm_brick",frame="cs_bronze",ground="cs_stone",double=1,slab=.62)
    tower("f50c466f",69,23,tol=.3,bay=1.7,fin=.5,deep=.34,m="cs_champagne",frame="cs_dark",solid=.34,seed=9,ground="cs_dark",slab=.5)
    tower("8a5f6f54",27,8,tol=.3,bay=1.7,fin=.5,deep=.34,m="cs_bronze",frame="cs_dark",solid=.34,seed=10,ground="cs_dark",slab=.5)
    # bus interchange: bays under the parking decks, which are wrapped in folded metal panels
    P=foot("c10d68aa",.3); z=g(P); lo,hi=z+6.2,z+20.0; k.prism(P.buffer(-.5,join_style=2),lo,hi,"cs_dark",top="roof_flat",bottom=True); k.flat(P.buffer(-.5),lo-.02,"cs_white",up=False)
    for f in edges(ring_(P)):
        n=max(1,int(round(f.L/1.25)))
        for i in range(n): a0,a1=f.L*i/n+.04,f.L*(i+1)/n-.04; o=.12 if i%2 else -.05; q=[f(a0,lo-.3,-.3+o),f(a1,lo-.3,-.15-o),f(a1,hi+1.0,-.15-o),f(a0,hi+1.0,-.3+o)]; k.add(q,[(0,1,2,3),(3,2,1,0)],"cs_champagne" if (i*7)%5 else "cs_bronze")
        for a in np.arange(3,f.L,8.0): q=f(a,0,-1.0); k.frustum(q[0],q[1],z-1,lo,.42,.42,"cs_white",16)
    B=row("infrastructure","50ba627c"); k.finish(col); buses(col)
def buses(col):
    """buses nosed into the bays (bay positions are on the map)"""
    sys.path.insert(0,os.path.join(ROOT,"city")); import roads as RD, trees as TR; Q=[]
    for r in table("infrastructure"):
        n=pname(r)
        if r["class"]=="bus_stop" and n.startswith("Cardiff Bus Interchange Bay"):
            i=int(n.split()[-1]); g=geom_xy(r["geometry"])
            if i in(1,3,4,6,9,10,13): a=math.radians(22); Q.append((g.x+7.2*math.cos(a+.35),g.y+7.2*math.sin(a+.35),float(ground_z(g.x+7,g.y+3))+.32,a+.35+pi))
    Q=np.array(Q); e=np.zeros((len(Q),3)); e[:,2]=Q[:,3]; TR.instancer("interchange_buses",RD.vehicle("bus"),Q[:,:3],np.ones((len(Q),3)),e,col)
def square(col):
    """monument to Betty Campbell, granite seats and planters on the square"""
    G=float(ground_z(-98.7,53.5))+.4; k=K("betty_campbell_monument",(0,0),0,G); x,y=-98.7,53.5; m="betty_bronze"; r=np.random.default_rng(4)
    k.frustum(x,y,-.6,.18,2.3,2.3,"cs_granite",32); lathe(k,x,y,.18,[(1.3,0),(1.02,.25),(.80,.7),(.74,1.15),(.84,1.5),(1.0,1.78),(1.04,1.95),(.96,2.12),(.72,2.28),(.45,2.42),(.33,2.58),(.31,2.85)],28,m,merge=True)
    for i in range(9): a=2*pi*i/9; q=(x+1.45*math.cos(a),y+1.45*math.sin(a)); fig(k,q[0],q[1],.18,float(r.uniform(.8,1.15)),a-pi/2,"robed",m)
    yaw=math.radians(200); d=np.array((math.cos(yaw),math.sin(yaw))); t=np.array((-d[1],d[0])); at=lambda u,v,z:(x+d[0]*u+t[0]*v,y+d[1]*u+t[1]*v,z)     # she looks out over the square
    ell(k,at(.10,0,3.06),(.40,.35,.52),m,20,14,yaw); ell(k,at(.24,0,2.78),(.26,.25,.24),m,16,10,yaw)
    for i in range(420):                                                          # cropped curls
        u=r.uniform(-1,1); p=r.uniform(0,2*pi); q=math.sqrt(1-u*u); a_,b_,c_=q*math.cos(p),q*math.sin(p),u
        if a_>.42 and c_<.62: continue
        if c_<-.55: continue
        ell(k,at(.02+a_*.52,b_*.50,3.24+c_*.50),(.10,.10,.09),m,6,4,p)
    ell(k,at(-.04,0,3.26),(.50,.48,.48),m,16,10,yaw); tube(k,[at(.46,0,3.16),at(.52,0,3.03)],[.03,.05],m,8); [ell(k,at(.41,v*.13,3.2),(.06,.11,.03),m,10,6,yaw) for v in(-1,1)]; k.finish(col)      # features only hinted at: this is a silhouette, not a portrait
    k=K("central_square_furniture",(0,0),0,0); solid=shapely.union_all([foot(i,.1) for i in("af1c7085","8ac38ba4","d2b7a662","bed4c4ff","8a5f6f54","f50c466f","8762ea7f","00fb606d","82ef9bb0")])
    ways=[geom_xy(q["geometry"]) for q in table("segment") if q["subtype"]!="rail" and q["class"] in("pedestrian","footway") and not q["subclass"]]; ways=[w for w in ways if w.intersects(sbox(-170,-104,-25,30)) and w.length>25]
    floor=shapely.union_all([row("land_use","1480ca7f")]+[w.buffer(7.5,cap_style="flat") for w in ways]).intersection(Polygon([(-132,-82),(-128,-96),(-103,-107),(-41,-104),(-31,-92),(-30,-84),(-43,-50),(-56,-20),(-57,8),(-66,14),(-88,14)])); car=shapely.union_all([geom_xy(q["geometry"]).buffer(4.6) for q in table("segment") if q["subtype"]=="road" and q["class"] in("secondary","tertiary","unclassified","residential","service","primary") and geom_xy(q["geometry"]).intersects(sbox(-170,-110,0,40))])
    floor=floor.buffer(1.5).buffer(-1.5).difference(solid.buffer(-.05)).difference(car); q=polys(floor); k.drape(max(q,key=lambda g:g.area),.455,"granite",6)
    for a,b in(((-66,-79),(-61,-68)),((-57,-90),(-52,-79)),((-72,-64),(-67,-53)),((-118,-93),(-110,-91)),((-62,-40),(-57,-29)),((-68,-26),(-63,-15))):
        a,b=np.array(a,float),np.array(b,float); c=(a+b)/2; L=np.hypot(*(b-a)); ro=math.atan2(*(b-a)[::-1]); z=float(ground_z(*c))+.42; k.bx(c[0],c[1],z-.6,L,2.0,1.1,"granite",ro); k.bx(c[0],c[1],z+.5,L-.5,1.5,.02,"earth",ro); q=np.array((-math.sin(ro),math.cos(ro)))
        for s in(-1,1): p=c+q*s*1.15; k.bx(p[0],p[1],z+.38,L*.8,.45,.07,"cedar",ro)
        for i in range(int(L*2.2)): p=a+(b-a)*(.06+.88*(i+.5)/int(L*2.2))+q*r.uniform(-.5,.5); ell(k,(p[0],p[1],z+.62),(.38,.38,.3+.2*float(r.random())),("leaf","leaf_dark","leaf_light")[i%3],7,5)
    k.finish(col)

def build(col):
    CP._mats(); BY.bay_mats(); mats(); only=(os.environ.get("STN_ONLY") or "").split(","); on=lambda n:only==[""] or n in only; I=islands(); T=tracks()
    for n,fn in {"hall":hall,"wings":wings,"formation":formation,"platforms":lambda c:platforms_(c,I),"canopies":lambda c:canopies(c,I),"furniture":lambda c:furniture(c,I),"wires":lambda c:wires(c,T),"tower":water_tower,"trains":lambda c:trains(c,T),"people":lambda c:passengers(c,I),"south":south,"bbc":bbc,"offices":offices,"square":square}.items():
        if on(n): fn(col)
