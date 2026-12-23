"""City-centre street fronts: High Street, St Mary Street, Queen Street, the Hayes, Castle Street, Church Street, Caroline Street and Charles Street,
with their Victorian arcades open from end to end. Plots are the real Overture/OSM outlines. Fronts named in SPEC follow photographs and the Cadw listing
texts (storeys, windows, gables, materials); every other plot gets a front typical of its street, so those are plausible, not portraits.
Heights are estimates from storey counts. Shop names are generic unless they are part of the building."""
import os, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cathays import *
import bay as BY
from station import words, dial, pilaster, front as office_front
from shapely.geometry import box as sbox
from shapely.ops import substring

MAIN=("High Street","Saint Mary Street","Queen Street","The Hayes","Church Street","St. John Street","Castle Street","Duke Street","Working Street","Trinity Street","Wharton Street","Caroline Street","Charles Street","Park Place")
ARC=("Castle Arcade","High Street Arcade","Duke Street Arcade","Royal Arcade","Morgan Arcade","Wyndham Arcade")
ZONE=Polygon([(-245,425),(-245,475),(-60,500),(-60,560),(230,700),(450,720),(450,640),(330,600),(345,540),(345,345),(140,345),(110,300),(165,165),(165,95),(125,45),(130,-15),(10,-30),(-10,60),(-75,150),(-155,320),(-215,400)])
WIDE=("High Street","Saint Mary Street","Queen Street","The Hayes")
# drawn elsewhere (special buildings) or better left to the ordinary layer
SKIP=("9333d","448e2","ce05c","38374","bdd9e","3ca14","08191","9a47d","d4fd4","5c715","be890","d62ad","b8313","8c4a8","1e7b6","498ba","30753","fb915","379ca","c054e","077e0")
def mats():
    import cathays, station; cathays._mats(); BY.bay_mats(); station.mats()
    for n,c,k in(("st_red",(150,72,54),"brick"),("st_red2",(128,58,46),"brick"),("st_yel",(200,174,126),"brick"),("st_buff",(182,158,122),"brick"),("st_rub",(142,112,92),"rubble"),("st_terra",(168,98,72),"ashlar"),("st_sand",(196,178,142),"ashlar"),("st_grit",(150,142,128),"ashlar"),
        ("st_white",(226,223,214),"render"),("st_cream",(222,210,182),"render"),("st_grey",(186,184,176),"render"),("st_pink",(208,182,166),"render"),("st_blue",(174,190,202),"render"),("st_paint",(226,196,112),"render"),("st_brown",(104,62,50),"plain"),("st_conc",(178,172,160),"render"),("st_panel",(92,98,102),"plain")): mat(n,c,.85,0,kind=k)
    for n,c in(("sh_green",(28,62,48)),("sh_navy",(26,36,64)),("sh_black",(26,27,30)),("sh_red",(122,30,32)),("sh_cream",(222,212,188)),("sh_teal",(40,98,102)),("sh_plum",(74,34,58)),("sh_wood",(96,58,38)),("sh_grey",(88,92,96)),("sh_blue",(34,74,140)),("sh_gold",(204,166,84)),("sh_letter",(240,236,222)),("sh_floor",(176,164,146)),("st_pot",(158,98,70)),
        ("d_1",(172,60,56)),("d_2",(60,104,140)),("d_3",(222,196,130)),("d_4",(90,130,92)),("d_5",(230,226,216)),("d_6",(70,66,74)),("d_7",(196,140,150))): mat(n,c,.5,0,kind="plain")
    mat("st_pave",(168,156,150),.8,0,kind="pavers")
    import bpy
    if not bpy.data.materials.get("st_clear"):                                 # window glass you can look through: a faint mirror over clear
        m=bpy.data.materials.new("st_clear"); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; N.clear(); o=N.new("ShaderNodeOutputMaterial"); x=N.new("ShaderNodeMixShader"); t=N.new("ShaderNodeBsdfTransparent"); t.inputs[0].default_value=(.80,.86,.85,1); g=N.new("ShaderNodeBsdfGlossy"); g.inputs["Roughness"].default_value=.03; w=N.new("ShaderNodeLayerWeight"); w.inputs[0].default_value=.22
        a=N.new("ShaderNodeMath"); a.operation="ADD"; a.inputs[1].default_value=.07; L.new(w.outputs["Fresnel"],a.inputs[0]); L.new(a.outputs[0],x.inputs[0]); L.new(t.outputs[0],x.inputs[1]); L.new(g.outputs[0],x.inputs[2]); L.new(x.outputs[0],o.inputs[0])
        for n,c,s in(("st_lit",(1,.86,.66,1),1.1),("st_lit2",(.86,.92,1,1),1.0),("st_lamp",(1,.88,.68,1),5.0)):
            m=bpy.data.materials.new(n); m.use_nodes=True; b=next(q for q in m.node_tree.nodes if q.type=="BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value=c; b.inputs["Emission Color"].default_value=c; b.inputs["Emission Strength"].default_value=s
R_=lambda *k:(zlib.crc32("|".join(map(str,k)).encode())%10007)/10007.0

# ---------------------------------------------------------------- windows, bays, tops
def strg(k,f,z,h,o,m): sweep(k,[f(-.0,0)[:2],f(f.L,0)[:2]],[(0,z),(o*.4,z+h*.12),(o*.55,z+h*.4),(o,z+h*.5),(o,z+h*.85),(0,z+h)],m,False); [rel(k,f,Polygon([(a-.01,z),(a+.01,z),(a+.01,z+h),(a-.01,z+h)]),0,o,m) for a in(.01,f.L-.01)]
def cornice(k,f,z,h,o,m,br=True):
    strg(k,f,z,h,o,m); rbox(k,f,0,f.L,z-h*.7,z-h*.45,0,.09,m)
    if br:
        n=max(2,int(f.L/.75)); w=f.L/n
        for i in range(n+1): a=min(max(i*w,.1),f.L-.1); rbox(k,f,a-.09,a+.09,z-h*.42,z+h*.3,0,o*.72,m)
def sash(k,f,o,d,m,rich=True,nx=2,nz=2,fr="white_wood",rev=.24,hood_=None):
    glaze(k,f,o,rev,nx,nz,"window",fr,m,.04)
    if rich: surround(k,f,o,.16,.07,d,key=o[4] in("round","seg","pt"))
    else: rbox(k,f,o[0]-o[2]/2-.1,o[0]+o[2]/2+.1,o[1]-.14,o[1],0,.12,d)
    if hood_: 
        if hood_=="-": rbox(k,f,o[0]-o[2]/2-.3,o[0]+o[2]/2+.3,o[1]+o[3]+.24,o[1]+o[3]+.42,0,.3,d)
        else: hood(k,f,o[0],o[1]+o[3]+.24,o[2]+.8,d,"tri" if hood_=="^" else "seg",.3)
def oriel(k,f,a,w,z0,z1,d,m,first=True,last=True,fr="white_wood",out=.85):
    """canted stone bay window standing out from the wall"""
    c=min(.6,w*.22); P=[(a-w/2,0),(a-w/2+c,out),(a+w/2-c,out),(a+w/2,0)]; Q=[f(x,0,o)[:2] for x,o in P]
    for i in range(3):
        e=Fr(Q[i],Q[i+1]); n=max(1,int(round((e.L-.2)/1.05))) if i==1 else 1; q=e.L/n; O=[(q*(j+.5),z0+.95,q-.24,z1-z0-1.45,None) for j in range(n)]; wall(k,e,z0,z1,O,d); [glaze(k,e,o,.16,1,2,"window",fr,d,.04) for o in O]; rbox(k,e,0,e.L,z0+.8,z0+.94,0,.09,d); rbox(k,e,0,e.L,z1-.3,z1,0,.12,d)
    if first:
        for i in range(4): s=1-.22*(i+1); T=[f(a+(x-a)*(s if o==0 else s),0,o*s)[:2] for x,o in P]; k.prism(shapely.geometry.polygon.orient(Polygon(T)),z0-.2*(i+1),z0-.2*i,d,d,True)
    if last: k.prism(shapely.geometry.polygon.orient(Polygon(Q)).buffer(.1,join_style=2),z1,z1+.16,d,"lead")
def gable_(k,f,a,w,z,h,kind,d,m,win=None):
    """gable standing on the front: 'tri', 'ped' (low pediment), 'dutch' (curved and stepped), 'oc' (round window under an arch)"""
    x0,x1=a-w/2,a+w/2
    if kind=="tri": G=Polygon([(x0,z),(x1,z),(a,z+h)])
    elif kind=="ped": G=Polygon([(x0,z),(x1,z),(x1,z+h*.55),(a,z+h),(x0,z+h*.55)])
    elif kind=="oc": r=w*.36; G=Polygon([(x0,z),(x1,z),(x1,z+h*.3),(a+r,z+h*.36),(a-r,z+h*.36),(x0,z+h*.3)]).union(Point(a,z+h*.55).buffer(r)).union(sbox(a-r,z,a+r,z+h*.55))
    else:
        L=[(w/2,0),(w/2,h*.30),(w*.46,h*.36),(w*.40,h*.40),(w*.37,h*.50),(w*.34,h*.60),(w*.25,h*.64),(w*.25,h*.74),(w*.20,h*.86),(w*.11,h*.95),(0,h)]; G=Polygon([(a+x,z+y) for x,y in L]+[(a-x,z+y) for x,y in L[::-1][1:]]) 
    o=None
    if win: ww,wh,ar=win; o=(a,z+(h*.55-ww/2 if ar=="full" else h*.12),ww,wh,ar); H=Polygon(opoly(*o)); 
    B=G.difference(H) if o else G; rel(k,f,B,-.35,0,m,back=True); E=G.difference(G.buffer(-.2,join_style=2)); E=E.difference(sbox(x0-1,z-1,x1+1,z+.15)); rel(k,f,E,-.4,.14,d,back=True)
    if o: sash(k,f,o,d,m,True,2,2,rev=.2)
    p=f(a,0,-.15); k.stamp(T_ball(d),p[0],p[1],z+h)
    if kind=="dutch": [k.stamp(T_ball(d),*f(x,0,-.15)[:2],z+h*.3,0,.8) for x in(x0+.2,x1-.2)]
    return G
@functools.lru_cache(None)
def T_ball(m): t=K("b"); t.bx(0,0,0,.36,.36,.3,m); lathe(t,0,0,.3,[(.1,0),(.07,.1),(.22,.25),(.27,.42),(.2,.6),(.05,.72),(.01,.95)],10,m,cap=False); return t
@functools.lru_cache(None)
def T_pin(m): t=K("p"); t.bx(0,0,0,.42,.42,1.5,m); t.bx(0,0,1.5,.54,.54,.12,m); t.bx(0,0,1.62,.4,.4,1.5,m,tx=.1,ty=.1); lathe(t,0,0,3.0,[(.05,0),(.14,.12),(.02,.3)],6,m); return t
@functools.lru_cache(None)
def T_pot(): t=K("c"); lathe(t,0,0,0,[(.13,0),(.11,.42),(.14,.46),(.14,.54)],8,"st_pot"); return t
def chimney(k,x,y,z,yaw,n,m,h=2.2):
    L=.5+.36*n; k.bx(x,y,z-2.2,L,.62,h+2.2,m,yaw); k.bx(x,y,z+h-.35,L+.16,.78,.16,m,yaw); k.bx(x,y,z+h,L+.1,.72,.1,m,yaw)
    for i in range(n): a=(i-(n-1)/2)*.36; k.stamp(T_pot(),x+a*math.cos(yaw),y+a*math.sin(yaw),z+h+.1)
def dormer(k,f,a,w,z,h,o,kind,m,d,back=2.6,nx=2):
    g=Fr(f(0,0,-o)[:2],f(f.L,0,-o)[:2]); ar={"round":"round","oc":"full"}.get(kind); q=(a,z+.25,w-.5,h-.5,ar) if ar!="full" else (a,z+.3,min(w-.4,h-.5),min(w-.4,h-.5),"full"); wall(k,g,z,z+h,[q],d,a-w/2,a+w/2); glaze(k,g,q,.16,nx,2,"window","white_wood",d,.04)
    for x in(a-w/2,a+w/2): k.add([g(x,z,0),g(x,z+h,0),g(x,z+h,-back),g(x,z,-back)],[(0,1,2,3)],"lead")
    if kind in("flat","oc"): rbox(k,g,a-w/2-.1,a+w/2+.1,z+h,z+h+.12,-back,.14,"lead")
    elif kind=="round": T=[(a+(w/2+.08)*math.cos(t),z+h+.55*math.sin(t)) for t in np.linspace(0,pi,9)]; rel(k,g,Polygon(T),-back,.12,d if d!="lead" else "lead")
    elif kind=="seg": rel(k,g,Polygon([(a+(w/2+.12)*math.cos(t),z+h+w*.28*math.sin(t)) for t in np.linspace(0,pi,9)]),-back,.16,d)
    else:
        e=w/2+.16; r=w*.42; hip=.6 if kind=="hip" else 0; A=[g(a-e,z+h,.14),g(a+e,z+h,.14),g(a,z+h+r,.14-hip*w),g(a,z+h+r,-back),g(a-e,z+h,-back),g(a+e,z+h,-back)]; k.add(A,[(0,2,3,4),(2,1,5,3)],"slate"); k.add(A,[(0,1,2)],"slate" if hip else d)

# ---------------------------------------------------------------- shops
NAMES=["CAFFI","COFFEE HOUSE","BECWS","BAKERY","BOOKS","SIOP LYFRAU","OPTICIAN","BARBERS","PHARMACY","SHOES","JEWELLERS","GIFTS","FLORIST","RECORDS","TAILOR","VINTAGE","GELATO","PIZZERIA","NOODLE BAR","BURGERS","TAFARN","WINE BAR","CYCLES","OUTDOOR","TOYS","SWEETS","STATIONERS","PHONES","TRAVEL","BANC","NAILS","SALON","KITCHEN","DELI","CREPES","GAMES"]
COL=["sh_green","sh_navy","sh_black","sh_red","sh_cream","sh_teal","sh_plum","sh_wood","sh_grey","sh_blue"]
def display(k,f,a0,a1,z,d,seed,lit=True,low=1.0):
    """shop interior a couple of metres deep: floor, lit back wall, shelves and goods"""
    b="st_lit" if R_(seed,"lit")<.6 else "st_lit2"; zc=z+3.1; k.add([f(a0,z,-.2),f(a1,z,-.2),f(a1,z,-d),f(a0,z,-d)],[(0,1,2,3)],"sh_floor"); k.add([f(a0,z,-d),f(a1,z,-d),f(a1,zc,-d),f(a0,zc,-d)],[(0,1,2,3)],"sh_cream"); k.add([f(a0,zc,-.3),f(a1,zc,-.3),f(a1,zc,-d),f(a0,zc,-d)],[(0,1,2,3)],b if lit else "sh_cream"); [k.add([f(x,z,-.2),f(x,zc,-.2),f(x,zc,-d),f(x,z,-d)],[(0,1,2,3)],"sh_cream") for x in(a0,a1)]
    n=max(1,int((a1-a0)/.95)); w=(a1-a0)/n
    for i in range(n):
        x=a0+w*(i+.5); r=R_(seed,i); m="d_%d"%(1+int(R_(seed,i,"m")*6.99)); m2="d_%d"%(1+int(R_(seed,i,"n")*6.99))
        if r<.42: p=f(x,0,-.75); lathe(k,p[0],p[1],z,[(.16,0),(.16,.35),(.13,.8),(.19,1.05),(.14,1.2),(.2,1.45),(.06,1.55)],8,m); ell(k,(p[0],p[1],z+1.7),(.09,.1,.13),"d_5",8,5)          # mannequin
        elif r<.8: rbox(k,f,x-.36,x+.36,z,z+low*.8,-1.1,-.5,"sh_wood" if r<.6 else "d_5"); [rbox(k,f,x-.3+.22*j,x-.14+.22*j,z+low*.8,z+low*.8+.2+.3*R_(seed,i,j),-.95,-.7,(m,m2)[j%2]) for j in range(3)]
        for j in range(3): rbox(k,f,x-w*.46,x+w*.46,z+.5+j*.75,z+.54+j*.75,-d+.02,-d+.35,"sh_wood"); [rbox(k,f,x-w*.42+q*w*.21,x-w*.42+q*w*.21+w*.15,z+.54+j*.75,z+.72+.3*R_(seed,i,j,q),-d+.05,-d+.3,"d_%d"%(1+int(R_(seed,i,j,q,1)*6.99))) for q in range(4)]
def shop(k,f,a0,a1,z0,H,seed,col=None,name=None,style=None,blind=None,lit=True):
    """one shopfront: pilasters with brackets, fascia with lettering, stall riser, clear glass with a display behind, recessed door"""
    c=col or COL[int(R_(seed,"c")*len(COL))]; L=a1-a0; name=NAMES[int(R_(seed,"n")*len(NAMES))] if name is None else name; fz=z0+H-.95; lt="sh_letter" if c not in("sh_cream",) else "sh_black"; mod=(style or ("mod" if R_(seed,"s")<.3 else "old"))=="mod"
    rbox(k,f,a0,a1,fz,z0+H-.12,-.1,.12,c); rbox(k,f,a0,a1,z0+H-.12,z0+H,-.1,.3 if not mod else .14,c); 
    if name: s=min(.46,(L*.8)/(max(4,len(name))*.62)); words(k,f,name,(a0+a1)/2,fz+.41-s*.36,1,"sh_gold" if R_(seed,"g")<.3 and c!="sh_cream" else lt,.14,size=s)
    if L<1.4: rbox(k,f,a0,a1,z0-1.5,fz,-.3,.02,c); return
    for a in(a0,a1-.32):
        rbox(k,f,a,a+.32,z0-1.5,fz,-.25,.08,c)
        if not mod: rbox(k,f,a-.03,a+.35,z0-1.5,z0+.35,0,.14,c); rbox(k,f,a-.02,a+.34,fz-.12,fz+.5,.1,.26,c); rbox(k,f,a-.02,a+.34,fz+.5,z0+H,.1,.34,c)
    x0,x1=a0+.32,a1-.32; W=x1-x0; sr=.42 if not mod else .14; dw=min(1.5,W*.36); dc=x0+W*(.5 if W>4.6 else (.2 if R_(seed,"d")<.5 else .8)); dc=min(max(dc,x0+dw/2),x1-dw/2); gz=z0+sr; g="st_clear"; tr=fz-.62 if not mod else fz
    display(k,f,x0,x1,z0+.02,3.2,seed,lit)
    for u,v in((x0,dc-dw/2),(dc+dw/2,x1)):
        if v-u<.25: continue
        rbox(k,f,u,v,z0-1.5,gz,-.18,0,c if not mod else "granite"); k.add([f(u,gz,-.08),f(v,gz,-.08),f(v,fz,-.08),f(u,fz,-.08)],[(0,1,2,3)],g); n=max(1,int(round((v-u)/(1.5 if not mod else 2.4))))
        for i in range(n+1): x=u+(v-u)*i/n; x=min(max(x,u+.03),v-.03); rbox(k,f,x-.03,x+.03,gz,fz,-.12,-.02,c,False,False)
        if tr<fz: rbox(k,f,u,v,tr-.04,tr+.04,-.12,-.02,c)
        rbox(k,f,u,v,gz,gz+.07,-.12,.02,c)
    e=-.95; rbox(k,f,dc-dw/2,dc+dw/2,z0-1.5,z0+.03,-3.0,.0,"sh_floor")                # lobby and door
    for x in(dc-dw/2,dc+dw/2): k.add([f(x,z0,-.08),f(x,z0,e),f(x,fz,e),f(x,fz,-.08)],[(0,1,2,3)],g)
    rbox(k,f,dc-dw/2,dc+dw/2,z0+2.25,z0+2.33,e-.04,e+.04,c); k.add([f(dc-dw/2,z0,e),f(dc+dw/2,z0,e),f(dc+dw/2,fz,e),f(dc-dw/2,fz,e)],[(0,1,2,3)],g)
    for x in(dc-dw/2+.05,dc+dw/2-.05): rbox(k,f,x-.05,x+.05,z0,z0+2.25,e-.04,e+.04,c)
    rbox(k,f,dc-dw/2,dc+dw/2,z0+.03,z0+.3,e-.04,e+.04,c); rbox(k,f,dc+dw/2-.2,dc+dw/2-.17,z0+.9,z0+1.3,e+.04,e+.1,"sh_gold")
    if blind if blind is not None else R_(seed,"b")<.16:
        m="d_%d"%(1+int(R_(seed,"bm")*6.99)); k.add([f(x0,fz-.05,.1),f(x1,fz-.05,.1),f(x1,fz-.75,1.5),f(x0,fz-.75,1.5)],[(0,1,2,3)],m); k.add([f(x0,fz-.75,1.5),f(x1,fz-.75,1.5),f(x1,fz-1.0,1.5),f(x0,fz-1.0,1.5)],[(0,1,2,3)],"d_5")
    if R_(seed,"p")<.35: x=a1-.2; rbox(k,f,x-.03,x+.03,fz+1.0,fz+1.7,.15,.95,c); rbox(k,f,x-.02,x+.02,fz+1.72,fz+1.78,0,1.0,"black_metal")

# ---------------------------------------------------------------- a whole front
KINDS={"s":(.46,1.3,None,1),"c":(.46,1.3,"seg",1),"r":(.46,1.3,"round",1),"g":(.46,1.3,"pt",1),"P":(.68,2.3,None,2),"C":(.68,2.3,"seg",2),"R":(.68,2.3,"round",2),"G":(.68,2.3,"pt",2),"T":(.80,3.3,"round",3),"t":(.80,3.3,None,3),"Y":(.80,3.3,"pt",3)}
def windows_(k,f,t,a,w,z,fh,s,nxt=None,prv=None):
    """fills one bay on one floor; returns the wall openings"""
    d,m=s["d"],s["w"]; c=t[0]; hd=t[1] if len(t)>1 else None; fr=s.get("fr","white_wood"); O=[]
    if c==".": return O
    if c=="o": oriel(k,f,a,min(w*.72,3.4),z,z+fh,d,m,prv!="o",nxt!="o",fr); return O
    if c in("S","v"):
        W=w*(.84 if c=="S" else .66); W=min(W,5.2 if c=="S" else 3.4); h=fh-(1.0 if c=="S" else 1.5); zs=z+(.5 if c=="S" else .8); parts=[W/4,W/2,W/4] if c=="v" else [W/max(2,round(W/1.25))]*max(2,round(W/1.25)); x=a-W/2
        for q in parts: o=(x+q/2,zs,q-.16,h,None); O.append(o); glaze(k,f,o,.2,2 if q>1.3 and c=="v" else 1,2,"window",fr,d,.045); x+=q
        E=(a,zs,W,h,None); surround(k,f,E,.18,.08,d,key=False)
        if hd: (rbox(k,f,a-W/2-.3,a+W/2+.3,zs+h+.26,zs+h+.44,0,.3,d) if hd=="-" else hood(k,f,a,zs+h+.26,W+.7,d,"tri" if hd=="^" else "seg",.3))
        return O
    if c=="l": r=min(w*.36,fh*.62); o=(a,z+.7,2*r,r,"round"); sash(k,f,o,d,m,True,4,1,fr); return [o]
    if c=="A": W=min(w*.8,3.6); o=(a,z+.2,W,fh-.5,"pt"); sash(k,f,o,d,m,True,4,3,fr,.7); return [o]
    ra,mx,ar,n=KINDS[c]; W=min(w*ra,mx); q=W/n; h=min(fh-1.35,(q-.18)*2.6 if s.get("tall") is None else 9); zs=z+.8
    for i in range(n): o=(a-W/2+q*(i+.5),zs,q-(.18 if n>1 else 0),h,ar); O.append(o); sash(k,f,o,d,m,s.get("rich",True),2 if q>.8 else 1,2,fr,hood_=hd if n==1 else None)
    if n>1:
        for i in range(1,n): p=f(a-W/2+q*i,0,.02); k.frustum(p[0],p[1],zs,zs+h-(q/2 if ar else 0),.075,.075,s.get("shaft",d),8)
        if hd: hood(k,f,a,zs+h+.26,W+.7,d,"tri" if hd=="^" else "seg",.3)
    return O
def front(k,f,s,z0,seed,gap=None):
    """one street front from its specification s; gap=(a0,a1) leaves an arcade entrance. Returns the eaves height"""
    d,m=s["d"],s["w"]; gf=s.get("gf",4.3); n=s.get("n") or max(1,int(round(f.L/s.get("bay",3.0)))); z=z0+gf; ops=[]; fl=s["fl"]
    for j,F in enumerate(fl):
        h,t=F[0],F[1]; nb=F[2] if len(F)>2 else n; w=f.L/nb; T=t if isinstance(t,(list,tuple)) else [t]*nb
        for b in range(nb):
            c=T[b%len(T)] if len(T)!=nb else T[b]; q=lambda i:(lambda F2:(F2[1] if isinstance(F2[1],str) else F2[1][b%len(F2[1])])[0])(fl[i]) if 0<=i<len(fl) else None
            ops+=windows_(k,f,c,w*(b+.5),w,z,h,s,q(j+1),q(j-1))
        if s.get("str",True) and j: strg(k,f,z-.02,.26,.13,d)
        z+=h
    E=z; wall(k,f,z0+gf-.05,E,ops,m)
    if s.get("bands"): 
        for j in range(int((E-z0-gf)/1.1)): rbox(k,f,0,f.L,z0+gf+.9+j*1.1,z0+gf+1.02+j*1.1,-.02,.012,s["bands"])
    p=s.get("pil")
    if p: 
        X=[i*f.L/n for i in range(n+1)] if p in("all","col") else [0,f.L]
        for x in X:
            x=min(max(x,.34),f.L-.34)
            if p=="col": q=f(x,0,.3); k.stamp(t_column(E-z0-gf-.4,.62,"ionic",d,14,True),q[0],q[1],z0+gf,f.r); rbox(k,f,x-.36,x+.36,z0+gf-.3,z0+gf,0,.66,d)
            else: pilaster(k,f,x,z0+gf,E-.05,.52,.16,d)
    co=s.get("cor",.45)
    if co: cornice(k,f,E,co,co*1.2,d,s.get("br",True))
    top=E+(co or 0); pa=s.get("par","wall")
    if pa=="wall": rbox(k,f,0,f.L,top,top+.75,-.35,0,m); rbox(k,f,-.02,f.L+.02,top+.75,top+.88,-.42,.08,d)
    elif pa=="bal": balus(k,f,top,1.0,bay=f.L/n,m=d,sp=.4)
    elif pa=="bat": 
        for i in range(int(f.L/1.3)): rbox(k,f,i*1.3+.1,i*1.3+.85,top,top+1.1,-.35,.02,d)
        rbox(k,f,0,f.L,top,top+.45,-.35,.02,d)
    for g in s.get("gab",()): gable_(k,f,f.L*g[0],f.L*g[1],top,g[2],g[3],d,s.get("gm",m),g[4] if len(g)>4 else None)
    for x in s.get("pin",()): q=f(min(max(x*f.L,.25),f.L-.25),0,-.1); k.stamp(T_pin(d),q[0],q[1],top)
    # ground floor
    u=s.get("units") or max(1,int(round(f.L/7.0))); a=[f.L*i/u for i in range(u+1)]; seg=[(a[i],a[i+1]) for i in range(u)]
    if gap:
        g0,g1=gap; seg=[t for x0,x1 in seg for t in ((x0,min(x1,g0)),(max(x0,g1),x1)) if t[1]-t[0]>.3]
        for x in(g0,g1): rbox(k,f,x-.25,x+.25,z0-1.5,z0+gf-.95,-.5,.12,d)
        rbox(k,f,g0-.25,g1+.25,z0+gf-.95,z0+gf,-.5,.18,s.get("shop",["sh_green"])[0] if s.get("shop") else "sh_green"); words(k,f,s.get("arc","ARCADE"),(g0+g1)/2,z0+gf-.7,min(3.4,(g1-g0)*.92),"sh_gold",.2)
        k.add([f(g0-.6,z0+gf-1.05,.1),f(g1+.6,z0+gf-1.05,.1),f(g1+.6,z0+gf-.8,2.2),f(g0-.6,z0+gf-.8,2.2)],[(0,1,2,3)],"st_clear"); rbox(k,f,g0-.6,g1+.6,z0+gf-.88,z0+gf-.72,2.15,2.25,"sh_green")
    for i,(x0,x1) in enumerate(seg):
        sc=s.get("shop"); nm=s.get("names"); g=s.get("ground")
        if g=="stone": stoneg(k,f,x0,x1,z0,gf,d,s,ops)
        else: shop(k,f,x0,x1,z0,gf,(seed,i),sc[i%len(sc)] if sc else None,nm[i%len(nm)] if nm else None,s.get("style"))
    return E,top
def stoneg(k,f,x0,x1,z0,gf,d,s,_):
    """masonry ground floor with arched or square windows instead of shops"""
    n=max(1,int(round((x1-x0)/s.get("gbay",3.2)))); w=(x1-x0)/n; ar=s.get("garch","round"); O=[]; m=s.get("gmat",d)
    for i in range(n):
        a=x0+w*(i+.5); door=i==s.get("door",n//2); W=min(w*.66,2.6); o=(a,z0+(.05 if door else .8),W,gf-(.75 if door else 1.5),ar); O.append(o); glaze(k,f,o,.4,2 if W<2 else 3,2,"window" if not door else "sh_wood","dark_frame",m,.05); surround(k,f,o,.2,.1,m,sill=not door)
    wall(k,f,z0-1.8,z0+gf,O,m,x0,x1); rbox(k,f,x0,x1,z0-1.8,z0+.6,0,.1,"granite" if s.get("gran",True) else m) if False else None; strg(k,f,z0+gf-.3,.3,.2,m)
def giant(k,f,s,z0,seed):
    """tall stone order through the upper floors with metal-framed glass between (Howells, Marments, Pearl Assurance)"""
    d=s["d"]; gf=s.get("gf",4.6); H=s["H"]; n=s["n"]; w=(f.L-1.2)/n; X=[.6+w*i for i in range(n+1)]; fr=s.get("fr","dark_frame"); z=z0+gf; dia=s.get("dia",.95); fls=s.get("nf",2)
    k.add([f(0,z,-.75),f(f.L,z,-.75),f(f.L,z+H,-.75),f(0,z+H,-.75)],[(0,1,2,3)],fr); BY.curtain(k,Fr(f(0,0,-.7)[:2],f(f.L,0,-.7)[:2]),z,z+H,"window",w/3,fls*3,.05,0,fr,.12)
    for j in range(1,fls): q=z+H*j/fls; rbox(k,f,0,f.L,q-.55,q+.55,-.75,-.5,s.get("spand",fr)); [disc(k,f,.6+w*(i+.5),q,[(.42,-.5),(.42,-.42),(.3,-.38),(.3,-.45),(.001,-.45)],s.get("spand",fr),16) for i in range(n)]
    ty=s.get("order","ionic"); T=t_column(H,dia,ty,d,20,True)
    for i,x in enumerate(X):
        if i in(0,n) : rbox(k,f,x-.6,x+.6,z,z+H,-.8,.1,d); rbox(k,f,x-.68,x+.68,z+H-.5,z+H,-.8,.2,d)
        else: q=f(x,0,-.15); k.stamp(T,q[0],q[1],z,f.r)
    rbox(k,f,0,f.L,z-.3,z,-.8,.35,d); E=z+H; entab(k,[f(0,0)[:2],f(f.L,0)[:2]],E,1.5,.8,d,False,sp=.8); rbox(k,f,0,f.L,E,E+1.5,-.8,0,d); top=E+1.5; at=s.get("attic",0)
    if at:
        O=[(X[i]+w/2,top+.7,w*.62,at-1.3,None) for i in range(n)]; wall(k,f,top,top+at,O,d); [glaze(k,f,o,.25,3,2,"window",fr,d,.04) for o in O]; strg(k,f,top+at,.35,.3,d); top+=at+.35
    rbox(k,f,0,f.L,top,top+.7,-.4,-.05,d); rbox(k,f,0,f.L,top+.7,top+.85,-.46,.02,d)
    u=s.get("units",max(1,n//2)); sc=s.get("shop",["sh_black"]); nm=s.get("names")
    for i in range(u): shop(k,f,f.L*i/u,f.L*(i+1)/u,z0,gf-.3,(seed,i),sc[i%len(sc)],nm[i%len(nm)] if nm else None,"mod",False)
    return E,top
def modern(k,f,s,z0,seed):
    """post-war shop building: concrete or stone frame with bands or a grid of windows, or plain metal cladding"""
    kind=s["mod"]; gf=s.get("gf",4.8); nf=s.get("nf",3); fh=s.get("fh",3.5); z=z0+gf; E=z+nf*fh; w,d=s["w"],s["d"]; n=max(1,int(round(f.L/s.get("bay",3.2)))); b=f.L/n
    if kind=="band":                                                           # long strips of glass between panel bands
        rbox(k,f,0,f.L,z-.2,z+.9,-.4,.12,w)
        for j in range(nf): y=z+j*fh; BY.curtain(k,Fr(f(0,0,-.2)[:2],f(f.L,0,-.2)[:2]),y+.9,y+2.6,"window",1.3,2,.05,0,"dark_frame",.08); rbox(k,f,0,f.L,y+2.6,y+fh+(.9 if j<nf-1 else .5),-.4,.12,w); [rbox(k,f,min(i*b,f.L-.03)-.01,min(i*b,f.L-.03)+.02,y+2.6,y+fh+.5,.1,.14,"dark_frame") for i in range(1,n)]
    elif kind=="grid":                                                         # upright fins with windows between
        O=[]
        for j in range(nf):
            for i in range(n): o=(b*(i+.5),z+j*fh+.9,b-.75,fh-1.5,s.get("arch")); O.append(o); glaze(k,f,o,.3,2,2,"window",s.get("fr","dark_frame"),w,.05); rbox(k,f,o[0]-o[2]/2,o[0]+o[2]/2,z+j*fh+.1,z+j*fh+.75,0,.03,s.get("pan",d))
        wall(k,f,z-.2,E,O,w); [rbox(k,f,min(max(i*b,.16),f.L-.16)-.16,min(max(i*b,.16),f.L-.16)+.16,z-.2,E+.2,0,.28,d,False) for i in range(n+1)]
    elif kind=="clad":                                                         # blank panels with a tall window
        O=[(f.L*x,z+.6,min(3.6,f.L*.24),nf*fh-1.4,None) for x in s.get("at",(.5,))]; wall(k,f,z-.2,E,O,w)
        for o in O: glaze(k,f,o,.35,3,5,"window","dark_frame",w,.06)
        for i in range(1,n): 
            if all(abs(i*b-o[0])>o[2]/2 for o in O): rbox(k,f,i*b-.015,i*b+.015,z,E,-.02,.012,"dark_frame")
        for j in range(1,nf*2): rbox(k,f,0,f.L,z+j*fh/2-.012,z+j*fh/2+.012,-.02,.01,d) if False else None
    rbox(k,f,0,f.L,E,E+.55,-.4,.16,d); u=s.get("units") or max(1,int(round(f.L/9))); sc=s.get("shop"); nm=s.get("names")
    for i in range(u): shop(k,f,f.L*i/u,f.L*(i+1)/u,z0,gf-.2,(seed,i),sc[i%len(sc)] if sc else None,nm[i%len(nm)] if nm else None,"mod",False)
    return E,E+.55

# ---------------------------------------------------------------- body of the building
def loc_(f,P): d,n=f.d,f.n; return shapely.transform(P,lambda v:np.column_stack([(v-f.p)@d,-((v-f.p)@n)]))
def body(k,f,P,prof,mr,mw,zb,skip=.7):
    """walls and roof behind a front: prof [(metres behind the front, height)..] gives the roof section"""
    xs=[p[0] for p in prof]; zs=[p[1] for p in prof]; back=lambda v,z:[f(a,zz,-o) for (a,o),zz in zip(v,z)]
    for q in polys(loc_(f,P)):
        for (o0,h0),(o1,h1) in zip(prof,prof[1:]):
            if o1-o0<1e-3: continue
            for c in polys(q.intersection(sbox(-500,o0,500,o1))):
                if c.area<.02: continue
                v,t=earcut(c); k.add(back(v,h0+(h1-h0)*(v[:,1]-o0)/(o1-o0)),t,mr)
        c=[np.array(x[:2]) for x in shapely.geometry.polygon.orient(q,1.0).exterior.coords]
        for u,v in zip(c,c[1:]):
            if max(u[1],v[1])<skip or (max(u[1],v[1])<2.4 and abs(u[1]-v[1])<.35*np.hypot(*(v-u)) and min(u[0],v[0])>-1 and max(u[0],v[0])<f.L+1): continue
            T=sorted({0.0,1.0}|{(x-u[1])/(v[1]-u[1]) for x in xs if abs(v[1]-u[1])>.05 and 0<(x-u[1])/(v[1]-u[1])<1}); W=[u+(v-u)*t for t in T]; z=[float(np.interp(w[1],xs,zs)) for w in W]
            for i in range(len(W)-1): k.add([f(W[i][0],zb,-W[i][1]),f(W[i+1][0],zb,-W[i+1][1]),f(W[i+1][0],z[i+1],-W[i+1][1]),f(W[i][0],z[i],-W[i][1])],[(0,1,2,3)],mw)
def lowwalls(k,F,p,zb,zt,m):
    """ground-floor walls beside an arcade, leaving out the ones that would stand in a shop window"""
    L=[LineString([f(0,0)[:2],f(f.L,0)[:2]]) for f,_ in F]
    for e in edges([c[:2] for c in shapely.geometry.polygon.orient(p,1.0).exterior.coords][:-1]):
        if e.L<.05 or any(l.distance(Point(e(e.L*t,0)[:2]))<.7 and l.distance(Point(e(e.L*(1-t),0)[:2]))<.7 for l in L for t in(.12,)): continue
        k.add([e(0,zb),e(e.L,zb),e(e.L,zt),e(0,zt)],[(0,1,2,3)],m)
def rearwall(k,g,z0,z1,m,seed):
    n=int(g.L//3.3); O=[]
    if n and z1-z0>4:
        w=g.L/n
        for j in range(int((z1-z0-1.2)//3.4)):
            for i in range(n):
                if R_(seed,i,j)<.78: o=(w*(i+.5),z0+1.3+j*3.4,1.0,1.6,None); O.append(o); glaze(k,g,o,.14,1,2,"window","white_wood",m,.04); rbox(k,g,o[0]-.6,o[0]+.6,o[1]-.12,o[1],0,.08,"concrete"); rbox(k,g,o[0]-.6,o[0]+.6,o[1]+1.6,o[1]+1.76,0,.02,"concrete")
    wall(k,g,z0-1.5,z1,O,m); a=g.L*.96; q=g(a,0,.08); k.frustum(q[0],q[1],z0,z1,.055,.055,"black_metal",6) if g.L>4 else None

# ---------------------------------------------------------------- specifications
def D(w,d,fl,**k): return dict(w=w,d=d,fl=fl,**k)
B="bath"; PO="portland"
SPEC={
 # High Street, east side
 "655b4":D(B,B,[(3.6,"P"),(3.3,"P")],bay=3.6,cor=.3,br=False,shop=["sh_navy"],names=["BANC","BANK"],roof="flat"), "3a4ca":D(B,B,[(3.6,"P"),(3.3,"P")],bay=3.6,cor=.3,br=False,shop=["sh_navy"],names=["BANK"],roof="flat"),
 "def91":D("st_grey","st_grey",[(4.0,"s-"),(3.5,"s"),(2.7,"s")],n=4,pil="all",par="bal"), "29578":D(B,B,[(4.4,"s")],n=5,pil="all",par=None,gab=[(.5,.62,2.0,"tri")],shop=["sh_black"],gf=4.6,rich=False),
 "d5315":D("st_sand",B,[(3.9,"o"),(3.5,"c",3),(3.9,"Y")],n=1,cor=0,par=None,gab=[(.5,.8,4.2,"tri")],pin=(0,1),bands="st_terra",pil="ends",roof="gablef"), "6e83a":D(B,B,[(3.7,"S"),(3.5,"S"),(3.2,"g",3)],n=1,roof="mans",dor=(1,2.8,"hip")),
 "77e9a":D("st_paint","st_white",[(4.6,["T","A","T"]),(3.5,"C")],n=3,pil="all",shop=["sh_black"],arc="HIGH STREET ARCADE"),
 "35898":D("st_red",B,[(3.9,"S"),(3.6,"S"),(3.6,"v^")],n=2,pil="all",pin=(0,.5,1),cor=.3), "c99a2":D("st_red",B,[(3.9,"S"),(3.6,"v"),(3.6,"v^")],n=1,pil="ends",pin=(0,1),cor=.3),
 # High Street, west side
 "0d620":D("st_white","st_brown",[(3.6,"s"),(3.2,"s")],bay=2.6), "d2cf7":dict(giant=1,w=PO,d=PO,n=4,H=9.6,nf=2,attic=3.4,dia=.8,shop=["sh_black"],names=["CARDIFF"]),
 "7171f":D("st_red",B,[(3.9,"r"),(3.6,"r"),(3.2,"s"),(3.0,"s")],n=4,pil="all",par="bal",gab=[(.5,.5,4.0,"dutch",(1.0,1.0,"full"))]),
 "b1eae":D("st_yel","st_cream",[(3.8,["C","C","o","C","C"]),(3.6,["C","C","o","C","C"]),(3.7,["R","R","r","R","R"])],n=5,cor=.5,par=None,roof="mans",dor=(4,1.5,"round"),arc="CASTLE ARCADE",shop=["sh_cream","sh_wood"]),
 "6f860":D("st_white","st_white",[(3.5,"o"),(3.1,"v")],n=1,roof="mans",dor=(2,1.2,"tri")), "ed8f5":D("st_red",B,[(3.7,"P"),(3.4,"C")],bay=3.4,gab=[(.5,.4,3,"dutch",(.9,1.5,"round"))]),
 # St Mary Street, east side
 "5b369":D("st_white","st_brown",[(3.9,"s^")],n=3,cor=.35,par=None,roof="mans",dor=(2,1.5,"hip")), "e87d5":D("st_white","st_brown",[(3.9,"s^")],bay=2.7,cor=.35,par=None,roof="hip"),
 "35bf7":D(B,B,[(3.9,["S","S","S","o","S","S","S"]),(3.6,["R","R","R","o","R","R","R"]),(3.3,["R","R","R","o","R","R","R"]),(3.0,["C","C","C","T","C","C","C"])],n=7,cor=.55,par="wall",gab=[(.5,.19,4.4,"ped",(1.6,2.2,"round"))],units=6,arch=(.5,4.4),shop=["sh_red","sh_navy","sh_green"],roof="flat"),
 "f561d":D("st_grey","st_grey",[(4.6,"v-"),(3.7,"s^"),(3.0,"s")],n=12,par="bal",cor=.5,units=6,shop=["sh_black"],names=["HOWELLS"],gf=4.8,chim=5,gm="st_grey"),
 "e4075":D("st_grey","st_grey",[(4.4,"P"),(3.7,"s"),(3.0,"s")],bay=3.8,cor=.4,units=5,shop=["sh_black"],names=["HOWELLS"],gf=4.8,roof="flat"),
 "dbdac":dict(giant=1,w=PO,d=PO,n=3,H=10.8,nf=3,attic=3.0,dia=1.0,shop=["sh_black"],names=["JAMES HOWELL & CO"],units=2,round=1,gf=5.0),
 "c5495":D("st_sand",B,[(4.2,["R","T","R"]),(3.8,["R","T","R"])],n=3,pil="all",cor=.5,par=None,roof="mans",dor=(3,1.8,"round"),bands="st_terra",shop=["sh_green"]),
 "712a2":D("st_red",B,[(3.6,"P"),(3.3,"C")],n=2), "40aa3":D("st_cream","st_cream",[(4.0,["v","P","v"]),(3.8,["R","T","R"])],n=3,cor=.35,par=None,gab=[(.17,.3,2.6,"tri"),(.83,.3,2.6,"tri")],arc="ROYAL ARCADE",shop=["sh_green"]),
 "74e91":D("st_cream","st_white",[(3.8,"v~"),(3.4,"c"),(3.2,"v")],n=2,pil="ends",par=None,cor=.5), "614a5":D(B,B,[(4.1,"S^"),(3.7,"S-")],n=2,pil="all",cor=.4,par="bal",gab=[(.25,.24,3.2,"oc",(1.3,1.3,"full")),(.75,.24,3.2,"oc",(1.3,1.3,"full"))],shop=["sh_blue"]),
 "35ea6":D(PO,PO,[(4.2,"v^"),(3.7,"v-"),(3.5,"l")],n=2,pil="ends",cor=.5,par=None,gab=[(.5,.96,2.4,"tri")],ground="stone",gbay=4.0), "071df":D("st_rub",B,[(3.9,"G"),(3.7,"G")],bay=3.8,pil="ends",gab=[(.5,.7,3.2,"dutch")],names=["CAMBRIAN"],shop=["sh_green"]),
 "cbc41":D("st_sand",B,[(4.3,"P^"),(3.8,"C"),(3.3,"v")],n=3,pil="all",cor=.8,par=None,arc="WYNDHAM ARCADE",shop=["sh_green"]), "457a6":D("st_red",B,[(3.9,"o"),(3.6,"v"),(3.4,"v")],n=1,gab=[(.5,.94,4.6,"dutch",(1.7,2.0,"round"))],pin=(0,1),cor=.3),
 "74735":D("st_white","st_white",[(3.6,"s"),(3.2,"s")],bay=2.9,roof="hip",names=["TAFARN"]),
 # St Mary Street, west side
 "e25c6":D(PO,PO,[(4.3,"v-"),(3.7,"v"),(3.7,"v"),(3.7,"v"),(3.1,"v")],n=11,cor=.7,par="bal",units=7,shop=["sh_black"],pil="ends",tower=1,gf=5.0), "f505d":D("st_red","st_terra",[(4.1,"S"),(3.8,"S"),(3.3,"R")],n=4,pil="all",cor=.4,gab=[(.5,.46,4.2,"dutch",(1.4,1.8,"round"))],pin=(0,1)),
 "da8fa":D(B,B,[(3.8,["s","s~","s"]),(3.5,["s","s^","s"]),(3.4,"s")],n=3,pil="ends",cor=.4,gab=[(.5,.92,4.4,"dutch",(1.1,1.9,"round"))]), "ec823":D("st_red",B,[(4.2,"r"),(3.6,"r"),(3.5,"s"),(3.4,["r","s","s","r"])],bay=1.95,cor=.5,units=4,gab=[(.14,.24,3.4,"ped",(2.0,1.7,None)),(.86,.24,3.4,"ped",(2.0,1.7,None)),(.5,.2,2.4,"dutch")],par="bal",roof="hip",gf=4.8),
 "81713":D(B,B,[(4.0,"R"),(3.7,"R")],n=3,pil="all",cor=.5,shaft="st_terra",roof="gable"), "e99bc":D("st_cream","st_white",[(3.8,["o","P","o"]),(3.6,["o","P","o"]),(3.2,"s")],n=3,pil="ends",cor=.4,par="bal",gab=[(.5,.4,2.8,"ped",(1.4,1.4,None))]),
 "152bf":D("st_white","st_white",[(3.6,"s-"),(3.2,"s-")],n=2,roof="mans",dor=(2,1.3,"flat")), "65df1":D("st_cream","st_white",[(3.8,["s","T","s"]),(3.4,"c")],n=3,pil="all",par=None,roof="mans",dor=(3,1.9,"tri")), "4ec70":D(PO,PO,[(4.0,["R","o"]),(3.7,"R")],n=2,pil="all",cor=.45,roof="hip"),
 "bdc8c":D("st_grey","st_grey",[(4.2,"s^"),(3.7,"s-"),(3.4,"s"),(3.0,"s")],bay=3.1,cor=.6,par="bal",roof="french",gf=5.0,ground="stone",gmat="st_grey",gbay=3.9),
 "759ac":D("st_rub","st_yel",[(4.1,"R"),(4.0,"G")],bay=3.7,pil="all",cor=.4,par="bat",shop=["sh_blue"],roof="flat"), "d113a":D("st_rub","st_yel",[(4.1,"T"),(4.0,"Y")],bay=4.7,pil="all",cor=.4,par="bat",roof="hip"),
 "db7a5":D("st_cream","st_white",[(4.0,"c",6),(3.6,"P"),(3.0,"C")],n=3,pil="ends",cor=.4,names=["THE PHILHARMONIC"],units=1,shop=["sh_wood"]), "65923":D("st_grit",B,[(4.0,"T"),(3.6,"G"),(3.4,"R")],n=3,cor=.45,pil="ends",names=["THE PHILHARMONIC"],units=1,shop=["sh_wood"],shaft="st_terra"),
 "822d1":D("pennant",B,[(3.8,"G"),(3.8,["g","G","g"])],n=3,cor=.25,par=None,gab=[(1/6,.32,3.2,"tri"),(.5,.34,3.8,"tri",(1.0,1.0,"full")),(5/6,.32,3.2,"tri")],bands="st_terra",shaft="st_terra",roof="gable"),
 "0366b":D("st_red",B,[(3.8,"C"),(3.4,"s"),(3.2,"g")],n=3,pil="ends",cor=.45,shop=["sh_black"],pin=(0,1)), "69273":D("st_sand",B,[(3.8,"o"),(3.4,"s"),(3.2,"s")],n=4,pil="ends",cor=.45,shop=["sh_green"],par="bal"),
 "340d8":D("st_sand",B,[(4.2,"C"),(3.8,"c"),(3.5,"G")],bay=3.3,pil="ends",cor=.5,par=None,roof="french",units=4,shop=["sh_green"],names=["GREAT WESTERN"],gab=[(.5,.2,3.4,"tri")]),
 "a2ede":D("st_cream","st_white",[(4.3,"s^"),(3.7,"s-"),(3.4,"s"),(3.0,"s")],bay=3.0,cor=.7,par="bal",roof="hip",gf=5.0,ground="stone",gmat="st_cream",gbay=3.6), "1b8af":dict(mod="grid",w=B,d="st_sand",nf=2,fh=4.2,bay=5.2,arch="round",names=["CAPITOL"]),
 # Queen Street
 "e4b57":dict(parts=[(12,D(PO,PO,[(4.2,"S"),(3.6,"T")],n=3,pil="all",cor=.5)),(18,dict(giant=1,w=PO,d=PO,n=5,H=9.8,nf=2,dia=.95,order="doric",fr="copper_green",spand="copper_green",shop=["sh_teal"],gf=4.8)),(31,dict(mod="grid",w="st_white",d=PO,nf=3,bay=3.4))],roof="flat"),
 "d7e54":D("st_sand",B,[(4.0,"P"),(3.5,"P"),(3.2,"P")],bay=3.3,cor=.6,par="wall",units=4,shop=["sh_red"],names=["PRINCIPALITY"],turret=1,roof="flat",fr="dark_frame"), "ca168":D("st_grit","st_grit",[(4.2,"S",4),(3.6,"P",4),(2.9,"s",6)],n=3,pil="ends",cor=.4,gab=[(.17,.3,2.4,"oc"),(.5,.34,3.4,"dutch",(1.5,.75,"round")),(.83,.3,2.4,"oc")],shop=["sh_black"],names=["BANC"],tall=1),
 "fc607":D(B,B,[(4.1,["r","o","r"]),(3.7,["c","o","c"]),(3.2,["s","P","s"])],bay=3.6,pil="all",cor=.5,gab=[(.12,.1,2.4,"tri"),(.5,.1,2.4,"tri"),(.88,.1,2.4,"tri")],roof="gable",units=8),
 "e81a7":D("st_sand",B,[(4.0,"Y"),(3.7,"G"),(3.5,"g")],n=7,cor=.4,par="bat",pin=(0,.29,.71,1),shaft="st_terra",bands="st_terra",roof="gable"), "8d96d":D(PO,PO,[(6.4,"r")],n=3,pil="col",cor=.7,par="wall",gab=[(.5,.4,2.6,"ped")],gf=1.2,ground="bank",roof="flat"),
 "426f1":dict(mod="band",w="st_conc",d="st_conc",nf=3,shop=["sh_navy"],names=["PHARMACY","FFERYLLFA"]), "a8fd9":dict(mod="grid",w=PO,d=PO,nf=4,bay=3.0,fr="dark_frame"), "996b9":dict(mod="grid",w="st_white",d="st_white",nf=3,bay=2.6), "1a0cc":dict(mod="clad",w="st_sand",d="st_panel",nf=3,at=(.3,.7)), "6d937":dict(mod="grid",w=PO,d=PO,nf=3,bay=3.6,shop=["sh_green"],names=["FOOD HALL"]), "992a4":dict(mod="band",w="st_conc",d="st_panel",nf=3), "ed155":dict(mod="band",w="st_conc",d="st_conc",nf=4), "2afcf":dict(mod="band",w="st_conc",d="st_panel",nf=3),"76bed":dict(mod="grid",w="st_conc",d=PO,nf=4,bay=3.3),"d2383":dict(mod="grid",w=PO,d=PO,nf=3,bay=3.8,arch="seg"),
 "b9df2":D(B,B,[(4.0,"P-"),(3.7,"s-"),(3.3,"s")],bay=3.0,pil="all",cor=.7,par=None,roof="park",units=9,gf=4.8), "ea2b6":D("st_red","st_terra",[(4.0,"S"),(3.6,"R")],n=5,cor=.4,gab=[(.3,.34,3.6,"dutch",(1.4,1.8,"round")),(.7,.34,3.6,"dutch",(1.4,1.8,"round"))],pil="all",roof="gable"),
 # the Hayes, Wharton Street, Caroline Street
 "a6730":D(B,B,[(4.4,"P-")],bay=4.6,cor=.3,br=False,par="wall",ground="stone",garch="round",gbay=4.6,gf=6.2,fr="dark_frame",roof="flat",rich=False), "fd3ab":D("st_red2","st_red",[(4.0,"c"),(3.8,"r")],n=7,pil="all",cor=.4,gab=[(.5,.24,3.4,"dutch")],pin=(0,.36,.64,1),names=["DUKE OF WELLINGTON"],units=2,shop=["sh_black"]),
 "32c12":D("pennant",B,[(3.9,"t"),(3.8,"T")],n=1,pil="ends",bands="st_red",cor=.45,shaft="st_red",arc="ROYAL ARCADE",shop=["sh_black"]), "cdb3d":D("st_white","st_white",[(3.3,"s"),(3.0,"s")],n=2,pil="ends",par=None), "273a4":D("st_white","st_white",[(3.3,"s"),(3.0,"s")],n=2,pil="ends",par=None),
 "b19ae":D("st_sand",B,[(4.0,"S"),(3.6,"R"),(3.4,"R")],bay=4.0,pil="all",cor=.5,par=None,roof="mans",dor=(6,1.8,"seg"),units=4,shop=["sh_wood"],shaft="st_terra",bands="st_terra"), "3b6ae":D("st_sand",B,[(4.0,["R","o","o","R"]),(3.7,["T","o","o","T"]),(3.5,"R")],n=4,pil="all",cor=.5,gab=[(.5,.44,4.0,"dutch",(1.6,2.0,"round"))],par=None,roof="mans",dor=(2,1.8,"seg"),shop=["sh_wood"],shaft="st_terra",arc="MORGAN ARCADE"),
 "22031":D("st_sand",B,[(4.0,"S"),(3.6,"R"),(3.4,"R")],bay=4.0,pil="all",cor=.5,par=None,roof="mans",dor=(5,1.8,"seg"),shop=["sh_wood"],shaft="st_terra",bands="st_terra"), "549d1":D("st_sand",B,[(4.0,"S"),(3.6,"R"),(3.4,"R")],bay=4.0,pil="all",cor=.5,par=None,roof="mans",dor=(5,1.8,"seg"),shop=["sh_wood"],shaft="st_terra"),
 "f3303":D("st_yel",B,[(3.9,"t^"),(3.5,"S~")],bay=3.5,pil="all",cor=.45,roof="mans",dor=(4,1.6,"seg")), "82706":D("st_yel",B,[(3.7,"o"),(3.4,"o")],n=4,par=None,cor=.35,bands="st_red",roof="gable"), "dc9a4":dict(mod="clad",w="st_buff",d="st_panel",nf=3,at=(.2,.5,.8),shop=["sh_black"],names=["HOWELLS"]), "c45e7":dict(mod="clad",w="st_buff",d="st_panel",nf=3,at=(.5,),shop=["sh_black"],names=["HOWELLS"]),
 "30e01":D("st_cream","st_white",[(3.7,"o"),(3.4,["P","T","P"])],n=7,cor=.4,par="bal",gab=[(.5,.2,3.0,"tri")],arc="WYNDHAM ARCADE",shop=["sh_green"]), "17bad":D("st_white","st_white",[(3.2,"s"),(2.8,"s")],n=2,names=["KING'S CROSS"]), "a1727":D("st_white","st_white",[(3.2,"s"),(2.8,"s")],bay=2.8,names=["KING'S CROSS"],units=1),
 "5a83d":D("st_white","st_white",[(3.4,"s"),(3.0,"s")],bay=2.9,par=None,names=["OWAIN GLYNDWR"],shop=["sh_black"],roof="hip"), "f2c08":D("st_white","st_white",[(3.4,"P"),(3.1,"s")],bay=3.0,roof="hip"),
}
V=[ # fronts typical of the older streets
 D("st_red",B,[(3.7,"c"),(3.4,"c")],bay=2.5,cor=.35), D("st_white","st_white",[(3.6,"s-"),(3.1,"s")],bay=2.6,par=None,cor=.35,pil="ends"), D("st_cream","st_white",[(3.7,"s^"),(3.3,"s"),(2.8,"s")],bay=2.6,cor=.4,pil="ends"),
 D(B,B,[(3.9,"P"),(3.5,"C"),(3.2,"R")],bay=3.4,cor=.45,pil="all"), D("st_yel",B,[(3.7,"o"),(3.4,"P")],bay=3.8,par=None,roof="mans",dor=(2,1.4,"tri")), D("st_red",B,[(3.8,"S"),(3.5,"v"),(3.3,"C")],bay=3.8,gab=[(.5,.6,3.4,"dutch",(1.2,1.5,"round"))],cor=.35),
 D("st_grey","st_grey",[(3.6,"s"),(3.2,"s")],bay=2.7,roof="mans",dor=(2,1.3,"flat")), D("pennant",B,[(3.8,"R"),(3.5,"R")],bay=3.0,cor=.35,gab=[(.5,.5,2.8,"tri")],shaft="st_terra"), D(PO,PO,[(4.0,"S"),(3.5,"P")],bay=3.8,cor=.4,pil="all")]
M_=[dict(mod="grid",w=PO,d=PO,nf=3,bay=3.2),dict(mod="band",w="st_conc",d="st_panel",nf=3),dict(mod="clad",w="st_sand",d="st_panel",nf=2,at=(.5,)),dict(mod="grid",w="st_white",d="st_grey",nf=3,bay=2.8,fr="white_wood")]
SMALL=[D("st_white","st_white",[(3.2,"s"),(2.8,"s")],bay=2.4,par=None,cor=.2,br=False),D("st_red",B,[(3.3,"c"),(2.9,"s")],bay=2.4,par=None,cor=.25),D("st_cream","st_white",[(3.2,"P")],bay=3.0,cor=.25),D("st_blue","st_white",[(3.2,"s"),(2.8,"s")],bay=2.4,par=None,cor=.2),D("st_pink","st_white",[(3.2,"s"),(2.7,"s")],bay=2.4,cor=.2)]
def typical(i,street,L):
    r=R_(i,"v")
    if street in("Caroline Street",): return SMALL[int(r*len(SMALL))]
    if street=="Charles Street": return D(*(("st_cream","st_white") if r<.5 else ("st_white","st_white") if r<.8 else ("st_red",B)),[(3.6,"s-"),(3.1,"s")],bay=2.3,par=None,cor=.4,pil="ends",ground="stone",garch=None,gbay=2.3,gmat="st_cream" if r<.8 else B,gf=3.9)
    if street in("Queen Street","Castle Street") and (r<.5 or L>18): return M_[int(R_(i,"m")*len(M_))]
    if L>18: return M_[int(R_(i,"m")*len(M_))]
    if L<7: return (V+SMALL[:2])[int(r*(len(V)+2))]
    return V[int(r*len(V))]

# ---------------------------------------------------------------- reading the map
@functools.lru_cache(None)
def streets_():
    S={}
    for r in table("segment"):
        n=(r.get("names") or {}).get("primary") if isinstance(r.get("names"),dict) else None
        if n in MAIN or n in ARC:
            g=geom_xy(r["geometry"])
            if g.intersects(ZONE.buffer(20)): S.setdefault(n,[]).append(g)
    S["Saint Mary Street"].append(LineString([(-115,350),(-90,310),(-65,270),(-40,225),(-20,180)]))                # the pedestrian middle section carries no name in the map data
    R={n:shapely.line_merge(shapely.union_all(g)) for n,g in S.items()}
    for n,b in(("Royal Arcade",sbox(20,120,131.5,206)),("Morgan Arcade",sbox(5,160,118,270)),("Wyndham Arcade",sbox(66,30,150,106))): R[n]=R[n].intersection(b)
    return R
def corridor(): S=streets_(); return shapely.union_all([S[n].buffer(1.75,cap_style="flat",join_style="mitre") for n in ARC if n in S])
@functools.lru_cache(None)
def plots():
    """[(id, polygon, fronts [(frame, street)], other open edges)]"""
    A=[(b["id"],max(polys(geom_xy(b["geometry"])),key=lambda q:q.area)) for b in table("building") if geom_xy(b["geometry"]).intersects(ZONE)]; T=shapely.STRtree([p for _,p in A]); S=streets_(); out=[]; near=lambda m,i:any(A[j][0]!=i and A[j][1].distance(m)<.05 and A[j][1].area>40 for j in T.query(m.buffer(.1)))
    for i,p in A:
        if (p.area<45 and i[:5] not in SPEC) or i[:5] in SKIP or not ZONE.contains(p.representative_point()): continue
        q=shapely.geometry.polygon.orient(p.simplify(.35),1.0); c=[np.array(x[:2]) for x in q.exterior.coords][:-1]; n=len(c); tag=[]
        for a in range(n):
            u,v=c[a],c[(a+1)%n]; L=float(np.hypot(*(v-u))); 
            if L<.05: tag.append((None,False)); continue
            nn=np.array([(v-u)[1],-(v-u)[0]])/L; mid=(u+v)/2; op=not near(Point(mid+nn*2.0),i); st=None
            if op:
                D_=sorted((S[s].distance(Point(mid+nn*5)),s) for s in MAIN if s in S)
                if D_[0][0]<(14.5 if D_[0][1] in WIDE else 9.5) and not near(Point(mid+nn*5),i): st=D_[0][1]
            tag.append((st,op))
        F=[]; O=[]; used=set()
        s0=next((a for a in range(n) if tag[a][0] is None),0)                    # join nearly straight runs into one front
        run=[]
        def close():
            if run:
                f=Fr(c[run[0]],c[(run[-1]+1)%n]); 
                if f.L>2.0: F.append((f,tag[run[0]][0]))
            run.clear()
        for e in range(n):
            a=(s0+e)%n
            if tag[a][0] is None:
                close(); 
                if tag[a][1]: O.append(Fr(c[a],c[(a+1)%n])) if np.hypot(*(c[(a+1)%n]-c[a]))>.3 else None
                continue
            if run:
                d0=c[(run[-1]+1)%n]-c[run[0]]; d1=c[(a+1)%n]-c[a]; ang=abs(math.degrees(math.atan2(d0[0]*d1[1]-d0[1]*d1[0],d0@d1)))
                if ang>13: close()
            run.append(a)
        close()
        G=[]                                                                    # pieces of the same front separated by a small recess
        for f,s in sorted(F,key=lambda t:-t[0].L):
            for j,(g,s2) in enumerate(G):
                if f.d@g.d>.985 and abs((f.p-g.p)@g.n)<1.6 and abs((f.q-g.p)@g.n)<1.6 and (abs((f.p-g.q)@g.d)<2.5 or abs((g.p-f.q)@g.d)<2.5): a=(f.p if (f.p-g.p)@g.d<0 else g.p); b=(f.q if (f.q-g.q)@g.d>0 else g.q); G[j]=(Fr(a,b),s2); break
            else: G.append((f,s))
        if G: out.append((i,q,G,O))
    for i,p in A:                                                               # the Mill Lane end of Wyndham Arcade
        if i[:5]=="30e01": q=shapely.geometry.polygon.orient(p.simplify(.35),1.0); f=max(edges([c[:2] for c in q.exterior.coords][:-1]),key=lambda e:e.L*(e.n[0]>.6)); out=[o for o in out if o[0]!=i]+[(i,p,[(f,"Mill Lane")],[])]
    return out

# ---------------------------------------------------------------- building it
def build_plot(k,i,P,F,O,cor):
    F=sorted(F,key=lambda t:-t[0].L); f0,st=F[0]; s=SPEC.get(i[:5]) or typical(i,st,f0.L); z0=float(ground_z(*f0(f0.L/2,0,1.5)[:2]))+.45; seed=i[:8]; E=top=None
    for f,_ in F:                                                               # small recesses in the outline would show as walls behind the shop glass
        if f.L>2.5: b=Polygon([f(.02,0,0)[:2],f(f.L-.02,0,0)[:2],f(f.L-.02,0,-3.6)[:2],f(.02,0,-3.6)[:2]]).intersection(P.convex_hull); u=max(polys(shapely.union(P,b,grid_size=.01)),key=lambda p:p.area); P=u if u.area<P.area*1.35 else P
    X=[LineString([f(0,0)[:2],f(f.L,0)[:2]]).intersection(cor) for f,_ in F]; X=[x for x in X if not x.is_empty and x.length>2]
    if X and not s.get("arc"): S_=streets_(); s=dict(s,arc=min((n for n in ARC if n in S_),key=lambda n:S_[n].distance(X[0])).upper())   # an arcade comes out here
    if s.get("parts"): s0=s; s=s["parts"][0][1]
    else: s0=None
    for f,_ in F:
        gap=None; g=LineString([f(0,0,.0)[:2],f(f.L,0,.0)[:2]]).intersection(cor.buffer(.2))
        if not g.is_empty and s.get("arc"): t=[(np.array(q)-f.p)@f.d for q in shapely.get_coordinates(g)]; gap=(max(.5,min(t)),min(f.L-.5,max(t))); gap=gap if gap[1]-gap[0]>1.5 else None
        if s0:
            W=sum(p[0] for p in s0["parts"]); a=0; 
            for w,q in s0["parts"]:
                b=a+w*f.L/W; h=Fr(f(a,0)[:2],f(b,0)[:2]); r=giant(k,h,q,z0,(seed,a)) if q.get("giant") else modern(k,h,q,z0,(seed,a)) if q.get("mod") else front(k,h,q,z0,(seed,a)); E=max(E or 0,r[0]); top=max(top or 0,r[1]); a=b
            continue
        if s.get("giant"): q=dict(s); q["n"]=max(1,int(round(s["n"]*f.L/f0.L))) if f.L<f0.L*.8 else s["n"]; r=giant(k,f,q,z0,(seed,round(f.L))) if f.L>5 else front(k,f,D(s["w"],s["d"],[(s["H"]/2,"."),(s["H"]/2,".")],n=1,cor=.8,ground="stone",gbay=9,gf=s.get("gf",4.6)),z0,seed)
        elif s.get("mod"): r=modern(k,f,s,z0,(seed,round(f.L)))
        elif s.get("ground")=="bank":
            q=dict(s); q["ground"]="stone"; q["gbay"]=99; r=front(k,f,q,z0,seed)
        else:
            q=dict(s)
            if f.L<f0.L*.8 or (f is not f0 and "n" in q):
                b=f0.L/q["n"] if q.get("n") else q.get("bay",3.0); q.pop("n",None); q["bay"]=b; q["fl"]=[(a[0],a[1] if isinstance(a[1],str) else a[1][0]) for a in q["fl"]]; q["units"]=None
                if f.L<6: q["gab"]=(); q["pin"]=(); q["pil"]=None
            r=front(k,f,q,z0,(seed,round(f.L)),gap)
            if s.get("arch") and f is f0: archway(k,f,s,z0)
        E=max(E or 0,r[0]); top=max(top or 0,r[1])
    roof=s0["roof"] if s0 else s.get("roof") or ("flat" if s.get("mod") or s.get("giant") else "gable" if R_(i,"rf")<.6 else "flat"); mw=s["w"] if s["w"] in("st_red","st_red2","st_yel","pennant","st_buff") else ("st_buff" if R_(i,"mw")<.4 else "st_red" if R_(i,"mw")<.7 else "st_grey")
    lp=loc_(f0,P); depth=lp.bounds[3]; corner=len([f for f,_ in F if f.L>4])>1; dp=min(11.5,depth); zb=z0-1.5
    if depth-dp<4: dp=depth
    C=P.intersection(cor)
    if roof in("gable","mans","gablef") and not corner and depth>5:
        A=P.intersection(Polygon([f0(-80,0,1)[:2],f0(-80,0,-dp)[:2],f0(f0.L+80,0,-dp)[:2],f0(f0.L+80,0,1)[:2]])); Bk=P.difference(A.buffer(.01)); g=E+.15 if s.get("par","wall") else E+.35
        if roof=="mans": pr=[(0,g),(.5,g),(1.7,g+2.5),(dp*.55,g+3.4),(dp,g+.6)]
        elif roof=="gablef": pr=[(0,g),(dp,g)]
        else: pr=[(0,g),(.35,g),(dp*.5,g+min(3.0,dp*.27)),(dp,g)]
        parts=[A] if C.is_empty else [A.difference(C)]; [body(k,f0,q,pr,"slate" if roof!="gablef" else "lead",mw,zb if C.is_empty else z0+4.2) for q in polys(A)]
        if not C.is_empty: [lowwalls(k,F,q,zb,z0+4.2,mw) for q in polys(parts[0]) if q.area>1]; [k.flat(q,z0+4.2,"render_white") for q in polys(A.intersection(C))]
        if roof=="gablef":                                                     # steep roof running back from a front gable
            h=f0.L*.55; a,b=f0(.3,0,-.3),f0(f0.L-.3,0,-.3); r=f0(f0.L/2,0,-.3); a2,b2,r2=f0(.3,0,-dp),f0(f0.L-.3,0,-dp),f0(f0.L/2,0,-dp); q=lambda p,z:(p[0],p[1],z); k.add([q(a,g),q(r,g+h),q(r2,g+h),q(a2,g),q(b,g),q(b2,g)],[(0,1,2,3),(1,4,5,2)],"slate"); k.add([q(a2,g),q(b2,g),q(r2,g+h)],[(0,1,2)],mw)
        if s.get("dor"): n,w,kd=s["dor"]; n=max(1,min(n,int(f0.L/(w+.7)))); [dormer(k,f0,f0.L*(j+.5)/n,w,g+.25,1.75,.75,kd,s["w"] if s["w"] in("st_white","st_cream") else s["d"],B if s["d"]==B else "white_wood",2.4) for j in range(n)]
        ridge=pr[2][1] if roof=="gable" else pr[-2][1]
        for a in((.35,f0.L-.35) if R_(i,"ch")<.6 else (.35,)): q=f0(a,0,-dp*.5); k_=3+int(R_(i,a)*3); chimney(k,q[0],q[1],ridge,f0.r+pi/2,k_,"st_red" if mw!="st_yel" else "st_yel") if roof!="gablef" and P.buffer(.5).contains(Point(q[:2])) else None
        rear=E-(3.0 if len(s.get("fl",[1,1]))>1 else .5)
        for q in polys(Bk.difference(cor)):
            if q.area<2: continue
            k.walls(q,zb,rear,mw); k.flat(q,rear-.35,"roof_flat"); 
            if q.area>60: BY.plant(k,q.buffer(-1.5),rear-.35,zlib.crc32(i.encode())%997,2)
    else:
        for q in polys(P):
            for f in edges([c[:2] for c in q.exterior.coords][:-1]):
                if any(abs(f.d@g.d)>.9 and LineString([g.p,g.q]).buffer(2.4).contains(Point((f.p+f.q)/2)) for g,_ in F) or f.L<.05: continue
                if C.is_empty: k.add([f(0,zb),f(f.L,zb),f(f.L,top-.1),f(0,top-.1)],[(0,1,2,3)],mw)
        base=top-.75 if roof!="hip" else E+.3
        body_=P.difference(cor) if not C.is_empty else P
        if not C.is_empty: [lowwalls(k,F,q,zb,top-.1,mw) for q in polys(body_) if q.area>2]
        if roof=="hip": k.flat(P,E+.25,"lead"); [sloped(k,q.buffer(-.45,join_style=2),E+.3,.75,1.4,3.2,"slate","lead") for q in polys(body_)]
        elif roof in("french","park"): french(k,F,P,E,top,s,i)
        else:
            for q in polys(body_):
                k.flat(q,base,"roof_flat")
                if q.area>90: BY.plant(k,q.buffer(-2.0),base,zlib.crc32(i.encode())%997,3)
        if roof=="hip" and f0.L>5: [chimney(k,*f0(f0.L*x,0,-min(5,depth*.5))[:2],E+2.6,f0.r+pi/2,4,"st_red") for x in((.12,.88) if f0.L>12 else (.85,))]
    for x in range(s.get("chim",0)): q=f0(f0.L*(x+.5)/s["chim"],0,-3.2); chimney(k,q[0],q[1],E+3.0,f0.r,6,s["w"])
    for n_,g in enumerate(O):
        if g.L>1 and cor.distance(Point(g(g.L/2,0,1)[:2]))>.3: h=E if roof not in("gable","mans","gablef") or -((np.array(g(g.L/2,0)[:2])-f0.p)@f0.n)<dp+.2 else E-3.0; rearwall(k,Fr(g(0,0,.03)[:2],g(g.L,0,.03)[:2]),z0,h,mw,(seed,n_))
    if s.get("turret"): turret(k,F,E,top,s)
    if s.get("tower"): clocktower(k,f0,top,s)
    if s.get("round"): cornerdrum(k,F,s,z0,E)
def archway(k,f,s,z0):
    """market entrance: deep moulded round arch through the middle of the front"""
    x,w=s["arch"]; a=f.L*x; o=(a,z0-.3,w,5.6,"round"); O=opoly(*o,g=.55); I=opoly(*o); rel(k,f,Polygon(opoly(*o,g=.9)).intersection(sbox(a-9,z0-.3,a+9,z0+9)).difference(Polygon(I)),-.3,.38,s["d"]); n=len(I)
    k.add([f(*p,.36) for p in I]+[f(*p,-9) for p in I],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(1,n)],"render_cream"); k.add([f(*p,.37) for p in I],[tuple(range(n))],"sg_void" if False else "sh_black"); words(k,f,"CARDIFF MARKET",a,z0+3.1,w*.86,"sh_gold",.42); rbox(k,f,a-w/2,a+w/2,z0+2.9,z0+3.8,.36,.4,"sh_green"); hood(k,f,a,z0+5.9,w+1.6,s["d"],"seg",.6)
def turret(k,F,E,top,s):
    """Principality House: round corner with a drum, columns and a clock cupola"""
    f=min((g for g,_ in F),key=lambda g:g.L); q=f(f.L/2,0,-2.6); x,y=q[0],q[1]; d="bath"; lathe(k,x,y,top-.4,[(3.4,0),(3.4,1.1),(3.7,1.2),(3.7,1.5),(2.5,1.6),(2.5,2.6)],28,d)
    for i in range(8): t=2*pi*i/8; k.stamp(t_column(2.9,.4,"doric",d,10),x+2.0*math.cos(t),y+2.0*math.sin(t),top+2.2)
    lathe(k,x,y,top+2.2,[(1.55,0),(1.55,2.9)],16,"sh_black"); lathe(k,x,y,top+5.1,[(2.5,0),(2.7,.25),(2.7,.45),(2.0,.6),(2.0,2.4),(2.3,2.6),(2.3,2.8)],24,d); lathe(k,x,y,top+7.9,[(2.1,0),(2.0,.6),(1.6,1.3),(.9,1.9),(.25,2.2),(.2,2.9),(.02,4.0)],20,"lead",merge=True,cap=False)
    for t in range(4): a=f.r-pi/2+t*pi/2; n=(math.cos(a),math.sin(a)); p=(x+n[0]*2.0,y+n[1]*2.0); g=Fr((p[0]+n[1]*1,p[1]-n[0]*1),(p[0]-n[1]*1,p[1]+n[0]*1)); g=g if g.n@np.array(n)>0 else Fr(g.q,g.p); dial(k,g,top+6.6,.8)
def clocktower(k,f,top,s):
    """Hodge House: square clock turret over the middle of the front"""
    q=f(f.L/2,0,-4.0); d=s["d"]; k.bx(q[0],q[1],top-.5,6.4,6.4,4.4,d,f.r); k.bx(q[0],q[1],top+3.9,7.2,7.2,.5,d,f.r); k.bx(q[0],q[1],top+4.4,4.6,4.6,4.6,d,f.r); k.bx(q[0],q[1],top+9.0,5.4,5.4,.5,d,f.r); k.bx(q[0],q[1],top+9.5,4.2,4.2,1.8,"copper_green",f.r,.25,.25); lathe(k,q[0],q[1],top+11.3,[(.3,0),(.2,.6),(.05,.8),(.03,3)],8,"copper_green")
    for t in range(4): a=f.r+t*pi/2; e=np.array([math.cos(a),math.sin(a)]); n=np.array([e[1],-e[0]]); c=np.array(q[:2])+n*2.3; dial(k,Fr(c-e*2.3,c+e*2.3),top+6.8,1.5)
    a=f.L/2; rbox(k,f,a-3.0,a+3.0,0,0,0,0,d); z0=f(0,0)[2]
def cornerdrum(k,F,s,z0,E):
    """Howells: plain rounded corner pier with a carved panel and a lion's-head frieze line"""
    d=s["d"]; a,b=sorted((g for g,_ in F),key=lambda g:-g.L)[:2]; M=np.array([a.d,-b.d]).T; t=np.linalg.solve(M,b.p-a.p); X=a.p+a.d*t[0]; nn=a.n+b.n; nn/=np.hypot(*nn); g=Fr(X-np.array([-nn[1],nn[0]]),X+np.array([-nn[1],nn[0]])); g=g if g.n@nn>0 else Fr(g.q,g.p); c_=X-(a.n+b.n)*2.95/(1+a.n@b.n); q=(c_[0],c_[1]); H=E+1.5+s.get("attic",0)+1.05-z0; lathe(k,q[0],q[1],z0-1.5,[(3.0,0),(3.0,H+1.5)],36,d); lathe(k,q[0],q[1],E,[(3.05,0),(3.1,.5),(3.2,.55),(3.2,1.0),(3.8,1.3),(3.8,1.5),(3.05,1.55)],36,d); lathe(k,q[0],q[1],z0+s.get("gf",5)-.4,[(3.05,0),(3.25,.1),(3.25,.4),(3.02,.45)],36,d)
    for t in(-.5,.5): 
        n=np.array([math.cos(g.r-pi/2+t),math.sin(g.r-pi/2+t)]); e=np.array([-n[1],n[0]]); c=np.array(q[:2])+n*3.0
    n=np.array([math.cos(g.r-pi/2),math.sin(g.r-pi/2)]); e=np.array([-n[1],n[0]]); c=np.array(q[:2])+n*2.95; h=Fr(c-e*1.2,c+e*1.2); rbox(k,h,.1,2.3,E-3.6,E-1.0,-.4,.16,d); rng=[R_(j) for j in range(40)]
    for j in range(14): p=h(.4+1.6*rng[j],E-3.3+2.0*rng[j+14],.18); ell(k,p,(.22,.16,.3),d,8,5,h.r)
    words(k,h,"HOWELLS",1.2,z0+7.2,2.2,"sh_black",.12)
def french(k,F,P,E,top,s,i):
    """steep French roofs: Royal Hotel and Park Hotel"""
    k.flat(P,E+.4,"lead"); f=F[0][0]
    for q in polys(P.buffer(-.5,join_style=2)): sloped(k,q,E+.45,1.5,1.0,3.6,"slate","lead")
    for g,_ in F:
        if g.L<8: continue
        n=int(g.L/3.3); [dormer(k,g,g.L*(j+.5)/n,1.5,E+.9,1.7,.95,"seg",s["d"],"white_wood",2.2) for j in range(n)]
        X=(0,1) if s["roof"]=="french" else (0,.5,1)
        for x in X:                                                            # pavilions with high truncated roofs and iron cresting
            w=min(9.0,g.L*.24); a=min(max(x*g.L,w/2),g.L-w/2); d_=8.0; c=g(a,0,-d_/2-.1); h=3.4 if s["roof"]=="french" else 1.2; k.bx(c[0],c[1],E-.2,w,d_,h+.2,s["w"],g.r); sg=Fr(g(a-w/2,0,-.05)[:2],g(a+w/2,0,-.05)[:2]); O=[(w*(j+.5)/3,E+.9,1.2,h-1.3,None) for j in range(3)] if h>2 else []
            wall(k,sg,E,E+h,O,s["w"]) if O else None; [sash(k,sg,o,s["d"],s["w"]) for o in O]; k.bx(c[0],c[1],E+h,w+.8,d_+.8,.45,s["d"],g.r); z=E+h+.45; k.bx(c[0],c[1],z,w,d_,4.6,"slate",g.r,.52,.52,"lead"); [dormer(k,sg,w/2+t,1.4,z+.3,1.7,.5,"seg",s["d"],"white_wood",1.6) for t in(-1.5,1.5)]
            for t in np.linspace(-.25,.25,7):
                for u in(-1,1): p=(c[0]+g.d[0]*w*t+g.n[0]*u*d_*.25,c[1]+g.d[1]*w*t+g.n[1]*u*d_*.25); k.frustum(p[0],p[1],z+4.6,z+5.5,.04,.02,"black_metal",5)
        for x in(.2,.5,.8): p=g(g.L*x,0,-7); chimney(k,p[0],p[1],E+5.2,g.r,5,s["w"])

def arcade(k,name,line,seed):
    """a Victorian arcade open from street to street: tiled floor, little shopfronts, upper windows, iron ribs and a glazed roof"""
    cor=line.buffer(1.75); cs=[line] if line.geom_type=="LineString" else list(line.geoms); H1=3.5; H2=7.0
    B=shapely.union_all([P for _,P,_,_ in plots()]).union(shapely.union_all([geom_xy(b["geometry"]) for b in table("building") if geom_xy(b["geometry"]).intersects(cor)]))
    full=B.buffer(.05); fz=shapely.union_all([LineString([f(0,0)[:2],f(f.L,0)[:2]]).buffer(3.4,cap_style="flat") for _,_,F,_ in plots() for f,_ in F]); fits=lambda f,a,b:(lambda q:full.buffer(.1).contains(q) and q.intersection(fz).area<.3)(Polygon([f(a,0,0)[:2],f(b,0,0)[:2],f(b,0,-2.4)[:2],f(a,0,-2.4)[:2]]))
    B=B.buffer(2.3,join_style="mitre").buffer(-2.8,join_style="mitre"); L_=[]
    for l in cs:
        l=shapely.line_merge(l.intersection(B)) if l.intersection(B).geom_type!="LineString" else l.intersection(B)
        L_+=[l] if l.geom_type=="LineString" else [g for g in getattr(l,"geoms",[]) if g.geom_type=="LineString"]
    for a_,l in enumerate(L_):
        if l.length<8: continue
        l=l.simplify(.4); z=lambda x,y:float(ground_z(x,y))+.46; k.drape(l.buffer(1.75,cap_style="flat",join_style="mitre"),.47,"paving",6); c=[np.array(p[:2]) for p in l.coords]
        for s_ in(1,-1):
            o=l.offset_curve(1.72*s_,join_style="mitre"); q=[np.array(p[:2]) for p in o.coords]; q=q[::-1] if (q[0]-c[0])@(q[0]-c[0])>(q[-1]-c[0])@(q[-1]-c[0]) else q
            for j,(u,v) in enumerate(zip(q,q[1:])):
                f=Fr(u,v) if s_>0 else Fr(v,u)
                if f.L<2: continue
                z0=z(*f(f.L/2,0)[:2]); n=max(1,int(round(f.L/3.8))); w=f.L/n
                for i in range(n):
                    e=(seed,a_,s_,j,i)
                    if not fits(f,w*i,w*(i+1)): rbox(k,f,w*i,w*(i+1),z0-.1,z0+H1,-.06,.0,"sh_wood"); [rbox(k,f,w*i+w*(t+.12)/3,w*i+w*(t+.88)/3,z0+.3+1.7*u,z0+1.8+1.45*u,0,.04,"sh_wood") for t in range(3) for u in(0,1)]      # panelling where a shop would poke through the street front
                    else: shop(k,f,w*i,w*(i+1),z0,H1,e,("sh_green","sh_wood","sh_black","sh_cream")[int(R_(seed)*3.99)] if R_(e)<.7 else None,None,"old",False)
                    ar=("round","seg",None)[int(R_(seed,"w")*2.99)]; O=[(w*(i+t),z0+H1+.8,min(1.15,w*.32),1.9,ar) for t in(.27,.73)]; wall(k,f,z0+H1,z0+H2,O,"st_cream",w*i,w*(i+1)); [sash(k,f,x,"st_white","st_cream",True,2,2,rev=.12) for x in O]; rbox(k,f,w*i-.12,w*i+.12,z0+H1,z0+H2,0,.12,"st_white")
                rbox(k,f,0,f.L,z0+H2-.25,z0+H2,0,.26,"st_white"); rbox(k,f,0,f.L,z0+H1,z0+H1+.18,0,.3,"st_white")
        for u,v in zip(c,c[1:]):
            g=Fr(u,v); z0=z(*(u+v)/2)+H2; n=max(1,int(g.L/2.4)); hw=1.72; r=1.35
            for sd in(1,-1): k.add([g(0,z0,sd*hw),g(g.L,z0,sd*hw),g(g.L,z0+r,0),g(0,z0+r,0)],[(0,1,2,3)],"st_clear"); m=int(g.L/.6); [k.beam(g(g.L*i/m,z0,sd*hw),g(g.L*i/m,z0+r,0),.02,"st_white",4) for i in range(m+1)]
            k.beam(g(0,z0+r,0),g(g.L,z0+r,0),.05,"st_white",6)
            for i in range(n+1):
                x=g.L*i/n; T=[g(x,z0-1.0+1.0*math.sin(t)+.75*math.sin(t),hw*math.cos(t)) for t in np.linspace(0,pi,11)]; tube(k,T,.045,"st_white",5)
                if i%2==1: k.beam(g(x,z0+r,0),g(x,z0-1.3,0),.012,"black_metal",4); p=g(x,z0-1.75,0); ell(k,p,(.18,.18,.26),"st_lamp",8,6); k.frustum(p[0],p[1],p[2]+.22,p[2]+.4,.2,.03,"black_metal",8)

PED={"High Street":13,"Queen Street":15,"The Hayes":22,"Church Street":8,"St. John Street":13,"Trinity Street":12,"Working Street":12,"Caroline Street":8,"Saint Mary Street":15}
def paving(col):
    """the pink and grey granite planks of the pedestrian streets"""
    k=K("streets_paving"); S=streets_(); g=shapely.union_all([S[n].buffer(w,cap_style="flat") for n,w in PED.items() if n in S]); g=g.difference(sbox(-400,-200,400,165).difference(sbox(75,60,400,400))); A=[p for b in table("building") for p in polys(geom_xy(b["geometry"])) if p.intersects(g)]; g=g.difference(shapely.union_all(A).buffer(.02))
    gr=[geom_xy(r["geometry"]) for t in("land_use","land") for r in table(t) if (r.get("class") in("park","grass","garden","cemetery","churchyard","graveyard","grave_yard"))]; gr=[p for p in gr if p.area<20000 and p.intersects(g)]
    g=g.difference(shapely.union_all(gr)) if gr else g
    for p in polys(g):
        if p.area<=25: continue
        p=p.simplify(.1); k.drape(p,.45,"st_pave",7)
        for r in[p.exterior,*p.interiors]:                                      # a kerb face where the paving stops
            c=np.array(shapely.get_coordinates(r.segmentize(4)))[:,:2]; z=np.array([float(ground_z(*q)) for q in c]); n=len(c); k.add(np.vstack([np.column_stack([c,z+.45]),np.column_stack([c,z+.05])]),[(i,i+1,i+1+n,i+n) for i in range(n-1)],"st_grit")
    k.finish(col)

INNER=("e859f","f3082","402b6","902de","4b825")                                 # blocks behind the street fronts that the arcades run through
@functools.lru_cache(None)
def inner_ids(): S=streets_(); L=shapely.union_all([S[n] for n in ARC if n in S]); return [(b["id"],shapely.union_all(polys(geom_xy(b["geometry"])))) for b in table("building") if b["id"][:5] in INNER and geom_xy(b["geometry"]).intersects(L)]
def inner(k):
    """those blocks, three storeys with yard windows, cut open along the arcade so daylight reaches its glass roof"""
    cor=corridor(); U=shapely.union_all([p for _,p in inner_ids()]).difference(shapely.union_all([P for _,P,_,_ in plots()]).buffer(.05)).difference(cor); T_=[geom_xy(b["geometry"]) for b in table("building")]; tr=shapely.STRtree(T_); own=U.union(cor).buffer(.3)
    for j,q in enumerate(polys(U)):
        if q.area<4: continue
        q=q.simplify(.15); g=float(ground_z(q.centroid.x,q.centroid.y)); top=g+9.2; k.flat(q,top-.4,"roof_flat"); m=("st_red","st_buff","st_yel")[int(R_("inner",j)*2.99)]
        if q.area>400: BY.plant(k,q.buffer(-2),top-.4,31+j,5)
        for r in[q.exterior,*q.interiors]:
            c=[p[:2] for p in r.coords][:-1]
            for f in edges(c if r.is_ccw==(r is q.exterior) else c[::-1]):
                if f.L<.1: continue
                o=Point(f(f.L/2,0,.6)[:2])
                if cor.buffer(.15).contains(Point(f(f.L/2,0,.1)[:2])): k.add([f(0,g+7.0),f(f.L,g+7.0),f(f.L,top),f(0,top)],[(0,1,2,3)],"st_white")
                elif f.L>4 and not any(T_[n].contains(o) for n in tr.query(o)): rearwall(k,f,g,top,m,("inner",j,round(f.L)))
                else: k.add([f(0,g-1.5),f(f.L,g-1.5),f(f.L,top),f(0,top)],[(0,1,2,3)],m)

def build(col):
    mats(); only=os.environ.get("ST_ONLY"); cor=corridor(); ks={}
    for i,P,F,O in plots():
        if only and i[:5] not in only.split(","): continue
        cx=P.centroid; t=(int(cx.x//150),int(cx.y//150)); k=ks.setdefault(t,K("streets_%d_%d"%t)); build_plot(k,i,P,F,O,cor)
    if not only or "arcades" in only:
        k=K("arcades"); S=streets_()
        for n in ARC:
            if n in S: arcade(k,n,S[n],n)
        inner(k)
        k.finish(col)
    for k in ks.values(): k.finish(col)
    if not only: paving(col)

if __name__=="__main__":                                                      # writes the list of plots this file replaces
    I=sorted([p[0] for p in plots()]+[i for i,_ in inner_ids()]); json.dump({"exclude_ids":I},open(os.path.splitext(os.path.abspath(__file__))[0]+".json","w"),indent=0); print(len(I),"plots")
    for i,P,F,O in plots(): print(i[:5],[(round(f.L,1),s) for f,s in F],"SPEC" if i[:5] in SPEC else "")
    print("unused",[s for s in SPEC if s not in {i[:5] for i in I}])
