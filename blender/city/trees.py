"""Cardiff's trees, hedges, street lamps, people and moored boats, as linked instances.
One vertex-only mesh per prototype carries the positions (+ 'scale', 'rot' point attributes); a Geometry Nodes modifier puts the
prototype on every vertex. The prototypes are real objects that live only in the node groups, so the file stays small.
Everything is seeded and random numbers belong to grid cells or map points, so a crop gives the same trees as the full build."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from collections import defaultdict
from scipy.spatial import cKDTree

# ======================================================================= materials
LEAF={  # muted summer foliage, sRGB
 "oak":(92,106,54),"sycamore":(98,114,58),"lime":(100,114,58),"plane":(104,116,66),"copper":(84,54,50),"birch":(108,120,68),"poplar":(94,112,60),
 "pine":(70,88,60),"cypress":(72,92,54),"willow":(118,128,76),"cherry":(104,116,62),"shrub":(88,106,56),"hedge":(80,100,50)}
BARK={"bark":(96,88,76),"bark_plane":(150,144,124),"bark_birch":(200,196,186),"bark_pine":(116,96,82)}
def leafmat(sp):
    """foliage: common's 'leaf' texture (varies on Object Info > Random) + a different tone per leaf spray + light coming through the leaves"""
    import bpy
    n="foliage_"+sp; m=bpy.data.materials.get(n)
    if m: return m
    m=mat(n,LEAF[sp],.62,0.0,kind="leaf"); nt=m.node_tree; N=nt.nodes; L=nt.links; b=next(x for x in N if x.type=="BSDF_PRINCIPLED"); src=b.inputs["Base Color"].links[0].from_socket
    for x in N:                                                      # leaf sprays are already geometry: keep only a trace of bump
        if x.type=="BUMP": x.inputs["Strength"].default_value=.25
    geo=N.new("ShaderNodeNewGeometry"); inf=N.new("ShaderNodeObjectInfo"); mr=N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value=.62; mr.inputs["To Max"].default_value=1.38; L.new(geo.outputs["Random Per Island"],mr.inputs["Value"])
    fr=N.new("ShaderNodeMath"); fr.operation="MULTIPLY_ADD"; fr.inputs[1].default_value=9.73; fr.inputs[2].default_value=0; L.new(inf.outputs["Random"],fr.inputs[0]); fc=N.new("ShaderNodeMath"); fc.operation="FRACT"; L.new(fr.outputs[0],fc.inputs[0])
    m2=N.new("ShaderNodeMapRange"); m2.inputs["To Min"].default_value=.74; m2.inputs["To Max"].default_value=1.22; L.new(fc.outputs[0],m2.inputs["Value"])
    mu=N.new("ShaderNodeMath"); mu.operation="MULTIPLY"; L.new(mr.outputs[0],mu.inputs[0]); L.new(m2.outputs[0],mu.inputs[1])
    h=N.new("ShaderNodeHueSaturation"); L.new(src,h.inputs["Color"]); L.new(mu.outputs[0],h.inputs["Value"]); L.new(h.outputs[0],b.inputs["Base Color"])
    tr=N.new("ShaderNodeBsdfTranslucent"); tint=N.new("ShaderNodeVectorMath"); tint.operation="MULTIPLY"; tint.inputs[1].default_value=(1.5,1.6,.7); L.new(h.outputs[0],tint.inputs[0]); L.new(tint.outputs[0],tr.inputs["Color"])
    mx=N.new("ShaderNodeMixShader"); mx.inputs[0].default_value=.3; out=next(x for x in N if x.type=="OUTPUT_MATERIAL"); L.new(b.outputs[0],mx.inputs[1]); L.new(tr.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs["Surface"])
    return m
def rampmat(name,cols,rough=.8,seed=1.0):
    """one flat colour per instance, picked from a list by Object Info > Random (clothes, skin, hulls)"""
    import bpy
    m=bpy.data.materials.get(name)
    if m: return m
    m=mat(name,cols[0],rough); N=m.node_tree.nodes; L=m.node_tree.links; b=next(x for x in N if x.type=="BSDF_PRINCIPLED"); inf=N.new("ShaderNodeObjectInfo"); a=N.new("ShaderNodeMath"); a.operation="MULTIPLY"; a.inputs[1].default_value=seed
    f=N.new("ShaderNodeMath"); f.operation="FRACT"; r=N.new("ShaderNodeValToRGB"); r.color_ramp.interpolation="CONSTANT"; L.new(inf.outputs["Random"],a.inputs[0]); L.new(a.outputs[0],f.inputs[0]); L.new(f.outputs[0],r.inputs[0]); L.new(r.outputs[0],b.inputs["Base Color"])
    for i,c in enumerate(cols):
        e=r.color_ramp.elements[i] if i<2 else r.color_ramp.elements.new(i/len(cols)); e.position=i/len(cols); e.color=(*[srgb(v) for v in c],1)
    return m

