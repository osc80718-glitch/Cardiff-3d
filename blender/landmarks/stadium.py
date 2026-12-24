"""Principality Stadium (Millennium Stadium) and the adjoining Cardiff Arms Park rugby ground.
Plan, axis, pitch corners, roof outline and mast/outrigger positions come from the Overture/OSM footprints. Published figures used:
masts 83.7 m above the pitch, two 222 m primary and two 181 m transverse trusses crossing at the quarter points, 49 m inner and 26 m outer
mast struts at mid height, twin cross-braced mast legs parallel to mid height then closing to an inverted V, two 55 m roof panels with five
trusses each, fixed roof about 50 m wide on purlin trusses at 14.6 m centres. Everything else is estimated by eye."""
from common import *
import shapely.ops

IDS=dict(W='9005a303-7f6e-4721-8ac0-155176f9d305',E='1762fc73-0cb3-46be-8650-9472a8c5f8a6',S='35db9513-b4fc-47b9-ab93-3a2c1fa2c4fd',N='4e793c37-74e6-4de2-ba43-964d0a249b2f',
 xW='ed036fe6-9f6d-487f-85da-dad9524b14aa',xE='06e14331-61aa-4826-b6a6-8e421cfcfa54',
 mNW='deea71b7-fa46-49b0-a82d-33056a0ddc2b',mSW='19a1aea1-1ff8-4fcf-8f1e-6cf8ef4f6c70',mNE='7d04337a-6085-4317-9966-adfff7a2ca22',mSE='24f8f471-0bf4-4d38-b0d9-eafcf64365e4')
GATES={'1':['84a0f493-0bb0-4d9e-a5e1-3342d917c8d2'],'2':['7c1bce02-1015-49aa-a665-67aa3fa40079','519dafbc-30b2-43ac-b1a2-4631d36b4d41'],
 '3':['020f53e9-d694-41f5-b539-e8b581c2dbbd','d4a58292-36b9-42e8-9028-3fd4e682d378'],'4':['73603d65-2ba5-45e3-9522-3aa0dff71403'],'5':['aa1cd57f-db76-4e5e-aa16-5f09f4cda3ad'],
 '6':['39ae6cb7-12d1-4fa6-b853-1027774f4b4a','e0449df6-d6a5-4cad-a589-3f363dde7d09','b46bfd55-7160-4e29-b8de-700ea583148c'],'7':['bb7d38f0-4f1d-4eb5-aa37-f2c69f58c9cc']}
AP=dict(N='003191d2-c62a-42b3-8c6f-46a611763cf5',S='f0cb26fb-5dfd-4609-83b3-8db096bc3fe5',E='203c3aca-d890-4c16-b929-c1a272343812',W='9fce187e-57da-4601-bd6e-1bd443024f4f')
PYLONS=['6da10ce2-798a-4af4-a8fc-b1129bbe9476','f8f449a7-123f-45e8-911a-ed2b267d2d81','08c8f90c-4eff-4657-8b73-bf08850eb878','0dfc2a29-0d93-4568-a49d-f33dfe6e1bb7',
 '3da6c5e9-6ded-4936-bca6-75aa29076c93','8b643172-175d-44c8-961f-fab3b8da6c41','90f9119e-dc95-4efe-9f46-5430a6d23b65','92cb9066-2e83-4c0d-bf02-101c5b07874a']
DECK_ID='e135c9fc'

# ---- local frame: v = long axis of the pitch (points NNW), u = towards Westgate Street (ENE)
C0=np.array([-319.9,139.4]); EV=np.array([-0.4350,0.9004]); EV=EV/np.linalg.norm(EV); EU=np.array([EV[1],-EV[0]])
HA,HB,RC=39.3,60.3,3.0           # half size of the seat line round the pitch, and its corner radius
def W(u,v): u=np.asarray(u,float)[...,None]; v=np.asarray(v,float)[...,None]; return C0+u*EU+v*EV
def P3(u,v,z): p=W(u,v); return (float(p[0]),float(p[1]),float(z))
def LOC(p): p=np.asarray(p,float)-C0; return float(p@EU),float(p@EV)
PZ=6.62                          # pitch level in the laser survey (6.5) plus a little to clear the terrain
MAST_TOP=PZ+83.7

# ---- materials
def mats():
    import bpy
    mat('stad_red',(178,58,54),.5,0,kind='plain'); mat('stad_blue',(40,104,168),.4,.1,kind='plain'); mat('stad_black',(44,48,54),.45,.3,kind='plain'); mat('stad_panel',(160,172,190),.5,.15,kind='plain'); mat('stad_roof',(120,124,127),.5,.25,kind='ribs'); mat('stad_roof_under',(196,199,200),.7,0,kind='plain'); mat('stad_steel',(226,229,230),.42,.1,kind='plain')
    mat('stad_clad',(170,176,181),.45,.3,kind='plain'); mat('stad_clad_dark',(92,99,107),.5,.2,kind='plain'); mat('stad_galv',(150,154,156),.5,.5,kind='plain')
    mat('stad_mesh',(104,108,112),.6,.4,kind='plain'); mat('stad_cable',(196,199,200),.4,.4,kind='plain'); mat('stad_void',(30,31,34),.9,0,kind='plain')
    mat('pitch_lt',(94,150,66),.95,0,kind='ground'); mat('pitch_dk',(66,120,48),.95,0,kind='ground'); mat('pitch_3g',(58,104,56),.95,0,kind='ground'); mat('pitch_3g_lt',(66,113,62),.95,0,kind='ground')
    mat('ad_navy',(34,44,78),.6,0,kind='plain'); mat('ad_white',(206,206,202),.6,0,kind='plain'); mat('ad_red',(150,36,42),.6,0,kind='plain'); mat('led',(250,248,236),.4,0,kind='plain')
    mat('deck_wood',(128,106,84),.85,0,kind='boards'); mat('post_pad',(156,38,44),.7,0,kind='plain')
    for n,c in (('seat_red',(158,36,42)),('seat_red2',(148,44,48)),('seat_green',(38,94,62)),('seat_blue',(48,84,138)),('seat_white',(196,196,190))): seat_mat(n,c)
def seat_mat(name,rgb):
    """seat plastic with a dark gap every 0.48 m along the row, so ribbons read as individual tip-up seats"""
    import bpy
    if bpy.data.materials.get(name): return
    m=mat(name,rgb,.55,0,kind='plain'); nt=m.node_tree; N=nt.nodes; L=nt.links; b=next(n for n in N if n.type=="BSDF_PRINCIPLED")
    src=b.inputs["Base Color"].links[0].from_socket; g=N.new("ShaderNodeGroup"); g.node_tree=__import__("materials").surf_uv()
    t=N.new("ShaderNodeTexBrick"); t.offset=0; L.new(g.outputs[0],t.inputs["Vector"])
    for k,v in(("Color1",(1,1,1,1)),("Color2",(.78,.78,.78,1)),("Mortar",(.06,.06,.06,1)),("Scale",1),("Mortar Size",.035),("Mortar Smooth",.1),("Brick Width",.48),("Row Height",40)): t.inputs[k].default_value=v
    x=N.new("ShaderNodeVectorMath"); x.operation="MULTIPLY"; L.new(src,x.inputs[0]); L.new(t.outputs["Color"],x.inputs[1]); L.new(x.outputs[0],b.inputs["Base Color"])

