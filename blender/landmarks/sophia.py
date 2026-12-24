"""Sophia Gardens cricket ground (Glamorgan). Field shape, stand outlines and positions come from the Overture/OSM footprints.
Published: Fosters Grandstand 91 m long on one level of about 4,860 seats with a 9 m cantilevered roof of stretched white membrane, scoreboard and
groundstaff building at its end, a second membrane seating cover, a pavilion with balconies. Heights, rakes and floodlight positions are estimates."""
import os, sys
from common import *
import shapely.ops
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from cathays import Fr
from station import words
ID=dict(ncc='7241fb52-cdf4-47de-a843-a6c27db97eb8',members='ce42b703-dde1-41f3-9133-e5ed3bc9583e',pav='26633955-74aa-426d-965a-6c4d28dc7e24',family='4bb0e281-bad8-41e6-8464-1697f4c020e1',
 sa='8cd7096a-d9c2-4f70-b40c-87af70c7ff83',score='d2eb199c-c568-4774-9033-cc1b8dde0573',grand='785745d3-748a-46a8-9b24-321df290e620',croeso='47bd8005-4deb-45f7-917b-ac5b2bc982d6',
 castell='5710eae3-0749-4aa0-9a4e-8a7b0496010a',terrace='7a07cab4-bbd9-4090-8ab6-d0187e268a01')
FIELD='6a9fb662'
FZ=8.25                                                    # outfield level: the laser survey has the grass at 7.7 to 8.6 m
CX=np.array([-930.0,1147.0]); AX=np.array([51.1,56.9])/np.hypot(51.1,56.9); BX=np.array([AX[1],-AX[0]])   # wicket axis: Cathedral Road End (SW) to River Taff End (NE)
def F(a,b): return CX+a*AX+b*BX

def mats():
    mat('oval_a',(92,142,62),.95,0,kind='ground'); mat('oval_b',(72,122,50),.95,0,kind='ground'); mat('oval_sq',(122,152,82),.95,0,kind='ground'); mat('oval_out',(80,124,56),.95,0,kind='ground')
    for n,c in(('wkt_1',(196,182,136)),('wkt_2',(168,170,112)),('wkt_3',(140,158,92)),('wkt_4',(182,176,124))): mat(n,c,.95,0,kind='ground')
    mat('sg_steel',(222,225,226),.42,.1,kind='plain'); mat('sg_galv',(150,154,156),.5,.5,kind='plain'); mat('sg_membrane',(224,224,218),.6,0,kind='plain'); mat('sg_clad',(176,182,186),.45,.3,kind='plain')
    mat('sg_dark',(78,86,96),.5,.2,kind='plain'); mat('sg_void',(30,31,34),.9,0,kind='plain'); mat('sg_led',(250,248,236),.4,0,kind='plain'); mat('sg_screen',(20,24,30),.25,0,kind='plain')
    mat('sg_navy',(36,48,84),.6,0,kind='plain'); mat('sg_ad1',(204,204,200),.6,0,kind='plain'); mat('sg_ad2',(48,96,70),.6,0,kind='plain'); mat('sg_ad3',(150,40,46),.6,0,kind='plain'); mat('sg_roof',(172,178,182),.5,.25,kind='ribs')
    mat('sg_red',(200,36,40),.5,0,kind='plain'); mat('sg_timber',(158,112,76),.75,0,kind='boards'); mat('sg_timber2',(116,96,82),.75,0,kind='boards')
    for n,c in(('sg_seat',(44,74,128)),('sg_seat2',(54,86,140)),('sg_seat_w',(200,200,194)),('sg_seat_g',(56,112,84))): seat_mat(n,c)
def seat_mat(name,rgb):
    import bpy
    if bpy.data.materials.get(name): return
    m=mat(name,rgb,.55,0,kind='plain'); nt=m.node_tree; N=nt.nodes; L=nt.links; b=next(n for n in N if n.type=="BSDF_PRINCIPLED")
    src=b.inputs["Base Color"].links[0].from_socket; g=N.new("ShaderNodeGroup"); g.node_tree=__import__("materials").surf_uv()
    t=N.new("ShaderNodeTexBrick"); t.offset=0; L.new(g.outputs[0],t.inputs["Vector"])
    for k,v in(("Color1",(1,1,1,1)),("Color2",(.78,.78,.78,1)),("Mortar",(.06,.06,.06,1)),("Scale",1),("Mortar Size",.035),("Mortar Smooth",.1),("Brick Width",.48),("Row Height",40)): t.inputs[k].default_value=v
    x=N.new("ShaderNodeVectorMath"); x.operation="MULTIPLY"; L.new(src,x.inputs[0]); L.new(t.outputs["Color"],x.inputs[1]); L.new(x.outputs[0],b.inputs["Base Color"])

# ---- helpers
def tube(mb,p,q,r0,m,r1=None,n=8,caps=False):
    r1=r0 if r1 is None else r1; p=np.array(p,float); q=np.array(q,float); d=q-p; L=np.linalg.norm(d)
    if L<1e-4: return
    d/=L; u=np.cross(d,[0,0,1] if abs(d[2])<.95 else [1,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u)
    c=[math.cos(2*math.pi*i/n)*u+math.sin(2*math.pi*i/n)*w for i in range(n)]; Fc=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    if caps: Fc+=[tuple(range(n))[::-1],tuple(range(n,2*n))]
    mb.add([p+r0*k for k in c]+[q+r1*k for k in c],Fc,m)
def obox(mb,c,ax,ay,lx,ly,z0,z1,m,top=None):
    c=np.asarray(c,float); a=[c+sx*lx/2*ax+sy*ly/2*ay for sx,sy in((-1,-1),(1,-1),(1,1),(-1,1))]
    if ax[0]*ay[1]-ax[1]*ay[0]<0: a=a[::-1]
    V=[(*p,z0) for p in a]+[(*p,z1) for p in a]; mb.add(V,[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)]+[(3,2,1,0)],m); mb.add(V[4:],[(0,1,2,3)],top or m)
def lerp(a,b,t): return np.asarray(a,float)*(1-t)+np.asarray(b,float)*t
class Line:
    """straight wall/front line p0->p1 with the outward normal n pointing at `toward`"""
    def __init__(s,p0,p1,toward):
        s.p0=np.array(p0,float); s.p1=np.array(p1,float); s.L=np.linalg.norm(s.p1-s.p0); s.e=(s.p1-s.p0)/s.L; s.n=np.array([-s.e[1],s.e[0]])
        if (np.array(toward,float)-s.p0)@s.n<0: s.n=-s.n
    def at(s,t,o=0.0): return s.p0+s.e*t+s.n*o
    def quad(s,mb,t0,t1,o0,z0,o1,z1,m):
        """panel between stations t0,t1 from (offset o0,z0) up to (o1,z1), facing outwards"""
        a,b=(t0,t1) if s.e[0]*s.n[1]-s.e[1]*s.n[0]<0 else (t1,t0); mb.quad((*s.at(a,o0),z0),(*s.at(b,o0),z0),(*s.at(b,o1),z1),(*s.at(a,o1),z1),m)
    def box(s,mb,t0,t1,o0,o1,z0,z1,m,top=None): obox(mb,s.at((t0+t1)/2,(o0+o1)/2),s.e,s.n,t1-t0,abs(o1-o0),z0,z1,m,top)
