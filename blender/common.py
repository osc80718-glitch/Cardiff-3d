"""Shared foundation for the Cardiff model. Metres, Z up, +Y = north, +X = east.
Everything (ground, roads, landmarks) uses ll2xy() and ground_z() so the pieces fit together."""
import os, math, json, glob, functools
import numpy as np, shapely, shapely.wkb, mapbox_earcut
from shapely.geometry import Polygon, MultiPolygon, LineString, box as sbox
ROOT = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(ROOT, "data")
BBOX = (-3.226, 51.440, -3.146, 51.514)           # w,s,e,n
LON0, LAT0 = -3.1780, 51.4770
KX, KY = 111320.0*math.cos(math.radians(LAT0)), 111250.0
BAY_Z = 4.5      # Cardiff Bay + tidal-excluded Taff/Ely water level (m AOD)
SEA_Z = 0.5      # Bristol Channel, outside the barrage

# ---------- coordinates ----------
def ll2xy(lon, lat): return (np.asarray(lon)-LON0)*KX, (np.asarray(lat)-LAT0)*KY
def xy2ll(x, y): return np.asarray(x)/KX+LON0, np.asarray(y)/KY+LAT0
def geom_xy(g):
    """shapely lon/lat geometry (or WKB) -> local metres"""
    if isinstance(g, (bytes, bytearray)): g = shapely.from_wkb(g)
    return shapely.transform(g, lambda a: np.column_stack(ll2xy(a[:,0], a[:,1])))
def bounds_xy():
    x0,y0 = ll2xy(BBOX[0],BBOX[1]); x1,y1 = ll2xy(BBOX[2],BBOX[3]); return float(x0),float(y0),float(x1),float(y1)

# ---------- data ----------
@functools.lru_cache(None)
def table(name):
    """rows (list of dicts) of data/<name>.parquet; 'geometry' is WKB lon/lat"""
    import pyarrow.parquet as pq
    f=pq.ParquetFile(f"{DATA}/{name}.parquet"); cols=[c for c in f.schema_arrow.names if c not in("sources","version")]
    return f.read(columns=cols).to_pylist()
def pname(row): return ((row.get("names") or {}).get("primary")) or ""
def buildings_near(x, y, r):
    """[(row, polygon_xy)] whose footprint is within r metres of x,y"""
    lo,la = xy2ll(x,y); dl,da = (r+300)/KX,(r+300)/KY; p = shapely.Point(x,y); out=[]
    for b in table("building"):
        bb=b["bbox"]
        if bb["xmax"]<lo-dl or bb["xmin"]>lo+dl or bb["ymax"]<la-da or bb["ymin"]>la+da: continue
        g=geom_xy(b["geometry"])
        if g.distance(p)<=r: out.append((b,g))
    return out
def building(id_):
    for b in table("building"):
        if b["id"]==id_: return b, geom_xy(b["geometry"])
    raise KeyError(id_)

# ---------- ground ----------
@functools.lru_cache(None)
def _ground():
    d=np.load(f"{DATA}/ground.npz"); return d["z"],float(d["x0"]),float(d["y0"]),float(d["cell"])
def ground_z(x, y):
    """Ground height (m) at local x,y (scalars or arrays). Bilinear on data/ground.npz."""
    z,x0,y0,c=_ground(); X=np.clip((np.asarray(x,float)-x0)/c,0,z.shape[1]-1.001); Y=np.clip((np.asarray(y,float)-y0)/c,0,z.shape[0]-1.001)
    i=X.astype(int); j=Y.astype(int); u=X-i; v=Y-j
    r=(z[j,i]*(1-u)+z[j,i+1]*u)*(1-v)+(z[j+1,i]*(1-u)+z[j+1,i+1]*u)*v
    return float(r) if np.ndim(r)==0 else r
def base_z(poly):
    """lowest ground under a polygon's outline: use as a building's z0"""
    p=poly if poly.geom_type=="Polygon" else max(poly.geoms,key=lambda g:g.area)
    a=np.asarray(p.exterior.coords); return float(np.min(ground_z(a[:,0],a[:,1])))

# ---------- polygons ----------
def polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type=="Polygon": return [g]
    return [q for p in getattr(g,"geoms",[]) for q in polys(p)]
