"""Cardiff's ground: terrain with real holes for the water, water surfaces, banks / quays / foreshore, and land use.

How it fits together
* The land-use map is resolved into a true partition (small over large) before it is draped, so no two polygons ever overlap; the small
  per-layer offsets (0.05-0.2 m above ground_z) are a second safeguard. A base terrain at ground_z lies underneath everything.
* Everything is cut on one adaptive grid (40 / 20 / 10 m, finer where the ground curves), aligned with common.grid_split.
* "ground_holes_xy" rings in landmarks/*.json are left empty (no terrain, land use, banks or rock): that landmark models its own ground.
* Face attributes 'rot' (direction of the plots, stripes...) and 'tint' (one random value per map polygon) drive the materials."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from scipy.spatial import cKDTree
from scipy import ndimage as nd

OFF_LINES = .21
CELL = 5.0

# ======================================================================= materials
def _links(m):
    nt=m.node_tree; return nt.nodes, nt.links, next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED")
def _attr(N, name):
    a=N.new("ShaderNodeAttribute"); a.attribute_type="GEOMETRY"; a.attribute_name=name; return a.outputs["Fac"]
def _tinted(m, k=(.42,.30,.12)):
    """multiply the finished base colour by 1 + tint*k (tint is -0.5..0.5 per map polygon; 0 if a mesh has no such attribute)"""
    N,L,b=_links(m); s=b.inputs["Base Color"].links[0].from_socket
    a=N.new("ShaderNodeVectorMath"); a.operation="MULTIPLY_ADD"; a.inputs[1].default_value=k; a.inputs[2].default_value=(1,1,1); L.new(_attr(N,"tint"),a.inputs[0])
    c=N.new("ShaderNodeVectorMath"); c.operation="MULTIPLY"; L.new(s,c.inputs[0]); L.new(a.outputs[0],c.inputs[1]); L.new(c.outputs[0],b.inputs["Base Color"])
def _rotated(N, L):
    g=N.new("ShaderNodeNewGeometry"); r=N.new("ShaderNodeVectorRotate"); r.rotation_type="Z_AXIS"; L.new(g.outputs["Position"],r.inputs["Vector"])
    n=N.new("ShaderNodeMath"); n.operation="MULTIPLY"; n.inputs[1].default_value=-1; L.new(_attr(N,"rot"),n.inputs[0]); L.new(n.outputs[0],r.inputs["Angle"]); return r.outputs[0], g.outputs["Position"]
def _noise(N, L, v, scale, detail=4, rough=.6):
    n=N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=detail; n.inputs["Roughness"].default_value=rough; L.new(v,n.inputs["Vector"]); return n.outputs[0]
def _rng(N, L, f, a, c, lo=.3, hi=.7):
    n=N.new("ShaderNodeMapRange"); n.inputs[1].default_value=lo; n.inputs[2].default_value=hi; n.inputs[3].default_value=a; n.inputs[4].default_value=c; L.new(f,n.inputs[0]); return n.outputs[0]
def _tone(N, L, c, v):
    n=N.new("ShaderNodeVectorMath"); n.operation="SCALE"; L.new(c,n.inputs[0]); L.new(v,n.inputs["Scale"]); return n.outputs[0]
def _mix(N, L, f, a, c):
    n=N.new("ShaderNodeMix"); n.data_type="RGBA"; i=[s for s in n.inputs if s.type=="RGBA"]; L.new(f,n.inputs[0]); L.new(a,i[0])
    if isinstance(c,tuple): i[1].default_value=(*[srgb(v) for v in c],1)
    else: L.new(c,i[1])
    return next(o for o in n.outputs if o.type=="RGBA")
def _bump(N, L, b, h, s, d):
    n=N.new("ShaderNodeBump"); n.inputs["Strength"].default_value=s; n.inputs["Distance"].default_value=d; L.new(h,n.inputs["Height"]); L.new(n.outputs[0],b.inputs["Normal"])

def plots(name, w, depth, ramp, edge, edge_w):
    """back gardens / yards / allotments: a patchwork of plots lined up with the houses, each its own surface, split by hedges or fences"""
    import bpy
    if bpy.data.materials.get(name): return bpy.data.materials[name]
    m=mat(name,ramp[0][1],.95); N,L,b=_links(m); R,P=_rotated(N,L)
    k=N.new("ShaderNodeTexBrick"); L.new(R,k.inputs["Vector"]); k.offset=0; k.squash=1
    for s,v in(("Color1",(0,0,0,1)),("Color2",(1,1,1,1)),("Mortar",(0,0,0,1)),("Scale",1),("Mortar Size",edge_w),("Mortar Smooth",.4),("Brick Width",w),("Row Height",depth),("Bias",0)): k.inputs[s].default_value=v
    # nudge the plot value with noise so that plots are not one flat tone from end to end
    ad=N.new("ShaderNodeMath"); ad.operation="ADD"; L.new(k.outputs["Color"],ad.inputs[0]); L.new(_rng(N,L,_noise(N,L,P,.32,3),-.17,.17),ad.inputs[1])
    r=N.new("ShaderNodeValToRGB"); L.new(ad.outputs[0],r.inputs[0]); r.color_ramp.interpolation="LINEAR"; e=r.color_ramp.elements
    while len(e)>1: e.remove(e[-1])
    pts=[]
    for i,(p,c) in enumerate(ramp): pts+= [(p+.012,c),((ramp[i+1][0] if i+1<len(ramp) else 1.0)-.012,c)]
    e[0].position=pts[0][0]; e[0].color=(*[srgb(v) for v in pts[0][1]],1)
    for p,c in pts[1:]: q=e.new(p); q.color=(*[srgb(v) for v in c],1)
    C=_tone(N,L,_tone(N,L,r.outputs[0],_rng(N,L,_noise(N,L,P,1.3,6,.7),.62,1.3)),_rng(N,L,_noise(N,L,P,.02,3),.82,1.16))
    C=_mix(N,L,k.outputs[1],C,edge); L.new(C,b.inputs["Base Color"]); _bump(N,L,b,_noise(N,L,P,4,5,.7),.5,.08); _tinted(m,(.2,.16,.1)); return m
def striped(name, rgb, width, amount):
    """mown turf: light and dark stripes along the pitch"""
    import bpy
    if bpy.data.materials.get(name): return bpy.data.materials[name]
    m=mat(name,rgb,.95,0,"ground"); N,L,b=_links(m); s=b.inputs["Base Color"].links[0].from_socket; R,P=_rotated(N,L)
    x=N.new("ShaderNodeSeparateXYZ"); L.new(R,x.inputs[0]); f=N.new("ShaderNodeMath"); f.operation="MULTIPLY"; f.inputs[1].default_value=math.pi/width; L.new(x.outputs[0],f.inputs[0])
    sn=N.new("ShaderNodeMath"); sn.operation="SINE"; L.new(f.outputs[0],sn.inputs[0]); L.new(_tone(N,L,s,_rng(N,L,sn.outputs[0],1-amount,1+amount,-.25,.25)),b.inputs["Base Color"]); _tinted(m); return m
def strata(name, rgb):
    """Penarth Head: near-level beds of red-brown mudstone and pale alabaster"""
    import bpy
    if bpy.data.materials.get(name): return bpy.data.materials[name]
    m=mat(name,rgb,.95,0,"render"); N,L,b=_links(m); s=b.inputs["Base Color"].links[0].from_socket; g=N.new("ShaderNodeNewGeometry")
    v=N.new("ShaderNodeVectorMath"); v.operation="MULTIPLY"; v.inputs[1].default_value=(.012,.012,.9); L.new(g.outputs["Position"],v.inputs[0]); f=_noise(N,L,v.outputs[0],1,5,.65)
    C=_mix(N,L,_rng(N,L,f,0,.75,.54,.66),s,(176,160,142)); C=_mix(N,L,_rng(N,L,f,.7,0,.34,.44),C,(98,74,62)); L.new(C,b.inputs["Base Color"]); _bump(N,L,b,_noise(N,L,g.outputs["Position"],.9,6,.7),.9,.5); return m
SIMPLE = {  # name: (rgb, roughness, texture kind) - muted, photographic tones
 "g_lawn":((102,120,54),.95,"ground"),"g_rough":((116,116,70),.95,"ground"),"g_meadow":((122,122,76),.95,"ground"),"g_farm":((132,122,84),.95,"ground"),
 "g_garden":((96,106,62),.95,"ground"),"g_wood":((74,72,48),.95,"ground"),"g_scrub":((88,92,56),.95,"ground"),"g_shrub":((76,84,50),.95,"ground"),
 "g_churchyard":((94,104,66),.95,"ground"),"g_reedbed":((112,104,68),.95,"ground"),"g_marsh":((104,104,70),.9,"ground"),"g_hard":((128,125,118),.92,"asphalt"),
 "g_yard":((112,110,105),.92,"asphalt"),"g_campus":((132,128,118),.92,"asphalt"),"g_waste":((124,112,92),.95,"ground"),"g_rail":((104,97,88),.95,"asphalt"),
 "g_carpark":((84,83,82),.92,"asphalt"),"g_highway":((92,91,88),.92,"asphalt"),"g_play":((122,102,82),.95,"ground"),"g_court":((88,100,90),.9,"asphalt"),"g_track":((128,82,68),.92,"asphalt"),
 "g_green":((90,116,62),.95,"ground"),"g_wicket":((158,148,108),.95,"ground"),"g_flowers":((104,86,66),.95,"ground"),"g_rock":((112,106,98),.92,"ground"),"g_boulder":((122,117,110),.9,"plain"),
 "g_shingle":((138,130,116),.95,"asphalt"),"g_beach":((158,144,118),.95,"ground"),"g_mud":((98,88,74),.42,"ground"),"g_silt":((106,98,82),.5,"ground"),"g_bank":((86,94,54),.95,"ground"),
 "g_bankearth":((94,86,62),.95,"ground"),"g_weed":((64,64,50),.6,"rubble"),"g_coping":((152,148,138),.85,"render"),"g_line":((186,186,178),.85,"asphalt"),"g_reed":((132,120,74),.95,"plain"),"g_reed2":((98,106,60),.95,"plain"),
}
NOTINT = {"g_line","g_coping","g_weed","g_boulder","g_reed","g_reed2"}
def gm(name):
    import bpy
    m=bpy.data.materials.get(name)
    if m: return m
    if name=="g_resid": return plots(name,7.5,12.5,[(0,(94,106,62)),(.30,(108,112,72)),(.46,(134,128,116)),(.60,(118,110,98)),(.70,(72,82,48)),(.84,(102,90,68)),(.92,(88,98,58))],(66,72,46),.22)
    if name=="g_terrace": return plots(name,5.0,8.0,[(0,(130,125,115)),(.30,(112,108,101)),(.46,(92,100,62)),(.64,(140,132,120)),(.76,(100,90,74)),(.86,(72,82,50))],(108,98,86),.14)
    if name=="g_allot": return plots(name,9.0,24.0,[(0,(94,80,58)),(.28,(88,100,56)),(.52,(112,104,72)),(.68,(74,88,48)),(.84,(120,110,92))],(110,110,72),.5)
    if name=="g_pitch": return striped(name,(88,112,60),5.5,.075)
    if name=="g_cliff": return strata(name,(138,102,82))
    if name in PAL: return mat(name)
    c,r,k=SIMPLE[name]; m=mat(name,c,r,0,k)
    if name not in NOTINT: _tinted(m)
    return m

# land_use / land class -> (material, offset, precedence factor: <1 wins over larger neighbours)
CLS = {
 "residential":("g_resid",.05,4),"garages":("g_yard",.07,1),"retail":("g_hard",.06,3),"commercial":("g_hard",.06,3),"industrial":("g_yard",.06,4),"works":("g_yard",.06,3),"railway":("g_rail",.07,1.5),
 "highway":("g_highway",.07,1),"construction":("g_waste",.07,2),"brownfield":("g_waste",.07,2),"greenfield":("g_rough",.07,2),"military":("g_hard",.05,6),"barracks":("g_hard",.05,6),
 "school":("g_campus",.06,3),"college":("g_campus",.06,3),"kindergarten":("g_campus",.06,2),"education":("g_campus",.06,3),"university":("g_campus",.05,8),"schoolyard":("g_yard",.08,1),
 "hospital":("g_hard",.06,3),"clinic":("g_hard",.06,3),"doctors":("g_hard",.06,3),"religious":("g_churchyard",.08,1),"grave_yard":("g_churchyard",.09,1),"cemetery":("g_churchyard",.09,1),
 "park":("g_lawn",.08,1.5),"dog_park":("g_lawn",.09,1),"recreation_ground":("g_lawn",.08,1.3),"golf_course":("g_lawn",.08,1.3),"grass":("g_lawn",.10,.7),"garden":("g_garden",.10,.7),"flowerbed":("g_flowers",.13,.3),
 "allotments":("g_allot",.09,.8),"orchard":("g_garden",.09,1),"plant_nursery":("g_garden",.09,1),"meadow":("g_meadow",.08,1.2),"farmland":("g_farm",.08,1.2),"farmyard":("g_waste",.08,1),"nature_reserve":("g_rough",.05,9),
 "pitch":("g_pitch",.14,.3),"track":("g_track",.13,.5),"playground":("g_play",.14,.5),"stadium":("g_hard",.07,1),"pedestrian":("paving",.16,.4),
 "wood":("g_wood",.11,.8),"forest":("g_wood",.11,.8),"scrub":("g_scrub",.11,.8),"heath":("g_scrub",.11,.8),"shrubbery":("g_shrub",.12,.5),"grassland":("g_rough",.09,1),
 "wetland":("g_reedbed",.09,.8),"bare_rock":("g_rock",.10,.4),"shingle":("g_shingle",.10,.5),"sand":("g_beach",.10,.5),
}

# ======================================================================= numpy mesh builder
class NM:
    def __init__(s,name): s.name=name; s.V=[]; s.T=[]; s.M=[]; s.R=[]; s.K=[]; s.n=0; s.mats=[]
    def add(s,v,t,m,rot=0.,tint=0.):
        """v (N,3), t (M,3); m = material name or (names, index per triangle)"""
        v=np.asarray(v,float).reshape(-1,3); t=np.asarray(t,int).reshape(-1,3)
        if not len(t): return
        names,idx=(m if isinstance(m,tuple) else ([m],np.zeros(len(t),int)))
        for q in names:
            if q not in s.mats: s.mats.append(q)
        lut=np.array([s.mats.index(q) for q in names]); s.V.append(v); s.T.append(t+s.n); s.n+=len(v); s.M.append(lut[idx])
        s.R.append(np.broadcast_to(rot,len(t)).astype("f4")); s.K.append(np.broadcast_to(tint,len(t)).astype("f4"))
    def quads(s,q,m,rot=0.,tint=0.):
        """q (N,4,3) corners, CCW seen from outside"""
        q=np.asarray(q,float); n=len(q)
        if not n: return
        i=np.arange(n)[:,None]*4; t=np.stack([i+[0,1,2],i+[0,2,3]],1).reshape(-1,3); r2=lambda a:np.repeat(np.broadcast_to(a,n),2)
        if isinstance(m,tuple): m=(m[0],r2(m[1]))
        s.add(q.reshape(-1,3),t,m,r2(rot),r2(tint))
    def finish(s,col,smooth=False,weld=False):
        import bpy
        if not s.V: return None
        V=np.concatenate(s.V); T=np.concatenate(s.T); M=np.concatenate(s.M); R=np.concatenate(s.R); K=np.concatenate(s.K)
        if weld:
            q=np.round(V*500).astype("i8"); q-=q.min(0); key=((q[:,0]*(q[:,1].max()+1)+q[:,1])*(q[:,2].max()+1))+q[:,2]; _,f,inv=np.unique(key,return_index=True,return_inverse=True); V=V[f]; T=inv.reshape(-1)[T]
        ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]); T,M,R,K=T[ok],M[ok],R[ok],K[ok]
        me=bpy.data.meshes.new(s.name); me.vertices.add(len(V)); me.vertices.foreach_set("co",V.astype("f4").ravel()); me.loops.add(T.size); me.loops.foreach_set("vertex_index",T.astype("i4").ravel())
        me.polygons.add(len(T)); me.polygons.foreach_set("loop_start",np.arange(0,T.size,3,dtype="i4"))
        for m in s.mats: me.materials.append(gm(m))
        me.polygons.foreach_set("material_index",M.astype("i4")); me.update(calc_edges=True); me.polygons.foreach_set("use_smooth",np.full(len(T),smooth))
        for nme,a in(("rot",R),("tint",K)):
            if np.any(a): me.attributes.new(nme,"FLOAT","FACE").data.foreach_set("value",a)
        me.validate(); me.update(); o=bpy.data.objects.new(s.name,me); col.objects.link(o); return o

# ======================================================================= grid, draping
def make_cells(R):
    """adaptive squares over the region: 40 m where the ground is nearly plane, else 20, 10 or 5"""
    x0,y0,x1,y1=R; h=40.; X,Y=np.meshgrid(np.arange(math.floor(x0/h)*h,x1,h),np.arange(math.floor(y0/h)*h,y1,h)); X,Y=X.ravel(),Y.ravel()
    def err(X,Y,h):
        t=np.linspace(0,1,5); U,W=[a.ravel() for a in np.meshgrid(t,t)]; Z=ground_z(X[:,None]+U*h,Y[:,None]+W*h); a,b,c,d=(ground_z(X+i*h,Y+j*h)[:,None] for i,j in((0,0),(1,0),(1,1),(0,1)))
        return np.abs(np.where(U>W,a+(b-a)*U+(c-b)*W,a+(c-d)*U+(d-a)*W)-Z).max(1)
    out=[]
    for h,lim in((40.,.08),(20.,.09),(10.,.1),(5.,None)):
        if not len(X): break
        ok=np.ones(len(X),bool) if lim is None else err(X,Y,h)<lim; out.append(np.column_stack([X[ok],Y[ok],np.full(ok.sum(),h)]))
        X,Y=X[~ok],Y[~ok]; k=h/2; X=np.concatenate([X,X+k,X,X+k]); Y=np.concatenate([Y,Y,Y+k,Y+k])
    return np.concatenate(out)
def boxes(c): return shapely.box(c[:,0],c[:,1],c[:,0]+c[:,2],c[:,1]+c[:,2])
def arr(L):
    a=np.empty(len(L),object); a[:]=L; return a
def mpoly(g):
    """polygon part of any geometry (overlay does not accept mixed collections)"""
    if g.geom_type in("Polygon","MultiPolygon"): return g
    return MultiPolygon(polys(g))
def split(G, src, cells_, tree=None):
    """cut geometries G by square cells -> (pieces, source index, cell index, whole-cell flag)"""
    B=boxes(cells_); tree=tree or shapely.STRtree(B); shapely.prepare(G); gi,ci=tree.query(G,predicate="intersects"); inside=shapely.covers(G[gi],B[ci])
    a=~inside; p=shapely.intersection(G[gi[a]],B[ci[a]]); pp,k=shapely.get_parts(p,return_index=True); ok=(shapely.get_type_id(pp)==3)&(shapely.area(pp)>.02)
    return np.concatenate([B[ci[inside]],pp[ok]]),np.concatenate([src[gi[inside]],src[gi[a]][k[ok]]]),np.concatenate([ci[inside],ci[a][k[ok]]]),np.concatenate([np.ones(inside.sum(),bool),np.zeros(ok.sum(),bool)])
def triangulate(P):
    """many small polygons -> one (xy, triangles, polygon index) set, all CCW"""
    Z=(np.zeros((0,2)),np.zeros((0,3),int),np.zeros(0,int))
    if not len(P): return Z
    simple=shapely.get_num_interior_rings(P)==0; V=[];T=[];I=[];n=0; ear=mapbox_earcut.triangulate_float64
    xy,ix=shapely.get_coordinates(shapely.get_exterior_ring(P),return_index=True); st=np.searchsorted(ix,np.arange(len(P)+1))
    for i in range(len(P)):
        v=xy[st[i]:st[i+1]-1]
        if len(v)<3: continue
        if not simple[i]:
            rr=[v]+[shapely.get_coordinates(q)[:-1] for q in P[i].interiors]; e=np.cumsum([len(r) for r in rr]).astype("u4"); v=np.vstack(rr)
        else: e=np.array([len(v)],"u4")
        t=np.asarray(ear(np.ascontiguousarray(v),e)).reshape(-1,3).astype(int)
        if len(t): V.append(v); T.append(t+n); I.append(np.full(len(t),i)); n+=len(v)
    if not V: return Z
    V=np.concatenate(V); T=np.concatenate(T); a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; cr=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
    T[cr<0]=T[cr<0][:,::-1]; ok=np.abs(cr)>1e-7; return V,T[ok],np.concatenate(I)[ok]
class Drape:
    def __init__(s,R):
        s.R=R; s.cells=make_cells(R); s.tree=shapely.STRtree(boxes(s.cells)); x0,y0,x1,y1=R; h=320.
        X,Y=np.meshgrid(np.arange(math.floor(x0/h)*h,x1,h),np.arange(math.floor(y0/h)*h,y1,h)); s.big=np.column_stack([X.ravel(),Y.ravel(),np.full(X.size,h)])
    def cut(s,G):
        """polygons -> pieces no larger than a grid cell"""
        parts,src=shapely.get_parts(G,return_index=True); ok=shapely.get_type_id(parts)==3; parts,src=parts[ok],src[ok]
        big=shapely.get_num_coordinates(parts)>150
        if big.any(): p,i,_,_=split(parts[big],src[big],s.big); parts,src=np.concatenate([parts[~big],p]),np.concatenate([src[~big],i])
        return split(parts,src,s.cells,s.tree)

# ======================================================================= water
def tags(r): return dict(r["source_tags"] or [])
def ground_holes(key="ground_holes_xy"):
    """areas whose ground (or, with water_holes_xy, whose water) a landmark module supplies itself"""
    ps=[]
    for f in sorted(glob.glob(f"{ROOT}/landmarks/*.json")):
        try: ps+=[shapely.make_valid(Polygon(r)) for r in json.load(open(f)).get(key) or [] if len(r)>2]
        except (ValueError,OSError) as e: print("GROUND: cannot read",f,e)
    return mpoly(shapely.union_all(ps,grid_size=.01)) if ps else Polygon()
class Body:
    def __init__(s,kind,poly,z,m): s.kind,s.poly,s.zf,s.mat=kind,poly,z,m
    def z(s,x,y): return s.zf(np.asarray(x,float),np.asarray(y,float))
const=lambda h:(lambda x,y:np.full(np.shape(x),float(h)))
below=lambda h:(lambda x,y:ground_z(x,y)-h)
def _river_level(line, row):
    """water_z sampled on the centreline and never rising downstream, so the surface is level from bank to bank"""
    line=shapely.segmentize(line,8.0); a=shapely.get_coordinates(line); z=np.asarray(water_z(row,None,a[:,0],a[:,1]))
    z=nd.gaussian_filter1d(z,6,mode="nearest")
    if z[0]<z[-1]: a,z=a[::-1],z[::-1]
    z=np.minimum.accumulate(z); t=cKDTree(a)
    def f(x,y):
        d,i=t.query(np.column_stack([np.ravel(x),np.ravel(y)]),k=4); w=1/(d+2)**2; return ((z[i]*w).sum(1)/w.sum(1)).reshape(np.shape(x))
    return f
def water_bodies():
    """disjoint water polygons with a level function each. Order matters: earlier bodies win where the map overlaps itself."""
    W=table("water"); bx=sbox(*bounds_xy()).buffer(80); G=[(r,shapely.make_valid(geom_xy(r["geometry"]))) for r in W]; G=[(r,g) for r,g in G if g.intersects(bx)]
    P=[(r,mpoly(g)) for r,g in G if g.area>0]; Ln=[(r,g) for r,g in G if g.geom_type=="LineString"]; out=[]
    def add(kind,g,z,m): out.append(Body(kind,g,z,m))
    bay=next(g for r,g in P if pname(r)=="Cardiff Bay")
    main={n:shapely.line_merge(shapely.union_all([g for r,g in Ln if pname(r)==n])) for n in("River Taff","River Ely")}; rrow=next(r for r,g in Ln if pname(r)=="River Taff")
    used=set()
    for n,half in(("River Taff",22.),("River Ely",7.5)):
        ln=main[n]; pol=[(r,g) for r,g in P if r["class"]=="river" and g.intersects(ln)]; U=shapely.union_all([g for _,g in pol]); used|={id(r) for r,_ in pol}
        gaps=[l for l in shapely.get_parts(ln.difference(U.union(bay).buffer(.5))) if l.length>4]; fill=[]
        for l in gaps:                       # reaches the map leaves out, e.g. under Castle Street and the railway bridges
            near=U.intersection(l.buffer(26))
            fill.append(near.convex_hull if l.length<80 and len(polys(near))>1 else l.buffer(half,cap_style="round"))
        zf=_river_level(ln if ln.geom_type=="LineString" else max(ln.geoms,key=lambda q:q.length),rrow)
        add("river",shapely.union_all([U,*fill]),zf,"water_river")
    add("bay",bay,const(BAY_Z),"water_bay")
    lake=("lake","pond","reservoir","basin","moat"); import survey
    def still(kind,g,z,m):
        """still water at its surveyed level (the lower quarter of the laser's returns); where it lies deep in the ground the banks climb outwards from the mapped edge"""
        q=next((g.buffer(-d) for d in(2.5,.8) if g.buffer(-d).area>15),g); a,b,c,d=q.bounds; X,Y=np.meshgrid(np.arange(a,c,max(.7,(c-a)/160)),np.arange(b,d,max(.7,(d-b)/160))); i=shapely.contains_xy(q,X,Y); v=np.asarray(survey.dtm(X[i],Y[i]),float) if survey.have() and i.any() else np.zeros(0); v=v[np.isfinite(v)]; top=float(base_z(g))
        if len(v)>12 and np.subtract(*np.percentile(v,[75,25]))<.7: z=min(round(float(np.percentile(v,25)),1),top-.15)
        if kind!="lake" and top-z>1.2:
            wide=g.buffer(4.6).difference(shapely.union_all([o for _,o in P if o is not g and o.intersects(g.buffer(5))]).buffer(1))
            if not any(shapely.box(*bb).intersects(wide) and geom_xy(r["geometry"]).intersects(wide) for r in table("building") for bb in [geom_xy(r["geometry"]).bounds] if abs(bb[0]-a)<120 and abs(bb[1]-b)<120): kind,g="pit",mpoly(wide)
        add(kind,g,const(z),m)
    for r,g in sorted(P,key=lambda q:-q[1].area):
        c,n=r["class"],pname(r); q=g.representative_point()
        if id(r) in used or n=="Cardiff Bay" or c=="swimming_pool" or r["subtype"]=="physical" or (r["level"] or 0)<0: continue
        if r["subtype"]=="ocean": add("sea",g.intersection(bx),const(SEA_Z),"water_sea")
        elif n and c=="water": add("dock",g,const(float(water_z(r,g,np.array([q.x]),np.array([q.y]))[0])),"water_bay")          # docks, locks, marina
        elif c=="basin" and g.area>50000: add("dock",g,const(base_z(g)-.8),"water_bay")                                       # Bute East Dock
        elif c=="water" and q.y<-3200 and g.distance(bay)<80 and q.x>700: add("dock",g,const(BAY_Z),"water_bay")               # barrage sluices, fish pass
        elif c=="water" and not n and 100<g.area and g.length**2/g.area>150: add("feeder",g,below(1.3),"water_river")           # long thin unnamed pieces of the Dock Feeder
        elif c=="water" and -330<q.x<-200 and 570<q.y<690: still("moat",g,base_z(g)-.8,"water_river")                    # the keep's moat
        elif c in("canal",): add("feeder",g,below(1.3),"water_river")
        elif c in("river","stream"): add("stream",g,below(.9),"water_river")
        elif c=="moat": still("moat",g,base_z(g)-.8,"water_river")
        elif c in lake+("water",) and g.area>140: still("lake" if g.area>50000 else "pond",g,base_z(g)-(.8 if g.area>1000 else .5),"water_river" if g.area<50000 else "water_bay")
    half={"Dock Feeder Canal":2.7,"Junction Canal":3.5,"Roath Brook":1.8,"Cadoxton River":2.4,"Whitchurch Brook":1.3,"Nant-fawr":1.6,"Nant y Wedal":1.2,"East Brook":1.2,"Nant Cydfin":1.2}
    for r,g in Ln:
        n,t=pname(r),tags(r)
        if n in main or (r["level"] or 0)<0 or "tunnel" in t or t.get("intermittent")=="yes" or r["class"] in("drain","ditch"): continue
        if n not in half and (g.length<100 or r["class"]=="canal"): continue
        h=half.get(n,.9); f=n in("Dock Feeder Canal","Junction Canal"); add("feeder" if f else "stream",g.buffer(h,cap_style="round" if f else "flat"),below(1.3 if f else .9),"water_river")
    done=ground_holes("water_holes_xy"); done=None if done.is_empty else done; res=[]
    for b in out:                              # make them disjoint, on a 1 cm grid so that shared edges match exactly
        g=shapely.set_precision(b.poly,.01)
        if done is not None: g=shapely.difference(g,done,grid_size=.01)
        g=shapely.union_all([p for p in polys(g) if p.area>15 and p.buffer(-.4).area>0])
        if g.is_empty: continue
        b.poly=g; res.append(b); done=g if done is None else shapely.union(done,g,grid_size=.01)
    return res,mpoly(done if ground_holes('water_holes_xy').is_empty else shapely.union_all([b.poly for b in res],grid_size=.01))

# ----------------------------------------------------------------------- banks
def ring_points(a, step):
    """closed ring -> points with every grid crossing added and no gap longer than step"""
    out=[]
    for p,q in zip(a[:-1],a[1:]):
        d=q-p; L=np.hypot(*d)
        if L<1e-6: continue
        t=[0.]
        for k in(0,1):
            if abs(d[k])>1e-9:
                lo,hi=sorted((p[k],q[k])); g=np.arange(math.ceil(lo/CELL)*CELL,hi,CELL); t+=list((g-p[k])/d[k])
        t+=list(np.arange(1,math.ceil(L/step))/math.ceil(L/step)); t=np.unique(np.clip(t,0,1)); t=t[t<1-1e-6]; t=t[np.concatenate([[True],np.diff(t)*L>.05])]; out.append(p+t[:,None]*d)
    return np.concatenate(out) if out else np.zeros((0,2))
def vnoise(x,y,scale,seed=0):
    """cheap smooth value noise, 0..1"""
    r=np.random.default_rng(seed).random((257,257)); u=np.asarray(x)/scale; v=np.asarray(y)/scale; i=np.floor(u).astype(int); j=np.floor(v).astype(int); a=u-i; b=v-j; a=a*a*(3-2*a); b=b*b*(3-2*b); g=lambda p,q:r[p%256,q%256]
    return (g(i,j)*(1-a)+g(i+1,j)*a)*(1-b)+(g(i,j+1)*(1-a)+g(i+1,j+1)*a)*b

STY = ["quay","slope","rock","cliff","kerb","city"]
WIDTH = {"quay":.0,"slope":5.5,"rock":7.0,"cliff":13.0,"kerb":.0,"city":5.0}
def edge_styles(p, g, k, nat, rock):
    """what the water's edge is made of at each point (index into STY)"""
    n=len(p); s=np.zeros(n,int); pt=shapely.points(p); x,y=p[:,0],p[:,1]
    def near(tree,d):                      # prepared polygons on the left: the tree's own dwithin is slow for big woods
        a,b=tree.query(shapely.box(x-d,y-d,x+d,y+d)); m=np.zeros(n,bool); m[a[shapely.dwithin(tree.geometries[b],pt[a],d)]]=True; return m
    isn,isr=near(nat,5.),near(rock,7.)
    s[(k=="bay")&isn]=1; s[(k=="bay")&isr]=2; s[(k=="dock")&isr&(y<-3000)]=2
    s[k=="river"]=1; s[(k=="river")&(y>-620)&(y<445)&(x>-620)&(x<-150)]=5; s[(k=="river")&isr]=2
    s[k=="sea"]=2; s[(k=="sea")&(g>12)]=3; s[(k=="sea")&(((x>1140)&(x<1300)&(y>-2740))|((x>795)&(x<885)&(y<-3255)&(y>-3500)))]=0     # lock mouths are quays
    s[k=="lake"]=4; s[np.isin(k,["pond","moat","stream","pit"])]=1; s[k=="feeder"]=4; s[(k=="feeder")&isn]=1
    return s
def banks(res, U, H, R, col):
    mb=NM("ground_banks"); rk=NM("ground_quays"); rng=np.random.default_rng(5); stones=[]
    LU=[(r["class"],r["geometry"]) for r in table("land")+table("land_use")]; pick=lambda c:[g for g in(shapely.make_valid(geom_xy(w)) for k,w in LU if k in c) if "Polygon" in g.geom_type]
    nat=shapely.STRtree(pick(("wood","forest","scrub","wetland","grass","park","meadow","shrubbery","recreation_ground","nature_reserve"))); rock=shapely.STRtree(pick(("bare_rock","shingle"))); shapely.prepare(nat.geometries); shapely.prepare(rock.geometries)
    tree=shapely.STRtree([b.poly for b in res]); shapely.prepare(U); bd=U.boundary; shapely.prepare(bd); x0,y0,x1,y1=R; W=sbox(x0-15,y0-15,x1+15,y1+15); lim=bounds_xy(); shapely.prepare(H)
    for poly in polys(U):
        for ring,ext in[(poly.exterior,1)]+[(i,0) for i in poly.interiors]:
            if not ring.intersects(W): continue
            a=shapely.get_coordinates(shapely.geometry.polygon.orient(Polygon(ring),1.0 if ext else -1.0).exterior)          # water always on the left
            p=ring_points(a,6.0); n=len(p)
            if n<4: continue
            bi=tree.nearest(shapely.points(p)); w=np.zeros(n); kind=np.array([res[i].kind for i in bi])
            for i in np.unique(bi): q=bi==i; w[q]=res[i].z(p[q,0],p[q,1])
            g=ground_z(p[:,0],p[:,1]); st=edge_styles(p,g,kind,nat,rock); names=np.array(STY)[st]
            # inward normals from a lightly smoothed outline
            sm=1.5 if np.isin(kind,["sea","river"]).any() else .6; t=nd.gaussian_filter1d(np.roll(p,-1,0)-np.roll(p,1,0),sm,axis=0,mode="wrap"); t/=np.maximum(np.hypot(*t.T),1e-9)[:,None]; nn=np.column_stack([-t[:,1],t[:,0]])
            D=np.array([WIDTH[k] for k in names]); D[(kind=="sea")&(st==2)]=12.; D[np.isin(kind,["pond","moat"])&(st==1)]=1.6; D[np.isin(kind,["stream","feeder"])&(st==1)]=.9
            D*=.8+.45*vnoise(p[:,0],p[:,1],23.,3); D[kind=="pit"]=4.6
            for _ in range(5):                                          # narrow channels and tight corners get narrower banks
                bad=D>.05; qp=shapely.points(p+nn*(D*2.2)[:,None]); bad&=~(shapely.contains(U,qp)&(shapely.distance(bd,qp)>D*1.5))
                if not bad.any(): break
                D[bad]*=.55
            D=nd.uniform_filter1d(nd.minimum_filter1d(D,3,mode="wrap"),5,mode="wrap")
            j=np.roll(np.arange(n),-1); mid=(p+p[j])/2; m=(p[:,0]>=x0-12)&(p[:,0]<=x1+12)&(p[:,1]>=y0-12)&(p[:,1]<=y1+12)&(mid[:,0]>lim[0]-1)&(mid[:,0]<lim[2]+1)&(mid[:,1]>lim[1]-1)&(mid[:,1]<lim[3]+1)
            if not H.is_empty: m&=~shapely.dwithin(H,shapely.points(mid),.3)                       # the landmark builds its own edge there
            if not m.any(): continue
            Hh=g-w; N1,N2=vnoise(p[:,0],p[:,1],9.,1)-.5,vnoise(p[:,0],p[:,1],4.,2)-.5; tint=float(rng.random()-.5)*.5
            def strip(sel,rows,mats,B):
                """rows = [(inset, z)] going from the land to under water"""
                i=np.nonzero(sel&m)[0]; k=j[i]
                if not len(i): return
                P=lambda q,d,z:np.column_stack([p[q]+nn[q]*np.broadcast_to(d,n)[q][:,None],np.broadcast_to(z,n)[q]])
                for (d0,z0),(d1,z1),mt in zip(rows[:-1],rows[1:],mats): B.quads(np.stack([P(i,d0,z0),P(k,d0,z0),P(k,d1,z1),P(i,d1,z1)],1),mt,0.,tint+.5*N1[i] if B is mb else 0.)
            q=st==0; low=np.minimum(w+.55,g-.35)
            strip(q,[(-.55,g+.0),(-.55,g+.17),(.10,g+.17),(.10,g-.16),(0.,g-.16),(0.,low),(0.,w-1.2)],["g_coping"]*4+["pennant","g_weed"],rk)
            q=st==4; strip(q,[(-.35,g+.0),(-.35,g+.13),(.05,g+.13),(.05,g-.12),(0.,g-.12),(0.,np.minimum(w+.12,g-.2)),(0.,w-1.0)],["g_coping"]*4+["pennant","g_weed"],rk)
            q=st==1; y=w+.18+.35*N2*np.minimum(Hh,1.); strip(q,[(-.9,g+.07),(.06*D,g-.06),(.45*D+N1*.12*D,w+Hh*(.50+.22*N1)),(.76*D+N2*.2*D,np.minimum(y,g-.1)),(D,w-.8)],["g_bank","g_bank","g_bankearth","g_mud"],mb)
            q=st==5; strip(q,[(-.45,g+.0),(-.45,g+.95),(.0,g+.95),(.02,g-1.0)],["g_coping","g_coping","pennant"],rk)           # low embankment wall, then a planted slope
            strip(q,[(.0,g-.9),(.42*D+N1*.12*D,w+Hh*(.40+.2*N1)),(.76*D+N2*.2*D,y),(D,w-.8)],["g_bank","g_bankearth","g_mud"],mb)
            q=st==2; strip(q,[(-1.4,g+.06),(.05*D,g-.12),(.38*D+N1*.1*D,w+Hh*(.60+.16*N2)),(.72*D+N2*.1*D,w+Hh*.2+.3*N1),(D,w-1.)],["g_rock"]*4,mb)
            q=st==3; strip(q,[(-2.2,g+.07),(.03*D,g-.4),(.14*D+N1*.08*D,w+Hh*(.62+.1*N2)),(.30*D+N2*.08*D,w+np.minimum(Hh*.25,4)),(.68*D,w+1.1+.5*N1),(1.25*D,w-.8)],["g_bank","g_cliff","g_cliff","g_cliff","g_shingle"],mb)
            # a quay that turns into a sloping bank ends in a masonry wing wall
            pv=np.roll(np.arange(n),1); wall=np.isin(st,(0,4)); prof={1:[(0*D,g),(.06*D,g-.06),(.45*D+N1*.12*D,w+Hh*(.50+.22*N1)),(.76*D+N2*.2*D,np.minimum(y,g-.1)),(D,w-.8)],2:[(0*D,g),(.05*D,g-.12),(.38*D+N1*.1*D,w+Hh*(.60+.16*N2)),(.72*D+N2*.1*D,w+Hh*.2+.3*N1),(D,w-1.)],
                3:[(0*D,g),(.03*D,g-.4),(.14*D+N1*.08*D,w+Hh*(.62+.1*N2)),(.30*D+N2*.08*D,w+np.minimum(Hh*.25,4)),(.68*D,w+1.1+.5*N1),(1.25*D,w-.8)],5:[(0*D,g-.9),(.42*D+N1*.12*D,w+Hh*(.40+.2*N1)),(.76*D+N2*.2*D,y),(D,w-.8)]}
            for i in np.nonzero((m|m[pv])&(wall!=wall[pv]))[0]:
                c=[(float(d[i]),float(z[i])) for d,z in prof[int(st[pv[i]] if wall[i] else st[i])]]; lo=float(w[i])-1.3; o=lambda d,z:(p[i,0]+nn[i,0]*d,p[i,1]+nn[i,1]*d,z)
                rk.quads(np.array([[o(d0,z0+.12),o(d1,z1+.12),o(d1,min(lo,z1)),o(d0,lo)] for (d0,z0),(d1,z1) in zip(c[:-1],c[1:])]),"pennant",0.,0.)
            for i in np.nonzero(m&(st==2))[0]:                          # armour stone
                L=float(np.hypot(*(p[j[i]]-p[i]))); c=rng.poisson(L*D[i]*(.20 if kind[i]=="sea" else .24))
                for _ in range(c):
                    u,v=rng.random(),rng.beta(1.3,1.3)*.86; f=float(np.interp(v,[0,.05,.38,.72,1],[1,.97,.60,.2,-.1])); o=p[i]+(p[j[i]]-p[i])*u+nn[i]*v*D[i]; stones.append((o[0],o[1],w[i]+Hh[i]*f,.45+.75*rng.random()**2))
    if stones:
        S=np.array(stones); S=S if H.is_empty else S[~shapely.dwithin(H,shapely.points(S[:,:2]),.5)]
        if len(S): boulders(S,rng,rk)
    gates(res,rk,R,H); mb.finish(col,smooth=True,weld=True); rk.finish(col)
def boulders(S, rng, mb):
    """angular quarried blocks: jittered, squashed cubes"""
    c=np.array([(x,y,z) for z in(-1,1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))],float); F=np.array([(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]); n=len(S)
    v=c[None]*rng.uniform(.62,1.,(n,8,3))*rng.uniform((.8,.6,.45),(1.2,.95,.75),(n,3))[:,None]*S[:,3][:,None,None]*.72
    a,b=rng.uniform(0,6.28,n),rng.normal(0,.35,n); ca,sa,cb,sb=np.cos(a)[:,None],np.sin(a)[:,None],np.cos(b)[:,None],np.sin(b)[:,None]
    x,y,z=v[...,0]*cb+v[...,2]*sb,v[...,1],-v[...,0]*sb+v[...,2]*cb; v=np.stack([x*ca-y*sa,x*sa+y*ca,z],-1)+S[:,None,:3]
    mb.add(v.reshape(-1,3),(F[None]+np.arange(n)[:,None,None]*8).reshape(-1,3),"g_boulder")
def gates(res, mb, R, H):
    """where two waters at different levels meet: a dark timber/steel gate across the opening, or a little weir on streams"""
    t=shapely.STRtree([b.poly for b in res]); W=sbox(*R)
    for i,a in enumerate(res):
        for k in t.query(a.poly,predicate="dwithin",distance=.03):
            if k<=i: continue
            b=res[k]; s=a.poly.boundary.intersection(b.poly.buffer(.04))
            if s.length<1 or not s.intersects(W) or(not H.is_empty and s.distance(H)<1.5): continue
            c=s.centroid; za,zb=float(a.z(c.x,c.y)),float(b.z(c.x,c.y))
            if abs(za-zb)<.35: continue
            if a.kind in("stream","feeder") or b.kind in("stream","feeder","river"): g,m,top=s.buffer(.35),"pennant",max(za,zb)-.05
            else: g,m,top=s.buffer(.45,cap_style="flat"),"wood_dark",max(za,zb)+.75
            q=MB("x"); q.prism(g,min(za,zb)-1,top,m)
            for f in q.f: mb.add(np.array([q.v[x] for x in f]),[(0,x,x+1) for x in range(1,len(f)-1)],m)

# ----------------------------------------------------------------------- tidal foreshore
def foreshore(res, H, R, col):
    """beach, saltmarsh and mud exposed on the seaward side at mid tide"""
    allsea=shapely.union_all([b.poly for b in res if b.kind=="sea"]); sea=allsea.intersection(sbox(*R))
    if sea.is_empty or sea.area<1: return
    if not H.is_empty: sea=sea.difference(H)
    land=mpoly(sbox(*bounds_xy()).buffer(300).difference(allsea).intersection(sbox(*bounds_xy()).buffer(60))); shapely.prepare(land); mb=NM("ground_foreshore"); jobs=[]; done=[Polygon()]
    dl=lambda x,y:shapely.distance(land,shapely.points(x,y))
    h=8.; x0,y0,x1,y1=sea.bounds; X,Y=np.meshgrid(np.arange(math.floor(x0/h)*h,x1,h),np.arange(math.floor(y0/h)*h,y1,h)); C=np.column_stack([X.ravel(),Y.ravel(),np.full(X.size,h)]); shapely.prepare(sea); C=C[shapely.intersects(sea,boxes(C))]
    def lay(g,m,zf):
        q=mpoly(g.difference(done[0])); done[0]=done[0].union(mpoly(g)); q=arr(polys(q))
        if len(q): p,_,_,_=split(q,np.zeros(len(q),int),C); v,t,_=triangulate(p); mb.add(np.column_stack([v,zf(v[:,0],v[:,1])]),t,m,0.,.1)
    for r in table("land"):
        if r["class"] not in("wetland","shingle","sand"): continue
        g=mpoly(shapely.make_valid(geom_xy(r["geometry"]))); flats=r["class"]=="wetland" and g.area>2e5
        if not g.intersects(sea): continue
        g=mpoly(g.intersection(sea)); g=mpoly(g.intersection(land.buffer(120))) if flats else g
        if g.area>100: jobs.append((g.area,g,"g_silt" if flats else {"wetland":"g_marsh","shingle":"g_shingle","sand":"g_beach"}[r["class"]]))
    for _,g,m in sorted(jobs,key=lambda q:q[0]):
        if m=="g_silt": lay(g,m,lambda x,y:SEA_Z+np.interp(dl(x,y),[0,14,60,118],[1.5,1.0,.28,-.5])+.55*(vnoise(x,y,34,7)-.5)+.25*(vnoise(x,y,9,8)-.5))
        elif m=="g_marsh":
            eb=g.boundary; shapely.prepare(eb); shapely.prepare(g)
            lay(g,m,lambda x,y:SEA_Z+.15+1.15*np.clip(np.maximum(shapely.distance(eb,shapely.points(x,y))/16,1-dl(x,y)/30),0,1)+.4*(vnoise(x,y,13,9)-.5))
            lay(mpoly(g.buffer(24).intersection(sea).difference(g)),"g_mud",lambda x,y:SEA_Z+np.interp(shapely.distance(g,shapely.points(x,y)),[0,8,24],[.35,.2,-.45])+.3*(vnoise(x,y,11,4)-.5))
        else: lay(g,m,lambda x,y:SEA_Z+np.interp(dl(x,y),[0,10,45,75],[3.2,2.2,.1,-.8])+.25*(vnoise(x,y,8,6)-.5))
    mb.finish(col,smooth=True,weld=True)

# ======================================================================= land use
def orient():
    """direction (radians) of the plots at each point, from the nearest buildings; also all building centres and areas"""
    B=[b for b in table("building") if not b["is_underground"]]; g=shapely.transform(shapely.from_wkb([b["geometry"] for b in B]),lambda a:np.column_stack(ll2xy(a[:,0],a[:,1])))
    o=shapely.oriented_envelope(g); ok=shapely.get_type_id(o)==3; o=o[ok]; a=shapely.get_coordinates(o).reshape(-1,5,2); e,f=a[:,1]-a[:,0],a[:,2]-a[:,1]; le,lf=np.hypot(*e.T),np.hypot(*f.T)
    L=np.where((le>=lf)[:,None],e,f); n=np.maximum(le,lf); w=np.minimum(le,lf); r=np.arctan2(L[:,1],L[:,0])+np.where(n>18,0,math.pi/2); c=shapely.get_coordinates(shapely.centroid(o)); area=shapely.area(g[ok]); keep=(n>5)&(w>3)
    return cKDTree(c[keep]),np.mod(r[keep],math.pi),c,area
def partition(G, prec, water):
    """small over large: give every polygon only what nothing more specific covers"""
    order=np.argsort(prec,kind="stable"); rank=np.empty(len(G),int); rank[order]=np.arange(len(G)); t=shapely.STRtree(G); a,b=t.query(G,predicate="intersects"); k=rank[b]<rank[a]; a,b=a[k],b[k]
    s=np.argsort(a,kind="stable"); a,b=a[s],b[s]; st=np.searchsorted(a,np.arange(len(G)+1)); shapely.prepare(water); wet=shapely.intersects(water,G); out=np.empty(len(G),object)
    for i in range(len(G)):
        g=G[i]; h=b[st[i]:st[i+1]]
        if len(h):
            c=G[h]; g=shapely.difference(g,mpoly(shapely.union_all(c)) if len(c)>1 else c[0])
        if wet[i] and not g.is_empty: g=shapely.difference(mpoly(g),water)
        out[i]=mpoly(g)
    return out
def land_rows(R):
    """[(polygon, class, row)] of the land-use map inside the region"""
    bx=sbox(*R); out=[]
    for r in table("land_use")+table("land"):
        c=r["class"]
        if c not in CLS or (r["level"] or 0)!=0: continue
        if c=="pitch" and tags(r).get("indoor")=="yes": continue
        out.append((r["geometry"],c,r))
    for r in table("infrastructure"):
        if r["class"]=="parking" and tags(r).get("parking") in(None,"surface","street_side","lane") and (r["level"] or 0)==0: out.append((r["geometry"],"parking",r))
    g=shapely.make_valid(shapely.transform(shapely.from_wkb([o[0] for o in out]),lambda a:np.column_stack(ll2xy(a[:,0],a[:,1])))); ok=np.isin(shapely.get_type_id(g),(3,6,7))&shapely.intersects(bx,g)&(shapely.area(g)>2)
    res=[(mpoly(shapely.intersection(mpoly(shapely.make_valid(shapely.simplify(g[i],.12))),bx)),out[i][1],out[i][2]) for i in np.nonzero(ok)[0]]; return [q for q in res if not q[0].is_empty]
def sport(r): return (tags(r).get("sport") or "").split(";")[0]
def pitch_mat(r, g):
    s=sport(r); hard=r["surface"]=="recreation_paved"
    if s=="bowls": return "g_green"
    if s=="skateboard": return "g_hard"
    if s in("tennis","basketball","netball") and r["surface"]!="recreation_grass": return "g_court"
    return "g_court" if hard and g.area<4000 else "g_pitch"
def seen_green(R):
    """grass as the satellite sees it (data/green.npz, June 2023): smooth outlines of open ground that is green, not under trees or roofs"""
    if not os.path.exists(f"{DATA}/green.npz"): return []
    import rasterio.features as rf; from affine import Affine; from survey import have, above
    q=np.load(f"{DATA}/green.npz"); v=nd.zoom(q["v"],4,order=1,grid_mode=True,mode="nearest"); x0,y1=float(q["x0"]),float(q["y1"]); T=Affine(2.5,0,x0,0,-2.5,y1)
    G=shapely.simplify(shapely.buffer(shapely.buffer(arr([shapely.geometry.shape(s) for s,k in rf.shapes((v>.52).astype("u1"),mask=v>.52,transform=T)]),4.5),-6),.8); out=[]
    return [g for m in G for g in polys(mpoly(m).intersection(sbox(*R))) if g.area>260]
def surfaces(D, R, U, H, col):
    rows=land_rows(R); base=NM("ground_base"); lu=NM("ground_landuse"); kt,krot,bc,barea=orient(); rng=np.random.default_rng(11); NL=U if H.is_empty else mpoly(shapely.union(U,H,grid_size=.01))
    # built-up density on a 20 m raster (footprint share), for telling yards from gardens and town from country
    x0,y0,x1,y1=bounds_xy(); nx,ny=int((x1-x0)/20)+1,int((y1-y0)/20)+1; den=np.zeros((ny,nx)); ix=((bc[:,0]-x0)/20).astype(int); iy=((bc[:,1]-y0)/20).astype(int); k=(ix>=0)&(iy>=0)&(ix<nx)&(iy<ny); np.add.at(den,(iy[k],ix[k]),np.minimum(barea[k],2000)/400); den=nd.gaussian_filter(den,2.0)
    dens=lambda x,y:den[np.clip(((np.asarray(y)-y0)/20).astype(int),0,ny-1),np.clip(((np.asarray(x)-x0)/20).astype(int),0,nx-1)]; snap=lambda r:np.round(r/math.radians(4))*math.radians(4)
    names=sorted({s[0] for s in CLS.values()}|{"g_carpark","g_terrace","g_green","g_court","g_hard"}); GR,GT=names.index("g_resid"),names.index("g_terrace"); full=np.zeros(len(D.cells),bool)
    G=[];ar=[];spec=[];mt=[];rot=[]; GW=ground_holes("grass_woods_xy")
    for g,c,r in rows:
        whole=geom_xy(r["geometry"]); a=whole.area; s=CLS.get(c,("g_carpark",.12,.35)); m=s[0]
        if c=="wetland" and a>1e6: continue                                                                              # Cardiff Flats belong to the foreshore
        if c=="pitch": m=pitch_mat(r,g)
        elif c=="park" and a<3000: m="g_garden"
        elif c in("wood","scrub") and not GW.is_empty and GW.contains(whole.representative_point()): m="g_garden"               # planted park: grass, not leaf litter, under the trees
        G.append(g); ar.append(a); spec.append(s); mt.append(names.index(m)); rot.append(obb(whole)[4] if c in("pitch","allotments") else 0.)
    # school fields, verges and overgrown plots that the map leaves as hard ground or does not mention
    HARD={"g_campus":"g_lawn","g_hard":"g_lawn","g_yard":"g_rough","g_waste":"g_rough","g_rail":"g_rough"}; P=arr(G) if G else arr([]); hard=[i for i in range(len(G)) if names[mt[i]] in HARD]; tr=shapely.STRtree(P[hard]) if hard else None
    for g in seen_green(R):
        G.append(g); ar.append(1e9+g.area); spec.append(("g_lawn",.05,1)); mt.append(names.index("g_lawn" if dens(*g.representative_point().coords[0])>.06 else "g_rough")); rot.append(0.)      # loses to everything the map does know
        for j in(tr.query(g,predicate="intersects") if tr is not None else ()):
            i=hard[j]; w=mpoly(g.intersection(P[i]))
            if w.area>120: G.append(w); ar.append(ar[i]*spec[i][2]*.97); spec.append(("",spec[i][1]+.005,1)); mt.append(names.index(HARD[names[mt[i]]])); rot.append(0.)
    if G:
        G=arr(G); off=np.array([s[1] for s in spec]); mt=np.array(mt); rot=np.array(rot); tint=rng.random(len(G))-.5
        pc,src,ci,whole=D.cut(partition(G,np.array(ar)*np.array([s[2] for s in spec]),NL)); full[ci[whole]]=True; v,t,pi=triangulate(pc); ctr=shapely.get_coordinates(shapely.centroid(pc)); M=mt[src]; RT=rot[src]; q=M==GR
        if q.any(): RT[q]=snap(krot[kt.query(ctr[q])[1]]); M[q]=np.where(dens(ctr[q,0],ctr[q,1])>.36,GT,GR)
        vp=np.zeros(len(v)); vp[t.ravel()]=np.repeat(off[src[pi]],3); lu.add(np.column_stack([v,ground_z(v[:,0],v[:,1])+vp]),t,(names,M[pi]),RT[pi],tint[src[pi]]); lu.finish(col,smooth=True,weld=True)
    # base terrain: house plots where there are houses, hard ground in the rest of the town, rough grass elsewhere
    B0,_,ci,whole=D.cut(arr([mpoly(shapely.difference(sbox(*R),NL))])); B0=B0[~(whole&full[ci])]
    if len(B0):
        c=shapely.get_coordinates(shapely.centroid(B0)); v,t,pi=triangulate(B0); d=dens(c[:,0],c[:,1]); near,idx=kt.query(c)
        b=[q["bbox"] for q in table("building") if q["subtype"]=="residential"]; x,y=ll2xy([(q["xmin"]+q["xmax"])/2 for q in b],[(q["ymin"]+q["ymax"])/2 for q in b]); homes=cKDTree(np.column_stack([x,y])).query(c)[0]<30
        typ=np.where((d>.05)&(near<45),1,0); typ[(typ==1)&homes&(d<.36)]=2
        base.add(np.column_stack([v,ground_z(v[:,0],v[:,1])]),t,(["g_rough","g_hard","g_resid"],typ[pi]),snap(krot[idx])[pi],0.); base.finish(col,smooth=True,weld=True)
    return rows

# ----------------------------------------------------------------------- painted lines, goalposts
def seg_quads(a, b, w, off=OFF_LINES):
    """flat painted strips from a to b (N,2)"""
    d=b-a; L=np.maximum(np.hypot(*d.T),1e-6)[:,None]; n=np.column_stack([-d[:,1],d[:,0]])/L*w/2; P=lambda q:np.column_stack([q,ground_z(q[:,0],q[:,1])+off]); return np.stack([P(a-n),P(b-n),P(b+n),P(a+n)],1)
def chop(a, b, step=12.):
    n=np.maximum(1,np.ceil(np.hypot(*(b-a).T)/step).astype(int)); i=np.repeat(np.arange(len(a)),n); k=np.concatenate([np.arange(q) for q in n]); f0,f1=(k/n[i])[:,None],((k+1)/n[i])[:,None]; return a[i]+(b-a)[i]*f0,a[i]+(b-a)[i]*f1
def pitch_lines(rows, H, mb):
    A=[];Bq=[];posts=[]
    def mark(cx,cy,r,segs):
        c,s=math.cos(r),math.sin(r); q=np.array(segs,float).reshape(-1,2,2); T=lambda p:np.column_stack([cx+p[:,0]*c-p[:,1]*s,cy+p[:,0]*s+p[:,1]*c]); A.append(T(q[:,0])); Bq.append(T(q[:,1]))
    rec=lambda x0,y0,x1,y1:[((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]
    def arc(x,y,r,a0,a1,n): t=np.linspace(a0,a1,n+1); p=[(x+r*math.cos(q),y+r*math.sin(q)) for q in t]; return list(zip(p[:-1],p[1:]))
    for g,c,r in rows:
        if c!="pitch": continue
        full=geom_xy(r["geometry"]); s=sport(r)
        if full.area<150 or(not H.is_empty and full.intersects(H)): continue
        cx,cy,L,W,rot=obb(full)
        if full.area<.8*L*W: continue
        l,w=L/2-1.2,W/2-1.2; S=[]
        if s in("soccer","multi","") and L>35 and L/W<2.4:
            k=min(1,L/100); S=rec(-l,-w,l,w)+[((0,-w),(0,w))]+arc(0,0,9.15*k,0,2*math.pi,20)
            for e in(-1,1):
                x=e*l; S+=[((x,-20.15*k),(x-e*16.5*k,-20.15*k)),((x-e*16.5*k,-20.15*k),(x-e*16.5*k,20.15*k)),((x-e*16.5*k,20.15*k),(x,20.15*k)),((x,-9.15*k),(x-e*5.5*k,-9.15*k)),((x-e*5.5*k,-9.15*k),(x-e*5.5*k,9.15*k)),((x-e*5.5*k,9.15*k),(x,9.15*k))]
                S+=arc(x-e*11*k,0,9.15*k,(math.pi if e>0 else 0)-.93,(math.pi if e>0 else 0)+.93,6)
                if L>60: posts.append((cx,cy,rot,x,3.66*max(k,.75),2.44,2.44))
        elif s.startswith("rugby") and L>60:
            t=l-6 if L>110 else l; S=rec(-l,-w,l,w)+[((x,-w),(x,w)) for x in(0,-t,t,-t+22,t-22)]
            for e in(-10,10): S+=[((e,-w+i*4),(e,-w+i*4+2)) for i in range(int(2*w/4))]
            for e in(-1,1): posts.append((cx,cy,rot,e*t,2.8,3.0,9.5))
        elif s=="tennis":
            n=max(1,round(L/17.5)) if L>45 else 1
            for i in range(n):          # courts stand side by side along the long side of the enclosure
                q=rec(-11.89,-5.49,11.89,5.49)+[((-11.89,y),(11.89,y)) for y in(-4.12,4.12)]+[((x,-4.12),(x,4.12)) for x in(-6.4,6.4)]+[((-6.4,0),(6.4,0)),((0,-5.9),(0,5.9))]
                if n>1: o=(i-(n-1)/2)*L/n; q=[((o+a[1],a[0]),(o+b[1],b[0])) for a,b in q]
                S+=q
        elif s in("basketball","netball") and L>18:
            l,w=min(l,14),min(w,7.6); S=rec(-l,-w,l,w)+[((0,-w),(0,w))]+arc(0,0,1.8,0,2*math.pi,12)+[q for e in(-1,1) for q in arc(e*l,0,min(6.2,w-.5),(math.pi/2 if e>0 else -math.pi/2),(1.5*math.pi if e>0 else .5*math.pi),10)]
        elif s=="cricket" and L>60: d=np.array([math.cos(rot),math.sin(rot)])*10; mb.quads(seg_quads(np.array([[cx,cy]])-d,np.array([[cx,cy]])+d,3.0,.185),"g_wicket")
        if S: mark(cx,cy,rot,S)
    if A: a,b=chop(np.concatenate(A),np.concatenate(Bq)); mb.quads(seg_quads(a,b,.13),"g_line")
    f=MB("posts")
    for cx,cy,rot,x,hw,bar,top in posts:
        c,s=math.cos(rot),math.sin(rot); T=lambda y:(cx+x*c-y*s,cy+x*s+y*c); a,b=T(-hw),T(hw); z=ground_z(cx+x*c,cy+x*s)
        for q in(a,b): f.beam((*q,z),(*q,z+top),.06,"g_line",4)
        f.beam((*a,z+bar),(*b,z+bar),.06,"g_line",4)
    for fc in f.f: mb.add(np.array([f.v[i] for i in fc]),[(0,i,i+1) for i in range(1,len(fc)-1)],"g_line")
def car_parks(rows, R, H, mb):
    """white bay lines: mapped spaces first, then 2.4 x 4.8 m bays either side of each mapped aisle, then plain rows where no aisle is mapped"""
    bx=sbox(*R); road=[(r,geom_xy(r["geometry"])) for r in table("segment") if r["subtype"]=="road"]; road=[q for q in road if q[1].intersects(bx)]; A=[];Bq=[]
    sp=[g for g in(geom_xy(r["geometry"]) for r in table("infrastructure") if r["class"]=="parking_space" and (r["level"] or 0)==0) if "Polygon" in g.geom_type and g.intersects(bx)]
    if not H.is_empty: sp=[g for g in sp if not g.intersects(H)]
    for g in sp: c=shapely.get_coordinates(shapely.simplify(g,.15)); A.append(c[:-1]); Bq.append(c[1:])
    lots=[g.difference(H) for g,c,r in rows if c=="parking" and tags(r).get("parking") in(None,"surface") and g.area>250]
    if lots:
        LG=arr([shapely.buffer(g,-.3) for g in lots]); lt=shapely.STRtree(LG); al=arr([g for r,g in road if r["subclass"]=="parking_aisle"]); rd=[g for r,g in road if r["subclass"]!="parking_aisle" and r["class"] in("service","residential","unclassified","tertiary","secondary","primary","footway")]
        bl=[geom_xy(b["geometry"]) for b in table("building") if b["bbox"]["xmax"]>xy2ll(R[0],0)[0] and b["bbox"]["xmin"]<xy2ll(R[2],0)[0] and b["bbox"]["ymax"]>xy2ll(0,R[1])[1] and b["bbox"]["ymin"]<xy2ll(0,R[3])[1]]; C=[];O=[];W=[];ID=[]
        for i,g in enumerate(al):
            c=shapely.get_coordinates(g)
            for p,q in zip(c[:-1],c[1:]):
                d=q-p; L=np.hypot(*d); n=int(L/2.4)
                if n<1: continue
                d=d/L; nn=np.array([-d[1],d[0]]); s=((L-n*2.4)/2+2.4*(np.arange(n)+.5))[:,None]
                for e in(-1,1): C.append(p+d*s+nn*e*5.4); O.append(np.repeat((nn*e)[None],n,0)); W.append(np.repeat(d[None],n,0)); ID.append(np.full(n,i))
        served=np.zeros(len(LG),bool)
        if len(al): served[lt.query(al,predicate="intersects")[1]]=True
        for i in np.nonzero(~served)[0]:                                       # no aisle mapped: rows along the long side
            g=lots[i]
            if g.area<350: continue
            cx,cy,L,Wd,rot=obb(g); u=np.array([math.cos(rot),math.sin(rot)]); v=np.array([-u[1],u[0]]); n=int((L-2)/2.4); y=-Wd/2+2.7; k=0
            while y<Wd/2-2.3 and n>0:
                s=((np.arange(n)+.5-n/2)*2.4)[:,None]; C.append(np.array([cx,cy])+u*s+v*y); O.append(np.repeat((v*(1 if k%2 else -1))[None],n,0)); W.append(np.repeat(u[None],n,0)); ID.append(np.full(n,-1)); y+=10.8 if k%2==0 else 4.9; k+=1
        if C:
            C,O,W,ID=map(np.concatenate,(C,O,W,ID)); pt=shapely.points(C); ok=np.zeros(len(C),bool); ok[lt.query(pt,predicate="within")[0]]=True
            for geo,dist in((bl,1.6),(rd,2.6),(sp,1.5)):
                if len(geo): ok[shapely.STRtree(geo).query(pt,predicate="dwithin",distance=dist)[0]]=False
            if len(al): a,b=shapely.STRtree(al).query(pt,predicate="dwithin",distance=5.0); q=ID[a]!=b; ok[a[q]]=False
            C,O,W=C[ok],O[ok],W[ok]
            if len(C):                                                        # one bay per spot
                keep=np.ones(len(C),bool); pr=cKDTree(C).query_pairs(2.0,output_type="ndarray")
                for a,b in (pr[np.argsort(pr[:,0])] if len(pr) else []):
                    if keep[a] and keep[b]: keep[b]=False
                C,O,W=C[keep],O[keep],W[keep]
                for e in(-1.2,1.2): A.append(C+W*e-O*2.4); Bq.append(C+W*e+O*2.4)
    if A: a=np.concatenate(A); b=np.concatenate(Bq); k=np.hypot(*(b-a).T)>.5; mb.quads(seg_quads(a[k],b[k],.10),"g_line")

# ----------------------------------------------------------------------- reeds
def reeds(res, U, H, R, col):
    """clumps of reed in the wetland reserve and other marshes, standing in the shallows where the map puts them in the water"""
    bx=sbox(*R); mb=NM("ground_reeds"); tree=shapely.STRtree([b.poly for b in res]); shapely.prepare(U); shapely.prepare(bx)
    for r in table("land"):
        if r["class"]!="wetland": continue
        g=mpoly(shapely.make_valid(geom_xy(r["geometry"]))); q=g.representative_point()
        if g.area>1e6 or not g.intersects(bx) or(q.x>850 and q.y<-2600): continue
        rg=np.random.default_rng(int(g.area)); a,b,c,d=g.bounds; n=int((c-a)*(d-b)*.42); p=np.column_stack([rg.uniform(a,c,n),rg.uniform(b,d,n)]); shapely.prepare(g); pt=shapely.points(p); k=shapely.contains(g,pt)&(vnoise(p[:,0],p[:,1],14,12)>.24)&shapely.intersects(bx,pt)
        if not H.is_empty: k&=~shapely.intersects(H,pt)
        p,pt=p[k],pt[k]
        if not len(p): continue
        z=ground_z(p[:,0],p[:,1]); q=shapely.intersects(U,pt)
        if q.any(): z[q]=[float(res[j].z(x,y))-.1 for j,(x,y) in zip(tree.nearest(pt[q]),p[q])]
        n=len(p); B=4; ang=rg.uniform(0,6.28,(n,1))+np.arange(B)*6.283/B+rg.normal(0,.3,(n,B)); h=rg.uniform(1.1,2.1,(n,1))*rg.uniform(.75,1.1,(n,B)); sp=rg.uniform(.25,.7,(n,B)); w=rg.uniform(.16,.30,(n,B))
        c,s=np.cos(ang),np.sin(ang); X,Y,Z=p[:,0,None],p[:,1,None],z[:,None]+0*c; T=np.stack([np.stack([X-s*w+c*.1,Y+c*w+s*.1,Z-.1],-1),np.stack([X+s*w+c*.1,Y-c*w+s*.1,Z-.1],-1),np.stack([X+c*sp,Y+s*sp,Z+h],-1)],2).reshape(-1,3)
        mb.add(T,np.arange(len(T)).reshape(-1,3),(["g_reed","g_reed2"],np.repeat((rg.random(n)>.6).astype(int),B)))
    mb.finish(col)

# ======================================================================= build
def water(res, D, R, col):
    by={}; bx=sbox(*R)
    for b in res:
        q=arr(polys(b.poly.intersection(bx)))
        if not len(q): continue
        mb=by.setdefault(b.mat,NM(b.mat))
        if np.ptp(b.z(*shapely.get_coordinates(q).T))>1e-6: q,_,_,_=D.cut(q)
        v,t,_=triangulate(q); mb.add(np.column_stack([v,b.z(v[:,0],v[:,1])]),t,b.mat)
    for mb in by.values(): mb.finish(col,smooth=True,weld=True)
def rim(res, U, col):
    """closes the four sides of the model"""
    x0,y0,x1,y1=bounds_xy(); mb=NM("ground_rim"); tree=shapely.STRtree([b.poly for b in res]); shapely.prepare(U); C=np.array([(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)])
    for a,b in zip(C[:-1],C[1:]):
        n=int(np.hypot(*(b-a))/5); p=a+(b-a)*np.linspace(0,1,n+1)[:,None]; pt=shapely.points(p); z=ground_z(p[:,0],p[:,1])+.05; q=shapely.intersects(U,pt)
        if q.any(): z[q]=[float(res[j].z(x,y)) for j,(x,y) in zip(tree.nearest(pt[q]),p[q])]
        P=np.column_stack([p,z]); L=np.column_stack([p,np.full(n+1,-6.)]); mb.quads(np.stack([L[:-1],L[1:],P[1:],P[:-1]],1),"earth")
    mb.finish(col)
def build(col, crop=None):
    import time
    b=bounds_xy(); R=b if crop is None else(max(b[0],crop[0]),max(b[1],crop[1]),min(b[2],crop[2]),min(b[3],crop[3])); t=[time.time()]; log=[]
    def lap(n): log.append(f"{n} {time.time()-t[0]:.1f}s"); t[0]=time.time()
    D=Drape(R); H=ground_holes(); res,U=water_bodies(); lap("bodies"); water(res,D,R,col); lap("water"); rows=surfaces(D,R,U,H,col); lap("surfaces"); banks(res,U,H,R,col); lap("banks"); foreshore(res,H,R,col); lap("foreshore")
    mb=NM("ground_markings"); pitch_lines(rows,H,mb); car_parks(rows,R,H,mb); mb.finish(col); lap("markings"); reeds(res,U,H,R,col); lap("reeds")
    if crop is None: rim(res,U,col)
    print("GROUND",", ".join(log),"| "+", ".join(f"{o.name} {len(o.data.polygons):,}" for o in col.objects),flush=True)