# ======================================================================= tree prototypes
class Tree:
    """trunk + branching skeleton that reaches every leaf cluster + clusters of folded leaf sprays with crown-shaped normals"""
    def __init__(s,name,sp,bark,seed,far=False):
        s.name=name; s.sp=sp; s.bark=bark; s.r=np.random.default_rng(seed); s.far=far; s.V=[]; s.N=[]; s.F=[]; s.M=[]; s.n=0
    def put(s,V,F,N,m): V=np.asarray(V,float); s.V.append(V); s.N.append(np.asarray(N,float)); s.F.append(np.asarray(F)+s.n); s.M+=[m]*len(F); s.n+=len(V)
    def tube(s,p,q,r0,r1,n):
        d=q-p; l=np.linalg.norm(d)
        if l<1e-4: return
        d=d/l; u=np.cross(d,[0,0,1.] if abs(d[2])<.9 else [1.,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u); a=2*np.pi*np.arange(n)/n; k=np.cos(a)[:,None]*u+np.sin(a)[:,None]*w
        i=np.arange(n); j=(i+1)%n; s.put(np.vstack([p-d*r0*.3+k*r0,q+k*r1]),np.vstack([np.c_[i,j,j+n],np.c_[i,j+n,i+n]]),np.vstack([k,k]),0)
    def points(s,lobes,n,shell=.55,inner=.16):
        """leaf-cluster centres: best-candidate (evenly spaced) points in the outer part of a union of ellipsoid lobes"""
        L=np.array([l if len(l)==5 else (*l,l[3]) for l in lobes],float); c=L[:,:3]; q=L[:,3:][:,[0,0,1]]; w=q.prod(1)**(2/3); C=[]
        while sum(map(len,C))<n*14:
            i=s.r.choice(len(L),4000,p=w/w.sum()); d=s.r.normal(size=(4000,3)); d/=np.linalg.norm(d,axis=1)[:,None]; t=s.r.uniform(shell**3,1,4000)**(1/3); p=c[i]+d*q[i]*t[:,None]
            e=np.sqrt((((p[:,None]-c)/q)**2).sum(2)); deep=(e<shell*.9).any(1); C.append(p[~deep|(s.r.random(4000)<inner)])
        C=np.vstack(C); got=[C[0]]; dist=np.linalg.norm(C-C[0],axis=1)
        for _ in range(n-1): i=int(np.argmax(dist)); got.append(C[i]); dist=np.minimum(dist,np.linalg.norm(C-C[i],axis=1))
        return np.array(got)
    def grow(s,cl,trunk_h,r_base,leader=0.0,tip=.028,rise=.5,lean=.25,flare=1.5):
        """skeleton: every cluster joins the nearest suitable branch node; radii follow the pipe model"""
        H=leader or trunk_h; k=max(3,int(H/.8)); wob=s.r.normal(0,lean*.5,(k+1,2)); wob[0]=0; w=np.cumsum(wob*.35,axis=0)
        P=[np.array([w[i,0],w[i,1],H*i/k]) for i in range(k+1)]; par=[-1]+list(range(k)); path=[H*i/k for i in range(k+1)]; ok=[p[2]>=trunk_h*.9 for p in P]; root=k+1; ends=[]
        order=np.argsort(np.linalg.norm(cl[:,:2],axis=1)+(0 if leader else .35)*np.abs(cl[:,2]-trunk_h))
        for c in cl[order]:
            A=np.array(P); d=np.linalg.norm(A-c,axis=1); h=np.linalg.norm(A[:,:2]-c[:2],axis=1); cost=d+.22*np.array(path)+1.6*np.maximum(0,A[:,2]-c[2]+rise*h*.55)+1e3*~np.array(ok); j=int(np.argmin(cost))
            m=max(1,int(d[j]/1.5)); a=A[j]; pr=j
            for i in range(1,m+1):
                t=i/m; q=a*(1-t)+c*t; q=q+np.array([0,0,-.16*d[j]*math.sin(math.pi*t)*rise])+(s.r.normal(0,.05*d[j]/m+.03,3) if i<m else 0); P.append(q); par.append(pr); ok.append(True); path.append(path[pr]+np.linalg.norm(q-P[pr])); pr=len(P)-1
            ends.append(pr)
        load=np.zeros(len(P))
        for e in ends:
            while e>=0: load[e]+=1; e=par[e]
        rad=tip*np.maximum(load,1)**(1/2.15); sc=r_base/max(rad[1],1e-6); rad=np.maximum(np.where(load>1,rad*sc,tip),tip*.8)
        for i in range(1,len(P)):
            j=par[i]
            if s.far and i>=root and load[i]<3: continue
            r1=rad[i]; r0=min(rad[j],r1*1.35) if i>=root else rad[j]
            if i==1: s.tube(P[0]-[0,0,.5],P[0]+[0,0,.45],r_base*flare*1.1,r_base*1.08,5 if s.far else 8); s.tube(P[0]+[0,0,.4],P[1],r_base*1.08,r1,5 if s.far else 8)
            else: s.tube(P[j],P[i],r0,r1,(8 if r1>.16 else 5 if r1>.07 else 3) if not s.far else (5 if r1>.16 else 3))
    def leaves(s,cl,rc,per,size,flat=.75,up=.45,droop=.25,aspect=.62,center=None,soft=.55):
        """per = folded leaf sprays (2 triangles each) per cluster of radius rc; size = spray length"""
        if s.far: k=max(2,round(per/14)); size=size*math.sqrt(per/k)*.8; per=k
        n=len(cl)*per; rc=np.repeat(np.broadcast_to(rc,len(cl)),per)*s.r.uniform(.8,1.15,n); c=np.repeat(cl,per,0); o=s.r.normal(size=(n,3)); o/=np.linalg.norm(o,axis=1)[:,None]
        p=c+o*rc[:,None]*np.array([1,1,flat])*s.r.uniform(.25,1,n)[:,None]**.5; ctr=np.array(center if center is not None else [*cl[:,:2].mean(0),cl[:,2].min()*.6+cl[:,2].mean()*.4])
        out=p-ctr; out/=np.linalg.norm(out,axis=1)[:,None]; U=lambda a:a/np.linalg.norm(a,axis=1)[:,None]; z=np.array([0,0,1.])
        g=U(.55*o+.5*out+up*z+s.r.normal(0,.42,(n,3))); sh=U(soft*(.55*o+.7*out+.35*z)+(1-soft)*g)     # card facing / shading normal
        a=s.r.normal(size=(n,3))+out*.5-z*droop*2; a=U(a-(a*g).sum(1)[:,None]*g); b=np.cross(g,a); L=size*s.r.uniform(.65,1.35,n)[:,None]; W=L*aspect*s.r.uniform(.75,1.25,n)[:,None]
        V=np.stack([p-a*L*.5,p+b*W*.5-a*L*s.r.uniform(-.1,.15,(n,1))+g*L*.1,p+a*L*.5-g*L*.06,p-b*W*.5-a*L*s.r.uniform(-.1,.15,(n,1))+g*L*.1],1).reshape(-1,3)
        i=np.arange(n)*4; s.put(V,np.vstack([np.c_[i,i+2,i+1],np.c_[i,i+3,i+2]]),np.repeat(sh,4,0),1)
    def strands(s,cl,per,size,lo,hi,out=.5):
        """willow curtains: strings of narrow leaves hanging from each cluster"""
        per=max(1,per//5) if s.far else per; g=[]; m=3 if s.far else 9; size=size*(2.1 if s.far else 1)
        for c in cl:
            for _ in range(per):
                a=s.r.uniform(0,2*np.pi); q=c+np.array([math.cos(a),math.sin(a),0])*s.r.uniform(.2,1.1); ln=min(s.r.uniform(lo,hi),q[2]-.8); d=np.r_[c[:2]/(np.linalg.norm(c[:2])+1e-6)*out,0]
                for t in np.linspace(.05,1,m): g.append(q+d*math.sin(t*1.5)*.7-np.array([0,0,ln*t]))
        P=np.array(g); n=len(P); h=np.c_[P[:,:2],np.full(n,1.2)]; h/=np.linalg.norm(h,axis=1)[:,None]; t=np.c_[-h[:,1],h[:,0],np.zeros(n)]; t/=np.linalg.norm(t,axis=1)[:,None]; ang=s.r.uniform(-.8,.8,n)[:,None]
        b=t*np.cos(ang)+np.c_[h[:,:2],np.zeros(n)]*np.sin(ang); L=size*s.r.uniform(.7,1.3,n)[:,None]; W=L*.42; z=np.array([0,0,1.]); f=np.cross(b,-z)
        V=np.stack([P+z*L*.5,P+b*W*.5+f*W*.2,P-z*L*.5,P-b*W*.5+f*W*.2],1).reshape(-1,3); i=np.arange(n)*4; s.put(V,np.vstack([np.c_[i,i+2,i+1],np.c_[i,i+3,i+2]]),np.repeat(h,4,0),1)
    def done(s):
        import bpy
        V=np.vstack(s.V); F=np.vstack(s.F).astype(int); N=np.vstack(s.N); me=bpy.data.meshes.new("proto_"+s.name); me.vertices.add(len(V)); me.vertices.foreach_set("co",V.astype("f4").ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index",F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set("loop_start",np.arange(len(F))*3)
        me.materials.append(mat(s.bark,BARK[s.bark],.95,0.0,kind="render")); me.materials.append(leafmat(s.sp)); me.polygons.foreach_set("material_index",s.M); me.polygons.foreach_set("use_smooth",[True]*len(F))
        me.update(calc_edges=True); me.normals_split_custom_set_from_vertices(N/np.linalg.norm(N,axis=1)[:,None]); return bpy.data.objects.new("proto_"+s.name,me)
def rlobes(r,n,R,z,q,qz=None,jr=.2,jz=.1,a0=0.0):
    out=[]
    for i in range(n): a=a0+2*math.pi*i/n+r.uniform(-.3,.3); d=R*r.uniform(1-jr,1+jr); k=q*r.uniform(.82,1.16); out.append((d*math.cos(a),d*math.sin(a),z*r.uniform(1-jz,1+jz),k,k*(qz or q)/q))
    return out
def oak(far):            # broad spreading oak, 15 x 16 m
    t=Tree("oak"+far*"_far","oak","bark",11,far); L=rlobes(t.r,7,5.0,6.8,2.7,2.0)+rlobes(t.r,4,2.8,10.6,2.9,2.3,a0=.4)+[(.6,-.4,12.6,2.4,2.0)]; c=t.points(L,92); t.grow(c,3.2,.42,rise=.45); t.leaves(c,1.32,88,.40,aspect=.72); return t.done()
def sycamore(far):       # dense irregular dome (sycamore, chestnut, ash), 17 x 13 m
    t=Tree("sycamore"+far*"_far","sycamore","bark",23,far); L=rlobes(t.r,6,3.7,6.6,2.6,2.4)+rlobes(t.r,5,3.1,10.4,2.6,2.4,a0=.5)+rlobes(t.r,3,1.5,13.6,2.1,2.0); c=t.points(L,94); t.grow(c,3.6,.42,leader=9,rise=.7); t.leaves(c,1.32,88,.39,aspect=.72); return t.done()
def lime(far):           # tall ovate lime / elm, 19 x 10 m
    t=Tree("lime"+far*"_far","lime","bark",31,far); L=rlobes(t.r,5,2.7,6.0,2.1,2.2)+rlobes(t.r,5,2.7,10.0,2.2,2.5,a0=.6)+rlobes(t.r,3,1.6,13.8,1.9,2.2)+[(.1,.2,16.6,1.3,1.9)]; c=t.points(L,96); t.grow(c,3.4,.36,leader=14,rise=.8); t.leaves(c,1.12,84,.335,aspect=.72); return t.done()
def plane(far):          # London plane: pale trunk, high open crown on big limbs, 21 x 17 m
    t=Tree("plane"+far*"_far","plane","bark_plane",47,far); L=rlobes(t.r,6,5.4,10.6,2.8,2.1)+rlobes(t.r,5,3.8,14.6,2.8,2.3,a0=.5)+rlobes(t.r,2,1.4,18,2.4,2.0); c=t.points(L,92,shell=.5); t.grow(c,5.2,.38,rise=.75); t.leaves(c,1.42,88,.42,aspect=.74); return t.done()
def copper(far):         # copper beech, 16 x 14 m
    t=Tree("copper"+far*"_far","copper","bark",53,far); L=rlobes(t.r,6,4.2,5.6,2.6,2.3)+rlobes(t.r,5,3.0,9.8,2.7,2.4,a0=.5)+[(.2,0,13.2,2.2,2.3)]; c=t.points(L,92); t.grow(c,2.4,.44,rise=.6); t.leaves(c,1.32,88,.38,aspect=.72); return t.done()
def birch(far):          # silver birch: white stem, thin weeping crown, 14 x 7 m
    t=Tree("birch"+far*"_far","birch","bark_birch",61,far); L=rlobes(t.r,4,1.7,5.2,1.5,1.7)+rlobes(t.r,4,1.6,8.2,1.4,1.8,a0=.7)+[(.2,.1,11.4,1.0,2.1)]; c=t.points(L,76,shell=.3); t.grow(c,2.4,.16,leader=12.6,rise=.9,tip=.018); t.leaves(c,.82,74,.225,flat=1.25,droop=.8); return t.done()
def poplar(far):         # Lombardy poplar, 22 x 4.5 m
    t=Tree("poplar"+far*"_far","poplar","bark",71,far); L=[(t.r.uniform(-.3,.3),t.r.uniform(-.3,.3),z,q,2.3) for z,q in((3.6,1.2),(6.4,1.65),(9.4,1.8),(12.4,1.7),(15.4,1.4),(18.2,1.0),(20,.6))]; c=t.points(L,104,shell=.35); t.grow(c,1.6,.36,leader=20.5,rise=1.6); t.leaves(c,.78,66,.31,flat=1.7,droop=-.7,aspect=.7); return t.done()
def pine(far):           # Scots / Corsican pine: bare stem, flat separate plates of foliage, 18 x 9 m
    t=Tree("pine"+far*"_far","pine","bark_pine",83,far); L=rlobes(t.r,3,3.0,9.4,1.6,.8)+rlobes(t.r,4,2.8,12.2,1.7,.85,a0=.8)+rlobes(t.r,3,1.8,14.8,1.6,.9,a0=.2)+[(.3,.1,16.8,1.4,.9)]; c=t.points(L,84,shell=.2); t.grow(c,8.4,.23,leader=16,rise=.35,tip=.02); t.leaves(c,.92,88,.27,flat=.5,up=.8,droop=-.3,aspect=.42); return t.done()
def cypress(far):        # dense cone (cypress, fir, leylandii), 15 x 5.4 m
    t=Tree("cypress"+far*"_far","cypress","bark",97,far); r=t.r; n=130; z=np.linspace(.03,1,n)**1.1; R=2.5*(1-z)**.75*r.uniform(.72,1.1,n)*np.minimum(1,z*9+.6); a=np.arange(n)*2.39996+r.uniform(-.3,.3,n); c=np.c_[R*np.cos(a),R*np.sin(a),.9+z*13.4]; t.grow(c[::3],.8,.24,leader=13.6,rise=.1); t.leaves(c,.42+.45*(1-z),72,.29,flat=1.1,up=.1,droop=-.45,aspect=.42,center=(0,0,3)); return t.done()
def willow(far):         # weeping willow, 11 x 13 m
    t=Tree("willow"+far*"_far","willow","bark",103,far); L=rlobes(t.r,6,3.9,7.4,1.9,1.5)+rlobes(t.r,4,2.0,9.0,1.9,1.4,a0=.5); c=t.points(L,60,shell=.5); t.grow(c,2.6,.42,rise=.6); t.leaves(c,1.15,40,.36,aspect=.4,droop=.9); t.strands(c[np.linalg.norm(c[:,:2],axis=1)>1.6],13,.42,2.0,6.4); return t.done()
def cherry(far):         # small street or garden tree (cherry, rowan, hornbeam), 7.6 x 5 m
    t=Tree("cherry"+far*"_far","cherry","bark",113,far); L=rlobes(t.r,5,1.35,4.0,1.15,1.0)+rlobes(t.r,3,.9,5.8,1.1,1.0,a0=.5); c=t.points(L,54); t.grow(c,2.1,.105,leader=3.4,rise=.8,tip=.014,lean=.12); t.leaves(c,.62,62,.215,aspect=.72); return t.done()
def shrub(far):          # multi-stemmed shrub, 2.8 x 3.6 m
    t=Tree("shrub"+far*"_far","shrub","bark",127,far); L=rlobes(t.r,4,.85,.95,.8,.75)+[(.1,0,1.75,.8,.75)]; c=t.points(L,30); t.grow(c,.25,.07,rise=.7,tip=.012); t.leaves(c,.5,80,.17,aspect=.7); return t.done()
def hedge(far):          # 3 m of clipped hedge along +X, 1.5 m high, 0.8 m thick, dark solid core
    t=Tree("hedge"+far*"_far","hedge","bark",131,far); r=t.r; X,Y,Z=1.5,.30,1.34; q=np.array([[a*X,b*Y,z] for z in(-.2,Z) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]); f=np.array([(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7),(4,5,6),(4,6,7)]); t.put(q,f,q-[0,0,.5],1)
    n=170 if far else 2600; u=r.random(n); side=r.random(n); x=r.uniform(-X-.05,X+.05,n); top=side<.26; s=np.where(r.random(n)<.5,-1,1); p=np.c_[x,np.where(top,r.uniform(-Y,Y,n),s*(Y+r.uniform(-.02,.1,n))),np.where(top,Z+r.uniform(-.04,.12,n),u*Z)]
    g=np.where(top[:,None],[0,0,1.],np.c_[np.zeros(n),s,np.full(n,.25)]); g=g+r.normal(0,.45,(n,3)); g/=np.linalg.norm(g,axis=1)[:,None]; a=r.normal(size=(n,3)); a-=(a*g).sum(1)[:,None]*g; a/=np.linalg.norm(a,axis=1)[:,None]; b=np.cross(g,a); l=(.5 if far else .13)*r.uniform(.7,1.3,n)[:,None]; w=l*.65
    V=np.stack([p-a*l*.5,p+b*w*.5+g*l*.1,p+a*l*.5,p-b*w*.5+g*l*.1],1).reshape(-1,3); i=np.arange(n)*4; t.put(V,np.vstack([np.c_[i,i+2,i+1],np.c_[i,i+3,i+2]]),np.repeat(g+[0,0,.3],4,0),1); return t.done()
#          maker, nominal height, crown radius, smallest / largest height planted
TREES={"oak":(oak,15,7.6,11,18),"sycamore":(sycamore,16.5,6.2,11,20),"lime":(lime,19,4.9,12,22),"plane":(plane,20.5,8.0,14,22),"copper":(copper,15.8,6.6,11,18),"birch":(birch,13.8,3.2,8,16),"poplar":(poplar,21.5,2.6,16,22),
       "pine":(pine,17.8,4.4,12,20),"cypress":(cypress,14.8,2.9,6,18),"willow":(willow,10.8,6.2,8,13),"cherry":(cherry,7.4,2.6,5,9.5),"shrub":(shrub,2.8,1.9,1.3,4.2),"hedge":(hedge,1.5,.4,1.2,1.9)}

# ======================================================================= street lamps, people, boats
def hidden(mb,smooth=False):
    """finish an MB object without linking it to any collection"""
    class C:
        class objects: link=staticmethod(lambda o:None)
    return mb.finish(C,smooth)
def _m(n):
    E={"boat_white":((222,222,216),.3),"boat_navy":((34,44,70),.3),"boat_red":((112,42,40),.4),"boat_deck":((190,178,152),.7),"sail_cloth":((224,221,210),.85),"sail_cover":((50,66,96),.85),"lamp_glass":((232,228,208),.35),"boot_stripe":((40,48,66),.4),"galv":((138,142,142),.45)}
    if n=="sail_cover": return rampmat("boat_canvas",[(44,60,92),(38,40,46),(96,44,44),(60,82,74),(150,146,134)],.85,3.7)
    return mat(n,E[n][0],E[n][1],.6 if n=="galv" else 0.) if n in E else n
def hull(mb,L,B,F,D,m,deck):
    """boat hull, bow at +Y, waterline z=0: L long, B beam, F freeboard, D draught"""
    st=[(-.5,.74,.92,1),(-.38,.86,.93,1),(-.2,.96,.95,1),(0,1,1,.98),(.15,.92,1.03,.92),(.27,.74,1.07,.8),(.38,.48,1.12,.55),(.46,.2,1.17,.25),(.5,.03,1.2,.1)]; V=[]
    for y,b,f,d in st: w=B/2*b; V+=[(-w,y*L,F*f),(-w*.9,y*L*.985,F*.16),(-w*.84,y*L*.98,0),(0,y*L*.94,-D*d),(w*.84,y*L*.98,0),(w*.9,y*L*.985,F*.16),(w,y*L,F*f)]
    n=len(st); K=7
    for k,mm in zip(range(6),(m,_m("boot_stripe"),m,m,_m("boot_stripe"),m)): mb.add(V,[(i*K+k,i*K+k+1,i*K+k+K+1,i*K+k+K) for i in range(n-1)],mm)
    mb.add(V[:K],[tuple(range(K))[::-1]],m); T=[(x*.97,y,z-.05) for x,y,z in(V[i*K] for i in range(n))]; R=[(x*.97,y,z-.05) for x,y,z in(V[i*K+6] for i in range(n))]; mb.add(T+R,[(i,i+n,i+n+1,i+1) for i in range(n-1)],deck)
def cabin(mb,y0,y1,w0,w1,z0,z1,m,win="glass_dark"):
    V=[(-w0,y0,z0),(w0,y0,z0),(w1,y1,z0),(-w1,y1,z0),(-w0*.84,y0+.15,z1),(w0*.84,y0+.15,z1),(w1*.7,y1-.55,z1-.08),(-w1*.7,y1-.55,z1-.08)]
    mb.add(V,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7)],m); g=lambda a,b,t:tuple(np.array(a)*(1-t)+np.array(b)*t)
    for i,j,k,l,sd in((1,2,6,5,1),(3,0,4,7,-1)):
        for u0,u1 in((.10,.44),(.52,.86)): q=[g(g(V[i],V[j],u),g(V[l],V[k],u),v) for u,v in((u0,.35),(u1,.35),(u1,.8),(u0,.8))]; mb.add([(x+sd*.02,y,z) for x,y,z in q],[(0,1,2,3)],win)
def rails(mb,L,B,z,n=5):
    """stanchions and guard wires round the deck edge"""
    f=lambda y:B/2*float(np.interp(y/L,[-.5,-.2,0,.27,.46],[.72,.93,.97,.72,.18])); Y=np.linspace(-.48*L,.46*L,n+1)
    for sd in(-1,1):
        p=[(sd*f(y),y,z+(.18*z if y>.3*L else 0)) for y in Y]
        for a in p: mb.beam(a,(a[0],a[1],a[2]+.6),.016,"steel",3)
        for a,b in zip(p[:-1],p[1:]): mb.beam((*a[:2],a[2]+.58),(*b[:2],b[2]+.58),.011,"steel",3)
def yacht(name="yacht",hm="boat_white",sail=False):                   # 10.5 m cruising yacht, 14 m mast
    mb=MB("proto_boat_"+name); hull(mb,10.5,3.3,1.05,.5,_m(hm),_m("boat_deck")); cabin(mb,-1.4,2.9,1.05,.7,1.0,1.55,_m("boat_white")); rails(mb,10.5,3.3,1.0)
    mb.box(0,-3.3,1.0,1.7,2.6,.06,"wood_dark"); mb.box(0,-1.5,1.35,1.7,.9,.75,_m("sail_cover"),top=_m("sail_cover")); my=1.1; st="steel"; mb.frustum(0,my,1.3,14.6,.085,.055,st,6); mb.beam((0,my,2.45),(0,-3.5,2.4),.06,st,5)
    for sd in(-1,1): mb.beam((0,my,8.6),(sd*.95,my-.1,8.7),.03,st,3); mb.beam((sd*1.5,my-.2,1.1),(sd*.95,my-.1,8.7),.014,st,3); mb.beam((sd*.95,my-.1,8.7),(0,my,14.4),.014,st,3)
    mb.beam((0,-5.1,1.0),(0,my,14.5),.014,st,3); mb.box(0,-5.0,1.6,.9,.12,.35,_m("boat_white"))
    if sail:
        c=_m("sail_cloth"); n=7; P=lambda u,v:(math.sin(math.pi*u)*(1-v)*.55+.12*u,my-.1-4.2*u*(1-v)**.85,2.6+11.6*v); mb.add([P(i/n,j/n) for j in range(n+1) for i in range(n+1)],[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)],c)
        Q=lambda u,v:(math.sin(math.pi*u)*(1-v)*.6+.35*u*(1-v),(5.1-4.0*v)*(1-u)+(.2+.75*v)*u,1.3+12*v+.35*u*(1-v)); mb.add([Q(i/n,j/n) for j in range(n+1) for i in range(n+1)],[(j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i) for j in range(n) for i in range(n)],c)
    else: mb.beam((0,my-.1,2.62),(0,-3.4,2.55),.17,_m("sail_cover"),6); mb.beam((0,5.15,1.2),(0,my+.1,13.6),.05,_m("sail_cloth"),4)
    return hidden(mb)