def earcut(poly):
    """polygon -> (Nx2 verts, Mx3 CCW triangle indices)"""
    poly=shapely.geometry.polygon.orient(poly,1.0)
    rings=[np.asarray(poly.exterior.coords)[:-1,:2]]+[np.asarray(r.coords)[:-1,:2] for r in poly.interiors]
    v=np.vstack(rings).astype("f8"); e=np.cumsum([len(r) for r in rings]).astype("u4")
    t=np.asarray(mapbox_earcut.triangulate_float64(v,e)).reshape(-1,3).astype(int)
    if len(t):
        a,b,c=v[t[:,0]],v[t[:,1]],v[t[:,2]]; cr=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
        t[cr<0]=t[cr<0][:,::-1]
    return v,t
def grid_split(poly, cell=20.0):
    """cut a polygon along a grid so it can be draped on the ground"""
    out=[]
    for p in polys(poly):
        x0,y0,x1,y1=p.bounds
        if x1-x0<=cell and y1-y0<=cell: out.append(p); continue
        xs=np.arange(math.floor(x0/cell)*cell,x1,cell); ys=np.arange(math.floor(y0/cell)*cell,y1,cell)
        cells=shapely.box(*[a.ravel() for a in (lambda X,Y:(X,Y,X+cell,Y+cell))(*np.meshgrid(xs,ys))])
        shapely.prepare(p); cells=cells[shapely.intersects(p,cells)]; inside=shapely.contains_properly(p,cells)
        out+=list(cells[inside])
        for q in shapely.intersection(p,cells[~inside]): out+=[r for r in polys(q) if r.area>1e-3]
    return out

# ---------- materials ----------
PAL = {  # name: (r,g,b sRGB 0-255, roughness, metallic)
 "grass":(92,112,62,.95,0),"grass_dark":(72,92,50,.95,0),"wood_ground":(62,82,44,.95,0),"earth":(120,104,82,.95,0),
 "sand":(196,180,146,.95,0),"mud":(112,98,80,.8,0),"urban":(150,146,138,.95,0),"garden":(112,130,82,.95,0),
 "asphalt":(62,63,66,.9,0),"asphalt_light":(92,92,94,.9,0),"paving":(168,162,152,.85,0),"paving_dark":(120,116,110,.85,0),
 "path":(176,164,142,.9,0),"line_white":(235,235,230,.7,0),"ballast":(110,102,94,.95,0),"rail":(120,112,106,.4,.8),
 "water_bay":(40,54,54,.08,0),"water_sea":(74,80,70,.12,0),"water_river":(54,58,46,.1,0),
 "brick_red":(142,74,56,.9,0),"brick_brown":(120,84,64,.9,0),"brick_buff":(188,160,118,.9,0),"pennant":(118,110,102,.9,0),
 "render_white":(228,224,214,.8,0),"render_cream":(222,208,180,.8,0),"render_grey":(170,170,168,.8,0),
 "portland":(222,216,200,.75,0),"bath":(206,186,148,.8,0),"limestone_old":(172,162,142,.9,0),"terracotta":(140,70,52,.75,0),
 "concrete":(168,166,160,.85,0),"concrete_dark":(112,110,106,.85,0),"slate":(76,78,84,.6,0),"slate_purple":(84,72,82,.6,0),
 "tile_red":(128,74,58,.8,0),"roof_flat":(118,118,116,.9,0),"roof_metal":(160,166,170,.4,.7),"lead":(120,126,130,.5,.4),
 "copper_green":(108,154,134,.6,.2),"bronze":(150,104,62,.35,.85),"steel_white":(236,238,240,.4,.1),"steel":(170,174,178,.3,.9),
 "black_metal":(30,31,33,.5,.5),"gold":(212,168,66,.25,1),"cedar":(152,102,66,.6,0),"wood_dark":(74,52,38,.7,0),
 "glass":(92,122,138,.05,.5),"glass_dark":(34,46,56,.05,.4),"window":(44,54,64,.1,.3),"white_wood":(242,242,238,.6,0),
 "red_seat":(190,30,40,.7,0),"green_seat":(30,120,60,.7,0),"red_paint":(200,30,44,.5,0),"pitch":(78,120,56,.95,0),
 "leaf":(70,102,42,.9,0),"leaf_dark":(52,82,38,.9,0),"leaf_light":(98,114,54,.9,0),"trunk":(88,70,54,.95,0),
}
def srgb(c): c=c/255; return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
def mat(name, rgb=None, rough=.8, metal=0.0, kind=None):
    """shared material by palette name (real-scale brick/slate/stone/etc. detail is added automatically, see materials.py);
    or make your own once: mat('stadium_blue',(20,40,200)) or with a texture: mat('honey_stone',(200,170,120),kind='ashlar')
    kinds: brick rubble ashlar slate render asphalt slabs ground water glass ribs boards leaf plain"""
    import bpy
    m=bpy.data.materials.get(name)
    if m: return m
    if rgb is None: *rgb,rough,metal=PAL[name]; kind=kind or __import__("materials").KIND.get(name,"plain")
    m=bpy.data.materials.new(name)
    if not m.use_nodes: m.use_nodes=True
    b=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"); c=(*[srgb(v) for v in rgb],1)
    b.inputs["Base Color"].default_value=c; b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    m.diffuse_color=c; m.roughness=rough; m.metallic=metal
    if kind: __import__("materials").texture(m,kind,c[:3],rough)
    return m