def terrace(mb,foot,front,n,dep,z0,rise,seat=None,aisle=9.0,base=None,d0=0.0,tread="concrete",rail=False,openback=False):
    """stepped rows parallel to a front polyline that overshoots the footprint, clipped to the footprint; returns the top tread level"""
    base=z0-2 if base is None else base; off=lambda d:front.buffer(d,cap_style="flat",join_style="mitre"); rp=foot.representative_point()
    side=1 if front.offset_curve(3).distance(rp)<front.offset_curve(-3).distance(rp) else -1
    slab=[foot.difference(off(d0+k*dep)) if d0+k*dep>0 else foot for k in range(n+1)]; inn=foot.buffer(-.35)
    for k in range(n):
        z=z0+k*rise
        for p in polys(slab[k]):
            if p.area<=.5: continue
            if not openback: mb.walls(p,base if k==0 else z-rise,z,tread); continue
            c=[np.array(v[:2]) for v in shapely.geometry.polygon.orient(p,1.0).exterior.coords]                  # risers only: the back and sides stay open
            for u,v in zip(c,c[1:]):
                if foot.exterior.distance(shapely.Point(*((u+v)/2)))>.05: mb.quad((*u,z-rise),(*v,z-rise),(*v,z),(*u,z),tread)
                elif k==0 and front.distance(shapely.Point(*((u+v)/2)))<d0+.3: mb.quad((*u,base),(*v,base),(*v,z),(*u,z),tread)
        for p in polys(slab[k].difference(slab[k+1]) if k<n-1 else slab[k]):
            if p.area>.05: mb.flat(p,z,tread)
        if not seat: continue
        ln=front.offset_curve(side*(d0+k*dep+dep*.62)).intersection(inn)
        for l in ([ln] if ln.geom_type=="LineString" else list(getattr(ln,"geoms",[]))):
            if l.geom_type!="LineString" or l.length<1: continue
            L=l.length; m=max(1,round(L/aisle))
            for j in range(m):
                a,b=L*j/m+(.6 if j else 0),L*(j+1)/m-(.6 if j<m-1 else 0); s=seat if isinstance(seat,str) else seat(k,j)
                if b-a<.5: continue
                q=np.asarray(shapely.ops.substring(l,a,b).simplify(.03).coords)
                for x,y in zip(q,q[1:]):
                    t=(y-x)/np.linalg.norm(y-x); nb=np.array([-t[1],t[0]])*side; A=lambda p,o,h:(*(p+nb*o),z+h); f=(lambda *v:mb.quad(*v,s)) if side>0 else (lambda *v:mb.quad(*v[::-1],s))
                    f(A(x,-.42,.45),A(y,-.42,.45),A(y,0,.40),A(x,0,.40)); f(A(x,0,.42),A(y,0,.42),A(y,.07,.84),A(x,.07,.84))
                if j<m-1 and k:                                                # half step in each gangway
                    g=l.interpolate(b+.6); g=np.array(g.coords[0]); h=np.array(l.interpolate(min(L,b+.7)).coords[0]); t=(h-g)/np.linalg.norm(h-g); nb=np.array([-t[1],t[0]])*side
                    obox(mb,g-nb*(dep*.62+.15),t,nb,1.1,.3,z-rise,z-rise/2,"render_grey")
    if rail:                                                                   # guard rail along the open back and sides
        top=slab[n-1]
        for p in polys(top):
            a=np.asarray(p.exterior.segmentize(2.2).coords); z=z0+(n-1)*rise
            for x,y in zip(a,a[1:]):
                if front.distance(shapely.Point(*((x+y)/2)))<d0+(n-1)*dep+.2: continue
                tube(mb,(*x,z),(*x,z+1.12),.03,"sg_steel",n=4)
                for h in(.4,.75,1.12): tube(mb,(*x,z+h),(*y,z+h),.025,"sg_steel",n=4)
    return z0+(n-1)*rise