def cruiser():                                                        # 9 m motor cruiser
    mb=MB("proto_boat_cruiser"); hull(mb,9,3.2,1.25,.45,_m("boat_white"),_m("boat_white")); cabin(mb,-1.6,2.6,1.3,.75,1.2,2.25,_m("boat_white")); rails(mb,9,3.2,1.2)
    mb.add([(-1.0,.95,2.2),(1.0,.95,2.2),(.85,.25,2.75),(-.85,.25,2.75)],[(0,1,2,3)],"glass_dark"); mb.box(0,-3.0,1.2,2.2,2.2,.05,_m("boat_deck")); mb.box(0,-3.9,1.25,2.2,.5,.45,_m("sail_cover"))
    for sd in(-1,1): mb.beam((sd*1.2,-1.9,1.2),(sd*1.0,-2.1,3.1),.035,"steel",4)
    mb.box(0,-1.2,3.1,2.3,2.0,.06,_m("boat_white")); mb.beam((0,-1.5,3.1),(0,-1.7,4.4),.03,"steel",4); return hidden(mb)
def dayboat():                                                        # 5.6 m day boat under a cover, short mast
    mb=MB("proto_boat_day"); hull(mb,5.6,2.0,.6,.25,_m("boat_navy"),_m("boat_deck")); mb.gable(0,-.5,.56,3.4,1.7,.45,_m("sail_cover"),math.pi/2); mb.frustum(0,.7,.55,7.4,.05,.035,"steel",5); mb.beam((0,2.6,.7),(0,.7,6.9),.012,"steel",3); return hidden(mb)
