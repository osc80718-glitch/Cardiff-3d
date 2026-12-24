"""Bring finished landmark meshes to the heights measured by the laser survey.
refit(col, rules): each rule bends heights along a list of (height as modelled, height as surveyed) pairs, metres above the footprint's ground.
restep(col, id, ...): swaps a guessed flat roof for the surveyed roof levels, with walls between them. upper(col, id, over): only adds the parts that rise above `over`."""
import sys
from common import *
from math import pi
from shapely.geometry import Point, Polygon, LineString
sys.path.insert(0,os.path.join(ROOT,"city"))
import measured
@functools.lru_cache(None)
def _foot():
    return {r["id"]:geom_xy(r["geometry"]) for r in table("building")}
def foot(i): return next(g for k,g in _foot().items() if k.startswith(i))
def ground(P):
    a=np.concatenate([np.asarray(p.exterior.coords)[:,:2] for p in polys(P)]); return float(np.median(ground_z(a[:,0],a[:,1])))
def _get(o):
    v=np.empty(len(o.data.vertices)*3,"f4"); o.data.vertices.foreach_get("co",v); M=np.array(o.matrix_world); return v.reshape(-1,3)@M[:3,:3].T+M[:3,3],M
def _set(o,v,M):
    o.data.vertices.foreach_set("co",((v-M[:3,3])@np.linalg.inv(M[:3,:3]).T).astype("f4").ravel()); o.data.update()
def _objs(col,only): return [o for o in col.all_objects if o.type=="MESH" and len(o.data.vertices) and (not only or any(o.name.startswith(q) for q in only))]
def bend(z,pts):
    a,b=np.array(pts,float).T; r=np.interp(z,a,b); return np.where(z>a[-1],b[-1]+(z-a[-1]),np.where(z<a[0],b[0]+(z-a[0]),r))
def refit(col,rules):
    if not measured.have(): return
    import bpy; bpy.context.view_layer.update(); done={}                          # a point is only bent by the first rule that claims it
    for r in rules:
        P=r.get("poly") or (foot(r["id"]) if "id" in r else None); g=r["g"] if "g" in r else ground(P); Q=P.buffer(r.get("buf",.9)) if P is not None and not r.get("all") else None
        for o in _objs(col,r.get("only")):
            v,M=_get(o); k=np.ones(len(v),bool)
            if Q is not None:
                b=Q.bounds; k=(v[:,0]>b[0])&(v[:,0]<b[2])&(v[:,1]>b[1])&(v[:,1]<b[3])
                if not k.any(): continue
                k[k]=shapely.contains_xy(Q,v[k,0],v[k,1])
            k&=~done.setdefault(o.name,np.zeros(len(v),bool)); done[o.name]|=k
            if not k.any(): continue
            v[k,2]=g+(bend(v[k,2]-g,r["pts"]) if "pts" in r else r["fn"](v[k,0],v[k,1],v[k,2]-g))
            if "shift" in r: v[k,:2]+=r["shift"]
            _set(o,v,M)
def _emit(col,name,parts,wall,roof,cope,base,outer=None,par=.5,bands=None):
    """parts: [(polygon, absolute height)]. base(point outside an edge, own index) -> height the wall starts at, or None for no wall"""
    import bpy; V=[];F=[];Mi=[]; ms=[wall,roof,cope]
    def add(p,m): F.append(tuple(range(len(V),len(V)+len(p)))); V.extend([tuple(map(float,q)) for q in p]); Mi.append(m)
    for k,(p,h) in enumerate(parts):
        q=p.buffer(-.35,join_style=2); q=max(polys(q),key=lambda a:a.area) if q.area>4 else None; low=q if q is not None and q.geom_type=="Polygon" else p; top=h+(par if low is not p else 0); a,t=earcut(low)
        for tri in t: add([(*a[i],h) for i in tri],1)
        if low is not p:
            for g in polys(p.difference(low)):
                a,t=earcut(g)
                for tri in t: add([(*a[i],top) for i in tri],2)
            for rg in (low.exterior,*low.interiors):
                c=np.asarray(rg.coords)[:,:2]
                for u,w in zip(c,c[1:]): add([(*w,h),(*u,h),(*u,top),(*w,top)],2)
        for rg in (p.exterior,*p.interiors):
            c=np.asarray(rg.coords)[:,:2]
            for u,w in zip(c,c[1:]):
                L=math.hypot(*(w-u))
                if L<.05: continue
                n=np.array([w[1]-u[1],u[0]-w[0]])/L; z=base((u+w)/2+n*.6,k,u,w)
                if z is None or z>=top-.05: continue
                add([(*u,z),(*w,z),(*w,top),(*u,top)],0)
                if bands and top-z>7:                                                       # long openings of a parking deck
                    d=(w-u)/L; zz=z+.9
                    while L>4 and zz+bands<top-.3: a_,b_=u+d*.4+n*.04,w-d*.4+n*.04; add([(*a_,zz),(*b_,zz),(*b_,zz+1.25),(*a_,zz+1.25)],3); zz+=bands
    if bands: ms.append("cc_dark" if "cc_dark" in bpy.data.materials else "dark_frame")
    me=bpy.data.meshes.new(name); me.from_pydata(V,[],F); [me.materials.append(mat(m) if isinstance(m,str) else m) for m in ms]; me.polygons.foreach_set("material_index",Mi); me.update(); o=bpy.data.objects.new(name,me); col.objects.link(o); return o