def steelback(mb,ln,ztop,zfr,depth,base,bay=5.6,stairs=(),shop=9.0):
    """open rear of a stand, from photographs: white columns, raking beams under the terracing, splayed struts carrying the top walkway, zig-zag stairs"""
    n=max(1,round(ln.L/bay)); w=ln.L/n; W="sg_steel"; zu=lambda o:ztop-.55+(ztop-zfr)*min(0,o+2.0)/(depth-2.0); A=lambda t,o,z:(*ln.at(t,o),z)
    for i in range(n+1):
        t=i*w; tube(mb,A(t,-.5,base),A(t,-.5,ztop),.17,W,n=8); tube(mb,A(t,-7.5,base),A(t,-7.5,zu(-7.5)),.15,W,n=8); tube(mb,A(t,0,ztop-.35),A(t,-depth+1,zu(-depth+1)),.2,W,n=6)
        tube(mb,A(t,-7.5,base+2.2),A(t,-.5,ztop-3.0),.09,W,n=6); tube(mb,A(t,-.5,ztop-3.4),A(t,1.5,ztop-.3),.1,W,n=6); tube(mb,A(t,-.5,base+4.1),A(t,-7.5,base+4.1),.1,W,n=6)
        if i<n:
            for o,z in((-.5,base+4.1),(-7.5,base+4.1),(-.5,ztop-3.4)): tube(mb,A(t,o,z),A(t+w,o,z),.1,W,n=6)
            if i%4==1: tube(mb,A(t,-.5,base+.2),A(t+w,-.5,base+4),.07,W,n=6); tube(mb,A(t+w,-.5,base+.2),A(t,-.5,base+4),.07,W,n=6)
            for q in range(4): tube(mb,A(t+w*q/4,1.55,ztop-.2),A(t+w*q/4,1.55,ztop+1.1),.03,W,n=4)
    ln.box(mb,0,ln.L,-1.2,1.6,ztop-.3,ztop-.08,"concrete"); ln.box(mb,0,ln.L,1.55,1.68,ztop-.5,ztop+.02,W); [tube(mb,A(0,1.55,ztop+h),A(ln.L,1.55,ztop+h),.03,W,n=5) for h in(.35,.7,1.1)]
    ln.quad(mb,.5,ln.L-.5,-shop,base,-shop,min(zu(-shop)-.2,base+4.0),"sg_navy")
    for i in range(int(ln.L//9)):                                              # kiosks and doors under the seats
        t=3+i*9.0; ln.quad(mb,t,t+4.2,-shop+.06,base+1.0,-shop+.06,base+2.7,"sg_void" if i%2 else "window"); ln.box(mb,t-.1,t+4.3,-shop,-shop+.3,base+2.7,base+3.1,"sg_ad1")
    for t in stairs:
        nf=max(2,round((ztop-base)/2.7)); h=(ztop-base)/nf; l=5.2
        for j in range(nf):
            z=base+j*h; a,b=(t,t+l) if j%2==0 else (t+l,t); o=2.6
            for q in range(13): x=a+(b-a)*(q+.5)/13; ln.box(mb,x-.21,x+.21,o-.7,o+.7,z+h*(q+1)/13-.06,z+h*(q+1)/13,"sg_galv")
            for e in(o-.75,o+.75):
                tube(mb,A(a,e,z),A(b,e,z+h),.1,W,n=5); [tube(mb,A(a,e,z+y),A(b,e,z+h+y),.028,W,n=5) for y in(.45,.8,1.1)]
                for q in range(6): x=a+(b-a)*q/5; tube(mb,A(x,e,z+h*q/5),A(x,e,z+h*q/5+1.1),.025,W,n=4)
            c=b+(1 if b>a else -1)*.8; ln.box(mb,c-.8,c+.8,o-.8,o+.8,z+h-.12,z+h,"sg_galv"); [tube(mb,A(b,e,z+h+1.1),A(c+(c-b),e,z+h+1.1),.028,W,n=4) for e in(o-.8,o+.8)]
        for x in(t-1.5,t+l+1.5): tube(mb,A(x,3.4,base),A(x,3.4,ztop-.1),.1,W,n=6); tube(mb,A(x,1.7,base),A(x,1.7,ztop-.1),.1,W,n=6)
def canopy(mb,ln,bays,front,back,zf,zb,zfoot,rise=.9,scallop=.8):
    """tensile roof on cantilever steel frames. ln: line of the frame feet; front/back: offsets of the two edges; zf/zb their heights"""
    g=6; w=ln.L/bays
    def z(o,f):                                                                # taut barrel between the frames, lifting towards the free edge
        s=(o-back)/(front-back); return zb+(zf-zb)*s**1.25+rise*math.sin(math.pi*f)*(.45+.55*s)
    for b in range(bays):
        G=[[None]*(g+1) for _ in range(g+1)]
        for i in range(g+1):
            for j in range(g+1):
                f=i/g; s=j/g; fr=front-scallop*math.sin(math.pi*f); o=back+(fr-back)*s; G[i][j]=(*ln.at((b+f)*w,o),z(o,f))
        fl=ln.e[0]*ln.n[1]-ln.e[1]*ln.n[0]>0
        for i in range(g):
            for j in range(g):
                q=[G[i][j],G[i+1][j],G[i+1][j+1],G[i][j+1]]; mb.add(q,[(0,1,2,3) if fl else (3,2,1,0)],"sg_membrane")
        for i in range(g): tube(mb,G[i][g],G[i+1][g],.05,"sg_galv",n=5); tube(mb,G[i][0],G[i+1][0],.05,"sg_galv",n=5)
    for b in range(bays+1):
        t=b*w; A=lambda o,h:(*ln.at(t,o),h); arm=[A(o,z(o,0)-.05) for o in np.linspace(back,front,6)]
        for i,(p,q) in enumerate(zip(arm,arm[1:])): tube(mb,p,q,.17-.02*i,"sg_steel",.17-.02*(i+1),n=8)
        tube(mb,A(back+.4,zfoot),A(back+.9,z(back+.9,0)+2.3),.20,"sg_steel",.13,n=10,caps=True)                                   # mast behind the back row
        for o in(front-.6,(front+back)/2+1): tube(mb,A(back+.9,z(back+.9,0)+2.2),A(o,z(o,0)),.045,"sg_galv",n=5)                 # tie rods over the fabric
        tube(mb,A(back+.9,z(back+.9,0)+2.2),A(back-2.4,zfoot+1.0),.045,"sg_galv",n=5); tube(mb,A(back+.6,zfoot+(zb-zfoot)*.45),A(back+3.6,z(back+3.6,0)-.1),.09,"sg_steel",n=6)
def lamp(mb,p,z,d,s,r,tilt=34):
    t=math.radians(tilt); f=np.array([*(d*math.cos(t)),-math.sin(t)]); up=np.array([*(d*math.sin(t)),math.cos(t)]); S=np.array([*s,0]); c=np.array([*p,z])
    A=[c+f*.2+S*a*r+up*b*r*.85 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; B=[c-f*.28+S*a*r*.5+up*b*r*.42 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; o=1 if np.cross(A[1]-A[0],A[2]-A[1])@f>0 else -1
    R=[c+f*.205+S*a*r*.86+up*b*r*.72 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]; mb.add(A,[(0,1,2,3)[::o]],"sg_galv"); mb.add(R,[(0,1,2,3)[::o]],"sg_led"); mb.add(A+B,[q[::o] for q in((1,0,4,5),(2,1,5,6),(3,2,6,7),(0,3,7,4),(5,4,7,6))],"sg_dark")
def glazed(mb,ln,t0,t1,o,z0,z1,bay=1.5,sill=.0,m="window",frame="sg_dark"):
    """curtain wall set back .18 m between projecting mullions"""
    n=max(1,round((t1-t0)/bay)); w=(t1-t0)/n
    if sill: ln.quad(mb,t0,t1,o,z0,o,z0+sill,"sg_clad")
    for i in range(n):
        a=t0+i*w; ln.quad(mb,a+.05,a+w-.05,o-.18,z0+sill,o-.18,z1,m)
    for i in range(n+1): ln.box(mb,t0+i*w-.05,t0+i*w+.05,o-.2,o+.03,z0+sill,z1,frame)
    ln.box(mb,t0,t1,o-.2,o+.05,z1-.02,z1+.12,frame); ln.box(mb,t0,t1,o-.2,o+.05,z0+sill-.06,z0+sill+.06,frame)

# ---- the playing field
def build_field(col):
    mb=MB("sophia_field"); f=max(polys(next(geom_xy(r["geometry"]) for r in table("land_use") if r["id"].startswith(FIELD))),key=lambda p:p.area)
    mb.flat(f.buffer(.2),FZ,"oval_out"); rim=f.buffer(2.6); base=shapely.union_all([building(i)[1] for i in ID.values()]); rim2=rim.difference(f.buffer(.15)).difference(base.buffer(.02))
    mb.flat(rim2,FZ+.02,"paving_dark"); mb.walls(max(polys(rim),key=lambda p:p.area),FZ-1.6,FZ+.02,"concrete")
    rope=f.buffer(-4.2).buffer(-30).buffer(30)
    # mown bands along the wicket axis crossed by a fainter set, giving the usual diamond look
    w=5.4
    for i in range(-15,16):
        s=Polygon([F(-120,i*w),F(-120,(i+1)*w),F(120,(i+1)*w),F(120,i*w)][::-1]).intersection(rope); mb.flat(s,FZ+.02,"oval_a" if i%2 else "oval_b")
    sq=Polygon([F(-13.5,-17),F(-13.5,17),F(13.5,17),F(13.5,-17)][::-1]); mb.flat(sq,FZ+.035,"oval_sq")
    pal=["wkt_3","wkt_2","oval_sq","wkt_4","wkt_3","wkt_1","wkt_3","wkt_2","oval_sq","wkt_3"]
    for i in range(10):
        b=(i-5)*3.2-.0+.1; p=Polygon([F(-10.9,b),F(-10.9,b+3.05),F(10.9,b+3.05),F(10.9,b)][::-1]); mb.flat(p,FZ+.045,pal[i])
    c=(5-5)*3.2+.1+1.52                                                        # the match strip
    for s in(-1,1):
        L=lambda a0,a1,b0,b1:mb.flat(Polygon([F(a0,c+b0),F(a0,c+b1),F(a1,c+b1),F(a1,c+b0)]),FZ+.055,"line_white")
        L(s*10.06-.025,s*10.06+.025,-1.32,1.32); L(s*8.84-.025,s*8.84+.025,-1.83,1.83)
        for k in(-1.32,1.32): L(min(s*8.84,s*11.3),max(s*8.84,s*11.3),k-.025,k+.025)
        for k in(-.095,0,.095): tube(mb,(*F(s*10.06,c+k),FZ),(*F(s*10.06,c+k),FZ+.76),.02,"cedar",n=6,caps=True)
        for k in np.linspace(-90,90,9):                                        # fielding-circle discs
            a=math.radians(k); q=F(s*(10.06+27.4*math.cos(a)),27.4*math.sin(a)+c); mb.frustum(*q,FZ+.02,FZ+.06,.16,.13,"line_white",n=8)
    a=np.asarray(rope.exterior.segmentize(3).coords)
    for p,q in zip(a,a[1:]): tube(mb,(*p,FZ+.12),(*q,FZ+.12),.13,"line_white",n=6)      # padded boundary rope
    mb.finish(col)
    # boundary boards
    bd=MB("sophia_boards"); r=np.asarray(shapely.geometry.polygon.orient(f.buffer(-.9),1.0).exterior.segmentize(6).coords); pal=["sg_navy","sg_ad1","sg_ad2","sg_ad1","sg_navy","sg_ad3","sg_ad1"]
    scr=[F(-66,c),F(67,c)]
    for i,(p,q) in enumerate(zip(r,r[1:])):
        d=(q-p); L=np.linalg.norm(d)
        if L<1 or min(np.linalg.norm((p+q)/2-s) for s in scr)<8: continue
        d/=L; n=np.array([-d[1],d[0]]); p2,q2=p+d*.04,q-d*.04; m=pal[i%7]
        bd.quad((*q2,FZ),(*p2,FZ),(*(p2-n*.12),FZ+.92),(*(q2-n*.12),FZ+.92),m); bd.quad((*p2-n*.3,FZ),(*q2-n*.3,FZ),(*(q2-n*.12),FZ+.92),(*(p2-n*.12),FZ+.92),"sg_dark")
    # white sight screens on wheels at the Cathedral Road and River Taff ends
    l=LineString([F(-140,c),F(140,c)]).intersection(f.buffer(-1.6)); e0,e1=np.array(l.coords[0]),np.array(l.coords[-1])
    for q in(e0,e1):
        n=(CX-q)/np.linalg.norm(CX-q); n=AX*np.sign(n@AX); ln=Line(q-BX*7,q+BX*7,q+n)
        for i in range(4):
            t=i*3.5; ln.box(bd,t+.03,t+3.47,-.06,.06,FZ+.55,FZ+4.9,"white_wood")
            for h in np.arange(.75,4.8,.36): ln.box(bd,t+.03,t+3.47,.06,.085,FZ+h,FZ+h+.03,"sg_ad1")
        for t in(.2,3.5,7,10.5,13.8):
            tube(bd,(*ln.at(t,-.12),FZ+.3),(*ln.at(t,-.12),FZ+4.9),.05,"sg_galv",n=6); tube(bd,(*ln.at(t,-.12),FZ+4.2),(*ln.at(t,-1.5),FZ+.3),.04,"sg_galv",n=5); tube(bd,(*ln.at(t,.3),FZ+.3),(*ln.at(t,-1.6),FZ+.3),.045,"sg_galv",n=5)
            for o in(.25,-1.5): tube(bd,(*ln.at(t-.06,o),FZ+.22),(*ln.at(t+.06,o),FZ+.22),.2,"black_metal",n=10,caps=True)
    bd.finish(col)

def build_open_stands(col):
    mb=MB("sophia_open_stands"); poly=lambda k:max(polys(building(ID[k])[1]),key=lambda p:p.area); mix=lambda k,j:"sg_seat2" if (j*5+k//4)%6==0 else "sg_seat"
    ext=lambda *p:LineString([np.array(p[0])*1.25-np.array(p[1])*.25,*p,np.array(p[-1])*1.25-np.array(p[-2])*.25])
    # Castell Howell Stand
    g=poly("castell"); terrace(mb,g,ext((-935.7,1061.8),(-993.1,1113.0)),14,.82,FZ+1.0,.36,mix,rail=True,base=8)
    # Croeso Stand, fanning round the southern corner
    g=poly("croeso"); zt=terrace(mb,g,ext((-935.7,1061.8),(-915.6,1060.7)),26,.82,FZ+1.0,.36,mix,rail=True,base=8,aisle=8,openback=True)
    ln=Line((-945.6,1033.6),(-906.2,1032.6),(-925,1000)); steelback(mb,ln,zt,FZ+1.0,22.0,8.4,5.6,stairs=(33.5 if ln.at(39)[0]>ln.at(0)[0] else 1.0,)); canopy(mb,Line(ln.at(-1,-1.2),ln.at(30,-1.2),(-930,1147)),5,9.4,.4,zt+5.6,zt+3.6,zt-.3,.7,.8)
    f=Fr(ln.p0,ln.p1); x=lambda t:t; b0=1.0                                    # banners over the gate
    for j,(m,m2,tx) in enumerate((("sg_ad1","sg_red","Croeso."),("sg_navy","sg_red",""),("sg_ad1","sg_red","Welcome."))):
        a,b=b0+j*9.0,b0+(j+1)*9.0-.06; ln.box(mb,a,b,1.70,1.80,zt-.1,zt+1.35,m); ln.box(mb,a,b,1.70,1.80,zt-1.9,zt-.16,m2)
        if tx: words(mb,f,tx,(a+b)/2,zt-1.45,4.6,"sg_led",1.83)
    words(mb,f,"SOPHIA GARDENS",b0+4.5,zt+.4,6.0,"sg_navy",1.83); words(mb,f,"GERDDI SOPHIA",b0+22.5,zt+.4,6.0,"sg_navy",1.83)
    # Members Stand
    g=poly("members"); front=LineString([(-985,1110),(-994.3,1114.1),(-1000.5,1119.9),(-1004.7,1126.1),(-1005.9,1128.0),(-1010.4,1137.7),(-1018,1160)]); terrace(mb,g,front,18,.82,FZ+.9,.36,lambda k,j:"sg_seat_g" if k>13 else mix(k,j),rail=True,base=8,aisle=8)
    # family stand by the pavilion
    g=poly("family"); terrace(mb,g,ext((-960.2,1231.2),(-938.3,1235.4)),13,.82,FZ+.8,.34,mix,rail=True,base=8.6)
    # SA Group Stand: low riverside terraces either side of a taller bank of seats
    P=sorted(polys(building(ID["sa"])[1]),key=lambda p:p.representative_point().x)
    terrace(mb,P[0],LineString([(-950,1235.0),(-937.0,1235.2),(-929.2,1235.1),(-911.6,1221.2),(-900.3,1211.1),(-893,1204)]),5,.82,FZ+.5,.3,mix,aisle=11,rail=True,base=8.6)
    terrace(mb,P[1],ext((-877.4,1188.2),(-899.4,1208.3)),9,.82,FZ+.8,.36,mix,aisle=10,rail=True,base=8.6)
    terrace(mb,P[2],LineString([(-890,1203),(-873.8,1187.4),(-863.0,1177.0),(-857.2,1168.7),(-841.6,1141.8),(-841.2,1134.7),(-850.2,1117.0),(-857,1104)]),5,.82,FZ+.5,.3,mix,aisle=11,rail=True,base=8.6)
    # back of the Croeso and Castell Howell stands: cladding bays with doors to the concourse kiosks
    for k,p0,p1,top in(("castell",(-957.8,1055.6),(-944.0,1042.5),4.9),):
        ln=Line(p0,p1,(-960,1000)); n=max(1,round(ln.L/3.2)); w=ln.L/n
        for i in range(n):
            ln.quad(mb,i*w+.03,(i+1)*w-.03,.5 if k=="croeso" else .06,9.6+2.6,.5 if k=="croeso" else .06,FZ+top,"sg_clad")
            if i%3==1: ln.quad(mb,i*w+.3,(i+1)*w-.3,.52 if k=="croeso" else .08,9.5,.52 if k=="croeso" else .08,12.0,"sg_dark")
    mb.finish(col)

def build_terrace(col):
    """media centre over the Castell Howell Stand, from photographs: a white block carrying the lettering, then a long dark-glazed box under a thin white roof"""
    mb=MB("sophia_media_centre"); g=building(ID["terrace"])[1]; z0=8.2; fr=Line((-1003.4,1101.0),(-957.8,1059.8),(-930,1147)); L=fr.L; D=9.2; f=Fr(fr.p0,fr.p1) if Fr(fr.p0,fr.p1).n@fr.n>0 else Fr(fr.p1,fr.p0); s=1 if f.p@fr.e<f.q@fr.e else -1
    T=lambda t:t if s>0 else L-t                                               # t from the north-west end; the white block stands at the south-east end
    B=lambda a,b,o0,o1,lo,hi,m,top=None:fr.box(mb,a,b,o0,o1,lo,hi,m,top)
    mb.prism(g.buffer(-.25),z0,FZ+5.9,"render_white","roof_flat"); w0=L-13.5
    B(w0,L,-D,.9,FZ+5.0,FZ+12.5,"render_white","roof_flat"); B(1,w0,-D,.4,FZ+5.6,FZ+7.3,"render_white"); B(1.4,w0,-D+.3,-.9,FZ+7.3,FZ+11.7,"sg_dark"); B(1,w0,-D+.2,.2,FZ+7.15,FZ+7.35,"concrete")
    glazed(mb,fr,1.4,w0-.1,-.45,FZ+7.35,FZ+11.5,1.9,0,"window","sg_dark"); glazed(mb,fr,1.4,w0-.1,-.38,FZ+7.35,FZ+8.3,1.9,0,"window","sg_dark"); glazed(mb,fr,2,w0-1,.44,FZ+6.0,FZ+6.8,2.6,0,"window","sg_dark")
    B(-.6,w0+.4,-D-.4,2.6,FZ+11.75,FZ+12.05,"render_white","roof_flat"); n=8
    for i in range(n+1): t=1.2+(w0-1.6)*i/n; tube(mb,(*fr.at(t,.0),FZ+7.3),(*fr.at(t,1.9),FZ+11.8),.07,"sg_steel",n=8)
    c=T((w0+L)/2); words(mb,f,"CANOLFAN Y CYFRYNGAU",c,FZ+10.9,7.6,"sg_dark",.93); words(mb,f,"sophia gardens",c,FZ+9.6,9.2,"sg_navy",.93); words(mb,f,"MEDIA CENTRE",c,FZ+8.6,4.8,"sg_dark",.93)
    bk=Line((-1005.0,1090.0),(-962.5,1050.3),(-1010,1050))
    for k in range(int(bk.L//3.3)):                                             # rear elevation: strip windows and downpipes
        t=1.6+k*3.3
        if t+2.6>bk.L: break
        for lv in(1.1,3.9): bk.box(mb,t,t+2.2,-.27,-.13,FZ+lv-.08,FZ+lv,"portland"); bk.quad(mb,t+.05,t+2.15,-.20,FZ+lv,-.20,FZ+lv+1.35,"window")
        if k%4==2: tube(mb,(*bk.at(t+2.75,-.12),9),(*bk.at(t+2.75,-.12),FZ+5.9),.06,"sg_dark",n=6)
    mb.finish(col)

def build_grandstand(col):
    mb=MB("sophia_grandstand"); g=building(ID["grand"])[1]; f0,f1=(-915.6,1060.7),(-853.4,1116.8); fl=LineString([np.array(f0)*1.3-np.array(f1)*.3,np.array(f1)*1.3-np.array(f0)*.3])
    ln=Line(f0,f1,(-930,1147)); base=8.2; seats=lambda k,j:"sg_seat_w" if k in(12,13) else ("sg_seat2" if (j*5+k//5)%6==0 else "sg_seat")
    top=terrace(mb,g.buffer(-.05),fl,27,.84,FZ+1.1,.385,seats,aisle=10.2,base=base,rail=True,openback=True)
    # vomitories half way up, on alternate gangways
    m=round(ln.L/10.2)
    for i in range(1,8,2):
        t=ln.L*i/m; d=11*.84; z=FZ+1.1+11*.385; ln.box(mb,t-1.25,t+1.25,-d-5.4,-d,z-.4,z+2.35,"concrete"); ln.quad(mb,t-.95,t+.95,-d+.03,z,-d+.03,z+2.1,"sg_void")
        for s in(-1.25,1.13): ln.box(mb,t+s,t+s+.12,-d,-d+2.4,z-1.3,z+1.0,"concrete")
    # open steel rear towards Sport Wales, as photographed
    bk=Line((-896.6,1040.9),(-833.5,1098.7),(-860,1050)); zt=top; steelback(mb,Line(bk.at(.4,-1.2),bk.at(bk.L-.4,-1.2),(-860,1050)),zt,FZ+1.1,23.5,base,6.1,stairs=(14.0,64.0))
    # the 9 m cantilevered membrane roof over the back rows
    r=Line(bk.at(-1.5),bk.at(bk.L+1.5),(-930,1147)); canopy(mb,r,10,10.6,.9,zt+7.4,zt+4.2,zt-.5,1.0,.9)
    # commentary and camera gantry hung centrally under the roof
    c=r.L/2; r.box(mb,c-6,c+6,2.0,4.0,zt+.2,zt+2.7,"sg_clad","sg_dark"); glazed(mb,r,c-5.8,c+5.8,4.2,zt+.9,zt+2.5,1.45)
    mb.finish(col)

def build_scoreboard(col):
    """groundstaff building with the electronic scoreboard above it, facing across the ground"""
    mb=MB("sophia_scoreboard"); g=building(ID["score"])[1]; mb.prism(g,8.4,FZ+3.5,"brick_buff"); mb.prism(g.buffer(.3,join_style="mitre"),FZ+3.5,FZ+3.8,"sg_dark","roof_flat")
    ln=Line((-840.8,1122.0),(-845.7,1112.2),(-930,1147)); 
    for t in(1.0,5.6): ln.quad(mb,t,t+3.4,.04,9.5,.04,12.3,"sg_dark"); ln.box(mb,t-.12,t+3.52,.0,.16,12.3,12.5,"concrete")
    c=ln.at(ln.L/2,-1.6); d=CX-c; d/=np.linalg.norm(d); s=np.array([-d[1],d[0]]); S=Line(c-s*6.2,c+s*6.2,CX); z=FZ+4.4
    for t in(1.6,10.8): S.box(mb,t-.18,t+.18,-1.2,-.8,FZ+3.6,z+6.6,"sg_steel"); tube(mb,(*S.at(t,-1),z+4.5),(*S.at(t,-4.2),FZ+3.8),.09,"sg_steel",n=6)
    S.box(mb,0,12.4,-.75,0,z,z+6.8,"sg_dark"); S.quad(mb,.35,12.05,.03,z+.35,.03,z+6.1,"sg_screen"); S.box(mb,-.1,12.5,-.8,.35,z+6.8,z+6.95,"sg_clad")
    # figures on the board
    import bpy
    def text(body,size,x,zz,m="sg_led"):
        cu=bpy.data.curves.new("t","FONT"); cu.body=body; cu.size=size; cu.resolution_u=2; o=bpy.data.objects.new("t",cu); me=bpy.data.meshes.new_from_object(o); V=[tuple(v.co) for v in me.vertices]; Fc=[tuple(p.vertices) for p in me.polygons]
        bpy.data.objects.remove(o); bpy.data.curves.remove(cu); bpy.data.meshes.remove(me); fl=S.e[0]*S.n[1]-S.e[1]*S.n[0]<0
        mb.add([(*S.at(x+a if fl else S.L-x-a,.05),zz+b) for a,b,_ in V],Fc,m)
    text("GLAMORGAN",1.0,.9,z+4.9); text("247-5",1.9,.9,z+2.9); text("OVERS 43",.8,.9,z+1.7); text("LAST WKT 188",.6,.9,z+.8); text("76*",1.1,8.3,z+3.3); text("31*",1.1,8.3,z+1.9)
    mb.finish(col)

def build_pavilion(col):
    """three-storey pavilion facing south-east over the ground: players' balconies, full-height glazing, oversailing metal roof"""
    mb=MB("sophia_pavilion"); g=building(ID["pav"])[1]; fr=Line((-1015.5,1171.3),(-960.2,1231.2),(-930,1147)); base=8.8; L=fr.L; D=17.5
    front=LineString([fr.at(-20),fr.at(L+20)]); seat=g.intersection(front.buffer(7.2,cap_style="flat")); terrace(mb,seat.buffer(-.02),front,8,.85,FZ+.7,.33,lambda k,j:"sg_seat_g" if j%7==3 else "sg_seat",base=base,aisle=9.5)
    body=g.difference(front.buffer(7.2,cap_style="flat")); body=max(polys(body.buffer(-1.0,join_style="mitre").buffer(1.0,join_style="mitre")),key=lambda p:p.area); mb.prism(body,base,FZ+3.6,"render_white","roof_flat"); up=body.buffer(-.0)
    inner=body.difference(front.buffer(9.4,cap_style="flat")); inner=max(polys(inner),key=lambda p:p.area); mb.prism(inner,FZ+3.6,FZ+10.6,"render_white","roof_flat")
    b0,b1=1.0,L-2.0; w=6.0; n=round((b1-b0)/w); w=(b1-b0)/n; o1,o2=-7.2,-9.4
    glazed(mb,fr,b0,b1,o1+.05,FZ+3.2,FZ+3.55,3.0)
    for lv,z in((1,FZ+3.6),(2,FZ+7.1)):
        glazed(mb,fr,b0+.2,b1-.2,o2+.22,z+.05,z+2.75,1.5,0,"glass"); fr.quad(mb,b0,b1,o2+.24,z+2.85,o2+.24,z+3.5,"sg_clad")
        if lv==2: fr.box(mb,b0,b1,o2-.2,o1+.5,z-.28,z,"concrete")
        q=round((b1-b0)/1.5)
        for i in range(q):                                                     # glass balcony fronts
            a=b0+(b1-b0)*i/q; e=b0+(b1-b0)*(i+1)/q; fr.quad(mb,a+.04,e-.04,o1+.36,z+.05,o1+.36,z+1.0,"glass"); tube(mb,(*fr.at(a,o1+.36),z),(*fr.at(a,o1+.36),z+1.1),.025,"sg_steel",n=4)
        tube(mb,(*fr.at(b0,o1+.36),z+1.1),(*fr.at(b1,o1+.36),z+1.1),.035,"sg_steel",n=6)
    for i in range(n+1): t=b0+i*w; tube(mb,(*fr.at(t,o1+.1),FZ+3.0),(*fr.at(t,o1+.1),FZ+11.0),.13,"sg_steel",n=10)
    # shallow curved roof in three bays with deep eaves over the balconies
    K=12; mean=-D+.5
    for t0,t1,h in((-1.0,L*.30,0.0),(L*.30+.25,L*.70,1.3),(L*.70+.25,L+.2,0.0)):
        zr=lambda s:FZ+11.1+h+1.5*math.sin(math.pi*(.12+.80*s)); of,ob=o1+3.0,-D-9.6
        for k in range(K):
            s0,s1=k/K,(k+1)/K; a,b=of+(ob-of)*s0,of+(ob-of)*s1; P=lambda t,o,z:(*fr.at(t,o),z); q=[P(t0,a,zr(s0)),P(t1,a,zr(s0)),P(t1,b,zr(s1)),P(t0,b,zr(s1))]; u=[(x,y,z-.35) for x,y,z in q]
            fl=np.cross(np.subtract(q[1],q[0]),np.subtract(q[2],q[1]))[2]>0; mb.add(q,[(0,1,2,3) if fl else (3,2,1,0)],"sg_roof"); mb.add(u,[(3,2,1,0) if fl else (0,1,2,3)],"sg_clad")
            for t,sg in((t0,-1),(t1,1)):
                v=[P(t,a,zr(s0)-.45),P(t,b,zr(s1)-.45),P(t,b,zr(s1)+.1),P(t,a,zr(s0)+.1)]; mb.add(v,[(0,1,2,3)],"sg_dark"); mb.add(v,[(3,2,1,0)],"sg_dark")
        for o,s in((of,0),(ob,1)): fr.box(mb,t0,t1,o-.1,o+.1,zr(s)-.42,zr(s)+.12,"sg_dark")
        fr.box(mb,t0+.6,t1-.6,-D-7.5,o2+.1,FZ+10.6,FZ+11.3+h,"sg_clad")
    # rear and end walls: window bays with reveals, entrance canopy facing the car park
    a=np.asarray(shapely.geometry.polygon.orient(inner,1.0).exterior.coords)
    for p,q in zip(a,a[1:]):
        l=np.linalg.norm(q-p); m=(p+q)/2
        if l<3.5 or fr.n@(m-fr.p0)>-10: continue
        W_=Line(p,q,m+np.array([(q-p)[1],-(q-p)[0]])/l); k=int(l//2.9)
        if l>24:                                                               # the entrance front: boarded base, white upper wall with a long glass strip, tall glazed hall, timber sign panel
            f=Fr(p,q); h0,h1=l*.60,l*.78
            for a_,b_ in((0,h0),(h1,l)):
                W_.box(mb,a_+.2,b_-.2,0,.12,base+.2,FZ+3.3,"sg_timber"); W_.box(mb,a_,b_,0,.35,FZ+3.3,FZ+6.4,"render_white"); W_.box(mb,a_,b_,0,.35,FZ+9.3,FZ+10.7,"render_white"); glazed(mb,W_,a_+.3,b_-.3,.33,FZ+6.4,FZ+9.3,1.7,0,"window","sg_dark")
                for i in range(int((b_-a_)//9)): t=a_+2.5+i*9.0; W_.box(mb,t,t+2.4,.1,.16,base+.3,FZ+2.5,"sg_void"); W_.box(mb,t-.3,t-.1,0,.3,base,FZ+3.3,"sg_dark"); W_.box(mb,t+4.2,t+6.0,.34,.38,FZ+4.4,FZ+5.0,"sg_dark")
            glazed(mb,W_,h0+.8,h1-.8,.55,base+.3,FZ+10.6,1.9,0,"window","sg_steel"); [W_.box(mb,h0+.8,h1-.8,.45,.66,z,z+.12,"sg_steel") for z in(FZ+2.2,FZ+4.9,FZ+7.6)]; [W_.box(mb,x-.5,x+.5,0,.9,base,FZ+11.3,"render_white") for x in(h0+.4,h1-.4)]
            t=h0-13; W_.box(mb,t,t+10.5,.3,.7,FZ+3.0,FZ+6.9,"sg_timber2"); c=t+5.25 if f.d@W_.e>0 else l-t-5.25; words(mb,f,"SOPHIA",c,FZ+5.1,5.0,"sg_led",.72); words(mb,f,"GARDENS",c,FZ+3.8,6.2,"sg_led",.72); continue
        for i in range(k):
            t=(l-k*2.9)/2+i*2.9+.6
            for z in(FZ+.8,FZ+4.3,FZ+7.8): W_.quad(mb,t,t+1.7,.03,z,.03,z+1.6,"window"); W_.box(mb,t-.1,t+1.8,0,.14,z-.1,z,"sg_dark"); W_.box(mb,t-.1,t+1.8,0,.12,z+1.6,z+1.7,"sg_dark"); [W_.box(mb,t+x,t+x+.07,0,.1,z,z+1.6,"sg_dark") for x in(-.05,.82,1.68)]
    c=fr.at(L*.42,-29.2); obox(mb,c,fr.e,fr.n,11,4.6,FZ+3.4,FZ+3.7,"sg_clad","sg_roof")
    for s in(-4.8,0,4.8): tube(mb,(*(c+fr.e*s-fr.n*1.9),9),(*(c+fr.e*s-fr.n*1.9),FZ+3.4),.1,"sg_steel",n=8)
    # flagpoles
    for t in(3,L/2,L-4): p=fr.at(t,-12.5); tube(mb,(*p,FZ+10),(*p,FZ+18.5),.06,"sg_ad1",.03,n=6); v=[(*p,FZ+18.3),(*(p+BX*1.9),FZ+18.0),(*(p+BX*1.9),FZ+16.9),(*p,FZ+17.1)]; mb.add(v,[(0,1,2,3)],"sg_navy"); mb.add(v,[(3,2,1,0)],"sg_navy")
    mb.finish(col)

def build_indoor(col):
    """National Cricket Centre: long clear-span indoor school with a shallow barrel roof and a glazed gallery to the ground"""
    mb=MB("sophia_cricket_centre"); g=building(ID["ncc"])[1]; cx,cy,L,Wd,rot=obb(g); base=8.6; core=Polygon([(-1013.4,1145.4),(-1034.6,1195.7),(-1061.4,1183.3),(-1041.0,1132.3)]) 
    mb.prism(g,base,FZ+4.0,"brick_buff","roof_flat"); a=np.array([-1013.6,1146.0]); b=np.array([-1035.0,1194.9]); ln=Line(a,b,(-930,1147)); e,n=ln.e,ln.n; Lm=ln.L; w=25.5; K=14
    in_=lambda t,o:ln.at(t,o); zr=lambda s:FZ+6.6+2.9*math.sin(math.pi*s)
    mb.prism(Polygon([in_(0,-.3),in_(Lm,-.3),in_(Lm,-w),in_(0,-w)]),FZ+3.9,FZ+6.6,"sg_clad")
    for k in range(K):
        s0,s1=k/K,(k+1)/K; q=[(*in_(-.5,.3-(w+.6)*s0),zr(s0)),(*in_(Lm+.5,.3-(w+.6)*s0),zr(s0)),(*in_(Lm+.5,.3-(w+.6)*s1),zr(s1)),(*in_(-.5,.3-(w+.6)*s1),zr(s1))]; fl=np.cross(np.subtract(q[1],q[0]),np.subtract(q[2],q[1]))[2]>0
        mb.add(q,[(0,1,2,3) if fl else (3,2,1,0)],"sg_roof")
        for i in range(7):                                                     # rooflight strips
            t=4+i*(Lm-8)/6
            if 3<=k<=10: v=[(*in_(t-.8,.3-(w+.6)*s0),zr(s0)+.06),(*in_(t+.8,.3-(w+.6)*s0),zr(s0)+.06),(*in_(t+.8,.3-(w+.6)*s1),zr(s1)+.06),(*in_(t-.8,.3-(w+.6)*s1),zr(s1)+.06)]; mb.add(v,[(0,1,2,3) if fl else (3,2,1,0)],"sg_membrane")
        for t,sg in((-.45,-1),(Lm+.45,1)):
            v=[(*in_(t,.3-(w+.6)*s0),FZ+6.5),(*in_(t,.3-(w+.6)*s1),FZ+6.5),(*in_(t,.3-(w+.6)*s1),zr(s1)),(*in_(t,.3-(w+.6)*s0),zr(s0))]; mb.add(v,[(0,1,2,3)],"sg_clad"); mb.add(v,[(3,2,1,0)],"sg_clad")
    for o in(.35,-w-.35): ln.box(mb,-.5,Lm+.5,o-.12,o+.12,FZ+6.4,FZ+6.65,"sg_dark")
    glazed(mb,ln,2,Lm-2,.12,FZ+.4,FZ+3.0,1.8,.3); glazed(mb,ln,2,Lm-2,.0,FZ+4.4,FZ+6.0,2.4)
    ln.box(mb,1.5,Lm-1.5,.0,1.7,FZ+3.7,FZ+3.95,"concrete"); [tube(mb,(*ln.at(t,1.6),9),(*ln.at(t,1.6),FZ+3.7),.09,"sg_steel",n=8) for t in np.linspace(2,Lm-2,9)]
    q=round((Lm-3)/1.5)
    for i in range(q): t=1.5+(Lm-3)*i/q; ln.quad(mb,t+.04,t+1.46,1.65,FZ+4.0,1.65,FZ+4.95,"glass"); tube(mb,(*ln.at(t,1.65),FZ+3.95),(*ln.at(t,1.65),FZ+5.05),.025,"sg_steel",n=4)
    tube(mb,(*ln.at(1.5,1.65),FZ+5.05),(*ln.at(Lm-1.5,1.65),FZ+5.05),.035,"sg_steel",n=6)
    W2=Line((-1062.0,1186.0),(-1045.0,1142.0),(-1100,1150)); [ (W2.quad(mb,t,t+1.6,.05,FZ+1.0,.05,FZ+2.6,"window"),W2.box(mb,t-.1,t+1.7,0,.18,FZ+.88,FZ+1.0,"portland")) for t in np.arange(2,W2.L-3,3.4)]
    mb.finish(col)

LIGHTS=[(-1031.5,1099.5),(-985.5,1262.5),(-893.0,1241.5),(-833.5,1177.0),(-823.5,1092.5),(-925.5,1021.5)]
def build_lights(col):
    """six tapered steel masts, 48 m to the top of the head frame, each with a raked frame of lamps, ladder and platform"""
    mb=MB("sophia_floodlights"); H=45.0
    for x,y in LIGHTS:
        p=np.array([x,y]); g=float(ground_z(x,y)); d=CX-p; d/=np.linalg.norm(d); s=np.array([-d[1],d[0]]); Z=[0,11,22,33,H]; R=[.62,.52,.43,.34,.27]
        obox(mb,p,d,s,2.6,2.6,g-1,g+.5,"concrete")
        for a,b,r0,r1 in zip(Z,Z[1:],R,R[1:]): tube(mb,(*p,g+a),(*p,g+b),r0,"sg_galv",r1,n=16); tube(mb,(*p,g+b-.25),(*p,g+b+.05),r1+.09,"sg_galv",n=16,caps=True)
        for k in(-.18,.18): tube(mb,(*(p-d*.75+s*k),g+3),(*(p-d*.45+s*k),g+H),.022,"sg_galv",n=4)
        for h in np.arange(3,H,1.5): f=(h-3)/(H-3); q=p-d*(.75-.3*f); tube(mb,(*(q-s*.18),g+h),(*(q+s*.18),g+h),.015,"sg_galv",n=3)
        top=g+H; tl=math.radians(18); up=np.array([*(-d*math.sin(tl)),math.cos(tl)]); c=np.array([*(p+d*.7),top-1.6]); S=np.array([*s,0]); w=3.6; rows=6; cols=9; hh=6.2
        Q=lambda a,b:c+S*a+up*b
        for a in(-w,-w/3,w/3,w): tube(mb,Q(a,-.2),Q(a,hh),.07,"sg_galv",n=6)
        for r in range(rows+1): tube(mb,Q(-w,r*hh/rows),Q(w,r*hh/rows),.06,"sg_galv",n=6)
        for a in(-w*.6,w*.6): tube(mb,(*p,top-.3),Q(a,hh*.75),.08,"sg_galv",n=6); tube(mb,(*p,top-2.6),Q(a,.2),.08,"sg_galv",n=6)
        for r in range(rows):
            for k in range(cols): q=Q(-w+.4+k*(2*w-.8)/(cols-1),(r+.45)*hh/rows)+np.array([*(d*.32),0]); lamp(mb,q[:2],q[2],d,s,.33)
        obox(mb,p-d*.2,d,s,1.9,2.6,top-2.95,top-2.85,"sg_dark")
        for a,b in(((-1.1,-1.3),(-1.1,1.3)),((-1.1,-1.3),(.7,-1.3)),((-1.1,1.3),(.7,1.3))): [tube(mb,(*(p+d*a[0]+s*a[1]),top-2.85+h),(*(p+d*b[0]+s*b[1]),top-2.85+h),.025,"sg_galv",n=4) for h in(.55,1.1)]
        tube(mb,(*(p-d*.1),top),(*(p-d*.1),top+6.0),.03,"sg_galv",.01,n=4); obox(mb,p-d*1.1,d,s,.5,.9,g+.5,g+2.1,"sg_dark")
    mb.finish(col)

def build_paths(col):
    """tarmac concourse behind the stands"""
    mb=MB("sophia_concourse"); f=max(polys(next(geom_xy(r["geometry"]) for r in table("land_use") if r["id"].startswith(FIELD))),key=lambda p:p.area)
    b=shapely.union_all([building(i)[1] for i in ID.values()]); g=shapely.union_all([f,b]).buffer(7,join_style="mitre",mitre_limit=2).buffer(9).buffer(-11); others=[p.buffer(.3) for r,p in buildings_near(CX[0],CX[1],170) if r["id"] not in ID.values()]
    g=g.difference(shapely.union_all([f.buffer(2.5),*others])); g=max(polys(g),key=lambda p:p.area).simplify(.15); mb.drape(g,.42,"asphalt_light",14); mb.finish(col)

def build(col):
    mats(); build_field(col); build_open_stands(col); build_terrace(col); build_grandstand(col); build_scoreboard(col); build_pavilion(col); build_indoor(col); build_lights(col); build_paths(col)
    import fit; fit.refit(col,[dict(id="7241fb",pts=[(0,0),(7.8,9.9),(9.1,11.4)]),dict(id="7a07ca",pts=[(0,0),(4,4),(12.3,17.1),(12.7,17.4)]),dict(id="ce42b7",pts=[(0,0),(3,3),(6.2,8.6),(6.9,10.2)]),dict(id="266339",pts=[(0,0),(12.1,13.1),(13.5,14.0)])])      # heights from the laser survey