def lamp():                                                           # 8 m galvanised column, LED head on a short arm along +X
    mb=MB("proto_lamp_street"); g=_m("galv"); mb.frustum(0,0,-.3,1.4,.09,.085,g,10); mb.frustum(0,0,1.4,8,.06,.04,g,8,caps=False); mb.beam((0,0,7.95),(.75,0,8.08),.03,g,6); mb.box(1.02,0,8.03,.62,.26,.09,"concrete_dark"); mb.box(1.04,0,8.01,.46,.2,.025,_m("lamp_glass")); return hidden(mb)
def lantern():                                                        # 4.7 m black post-top lantern for the parks and the civic centre
    mb=MB("proto_lamp_lantern"); k="black_metal"; mb.frustum(0,0,-.3,.18,.19,.17,k,8); mb.frustum(0,0,.18,.95,.12,.085,k,8); mb.frustum(0,0,.95,3.7,.055,.042,k,8,caps=False); mb.beam((-.3,0,3.35),(.3,0,3.35),.02,k,4); mb.frustum(0,0,3.62,3.74,.05,.15,k,8)
    mb.frustum(0,0,3.74,4.25,.13,.22,_m("lamp_glass"),6); mb.frustum(0,0,4.25,4.52,.26,.06,k,6); mb.frustum(0,0,4.52,4.72,.03,0,k,5)
    for i in range(6): a=math.pi/3*i; mb.beam((.135*math.cos(a),.135*math.sin(a),3.74),(.225*math.cos(a),.225*math.sin(a),4.25),.012,k,3)
    return hidden(mb)