# ---------- mesh building ----------
class MB:
    """Accumulates geometry into ONE mesh object with many materials. All coords are world metres.
    mb=MB('castle_keep'); mb.prism(poly,z0,z1,'limestone_old',top='slate'); mb.finish(collection)"""
    def __init__(s,name): s.name=name; s.v=[]; s.f=[]; s.m=[]; s.mats=[]
    def _mi(s,m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def add(s,verts,faces,m):
        """raw verts [(x,y,z)] + faces [(i,j,k..)] (CCW seen from outside)"""
        o=len(s.v); s.v+=[tuple(map(float,p)) for p in verts]; k=s._mi(m)
        for f in faces: s.f.append(tuple(int(i)+o for i in f)); s.m.append(k)
    def quad(s,a,b,c,d,m): s.add([a,b,c,d],[(0,1,2,3)],m)
    def flat(s,poly,z,m,up=True):
        for p in polys(poly):
            v,t=earcut(p); s.add([(x,y,z) for x,y in v],t if up else t[:,::-1],m)
    def drape(s,poly,offset,m,cell=20.0):
        """polygon laid on the ground at ground_z+offset"""
        for p in grid_split(poly,cell):
            v,t=earcut(p); z=ground_z(v[:,0],v[:,1])+offset; s.add(np.column_stack([v,z]),t,m)
    def walls(s,poly,z0,z1,m):
        for p in polys(poly):
            p=shapely.geometry.polygon.orient(p,1.0)
            for r in [p.exterior,*p.interiors]:
                a=np.asarray(r.coords)[:-1,:2]; n=len(a)
                s.add([(x,y,z0) for x,y in a]+[(x,y,z1) for x,y in a],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
    def prism(s,poly,z0,z1,m,top=None,bottom=False):
        """vertical extrusion of any shapely (multi)polygon, holes ok"""
        s.walls(poly,z0,z1,m); s.flat(poly,z1,top or m)
        if bottom: s.flat(poly,z0,m,up=False)
    def box(s,cx,cy,z0,lx,ly,h,m,rot=0.0,top=None):
        """box centred on cx,cy; lx along direction rot (radians, CCW from +X)"""
        s.prism(rect(cx,cy,lx,ly,rot),z0,z0+h,m,top,bottom=True)
    def frustum(s,cx,cy,z0,z1,r0,r1,m,n=16,rot=0.0,caps=True):
        """cylinder / cone / n-gon spire (r1=0 for a point)"""
        A=[rot+2*math.pi*i/n for i in range(n)]
        lo=[(cx+r0*math.cos(a),cy+r0*math.sin(a),z0) for a in A]
        if r1<=1e-6: s.add(lo+[(cx,cy,z1)],[(i,(i+1)%n,n) for i in range(n)],m)
        else:
            hi=[(cx+r1*math.cos(a),cy+r1*math.sin(a),z1) for a in A]
            s.add(lo+hi,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+([tuple(range(n,2*n))] if caps else []),m)
        if caps: s.add(lo,[tuple(range(n))[::-1]],m)
    def dome(s,cx,cy,z0,r,h,m,n=24,rings=8):
        """half-ellipsoid"""
        V=[(cx+r*math.cos(p)*math.cos(t),cy+r*math.cos(p)*math.sin(t),z0+h*math.sin(p)) for p in [math.pi/2*k/rings for k in range(rings)] for t in [2*math.pi*i/n for i in range(n)]]
        F=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(rings-1) for i in range(n)]
        V.append((cx,cy,z0+h)); F+=[((rings-1)*n+i,(rings-1)*n+(i+1)%n,len(V)-1) for i in range(n)]; s.add(V,F,m)
    def beam(s,p,q,r,m,n=6):
        """round strut between two 3D points"""
        p,q=np.array(p,float),np.array(q,float); d=q-p; L=np.linalg.norm(d)
        if L<1e-6: return
        d/=L; u=np.cross(d,[0,0,1] if abs(d[2])<.95 else [1,0,0]); u/=np.linalg.norm(u); w=np.cross(d,u)
        c=[r*(math.cos(2*math.pi*i/n)*u+math.sin(2*math.pi*i/n)*w) for i in range(n)]
        s.add([p+k for k in c]+[q+k for k in c],[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))],m)
    def gable(s,cx,cy,z0,lx,ly,h,m,rot=0.0,end=None,over=0.0):
        """pitched roof over an lx*ly rectangle, ridge along lx; end = gable-wall material"""
        c,si=math.cos(rot),math.sin(rot); P=lambda x,y,z:(cx+x*c-y*si,cy+x*si+y*c,z); a,b=lx/2+over,ly/2+over
        s.add([P(-a,-b,z0),P(a,-b,z0),P(a,b,z0),P(-a,b,z0),P(-a,0,z0+h),P(a,0,z0+h)],[(0,1,5,4),(2,3,4,5)],m)
        s.add([P(-a,-b,z0),P(a,-b,z0),P(a,b,z0),P(-a,b,z0),P(-a,0,z0+h),P(a,0,z0+h)],[(1,2,5),(3,0,4)],end or m)
    def hip(s,cx,cy,z0,lx,ly,h,m,rot=0.0,over=0.0):
        """hipped roof, ridge along lx (lx>=ly); lx==ly gives a pyramid"""
        c,si=math.cos(rot),math.sin(rot); P=lambda x,y,z:(cx+x*c-y*si,cy+x*si+y*c,z); a,b=lx/2+over,ly/2+over; r=max(a-b,.01)
        s.add([P(-a,-b,z0),P(a,-b,z0),P(a,b,z0),P(-a,b,z0),P(-r,0,z0+h),P(r,0,z0+h)],[(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4)],m)
    def windows(s,p,q,z0,w,h,n,m="window",out=.06,rows=1,dz=0.0,margin=.5):
        """n window panes per row on the wall from p to q (2D; outside is on the right-hand side going p->q, i.e. CCW outline)"""
        p,q=np.array(p[:2],float),np.array(q[:2],float); L=np.linalg.norm(q-p); d=(q-p)/L; nn=np.array([d[1],-d[0]])*out
        for r in range(rows):
            for i in range(n):
                t=margin+(L-2*margin)*(i+.5)/n; a=p+d*(t-w/2)+nn; b=p+d*(t+w/2)+nn; z=z0+r*dz
                s.quad((*a,z),(*b,z),(*b,z+h),(*a,z+h),m)
    def finish(s,col,smooth=False):
        """create the Blender object and link it to a collection"""
        import bpy
        me=bpy.data.meshes.new(s.name); me.from_pydata(s.v,[],s.f)
        for m in s.mats: me.materials.append(mat(m) if isinstance(m,str) else m)
        me.polygons.foreach_set("material_index",s.m); me.polygons.foreach_set("use_smooth",[smooth]*len(s.f)); me.update()
        o=bpy.data.objects.new(s.name,me); col.objects.link(o); return o