# ---- small geometry helpers
def tube(mb,p,q,r0,m,r1=None,n=8,caps=False):
    """round member, optionally tapered; open ended unless caps"""
    r1=r0 if r1 is None else r1; p=np.array(p,float); q=np.array(q,float); d=q-p; L=np.linalg.norm(d)
    if L<1e-4: return
    d/=L; u=np.cross(d,[0,0,1] if abs(d[2])<.95 else [1,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u)
    c=[math.cos(2*math.pi*i/n)*u+math.sin(2*math.pi*i/n)*w for i in range(n)]
    F=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    if caps: F+=[tuple(range(n))[::-1],tuple(range(n,2*n))]
    mb.add([p+r0*k for k in c]+[q+r1*k for k in c],F,m)
def lerp(a,b,t): return np.asarray(a,float)*(1-t)+np.asarray(b,float)*t
def obox(mb,c,ax,ay,lx,ly,z0,z1,m,top=None):
    """box with plan axes ax, ay (unit 2D vectors), centred on c"""
    c=np.asarray(c,float); a=[c+sx*lx/2*ax+sy*ly/2*ay for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
    if np.cross(np.append(ax,0),np.append(ay,0))[2]<0: a=a[::-1]
    V=[(*p,z0) for p in a]+[(*p,z1) for p in a]
    mb.add(V,[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]+[(3,2,1,0)],m); mb.add(V[4:],[(0,1,2,3)],top or m)
def box_truss(mb,f,n,rc,rb,m,lace=True):
    """space truss. f(i) -> 4 nodes (bottom-left, bottom-right, top-right, top-left) at panel point i=0..n"""
    S=[[np.asarray(p,float) for p in f(i)] for i in range(n+1)]
    for i in range(n+1):
        a=S[i]
        for k in ((0,3),(1,2),(0,1),(3,2)): tube(mb,a[k[0]],a[k[1]],rb,m,n=6)
        if i==n: break
        b=S[i+1]
        for k in range(4): tube(mb,a[k],b[k],rc,m,n=8)
        if i%2: tube(mb,a[0],b[3],rb*1.15,m,n=6); tube(mb,a[1],b[2],rb*1.15,m,n=6)
        else: tube(mb,a[3],b[0],rb*1.15,m,n=6); tube(mb,a[2],b[1],rb*1.15,m,n=6)
        if lace:
            tube(mb,a[2 if i%2 else 3],b[3 if i%2 else 2],rb*.8,m,n=5)
def tilted(mb,poly,zf,thick,m,under,edge):
    """planar sloping roof slab over a polygon; zf(x,y) -> top z"""
    for p in polys(poly):
        v,t=earcut(p); Z=[zf(x,y) for x,y in v]; mb.add([(x,y,z) for (x,y),z in zip(v,Z)],t,m); mb.add([(x,y,z-thick) for (x,y),z in zip(v,Z)],t[:,::-1],under)
        a=np.asarray(shapely.geometry.polygon.orient(p,1.0).exterior.coords)[:-1]
        for i in range(len(a)):
            q,r=a[i],a[(i+1)%len(a)]; zq,zr=zf(*q),zf(*r); mb.quad((*q,zq-thick),(*r,zr-thick),(*r,zr+.12),(*q,zq+.12),edge)
def text_mesh(body,size,extrude=.12):
    """FONT text as (verts, faces) in its own plane, centred on x"""
    import bpy
    cu=bpy.data.curves.new("t","FONT"); cu.body=body; cu.size=size; cu.extrude=extrude; cu.align_x="CENTER"; cu.space_character=1.08; cu.resolution_u=3
    o=bpy.data.objects.new("t",cu); me=bpy.data.meshes.new_from_object(o); V=[tuple(v.co) for v in me.vertices]; F=[tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me); return V,F

# ---- outline of the stadium
class Outline:
    def __init__(s):
        g=shapely.union_all([building(IDS[k])[1].buffer(.5,join_style="mitre") for k in("W","E","S","N","xW","xE")])
        g=Polygon(max(polys(g),key=lambda p:p.area).exterior); g=g.buffer(16).buffer(-34).buffer(18); s.poly=shapely.geometry.polygon.orient(max(polys(g),key=lambda p:p.area),1.0)
        s.ring=s.poly.exterior; s.L=s.ring.length
        a=np.asarray(s.ring.coords); s.s0=s.ring.project(shapely.Point(*W(100,0)))       # arc length starts at the middle of the east side
    def at(s,d):
        """point and smoothed outward normal at arc length d from the middle of the east side (runs anticlockwise)"""
        g=lambda e: np.array(s.ring.interpolate((s.s0+e)%s.L).coords[0]); p=g(d); t=g(d+4)-g(d-4); t/=np.linalg.norm(t); return p,np.array([t[1],-t[0]])
    def dist(s,b,n):
        l=LineString([b,b+n*140]).intersection(s.poly); c=[p for q in ([l] if l.geom_type=="LineString" else l.geoms) for p in q.coords]; return max(float((np.array(p)-b)@n) for p in c)

def stations():
    """points round the seat line: (base u,v, normal u,v, kind of the interval that FOLLOWS it: 1 seats / 0 aisle, side)"""
    out=[]; aw=.62
    def side(p0,p1,n,name,blocks):
        L=math.hypot(p1[0]-p0[0],p1[1]-p0[1]); d=((p1[0]-p0[0])/L,(p1[1]-p0[1])/L); q=lambda t:(p0[0]+d[0]*t,p0[1]+d[1]*t)
        for b in range(blocks):
            a=L*b/blocks+aw; e=L*(b+1)/blocks-aw
            out.append((*q(a),*n,1,name)); out.append((*q((a+e)/2),*n,1,name)); out.append((*q(e),*n,0,name))
    def corner(cu,cv,a0,name,blocks=4,sub=3):
        for b in range(blocks):
            a=a0+math.pi/2*b/blocks+.022; e=a0+math.pi/2*(b+1)/blocks-.022
            for k in range(sub+1):
                t=a+(e-a)*k/sub; out.append((cu+RC*math.cos(t),cv+RC*math.sin(t),math.cos(t),math.sin(t),1 if k<sub else 0,name))
    a,b=HA-RC,HB-RC
    side((HA,-b),(HA,b),(1,0),"E",9); corner(a,b,0,"NE"); side((a,HB),(-a,HB),(0,1),"N",6); corner(-a,b,math.pi/2,"NW")
    side((-HA,b),(-HA,-b),(-1,0),"W",9); corner(-a,-b,math.pi,"SW"); side((-a,-HB),(a,-HB),(0,-1),"S",6); corner(a,-b,1.5*math.pi,"SE")
    return out

LOW=[(1.6+.78*k, .95+.235*k+.0036*k*k) for k in range(25)]          # (depth from the seat line, tread height above the pitch)
MID=[(19.6+.82*k, 11.2+.43*k) for k in range(13)]
UPP=[(28.6+.76*k, 18.6+.515*k) for k in range(-7,24)]               # rows -7..-1 exist only at the two-tier north end
def build_bowl(col,ol,st):
    mb=MB("stadium_bowl"); n=len(st); B=W([s[0] for s in st],[s[1] for s in st]); NN=np.array([s[2]*EU+s[3]*EV for s in st]); seat=[s[4] for s in st]; side=[s[5] for s in st]
    D=np.array([ol.dist(B[i],NN[i]) for i in range(n)]); D=np.array([np.mean([D[(i+k)%n] for k in(-1,0,1)]) for i in range(n)])
    rng=np.random.default_rng(7); block=[]; c=0
    for i in range(n): block.append(c); c+= seat[i]==0
    P=lambda i,d,z:(*(B[i%n]+NN[i%n]*d),PZ+z)
    def colour(tier,i,k):
        b=block[i]
        if tier=="M": return "seat_green"
        if tier=="L" and k>=20: return "seat_green"
        return "seat_red2" if (b*7+k//9)%5==0 else "seat_red"
    def tier(name,rows,dep,use,soffit,first=0):
        for i in range(n):
            j=(i+1)%n; ks=[k for k in range(first,len(rows)) if use(i,k) and use(j,k)]
            if not ks: continue
            tm="concrete" if not seat[i] else "concrete_dark"
            for k in ks:
                d,z=rows[k]; zp=rows[k-1][1] if k-1 in ks else z-1.0-(.35 if name!="L" else 0)
                mb.quad(P(i,d,zp),P(i,d,z),P(j,d,z),P(j,d,zp),tm)                                   # riser, faces the pitch
                mb.quad(P(i,d,z),P(i,d+dep,z),P(j,d+dep,z),P(j,d,z),tm)
                if seat[i]:
                    s=colour(name,i,k); a,b=d+.30,d+.72
                    mb.quad(P(i,a,z+.45),P(i,b,z+.40),P(j,b,z+.40),P(j,a,z+.45),s); mb.quad(P(i,b,z+.42),P(i,b+.07,z+.84),P(j,b+.07,z+.84),P(j,b,z+.42),s)
                elif k-1 in ks:                                                                       # half step in the gangway
                    h=(z+zp)/2; mb.quad(P(i,d-.3,zp),P(i,d-.3,h),P(j,d-.3,h),P(j,d-.3,zp),"render_grey"); mb.quad(P(i,d-.3,h),P(i,d,h),P(j,d,h),P(j,d-.3,h),"render_grey")
            d0,z0=rows[ks[0]]; d1,z1=rows[ks[-1]]; d1+=dep
            if soffit:                                                                                # raking underside, front fascia and rail
                mb.quad(P(i,d0,z0-1.35),P(j,d0,z0-1.35),P(j,d1,z1-1.0),P(i,d1,z1-1.0),"concrete")
                mb.quad(P(i,d0-.06,z0-1.2),P(i,d0-.06,z0-.25),P(j,d0-.06,z0-.25),P(j,d0-.06,z0-1.2),"stad_clad_dark" if name=="M" else "render_grey")
                for h in(.55,1.05): tube(mb,P(i,d0+.04,z0+h),P(j,d0+.04,z0+h),.03,"stad_steel",n=4)
                tube(mb,P(i,d0+.04,z0-.2),P(i,d0+.04,z0+1.05),.03,"stad_steel",n=4)
            hb=1.1; mb.quad(P(i,d1,z1),P(i,d1,z1+hb),P(j,d1,z1+hb),P(j,d1,z1),"concrete"); mb.quad(P(j,d1+.18,z1-1),P(j,d1+.18,z1+hb),P(i,d1+.18,z1+hb),P(i,d1+.18,z1-1),"concrete")
            mb.quad(P(i,d1,z1+hb),P(i,d1+.18,z1+hb),P(j,d1+.18,z1+hb),P(j,d1,z1+hb),"concrete")
    north=lambda i: side[i%n]=="N"
    tier("L",LOW,.78,lambda i,k:True,False)
    tier("M",MID,.82,lambda i,k:not north(i),True)
    umax=[int(min(23,(D[i]-5.2-28.6)/.76)) for i in range(n)]
    tier("U",UPP,.76,lambda i,k:(k>=7 or north(i)) and k-7<=umax[i%n],True)
    # hospitality level: glazed boxes behind the lower tier, and end walls where the middle tier stops at the north end
    for i in range(n):
        j=(i+1)%n
        if north(i) and north(j) or (north(i) or north(j)):
            mb.quad(P(i,22.4,8.2),P(i,22.4,12.6),P(j,22.4,12.6),P(j,22.4,8.2),"window"); mb.quad(P(i,22.35,8.2),P(i,22.35,9.0),P(j,22.35,9.0),P(j,22.35,8.2),"render_grey")
        else:
            mb.quad(P(i,29.4,8.0),P(i,29.4,11.2),P(j,29.4,11.2),P(j,29.4,8.0),"stad_void")
            mb.quad(P(i,30.6,16.0),P(i,30.6,18.6),P(j,30.6,18.6),P(j,30.6,16.0),"window")
        if north(i)!=north(j):
            q=j if north(j) else i; f=[(19.6,9.8),(30.4,15.4),(30.4,17.2),(19.6,12.3)]; f2=[(23.2,13.6),(28.6,17.2),(28.6,19.7),(23.2,16.1)]
            for g in(f,f2): v=[P(q,d,z) for d,z in g]; mb.add(v,[(0,1,2,3)],"concrete"); mb.add(v,[(3,2,1,0)],"concrete")
    # vomitories on alternate gangways: a concrete box with a dark doorway facing the pitch
    ais=[i for i in range(n) if not seat[i]]
    for q,i in enumerate(ais):
        j=(i+1)%n; m2=(B[i]+B[j])/2; nn=NN[i]+NN[j]; nn/=np.linalg.norm(nn); tt=np.array([-nn[1],nn[0]])
        def vom(d,z,dep,h,w=2.3):
            c=m2+nn*(d+dep/2); obox(mb,c,nn,tt,dep,w,PZ+z-.3,PZ+z+h,"concrete")
            e=m2+nn*(d-.04); a,b=e-tt*(w/2-.22),e+tt*(w/2-.22); mb.quad((*b,PZ+z),(*b,PZ+z+h-.25),(*a,PZ+z+h-.25),(*a,PZ+z),"stad_void")
            for s in(-1,1): e2=m2+nn*(d-1.1)+tt*s*(w/2-.06); obox(mb,e2,nn,tt,2.2,.12,PZ+z-.4,PZ+z+1.05,"concrete")
        if q%2==0:
            d,z=UPP[13]; vom(d,z,3.6,2.35)
            if q%4==0: d,z=LOW[12]; vom(d,z,4.6,1.9)
        elif not north(i): d,z=MID[4]; vom(d,z,4.2,2.2)
    # pitch-side wall and advertising boards
    adm=["ad_navy","ad_white","ad_red","ad_navy","ad_white"]
    for i in range(n):
        j=(i+1)%n; mb.quad(P(i,1.55,-1.5),P(i,1.55,.95),P(j,1.55,.95),P(j,1.55,-1.5),"render_grey")
        mb.quad(P(i,.25,0),P(i,.35,.95),P(j,.35,.95),P(j,.25,0),adm[(i//2)%5]); mb.quad(P(j,.45,0),P(j,.35,.95),P(i,.35,.95),P(i,.45,0),"stad_clad_dark")
        mb.quad(P(i,-.4,.04),P(i,1.6,.04),P(j,1.6,.04),P(j,-.4,.04),"asphalt_light")
        tube(mb,P(i,1.62,1.95),P(j,1.62,1.95),.03,"stad_steel",n=4)
    mb.finish(col); return D

def rugby(mb,z,hu,hv,ig,W_,s1,s2,posts=16.0,stripe=6.0,outer=None,lw=.13):
    """field of play half-size hu x hv plus in-goal ig, in a local frame W_(u,v); mown bands s1/s2"""
    p3=lambda u,v,zz:(*W_(u,v),zz)
    def r(u0,u1,v0,v1,m,dz): mb.quad(p3(u0,v0,z+dz),p3(u1,v0,z+dz),p3(u1,v1,z+dz),p3(u0,v1,z+dz),m)
    ou,ov=outer; vs=np.arange(-ov,ov+1e-6,stripe); vs=np.append(vs[vs<ov-.5],ov)
    for i in range(len(vs)-1):
        for a,b in((-ou,0),(0,ou)): r(a,b,vs[i],vs[i+1],s1 if i%2 else s2,0)
    L="line_white"; w=lw; E=hv+ig
    for u in(-hu,hu): r(u-w/2,u+w/2,-E,E,L,.03)
    for v in(-E,-hv,-hv+22,0,hv-22,hv,E): r(-hu,hu,v-w/2,v+w/2,L,.03)
    def dash(u0,u1,v0,v1,on,off):
        n=int(max(abs(u1-u0),abs(v1-v0))//(on+off))
        for i in range(n):
            t0=i/n; t1=t0+on/(on+off)/n
            if u0==u1: r(u0-w/2,u0+w/2,v0+(v1-v0)*t0,v0+(v1-v0)*t1,L,.03)
            else: r(u0+(u1-u0)*t0,u0+(u1-u0)*t1,v0-w/2,v0+w/2,L,.03)
    for v in(-10,10): dash(-hu,hu,v,v,3,2)
    for u in(-hu+5,hu-5,-hu+15,hu-15): dash(u,u,-hv+5,hv-5,2.5,4)
    for v in(-hv+5,hv-5): dash(-hu+5,hu-5,v,v,1,9)
    for s in(-1,1):
        for u in(-2.8,2.8):
            tube(mb,p3(u,s*hv,z),p3(u,s*hv,z+posts),.075,"stad_steel",.05,n=8); a,b=W_(1,0)-W_(0,0),W_(0,1)-W_(0,0); obox(mb,W_(u,s*(hv-.0)),a,b,.5,.5,z,z+1.9,"post_pad")
        tube(mb,p3(-2.8,s*hv,z+3.0),p3(2.8,s*hv,z+3.0),.065,"stad_steel",n=8)
        for u in(-hu,0,hu):
            if u: tube(mb,p3(u,s*hv,z),p3(u,s*hv,z+1.3),.025,"ad_red",n=5)

def build_field(col):
    mb=MB("stadium_pitch"); rugby(mb,PZ+.05,34.5,50,6,lambda u,v:W(u,v),"pitch_dk","pitch_lt",outer=(HA-.9,HB-.9),stripe=5.94)
    p=Polygon([W(u,v) for u,v in((-HA,-HB),(HA,-HB),(HA,HB),(-HA,HB))]); mb.flat(p,PZ,"pitch_dk"); mb.walls(p,PZ-3,PZ,"concrete")
    for v in(-11,11):                                                                                 # team shelters on the west touchline
        c=W(-HA+1.4,v); obox(mb,c,EV,EU,9,.12,PZ,PZ+2.1,"glass"); obox(mb,c+EU*.75,EV,EU,9,1.5,PZ+2.1,PZ+2.2,"glass"); obox(mb,c+EU*.35,EV,EU,8.6,.5,PZ,PZ+.5,"ad_red")
    mb.finish(col)

# ---- roof
OU,OV=40.0,55.0                                                         # half size of the opening in the fixed roof
TU,TV=42.0,57.0                                                         # centre lines of the primary (u) and transverse (v) trusses
ZE,ZI=33.6,36.4                                                         # roof height above the pitch at the outer edge and at the opening
ZB,ZT=37.4,47.4                                                         # primary truss chords
def roof_nodes(ol,st):
    n=len(st); B=W([s[0] for s in st],[s[1] for s in st]); NN=np.array([s[2]*EU+s[3]*EV for s in st])
    I=W([s[0]*OU/HA for s in st],[s[1]*OV/HB for s in st]); D=[ol.dist(B[i],NN[i]) for i in range(n)]; D=np.array([np.mean([D[(i+k)%n] for k in(-1,0,1)]) for i in range(n)])
    O=np.array([B[i]+NN[i]*(D[i]+.9) for i in range(n)]); return I,O,NN
def zroof(t): return ZI-(ZI-ZE)*t**1.35
def build_roof(col,ol,st):
    mb=MB("stadium_roof_fixed"); I,O,NN=roof_nodes(ol,st); n=len(st); T=[0,.2,.4,.6,.8,1.0]; TH=.55
    P=lambda i,t,dz=0:(*lerp(I[i%n],O[i%n],t),PZ+zroof(t)+dz)
    for i in range(n):
        j=i+1
        for a,b in zip(T,T[1:]):
            mb.quad(P(i,a),P(i,b),P(j,b),P(j,a),"stad_roof"); mb.quad(P(i,a,-TH),P(j,a,-TH),P(j,b,-TH),P(i,b,-TH),"stad_roof_under")
        # eaves: upstand, box gutter and rounded fascia; inner edge: deep white edge beam with a gutter
        e=[(1.0,.14,0),(1.0,.14,.35),(1.0,-.15,.62),(1.0,-.75,.62),(1.0,-1.15,.15),(1.0,-TH,-.1)]
        q=lambda i,c:(*(O[i%n]+NN[i%n]*c[2]),PZ+ZE+c[1])
        for c,d,m in((e[0],e[1],"stad_galv"),(e[1],e[2],"stad_clad"),(e[2],e[3],"stad_clad"),(e[3],e[4],"stad_clad"),(e[4],e[5],"stad_clad_dark")): mb.quad(q(i,c),q(i,d),q(j,d),q(j,c),m)
        mb.quad(P(i,0,-1.5),P(i,0,.3),P(j,0,.3),P(j,0,-1.5),"stad_steel"); mb.quad(P(i,0,.3),P(i,.012,.3),P(j,.012,.3),P(j,0,.3),"stad_galv"); mb.quad(P(j,.012,-1.5),P(j,.012,.3),P(i,.012,.3),P(i,.012,-1.5),"stad_steel")
        # valley gutters and maintenance walkways reading as rings in the sheeting
        for t,w,m in((.055,.022,"stad_galv"),(.52,.010,"stad_clad"),(.965,.018,"stad_galv")): mb.quad(P(i,t,.07),P(i,t+w,.07),P(j,t+w,.07),P(j,t,.07),m)
    # raised joint covers between sheeting bays, roughly every 7 m, and the galvanised purlin trusses that carry the sheets
    us=MB("stadium_roof_understeel"); per=0; last=-99
    for i in range(n):
        a,b=O[i],O[(i+1)%n]; L=np.linalg.norm(b-a); m=max(1,round(L/6.8))
        for k in range(m):
            t=k/m; pi=lerp(I[i],I[(i+1)%n],t); po=lerp(a,b,t); d=po-pi; d/=np.linalg.norm(d); s=np.array([-d[1],d[0]])*.09
            for g,h in zip(T,T[1:]):
                x,y=lerp(pi,po,g),lerp(pi,po,h); zx,zy=PZ+zroof(g),PZ+zroof(h)
                mb.quad((*(x+s),zx+.16),(*(x-s),zx+.16),(*(y-s),zy+.16),(*(y+s),zy+.16),"stad_clad"); mb.quad((*(x-s),zx),(*(y-s),zy),(*(y-s),zy+.16),(*(x-s),zx+.16),"stad_clad"); mb.quad((*(x+s),zx+.16),(*(y+s),zy+.16),(*(y+s),zy),(*(x+s),zx),"stad_clad")
            if per+L*t-last>=13.6:
                last=per+L*t; N=10; F=lambda k,z:(*lerp(pi,po,k/N),PZ+zroof(k/N)-TH-z)
                for k2 in range(N):
                    h0,h1=2.0-.9*k2/N,2.0-.9*(k2+1)/N; tube(us,F(k2,.12),F(k2+1,.12),.1,"stad_galv",n=5); tube(us,F(k2,h0),F(k2+1,h1),.1,"stad_galv",n=5); tube(us,F(k2,h0) if k2%2 else F(k2,.12),F(k2+1,.12) if k2%2 else F(k2+1,h1),.06,"stad_galv",n=4)
        per+=L
    mb.finish(col); us.finish(col,True)

def build_trusses(col,ol):
    mb=MB("stadium_trusses"); m="stad_steel"
    # two 222 m primary trusses along the touchlines; the last bays taper
    for s in(-1,1):
        def f(i,N=30):
            v=-111+222*i/N; e=max(0,(abs(v)-96)/15); zt=ZT-(ZT-ZB-3.2)*e**1.3; w=1.9-.7*e; return [P3(s*TU-w,v,PZ+ZB+.6*e),P3(s*TU+w,v,PZ+ZB+.6*e),P3(s*TU+w,v,PZ+zt),P3(s*TU-w,v,PZ+zt)]
        box_truss(mb,f,30,.42,.19,m)
        for v in(-104,-92,-80,-68,68,80,92,104):                       # stools down to the fixed roof
            for a in(-1.9,1.9): tube(mb,P3(s*TU+a,v,PZ+ZB),P3(s*TU+a*.5,v,PZ+34.6),.2,m,n=6)
        for a in(-.75,.75): tube(mb,P3(s*TU+a,-108,PZ+ZT+.55),P3(s*TU+a,108,PZ+ZT+.55),.13,"stad_galv",n=6)          # rails for the moving panels
        for v in np.arange(-105,106,3.7): p=W(s*TU,v); obox(mb,p,EU,EV,2.2,.3,PZ+ZT+.2,PZ+ZT+.45,"stad_galv")
        for v in np.arange(-52,53,4):                                   # floodlight bank under the inner face of each truss
            p=W(s*(TU-2.4),v); obox(mb,p,EV,EU,2.6,.5,PZ+ZB-.9,PZ+ZB-.25,"stad_clad_dark"); q=[W(s*(TU-2.75),v+k) for k in(-1.15,1.15)]; z0,z1=PZ+ZB-1.05,PZ+ZB-.35
            mb.quad((*q[1],z0),(*q[0],z0),(*q[0],z1),(*q[1],z1),"led") if s>0 else mb.quad((*q[0],z0),(*q[1],z0),(*q[1],z1),(*q[0],z1),"led")
        for k in(-.35,.35): tube(mb,P3(s*TU+k*3,-96,PZ+ZB+.55),P3(s*TU+k*3,96,PZ+ZB+.55),.07,"stad_galv",n=4)
    # two 181 m transverse trusses: full depth between the primaries, tapering to the eaves outside them
    for s in(-1,1):
        def f(i,N=26):
            u=-90.5+181*i/N; e=max(0,(abs(u)-TU)/(90.5-TU)); zt=ZT-.6-(ZT-.6-ZB-2.4)*e**.9; zb=ZB-(1.9)*e; w=1.5-.6*e; q=[P3(u,s*TV-w,PZ+zb),P3(u,s*TV+w,PZ+zb),P3(u,s*TV+w,PZ+zt),P3(u,s*TV-w,PZ+zt)]; return q
        box_truss(mb,f,26,.36,.17,m)
        # big screen hung below the truss, facing the pitch
        c=W(0,s*(TV-2.6)); obox(mb,c,EU,EV,17,1.0,PZ+26.6,PZ+35.4,"stad_clad_dark"); a,b=W(-8.1,s*(TV-3.15)),W(8.1,s*(TV-3.15)); a,b=(a,b) if s>0 else (b,a)
        mb.quad((*a,PZ+27.0),(*b,PZ+27.0),(*b,PZ+35.0),(*a,PZ+35.0),"glass_dark")
        for u in(-7,7): tube(mb,P3(u,s*(TV-2.6),PZ+35.4),P3(u,s*(TV-1.5),PZ+ZB),.14,m,n=6)
    mb.finish(col,True)
    # the two moving roof panels, parked open over the north and south ends
    rp=MB("stadium_roof_panels"); H=43.2; zs=lambda u:PZ+ZT+1.15+3.3*(1-(u/H)**2)
    for s in(-1,1):
        v0,v1=(55.4,110.2) if s>0 else (-110.2,-55.4); U=np.linspace(-H,H,19); V=np.linspace(v0,v1,6)
        for a,b in zip(U,U[1:]):
            for c,d in zip(V,V[1:]):
                rp.quad(P3(a,c,zs(a)),P3(b,c,zs(b)),P3(b,d,zs(b)),P3(a,d,zs(a)),"stad_roof"); rp.quad(P3(a,d,zs(a)-.5),P3(b,d,zs(b)-.5),P3(b,c,zs(b)-.5),P3(a,c,zs(a)-.5),"stad_roof_under")
            for v,o in((v0,0),(v1,1)):
                q=[P3(a,v,zs(a)-1.0),P3(b,v,zs(b)-1.0),P3(b,v,zs(b)+.22),P3(a,v,zs(a)+.22)]; rp.add(q,[(0,1,2,3) if not o else (3,2,1,0)],"stad_clad")
        for u,o in((-H,0),(H,1)):                                       # side skirt, gutter and bogies on the rail
            q=[P3(u,v0,zs(u)-1.2),P3(u,v1,zs(u)-1.2),P3(u,v1,zs(u)+.25),P3(u,v0,zs(u)+.25)]; rp.add(q,[(3,2,1,0) if not o else (0,1,2,3)],"stad_clad")
            for c,d in zip(V,V[1:]):
                p=W(math.copysign(TU,u),(c+d)/2); obox(rp,p,EV,EU,3.4,1.1,PZ+ZT+.55,PZ+ZT+1.25,"stad_clad_dark")
        for v in np.linspace(v0+1.2,v1-1.2,5):                          # five arched lattice trusses standing on each panel
            N=16; dep=lambda u:.7+2.5*(1-(u/H)**2)
            A=[(P3(u,v-.9,zs(u)+.25),P3(u,v+.9,zs(u)+.25),P3(u,v,zs(u)+.25+dep(u))) for u in np.linspace(-H,H,N+1)]
            for i in range(N):
                a,b=A[i],A[i+1]
                for k,r in((0,.13),(1,.13),(2,.19)): tube(rp,a[k],b[k],r,m,n=6)
                for k in(0,1): tube(rp,a[2] if i%2 else a[k],b[k] if i%2 else b[2],.085,m,n=5)
                tube(rp,a[0],a[1],.08,m,n=4)
            tube(rp,A[-1][0],A[-1][1],.08,m,n=4)
        for u in(-28,-14,0,14,28):                                      # joint covers running the length of the panel
            for dx in(-.1,): rp.quad(P3(u-.1,v0,zs(u)+.12),P3(u+.1,v0,zs(u)+.12),P3(u+.1,v1,zs(u)+.12),P3(u-.1,v1,zs(u)+.12),"stad_clad")
    rp.finish(col)

# ---- masts
def mast_axes():
    """(u sign, v sign, M = where the mast crosses the roof edge, tip of the outrigger) from the four corner footprints"""
    out=[]
    for k,su,sv in(("mNW",-1,1),("mSW",-1,-1),("mNE",1,1),("mSE",1,-1)):
        a=np.asarray(building(IDS[k])[1].exterior.coords); I=W(su*TU,sv*TV); far=a[np.argmax(np.hypot(*(a-C0).T))]
        l=np.array([LOC(p) for p in a]); d=np.hypot(*(a-far).T); wide=a[(d>24)&(d<38)]; out.append((su,sv,I,wide.mean(0),far))
    return out
def build_masts(col):
    mb=MB("stadium_masts"); cb=MB("stadium_cables"); m="stad_steel"
    for su,sv,I,M,far in mast_axes():
        a=far-I; a/=np.linalg.norm(a); t=np.array([-a[1],a[0]]); M=I+a*((M-I)@a); gz=float(ground_z(*M)); zb=gz-1.5; zs=PZ+42.5; hw=6.1
        lean=lambda z:-4.6+15.2*(z-gz)/(MAST_TOP-gz)
        def leg(s,z): f=1 if z<=zs else max(0,1-(z-zs)/(MAST_TOP-1.5-zs)); w=.42+(hw-.42)*f; p=M+a*lean(z)+t*s*w; return np.array([*p,z])
        R=lambda z:.78 if z<=zs else .78-.30*(z-zs)/(MAST_TOP-zs)
        Z=np.concatenate([np.linspace(zb,zs,8),np.linspace(zs,MAST_TOP-1.5,8)[1:]])
        for s in(-1,1):
            for z0,z1 in zip(Z,Z[1:]): tube(mb,leg(s,z0),leg(s,z1),R(z0),m,R(z1),n=16)
            for z in Z[2:-1]:                                              # flanged splices
                p=leg(s,z); d=leg(s,z+.2)-leg(s,z-.2); d/=np.linalg.norm(d); tube(mb,p-d*.16,p+d*.16,R(z)+.13,m,n=16,caps=True)
        lev=[gz+3.0,gz+3+(zs-gz-3)*.27,gz+3+(zs-gz-3)*.52,gz+3+(zs-gz-3)*.77,zs]; up=[zs,zs+(MAST_TOP-zs)*.22,zs+(MAST_TOP-zs)*.42,zs+(MAST_TOP-zs)*.60,zs+(MAST_TOP-zs)*.76]
        for z in lev+up[1:]: tube(mb,leg(-1,z),leg(1,z),.34 if z<zs+1 else .24,m,n=10)
        for L,r in((lev,.21),(up,.17)):
            for z0,z1 in zip(L,L[1:]): tube(mb,leg(-1,z0),leg(1,z1),r,m,n=8); tube(mb,leg(1,z0),leg(-1,z1),r,m,n=8)
        # head: cable saddle, finial and warning light
        h=(leg(-1,MAST_TOP-1.5)+leg(1,MAST_TOP-1.5))/2; ax=np.array([*(a*.16),1.0]); ax/=np.linalg.norm(ax)
        tube(mb,h-ax*3.2,h+ax*.9,1.05,m,.85,n=16,caps=True); tube(mb,h+ax*.9,h+ax*1.7,.5,m,.18,n=12,caps=True); tube(mb,h+ax*1.7,h+ax*4.3,.06,"stad_galv",.03,n=6); tube(mb,h+ax*1.7+np.array([.4,0,0]),h+ax*2.1+np.array([.4,0,0]),.14,"ad_red",n=8,caps=True)
        mid=(leg(-1,zs)+leg(1,zs))/2
        # inner struts to the crossing of the primary and transverse trusses, outer struts to the outrigger tip
        ti=np.array([*(I+a*1.2),PZ+ZT-.6]); to=np.array([*(mid[:2]+a*25.8),zs-4.6])
        for tip,r,nn_,cen in((ti,.52,5,False),(to,.46,3,True)):
            Q=[leg(-1,zs),leg(1,zs)]
            for q in Q: tube(mb,q,lerp(q,tip,.5),r*.85,m,r*1.12,n=12); tube(mb,lerp(q,tip,.5),tip,r*1.12,m,r*.6,n=12)
            if cen: tube(mb,mid,tip,.26,m,n=8)
            for k in range(1,nn_+1):
                f=k/(nn_+1); tube(mb,lerp(Q[0],tip,f),lerp(Q[1],tip,f),.2,m,n=8); g=(k-1)/(nn_+1); s=k%2; tube(mb,lerp(Q[s],tip,g),lerp(Q[1-s],tip,f),.14,m,n=6)
        d=(to-mid)/np.linalg.norm(to-mid); tube(mb,to-d*1.3,to+d*1.1,.62,m,.42,n=12,caps=True); tube(mb,ti-np.array([0,0,1.6]),ti+np.array([0,0,1.3]),.75,m,n=12,caps=True)
        # stay cables: bundles from the mast head to both strut tips; tension rods from the outrigger back to the mast foot
        t3=np.array([*t,0]); bs=np.array([*(M+a*(lean(gz)+3.4)),gz+1.4]); dn=np.array([0,0,1.])
        for s in(-.62,-.21,.21,.62):
            for k in(0,1):
                p=h+t3*s-ax*(.5+1.1*k); tube(cb,p,ti+t3*s*1.1+dn*(1.1-.45*k),.068,"stad_cable",n=6); tube(cb,p,to+t3*s*1.1+dn*(.45-.35*k),.068,"stad_cable",n=6)
            for q0,q1 in((h+t3*s-ax*.8,ti+t3*s*1.1+dn*.9),(h+t3*s-ax*.8,to+t3*s*1.1+dn*.3)): tube(cb,lerp(q1,q0,.0),lerp(q1,q0,.045),.15,"stad_galv",.09,n=8)
        for s in(-1,1):
            for k in(-.3,.3): q=bs+t3*(s*2.6+k); tube(cb,to+t3*(s*.5+k*.6)-dn*.35,q,.085,"stad_cable",n=6); tube(cb,q,lerp(q,to,.05),.16,"stad_galv",.1,n=8)
        # concrete tensioning chamber at the foot
        obox(mb,M+a*(lean(gz)+1.2),a,t,7.6,17.0,gz-2,gz+1.3,"concrete"); obox(mb,M+a*(lean(gz)+1.2),a,t,8.0,17.4,gz+1.3,gz+1.55,"concrete_dark")
        for s in(-1,1): p=leg(s,gz+1.55); tube(mb,p-np.array([0,0,.05]),p+np.array([0,0,.35]),1.35,m,n=16,caps=True)
    mb.finish(col,True); cb.finish(col,True)

# ---- outer shell
LEV=[0,5.4,10.9,16.4,21.9,28.4]; GLQ=[7.4,7.4,6.4,4.9,3.2,1.9]          # storey levels above the pitch, and how far the wall sits inside the roof edge
def slab_q(k): return GLQ[k]-1.5
def fin_q(z): return float(np.interp(z,[-9,5,11,22,29.4],[5.0,4.9,3.9,1.0,-.1]))
def build_shell(col,ol):
    nb=round(ol.L/7.3); S=4; N=nb*S; pts=[ol.at(ol.L*i/N) for i in range(N)]; P=np.array([p for p,_ in pts]); Q=np.array([q for _,q in pts])
    R=lambda i,q,z:(*(P[i%N]-Q[i%N]*q),PZ+z); G=lambda i,q:float(ground_z(*(P[i%N]-Q[i%N]*q)))-1.2-PZ
    mb=MB("stadium_shell"); fr=MB("stadium_frames"); rng=np.random.default_rng(3)
    masts=[(I+(far-I)/np.linalg.norm(far-I)*((M-I)@(far-I)/np.linalg.norm(far-I))) for _,_,I,M,far in mast_axes()]
    near=lambda p:min(np.linalg.norm(p-q) for q in masts)
    # stair cores: two flanking each mast and two on each long side
    core=set()
    for q in masts:
        i=int(np.argmin(np.hypot(*(P-q).T)))//S; core|={(i-3)%nb,(i+3)%nb}
    for u in(-1,1):
        for v in(-34,34): core.add(int(np.argmin(np.hypot(*(P-W(u*99,v)).T)))//S)
    ap=[building(AP["S"])[1]]
    for b in range(nb):
        i0=b*S; mid=P[(i0+S//2)%N]; nn=Q[(i0+S//2)%N]; tt=np.array([-nn[1],nn[0]]); iscore=b in core; hid=ap[0].distance(shapely.Point(*mid))<3
        for k in range(5):
            z0,z1=LEV[k],LEV[k+1]; q=GLQ[k] if k<4 else None; g0=min(G(i0,GLQ[0]),G(i0+S,GLQ[0]))
            for i in range(i0,i0+S):                                              # floor slab edge with a drip and a balustrade
                a=slab_q(k); mb.quad(R(i,a,z0-.55),R(i+1,a,z0-.55),R(i+1,a,z0),R(i,a,z0),"stad_red" if k in(2,3) else "stad_panel"); mb.quad(R(i,a,z0),R(i+1,a,z0),R(i+1,a+4.5,z0),R(i,a+4.5,z0),"concrete_dark"); mb.quad(R(i,a+4.5,z0-.55),R(i+1,a+4.5,z0-.55),R(i+1,a,z0-.55),R(i,a,z0-.55),"concrete")
            if iscore: continue
            if k==0:                                                             # below pitch level: battered concrete plinth, only really exposed on the river side
                for i in range(i0,i0+S): mb.quad(R(i,GLQ[0]-.6,G(i,7)),R(i+1,GLQ[0]-.6,G(i+1,7)),R(i+1,GLQ[0]-.6,-.55),R(i,GLQ[0]-.6,-.55),"concrete")
                if g0<-4.5 and b%3!=1:                                            # service doors and louvres on the walkway
                    for i in(i0+1,i0+2):
                        lo=g0+1.3; mb.quad(R(i,GLQ[0]-.64,lo),R(i+.0 if 0 else i+1,GLQ[0]-.64,lo),R(i+1,GLQ[0]-.64,lo+2.9),R(i,GLQ[0]-.64,lo+2.9),"stad_clad_dark")
            if k<=2 and not hid:                                                 # recessed glazing between mullions, with a spandrel and a transom
                solid=k==1 or (k==0 and b%3!=0); sp=.35 if k==0 else 1.9
                for i in range(i0,i0+S):
                    if solid: mb.quad(R(i,q,z0),R(i+1,q,z0),R(i+1,q,z1-.55),R(i,q,z1-.55),"stad_panel"); continue
                    mb.quad(R(i,q,z0),R(i+1,q,z0),R(i+1,q,z0+sp),R(i,q,z0+sp),"stad_red" if k==2 else "stad_panel"); mb.quad(R(i,q,z0+sp),R(i+1,q,z0+sp),R(i+1,q+.2,z0+sp),R(i,q+.2,z0+sp),"stad_galv")
                    zt=z0+sp+(z1-.95-z0-sp)*.68
                    for za,zc in((z0+sp,zt),(zt+.07,z1-.95)): mb.quad(R(i,q+.2,za),R(i+1,q+.2,za),R(i+1,q+.2,zc),R(i,q+.2,zc),"glass_dark")
                    mb.quad(R(i,q,z1-1.6 if k==2 else z1-.95),R(i+1,q,z1-1.6 if k==2 else z1-.95),R(i+1,q,z1-.5),R(i,q,z1-.5),"stad_red" if k==2 else "stad_panel"); mb.quad(R(i,q+.1,zt),R(i+1,q+.1,zt),R(i+1,q+.1,zt+.09),R(i,q+.1,zt+.09),"stad_galv")
                    p=P[i%N]-Q[i%N]*(q+.02); obox(mb,p,Q[i%N],np.array([-Q[i%N][1],Q[i%N][0]]),.24,.09,PZ+z0+sp,PZ+z1-.9,"stad_galv")
            elif k==3 or (hid and k<3):                                                    # open concourse: dark back wall, columns showing, mesh balustrade
                for i in range(i0,i0+S): mb.quad(R(i,q+2.6,z0),R(i+1,q+2.6,z0),R(i+1,q+2.6,z1-.55),R(i,q+2.6,z1-.55),"stad_clad_dark" if (i//2+b)%5 else "stad_void")
            if k==3 and not hid:
                for i in range(i0,i0+S):
                    a=slab_q(k)+.12; mb.quad(R(i,a,z0+.12),R(i+1,a,z0+.12),R(i+1,a,z0+1.0),R(i,a,z0+1.0),"stad_red"); tube(fr,R(i,a,z0+1.12),R(i+1,a,z0+1.12),.04,"stad_steel",n=5); tube(fr,R(i,a,z0),R(i,a,z0+1.12),.03,"stad_steel",n=4)
            if k==4:                                                             # flat metal cladding band leaning out with the upper tier, panel joints and a strip window
                qa,qb=GLQ[4],GLQ[5]; ql=lambda z:qa+(qb-qa)*(z-z0)/(z1-z0)
                for i in range(i0,i0+S):
                    for za,zc,mm in((z0+.02,z0+1.55,"stad_black"),(z0+1.6,z0+2.95,"stad_black"),(z0+3.0,z0+4.55,"stad_black"),(z0+4.6,z1,"stad_black")):
                        ins=0; e=.018; A=lambda i,f,z:tuple(lerp(R(i,ql(z)+ins,z),R(i+1,ql(z)+ins,z),f)); mb.quad(A(i,e,za),A(i,1-e,za),A(i,1-e,zc),A(i,e,zc),mm)
                    mb.quad(R(i,qa+.14,z0),R(i+1,qa+.14,z0),R(i+1,qb+.14,z1),R(i,qb+.14,z1),"stad_void")
                    mb.quad(R(i,qb-.12,z1),R(i+1,qb-.12,z1),R(i+1,qb-.12,z1+1.1),R(i,qb-.12,z1+1.1),"stad_blue"); mb.quad(R(i,qb-.12,z1+1.1),R(i+1,qb-.12,z1+1.1),R(i+1,qb+3,z1+1.3),R(i,qb+3,z1+1.3),"stad_blue")
        # raking concrete frame on each grid line, stepping out under the upper tier
        p=P[i0]; nq=Q[i0]; tq=np.array([-nq[1],nq[0]]); 
        if near(p)>3.2 and not iscore and (b-1)%nb not in core:
            tube(fr,R(i0,slab_q(3)+.35,16.5),R(i0,GLQ[4]+.6,22.6),.26,"stad_steel",.2,n=10); Zs=[21.9,28.4,29.2]
            for z0,z1 in zip(Zs,Zs[1:]):
                if z1<=z0: continue
                q0,q1=fin_q(z0),fin_q(z1); w=.34; A=[p-nq*q0,p-nq*(q0+1.15),p-nq*(q1+1.15),p-nq*q1]; zz=[z0,z0,z1,z1]
                V=[(*(a+tq*w),PZ+z) for a,z in zip(A,zz)]+[(*(a-tq*w),PZ+z) for a,z in zip(A,zz)]
                fr.add(V,[(0,1,2,3),(7,6,5,4),(0,3,7,4),(1,5,6,2),(3,2,6,7)],"stad_black")
            for s in(-1,1):                                                      # splayed white props from the frame head to the eaves truss
                tube(fr,R(i0,.6,29.1),R(i0+s*S//2,.5,30.9),.17,"stad_steel",n=8)
            tube(fr,R(i0,.6,29.1),R(i0,3.6,33.0),.15,"stad_steel",n=6)
        if iscore:                                                               # stair core: in-situ concrete shaft with a glazed slot and flights showing behind it
            z0=min(G(i,5) for i in range(i0,i0+S+1)); c=mid-nn*3.4; obox(mb,c,nn,tt,7.6,6.7,PZ+z0,PZ+30.2,"stad_clad_dark"); obox(mb,c,nn,tt,8.1,7.2,PZ+30.2,PZ+30.55,"stad_clad_dark")
            f=mid+nn*.44; w=1.05
            for h in np.arange(0.9,28.5,2.75):
                a,d=f-tt*w,f+tt*w; mb.quad((*a,PZ+h),(*d,PZ+h),(*d,PZ+h+2.55),(*a,PZ+h+2.55),"window"); obox(mb,f+nn*.03,nn,tt,.22,2*w+.25,PZ+h+2.55,PZ+h+2.75,"concrete_dark")
            for s in(-1,1): obox(mb,f+tt*s*(w+.12)+nn*.05,nn,tt,.3,.24,PZ+.6,PZ+29.2,"stad_clad")
            for h in np.arange(2.75,29,5.5):                                     # day joints cast in the concrete
                obox(mb,c,nn,tt,7.68,6.78,PZ+h,PZ+h+.06,"concrete_dark")
    # eaves truss round the perimeter, between the stand frames and the roof
    for i in range(0,N,2):
        a0,a1,b0,b1=R(i,.5,30.9),R(i,.5,33.0),R(i+2,.5,30.9),R(i+2,.5,33.0)
        tube(fr,a0,b0,.17,"stad_steel",n=6); tube(fr,a1,b1,.17,"stad_steel",n=6); tube(fr,a0,a1,.11,"stad_steel",n=5); tube(fr,a0,b1,.09,"stad_steel",n=5) if (i//2)%2 else tube(fr,a1,b0,.09,"stad_steel",n=5)
    # name in raised letters on the cladding band, bent to follow the wall
    for body,s,size in(("PRINCIPALITY STADIUM",0.0,3.1),("STADIWM PRINCIPALITY",ol.L*.5,3.1)):
        V,F=text_mesh(body,size); out=[]
        for x,y,z in V: p,q=ol.at(s+x); k=y/.72/1.0; zz=22.9+1.6+y; qq=GLQ[4]+(GLQ[5]-GLQ[4])*(zz-21.9)/6.5-.10-z; out.append((*(p-q*qq),PZ+zz+.9))
        mb.add(out,F,"ad_white")
    mb.finish(col); fr.finish(col)

def build_gates(col):
    mb=MB("stadium_gates")
    for k,ids in GATES.items():
        for id_ in ids:
            g=building(id_)[1]; cx,cy,L,Wd,rot=obb(g); z=base_z(g); e=np.array([math.cos(rot),math.sin(rot)]); f=np.array([-e[1],e[0]]); c=np.array([cx,cy])
            if (c-C0)@f<0: f=-f; e=-e                                             # f faces away from the stadium
            zt=float(ground_z(cx,cy))
            if Wd<2:                                                              # Gate 6: slim portal frames across the plaza steps
                for s in(-1,1): obox(mb,c+e*s*(L/2-.25),e,f,.5,Wd,z-1,zt+4.2,"stad_clad")
                obox(mb,c,e,f,L,Wd,zt+3.4,zt+4.3,"stad_clad_dark")
                for i in range(5): obox(mb,c+e*(-L/2+.9+i*(L-1.8)/4),e,f,.08,.08,zt-.3,zt+3.4,"stad_steel")
                continue
            obox(mb,c,e,f,L-.6,Wd-.8,z-1,zt+3.3,"render_grey"); obox(mb,c+f*.5,e,f,L+.6,Wd+1.8,zt+3.3,zt+3.62,"stad_clad","roof_flat")
            n=max(2,int(L//2.1)); F=c+f*(Wd/2-.4)
            for i in range(n):                                                    # turnstile openings with roller shutters set back in the wall
                p=F+e*(-L/2+.3+(i+.5)*(L-.6)/n); w=.62; a,b=(p-e*w,p+e*w) if np.cross([*e,0],[*f,0])[2]<0 else (p+e*w,p-e*w); a=a+f*.03; b=b+f*.03
                mb.quad((*a,zt+.3),(*b,zt+.3),(*b,zt+2.5),(*a,zt+2.5),"stad_mesh" if i%3 else "stad_void")
                for s in(-1,1): obox(mb,p+e*s*(w+.07)+f*.08,e,f,.14,.22,zt,zt+2.7,"stad_clad_dark")
                obox(mb,p+f*.1,e,f,2*w+.28,.26,zt+2.5,zt+2.75,"ad_red")
    mb.finish(col)

# ---- river walkway
def build_walkway(col):
    row=next(r for r in table("infrastructure") if r["id"].startswith(DECK_ID)); g=geom_xy(row["geometry"]); g=max(polys(g),key=lambda p:p.area)
    mb=MB("stadium_river_walkway"); zd=lambda x,y:ground_z(x,y)+.62
    for p in grid_split(g,12):
        v,t=earcut(p); z=zd(v[:,0],v[:,1]); mb.add(np.column_stack([v,z]),t,"deck_wood")
    r=np.asarray(shapely.geometry.polygon.orient(g,1.0).exterior.segmentize(2.0).coords); river=lambda p:not Polygon(g).buffer(.01).is_empty
    far=[np.hypot(*(np.asarray(c)-C0)) for c in r]
    mid=LineString([(-430,136),(-448,178),(-463,214),(-472,239),(-477,265),(-483,291),(-488,317),(-494,344),(-500,372),(-505,396),(-498,436)])
    for i in range(len(r)-1):
        a,b=r[i],r[i+1]; za,zb=zd(*a),zd(*b); L=np.linalg.norm(b-a)
        mb.quad((*a,za-.55),(*b,zb-.55),(*b,zb+.02),(*a,za+.02),"wood_dark")
        m=mid.interpolate(mid.project(shapely.Point(*a))).coords[0]
        west=a[0]<m[0]
        if not west or L<.05: continue
        n=np.array([(b-a)[1],-(b-a)[0]])/L; ai,bi=a-n*.15,b-n*.15                   # riverside railing: posts, handrail and wires; posts carry down as piles
        tube(mb,(*ai,za-.1),(*(ai+n*.18),za+1.15),.045,"stad_galv",n=5); tube(mb,(*(ai+n*.18),za+1.15),(*(bi+n*.18),zb+1.15),.045,"stad_steel",n=6)
        for h in(.25,.5,.75,.95): tube(mb,(*(ai+n*.03),za+h),(*(bi+n*.03),zb+h),.012,"stad_galv",n=3)
        if i%3==0: tube(mb,(*(a-n*.8),za-.3),(*(a-n*.8),BAY_Z-2.5),.22,"concrete_dark",n=8); tube(mb,(*(a-n*.8),za-.75),(*(a-n*4.5),za-.75),.16,"wood_dark",n=5)
    for id_ in PYLONS:                                                             # raked white mast frames standing across the deck, with stays to its edges
        p=building(id_)[1]; cx,cy,L,Wd,rot=obb(p); e=np.array([math.cos(rot),math.sin(rot)]); e=e if e[0]<0 else -e; c=np.array([cx,cy]); z=float(zd(cx,cy)); k=np.array([-e[1],e[0]])
        o=c-e*(L/2-.4); top=np.array([*(o-e*1.5),z+10.5]); obox(mb,c,e,k,L,.6,z-1.2,z+.35,"concrete")
        for s in(-.22,.22): tube(mb,(*(o+k*s),z+.3),top,.17,"stad_steel",.10,n=10)
        tube(mb,(*(c+e*(L/2-.3)),z+.3),lerp((*o,z+.3),top,.62),.11,"stad_steel",.08,n=8)
        for s in(-9,-4.5,4.5,9): q=c+k*s+e*1.5; tube(mb,top,(*q,float(zd(*q))+.05),.022,"stad_cable",n=4)
        q=c+e*(L/2+2.2); tube(mb,top,(*q,z+.1),.022,"stad_cable",n=4)
    mb.finish(col)

def build_apron(col,ol):
    """paved concourse round the stadium, clear of the river, the walkway, the gates and the neighbours"""
    mb=MB("stadium_apron"); g=ol.poly.buffer(6.5); wat=[]
    for r in table("water"):
        q=geom_xy(r["geometry"])
        if q.geom_type.endswith("Polygon") and q.intersects(g): wat.append(q.buffer(.6))
    row=next(r for r in table("infrastructure") if r["id"].startswith(DECK_ID)); cut=wat+[geom_xy(row["geometry"])]
    mine=set(IDS.values())|{i for v in GATES.values() for i in v}
    for b,p in buildings_near(C0[0],C0[1],150):
        if b["id"] not in mine: cut.append(p.buffer(.3))
    g=g.difference(shapely.union_all(cut)).difference(ol.poly.buffer(-9)); g=max(polys(g),key=lambda p:p.area).simplify(.1); mb.drape(g,.45,"paving",12)
    for p in [g.exterior]:                                                        # kerb edge so the slab has thickness
        a=np.asarray(p.segmentize(4).coords)
        for q,r in zip(a,a[1:]): mb.quad((*q,ground_z(*q)-.6),(*q,ground_z(*q)+.45),(*r,ground_z(*r)+.45),(*r,ground_z(*r)-.6),"concrete"); 
    mb.finish(col)

# ---- Cardiff Arms Park
APC=np.array([-385.88,288.81]); AU=np.array([math.cos(.4491),math.sin(.4491)]); AV=np.array([-AU[1],AU[0]]); APZ=6.5
def AW(u,v): return APC+u*AU+v*AV
def terrace(mb,foot,front,n,dep,z0,rise,seat=None,aisle=9.0,base=None,d0=0.0,tread="concrete",first=0):
    """stepped rows parallel to any front polyline (which must overshoot the footprint), clipped to the footprint. Returns the top level."""
    base=z0-3 if base is None else base; off=lambda d:front.buffer(d,cap_style="flat",join_style="mitre") if d>0 else None
    side=1 if front.offset_curve(3).distance(foot.representative_point())<front.offset_curve(-3).distance(foot.representative_point()) else -1
    slab=[foot.difference(off(d0+k*dep)) if d0+k*dep>0 else foot for k in range(n+1)]; inn=foot.buffer(-.35)
    for k in range(n):
        z=z0+k*rise
        for p in polys(slab[k]): 
            if p.area<.5: continue
            mb.walls(p,base if k==0 else z-rise,z,tread)
        for p in polys(slab[k].difference(slab[k+1]) if k<n-1 else slab[k]): 
            if p.area>.05: mb.flat(p,z,tread)
        if seat and k>=first:
            ln=front.offset_curve(side*(d0+k*dep+dep*.62)).intersection(inn)
            for l in ([ln] if ln.geom_type=="LineString" else list(getattr(ln,"geoms",[]))):
                if l.geom_type!="LineString" or l.length<1: continue
                L=l.length; m=max(1,round(L/aisle)); s=seat if isinstance(seat,str) else seat(k)
                for j in range(m):
                    a,b=L*j/m+(.6 if j else 0),L*(j+1)/m-(.6 if j<m-1 else 0); 
                    if b-a<.5: continue
                    q=np.asarray(shapely.ops.substring(l,a,b).simplify(.03).coords)
                    for x,y in zip(q,q[1:]):
                        t=(y-x)/np.linalg.norm(y-x); nb=np.array([-t[1],t[0]]); 
                        if side*1>0: pass
                        else: nb=-nb
                        A=lambda p,o,h:(*(p+nb*o),z+h); f=(lambda *v:mb.quad(*v,s)) if side>0 else (lambda *v:mb.quad(*v[::-1],s))
                        f(A(x,-.42,.45),A(y,-.42,.45),A(y,0,.40),A(x,0,.40)); f(A(x,0,.42),A(y,0,.42),A(y,.07,.84),A(x,.07,.84))
    return z0+(n-1)*rise
def build_armspark(col):
    mb=MB("armspark_pitch"); rugby(mb,APZ+.05,33.0,47,6,lambda u,v:AW(v,-u),"pitch_3g","pitch_3g_lt",posts=12,stripe=9.4,outer=(35,57.4))
    ap=Polygon([AW(u,v) for u,v in((-62.5,-39.2),(62,-39.2),(62,39.2),(-62.5,39.2))]); keep=[building(i)[1] for i in AP.values()]
    ap=ap.difference(shapely.union_all([building(IDS["N"])[1]])); ap=max(polys(ap),key=lambda p:p.area)
    mb.flat(ap,APZ,"asphalt_light"); mb.walls(ap,5.5,APZ,"concrete")
    for a,b in(((-59.5,-37),(59.5,-37)),((59.5,-37),(59.5,37)),((59.5,37),(-59.5,37)),((-59.5,37),(-59.5,-37))):       # perimeter rail with boards
        p,q=AW(*a),AW(*b); L=np.linalg.norm(q-p); m=int(L//4); d=(q-p)/L; nn=np.array([-d[1],d[0]])
        for i in range(m):
            x,y=p+d*(L*i/m+.05),p+d*(L*(i+1)/m-.05); 
            mb.quad((*y,APZ),(*x,APZ),(*x,APZ+.95),(*y,APZ+.95),("ad_navy","ad_white","ad_navy","ad_red","ad_white")[(i*3)%5]); mb.quad((*x,APZ),(*y,APZ),(*y,APZ+.95),(*x,APZ+.95),("ad_navy","ad_white","ad_navy","ad_red","ad_white")[(i*3)%5])
    mb.finish(col)
    st=MB("armspark_stands"); F={k:building(i)[1] for k,i in AP.items()}; seat=lambda k:"seat_blue"
    ol=Outline().poly.buffer(1.0)
    def roof(foot,p0,p1,d0,zf,zb,depth,back,step=6.3):
        """cantilever roof over a straight stand: front line p0->p1, steel frames every step metres"""
        p0,p1=np.array(p0,float),np.array(p1,float); L=np.linalg.norm(p1-p0); e=(p1-p0)/L; n=np.array([-e[1],e[0]]); 
        if (np.array(foot.representative_point().coords[0])-p0)@n<0: n=-n
        dist=lambda x,y:(np.array([x,y])-p0)@n; band=Polygon([p0-e*2+n*d0,p1+e*2+n*d0,p1+e*2+n*60,p0-e*2+n*60]); r=foot.intersection(band); zz=lambda x,y:zf+(zb-zf)*(dist(x,y)-d0)/(depth-d0)
        tilted(st,r,zz,.28,"stad_roof","stad_roof_under","stad_clad_dark")
        for s in np.arange(1.0,L,step):
            q=p0+e*s; l=LineString([q,q+n*80]).intersection(foot)
            if l.is_empty or l.length<depth*.35: continue
            D=max(float((np.array(c)-q)@n) for g in([l] if l.geom_type=="LineString" else l.geoms) for c in g.coords)-.6; bk=q+n*min(D,back)
            top=np.array([*bk,zz(*bk)+1.5]); tube(st,(*bk,APZ),top,.17,"stad_steel",n=8); a=q+n*(d0+.3); tube(st,(*a,zz(*a)-.45),(*bk,zz(*bk)-.62),.14,"stad_steel",n=6); tube(st,top,(*(q+n*(d0+(back-d0)*.4)),zz(*(q+n*(d0+(back-d0)*.4)))),.06,"stad_steel",n=5)
    # north stand: standing terrace in front, seats and a line of glazed boxes behind, full-length roof
    a,b=AW(-58,34.6+1.6),AW(56,34.6+1.6); N=F["N"]; c=np.array(N.minimum_rotated_rectangle.exterior.coords); 
    f0,f1=np.array([-454.7,299.1]),np.array([-350.4,349.2]); fl=LineString([f0-(f1-f0)*.2,f1+(f1-f0)*.2])
    terrace(st,N,fl,8,.55,APZ+.4,.2,base=5.5); terrace(st,N,fl,11,.8,APZ+3.0,.42,seat,base=APZ,d0=4.6)
    e=(f1-f0)/np.linalg.norm(f1-f0); n=np.array([-e[1],e[0]]); wall=N.intersection(Polygon([f0-e*20+n*13.4,f1+e*20+n*13.4,f1+e*20+n*40,f0-e*20+n*40])); st.prism(wall,APZ-6,APZ+11.2,"stad_clad","roof_flat")
    for i in range(24): p=f0+e*(3+i*4.5)+n*13.36; st.quad((*(p+e*3.9),APZ+8.0),(*p,APZ+8.0),(*p,APZ+10.4),(*(p+e*3.9),APZ+10.4),"window")
    roof(N,f0,f1,2.0,APZ+11.9,APZ+11.0,15.0,13.0)
    # rear wall windows of the north stand
    for i in range(22):
        p=f0+e*(4+i*4.9)+n*15.6; l=LineString([p-n*6,p+n*6]).intersection(N)
        if l.is_empty: continue
    # south stand: backs straight on to the big stadium's north stand
    S=F["S"].difference(ol); s0,s1=np.array([-323.1,278.5]),np.array([-416.6,233.5]); fl=LineString([s0-(s1-s0)*.2,s1+(s1-s0)*.2])
    terrace(st,S,fl,6,.55,APZ+.4,.2,base=5.5); terrace(st,S,fl,9,.8,APZ+2.6,.42,seat,base=APZ,d0=3.6); roof(S,s0,s1,1.4,APZ+14.2,APZ+13.7,12.0,10.8)
    # river end: low curved terrace, east end: stepped terrace in front of the four-storey clubhouse block
    Wt=max(polys(F["W"].buffer(-.4).buffer(.4)),key=lambda p:p.area); fl=LineString([(-424,226),(-428.1,232.5),(-430.4,238.5),(-443.1,259.4),(-445.3,264),(-453.4,287.1),(-456.5,297)])
    terrace(st,F["W"],fl,7,.85,APZ+.5,.36,seat,base=5.8,aisle=8)
    st.prism(Wt.buffer(.5,join_style="mitre"),APZ+10.3,APZ+10.65,"stad_clad_dark","stad_roof"); far=Wt.exterior      # its roof stands 11 m up in the laser survey
    for t in np.arange(2,fl.length,6.0):
        a=np.array(fl.interpolate(t).coords[0]); b=np.array(fl.interpolate(t+.5).coords[0]); u=(b-a)/np.linalg.norm(b-a); n=np.array([-u[1],u[0]]); l=LineString([a-n*14,a+n*14]).intersection(Wt)
        if l.is_empty or l.length<3: continue
        g=max(getattr(l,"geoms",[l]),key=lambda q:q.length); c=max((np.array(q) for q in g.coords),key=lambda q:np.hypot(*(q-APC))); c=c+(APC-c)/np.linalg.norm(APC-c)*.7; tube(st,(*c,5.5),(*c,APZ+10.3),.2,"stad_steel",n=8); tube(st,(*c,APZ+7.4),(*(c+(APC-c)/np.linalg.norm(APC-c)*4),APZ+10.3),.12,"stad_steel",n=6)
    E=F["E"]; e0,e1=np.array([-321.5,292.9]),np.array([-343.2,337.6]); d=(e1-e0)/np.linalg.norm(e1-e0); n=np.array([d[1],-d[0]]); fl=LineString([e0-d*12,e1+d*12])
    terrace(st,E,fl,9,.8,APZ+.5,.3,base=6.5); blk=E.intersection(Polygon([e0-d*20+n*7.4,e1+d*20+n*7.4,e1+d*20+n*40,e0-d*20+n*40])); st.prism(blk,6.5,APZ+12.4,"brick_buff"); st.prism(blk.buffer(.35,join_style="mitre"),APZ+12.4,APZ+12.9,"stad_clad","roof_flat")
    p0,p1=e0+n*7.4,e1+n*7.4
    for lv in range(3):
        for i in range(12):
            p=p0+d*(1.6+i*3.7); 
            if not blk.buffer(.3).contains(shapely.Point(*p)) or not blk.buffer(.3).contains(shapely.Point(*(p+d*3))): continue
            z=APZ+3.2+lv*3.1; o=-n*.05; st.quad((*(p+o),z),(*(p+o),z+2.1),(*(p+d*3+o),z+2.1),(*(p+d*3+o),z),"window"); obox(st,p+d*1.5-n*.12,d,n,3.3,.24,z-.14,z,"portland")
    st.finish(col)
    # four corner floodlight poles
    fm=MB("armspark_floodlights")
    for u,v in((-58,-38.5),(58,37.5),(-60,37.5),(59.5,-37.5)):
        p=AW(u,v); g=min(float(ground_z(*p)),APZ); h=APZ+27; tube(fm,(*p,g-1),(*p,h),.32,"stad_galv",.16,n=12); d=APC-p; d/=np.linalg.norm(d); s=np.array([-d[1],d[0]])
        for k in range(3):
            z=h-.3-k*1.1; tube(fm,(*(p-s*2.2+d*.3),z),(*(p+s*2.2+d*.3),z),.06,"stad_galv",n=5)
            for j in range(4): lamp(fm,p+s*(-1.8+j*1.2)+d*.55,z+.05,d,s,.5)
    fm.finish(col)
def lamp(mb,p,z,d,s,r):
    """a floodlight: housing tilted down towards d with a bright glass face"""
    t=math.radians(32); f=np.array([*(d*math.cos(t)),-math.sin(t)]); up=np.array([*(d*math.sin(t)),math.cos(t)]); S=np.array([*s,0]); c=np.array([*p,z])
    F=[c+f*.18+S*a*r+up*b*r*.8 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; B=[c-f*.22+S*a*r*.55+up*b*r*.45 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    out=1 if np.cross(F[1]-F[0],F[2]-F[1])@f>0 else -1
    mb.add(F,[(0,1,2,3)[::out]],"led"); mb.add(F+B,[q[::out] for q in((1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4),(5,4,7,6))],"stad_clad_dark")

def build(col):
    mats(); ol=Outline(); st=stations()
    build_bowl(col,ol,st); build_field(col); build_roof(col,ol,st); build_trusses(col,ol); build_masts(col); build_shell(col,ol); build_gates(col); build_walkway(col); build_apron(col,ol); build_armspark(col)
    import fit; roof=("stadium_roof_fixed","stadium_roof_understeel"); g=dict(g=6.6)                 # heights from the laser survey: (modelled, measured)
    fit.refit(col,[dict(only=("stadium_roof_panels",),pts=[(36,39.6),(47,41.0),(49,41.8),(52,45),(55.6,49)],**g),dict(only=("stadium_trusses",),pts=[(34,36.2),(36.8,40.4),(48.2,46.4)],**g),
        *[dict(id=i,buf=.3,only=roof+("stadium_shell","stadium_frames"),pts=[(0,0),(20,17),(31,19.6),(36,21.4)],**g) for i in("ed036f","06e143")],dict(only=roof+("stadium_shell","stadium_frames"),pts=[(0,0),(24,25),(31,33.2),(34,36.2),(36.8,40.4)],**g),
        dict(id="203c3a",only=("armspark_stands",),pts=[(0,0),(13.3,8.6)]),dict(id="003191",only=("armspark_stands",),pts=[(0,0),(11.5,9.4),(13.2,11.0)])])