def person(name,seed,h=1.74,stride=.3,skirt=False,coat=False,pack=False,wide=1.0):
    """walking or standing figure facing +Y; clothes, skin and hair colours vary per instance"""
    r=np.random.default_rng(seed); mb=MB("proto_person_"+name); k=h/1.74
    top=rampmat("cloth_top",[(38,44,58),(28,28,30),(96,98,100),(74,78,58),(98,48,50),(176,168,152),(66,86,112),(132,112,82),(54,52,62),(146,146,144),(48,70,66),(110,88,92)],.9,5.3); leg=rampmat("cloth_leg",[(40,48,64),(30,30,32),(104,94,76),(62,66,72),(48,56,76),(34,34,38)],.9,17.9)
    skin=rampmat("skin",[(196,154,130),(178,132,106),(120,82,60),(204,166,144),(92,62,46),(188,146,122)],.6,29.3); hair=rampmat("hair",[(52,38,30),(28,24,22),(110,84,54),(136,130,122),(70,48,34)],.7,41.1)
    def loft(rings,m,n=10):
        V=[((cx+a*math.cos(t))*k*wide,(cy+b*math.sin(t))*k,z*k) for cx,cy,z,a,b in rings for t in[2*math.pi*i/n for i in range(n)]]; q=len(rings)
        mb.add(V,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(q-1) for i in range(n)]+[tuple(range((q-1)*n,q*n)),tuple(range(n))[::-1]],m)
    f=stride
    for sd in(-1,1):
        fy=sd*f; lift=.09 if sd<0 and f>.1 else 0; loft([(sd*.10,fy-.02,.07+lift,.05,.055),(sd*.10,fy*.62+.05*(f>.1),.48+lift*.4,.06,.068),(sd*.095,0,.90,.088,.10)],skin if skirt else leg,7)
        loft([(sd*.105,fy+.05,.0+lift,.048,.13),(sd*.105,fy+.04,.06+lift,.046,.12),(sd*.105,fy-.01,.10+lift,.042,.06)],"black_metal",7)
        ay=-sd*f*.55; loft([(sd*.27,ay+.10*(f>.1),.84,.03,.034),(sd*.255,ay*.5-.01,1.10,.041,.045),(sd*.205,0,1.41,.056,.062)],top,6); loft([(sd*.27,ay+.12*(f>.1),.73,.026,.04),(sd*.27,ay+.10*(f>.1),.85,.026,.032)],skin,6)
    if coat: loft([(0,0,.52,.20,.17),(0,0,.92,.175,.135),(0,0,1.10,.165,.12),(0,.0,1.32,.205,.13),(0,-.01,1.45,.17,.095),(0,-.01,1.51,.07,.065)],top)
    else: loft([(0,0,.86,.165,.125),(0,0,1.02,.155,.115),(0,.01,1.30,.20,.13),(0,-.01,1.44,.17,.095),(0,-.01,1.50,.07,.065)],top)
    if skirt: loft([(0,0,.50,.21,.19),(0,0,.80,.18,.15),(0,0,.98,.155,.115)],leg)
    loft([(0,.0,1.47,.052,.055),(0,.01,1.58,.05,.055)],skin,7); loft([(0,.02,1.53,.045,.055),(0,.02,1.58,.068,.085),(0,.012,1.65,.076,.095),(0,.005,1.72,.062,.08),(0,.0,1.75,.03,.035)],skin,9)
    H=[(0,-.03,1.60,.078,.075),(0,-.012,1.67,.085,.098),(0,-.008,1.735,.07,.088),(0,-.005,1.775,.035,.045)]; loft(([(0,-.06,1.42,.07,.04)] if skirt else [])+H,hair,9)
    if pack: loft([(0,-.20,1.02,.13,.075),(0,-.21,1.20,.14,.085),(0,-.18,1.42,.11,.06)],leg,8)
    return hidden(mb,True)
PEOPLE={"man":lambda:person("man",1,1.78,.30),"man_coat":lambda:person("man_coat",2,1.80,.02,coat=True),"woman":lambda:person("woman",3,1.66,.26,skirt=True,wide=.92),"woman_coat":lambda:person("woman_coat",4,1.68,.28,coat=True,wide=.93),
        "student":lambda:person("student",5,1.75,.31,pack=True),"standing":lambda:person("standing",6,1.72,.03,pack=True),"child":lambda:person("child",7,1.22,.24)}
OTHERS={"lamp_street":lamp,"lamp_lantern":lantern,"boat_yacht":yacht,"boat_yacht_navy":lambda:yacht("yacht_navy","boat_navy"),"boat_cruiser":cruiser,"boat_day":dayboat,"boat_sailing":lambda:yacht("sailing",sail=True)}