def rect(cx,cy,lx,ly,rot=0.0):
    c,si=math.cos(rot),math.sin(rot)
    return Polygon([(cx+x*c-y*si,cy+x*si+y*c) for x,y in((-lx/2,-ly/2),(lx/2,-ly/2),(lx/2,ly/2),(-lx/2,ly/2))])
def obb(poly):
    """(cx,cy,length,width,rot) of the minimum rotated rectangle, length>=width"""
    a=np.asarray(poly.minimum_rotated_rectangle.exterior.coords)[:4]; e=a[1]-a[0]; f=a[2]-a[1]; L,W=np.hypot(*e),np.hypot(*f)
    if L<W: e,L,W=f,W,L
    c=a.mean(0); return float(c[0]),float(c[1]),float(L),float(W),float(math.atan2(e[1],e[0]))
def new_collection(name):
    import bpy
    c=bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); return c
def reserved():
    """(ids, polygons_xy) that landmark modules claim: generic buildings must skip these"""
    ids,ps=set(),[]
    for f in glob.glob(f"{ROOT}/landmarks/*.json"):
        d=json.load(open(f)); ids|=set(d.get("exclude_ids",[]))
        for p in d.get("exclude_polys_xy",[]): ps.append(Polygon(p))
    return ids,ps
@functools.lru_cache(None)
def _still(id_):
    """level of a lake, dock or basin in the laser survey: the lowest tenth of the readings inside it"""
    import survey
    g=geom_xy(next(r["geometry"] for r in table("water") if r["id"]==id_)); q=g.buffer(-2.5); q=q if q.area>25 else g; b=q.bounds; n=max(8,min(160,int(b[2]-b[0]))); X,Y=np.meshgrid(np.linspace(b[0],b[2],n),np.linspace(b[1],b[3],max(8,min(160,int(b[3]-b[1]))))); k=shapely.contains_xy(q,X,Y)
    if k.sum()<5: return None
    z=survey.dtm(X[k],Y[k]); z=z[np.isfinite(z)]; return float(np.percentile(z,10)) if len(z)>4 else None
