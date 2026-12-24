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
    for i,c in enumerate(((132,90,54),(120,80,48),(142,98,60),(112,76,48))): P(f"shell_{i}",c,.36+.03*i,.72); P(f"shellb_{i}",[(150,130,104),(136,116,92),(162,140,112),(142,128,110)][i],.30+.03*i,.8)
    P("shell_joint",(52,42,34),.7,.2); P("shell_letter",(78,100,108),.08,.35,None); P("shell_frame",(66,52,40),.5,.5); P("fly_tower",(158,146,126),.6,.1,"boards")
    for i,c in enumerate(((92,76,84),(78,68,76),(98,108,104),(56,56,62),(126,124,122),(104,90,96))): P(f"strata_{i}",c,.78,0,"rubble")
    P("strata_wood",(104,86,70),.65,0,"boards"); P("bay_glass",(84,110,122),.06,.3,"glass"); P("bay_steel",(176,180,183),.32,.85); P("mullion",(96,102,106),.4,.6)
    P("senedd_slate",(92,96,104),.62,0,"slabs"); P("senedd_cedar",(116,86,66),.55,0,"boards"); P("senedd_roof",(166,170,172),.42,.5,"ribs"); P("senedd_floor",(82,85,92),.5,0,"slabs")
    P("pier_brick",(148,52,34),.82,0,"brick"); P("pier_terra",(158,60,40),.7,0,"ashlar"); P("pier_carve",(150,56,38),.72,0); P("hywel_brick",(142,78,60),.85,0,"brick"); P("hywel_band",(186,168,140),.8,0,"ashlar"); P("hywel_roof",(96,108,116),.5,.3,"ribs")
    P("plass_pillar",(198,192,180),.7,0,"ashlar"); P("plass_floor",(158,148,136),.75,0,"slabs"); P("plass_step",(172,166,156),.8,0,"slabs"); P("plass_deck",(132,110,86),.8,0,"boards"); P("clock_white",(206,202,188),.4,0); P("rust_steel",(108,80,66),.6,.5); P("fin_glass",(128,166,168),.08,.1,"glass"); P("clear_glass",(196,212,212),.03,0)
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
    """One long bronze shell, from photographs: it starts at a leaning front that overhangs the foyer by ten metres, climbs over the auditorium
    and stage, and ends on pale boarded walls behind the slate wings. Its plan is the mapped outline; the heights (front edge 21 m, crest 37 m) are estimates."""
    F=foot("0bd381ed"); G=base_z(F); k=K("wmc_shell",(0,0),0,G); r=np.random.default_rng(4); c=-1350.2; X1=1063.4
    top=lambda a:np.array((972.7+5.4*(2*a-1)**2,c+25.*(1-2*a),21.4-1.3*(2*a-1)**2)); bot=lambda a:np.array((983.0+4.2*(2*a-1)**2,c+23.*(1-2*a),6.0-.6*(2*a-1)**2))
    face=lambda a,t:bot(a)*(1-t)+top(a)*t; fn=lambda a:(lambda n:n/np.linalg.norm(n))(np.cross(top(min(a+.01,1))-top(max(a-.01,0)),top(a)-bot(a)))
    na,nt=34,13
    for i in range(na):                                                      # front: bronze sheets
        for j in range(nt):
            a0,a1,t0,t1=i/na,(i+1)/na,j/nt,(j+1)/nt; n=fn((a0+a1)/2); k.add([face(a,t)-n*.08 for a,t in((a0,t0),(a1,t0),(a1,t1),(a0,t1))],[(0,1,2,3)],"shell_joint"); e,g=.0006,.0016; k.add([face(a,t)+n*o for a,t,o in((a0+e,t0+g,.04),(a1-e,t0+g,.04),(a1-e,t1-g,0),(a0+e,t1-g,0))],[(0,1,2,3)],f"shell_{r.choice(4,p=(.4,.25,.2,.15))}")
    for i,(t,x0,x1) in enumerate((("CREU GWIR IN THESE STONES",.05,.955),("FEL GWYDR HORIZONS",.05,.945),("O FFWRNAIS AWEN SING",.06,.935))):      # the words are windows
        g=text_poly(t,1.0,space=1.0); b=g.bounds; h=.225; z0=.70-.285*i; g=shapely.transform(g,lambda p:np.column_stack([x0+(p[:,0]-b[0])/(b[2]-b[0])*(x1-x0),z0+(p[:,1]-0)/.70*h]))
        for o,m,q in((.10,"shell_frame",g.buffer(.0028,join_style=2)),(.15,"shell_letter",g)):
            for p in polys(shapely.segmentize(q,.015)): v,T=earcut(p); k.add([face(a,t_)+fn(a)*o for a,t_ in v],T,m)
    ns,nj=54,64; J=np.linspace(0,1,nj+1); Sx=np.linspace(0,1,ns+1)
    def front(j): return face(0,j/.17) if j<.17 else (face(1,(1-j)/.17) if j>.83 else top((j-.17)/.66))
    P0=np.array([front(j) for j in J]); sm=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
    def body(s):
        zc=21.4+15.8*math.sin(pi/2*min(s/.66,1.)) if s<.66 else 37.2-5.5*((s-.66)/.34)**2; zr=5.4+13.6*float(sm(s/.55)); w=26.6-1.6*float(sm((s-.7)/.3)); th=pi*J; C=np.cos(th); E=np.column_stack([np.zeros(nj+1),c+1.6+w*np.sign(C)*np.abs(C)**.62,zr+(zc-zr)*np.abs(np.sin(th))**.72]); b=float(sm(s/.42)); q=(1-b)*(P0+np.array((0,0,zc-21.4)))+b*E; q[:,0]=P0[:,0]*(1-s)+X1*s; return q
    B=np.array([body(s) for s in Sx]); ctr=np.array((1020.,c,14.))
    for i in range(ns):
        for j in range(nj):
            q=np.array([B[i,j],B[i,j+1],B[i+1,j+1],B[i+1,j]]); n=np.cross(q[1]-q[0],q[3]-q[0]); l=np.linalg.norm(n)
            if l<1e-4: continue
            n/=l; m=q.mean(0)
            if n@(m-ctr)<0: q=q[::-1]; n=-n
            k.add(q-n*.08,[(0,1,2,3)],"shell_joint"); k.add(m+(q-m)*.972+n*np.array((0,0,.03,.03))[:,None],[(0,1,2,3)],f"shellb_{r.choice(4,p=(.35,.25,.2,.2))}")
    for i in range(ns):                                                      # pale boarded walls under the rim, and the back
        for j in(0,-1): p,q=B[i,j],B[i+1,j]; s=1 if j==0 else -1; k.add([(p[0],p[1]-s*.6,4.),(q[0],q[1]-s*.6,4.),(q[0],q[1]-s*.6,q[2]+.4),(p[0],p[1]-s*.6,p[2]+.4)],[(3,2,1,0) if j==0 else (0,1,2,3)],"fly_tower") if Sx[i]>.12 else None
    b_=[(X1-.1,y,z) for _,y,z in B[-1]]; k.add(b_+[(X1-.1,b_[-1][1],-1),(X1-.1,b_[0][1],-1)],[tuple(range(nj+3)),tuple(range(nj+3))[::-1]],"fly_tower"); [tube(k,[tuple(p) for p in L_],.17,"shell_1",6) for L_ in([face(a,1) for a in np.linspace(0,1,30)],[face(a,0) for a in np.linspace(0,1,30)],[face(0,t) for t in(0,1)],[face(1,t) for t in(0,1)])]
    A_=np.linspace(0,1,41); inner=[tuple((bot(a)+np.array((3.2,0,0)))[:2]) for a in A_]; h=6.2
    for i in range(40):                                                      # soffit and glazed foyer
        a,b=bot(A_[i]),bot(A_[i+1]); p,q=inner[i],inner[i+1]; k.add([tuple(a),(*p,h),(*q,h),tuple(b)],[(0,1,2,3),(3,2,1,0)],"strata_wood"); f=Fr(p,q); curtain(k,f,.35,h,w=1.5,rows=3,m="clear_glass")
        if 15<=i<=24: rbox(k,f,.1,f.L-.1,.3,3.0,.1,.22,"door_bronze"); rel(k,f,sbox(.22,.45,f.L-.22,2.8),.2,.24,"window")
    back=lambda d,z0,z1,m:[k.add([(a[0]+d,a[1],z0),(b[0]+d,b[1],z0),(b[0]+d,b[1],z1),(a[0]+d,a[1],z1)],[(0,1,2,3)],m) for a,b in zip(inner,inner[1:])]
    k.prism(Polygon([(x-4.5,y) for x,y in inner]+[(1002,inner[-1][1]),(1002,inner[0][1])]).buffer(.2),-.8,.33,"senedd_slate"); k.prism(Polygon([(x+.1,y) for x,y in inner]+[(1002,inner[-1][1]),(1002,inner[0][1])]).buffer(-.05),.3,.36,"senedd_cedar"); back(9.,.36,h,"strata_wood")
    for x0,y0 in((1002,inner[-1][1]),(1002,inner[0][1])): p=inner[-1] if y0==inner[-1][1] else inner[0]; f=Fr(p,(x0,y0)) if y0<c else Fr((x0,y0),p); curtain(k,f,.35,h,w=1.5,rows=3,m="bay_glass")
    k.finish(col)
    w=K("wmc_strata",(0,0),0,G); A=foot("022d8b60"); hi=A.intersection(sbox(980,-1424,1070,-1370)).buffer(-.6,join_style=2); strata(w,A,-1.2,14.2,1,wood=.03); A_=A.buffer(.3,join_style=2); w.prism(A_,14.2,14.5,"strata_3",top="roof_flat"); up=max(polys(hi.buffer(-3,join_style=2)),key=lambda q:q.area); strata(w,up,14.5,21.0,2,wood=.05); w.prism(up.buffer(.5,join_style=2),21.0,21.5,"lead",top="roof_metal"); plant(w,up,21.5,3)
    B=foot("fbba6d56"); strata(w,B,-1.2,11.0,5,wood=.05); C_=B.buffer(-2.5,join_style=2); w.prism(C_,11.0,13.4,"fly_tower",top="roof_metal"); w.prism(B.buffer(.2,join_style=2).difference(C_),10.9,11.2,"strata_3",top="roof_flat")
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
    crest=lambda u,v:2.0*np.minimum(np.abs(v/W),1.05)**2.8+.28*np.cos(2*pi*v/14.0)*(1-np.minimum(np.abs(v/W),1)**4)+2.7*np.clip((9-u)/11,0,1)**1.7-.4      # tips and front edge turned up, soffit hanging in between; from photographs
    thick=lambda u,v:.34+1.0*(1-np.minimum(np.abs(v/W),1)**4)*np.clip((u+1.5)/12,0,1)*np.clip((Lg+.5-u)/10,0,1)
    us=np.linspace(-1.5,Lg+.5,80); vs=np.linspace(-W-.6,W+.6,64); A,B=np.meshgrid(us,vs,indexing="ij"); z=F+H0+crest(A,B); nu,nv=A.shape; I=lambda i,j:i*nv+j; T=np.column_stack([A.ravel(),B.ravel(),z.ravel()+thick(A,B).ravel()]); Bt=np.column_stack([A.ravel(),B.ravel(),z.ravel()])
    Q=[(I(i,j),I(i+1,j),I(i+1,j+1),I(i,j+1)) for i in range(nu-1) for j in range(nv-1)]; k.smooth=True; k.add(T,Q,"senedd_roof")
    hole=lambda q:math.hypot(A.ravel()[q[0]]-uf,B.ravel()[q[0]])<8.0
    k.add(Bt,[q[::-1] for q in Q if not hole(q)],"senedd_cedar"); k.smooth=False
    E=[I(0,j) for j in range(nv)][::-1]+[I(i,0) for i in range(1,nu)]+[I(nu-1,j) for j in range(1,nv)]+[I(i,nv-1) for i in range(nu-2,0,-1)]
    for a,b in zip(E,E[1:]+E[:1]): k.add([Bt[a],Bt[b],T[b],T[a]],[(0,1,2,3)],"steel_white")
    zc=lambda u,v:F+H0+float(crest(np.float64(u),np.float64(v)))
    # cedar funnel over the debating chamber, lantern and turning wind cowl on the roof
    lathe(k,uf,0,0,[(4.1,F+1.2),(4.15,F+5.6),(4.7,F+8.2),(6.1,F+10.4),(8.0,F+12.0),(9.3,min(zc(uf+9.3*math.cos(a),9.3*math.sin(a)) for a in np.arange(0,6.28,.3))+.02)],56,"senedd_cedar",merge=True,cap=False); zt=zc(uf,0)+1.35
    lathe(k,uf,0,zt-.6,[(4.6,0),(4.6,1.1),(4.2,1.2)],40,"steel_white"); lathe(k,uf,0,zt+.6,[(4.2,0),(3.4,1.5)],24,"bay_glass",smooth=False); lathe(k,uf,0,zt+2.1,[(3.6,0),(3.6,.18),(2.0,.35),(1.9,1.5),(2.15,1.55),(2.15,1.8)],32,"bay_steel")
    n=22; pr=[]
    for i in range(9): t=i/8; a=t*1.25; pr.append([(uf-1.5*t-1.9*math.cos(q)*(1-.80*t),1.95*(1-.80*t)*math.sin(q),zt+3.9+5.2*t+.5*t*math.cos(q)) for q in 2*pi*np.arange(n)/n])
    k.smooth=True; k.add([p for R in pr for p in R],[(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n) for i in range(8) for j in range(n)],"bay_steel"); k.smooth=False; k.add(pr[-1],[tuple(range(n))[::-1]],"black_metal"); k.bx(uf+1.0,0,zt+3.9,1.6,.1,3.0,"bay_steel",0,.3,1)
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
            z1=zc(u,v); h=z1-F; o=(-.5 if u<2 else 0); tube(k,[(u,v,F-.1),(u+o*.3,v,F+h*.2),(u+o*.6,v,F+h*.5),(u+o*.9,v,F+h*.8),(u+o,v,z1+.1)],[.12,.21,.27,.21,.11],"steel_white",14); lathe(k,u,v,F-.05,[(.34,0),(.34,.06)],14,"steel_white"); s=1 if v>0 else -1; k.beam((u+o*.9,v,z1-1.2),(u+3.2,v-s*1.4,F+.1),.025,"bay_steel",5); k.beam((u+o*.9,v,z1-1.2),(u+3.4,v+s*.1,z1-.1),.025,"bay_steel",5)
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
        for t in(() if f.L>25 else (.5,)):
            a=f.L*t; w=3.3; z=eav; g=Polygon([(a-w/2,z-.4),(a+w/2,z-.4),(a+w/2,z+2.6),(a+w/2-.5,z+2.6),(a,z+5.3),(a-w/2+.5,z+2.6),(a-w/2,z+2.6)]); o=(a,z+.6,1.5,2.0,"round"); rel(k,f,g.difference(Polygon(opoly(*o))),-.5,.3,br); surround(k,f,o,.26,.42,tc); w_=Fr(f(0,0,-.1)[:2],f(f.L,0,-.1)[:2]); rel(k,w_,Polygon(opoly(*o,g=.1)),-.02,.02,"window")
            for s in(-1,1): tube(k,[f(a+s*(w/2-.35),z+2.7,.0),f(a,z+5.45,.0)],.17,tc,6)
            q=f(a,0,-2.6); k.gable(q[0],q[1],z+2.0,4.6,w-.6,2.7,"slate",f.r+pi/2,br); q=f(a,0,.0); lathe(k,q[0],q[1],z+5.3,[(.2,0),(.3,.2),(.12,.4),(.26,.7),(.03,1.4)],8,tc)
    for x,y in((1004.5,-1484),(1016.5,-1483.5),(1005.3,-1500),(1017.2,-1499.5),(1010.4,-1496)):   # clusters of tall hexagonal chimneys
        k.bx(x,y,eav+1,2.6,1.4,5.6,br); k.bx(x,y,eav+6.6,2.9,1.7,.35,tc)
        for j in(-.8,0,.8): lathe(k,x+j,y,eav+6.9,[(.36,0),(.36,.3),(.27,.4),(.27,2.5),(.42,2.75),(.42,3.0),(.3,3.05)],6,tc,smooth=False)
    tx,ty=1011.4,-1513.2; s=6.6; H=22.5; sq=rect(tx,ty,s,s,math.radians(-1.7)); sq=shapely.geometry.polygon.orient(sq,1.0); tr=ring_(sq)          # clock tower
    for i,f in enumerate(edges(tr)):
        south=f.n[1]<-.8; ops=[(s/2,.35,2.5,4.2,"round")] if south else []; ops+=[(s/2,6.4,1.9,2.5,None),(s/2-1.1,11.2,.95,3.0,"round"),(s/2+1.1,11.2,.95,3.0,"round")]; wall(k,f,-1.4,H,ops,br)
        for o in ops: d=o[1]<1; glaze(k,f,o,.45,2,4,"door_bronze" if d else "window","dark_frame",tc,.07); surround(k,f,o,.36,.2,tc,sill=not d)
        for a in(.42,s-.42): rbox(k,f,a-.42,a+.42,-1.4,H,0,.32,br); [rbox(k,f,a-.48,a+.48,z,z+.35,0,.42,tc) for z in(.7,4.9,9.7,15.2)]
        for z in(4.75,9.8,15.3): rbox(k,f,0,s,z,z+.4,0,.24,tc)
        rel(k,f,sbox(s/2-2.1,15.9,s/2+2.1,20.9),0,.1,tc); clock(k,Fr(f(0,0,.1)[:2],f(s,0,.1)[:2]),18.4,1.3)
        for j in range(9): a=.5+j*(s-1)/8; rbox(k,f,a-.14,a+.14,H-1.0,H-.3,0,.5,tc)                              # corbels
    string(k,tr,H-.3,.4,.55,tc); big=ring_(shapely.geometry.polygon.orient(sq.buffer(.45,join_style=2),1.0)); battlements(k,big,H+.1,tc,1.5,.8,.4,.05); k.flat(sq.buffer(.4),H+.12,"lead"); c=sq.centroid; lathe(k,c.x,c.y,H+.1,[(2.3,0),(2.3,1.3),(2.55,1.35),(2.05,2.2),(1.25,4.3),(.55,6.4),(.10,8.0)],8,"slate",rot=pi/8,smooth=False); lathe(k,c.x,c.y,H+8.0,[(.10,0),(.24,.25),(.10,.5),(.07,.8),(.16,1.0),(.03,1.3),(.02,2.6)],8,"black_metal"); k.beam((c.x-.35,c.y,H+9.6),(c.x+.35,c.y,H+9.6),.03,"black_metal",4)
    for x,y in big: lathe(k,x,y,H-1.6,[(.12,0),(.66,1.2),(.66,3.5),(.76,3.6),(.76,3.8),(.3,3.95)],8,tc,smooth=False)
    def turret(x,y,r,h,cone,n=16): lathe(k,x,y,-1.4,[(r,0),(r,h+1.4)],n,br,smooth=n>8); [lathe(k,x,y,z,[(r+.02,0),(r+.2,.12),(r+.2,.34),(r+.02,.4)],n,tc) for z in(.9,4.8,9.0,h-.4)]; lathe(k,x,y,h,[(r+.35,0),(r+.3,.15),(.04,cone)],n,"slate",smooth=n>8); lathe(k,x,y,h+cone-.1,[(.1,0),(.16,.2),(.02,1.2)],8,tc); [k.bx(x+(r+.0)*math.cos(a),y+(r)*math.sin(a),z,.16,.5,1.7,"window",a) for z in(1.9,6.3,10.4) for a in np.arange(0,2*pi,pi/3)]
    turret(1001.8,-1513.7,1.95,14.2,5.4); q=shapely.geometry.polygon.orient(foot("69c7e863",.1),1.0); 
    for f in edges(ring_(q)): o=[(f.L/2,10.4,1.2,2.2,"round")] if f.L>2 else []; wall(k,f,eav-1,14.6,o,br); [glaze(k,f,e,.3,2,3,"window","dark_frame",tc) or surround(k,f,e,.25,.14,tc) for e in o]
    battlements(k,ring_(q),14.6,tc,1.0,.7); k.flat(q,14.62,"lead"); c=q.centroid; k.bx(c.x,c.y,14.6,4.0,3.4,.8,br); k.hip(c.x,c.y,15.4,4.5,3.8,5.6,"slate",0); lathe(k,c.x,c.y,20.9,[(.1,0),(.22,.25),(.05,.5),(.02,1.8)],8,"black_metal")
    turret(1015.6,-1516.6,1.35,11.6,4.6,12); lathe(k,1006.6,-1516.4,-1.4,[(1.0,0),(1.0,13.0)],8,br,smooth=False); lathe(k,1006.6,-1516.4,11.6,[(1.25,0),(1.2,.15),(.04,4.2)],8,"slate",smooth=False)
    x,y=1002.0,-1507.0; k.bx(x,y,eav-1,3.0,3.0,3.2,br); k.hip(x,y,eav+2.2,3.5,3.5,3.6,"slate",0); k.finish(col)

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
            x,y=p.centroid.x,p.centroid.y; z=fl-.2; lathe(k,x,y,z,[(.66,0),(.66,.35),(.55,.42),(.52,7.4)],18,"plass_pillar"); lathe(k,x,y,z+7.4,[(.56,0),(.56,.55)],18,"bay_steel"); lathe(k,x,y,z+7.95,[(.40,0),(.40,1.5)],14,"lamp_glass"); lathe(k,x,y,z+9.45,[(.56,0),(.56,.12),(.3,.2)],18,"bay_steel"); [k.beam((x+.5*math.cos(a),y+.5*math.sin(a),z+7.9),(x+.5*math.cos(a),y+.5*math.sin(a),z+9.5),.035,"bay_steel",5) for a in np.arange(0,2*pi,pi/3)]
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
    import fit                                                                                       # heights from the laser survey: (modelled, measured)
    fit.refit(col,[dict(only=("wmc_shell",),pts=[(0,0),(18,17),(24,25),(37,39.2)],g=9.1),dict(only=("wmc_strata",),id="fbba6d",pts=[(0,0),(13.2,20.6),(20,24)],g=9.1),dict(only=("wmc_strata",),pts=[(0,0),(14,14.6),(21,19.6),(23,21.6)],g=9.1),
        dict(only=("ty_hywel",),poly=Point(1155.5,-1387).buffer(20),pts=[(0,0),(18.3,28.6),(21.6,31.0)],g=9),dict(only=("ty_hywel",),pts=[(0,0),(18.3,23.4),(21.6,25.6)],g=9),dict(only=("water_tower",),pts=[(0,0),(21.6,24.0)],g=8.3),dict(only=("pierhead",),pts=[(0,0),(8,8),(15.8,13.9),(23,23.4),(32.9,34.2)],g=9),dict(only=("senedd",),pts=[(0,0),(4,4),(16.4,13.8),(17.6,15.8),(26.3,23.2)],g=9.9)])