# ======================================================================= instancing
def instancer(name,proto,xyz,scale,rot,col):
    import bpy
    n=len(xyz); me=bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set("co",np.asarray(xyz,"f4").ravel())
    for k,a in(("scale",scale),("rot",rot)): me.attributes.new(k,"FLOAT_VECTOR","POINT").data.foreach_set("vector",np.asarray(a,"f4").ravel())
    me.update(); ob=bpy.data.objects.new(name,me); col.objects.link(ob)
    g=bpy.data.node_groups.new("inst_"+name,"GeometryNodeTree"); g.interface.new_socket("Geometry",in_out="INPUT",socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry",in_out="OUTPUT",socket_type="NodeSocketGeometry")
    N=g.nodes; L=g.links; gi=N.new("NodeGroupInput"); go=N.new("NodeGroupOutput"); ip=N.new("GeometryNodeInstanceOnPoints"); oi=N.new("GeometryNodeObjectInfo"); e=N.new("FunctionNodeEulerToRotation")
    oi.inputs["Object"].default_value=proto; oi.inputs["As Instance"].default_value=True; out=[]
    for k in("scale","rot"):
        a=N.new("GeometryNodeInputNamedAttribute"); a.data_type="FLOAT_VECTOR"; a.inputs["Name"].default_value=k; out.append(next(o for o in a.outputs if o.name=="Attribute" and o.enabled))
    L.new(gi.outputs[0],ip.inputs["Points"]); L.new(oi.outputs["Geometry"],ip.inputs["Instance"]); L.new(out[0],ip.inputs["Scale"]); L.new(out[1],e.inputs[0]); L.new(e.outputs[0],ip.inputs["Rotation"]); L.new(ip.outputs[0],go.inputs[0])
    for i,x in enumerate((gi,oi,e,ip,go)): x.location=(i*220,0)
    ob.modifiers.new("instances","NODES").node_group=g; return ob

# ======================================================================= where everything stands
import time, zlib
SPECIES=[("quercus","oak"),("oak","oak"),("tilia","lime"),("lime","lime"),("ulmus","lime"),("elm","lime"),("platanus","plane"),("betula","birch"),("birch","birch"),("populus nigra","poplar"),("poplar","poplar"),("salix","willow"),("willow","willow"),
         ("prunus","cherry"),("cherry","cherry"),("sorbus","cherry"),("malus","cherry"),("crataegus","cherry"),("magnolia","cherry"),("pyrus","cherry"),("pinus","pine"),("pine","pine"),("larix","pine"),("cedrus","pine"),("cupress","cypress"),("taxus","cypress"),("abies","cypress"),
         ("picea","cypress"),("sequoia","cypress"),("metasequoia","cypress"),("chamaecyparis","cypress"),("ilex","cypress"),("fagus","copper"),("beech","copper"),("acer","sycamore"),("aesculus","sycamore"),("fraxinus","sycamore"),("alnus","sycamore")]
class Mask:
    """1 m raster of what stands where: 1 building, 2 carriageway or track, 3 water, 4 landmark ground, 5 path, 6 pitch, 7 within 3 m of a building, 8 a clearing a landmark asks for"""
    def __init__(s,box):
        from PIL import Image, ImageDraw
        s.x0,s.y0,x1,y1=[int(math.floor(v)) for v in box.bounds]; s.w=x1-s.x0+2; s.h=y1-s.y0+2; im=Image.new("L",(s.w,s.h),0); d=ImageDraw.Draw(im); P=lambda a:[(float(x-s.x0),float(y-s.y0)) for x,y in a]; hit=lambda b:b[0]<x1 and b[2]>s.x0 and b[1]<y1 and b[3]>s.y0
        def fill(g,c):
            for p in polys(g):
                if not hit(p.bounds): continue
                if p.interiors:
                    m=Image.new("1",(s.w,s.h),0) if s.w*s.h<4e6 else None
                    if m is None:
                        b=p.bounds; bx=[max(0,int(b[0]-s.x0)-1),max(0,int(b[1]-s.y0)-1),min(s.w,int(b[2]-s.x0)+2),min(s.h,int(b[3]-s.y0)+2)]; m=Image.new("1",(bx[2]-bx[0],bx[3]-bx[1]),0); e=ImageDraw.Draw(m); Q=lambda a:[(x-bx[0],y-bx[1]) for x,y in P(a)]
                    else: bx=[0,0]; e=ImageDraw.Draw(m); Q=P
                    e.polygon(Q(p.exterior.coords),fill=1); [e.polygon(Q(r.coords),fill=0) for r in p.interiors]; im.paste(c,(bx[0],bx[1]),m)
                else: d.polygon(P(p.exterior.coords),fill=c)
        for r in table("land_use"):
            if r["class"]=="pitch": fill(geom_xy(r["geometry"]),6)
        B=[geom_xy(b["geometry"]) for b in table("building")]
        for g in B:
            if hit(g.bounds): fill(g.buffer(3,quad_segs=1),7)
        s.water=[]
        for r in table("water"):
            g=geom_xy(r["geometry"])
            if "Polygon" in g.geom_type and hit(g.bounds): fill(g,3); s.water.append(g)
        import roads as R
        s.R=R; s.net=[l for l in R.network() if hit((l.xy[:,0].min(),l.xy[:,1].min(),l.xy[:,0].max(),l.xy[:,1].max()))]
        for n,c,ex in((R.FOOT,5,1.4),(R.VEH,2,1.6),(R.RAIL,2,2.6)):
            for l in s.net:
                if l.net==n and not l.et.all(): d.line(P(l.xy),fill=c,width=max(1,int(round(l.w+ex+(2*l.pw if n==R.VEH else 0)*.0))),joint="curve")
        for r in table("infrastructure"):
            if r["class"] in("parking_space",): fill(geom_xy(r["geometry"]),2)
        for g in B:
            if hit(g.bounds): fill(g,1)
        before=np.array(im); H=R.holes()
        if H is not None: fill(H,4)
        s.solid=np.isin(before,(1,3))                                  # buildings and water, also where a landmark brings its own ground
        import glob,json
        for f in sorted(glob.glob(f"{ROOT}/landmarks/*.json")):          # clearings a landmark asks for: no trees, but the ground stays
            for ring in json.load(open(f)).get("tree_clear_xy") or []: fill(shapely.Polygon(ring),8)
        s.a=np.asarray(im)
    def at(s,p): i=np.clip((p[:,0]-s.x0).astype(int),0,s.w-1); j=np.clip((p[:,1]-s.y0).astype(int),0,s.h-1); return s.a[j,i]
def grid(g,cell,p,seed,lim):
    """jittered grid points inside a polygon; every cell has its own random numbers, so crops agree with the full build"""
    b=g.intersection(lim).bounds
    if len(b)<4 or b[0]!=b[0]: return np.zeros((0,3))
    I,J=np.meshgrid(np.arange(math.floor(b[0]/cell),math.ceil(b[2]/cell)),np.arange(math.floor(b[1]/cell),math.ceil(b[3]/cell))); I,J=I.ravel(),J.ravel(); q=(I.astype(np.int64)*73856093)^(J.astype(np.int64)*19349663)^seed
    f=lambda k:(np.sin((q%1000003)*12.9898+k*78.233)*43758.5453)%1.0
    x=(I+.5+(f(1)-.5)*.84)*cell; y=(J+.5+(f(2)-.5)*.84)*cell; shapely.prepare(g); k=(f(3)<p)&shapely.contains_xy(g,x,y); return np.column_stack([x,y,f(4)])[k]
def build(col,crop=None):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); t0=time.time(); say=lambda s:print(f"  trees {time.time()-t0:6.1f}s {s}",flush=True)
    full=sbox(*bounds_xy()); box=full if crop is None else sbox(*crop).intersection(full); M=Mask(box.buffer(12,join_style="mitre")); R=M.R; say("mask"); shapely.prepare(box)
    T=defaultdict(list); hit=lambda b:b[0]<box.bounds[2] and b[2]>box.bounds[0] and b[1]<box.bounds[3] and b[3]>box.bounds[1]; r=np.random.default_rng(5)
    def plant(P,mix,ok=(0,),size=(.0,1.),dz=0.):
        """P: x, y, random 0-1; mix {species: weight}; ok = mask values allowed; size = part of each species' height range used"""
        if len(P)==0: return P
        m=M.at(P); P=P[np.isin(m,ok)&shapely.contains_xy(box,P[:,0],P[:,1])]; u=(P[:,2]*977.13)%1; v=(P[:,2]*3571.7)%1; w=(P[:,2]*6151.9)%1; n=list(mix); c=np.cumsum([mix[k] for k in n]); s=np.minimum(np.searchsorted(c/c[-1],u),len(n)-1)
        for i,k in enumerate(n):
            q=s==i
            if q.any(): _,h0,_,lo,hi=TREES[k]; h=(lo+(hi-lo)*(size[0]+(size[1]-size[0])*v[q]))/h0; g=h*(.86+.3*w[q]); x,y=P[q,0],P[q,1]; z=ground_z(x,y); z=np.where(shapely.contains_xy(pits,x,y),np.fmin(np.nan_to_num(survey.dtm(x,y),nan=1e9),z),z); T[k].append(np.column_stack([x,y,z+dz,g,g,h,np.zeros(len(x)),np.zeros(len(x)),w[q]*2*np.pi]))
        return P
    tags=lambda q:dict(q.get("source_tags") or []); import survey; sv=np.load(DATA+"/trees.npz"); crc=lambda t:zlib.crc32(t.encode())/2**32
    pits=[]                                                               # ponds lying deep in the ground: city/ground.py slopes their banks outwards, so plants there stand at the surveyed level
    for g in M.water:
        if 30<g.area<4000 and g.length**2/g.area<150:
            a=shapely.get_coordinates(g.buffer(-.8).segmentize(2.)); v=np.asarray(survey.dtm(a[:,0],a[:,1]),float) if len(a) else a; v=v[np.isfinite(v)]
            if len(v)>5 and base_z(g)-np.percentile(v,25)>1.2: pits.append(g.buffer(5))
    pits=shapely.union_all(pits); shapely.prepare(pits)
    def stand(x,y,h,rad,kinds,dz=0.):
        """trees of known height and crown radius (m): each species' model is stretched to fit"""
        x,y,h,rad,kinds=map(np.asarray,(x,y,h,rad,kinds)); q=np.stack([x,y],1); m=M.at(q); z=ground_z(x,y); lm=m==4; z=np.where(lm|shapely.contains_xy(pits,x,y),np.fmax(np.fmin(survey.dtm(x,y),np.where(lm,1e9,z)),z-6),z)       # on a landmark's own ground use the surveyed level
        for k in np.unique(kinds):
            i=kinds==k; _,h0,r0,_,_=TREES[k]; v=h[i]/h0; g=np.clip(rad[i]*1.12/r0,.62*v,1.75*v); w=(np.sin(x[i]*12.9898+y[i]*78.233)*43758.5453)%1; T[k].append(np.column_stack([x[i],y[i],z[i]-.05,g,g,v,np.zeros((i.sum(),2)),w*2*np.pi]))
    # trees whose species the map (or a photograph, in a landmark's json) names
    named=[]
    for q in table("land"):
        if q["class"]!="tree": continue
        p=geom_xy(q["geometry"])
        if p.geom_type!="Point" or not box.contains(p): continue
        t=tags(q); n=" ".join(str(t.get(k,"")) for k in("genus","species","species:en","taxon","genus:en")).lower(); k=next((b for a,b in SPECIES if a in n),None); h=crc(q["id"])
        if k=="copper" and "purpurea" not in n and h<.7: k="sycamore"
        if k is None and t.get("leaf_type")=="needleleaved": k=("pine","cypress")[int(h*2)]
        named.append((p.x,p.y,k or "",h))
    import glob,json
    hints=[(x,y,k) for f in sorted(glob.glob(f"{ROOT}/landmarks/*.json")) for x,y,k in json.load(open(f)).get("tree_species_xy") or [] if box.contains(shapely.Point(x,y))]
    # every tree in the laser survey and satellite canopy map (build_trees.py)
    A=sv["tree"].astype(float); A=A[shapely.contains_xy(box,A[:,0],A[:,1])]; m=M.at(A); ok_=np.isin(M.a,(0,5,6,7)); land_=np.isin(M.a,(4,)); from scipy import ndimage as nd; ok_=ok_|(land_&~nd.binary_dilation(M.solid,iterations=2)); land_=land_&ok_
    d,(I,J)=nd.distance_transform_edt(~ok_,return_indices=True); r_=np.clip((A[:,1]-M.y0).astype(int),0,M.h-1); c_=np.clip((A[:,0]-M.x0).astype(int),0,M.w-1); mv=d[r_,c_]; on4=land_[r_,c_]; move=(mv>0)&(mv<=4.5)&~on4      # a crown's top can hang over the road, the trunk cannot
    A[move,0]=J[r_,c_][move]+M.x0+.5; A[move,1]=I[r_,c_][move]+M.y0+.5; A=A[((mv<=4.5)|on4)&(M.a[r_,c_]!=8)]; kind=np.full(len(A),"",dtype="U9"); lost=0
    if len(A):
        K=cKDTree(A[:,:2])
        if named:
            N=np.array([q[:2] for q in named]); dd,ii=K.query(N,distance_upper_bound=4.5); used=set(); extra=[]
            for a in np.argsort(dd):
                i=ii[a]
                if np.isfinite(dd[a]) and i not in used: used.add(i); kind[i]=named[a][2] or "?"; A[i,:2]=N[a] if M.at(N[a:a+1])[0] in(0,2,5,6,7) else A[i,:2]
                elif not np.isfinite(dd[a]): extra.append(a)
            if extra:                                                     # on the map but not in the survey: planted since, or tiny
                E=np.array([(*N[a],named[a][3]) for a in extra]); e=np.isin(M.at(E),(0,2,5,6,7)); hh=np.fmax(np.nan_to_num(survey.above(E[:,0],E[:,1])),3.2+2.6*E[:,2]); hh=np.where(hh>9,5.,hh); kk=np.array([(named[a][2] if named[a][2] not in("","oak","plane","copper") else ("cherry","birch","lime","sycamore")[int(named[a][3]*4)]) for a in extra]); stand(E[e,0],E[e,1],hh[e],hh[e]*.24,kk[e]); lost=int(e.sum())
        for x,y,k in hints:
            e,i=K.query((x,y))
            if e<9: kind[i]=k
        u=(np.sin(A[:,0]*127.1+A[:,1]*311.7)*43758.5453)%1; h=A[:,2]; wood=shapely.union_all([g if g.is_valid else g.buffer(0) for q in table("land") if q["class"] in("wood","forest") for g in [geom_xy(q["geometry"])] if hit(g.bounds)] or [Polygon()]); shapely.prepare(wood); w=shapely.contains_xy(wood,A[:,0],A[:,1]); slim=A[:,3]/np.maximum(h,1)
        pick=lambda L,p:np.array(L)[np.searchsorted(np.cumsum(p)/sum(p),u).clip(0,len(L)-1)]
        tall=np.where(w,pick(["sycamore","oak","lime","birch"],[5,4,1.6,.8]),pick(["lime","sycamore","plane","oak","copper"],[4,4,1.6,2,.5])); mid=np.where(w,pick(["sycamore","oak","birch"],[4,2.4,2]),pick(["sycamore","lime","birch","oak","cherry"],[3,2.6,2,1.2,1.4])); low=np.where(w,pick(["birch","sycamore","cherry"],[2,2,1.6]),pick(["cherry","birch","cypress","sycamore"],[5,1.8,.9,.8]))
        g=np.where(h>=13,tall,np.where(h>=7.5,mid,low)); g=np.where((slim<.13)&(h>7),np.where(u<.5,"poplar","cypress"),g); g=np.where((kind=="?")&(h>=7.5)&(np.hypot(A[:,0]-90,A[:,1]-330)<430),"plane",g); kind=np.where((kind=="")|(kind=="?"),g,kind); stand(A[:,0],A[:,1],h,A[:,3],kind)
    say(f"{len(A)} surveyed trees, {lost} more from the map, {sum(k!='' for _,_,k,_ in named)} with a known species")
    # bushes: those the survey shows, and undergrowth in woods and scrub
    L=sv["shrub"]; L=L[shapely.contains_xy(box,L[:,0],L[:,1])]; L=L[np.isin(M.at(L),(0,5,6,7))]
    if len(L): stand(L[:,0],L[:,1],np.clip(L[:,2],1,3),np.clip(L[:,2]*.8,.9,2.),np.full(len(L),"shrub"))
    for q in table("land"):
        g=geom_xy(q["geometry"]); c=q["class"]
        if "Polygon" not in g.geom_type or not hit(g.bounds): continue
        if c in("wood","forest"): plant(grid(g,5.5,.4,2,box),{"shrub":1},(0,))
        elif c in("scrub","shrubbery","heath","shrub"): P=grid(g,3.4,.7,3,box); v=np.nan_to_num(survey.above(P[:,0],P[:,1])) if len(P) else P; plant(P[(v>.5)&(v<6)] if len(P) else P,{"shrub":1})
    if crop is None or True:
        for q in table("infrastructure"):
            if q["class"]!="hedge": continue
            g=geom_xy(q["geometry"]); g=g if "Line" in g.geom_type else g.boundary
            if not hit(g.bounds): continue
            for l in shapely.get_parts(g):
                n=max(1,int(round(l.length/2.8)))
                if l.length<1: continue
                a=shapely.get_coordinates(shapely.line_interpolate_point(l,(np.arange(n)+.5)*l.length/n)); e=shapely.get_coordinates(shapely.line_interpolate_point(l,(np.arange(n)+.6)*l.length/n))-a; k=np.isin(M.at(a),(0,5,6,7))&shapely.contains_xy(box,a[:,0],a[:,1]); a,e=a[k],e[k]
                if len(a): z=ground_z(a[:,0],a[:,1]); T["hedge"].append(np.column_stack([a,z,np.full(len(a),l.length/n/3+.04),np.ones(len(a)),np.full(len(a),1.05),np.zeros(len(a)),np.zeros(len(a)),np.arctan2(e[:,1],e[:,0])]))
    n=0
    for k,L in T.items():
        P=np.concatenate(L); near=np.zeros(len(P),bool); c=np.hypot(P[:,0]+60,P[:,1]-560); b=np.hypot(P[:,0]-1000,P[:,1]+1450); near=(c<1050)|(b<750)|((abs(P[:,0]-205)<230)&(abs(P[:,1]-3480)<760))|(np.hypot(P[:,0]+2760,P[:,1]-2085)<260); n+=len(P); print(f"    {k:9s} {len(P):6d} ({near.sum()} close-up)",flush=True)
        for q,s in((near,""),(~near,"_far")):
            if q.any(): instancer("trees_"+k+s,TREES[k][0](bool(s)),P[q,:3],P[q,3:6],P[q,6:9],col)
    say(f"{n} plants"); _furniture(M,R,box,col,r,say); return n