def _surveyed(row,poly,x,y):
    if not os.path.exists(DATA+"/survey.json"): return None
    sub,cls=row["subtype"],row["class"]; c=(row.get("names") or {}).get("primary") or ""
    if sub=="ocean" or cls in("sea","bay","ocean") or cls=="swimming_pool" or "Bay" in c: return None
    if sub in("river","stream","canal") or cls in("river","stream","canal"):      # lowest reading within a few metres; ground.py makes it run downhill
        import survey; e=np.arange(-7.5,8,2.5); s=np.stack([survey.dtm(x+a,y+b) for a in e for b in e if a*a+b*b<62]); k=np.isfinite(s).any(0); s=np.where(np.isfinite(s),s,1e9); z=np.partition(s,2,axis=0)[2]; return np.maximum(np.where(k&(z<1e8),z,BAY_Z),BAY_Z)
    z=_still(row["id"]) if poly is None or "Polygon" in poly.geom_type else None
    return None if z is None else np.full(x.shape,max(z,BAY_Z if z>3.5 else z))
def water_z(row, poly, x, y):
    """water surface height at x,y (arrays ok) for a data/water row whose local polygon is poly"""
    x=np.asarray(x,float); y=np.asarray(y,float); sub,cls=row["subtype"],row["class"]; v=_surveyed(row,poly,x,y)
    if v is not None: return v
    if sub in("ocean",) or cls in("sea","bay","ocean"): return np.full(x.shape,SEA_Z)
    if cls in("lake","pond","reservoir","basin","moat","swimming_pool"): 
        return np.full(x.shape,base_z(poly)-(.3 if cls=="swimming_pool" else .8))
    if sub in("river","stream","canal") or cls in("river","stream"):   # tidal-excluded reach is level with the bay, then rises upstream
        up=np.clip((y-1500)/900,0,1); return BAY_Z*(1-up)+np.maximum(ground_z(x,y)-3.0,BAY_Z)*up
    c=poly.representative_point(); return np.full(x.shape, BAY_Z if c.x<1100 or c.y<-3300 else 5.5)

import contextlib
@contextlib.contextmanager
def slot(n=3):
    """machine-wide queue: at most n heavy Blender jobs at once (4 cores, 15 GB shared by everyone)"""
    import fcntl, time, tempfile
    fs=[open(f"{tempfile.gettempdir()}/cardiff_slot{i}","w") for i in range(n)]
    while True:
        for f in fs:
            try: fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: continue
            try: yield
            finally: fcntl.flock(f,fcntl.LOCK_UN)
            return
        time.sleep(.5)