def _axis(P):
    c=np.asarray(max(polys(P),key=lambda p:p.area).minimum_rotated_rectangle.exterior.coords)[:2]; d=c[1]-c[0]; return math.atan2(d[1],d[0])%(pi/2)
def parts_of(P,**kw):
    out=[]
    for p in polys(P): out+=measured.levels(p,_axis(P),**kw)
    return out
def upper(col,i,over,wall,roof="lead",cope=None,start=None,clip=None,least=45,sub=0.0,name=None):
    """add the parts of building i that stand more than `over` metres above ground; walls start at `start`"""
    if not measured.have(): return
    P=foot(i) if isinstance(i,str) else i; g=ground(P); L=[(p,h-sub) for p,h in parts_of(P,least=least) if h-g>over and (clip is None or clip.contains(p.representative_point()))]; st=g+(over-2 if start is None else start)
    def base(m,k,u,w):
        q=[h for j,(p,h) in enumerate(L) if j!=k and shapely.distance(p,Point(*m))<.4]; return min([st]+q) if not q else max(q)
    if L: _emit(col,name or f"{i if isinstance(i,str) else 'part'}_upper",L,wall,roof,cope or wall,base)
    return [(round(p.area),round(h-g,1)) for p,h in L]
def restep(col,i,hw,wall,roof="roof_flat",cope=None,only=None,keep=None,P=None,least=60,lower=False,bands=None,edge=1.2,g=None):
    """hw: height above ground of the modelled wall top. roofs and plant of the old model go, surveyed levels come in; walls taller than the new roof stay as a parapet"""
    if not measured.have(): return
    import bpy,bmesh; bpy.context.view_layer.update(); P=P or foot(i); g=ground(P) if g is None else g; L=parts_of(P,least=least)
    if not L: L=[(p,float(np.nanmedian(measured.surf(*[c.ravel() for c in np.meshgrid(np.linspace(*p.bounds[::2],30),np.linspace(*p.bounds[1::2],30))])))) for p in polys(P)]
    I=P.buffer(-edge); K_=keep.buffer(.5) if keep is not None else None
    for o in _objs(col,only):
        v,M=_get(o); ins=shapely.contains_xy(P.buffer(.6),v[:,0],v[:,1])&(v[:,2]>g+hw-1.6); deep=shapely.contains_xy(I,v[:,0],v[:,1])
        if K_ is not None: ins&=~shapely.contains_xy(K_,v[:,0],v[:,1])
        if not ins.any(): continue
        bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.normal_update()
        dead=[f for f in bm.faces if all(ins[a.index] for a in f.verts) and (all(deep[a.index] for a in f.verts) or (abs(f.normal.z)>.9 and f.calc_area()>12))]
        bmesh.ops.delete(bm,geom=dead,context="FACES"); bm.to_mesh(o.data); bm.free(); o.data.update()
    if lower:
        for p,h in L:
            if h-g<.72*hw:
                for o in _objs(col,only):
                    v,M=_get(o); k=shapely.contains_xy(p.buffer(1.),v[:,0],v[:,1])&(v[:,2]>g)
                    for q,h2 in L:
                        if q is not p: k&=~shapely.contains_xy(q.buffer(.1),v[:,0],v[:,1])
                    if k.any(): v[k,2]=g+(v[k,2]-g)*(h-g+.6)/hw; _set(o,v,M)
    ext=shapely.union_all([p.boundary for p in polys(P)])
    def base(m,k,u,w):
        q=[h for j,(p,h) in enumerate(L) if j!=k and shapely.distance(p,Point(*m))<.4]
        if q: return max(q)-.05
        return g+hw-.4 if shapely.distance(ext,Point(*((u+w)/2)))<.5 else g
    if keep is not None: L=[(q,h) for p,h in L for q in polys(p.difference(keep)) if q.area>5]
    _emit(col,f"{i}_roofs",L,wall,roof,cope or wall,base,bands=bands); return [(round(p.area),round(h-g,1)) for p,h in L]
