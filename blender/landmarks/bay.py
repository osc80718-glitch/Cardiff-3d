"""Cardiff Bay: Wales Millennium Centre, Senedd, Ty Hywel, Pierhead Building, Roald Dahl Plass, Water Tower and the waterfront sculptures.
Footprints, pillar positions and the Plass outline are from OSM. Heights without a source are estimates: shell 27 m, fly tower 37 m, Senedd roof 15.5 m,
Pierhead eaves 10.5 m and clock tower 28 m, Ty Hywel 20 m, depth of the Plass 1.4 m."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cathays as CP
from cathays import *

def foot(id8,tol=.4):
    b=next(b for b in table("building") if b["id"].startswith(id8)); g=geom_xy(b["geometry"]); p=max(polys(g.simplify(tol)),key=lambda q:q.area); return shapely.geometry.polygon.orient(p,1.0)
def ring_(p): return [c[:2] for c in p.exterior.coords][:-1]
def bay_mats():
    P=lambda n,c,r,m,k="plain":mat(n,c,r,m,kind=k)
    for i,c in enumerate(((136,101,66),(126,92,60),(146,110,73),(118,88,60))): P(f"shell_{i}",c,.38+.03*i,.72)
    P("shell_joint",(52,42,34),.7,.2); P("shell_letter",(62,80,92),.08,.35,"glass"); P("shell_frame",(66,52,40),.5,.5); P("fly_tower",(112,94,76),.5,.45,"ribs")
    for i,c in enumerate(((94,87,91),(87,91,97),(90,95,91),(70,72,76),(118,116,112),(101,97,95))): P(f"strata_{i}",c,.78,0,"rubble")
    P("strata_wood",(142,102,68),.65,0,"boards"); P("bay_glass",(84,110,122),.06,.3,"glass"); P("bay_steel",(176,180,183),.32,.85); P("mullion",(96,102,106),.4,.6)
    P("senedd_slate",(92,96,104),.62,0,"slabs"); P("senedd_cedar",(168,112,70),.55,0,"boards"); P("senedd_roof",(166,170,172),.42,.5,"ribs"); P("senedd_floor",(82,85,92),.5,0,"slabs")
    P("pier_brick",(118,50,40),.82,0,"brick"); P("pier_terra",(126,56,43),.7,0,"ashlar"); P("pier_carve",(120,52,40),.72,0); P("hywel_brick",(142,78,60),.85,0,"brick"); P("hywel_band",(186,168,140),.8,0,"ashlar"); P("hywel_roof",(96,108,116),.5,.3,"ribs")
    P("plass_floor",(158,148,136),.75,0,"slabs"); P("plass_step",(172,166,156),.8,0,"slabs"); P("plass_deck",(132,110,86),.8,0,"boards"); P("clock_white",(206,202,188),.4,0); P("rust_steel",(108,80,66),.6,.5); P("fin_glass",(128,166,168),.08,.1,"glass"); P("clear_glass",(196,212,212),.03,0)
    for n in("clear_glass","fin_glass"):
        m=mat(n); b=next(x for x in m.node_tree.nodes if x.type=="BSDF_PRINCIPLED"); b.inputs["Transmission Weight"].default_value=.82; b.inputs["IOR"].default_value=1.22
def text_poly(body,size,align="LEFT",space=1.05):
    """lettering as a flat shape with holes, cap height about .7 of size"""
    import bpy
    cu=bpy.data.curves.new("t","FONT"); cu.body=body; cu.size=size; cu.align_x=align; cu.space_character=space; cu.resolution_u=4; o=bpy.data.objects.new("t",cu); me=bpy.data.meshes.new_from_object(o)
    V=np.array([v.co[:2] for v in me.vertices]); T=[Polygon(V[list(p.vertices)]) for p in me.polygons]; g=shapely.union_all([t if t.is_valid else t.buffer(0) for t in T]).buffer(.004); bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me); return g
def curtain(k,f,z0,z1,m="bay_glass",w=1.5,rows=None,bar=.035,out=0.0,fr="mullion",depth=.12):
    """glass wall of single panes with mullions and transoms"""
    n=max(1,int(round(f.L/w))); w=f.L/n; r=rows or max(1,int(round((z1-z0)/2.6))); h=(z1-z0)/r
    for i in range(n):
        for j in range(r): a,b,c,d=i*w+.02,(i+1)*w-.02,z0+j*h+.02,z0+(j+1)*h-.02; k.add([f(a,c,out),f(b,c,out),f(b,d,out),f(a,d,out)],[(0,1,2,3)],m)
    for i in range(n+1): a=min(max(i*w,bar),f.L-bar); rbox(k,f,a-bar,a+bar,z0,z1,out-.02,out+depth,fr)
    for j in range(r+1): z=z0+j*h; rbox(k,f,0,f.L,z-bar,z+bar,out-.02,out+depth*.6,fr)

# ====================================================================== Wales Millennium Centre
class Shell:
    """bronze shell over the real rounded footprint: s = metres along the outline from the west end (southwards positive), z = height"""
    H=27.0; e=.44
    def __init__(s,P):
        s.P=shapely.geometry.polygon.orient(P.buffer(-9).buffer(9),1.0); r=s.P.exterior; a=np.array(shapely.segmentize(r,.5).coords); i=int(np.argmin(a[:,0]+.0002*(a[:,1]+1349)**2)); s.L=r.length; s.s0=r.project(Point(a[i])); s.r=r; s.c=np.array((1021.,-1348.8))
    def pt(s,u,z,o=0.0):
        """points on the shell, o metres outwards"""
        u=np.atleast_1d(np.asarray(u,float)); z=np.broadcast_to(np.asarray(z,float),u.shape); q=lambda u,z:s._raw(u,z); p=q(u,z)
        if np.any(o): t=q(u+.2,z)-q(u-.2,z); zz=np.clip(z,.3,s.H-.4); w=q(u,zz+.25)-q(u,zz-.25); n=np.cross(t,w); l=np.linalg.norm(n,axis=1)[:,None]; n=np.where(l>1e-6,n/np.maximum(l,1e-6),[0,0,1.]); p=p+n*np.reshape(o,(-1,1))
        return p
    def _raw(s,u,z):
        b=shapely.get_coordinates(shapely.line_interpolate_point(s.r,(s.s0+u)%s.L)); g=np.clip(z/s.H,0,1); f=(1-g**(2/s.e))**(s.e/2); xy=s.c+(b-s.c)*f[:,None]; return np.column_stack([xy,z])
def strata(k,P,z0,z1,seed,wood=.1,slot=.16,big=1.5):
    """slate laid like cliff strata: courses of different quarries stepping in and out, with thin window slots and timber bands"""
    r=np.random.default_rng(seed); z=z0; last=None
    while z<z1-.05:
        q=r.random(); h=min(r.uniform(min(.45,big*.5),big),z1-z)
        if z1-z-h<.4: h=z1-z
        if q<slot and last=="s" and z>z0+2.5 and z1-z>1.5: h=min(.85,z1-z); m,o="bay_glass",-.4; last="g"
        elif q<slot+wood and last=="s": m,o="strata_wood",-.1; last="w"
        else: m,o=f"strata_{r.integers(0,6)}",r.uniform(-.1,.26); last="s"
        g=P.buffer(o,join_style=2)
        if m=="bay_glass":
            for p in polys(g):
                for f in edges(ring_(shapely.geometry.polygon.orient(p,1.0))): curtain(k,f,z,z+h,w=1.9,rows=1,bar=.03)
        else: k.prism(g,z,z+h,m,bottom=o>.1)
        z+=h
def plant(k,P,z,seed,n=6):
    r=np.random.default_rng(seed); I=P.buffer(-4); b=I.bounds; t=0
    if I.is_empty: return
    for _ in range(200):
        x,y=r.uniform(b[0],b[2]),r.uniform(b[1],b[3]); lx,ly,h=r.uniform(2,6),r.uniform(1.6,3.5),r.uniform(1,2.4)
        if I.contains(rect(x,y,lx,ly,0)): k.bx(x,y,z,lx,ly,h,"roof_metal"); t+=1
        if t>=n: break
def wmc(col):
    F=foot("0bd381ed"); G=base_z(F); S=Shell(F); k=K("wmc_shell",(0,0),0,G); L=S.L; ns=150; nv=30; r=np.random.default_rng(4); U=np.linspace(-L/2,L/2,ns+1); th=np.linspace(0,1,nv+1); Z=S.H*np.sin(th*pi/2)**S.e; Z[0]=0; Z=np.unique(np.r_[np.arange(0,17.6,1.6),Z[(Z>17.7)&(Z<S.H-.03)]])
    lift=lambda u:7.2*max(0.,1-(abs(u)/30.)**4)**.5 if abs(u)<30 else 0.0             # the lower edge arches up over the entrance
    k.smooth=False
    for i in range(ns):
        u0,u1=U[i],U[i+1]; lo=lift((u0+u1)/2)
        for j in range(len(Z)-1):
            z0,z1=Z[j],Z[j+1]
            if z1<=lo+.3: continue
            z0=max(z0,lo); a=np.array((u0,u1,u1,u0)); z=np.array((z0,z0,z1,z1)); B=S.pt(a,z,-.09); k.add(B,[(0,1,2,3)],"shell_joint"); du,dz=.028,.028; a=np.array((u0+du,u1-du,u1-du,u0+du)); z=np.array((z0+dz,z0+dz,z1-dz,z1-dz)); k.add(S.pt(a,z,np.array((.05,.05,0,0))),[(0,1,2,3)],f"shell_{r.choice(4,p=(.4,.25,.2,.15))}")
    top=S.pt(U[:-1],np.full(ns,Z[-1])); k.add(np.vstack([top,[[*S.c,S.H+.02]]]),[(i,(i+1)%ns,ns) for i in range(ns)],"shell_0")
    # rolled lip along the lower edge, soffit, glazed foyer
    e=[tuple(S.pt([u],[max(lift(u),.05)],.05)[0]) for u in np.linspace(-30,30,61)]; tube(k,e,.22,"shell_1",7)
    inner=[tuple(S.c+(np.array(S.pt([u],[0.1])[0][:2])-S.c)*.90) for u in np.linspace(-29.5,29.5,41)]
    for i in range(40):
        u0,u1=np.linspace(-29.5,29.5,41)[[i,i+1]]; a,b=S.pt([u0,u1],[max(lift(u0),.1),max(lift(u1),.1)],-.1); p,q=inner[i],inner[i+1]; h=8.0; k.add([a,(*p,h),(*q,h),b],[(0,1,2,3)],"strata_wood"); f=Fr(p,q); curtain(k,f,.35,h,w=1.5,rows=3,m="clear_glass")
        if 15<=i<=24: rbox(k,f,.1,f.L-.1,.3,3.0,.1,.22,"door_bronze"); rel(k,f,sbox(.22,.45,f.L-.22,2.8),.2,.24,"window")
    k.prism(Polygon([tuple(S.pt([u],[.05])[0][:2]) for u in np.linspace(-31,31,50)]+inner[::-1]).buffer(1.2),-.8,.33,"senedd_slate")
    k.prism(Polygon(inner).buffer(-.3),.3,.36,"senedd_cedar"); I2=[tuple(S.c+(np.array(q)-S.c)*.84) for q in inner]; [k.add([(*a,.36),(*b,.36),(*b,8.),(*a,8.)],[(0,1,2,3)],"strata_wood") for a,b in zip(I2,I2[1:])]; [k.add([(*a,4.2),(*c_,4.2),(*d_,4.2),(*b,4.2)],[(0,1,2,3),(3,2,1,0)],"clock_white") for a,b,c_,d_ in zip(I2,I2[1:],[tuple(S.c+(np.array(q)-S.c)*.955) for q in inner],[tuple(S.c+(np.array(q)-S.c)*.955) for q in inner][1:])]
    # lettering: windows cut in the shape of the words
    for x0,lines in((-20.6,("CREU GWIR","FEL GWYDR","O FFWRNAIS","AWEN")),(2.4,("IN THESE","STONES","HORIZONS","SING"))):
        for i,t in enumerate(lines):
            g=text_poly(t,3.2); z0=18.6-3.25*i
            for o,m,q in((.12,"shell_frame",g.buffer(.13,join_style=2)),(.17,"shell_letter",g)):
                for p in polys(shapely.segmentize(q,.8)): v,T=earcut(p); k.add(S.pt(x0+v[:,0],z0+v[:,1],o),T,m)
    k.finish(col)
    t=K("wmc_tower",(0,0),0,G); t.bx(1040,-1348.8,20,33,25,17.0,"fly_tower",0,top="roof_metal"); t.bx(1040,-1348.8,36.6,33.6,25.6,.5,"shell_joint"); t.bx(1040,-1348.8,20,42,33,9.4,"fly_tower",0,top="roof_metal"); t.bx(1033,-1343,37.1,6,4,1.8,"roof_metal"); t.bx(1046,-1354,37.1,5,5,1.3,"roof_metal"); t.finish(col)
    w=K("wmc_strata",(0,0),0,G); A=foot("022d8b60"); hi=A.intersection(sbox(980,-1424,1070,-1370)).buffer(-.6,join_style=2); strata(w,A,-1.2,14.2,1); A_=A.buffer(.3,join_style=2); w.prism(A_,14.2,14.5,"strata_3",top="roof_flat"); up=max(polys(hi.buffer(-3,join_style=2)),key=lambda q:q.area); strata(w,up,14.5,22.4,2,wood=.22); w.prism(up.buffer(.5,join_style=2),22.4,22.9,"lead",top="roof_metal"); plant(w,up,22.9,3)
    B=foot("fbba6d56"); strata(w,B,-1.2,11.0,5,wood=.2); C_=B.buffer(-2.5,join_style=2); w.prism(C_,11.0,13.4,"fly_tower",top="roof_metal"); w.prism(B.buffer(.2,join_style=2).difference(C_),10.9,11.2,"strata_3",top="roof_flat")
    E=foot("d9fa840d"); office(w,ring_(E),4,3.5,"strata_wood","strata_1",win=2.6,hw=1.9,base="strata_3"); w.finish(col)
def office(k,ring,nf,fh,m,band,win=1.7,hw=1.7,bay=3.2,base=None,roof="roof_flat",par=.9):
    """modern block: strip courses, set-back windows with mullions, coping and roof plant"""
    H=nf*fh+.6
    for f in edges(ring):
        n=int(round(f.L/bay)) if f.L>2.4 else 0; w=f.L/max(n,1); ops=[(w*(b+.5),.6+j*fh+(.85 if j else .3),min(win,w-.7),hw if j else fh-1.0,None) for j in range(nf) for b in range(n)]
        wall(k,f,-1.5,H,ops,m)
        for o in ops: glaze(k,f,o,.22,2 if o[2]>1 else 1,2,"window","dark_frame",m,.05); rbox(k,f,o[0]-o[2]/2-.1,o[0]+o[2]/2+.1,o[1]-.12,o[1],0,.1,band)
        for j in range(nf): rbox(k,f,0,f.L,.6+j*fh-.12,.6+j*fh+.12,0,.05,band)
        if base: rbox(k,f,0,f.L,-1.5,.5,0,.09,base)
    P=Polygon(ring); k.prism(P.buffer(.12,join_style=2).difference(P.buffer(-.35,join_style=2)),H-.1,H+par,band); k.flat(P.buffer(-.3,join_style=2),H+.02,roof); plant(k,P,H,int(abs(ring[0][0]))%97); return H

# ====================================================================== Senedd
def senedd(col):
    """Richard Rogers, 2006: slate plinth in broad steps, glass box, and a timber-lined roof in long waves carried on slim steel columns"""
    M=np.array((1054.3,-1509.55)); G=float(ground_z(*M)); D=48.62; F=2.9; k=K("senedd",M,D,G); H0=12.4; uf=56.8; W=21.0; Lg=77.4
    for i in range(14): t=i/13; k.prism(sbox(-8.6+i*.62,-(31.5-i*.72),Lg+.2,W+1.6-i*.1),-2.2 if i==0 else F*i/14-.02,F*(i+1)/14,"senedd_slate")
    k.prism(sbox(8,-W,Lg-1,W-.2),F,F+.06,"senedd_floor")
    crest=lambda u,v:1.25*(1-(v/W)**2)+.62*np.cos(2*pi*(v)/14.0)*(1-.35*np.clip(u/Lg,0,1))+.9*np.clip((14-u)/22,0,1)**1.6
    us=np.linspace(-1.5,Lg+.5,80); vs=np.linspace(-W-.6,W+.6,64); A,B=np.meshgrid(us,vs,indexing="ij"); z=F+H0+crest(A,B); nu,nv=A.shape; I=lambda i,j:i*nv+j; T=np.column_stack([A.ravel(),B.ravel(),z.ravel()+.42]); Bt=np.column_stack([A.ravel(),B.ravel(),z.ravel()])
    Q=[(I(i,j),I(i+1,j),I(i+1,j+1),I(i,j+1)) for i in range(nu-1) for j in range(nv-1)]; k.smooth=True; k.add(T,Q,"senedd_roof")
    hole=lambda q:math.hypot(A.ravel()[q[0]]-uf,B.ravel()[q[0]])<8.0
    k.add(Bt,[q[::-1] for q in Q if not hole(q)],"senedd_cedar"); k.smooth=False
    E=[I(0,j) for j in range(nv)][::-1]+[I(i,0) for i in range(1,nu)]+[I(nu-1,j) for j in range(1,nv)]+[I(i,nv-1) for i in range(nu-2,0,-1)]
    for a,b in zip(E,E[1:]+E[:1]): k.add([Bt[a],Bt[b],T[b],T[a]],[(0,1,2,3)],"steel_white")
    zc=lambda u,v:F+H0+float(crest(np.float64(u),np.float64(v)))
    # cedar funnel over the debating chamber, lantern and turning wind cowl on the roof
    lathe(k,uf,0,0,[(4.1,F+1.2),(4.15,F+5.6),(4.7,F+8.2),(6.1,F+10.4),(8.0,F+12.0),(9.3,min(zc(uf+9.3*math.cos(a),9.3*math.sin(a)) for a in np.arange(0,6.28,.3))+.02)],56,"senedd_cedar",merge=True,cap=False); zt=zc(uf,0)+.42
    lathe(k,uf,0,zt-.6,[(4.6,0),(4.6,1.1),(4.2,1.2)],40,"steel_white"); lathe(k,uf,0,zt+.6,[(4.2,0),(3.4,1.5)],24,"bay_glass",smooth=False); lathe(k,uf,0,zt+2.1,[(3.6,0),(3.6,.18),(2.0,.35),(1.9,1.5),(2.15,1.55),(2.15,1.8)],32,"bay_steel")
    n=22; pr=[]
    for i in range(9): t=i/8; a=t*1.25; pr.append([(uf-1.2*t-2.0*math.cos(q)*(1-.25*t)*math.cos(a*.6),2.05*(1-.12*t)*math.sin(q),zt+3.9+4.0*t+.9*t*math.cos(q)) for q in 2*pi*np.arange(n)/n])
    k.smooth=True; k.add([p for R in pr for p in R],[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(8) for j in range(n)],"bay_steel"); k.smooth=False; k.add(pr[-1],[tuple(range(n))[::-1]],"black_metal"); k.bx(uf+1.9,0,zt+3.9,1.6,.1,3.4,"bay_steel",0,.5,1)
    # glass walls, floors and inner core
    g0,g1,gv=9.0,Lg-5,W-4.2; R=[(g0,-gv),(g1,-gv),(g1,gv),(g0,gv)]
    for f in edges(R):
        n=max(1,int(round(f.L/1.75))); w=f.L/n
        for i in range(n):
            m=f((i+.5)*w,0); top=min(zc(*f(i*w,0)[:2]),zc(*f((i+1)*w,0)[:2]))-.03; top2=[zc(*f(a,0)[:2])-.02 for a in(i*w,(i+1)*w)]; zs=[F+.06,F+3.4,F+6.8,F+10.0]
            for a,b in zip(zs,zs[1:]): k.add([f(i*w+.02,a+.02,0),f((i+1)*w-.02,a+.02,0),f((i+1)*w-.02,b-.02,0),f(i*w+.02,b-.02,0)],[(0,1,2,3)],"clear_glass"); rbox(k,f,i*w,(i+1)*w,b-.035,b+.035,-.05,.07,"mullion")
            k.add([f(i*w+.02,zs[-1]+.02,0),f((i+1)*w-.02,zs[-1]+.02,0),f((i+1)*w-.02,top2[1],0),f(i*w+.02,top2[0],0)],[(0,1,2,3)],"clear_glass"); rbox(k,f,i*w-.035,i*w+.035,F,top2[0],-.05,.14,"mullion")
    k.prism(sbox(26,-gv+.6,g1-.4,gv-.6).difference(Point(uf,0).buffer(5.5)),F+4.3,F+4.75,"senedd_cedar",top="senedd_floor"); k.prism(sbox(40,-10,g1-6,10).difference(Point(uf,0).buffer(7)),F,F+4.3,"senedd_slate"); k.bx(33,0,F+.06,1.0,14,1.1,"senedd_cedar"); f=Fr((26,gv-.8),(26,-gv+.8)); curtain(k,f,F+4.75,F+5.85,w=1.5,rows=1)
    for u in(1.6,18,34,50,66):                       # paired steel columns
        for v in((-15.6,-5.2,5.2,15.6) if u<2 else (-19.1,19.1)):
            for d in(-.32,.32): z1=zc(u,v+d); lathe(k,u,v+d,F-.1,[(.13,0),(.13,.12),(.085,.2),(.115,(z1-F)*.5),(.085,z1-F-.25),(.13,z1-F+.1)],10,"steel_white")
            for h in(.4,.72): k.bx(u,v,F+(zc(u,v)-F)*h,.09,.8,.09,"steel_white")
    f=Fr((g0,3.0),(g0,-3.0)); curtain(k,Fr(f(0,0,1.6)[:2],f(6,0,1.6)[:2]),F,F+3.05,m="clear_glass",w=1.2,rows=1); rbox(k,f,-.1,6.1,F+3.0,F+3.25,0,1.8,"steel_white"); k.finish(col)
    s=K("senedd_flanks",(0,0),0,G)
    for i,h in(("2bbb585e",3.6),("3953cd13",3.3)): p=foot(i); strata(s,p,-1.2,h,7,wood=0,slot=0,big=.7); s.prism(p.buffer(.3,join_style=2),h,h+.18,"senedd_slate")
    for i in range(5): a=math.radians(22+i*3); s.bx(1048+math.cos(D*pi/180)*(i-2)*1.4*.2-1.2*i,-1486+1.3*i,.3,.09,2.6,4.6-.35*i,"fin_glass",a+pi/4)
    s.finish(col)
def hywel(col):
    p=foot("93468b51",.8); G=base_z(p); k=K("ty_hywel",(0,0),0,G); H=office(k,ring_(p),5,3.65,"hywel_brick","hywel_band",win=1.5,hw=1.75,bay=3.0,base="hywel_band"); I=p.buffer(-4.5,join_style=2)
    for q in polys(I):
        if q.area>60: k.prism(q,H,H+2.7,"hywel_roof"); k.flat(q.buffer(.7,join_style=2),H+2.75,"hywel_roof"); k.walls(q.buffer(.7,join_style=2),H+2.5,H+2.75,"hywel_roof")
    k.finish(col)

# ====================================================================== Pierhead Building
def battlements(k,ring,z,m,h=1.0,w=.75,t=.34,out=.18):
    string(k,ring,z-.45,.45,out+.12,m)
    for f in edges(ring):
        if f.L<.8: continue
        n=max(1,int(round(f.L/(w*1.8)))); s=f.L/n; rbox(k,f,0,f.L,z,z+h*.5,out-t,out,m)
        for i in range(n): rbox(k,f,i*s+s*.22,i*s+s*.78,z+h*.5,z+h,out-t,out,m); rbox(k,f,i*s+s*.17,i*s+s*.83,z+h,z+h+.1,out-t-.05,out+.05,m)
def clock(k,f,z,r):
    a=f.L/2; disc(k,f,a,z,[(r*1.22,.0),(r*1.22,.2),(r*1.05,.28),(r,.14)],"pier_carve",32); disc(k,f,a,z,[(r,.12),(0.001,.121)],"clock_white",32,False)
    P=lambda q,e,o:(f(a+q*math.sin(e),z+q*math.cos(e),o))
    for i in range(12): e=i*pi/6; x,y=math.sin(e),math.cos(e); w=r*.035*(1.5 if i%3==0 else 1); k.add([f(a+x*q+y*s*w,z+y*q-x*s*w,.13) for q,s in((r*.78,-1),(r*.78,1),(r*.94,1),(r*.94,-1))],[(0,1,2,3),(3,2,1,0)],"black_metal")
    for e,l,w in((math.radians(305),r*.55,.055),(math.radians(60),r*.82,.04)): x,y=math.sin(e),math.cos(e); k.add([f(a-x*.2*r+y*w*r,z-y*.2*r-x*w*r,.15),f(a-x*.2*r-y*w*r,z-y*.2*r+x*w*r,.15),f(a+x*l,z+y*l,.15)],[(0,1,2),(2,1,0)],"black_metal")
def pierhead(col):
    """William Frame, 1897: French Gothic in hard red brick and terracotta, with the clock tower on the water side"""
    R,G,_=ringof("3a0e506b",.35); G=base_z(Polygon(R)); br,tc,cv="pier_brick","pier_terra","pier_carve"; k=K("pierhead",(0,0),0,G); body=Polygon([(999.9,-1478.4),(1020.2,-1477.7),(1021.4,-1513.0),(1001.0,-1513.7)]); body=shapely.geometry.polygon.orient(body,1.0); eav=10.2; rg=ring_(body)
    for f in edges(rg):
        n=int(round(f.L/3.5)); w=f.L/n; ops=[]; lng=f.L>25
        for b in range(n):
            a=w*(b+.5); mid=lng and b==n//2
            ops+=[(a,1.2,1.7,3.1,"round"),(a,6.2,1.9,2.6,None)] if not mid else [(a,.35,2.3,4.0,"round"),(a,6.2,2.2,2.9,None)]
        wall(k,f,-1.4,eav,ops,br); rbox(k,f,0,f.L,-1.4,.9,0,.22,tc); rbox(k,f,0,f.L,.9,1.05,0,.3,tc)
        for o in ops: door=o[1]<.5; glaze(k,f,o,.34,2 if o[1]>5 else 2,3 if o[1]>5 else 4,"door_bronze" if door else "window","dark_frame",tc,.07); surround(k,f,o,.34,.16,tc,key=o[4] is not None,sill=not door)
        for b in range(n+1):
            a=min(max(w*b,.35),f.L-.35); rbox(k,f,a-.3,a+.3,0,eav+.2,0,.34,br); rbox(k,f,a-.36,a+.36,4.9,5.3,0,.42,tc); rbox(k,f,a-.36,a+.36,eav-.3,eav+.4,0,.46,tc); q=f(a,0,.12); k.bx(q[0],q[1],eav+.4,.6,.6,1.7,tc,f.r,.8,.8); lathe(k,q[0],q[1],eav+2.1,[(.42,0),(.3,.2),(.05,1.2)],4,tc,rot=f.r+pi/4,smooth=False)
        for b in range(n): a=w*(b+.5); rel(k,f,sbox(a-w*.32,5.0,a+w*.32,5.95),0,.09,cv); [disc(k,f,a+j*w*.18,5.47,[(.3,.09),(.26,.2),(.1,.16),(.001,.24)],cv,10,False) for j in(-1,0,1)]
    string(k,rg,4.75,.3,.26,tc); string(k,rg,8.95,.26,.2,tc); battlements(k,rg,eav,tc,1.1); k.flat(body.buffer(-.15),eav+.05,"lead"); sloped(k,body.buffer(-.9,join_style=2),eav+.06,1.25,1.0,6.4,"slate","lead")
    E=edges(rg)
    for f in E:                                              # gabled dormers breaking through the parapet
        for t in((.2,.8) if f.L>25 else (.5,)):
            a=f.L*t; w=3.3; z=eav; g=Polygon([(a-w/2,z-.4),(a+w/2,z-.4),(a+w/2,z+2.6),(a+w/2-.5,z+2.6),(a,z+5.3),(a-w/2+.5,z+2.6),(a-w/2,z+2.6)]); o=(a,z+.6,1.5,2.0,"round"); rel(k,f,g.difference(Polygon(opoly(*o))),-.5,.3,br); surround(k,f,o,.26,.42,tc); w_=Fr(f(0,0,-.1)[:2],f(f.L,0,-.1)[:2]); rel(k,w_,Polygon(opoly(*o,g=.1)),-.02,.02,"window")
            for s in(-1,1): tube(k,[f(a+s*(w/2-.35),z+2.7,.0),f(a,z+5.45,.0)],.17,tc,6)
            q=f(a,0,-2.6); k.gable(q[0],q[1],z+2.0,4.6,w-.6,2.7,"slate",f.r+pi/2,br); q=f(a,0,.0); lathe(k,q[0],q[1],z+5.3,[(.2,0),(.3,.2),(.12,.4),(.26,.7),(.03,1.4)],8,tc)
    for x,y in((1004.5,-1484),(1016.5,-1483.5),(1005.3,-1500),(1017.2,-1499.5),(1010.4,-1491.8)):   # clusters of tall hexagonal chimneys
        k.bx(x,y,eav+1,2.6,1.4,5.6,br); k.bx(x,y,eav+6.6,2.9,1.7,.35,tc)
        for j in(-.8,0,.8): lathe(k,x+j,y,eav+6.9,[(.36,0),(.36,.3),(.27,.4),(.27,2.5),(.42,2.75),(.42,3.0),(.3,3.05)],6,tc,smooth=False)
    tx,ty=1011.4,-1513.2; s=6.6; H=22.5; sq=rect(tx,ty,s,s,math.radians(-1.7)); sq=shapely.geometry.polygon.orient(sq,1.0); tr=ring_(sq)          # clock tower
    for i,f in enumerate(edges(tr)):
        south=f.n[1]<-.8; ops=[(s/2,.35,2.5,4.2,"round")] if south else []; ops+=[(s/2,6.4,1.9,2.5,None),(s/2-1.1,11.2,.95,3.0,"round"),(s/2+1.1,11.2,.95,3.0,"round")]; wall(k,f,-1.4,H,ops,br)
        for o in ops: d=o[1]<1; glaze(k,f,o,.45,2,4,"door_bronze" if d else "window","dark_frame",tc,.07); surround(k,f,o,.36,.2,tc,sill=not d)
        for a in(.42,s-.42): rbox(k,f,a-.42,a+.42,-1.4,H,0,.32,br); [rbox(k,f,a-.48,a+.48,z,z+.35,0,.42,tc) for z in(.7,4.9,9.7,15.2)]
        for z in(4.75,9.8,15.3): rbox(k,f,0,s,z,z+.4,0,.24,tc)
        rel(k,f,sbox(s/2-2.1,15.9,s/2+2.1,20.9),0,.1,tc); clock(k,Fr(f(0,0,.1)[:2],f(s,0,.1)[:2]),18.4,1.62)
        for j in range(9): a=.5+j*(s-1)/8; rbox(k,f,a-.14,a+.14,H-1.0,H-.3,0,.5,tc)                              # corbels
    string(k,tr,H-.3,.4,.55,tc); big=ring_(shapely.geometry.polygon.orient(sq.buffer(.45,join_style=2),1.0)); battlements(k,big,H+.1,tc,1.5,.8,.4,.05); k.flat(sq.buffer(.4),H+.12,"lead"); c=sq.centroid; k.bx(c.x,c.y,H+.1,3.6,3.6,1.6,br,math.radians(-1.7)); k.hip(c.x,c.y,H+1.7,4.0,4.0,3.4,"slate",math.radians(-1.7)); lathe(k,c.x,c.y,H+5.0,[(.12,0),(.2,.3),(.05,.5),(.03,2.6)],8,"black_metal")
    for x,y in big: lathe(k,x,y,H-1.6,[(.12,0),(.75,1.2),(.75,3.6),(.9,3.7),(.9,4.0),(.62,4.05),(.04,6.4)],8,tc,smooth=False)
    def turret(x,y,r,h,cone,n=16): lathe(k,x,y,-1.4,[(r,0),(r,h+1.4)],n,br,smooth=n>8); [lathe(k,x,y,z,[(r+.02,0),(r+.2,.12),(r+.2,.34),(r+.02,.4)],n,tc) for z in(.9,4.8,9.0,h-.4)]; lathe(k,x,y,h,[(r+.35,0),(r+.3,.15),(.04,cone)],n,"slate",smooth=n>8); lathe(k,x,y,h+cone-.1,[(.1,0),(.16,.2),(.02,1.2)],8,tc); [k.bx(x+(r+.0)*math.cos(a),y+(r)*math.sin(a),z,.16,.5,1.7,"window",a) for z in(1.9,6.3,10.4) for a in np.arange(0,2*pi,pi/3)]
    turret(1001.8,-1513.7,1.95,14.2,5.4); q=shapely.geometry.polygon.orient(foot("69c7e863",.1),1.0); 
    for f in edges(ring_(q)): o=[(f.L/2,10.4,1.2,2.2,"round")] if f.L>2 else []; wall(k,f,eav-1,14.6,o,br); [glaze(k,f,e,.3,2,3,"window","dark_frame",tc) or surround(k,f,e,.25,.14,tc) for e in o]
    battlements(k,ring_(q),14.6,tc,1.0,.7); k.flat(q,14.62,"lead"); k.finish(col)

# ====================================================================== Roald Dahl Plass and sculptures
def plass_rings():
    """rim and floor of the oval basin"""
    c=Point(958,-1450); I=None;ped=[]
    for r in table("land_use"):
        if r["class"]!="pedestrian": continue
        for p in polys(geom_xy(r["geometry"])):
            if p.contains(c) and p.area<9000: I=p
            elif p.area>9000 and p.distance(c)<60: ped.append(p)
    gap=I.buffer(7).difference(shapely.union_all(ped)).intersection(sbox(900,-1506.5,1010,-1390)); O=shapely.union_all([I.intersection(sbox(900,-1506.5,1010,-1390)),gap]).buffer(-.4).buffer(.4); O=max(polys(O),key=lambda q:q.area); return Polygon(O.exterior).simplify(.25),I.simplify(.2)
def plass(col):
    O,I=plass_rings(); k=K("roald_dahl_plass",(0,0),0,0); fl=7.15; n=7; I=I.intersection(O); rim=lambda x,y:np.maximum(ground_z(x,y)+.45,fl+.25); Ls=[O]+[shapely.union_all([O.buffer(-i*.95),I]).buffer(-.05).buffer(.05) for i in range(1,n)]+[I]
    zf=lambda i:(lambda x,y:fl+(rim(x,y)-fl)*(1-i/n))
    for i in range(n+1):
        A=Ls[i]; B=Ls[i+1] if i<n else None; g=A.difference(B) if B is not None else A; z=zf(i)
        for p in grid_split(g,12.):
            if p.area<.01: continue
            v,t=earcut(p); k.add(np.column_stack([v,z(v[:,0],v[:,1])]),t,"plass_floor" if i==n else "plass_step")
        if i>0:
            for p in polys(A):
                a=np.array(shapely.segmentize(shapely.geometry.polygon.orient(p,1.0).exterior,3.).coords)[:-1]; m=len(a); lo=np.column_stack([a,z(a[:,0],a[:,1])]); hi=np.column_stack([a,zf(i-1)(a[:,0],a[:,1])]); k.add(np.vstack([lo,hi]),[((j+1)%m,j,j+m,(j+1)%m+m) for j in range(m)],"plass_step")
    k.drape(O.buffer(.7).difference(O),.455,"granite"); EL=lambda t:Polygon([(959.6+(16*t+0)*math.cos(a),-1446+36*t*math.sin(a)) for a in np.linspace(0,2*pi,80)[:-1]])
    for i in range(5): k.prism(EL(1-i*.2).difference(EL(1-i*.2-.022)),fl-.05,fl+.02,"granite")           # paving rings in the bowl
    for b,p in buildings_near(960,-1445,45):
        if .8<p.area<2 and Polygon(O).buffer(2).contains(p.centroid):
            x,y=p.centroid.x,p.centroid.y; z=fl-.2; lathe(k,x,y,z,[(.62,0),(.62,.5),(.42,.6),(.34,.7),(.30,6.2),(.44,6.3),(.44,6.45)],14,"bay_steel"); lathe(k,x,y,z+6.45,[(.33,0),(.33,1.9)],12,"lamp_glass"); lathe(k,x,y,z+8.35,[(.46,0),(.46,.12),(.05,.5)],14,"bay_steel"); [k.beam((x+.4*math.cos(a),y+.4*math.sin(a),z+6.4),(x+.4*math.cos(a),y+.4*math.sin(a),z+8.4),.03,"bay_steel",5) for a in np.arange(0,2*pi,pi/3)]
    k.finish(col)
def water_tower(col):
    p=foot("ef16c5ea",.05); G=float(ground_z(948.3,-1386.4)); k=K("water_tower",(0,0),0,G); c=np.array((949.5,-1386.4)); H=21.0; n=30
    sc=lambda t:1-.16*t+.10*math.sin(pi*t); st=lambda t:shapely.affinity.scale(p,sc(t),sc(t),origin=tuple(c))
    import shapely.affinity
    a=np.array(ring_(shapely.geometry.polygon.orient(p,1.0))); m=len(a)
    for i in range(n):
        t0,t1=i/n,(i+1)/n; A=c+(a-c)*sc(t0); B=c+(a-c)*sc(t1); z0,z1=H*t0+.02,H*t1-.02
        for j in range(m): q=(j+1)%m; k.add([(*A[j],z0),(*A[q],z0),(*B[q],z1),(*B[j],z1)],[(0,1,2,3)],"bay_steel")
    k.flat(Polygon(c+(a-c)*sc(1)),H,"bay_steel"); k.prism(shapely.affinity.scale(p,.80,.80,origin=tuple(c)),0,H-.1,"shell_joint")
    for y in(-1389.0,-1383.8): k.beam((949.55,y,0),(949.55,-1386.4+(y+1386.4)*sc(1),H+.6),.09,"bay_steel",8)
    B=p.buffer(1.9); k.prism(B.difference(B.buffer(-.4)),-.6,.85,"granite"); k.flat(B.buffer(-.35),.72,"water_river"); r=np.random.default_rng(2)
    for y in np.arange(-1388.8,-1383.9,.42): k.add([(949.58,y,.7),(949.58,y+.3,.7),(949.56,-1386.4+(y+.3+1386.4)*.84,H-.6),(949.56,-1386.4+(y+1386.4)*.84,H-.6)],[(0,1,2,3)],"spray" if r.random()<.35 else "bay_steel")
    k.finish(col)
def sculptures(col):
    k=K("bay_sculptures",(0,0),0,0); g=lambda x,y:float(ground_z(x,y))+.42
    x,y=960.1,-1542.7; z=g(x,y); lathe(k,x,y,z-.8,[(2.1,0),(2.1,1.15),(1.95,1.3)],36,"granite"); A=np.linspace(0,2*pi,41); tube(k,[(x+1.75*math.cos(t),y+.35*math.sin(t),z+2.6+1.95*math.sin(t)) for t in A],[.34+.1*math.sin(3*t) for t in A],"bronze",10)                 # Celtic Ring
    x,y=1000,-1459; z=g(x,y); k.bx(x,y,z-.5,2.6,2.6,.9,"granite",.3); k.bx(x,y,z+.4,1.7,1.7,1.3,"granite",.3); fig(k,x,y,z+1.7,1.9,.3,"seated","bronze")                                                               # Ivor Novello
    x,y=1060.6,-1541.6; z=g(x,y); lathe(k,x,y,z-.5,[(3.9,0),(3.9,.56),(3.7,.6)],40,"senedd_slate"); d=math.radians(150); u=np.array((math.cos(d),math.sin(d))); v=np.array((-u[1],u[0]))                          # Merchant Seafarers: beached hull / sleeping face
    st=[(-2.6,.05,.55),(-1.9,.62,.95),(-.9,.98,1.25),(.2,1.02,1.4),(1.2,.86,1.3),(2.0,.52,1.0),(2.6,.08,.75)]; n=12; V=[]
    for s,w,h in st: V+=[(*(np.array((x,y))+u*s+v*w*math.cos(t)),z+.1+h*max(0,math.sin(t))**.8) for t in np.linspace(0,pi,n)]
    k.smooth=True; k.add(V,[(i*n+j,(i+1)*n+j,(i+1)*n+j+1,i*n+j+1) for i in range(len(st)-1) for j in range(n-1)],"rust_steel"); k.smooth=False; e=np.array((x,y)); ell(k,(*(e+u*.3+v*.62),z+1.05),(.22,.42,.32),"rust_steel",10,6,d); ell(k,(*(e+u*1.15+v*.5),z+.95),(.2,.3,.12),"rust_steel",10,6,d)
    p=foot("78bf724f",.2); z=g(p.centroid.x,p.centroid.y); strata(k,p,z-.8,z+.9,21,wood=0,slot=0,big=.35); k.finish(col)

def small_blocks():
    """little slabs on the waterfront that the map gives only as outlines (use unknown): kept as low granite seats and walls"""
    return [(b,p) for b,p in buildings_near(1010,-1530,125) if 1.5<p.area<9 and p.centroid.y<-1500 and b["id"][:8] not in("6f082f08","198e2a35")]
def quay(col):
    k=K("bay_quay",(0,0),0,0)
    for b,p in small_blocks(): c=p.centroid; z=float(ground_z(c.x,c.y)); o=obb(p); h=.55 if o[2]<1.6*o[3] else .95; k.prism(p,z-.6,z+.42+h,"granite"); k.prism(p.buffer(.06,join_style=2),z+.42+h,z+.5+h,"strata_wood" if h<.6 else "granite")
    g=[geom_xy(r["geometry"]) for r in table("water")]; g=[q for q in g if "Polygon" in q.geom_type and q.area<20 and q.distance(Point(969.4,-1386.4))<2]
    for q in g: z=float(ground_z(969,-1386))+.42; k.prism(q.buffer(.45).difference(q),z-.8,z+.4,"granite"); k.flat(q,z+.25,"water_river")
    k.finish(col)

PARTS={"quay":quay,"wmc":wmc,"senedd":senedd,"hywel":hywel,"pierhead":pierhead,"plass":plass,"water":water_tower,"sculptures":sculptures}
def build(col):
    CP._mats(); bay_mats(); only=os.environ.get("BAY_ONLY"); [f(col) for n,f in PARTS.items() if not only or n in only.split(",")]