def _furniture(M,R,box,col,r,say):
    """street lamps, people and boats"""
    def out(name,maker,P,sc=None):
        P=np.asarray(P,float).reshape(-1,4)
        if len(P)==0: return 0
        k=shapely.contains_xy(box,P[:,0],P[:,1])&(M.at(P)!=4); P=P[k]
        if len(P)==0: return 0
        s=np.ones((len(P),3))*(1 if sc is None else (sc[0]+(sc[1]-sc[0])*r.random(len(P)))[:,None]); e=np.zeros((len(P),3)); e[:,2]=P[:,3]; instancer(name,maker(),P[:,:3],s,e,col); return len(P)
    parks=shapely.union_all([g if g.is_valid else g.buffer(0) for q in table("land_use") if q["class"] in("park","garden","cemetery") for g in [geom_xy(q["geometry"])] if "Polygon" in g.geom_type and g.area>3000 and g.intersects(box)]) if True else None
    # lamps: those on the map, then regular columns along the other streets
    cl=[(l,shapely.linestrings(l.xy)) for l in M.net if l.net==R.VEH and l.cls in("trunk","primary","secondary","tertiary","unclassified","residential") and not l.et.any()]; tr=shapely.STRtree([g for _,g in cl]) if cl else None; col_=[];lan=[];have=[]
    for q in table("infrastructure"):
        if q["class"]!="street_lamp": continue
        g=geom_xy(q["geometry"])
        if not box.contains(g): continue
        i,d=tr.query_nearest(g,return_distance=True,all_matches=False) if tr is not None else ([],[]); z=float(ground_z(g.x,g.y)); have.append((g.x,g.y))
        if len(i) and d[0]<14: c=cl[i[0]][1]; e=c.interpolate(c.project(g)); col_.append((g.x,g.y,z,math.atan2(e.y-g.y,e.x-g.x)))
        else: lan.append((g.x,g.y,z,0))
    HT=cKDTree(np.array(have) if have else np.array([[1e9,1e9]]))
    for l,g in cl:
        L=g.length
        if L<14: continue
        n=max(1,int(L//31)); v=(np.arange(n)+.5)*L/n; a=shapely.get_coordinates(shapely.line_interpolate_point(g,v)); b=shapely.get_coordinates(shapely.line_interpolate_point(g,np.minimum(v+.5,L)))-shapely.get_coordinates(shapely.line_interpolate_point(g,np.maximum(v-.5,0))); b/=np.maximum(np.hypot(*b.T),1e-6)[:,None]
        s=np.where(np.arange(n)%2==0,1,-1); o=np.column_stack([b[:,1],-b[:,0]])*s[:,None]; p=a+o*(l.w/2+(.55 if l.pw>0 else 1.4)); m=M.at(p); k=(HT.query(p)[0]>18)&~np.isin(m,(1,3)); h=np.interp(v,R._cum(l.xy),l.h); z=ground_z(p[:,0],p[:,1])+h+.3; col_+=[(*q,w,math.atan2(-e[1],-e[0])) for q,w,e in zip(p[k],z[k],o[k])]
    for l in M.net:                                                   # park and riverside paths
        if l.net==R.FOOT and l.cls in("footway","cycleway","pedestrian") and not l.eb.any():
            g=shapely.linestrings(l.xy)
            if g.length>40 and np.hypot(*(l.xy.mean(0)-(-60,700)))<900: n=int(g.length//30); a=shapely.get_coordinates(shapely.line_interpolate_point(g,(np.arange(n)+.5)*30)); k=(HT.query(a)[0]>20)&(M.at(a+[1.5,0])==0); lan+=[(x+1.5,y,float(ground_z(x+1.5,y)),0) for x,y in a[k]] if l.xy[0,0]%3<1 else []
    nl=out("lamps_street",lamp,col_)+out("lamps_lantern",lantern,lan); say(f"{nl} lamps")
    # people: busy in the shopping streets, thinner on pavements and in parks
    P=[]; cen=lambda a:np.hypot(a[:,0]-60,a[:,1]-250)
    for l in M.net:
        if l.net==R.RAIL or l.et.any() or l.cls in("steps","track","service","unknown"): continue
        g=shapely.linestrings(l.xy); c=float(cen(l.xy).min()); bay=float(np.hypot(l.xy[:,0]-1000,l.xy[:,1]+1400).min())
        gap=2.2 if l.cls=="pedestrian" and c<700 else 9 if l.cls=="pedestrian" else (16 if c<700 or bay<350 else 40 if c<1300 or bay<700 else 130) if l.net==R.VEH and l.pw>0 else (22 if c<900 or bay<400 else 90) if l.cls in("footway","path","cycleway") else None
        if gap is None: continue
        n=r.poisson(g.length/gap); v=np.sort(r.random(n))*g.length
        if n==0: continue
        a=shapely.get_coordinates(shapely.line_interpolate_point(g,v)); e=min(1.,g.length*.4); b=shapely.get_coordinates(shapely.line_interpolate_point(g,np.minimum(v+e,g.length)))-shapely.get_coordinates(shapely.line_interpolate_point(g,np.maximum(v-e,0))); b/=np.maximum(np.hypot(*b.T),1e-6)[:,None]; nn=np.column_stack([b[:,1],-b[:,0]]); s=r.choice((-1,1),n)
        o=r.uniform(-.42,.42,n)*l.w if l.net==R.FOOT or l.cls=="pedestrian" else s*(l.w/2+r.uniform(.5,max(.6,l.pw-.4),n)); p=a+nn*o[:,None]; h=np.interp(v,R._cum(l.xy),l.h); z=ground_z(p[:,0],p[:,1])+h+(.24 if l.net==R.FOOT else .31 if l.cls=="pedestrian" else .42); d=r.choice((-1,1),n); yaw=np.arctan2(b[:,1]*d,b[:,0]*d)-np.pi/2+r.normal(0,.25,n); m=M.at(p); k=~np.isin(m,(1,3,4)); P.append(np.column_stack([p,z,yaw])[k])
    P=np.concatenate(P) if P else np.zeros((0,4)); w=r.choice(len(PEOPLE),len(P),p=[.24,.14,.2,.14,.13,.1,.05]); np_=sum(out("people_"+k,PEOPLE[k],P[w==i],(.94,1.05)) for i,k in enumerate(PEOPLE)); say(f"{np_} people")
    # boats: moored either side of the pontoons
    W=shapely.union_all([g if g.is_valid else g.buffer(0) for g in M.water]) if M.water else None; B=[]
    if W is not None and not W.is_empty:
        Z=[geom_xy(q["geometry"]).buffer(25) for q in table("land_use") if q["class"]=="marina"]; Z=shapely.union_all([z for z in Z if z.intersects(box)]) if Z else Polygon(); shapely.prepare(W); PI=[g for q in table("infrastructure") if q["class"]=="pier" for g in [geom_xy(q["geometry"])] if g.intersects(box)]; AP=shapely.union_all([g.buffer(1.1) for g in PI]) if PI else Polygon(); shapely.prepare(AP)
        for g in PI:
            if "Line" not in g.geom_type or g.length<9 or not g.intersects(Z): continue
            v=np.arange(3,g.length-1,4.4); a=shapely.get_coordinates(shapely.line_interpolate_point(g,v)); b=shapely.get_coordinates(shapely.line_interpolate_point(g,np.minimum(v+.5,g.length)))-shapely.get_coordinates(shapely.line_interpolate_point(g,np.maximum(v-.5,0))); b/=np.maximum(np.hypot(*b.T),1e-6)[:,None]
            for s in(-1,1):
                o=np.column_stack([b[:,1],-b[:,0]])*s; p=a+o*6.6; tip=a+o*12; mid=a+o*3.4; k=shapely.contains_xy(W,p[:,0],p[:,1])&shapely.contains_xy(W,tip[:,0],tip[:,1])&~shapely.contains_xy(AP,p[:,0],p[:,1])&~shapely.contains_xy(AP,tip[:,0],tip[:,1])&~shapely.contains_xy(AP,mid[:,0],mid[:,1])&(r.random(len(p))<.74); f=r.choice((0,np.pi),len(p),p=(.3,.7)); B+=[(*q,BAY_Z,math.atan2(e[1],e[0])-np.pi/2+w) for q,e,w in zip(p[k],o[k],f[k])]
        if B:
            B=np.array(B); keep=[]; bt=cKDTree(B[:,:2]); dead=set()
            for i in range(len(B)):
                if i in dead: continue
                keep.append(i); dead|=set(j for j in bt.query_ball_point(B[i,:2],3.6) if j>i)
            B=B[keep]; w=r.choice(4,len(B),p=[.46,.12,.3,.12]); nb=sum(out(k,OTHERS[k],B[w==i],(.82,1.08)) for i,k in enumerate(("boat_yacht","boat_yacht_navy","boat_cruiser","boat_day"))); say(f"{nb} boats")
        big=polys(W); big=max(big,key=lambda q:q.area)
        if big.area>3e5: Q=grid(big.buffer(-130),260,.16,12,box); out("boat_sailing",OTHERS["boat_sailing"],np.column_stack([Q[:,:2],np.full(len(Q),BAY_Z),Q[:,2]*6.28]) if len(Q) else [])
