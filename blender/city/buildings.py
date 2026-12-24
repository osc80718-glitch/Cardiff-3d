"""Every ordinary Cardiff building (about 61,000) as merged 500 m tile meshes.
Footprints: Overture Maps (OpenStreetMap contributors, Microsoft ML buildings). Heights are recorded for about a fifth of them; the
rest are inferred by fixed rules from floors, neighbours, class, size and location, so treat them as estimates.

Order of work: load() -> classify and guess heights -> houses (rows, semis, detached; vectorised) -> blocks (offices, flats, shops, sheds,
churches...) -> sheds and garages -> weld per tile and write Blender meshes. All chance is a hash of the building id: same input, same city."""
import os, sys, math, time, zlib
import numpy as np, shapely
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import DATA, KX, KY, LON0, LAT0, ground_z, polys, earcut, reserved, mat
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measured, tanks, roofs

TILE = 500.0
CENTRE = (-50.0, 400.0); BAY = (1000.0, -1500.0)
VERBOSE = bool(os.environ.get("BLD_VERBOSE"))

# ------------------------------------------------------------------ materials
# name: (r,g,b, roughness, metallic, kind) sRGB, muted. Names already in the shared palette are used with rgb=None.
M = {
 "bl_red1":(140,78,60,.9,0,"brick"),"bl_red2":(126,70,56,.9,0,"brick"),"bl_red3":(150,90,70,.9,0,"brick"),
 "bl_brown1":(118,88,70,.9,0,"brick"),"bl_brown2":(104,78,64,.9,0,"brick"),
 "bl_buff1":(182,156,118,.9,0,"brick"),"bl_buff2":(168,140,104,.9,0,"brick"),"bl_buff3":(192,170,136,.9,0,"brick"),
 "bl_pen1":(124,114,104,.9,0,"rubble"),"bl_pen2":(110,104,98,.9,0,"rubble"),"bl_pen3":(132,118,102,.9,0,"rubble"),
 "bl_white1":(224,221,212,.8,0,"render"),"bl_white2":(212,209,200,.8,0,"render"),"bl_cream1":(214,202,176,.8,0,"render"),"bl_cream2":(204,190,162,.8,0,"render"),
 "bl_grey1":(172,171,166,.85,0,"render"),"bl_grey2":(150,150,147,.85,0,"render"),"bl_dash1":(178,167,146,.95,0,"render"),"bl_dash2":(192,182,160,.95,0,"render"),
 "bl_blue":(172,184,190,.8,0,"render"),"bl_green":(176,184,166,.8,0,"render"),"bl_pink":(200,178,164,.8,0,"render"),"bl_yellow":(210,198,160,.8,0,"render"),
 "bl_slate1":(80,84,92,.6,0,"slate"),"bl_slate2":(70,73,81,.6,0,"slate"),"bl_slate3":(92,94,99,.65,0,"slate"),"bl_slate4":(80,72,78,.6,0,"slate"),
 "bl_tile1":(112,82,68,.85,0,"slate"),"bl_tile2":(126,82,64,.85,0,"slate"),"bl_tile3":(98,84,76,.85,0,"slate"),"bl_tile4":(100,98,96,.85,0,"slate"),"bl_tile5":(140,92,72,.85,0,"slate"),
 "bl_felt1":(112,112,110,.95,0,"render"),"bl_felt2":(92,92,92,.95,0,"render"),"bl_felt3":(140,139,134,.95,0,"render"),"bl_gravel":(146,140,128,.95,0,"render"),
 "bl_stone":(202,186,154,.8,0,"ashlar"),"bl_paint":(226,223,215,.7,0,"plain"),"bl_frame":(228,227,222,.5,0,"plain"),"bl_frame_dark":(56,58,62,.5,.2,"plain"),"bl_frame_grey":(142,146,150,.4,.4,"plain"),
 "bl_port":(212,205,188,.8,0,"ashlar"),"bl_conc1":(166,163,155,.9,0,"render"),"bl_conc2":(140,137,130,.9,0,"render"),"bl_void":(34,35,37,.9,0,"plain"),
 "bl_clad1":(196,199,200,.5,.2,"plain"),"bl_clad2":(118,124,130,.5,.3,"plain"),"bl_clad3":(72,77,84,.5,.3,"plain"),"bl_clad4":(168,150,128,.6,0,"plain"),"bl_terra":(158,98,74,.8,0,"ashlar"),
 "bl_shed1":(176,181,184,.5,.4,"ribs"),"bl_shed2":(138,150,160,.5,.4,"ribs"),"bl_shed3":(150,158,146,.5,.4,"ribs"),"bl_shed4":(108,116,126,.5,.4,"ribs"),"bl_shed5":(198,196,186,.5,.3,"ribs"),
 "bl_sroof1":(158,162,164,.5,.4,"ribs"),"bl_sroof2":(130,134,136,.55,.3,"ribs"),"bl_sroof3":(170,168,160,.7,.1,"ribs"),
 "bl_glz1":(78,100,112,.06,.45,"glass"),"bl_glz2":(58,76,88,.06,.45,"glass"),"bl_glz3":(92,112,112,.07,.4,"glass"),"bl_glz4":(52,60,66,.08,.4,"glass"),
 "bl_shopglass":(38,44,48,.08,.2,"glass"),"bl_pot":(150,96,72,.85,0,"plain"),"bl_gutter":(48,49,51,.6,0,"plain"),"bl_garage":(196,196,190,.6,0,"boards"),
 "bl_door1":(44,54,66,.5,0,"plain"),"bl_door2":(92,36,34,.5,0,"plain"),"bl_door3":(40,60,48,.5,0,"plain"),"bl_door4":(36,36,38,.5,0,"plain"),"bl_door5":(214,212,206,.5,0,"plain"),"bl_door6":(96,68,48,.6,0,"boards"),
 "bl_sign1":(44,52,62,.6,0,"plain"),"bl_sign2":(98,40,38,.6,0,"plain"),"bl_sign3":(44,66,54,.6,0,"plain"),"bl_sign4":(206,202,192,.6,0,"plain"),"bl_sign5":(58,54,52,.6,0,"plain"),"bl_sign6":(120,98,62,.6,0,"plain"),
}
NAMES = list(M)+["window","glass_dark","lead","copper_green","pennant"]; MI = {n:i for i,n in enumerate(NAMES)}
GLASS = np.array([n=="window" or n=="glass_dark" or (n in M and M[n][5]=="glass") for n in NAMES])
def mi(*n): return np.array([MI[k] for k in n])

# ------------------------------------------------------------------ helpers
def rnd(h, k):
    """k-th repeatable 'random' number in [0,1) of each hash in h"""
    x = np.asarray(h).astype(np.uint64)+np.uint64((k+1)*0x9E3779B97F4A7C15 & 0xFFFFFFFFFFFFFFFF)
    x = (x^(x>>np.uint64(30)))*np.uint64(0xBF58476D1CE4E5B9); x = (x^(x>>np.uint64(27)))*np.uint64(0x94D049BB133111EB); x = x^(x>>np.uint64(31))
    return (x>>np.uint64(11)).astype(float)/float(1<<53)
def pick(r, names, w=None):
    """choose material indices by a uniform number and optional weights"""
    w = np.ones(len(names)) if w is None else np.asarray(w,float); c = np.cumsum(w)/np.sum(w)
    return mi(*names)[np.minimum(np.searchsorted(c, np.asarray(r), side="right"), len(names)-1)]
def crc(s): return zlib.crc32(s.encode())
def _starts(n):
    """running start index of each group of sizes n (empty for no groups)"""
    return np.r_[0,np.cumsum(n)[:-1]][:len(n)].astype(int)
def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True); return v/np.maximum(n,1e-9)
def V3(xy, z): return np.concatenate([xy, np.broadcast_to(np.asarray(z,float)[...,None] if np.ndim(z) else np.full((1,),z), xy.shape[:-1]+(1,))], -1)

class Emit:
    """collects quads and triangles (vectorised) with a material index and a tile number"""
    def __init__(s): s.q=[]; s.qm=[]; s.qt=[]; s.t=[]; s.tm=[]; s.tt=[]
    def quad(s,a,b,c,d,m,t):
        n=len(a)
        if n==0: return
        s.q.append(np.stack([a,b,c,d],1).astype(np.float32)); s.qm.append(np.broadcast_to(np.asarray(m,np.int16),(n,)).copy()); s.qt.append(np.broadcast_to(np.asarray(t,np.int32),(n,)).copy())
    def tri(s,a,b,c,m,t):
        n=len(a)
        if n==0: return
        s.t.append(np.stack([a,b,c],1).astype(np.float32)); s.tm.append(np.broadcast_to(np.asarray(m,np.int16),(n,)).copy()); s.tt.append(np.broadcast_to(np.asarray(t,np.int32),(n,)).copy())
    def wall(s,p,q,z0,z1,m,t):
        """vertical quad from p to q (outside on the right-hand side)"""
        s.quad(V3(p,z0),V3(q,z0),V3(q,z1),V3(p,z1),m,t)
    def box(s,c,ex,ey,lx,ly,z0,z1,m,t,top=None,bottom=False):
        """boxes centred at c (n,2) with half-axes along unit vectors ex,ey"""
        lx=np.asarray(lx,float)*np.ones(len(c)); ly=np.asarray(ly,float)*np.ones(len(c)); a=ex*lx[:,None]/2; b=ey*ly[:,None]/2
        P=[c-a-b,c+a-b,c+a+b,c-a+b]
        for i in range(4): s.wall(P[i],P[(i+1)%4],z0,z1,m,t)
        s.quad(*[V3(p,z1) for p in P],m if top is None else top,t)
        if bottom: s.quad(*[V3(p,z0) for p in P[::-1]],m,t)
    def cells(s,o,d,u0,u1,z0,z1,a0,a1,b0,b1,dep,mw,mg,mf,t,panes=2,head=False,split="h",reveal=None):
        """wall pieces with one real, set-back opening each. o,d: wall origin and unit direction; the cell spans u0..u1, z0..z1 and the
        opening a0..a1, b0..b1, set back by dep. panes 0: a plain leaf (door) in material mg; else a frame (mf) with 1-2 glass panes."""
        if len(o)==0: return
        n=np.stack([d[:,1],-d[:,0]],1); K=np.ones(len(o)); u0,u1,z0,z1,a0,a1,b0,b1,dep=[np.asarray(v,float)*K for v in(u0,u1,z0,z1,a0,a1,b0,b1,dep)]
        mw,mg,mf,t=[np.broadcast_to(np.asarray(v),(len(o),)) for v in(mw,mg,mf,t)]; mr=mw if reveal is None else np.broadcast_to(np.asarray(reveal),(len(o),))
        P=lambda u,z,w: V3(o+d*u[:,None]-n*(np.asarray(w,float)*K)[:,None],z)
        def q(ua,ub,za,zb,w,m,k=None):
            k=(ub-ua>.004)&(zb-za>.004) if k is None else k
            s.quad(P(ua,za,w)[k],P(ub,za,w)[k],P(ub,zb,w)[k],P(ua,zb,w)[k],m[k],t[k])
        q(u0,a0,z0,z1,0,mw); q(a1,u1,z0,z1,0,mw); q(a0,a1,z0,b0,0,mw); q(a0,a1,b1,z1,0,mw)
        s.quad(P(a0,b0,0),P(a0,b0,dep),P(a0,b1,dep),P(a0,b1,0),mr,t); s.quad(P(a1,b0,dep),P(a1,b0,0),P(a1,b1,0),P(a1,b1,dep),mr,t)
        s.quad(P(a0,b0,0),P(a1,b0,0),P(a1,b0,dep),P(a0,b0,dep),mr,t)
        if head: s.quad(P(a0,b1,dep),P(a1,b1,dep),P(a1,b1,0),P(a0,b1,0),mr,t)
        if panes==0: q(a0,a1,b0,b1,dep,mg); return
        s.panes(P,q,a0,a1,b0,b1,dep,mg,mf,panes,split)
    def panes(s,P,q,a0,a1,b0,b1,dep,mg,mf,panes,split):
        q(a0,a1,b0,b1,dep,mf); f=.055; g=dep-.018
        if panes==1: q(a0+f,a1-f,b0+f,b1-f,g,mg)
        elif split=="h": h=(b0+b1)/2; q(a0+f,a1-f,b0+f,h-f/2,g,mg); q(a0+f,a1-f,h+f/2,b1-f,g,mg)
        else: h=(a0+a1)/2; q(a0+f,h-f/2,b0+f,b1-f,g,mg); q(h+f/2,a1-f,b0+f,b1-f,g,mg)
    def stuck(s,o,d,a0,a1,b0,b1,mg,mf,t,frame=.07):
        """cheap distant window: thin projecting surround with a pane on it"""
        n=np.stack([d[:,1],-d[:,0]],1); K=np.ones(len(o)); a0,a1,b0,b1=[np.asarray(v,float)*K for v in(a0,a1,b0,b1)]
        P=lambda u,z,w: V3(o+d*u[:,None]+n*w,z)
        if mf is not None: s.quad(P(a0-frame,b0-frame,.03),P(a1+frame,b0-frame,.03),P(a1+frame,b1+frame,.03),P(a0-frame,b1+frame,.03),mf,t)
        s.quad(P(a0,b0,.045),P(a1,b0,.045),P(a1,b1,.045),P(a0,b1,.045),mg,t)
    def bar(s,o,d,a0,a1,z0,z1,out,m,t,under=False):
        """projecting horizontal strip on a wall (sill, lintel, fascia, string course): front, top and optionally underside"""
        n=np.stack([d[:,1],-d[:,0]],1); K=np.ones(len(o)); a0,a1,z0,z1,out=[np.asarray(v,float)*K for v in(a0,a1,z0,z1,out)]
        P=lambda u,z,w: V3(o+d*u[:,None]+n*w[:,None],z); w=out*0
        s.quad(P(a0,z0,out),P(a1,z0,out),P(a1,z1,out),P(a0,z1,out),m,t); s.quad(P(a0,z1,out),P(a1,z1,out),P(a1,z1,w),P(a0,z1,w),m,t)
        if under: s.quad(P(a0,z0,w),P(a1,z0,w),P(a1,z0,out),P(a0,z0,out),m,t)
    def roof(s,A,B,C,D,ze,rise,hA,hB,mr,mg,t,ov=.3,ovg=.12,gA=True,gB=True):
        """pitched roof over quads A(front-left) B(front-right) C(back-right) D(back-left), ridge from the middle of AD to the middle of BC.
        hA/hB: how far each ridge end is pulled in (0 = gable, half the span = regular hip). gA/gB: draw that gable wall."""
        n=len(A); K=np.ones(n); ze,rise,hA,hB,ov,ovg=[np.asarray(v,float)*K for v in(ze,rise,hA,hB,ov,ovg)]; gA=np.broadcast_to(gA,(n,)); gB=np.broadcast_to(gB,(n,))
        mr=np.broadcast_to(mr,(n,)); mg=np.broadcast_to(mg,(n,)); t=np.broadcast_to(t,(n,))
        ML=(A+D)/2; MR=(B+C)/2; L=np.linalg.norm(MR-ML,axis=1); e=unit(MR-ML); lim=np.minimum(1,.985*L/np.maximum(hA+hB,1e-6)); hA=hA*lim; hB=hB*lim
        span=np.maximum(np.linalg.norm(A-D,axis=1)/2,.05); k=ov/span; zr=ze+rise; zl=ze-rise*k; ia=hA<.01; ib=hB<.01
        ea=np.where(ia,ovg*gA,hA*k)[:,None]; eb=np.where(ib,ovg*gB,hB*k)[:,None]; k=k[:,None]
        A2=A+(A-ML)*k-e*ea; D2=D+(D-ML)*k-e*ea; B2=B+(B-MR)*k+e*eb; C2=C+(C-MR)*k+e*eb
        RL=ML+e*(hA-np.where(ia,ovg*gA,0))[:,None]; RR=MR-e*(hB-np.where(ib,ovg*gB,0))[:,None]
        s.quad(V3(A2,zl),V3(B2,zl),V3(RR,zr),V3(RL,zr),mr,t); s.quad(V3(C2,zl),V3(D2,zl),V3(RL,zr),V3(RR,zr),mr,t)
        w=~ia; s.tri(V3(D2,zl)[w],V3(A2,zl)[w],V3(RL,zr)[w],mr[w],t[w]); w=~ib; s.tri(V3(B2,zl)[w],V3(C2,zl)[w],V3(RR,zr)[w],mr[w],t[w])
        w=ia&gA; s.tri(V3(D,ze)[w],V3(A,ze)[w],V3(ML,zr)[w],mg[w],t[w]); w=ib&gB; s.tri(V3(B,ze)[w],V3(C,ze)[w],V3(MR,zr)[w],mg[w],t[w])
        return A2,B2,C2,D2,zl

# ------------------------------------------------------------------ data
SMALLCLS = {"garage","garages","shed","shelter","hut","service","greenhouse","kiosk","toilets","stable","carport","storage_tank","static_caravan","bunker","transformer_tower"}
SHEDCLS = {"industrial","warehouse","hangar","manufacture","barn","farm_auxiliary","boathouse","agricultural"}
CHURCH = {"church","chapel","cathedral","temple"}
# buildings people would miss if their recorded or guessed height were wrong. id prefix: h = parapet height; masses = parts of the footprint in
# its own axes, as fractions (u0,u1,v0,v1,height); style = facade. Positions of the tall part within a podium are estimates.
SPEC = {
 "aaaf1a4d":dict(h=80,style="punch",wall="bl_conc1",crown=1),                          # Capital Tower
 "a32d0a4f":dict(h=77,style="ribbon",wall="bl_clad1",mast=38,crown=1),                 # Stadium House (BT)
 "d62ad9c2":dict(h=85,style="punch",wall="bl_clad2",fh=3.0),                           # Bridge Street Exchange
 "71de9d12":dict(h=65,style="ribbon",wall="bl_white1",fh=3.0,crown=1),                 # Radisson Blu, Meridian Gate
 "32e14ccd":dict(h=38,style="punch",wall="bl_white2",balc=1),                          # Meridian Plaza
 "64a9f237":dict(h=17,style="punch",wall="bl_buff1",masses=[(.0,.36,.0,1.0,70)],balc=1,tstyle="curtain"), # Altolusso
 "ef6a8edb":dict(h=8,style="ribbon",wall="bl_conc1",masses=[(.12,.80,.0,1.0,60)]),    # Brunel House
 "ca51f88b":dict(h=14,style="ribbon",wall="bl_clad1"),                                 # Holland House podium
 "11ba":dict(h=60,style="ribbon",wall="bl_clad1",crown=1),                             # Holland House tower
 "19a0aadb":dict(h=42,style="punch",wall="bl_clad2",masses=[(.0,1.0,.52,1.0,75)],fh=3.0), # Zenith
 "f50c466f":dict(h=74,style="punch",wall="bl_buff2",fh=3.0,balc=1),                    # Interchange Tower (OSM 58 m cannot hold 24 floors)
 "9962d934":dict(h=56,style="punch",wall="bl_clad1",fh=3.0),                           # Vita Student, Park Place
 "1a5d602e":dict(h=20,style="punch",wall="bl_buff1",masses=[(.0,1.0,.0,.5,80)],fh=3.0,balc=1), # Ty Pont Haearn
 "66453731":dict(h=76,style="punch",wall="bl_terra",fh=3.0,balc=1),                    # Copper Works
 "3abd801b":dict(h=95,style="punch",wall="bl_brown1",fh=3.1,balc=1),                   # Gramercy
 "18096368":dict(h=26,style="punch",wall="bl_buff1",masses=[(.5,1.0,.0,1.0,46)],balc=1),  # Landmark Place
 "8e9efdda":dict(h=11,style="ribbon",wall="bl_conc1",masses=[(.33,.62,.30,.52,50)]),   # Companies House
 "bdc44990":dict(h=15,style="ribbon",wall="bl_conc1",masses=[(.08,.92,.10,.24,33),(.08,.92,.42,.56,33),(.08,.92,.74,.88,33)]), # University Hospital
 "bda5b68c":dict(h=48,style="ribbon",wall="bl_conc1",crown=1),                         # Tower Building
 "668b7ff6":dict(h=45,style="punch",wall="bl_conc1"),"6b690257":dict(h=46,style="punch",wall="bl_white2",balc=1),"4c9c9f6d":dict(h=46,style="punch",wall="bl_white2",balc=1),"5104d513":dict(h=44,style="punch",wall="bl_white2",balc=1),
 "9333d7c1":dict(h=18,style="clad",wall="bl_buff3"),"38374a31":dict(h=34,style="punch",wall="bl_clad4",balc=1),"ce05ceeb":dict(h=34,style="punch",wall="bl_clad4",balc=1),
 "ba23a432":dict(h=24,style="deck",wall="bl_clad1"),"0a829b1e":dict(h=30,style="ribbon",wall="bl_white1",fh=3.2,balc=1),"1b8af45c":dict(h=19,style="clad",wall="bl_clad4"),"fb915604":dict(h=17,style="clad",wall="bl_buff3"),
 "3414cfa6":dict(h=40,style="punch",wall="bl_clad1",balc=1),"74d3ab9e":dict(h=37,style="punch",wall="bl_clad1",balc=1),"6bdf":dict(h=31,style="ribbon",wall="bl_buff2"),
}
def frames(poly):
    """dominant axis angle (0-90 deg, radians) of each polygon and its flattened exterior edges"""
    ring = shapely.get_exterior_ring(poly); xy, ix = shapely.get_coordinates(ring, return_index=True)
    same = ix[1:]==ix[:-1]; p = xy[:-1][same]; q = xy[1:][same]; b = ix[:-1][same]; d = q-p; L = np.hypot(d[:,0],d[:,1]); a = np.arctan2(d[:,1],d[:,0])
    n = len(poly); th = np.arctan2(np.bincount(b,L**1.5*np.sin(4*a),n), np.bincount(b,L**1.5*np.cos(4*a),n))/4
    return th%(math.pi/2), p, q, b, L

def load(crop):
    import pyarrow.parquet as pq, pyarrow.compute as pc
    T = pq.read_table(f"{DATA}/building.parquet"); P = pq.read_table(f"{DATA}/building_part.parquet")
    col = lambda tb,n: tb[n].to_pylist()
    src = np.array([s!="OpenStreetMap" for s in pc.struct_field(pc.list_element(T["sources"].combine_chunks(),0),"dataset").to_pylist()])
    nsrc = pc.list_value_length(T["sources"].combine_chunks()).to_numpy(zero_copy_only=False)
    nm = [((n or {}).get("primary") or "") for n in col(T,"names")]; pn = [((n or {}).get("primary") or "") for n in col(P,"names")]
    ids, pid, par = col(T,"id"), col(P,"id"), col(P,"building_id"); at = {k:i for i,k in enumerate(ids)}
    g = shapely.from_wkb(np.concatenate([T["geometry"].to_numpy(zero_copy_only=False), P["geometry"].to_numpy(zero_copy_only=False)]))
    g = shapely.transform(g, lambda a: np.column_stack([(a[:,0]-LON0)*KX,(a[:,1]-LAT0)*KY])); nb = len(ids); area = shapely.area(g)
    num = lambda n: np.concatenate([T[n].to_numpy(zero_copy_only=False).astype(float), P[n].to_numpy(zero_copy_only=False).astype(float)])
    H, F = num("height"), num("num_floors"); lvl = np.nan_to_num(num("level")); cls = [c or "" for c in col(T,"class")]+[""]*len(pid)
    ml = np.concatenate([src|(nsrc>1), np.zeros(len(pid),bool)]); ms = np.concatenate([src, np.zeros(len(pid),bool)])
    keep = np.ones(len(g),bool); ids = ids+pid; names = nm+pn; shape = [s or "" for s in col(T,"roof_shape")]+[s or "" for s in col(P,"roof_shape")]
    keep &= ~np.array(col(T,"is_underground")+col(P,"is_underground"),bool)
    rid, rpoly = reserved(); rid = set(rid)|set(tanks.find()); keep &= np.array([i not in rid for i in ids])      # round tanks: city/tanks.py
    # parts replace their parent when they cover most of it
    kids = {}
    for k,p in enumerate(par): kids.setdefault(p,[]).append(nb+k)
    for p,ks in kids.items():
        i = at.get(p); ks = np.array(ks)
        if i is None or not keep[i]: keep[ks] = False; continue
        if area[ks].sum() >= .7*area[i] and len(ks)>1:
            keep[i] = False
            for k in ks:
                cls[k] = cls[i]; names[k] = names[i]
                if np.isnan(H[k]) and np.isnan(F[k]): H[k], F[k], ml[k] = H[i], F[i], ml[i]
        else: keep[ks] = False
    keep &= np.array([c not in("bridge_structure",) for c in cls]); keep &= area>3.0
    keep &= ~((2*area/np.maximum(shapely.length(g),.1) < .75) & (np.array([c=="" for c in cls])))   # slivers: walls and fences drawn as buildings
    c = shapely.point_on_surface(g); X, Y = shapely.get_x(c), shapely.get_y(c)
    for p in rpoly: keep &= ~shapely.contains_xy(p, X, Y)
    if crop is not None:
        x0,y0,x1,y1 = crop; keep &= (X>x0-180)&(X<x1+180)&(Y>y0-180)&(Y<y1+180)
    k = np.where(keep)[0]
    # overlaps: Microsoft shapes give way to OSM ones; a shape inside another survives only if it is taller
    tr = shapely.STRtree(g[k]); i,j = tr.query(g[k], predicate="intersects"); w = i<j; i,j = k[i[w]],k[j[w]]
    ia = shapely.area(shapely.intersection(g[i],g[j])); fr = ia/np.minimum(area[i],area[j]); w = fr>.25
    spec_h = lambda a: next((v["h"] for q,v in SPEC.items() if ids[a].startswith(q)), None)
    for a,b,f in zip(i[w],j[w],fr[w]):
        s,l = (a,b) if area[a]<area[b] else (b,a)
        if ms[a]!=ms[b]: keep[a if ms[a] else b] = False
        elif f>.6:
            hs, hl = spec_h(s) or H[s], spec_h(l) or H[l]
            if not (hs>(0 if np.isnan(hl) else hl)): keep[s] = False
    k = np.where(keep)[0]; g = g[k]; pt, own = shapely.get_parts(g, return_index=True); k = k[own]     # explode the few multipolygons
    pt = shapely.simplify(shapely.orient_polygons(pt), .12); ok = shapely.is_valid(pt)&(shapely.area(pt)>2.5); pt, k = pt[ok], k[ok]
    D = type("D",(),{})(); D.poly = pt; D.n = len(pt); D.id = np.array(ids)[k]; D.name = np.array(names)[k]; D.cls = np.array(cls)[k]; D.shape = np.array(shape)[k]
    D.H, D.F, D.ml, D.lvl = H[k], F[k], ml[k], lvl[k]; D.A = shapely.area(pt); c = shapely.point_on_surface(pt); D.x, D.y = shapely.get_x(c), shapely.get_y(c)
    D.h = np.array([crc(i) for i in D.id],np.uint64)+np.arange(len(k),dtype=np.uint64)*0; D.nv = shapely.get_num_coordinates(pt)-1
    D.th, D.p, D.q, D.eb, D.eL = frames(pt); D.dc = np.hypot(D.x-CENTRE[0],D.y-CENTRE[1]); D.db = np.hypot(D.x-BAY[0],D.y-BAY[1])
    D.tile = (np.floor((D.x+4000)/TILE)*100+np.floor((D.y+5000)/TILE)).astype(np.int32)
    D.emit = np.ones(D.n,bool) if crop is None else (D.x>=crop[0])&(D.x<=crop[2])&(D.y>=crop[1])&(D.y<=crop[3])
    c = np.cos(D.th); s = np.sin(D.th); lo = np.full((D.n,2),1e9); hi = -lo
    u = D.p[:,0]*c[D.eb]+D.p[:,1]*s[D.eb]; v = -D.p[:,0]*s[D.eb]+D.p[:,1]*c[D.eb]
    for a,w in((0,u),(1,v)): np.minimum.at(lo[:,a],D.eb,w); np.maximum.at(hi[:,a],D.eb,w)
    D.lo, D.hi = lo, hi; D.fill = D.A/np.maximum((hi-lo).prod(1),.1)
    # recorded heights: throw out the impossible, let the floor count overrule weak machine estimates
    h = D.H.copy(); h[(h<1.6)&(D.A>40)] = np.nan; h[h<1.2] = np.nan; h[D.ml&(h<2.6)&(D.A>150)] = np.nan
    h[D.ml&(D.A<150)&(h>15)&~(D.F>4)] = np.nan; h[D.ml&(D.A<60)&(h>9)&~(D.F>2)] = np.nan
    ff = D.F*3.1+np.where(D.A>600,1.0,0); w = ~np.isnan(D.F)&(np.isnan(h)|(D.ml&(D.F>=4)&(h<ff*.85))|(D.ml&(D.F>=2)&(h<D.F*2.0))); h[w] = ff[w]
    D.hk = h; D.spec = np.full(D.n,None,object)
    for q,v in SPEC.items():
        for i in np.where(np.char.startswith(D.id.astype(str),q))[0]:
            if q in("11ba","6bdf") and D.dc[i]>900: continue
            D.spec[i] = v; D.hk[i] = v["h"]
    # bigger buildings the map says nothing about take their use from the land they stand on: works, docks and depots are sheds, not flats
    import common; low = np.char.lower(D.name.astype(str)); D.cls[(D.cls=="")&(np.char.startswith(low,"shed ")|(np.char.find(low,"warehouse")>=0))] = "industrial"
    for use,kinds,least,out in(("industrial",("industrial","works","port","depot"),300,700),("retail",("retail",),500,1200)):
        IL = [common.geom_xy(r["geometry"]) for r in common.table("land_use") if r["class"] in kinds]
        q = np.zeros(D.n,bool); q[np.unique(shapely.STRtree(shapely.points(D.x,D.y)).query(np.array(IL,dtype=object),predicate="contains")[1])] = True
        q &= (D.cls=="")&(D.name=="")&(D.spec==None)&(D.A>least)&(D.dc>out); D.cls[q] = use; print(use,"by land use",int(q.sum()))
    # the laser survey overrules all of that wherever something is standing; hz = height of the middle of the roof above the lowest corner
    D.meas = np.zeros(D.n,bool); D.zmid = np.full(D.n,np.nan); D.step = np.zeros(D.n)
    if measured.have():
        lo_, md, hi_, cnt = measured.stats(D.poly); g = np.full(D.n,1e9); np.minimum.at(g,D.eb,ground_z(D.p[:,0],D.p[:,1])); hz = md-g; tall = np.array([0 if v is None else max([v["h"]]+[m[4] for m in v.get("masses",())]) for v in D.spec])
        D.meas = (cnt>3)&(hz>1.9)&~((tall>0)&(hi_-g<.6*tall)); D.zmid = md; D.step = hi_-lo_; D.hk = np.where(D.meas,hz,D.hk)
        D.gone = (cnt>3)&((hi_-g<1.1)|((md-g<1.0)&(hi_-g<2.4)))&(D.cls=="")&(D.name=="")&np.isnan(D.F)&(D.A>12)&(D.spec==None)                 # mapped shapes where nothing stands
        k = ~D.gone; new = np.cumsum(k)-1; e = k[D.eb]
        for a,v in list(vars(D).items()):
            if isinstance(v,np.ndarray) and len(v)==D.n and a not in("p","q","eb","eL"): setattr(D,a,v[k])
        D.p, D.q, D.eL, D.eb = D.p[e], D.q[e], D.eL[e], new[D.eb[e]]; D.n = int(k.sum())
    return D

def roads(D):
    """nearest street (not footpaths or service lanes) to every building: point, distance, name hash, class"""
    import pyarrow.parquet as pq
    T = pq.read_table(f"{DATA}/segment.parquet",columns=["names","subtype","class","geometry"]); cl = T["class"].to_pylist()
    w = np.array([c in("trunk","primary","secondary","tertiary","residential","unclassified","living_street","pedestrian") for c in cl])
    nm = [((n or {}).get("primary") or "") for n in T["names"].to_pylist()]; k = np.where(w)[0]
    g = shapely.transform(shapely.from_wkb(T["geometry"].to_numpy(zero_copy_only=False)[k]), lambda a: np.column_stack([(a[:,0]-LON0)*KX,(a[:,1]-LAT0)*KY]))
    D.rtree = shapely.STRtree(g); D.rgeom = g; pts = shapely.points(D.x,D.y); i = np.atleast_1d(D.rtree.nearest(pts)); ln = shapely.shortest_line(pts,g[i]); e = shapely.get_point(ln,1)
    D.rx, D.ry = shapely.get_x(e), shapely.get_y(e); D.rd = np.hypot(D.rx-D.x,D.ry-D.y); D.rcls = np.array([cl[a] for a in k[i]]); D.rname = np.array([nm[a] for a in k[i]])
    u,inv = np.unique(D.rname,return_inverse=True); D.rhash = np.array([crc(a or "x") for a in u],np.uint64)[inv]

def party(D):
    """for each footprint edge: the building touching it (or -1) and the share of its length that is covered"""
    d = D.q-D.p; n = np.stack([d[:,1],-d[:,0]],1)/np.maximum(D.eL,1e-6)[:,None]; tr = shapely.STRtree(D.poly); m = len(D.p); hit = np.full((3,m),-1)
    for k,t in enumerate((.5,.15,.85)):
        w = np.where(D.eL>(.6 if k==0 else 3))[0]; a = D.p[w]+d[w]*t+n[w]*.35; i,j = tr.query(shapely.points(a),predicate="within"); ok = j!=D.eb[w[i]]; hit[k,w[i[ok]]] = j[ok]
    long = D.eL>3; c = (hit>=0); D.cov = np.where(long, c.mean(0), c[0]*1.0); D.nb = np.where(hit[0]>=0,hit[0],np.where(hit[1]>=0,hit[1],hit[2])); D.en = n; D.ed = d/np.maximum(D.eL,1e-6)[:,None]

def classify(D):
    """cat: 1 house-like plot, 2 small outbuilding, 3 block, 4 canopy"""
    c = D.cls; cat = np.full(D.n,3); touch = np.zeros(D.n,bool); touch[D.eb[(D.cov>.4)&(D.eL>2)]] = True; D.touch = touch
    isin = lambda s: np.isin(c,list(s))
    house = isin({"house","semidetached_house","detached","terrace","residential","bungalow"}); inner = D.dc<800
    cand = (D.fill>.56)&(D.nv<=18)&(D.A>=27)&(D.A<=np.where(inner&touch,420,265))&~isin(SMALLCLS|SHEDCLS|CHURCH|{"roof","parking","apartments","school","university","dormitory","hospital","train_station","stadium","office","civic"})
    cand &= (D.A>=48)|house|touch; cand &= ~((np.nan_to_num(D.hk)>12.5)&~inner); cand &= ~((D.A<62)&(np.nan_to_num(D.hk,nan=9)<3.3)&~house); cand &= D.spec==None
    w = (hi:=(D.hi-D.lo)).min(1); cand &= (w>3.3)
    cand &= ~(~touch&~house&(D.A>205)&(D.fill<.7)); cand &= ~(inner&~touch&(D.A>190)); cand &= ~(D.meas&(D.dc<900)&(((D.A>100)&(D.step>3.4))|(D.hk>10.2))); cand &= ~(D.meas&~touch&(D.A>150)&(D.fill<.82)&(D.step<4.5)&(D.hk>5.5))
    cat[cand] = 1; small = ~cand&((D.A<60)|(isin(SMALLCLS)&(D.A<400)&(c!="service")))&~house; cat[small] = 2; cat[isin({"roof","carport"})|((c=="shelter")&(D.A<90))] = 4
    cat[(D.spec!=None)] = 3; cat[(cat==2)&D.meas&(D.hk>5.6)&(D.A>25)] = 3; D.cat = cat

# ------------------------------------------------------------------ houses
def gmed(v, g, n, w=None):
    """median of v within each group 0..n-1 (nan where empty)"""
    w = ~np.isnan(v) if w is None else w&~np.isnan(v); v, g = v[w], g[w]; o = np.lexsort((v,g)); v, g = v[o], g[o]; cnt = np.bincount(g,minlength=n); st = _starts(cnt)
    r = np.full(n,np.nan); k = cnt>0; r[k] = (v[st[k]+(cnt[k]-1)//2]+v[st[k]+cnt[k]//2])/2; return r
def bigrect(U, V, inside):
    """largest axis-aligned rectangle inside a small polygon given in its own axes"""
    def lines(a):
        a = np.sort(a); k = [a[0]]
        for x in a[1:]:
            if x-k[-1] > .35: k.append(x)
        return np.array(k[:14] if len(k)>14 else k)
    xs, ys = lines(U), lines(V); nx, ny = len(xs)-1, len(ys)-1
    if nx<1 or ny<1: return None
    X, Y = np.meshgrid((xs[1:]+xs[:-1])/2,(ys[1:]+ys[:-1])/2); ok = inside(X.ravel(),Y.ravel()).reshape(ny,nx); best = (0,None)
    for j0 in range(ny):
        run = np.ones(nx,bool)
        for j1 in range(j0,ny):
            run &= ok[j1]
            if not run.any(): break
            i = 0
            while i<nx:
                if not run[i]: i += 1; continue
                e = i
                while e<nx and run[e]: e += 1
                a = (xs[e]-xs[i])*(ys[j1+1]-ys[j0])
                if a>best[0]: best = (a,(xs[i],xs[e],ys[j0],ys[j1+1]))
                i = e
    return best[1]

STREETS = {"City Road","Albany Road","Cowbridge Road East","Clifton Street","Wellfield Road","Whitchurch Road","Crwys Road","Splott Road","Bute Street","James Street","Penarth Road","Clare Street","Tudor Street","Salisbury Road",
 "Woodville Road","Merthyr Road","Caerphilly Road","Pontcanna Street","Broadway","Clare Road","Corporation Road","Holmsdale Street","Station Road","High Street","Windsor Road","Carlisle Street","Mackintosh Place","Cathays Terrace","Wyndham Crescent","Neville Street"}

def houses(D, E):
    ix = np.where(D.cat==1)[0]; n = len(ix)
    if n==0: return
    loc = np.full(D.n,-1); loc[ix] = np.arange(n); th = D.th[ix]; h = D.h[ix]; X = np.stack([D.x[ix],D.y[ix]],1)
    # --- which way does the ridge run: along the row (party walls are across it), else facing the street
    pe = (D.nb>=0)&(D.cov>.3)&(D.eL>2)&(D.cat[D.eb]==1); pe[pe] &= D.cat[D.nb[pe]]==1; b = loc[D.eb[pe]]; j = loc[D.nb[pe]]; L = D.eL[pe]*D.cov[pe]; na = np.arctan2(D.en[pe][:,1],D.en[pe][:,0])
    a0 = np.abs(np.cos(na-th[b]))>.707; pa = np.bincount(b,L*a0,n); pb = np.bincount(b,L*~a0,n); par = (pa+pb)>3
    ang = np.where(pa>=pb,th,th+math.pi/2); u = np.stack([np.cos(ang),np.sin(ang)],1); rv = np.stack([D.rx[ix],D.ry[ix]],1)-X; rd = np.maximum(D.rd[ix],.1)
    f0 = np.stack([np.cos(th),np.sin(th)],1); opt = np.stack([f0,np.stack([-f0[:,1],f0[:,0]],1),-f0,np.stack([f0[:,1],-f0[:,0]],1)],1)   # possible front directions
    kf = np.argmax((opt*rv[:,None]).sum(-1),1); ff = opt[np.arange(n),kf]; u[~par] = np.stack([-ff[:,1],ff[:,0]],1)[~par]         # front = -v, v = rot90(u)
    v = np.stack([-u[:,1],u[:,0]],1)
    side = np.abs((D.en[pe]*u[b]).sum(1))>.8; near = np.abs((u[b]*u[j]).sum(1))>.93; w = side&near; bi, bj = b[w], j[w]
    s0 = -(rv*v).sum(1)/rd*np.exp(-rd/45); sg = np.sign((u[bi]*u[bj]).sum(1)); A = coo_matrix((sg,(bi,bj)),shape=(n,n)).tocsr(); deg = np.maximum(np.bincount(bi,minlength=n),1); s = s0.copy()
    for _ in range(14): s = .4*s0+.6*(A@s)/deg
    fl = np.where(par&(s<0),-1.0,1.0)[:,None]; u, v = u*fl, v*fl
    _, row = connected_components(coo_matrix((np.ones(len(bi)),(bi,bj)),shape=(n,n)),directed=False); nr = row.max()+1; cnt = np.bincount(row,minlength=nr); c_ = cnt[row]
    # --- corners of the main range, wall by wall
    ring = shapely.get_exterior_ring(D.poly[ix]); xy, own = shapely.get_coordinates(ring,return_index=True); off = np.r_[np.searchsorted(own,np.arange(n)),len(own)]
    du = xy-X[own]; UL = (du*u[own]).sum(1); VL = (du*v[own]).sum(1); ul, vl, ol = UL.tolist(), VL.tolist(), off.tolist(); fill = D.fill[ix]
    C = np.zeros((n,4)); S = np.zeros((n,6)); tot = np.zeros(n); single = ~par; rects = np.zeros((n,4))
    for k in range(n):
        a, e = ol[k], ol[k+1]-1; U, V, m = ul[a:e], vl[a:e], e-a
        if single[k]:
            r = None
            if fill[k]<.93:
                P = D.poly[ix[k]]; x0, y0 = X[k]; ux, uy = u[k]; r = bigrect(UL[a:e],VL[a:e],lambda p,q: shapely.contains_xy(P,x0+p*ux-q*uy,y0+p*uy+q*ux))
            if r is None: r = (min(U),max(U),min(V),max(V))
            C[k] = (r[0],r[2],r[1],r[2]); S[k] = (0,1,r[3]-r[2],0,1,r[3]-r[2]); tot[k] = r[3]-r[2]; rects[k] = r; continue
        s_ = [p+q for p,q in zip(U,V)]; kl = s_.index(min(s_)); s_ = [p-q for p,q in zip(U,V)]; kr = s_.index(max(s_)); tt = max(V)-min(V[kl],V[kr]); tot[k] = tt; C[k] = (U[kl],V[kl],U[kr],V[kr])
        for c0,kk,nx in((0,kl,(kl-1)%m),(3,kr,(kr+1)%m)):
            p, q = U[nx]-U[kk], V[nx]-V[kk]
            if q>1.8 and q>2.4*abs(p): l = math.hypot(p,q); S[k,c0:c0+3] = (p/l,q/l,q)
            else: S[k,c0:c0+3] = (0,1,tt)
    W = C[:,2]-C[:,0]; bad = (W<2.4)|(np.abs(C[:,1]-C[:,3])>.5*np.maximum(W,.1))|(tot<2.4)
    for k in np.where(bad)[0]:
        a, e = ol[k], ol[k+1]-1; r = (min(ul[a:e]),max(ul[a:e]),min(vl[a:e]),max(vl[a:e])); C[k] = (r[0],r[2],r[1],r[2]); S[k] = (0,1,r[3]-r[2],0,1,r[3]-r[2]); tot[k] = r[3]-r[2]
    W = C[:,2]-C[:,0]
    # --- period and row character
    rmT, rmW = gmed(tot,row,nr), gmed(W,row,nr); hk = D.hk[ix]; hr = gmed(hk,row,nr)[row]; hh = np.where(np.isnan(hk),hr,np.where(c_>2,np.where(np.isnan(hr),hk,hr),hk)); T_, W_ = rmT[row], rmW[row]
    dc, db = D.dc[ix], D.db[ix]; inner = dc<750; cls = D.cls[ix]; rh = np.zeros(nr,np.uint64); o = np.arange(n)[::-1]; rh[row[o]] = h[o]; rh = rh[row]; sh = D.rhash[ix]
    vic = ((c_>=4)&(T_>=10.3)&(W_<=7.6)&(dc<4000))|((c_>=5)&(W_<5.7)&(T_>8.8)&(dc<2700))|((c_>=2)&(T_>=12.8)&(W_<=8)&(dc<3300))|(inner&(c_>=2))
    semi = ~vic&(c_==2); terr = ~vic&(c_>2); aspect = W/np.maximum(tot,.1); pairp = single&(W>11.2)&(W<19)&(aspect>1.15)&(tot<11.5)&(cls!="detached")&(cls!="bungalow")&(D.A[ix]>95); det = single&~pairp
    # --- main depth
    notch = np.minimum(S[:,2],S[:,5]); ok = par&(notch<tot-1.5)&(notch>5.2); fr = np.bincount(row,ok,nr)/cnt; mn = gmed(notch,row,nr,ok)
    Dr = np.where(rmT<=10.2,rmT,np.where((fr>=.3)&~np.isnan(mn),np.clip(np.nan_to_num(mn,nan=8.4),6.8,9.2),8.4)); Dm = Dr[row]; Dm = np.where(inner&(T_>12),np.clip(T_*.55,8,11),Dm)
    Dm = np.where((tot<Dm-1.2)|single,tot,Dm); Dm = np.maximum(Dm,2.4)
    P2 = lambda a,b_: X+u*np.asarray(a)[:,None]+v*np.asarray(b_)[:,None]
    if measured.have():                                                       # houses as tall at the back as at the front have no separate rear wing
        at = lambda d: np.median([measured.surf(*P2(C[:,0]+W*a,(C[:,1]+C[:,3])/2+d_).T) for a in(.25,.5,.75) for d_ in d],axis=0)
        ex = tot-Dm; deep = D.meas[ix]&(ex>1.2)&(tot<17)&(at((Dm+ex*.4,Dm+ex*.7))>at((Dm*.3,Dm*.7))-1.5); Dm = np.where(deep,tot,Dm)
    FL, FR = P2(C[:,0],C[:,1]), P2(C[:,2],C[:,3]); BL = P2(C[:,0]+S[:,0]/S[:,1]*Dm,C[:,1]+Dm); BR = P2(C[:,2]+S[:,3]/S[:,4]*Dm,C[:,3]+Dm)
    # --- levels
    fm = (FL+FR)/2; g0 = ground_z(fm[:,0],fm[:,1]); zb = np.where(c_>1,np.round(g0/.3)*.3,g0); zb = np.maximum(zb,g0-.12)
    st = np.where(hh<4.1,1,np.where(hh<7.9,2,np.where(hh<10.8,3,4))); st = np.where(np.isnan(hh),2,st); st = np.where((cls=="bungalow"),1,st); fl_ = D.F[ix]; st = np.where(~np.isnan(fl_)&~vic,np.clip(np.nan_to_num(fl_,nan=2),1,4),st)
    st = np.where(vic&(st<2),2,st); st = np.where((st==1)&(c_>=3),2,st); st = np.where((st==1)&(D.A[ix]<52),2,st); st = np.where(st>2,np.where(c_>2,np.where(hr>7.9,st,2),st),st)
    r1 = rnd(h,1); ci = inner&(dc<680); st = np.where(ci,np.where(r1<.16,2,np.where(r1<.72,3,4)),st); st = np.where(ci&~np.isnan(hk)&(hk>6),np.clip(np.round(np.nan_to_num(hk)/3.4),2,5),st).astype(int)
    onroad = np.abs(((np.stack([D.rx[ix],D.ry[ix]],1)-fm)*v).sum(1)); shop = (np.isin(D.rname[ix],list(STREETS))&(onroad<11)&(c_>=3)&(rnd(rh,7)<.8)&(dc<4200)&(rnd(h,8)<.88)&~semi)|(ci&(c_>=2)&(onroad<16))|((cls=="retail")&(onroad<16)); shop &= st>=2
    fh = np.where(vic,2.72+.22*rnd(rh,2)+.14*(W_>5.3),2.52); fh = np.where(st==1,2.45,fh); fh = np.where(ci,3.25+.35*r1,fh); gf = np.where(shop,3.75,fh); f0z = zb+np.where(shop,.05,.16); ze = f0z+gf+(st-1)*fh+.1
    pitch = np.radians(np.where(vic,34+4*rnd(rh,3),np.where(semi|pairp,37+4*rnd(rh,3),31+5*rnd(rh,3)))); across = det&(tot>1.22*W)&(rnd(h,4)<.8); half = np.where(across,W,Dm)/2; rise = np.tan(pitch)*half
    # --- measured eaves, slope, ridge direction and hips; a row shares the middle value of its houses unless one is clearly different
    hipm = (semi&(rnd(rh,5)<.72))|(pairp&(rnd(h,5)<.75))|(det&(rnd(h,5)<.45)&~across)|(det&across&(rnd(h,5)<.3)); hipL, hipR, hipF, hipK = (hipm.copy() for _ in range(4))
    if measured.have():
        g = measured.gables(FL,FR,BL,BR,W/2,Dm/2); okm = D.meas[ix]&g["ok"]&(g["lvl"]-zb>1.9)&(g["lvl"]-zb<24); across = np.where(okm,det&(g["rv"]>1.15*np.maximum(g["ru"],.6)),across); half = np.where(across,W,Dm)/2
        r_ = np.where(across,g["rv"],g["ru"]); e_ = np.where(across,g["ev"],g["eu"]); tn = np.clip(r_/np.maximum(half,.5),.16,1.25); e_ = np.where(np.abs(tn*half-r_)>.3,g["lvl"]-tn*half*.5,e_); eh = e_-zb; okm &= eh>1.7; eh[~okm] = np.nan; tn[~okm] = np.nan
        er, tr = gmed(eh,row,nr)[row], gmed(tn,row,nr)[row]; same_ = (c_>1)&(np.abs(eh-er)<.9); eh = np.where(same_|np.isnan(eh),er,eh); tn = np.where(same_|np.isnan(tn)|(np.abs(tn-tr)<.12),tr,tn); okm = ~np.isnan(eh)
        st = np.where(okm,np.select([eh<3.75,eh<7.0,eh<9.9,eh<12.8],[1,2,3,4],5),st).astype(int); shop &= st>=2; gf = np.where(okm&~shop,(eh-.26)/st,gf); gf = np.where(okm&shop,np.clip(3.75,0,(eh-.15)*.6),gf); fh = np.where(okm,np.where(st>1,(eh-np.where(shop,.15,.26)-gf)/np.maximum(st-1,1),gf),fh); f0z = zb+np.where(shop,.05,.16)
        ze = np.where(okm,zb+eh,ze); pitch = np.where(okm,np.arctan(np.nan_to_num(tn,nan=.6)),pitch); rise = np.tan(pitch)*half; q = okm&~across; hipL = np.where(q,g["hipA"],hipL&~(okm&across)); hipR = np.where(q,g["hipB"],hipR&~(okm&across)); hipF = np.where(okm,g["hipF"],hipm); hipK = np.where(okm,g["hipK"],hipm)
    # --- same-level neighbours: party walls between them need no geometry
    nbL = np.full(n,-1); nbR = np.full(n,-1); sd = (D.en[pe][w]*u[bi]).sum(1); same = (u[bi]*u[bj]).sum(1)>0; nbR[bi[(sd>.8)&same]] = bj[(sd>.8)&same]; nbL[bi[(sd<-.8)&same]] = bj[(sd<-.8)&same]
    flush = lambda q: (q>=0)&(np.abs(zb-zb[q])<.02)&(np.abs(ze-ze[q])<.03)&(np.abs(Dm-Dm[q])<.35)&(np.abs(rise-rise[q])<.2)
    okL, okR = flush(nbL), flush(nbR); hr_ = np.minimum(half*np.where(rnd(rh,6)<.85,1,.55),np.where(across,tot,W)*.8)
    hA = np.where(hipL&(nbL<0),hr_,0); hB = np.where(hipR&(nbR<0),hr_,0)
    # --- materials: chosen by street, then row, then house
    x_, y_ = X[:,0], X[:,1]; rs, rr = rnd(sh,11), rnd(rh,12); hs, h2, h3 = rnd(h,13), rnd(h,14), rnd(h,15); rs = np.where(rr<.3,rnd(rh,16),rs); var = rnd(rh,17)
    north = (y_>800)&(x_>-900); west = (x_<=-600)&(y_>-200)
    PEN, RED, BRN, BUF = ["bl_pen1","bl_pen2","bl_pen3"],["bl_red1","bl_red2","bl_red3"],["bl_brown1","bl_brown2"],["bl_buff1","bl_buff2","bl_buff3"]; REN = ["bl_white1","bl_white2","bl_cream1","bl_cream2","bl_grey1","bl_dash1","bl_dash2","bl_blue","bl_green","bl_pink","bl_yellow"]; RW = [5,5,4,4,3,3,3,.7,.6,.7,.8]
    fam = np.where(north,np.where(rs<.50,0,np.where(rs<.74,1,np.where(rs<.84,3,4))),np.where(west,np.where(rs<.36,0,np.where(rs<.66,1,np.where(rs<.76,3,4))),np.where(rs<.22,0,np.where(rs<.50,1,np.where(rs<.60,2,4)))))
    fam = np.where(vic,fam,np.where(semi|pairp,np.where(rs<.34,1,np.where(rs<.42,2,5)),np.where(terr,np.where(rs<.32,1,np.where(rs<.52,2,np.where(rs<.76,3,4))),np.where(rs<.30,1,np.where(rs<.46,2,np.where(rs<.68,3,4))))))
    fam = np.where(ci,np.where(h2<.32,1,np.where(h2<.46,3,np.where(h2<.72,6,4))),fam); fam = np.where(~ci&(hs<np.where(vic,.24,.12)),4,fam)      # individual owners render or paint
    jit = np.clip(var*.75+h3*.25,0,.999); ren = pick(rnd(h,18),REN,RW); wall = np.select([fam==0,fam==1,fam==2,fam==3,fam==5,fam==6],[pick(jit,PEN),pick(jit,RED),pick(jit,BRN),pick(jit,BUF),pick(jit,["bl_dash1","bl_dash2","bl_cream2","bl_white2","bl_grey1"]),pick(h3,["bl_stone","bl_port"])],ren)
    rear = np.where(fam==4,pick(h3,["bl_grey1","bl_dash1","bl_white2","bl_cream2"]),np.where(fam==0,pick(jit,["bl_brown1","bl_buff2","bl_pen3","bl_dash1"]),wall)); trim = np.where(fam==4,MI["bl_paint"],np.where(np.isin(fam,[0,1,2])&(rnd(rh,19)<.72),MI["bl_stone"],np.where(fam==3,MI["bl_red3"],MI["bl_paint"]))); trim = np.where(vic|ci,trim,MI["bl_paint"])
    slate = pick(np.clip(rnd(rh,20)*.7+h3*.3,0,.999),["bl_slate1","bl_slate2","bl_slate3","bl_slate4"]); tile_ = pick(np.clip(rnd(rh,21)*.85+h2*.15,0,.999),["bl_tile1","bl_tile2","bl_tile3","bl_tile4","bl_tile5"],[3,2.5,3,2,1])
    roofm = np.where(vic|ci,np.where(rnd(h,22)<.16,tile_,slate),np.where(rnd(rh,22)<.18,slate,tile_)); door = pick(rnd(h,23),["bl_door1","bl_door2","bl_door3","bl_door4","bl_door5","bl_door6"],[2,2,1.5,2,3,1]); tl = D.tile[ix]; WIN = MI["window"]; FRM = MI["bl_frame"]
    lod = np.where((dc<1650)|(db<650),3,np.where((dc<2900)|(db<1300),2,1)); em = D.emit[ix]
    D.htop = np.full(D.n,np.nan); D.htop[ix] = ze
    # rank along the row, for paired doors and rear wings
    pos = (X*u[np.r_[np.zeros(0,int),[0]]] if False else X*u).sum(1); o = np.lexsort((pos,row)); rk = np.empty(n,int); rk[o] = np.arange(n)-_starts(cnt)[row[o]]; odd = rk%2==1
    # --- shell: walls and roof
    zl = zb-1.0; a = em
    E.wall(BR[a],BL[a],zl[a],ze[a],rear[a],tl[a]); k = a&~okL; E.wall(BL[k],FL[k],zl[k],ze[k],np.where(nbL[k]>=0,rear[k],np.where(single[k]|semi[k],wall[k],rear[k])),tl[k]); k = a&~okR; E.wall(FR[k],BR[k],zl[k],ze[k],np.where(nbR[k]>=0,rear[k],np.where(single[k]|semi[k],wall[k],rear[k])),tl[k])
    gm = np.where(single|semi,wall,rear); k = a&~across; ov = np.where(ci,.18,.32)
    zr = ze+rise; E_ = E.roof(FL[k],FR[k],BR[k],BL[k],ze[k],rise[k],hA[k],hB[k],roofm[k],gm[k],tl[k],ov[k],.14,gA=~okL[k],gB=~okR[k])
    kk = k&(lod>=2); zg = ze-np.tan(pitch)*ov; dF = unit(FR-FL); nF = np.stack([dF[:,1],-dF[:,0]],1); dB = unit(BL-BR)
    ext = lambda q,hp: np.where(hp>.01,ov,np.where(q,0,.14))
    E.bar((FL+nF*(ov-.10)[:,None])[kk],dF[kk],-ext(okL,hA)[kk],(np.linalg.norm(FR-FL,axis=1)+ext(okR,hB))[kk],zg[kk]-.13,zg[kk]+.015,.11,np.where(vic|ci,MI["bl_gutter"],MI["bl_paint"])[kk],tl[kk],under=False)
    kk = k&(lod==3); nB = np.stack([dB[:,1],-dB[:,0]],1); E.bar((BR+nB*(ov-.10)[:,None])[kk],dB[kk],-ext(okR,hB)[kk],(np.linalg.norm(BL-BR,axis=1)+ext(okL,hA))[kk],zg[kk]-.13,zg[kk]+.015,.11,MI["bl_gutter"],tl[kk])
    k = a&across; E.roof(FR[k],BR[k],BL[k],FL[k],ze[k],rise[k],np.where(hipF,hr_,0)[k],np.where(hipK,hr_,0)[k],roofm[k],wall[k],tl[k],.32,.16)
    # --- fronts (a semi-detached pair drawn as one footprint gets two)
    i1 = np.where(em)[0]; w2 = pairp[i1]; ip = i1[w2]; fi = np.r_[i1[~w2],ip,ip]; mid = (FL+FR)/2; O = np.r_[FL[i1[~w2]],FL[ip],mid[ip]]; Q = np.r_[FR[i1[~w2]],mid[ip],FR[ip]]
    left = np.where(vic,np.where(rnd(rh,24)<.6,odd,rnd(rh,25)<.5),np.where(semi|terr,odd,rnd(h,25)<.5)); left = np.r_[left[i1[~w2]],np.ones(len(ip),bool),np.zeros(len(ip),bool)] if True else left
    fronts(E,dict(o=O,q=Q,i=fi,left=left,zb=zb[fi],f0=f0z[fi],gf=gf[fi],fh=fh[fi],st=st[fi],ze=ze[fi],vic=vic[fi],ci=ci[fi],shop=shop[fi],setb=(onroad-0)[fi],lod=lod[fi],wall=wall[fi],trim=trim[fi],door=door[fi],roof=roofm[fi],h=h[fi],rh=rh[fi],t=tl[fi],tan=np.tan(pitch)[fi],semi=(semi|pairp)[fi],det=det[fi],fam=fam[fi],rise=rise[fi]))
    # --- chimneys
    e1 = unit((FR+BR)/2-(FL+BL)/2); old = vic|((semi|pairp)&(rnd(rh,26)<.8))|(terr&(rnd(rh,26)<.35))|(det&(rnd(h,26)<.55)); old &= ~(ci&(rnd(h,27)<.4)); c0, cw, cp, cz, ck = [],[],[],[],[]
    def stack(k,c_xy,wide): c0.append(c_xy[k]); cw.append(np.broadcast_to(wide,(n,))[k]); ck.append(np.where(k)[0])
    mL, mR = (FL+BL)/2, (FR+BR)/2; stack(em&old&(nbR>=0)&~across,mR,np.where(vic,1.45,1.0)); k = vic|(rnd(h,28)<.3); stack(em&old&(nbR<0)&par&k&(hB<.01),mR-e1*.3,.85); stack(em&old&(nbL<0)&par&k&(hA<.01),mL+e1*.3,.85)
    stack(em&old&pairp,(mL+mR)/2,1.3); stack(em&old&det&~across&(hipm),(mL+mR)/2+e1*(W*.12)[:,None],.8); stack(em&old&det&~across&~hipm,mR-e1*.35,.8); stack(em&old&across,(FL+FR+BL+BR)/4+v*(tot*.15)[:,None],.8)
    c0 = np.concatenate(c0); cw = np.concatenate(cw); ck = np.concatenate(ck); ex, ey = e1[ck], np.stack([-e1[ck][:,1],e1[ck][:,0]],1); hc = np.where(vic[ck],1.15,.9)+.35*rnd(h[ck],29); zt = zr[ck]+hc
    cm = np.where(np.isin(fam[ck],[1,2,3]),wall[ck],pick(rnd(rh[ck],30),["bl_red2","bl_brown1","bl_buff2","bl_red1","bl_dash1"])); E.box(c0,ex,ey,.55,cw,zr[ck]-.8,zt,cm,tl[ck]); q = lod[ck]==3; E.box(c0[q],ex[q],ey[q],.67,cw[q]+.12,zt[q]-.22,zt[q]-.08,cm[q],tl[ck][q])
    q = np.where(lod[ck]>=2)[0]; npot = np.where(lod[ck[q]]==3,np.where(cw[q]>1.2,4,2),2); rp = np.repeat(q,npot); jp = np.arange(len(rp))-np.repeat(_starts(npot),npot); f = (jp+.5)/np.repeat(npot,npot)-.5
    keepp = rnd(h[ck[rp]]+jp.astype(np.uint64),31)<.9; rp, f, jp = rp[keepp], f[keepp], jp[keepp]; E.box(c0[rp]+ey[rp]*(f*(cw[rp]-.1))[:,None],ex[rp],ey[rp],.21,.21,zt[rp],zt[rp]+.32+.16*rnd(h[ck[rp]]+jp.astype(np.uint64),32),MI["bl_pot"],tl[ck][rp])
    # --- rear wings and extensions of rows
    annexes(D,E,dict(ix=ix,sel=em&par&(tot-Dm>1.2),BL=BL,BR=BR,e2=unit(v+0*u),dl=S,u=u,v=v,vic=vic,odd=odd,zb=zb,ze=ze,fh=fh,gf=gf,st=st,rear=rear,roof=roofm,h=h,lod=lod,tl=tl,semi=semi,ci=ci,X=X,rise=rise,pitch=pitch))
    wings(D,E,dict(ix=ix,sel=np.where(em&single&(fill<.93))[0],rects=rects,u=u,v=v,X=X,zb=zb,ze=ze,st=st,wall=wall,roof=roofm,h=h,lod=lod,tl=tl,pitch=pitch,W=W,Dm=Dm,shop=shop))
    # --- back windows, gable windows, rooflights and rear dormers
    dB = unit(BL-BR); k = np.where(em)[0]; Wb = np.linalg.norm(BL-BR,axis=1)
    for fl in range(4):
        q = k[(st[k]>fl)&((lod[k]>1)|(fl<2))]; z = f0z[q]+np.where(fl>0,gf[q]+(fl-1)*fh[q],0); hasx = (par&(tot-Dm>1.2))[q]
        if fl==0: q, z = q[~hasx], z[~hasx]; hasx = hasx[~hasx]
        c = np.where(hasx,np.where(odd[q],.80,.20),.28)*Wb[q]; ww = np.minimum(1.15,Wb[q]*.3); E.stuck(BR[q],dB[q],c-ww/2,c+ww/2,z+.95,z+2.15,WIN,np.where(lod[q]>1,FRM,FRM),tl[q]); q2 = ~hasx&(Wb[q]>4.2); c = .74*Wb[q]; E.stuck(BR[q][q2],dB[q][q2],(c-ww/2)[q2],(c+ww/2)[q2],(z+np.where(fl==0,.1,.95))[q2],z[q2]+2.15,WIN,FRM,tl[q][q2])
    for sd_,(p0,p1,nbx,hx) in enumerate(((BL,FL,nbL,hA),(FR,BR,nbR,hB))):
        q = np.where(em&(nbx<0)&(lod>=2)&(st>=2)&(rnd(h,40+sd_)<.62))[0]; d = unit(p1[q]-p0[q]); LL = np.linalg.norm(p1[q]-p0[q],axis=1); c = LL*(.35+.3*rnd(h[q],42+sd_)); E.stuck(p0[q],d,c-.42,c+.42,f0z[q]+gf[q]+.95,f0z[q]+gf[q]+2.05,WIN,FRM,tl[q])
    q = np.where(em&(lod>=2)&~across&(rnd(h,44)<.13)&(half>2.6))[0]; tq = .35+.3*rnd(h[q],45); back = rnd(h[q],46)<.75; base = np.where(back[:,None],BR[q],FL[q]); dd = np.where(back[:,None],dB[q],unit(FR[q]-FL[q])); inn = np.where(back[:,None],-v[q],v[q])
    P = lambda du_,s_: V3(base+dd*(tq*W[q]+du_)[:,None]+inn*(s_*half[q])[:,None],ze[q]+rise[q]*s_+.07); E.quad(P(-.39,.42),P(.39,.42),P(.39,.42+1.0/np.maximum(half[q],1)),P(-.39,.42+1.0/np.maximum(half[q],1)),MI["bl_glz4"],tl[q])
    q = np.where(em&(lod>=2)&vic&~ci&~across&(rnd(h,47)<.11)&(W>4)&(rise>2.2))[0]; dd = dB[q]; ww = W[q]*.72; o_ = BR[q]+dd*((W[q]-ww)/2)[:,None]; inn = -v[q]; s1 = 1-.95/np.maximum(half[q],1); sf = .8/half[q]; zt = zr[q]-.18; st_ = (zt-ze[q])/rise[q]
    P = lambda du_,s_,z_: V3(o_+dd*np.broadcast_to(du_,(len(q),))[:,None]+inn*(s_*half[q])[:,None],z_); z0 = ze[q]+rise[q]*sf; dm = pick(rnd(h[q],48),["bl_slate2","bl_tile4","bl_white2","bl_grey1"]); E.quad(P(0,sf,z0-.05),P(ww,sf,z0-.05),P(ww,sf,zt),P(0,sf,zt),dm,tl[q]); E.quad(P(-.1,sf-.05,zt),P(ww+.1,sf-.05,zt),P(ww+.1,st_,zt+.02),P(-.1,st_,zt+.02),MI["bl_felt2"],tl[q])
    E.tri(P(0,st_,zt),P(0,sf,z0-.05),P(0,sf,zt),dm,tl[q]); E.tri(P(ww,sf,z0-.05),P(ww,st_,zt),P(ww,sf,zt),dm,tl[q]); oo = o_+inn*(sf*half[q])[:,None]; E.stuck(oo,dd,ww*.18,ww*.82,zt-1.25,zt-.25,WIN,FRM,tl[q])

def fronts(E, F):
    """street elevations: doors, sash windows with sills and lintels, bays, shopfronts; full depth close in, simpler further out"""
    d = unit(F["q"]-F["o"]); W = np.linalg.norm(F["q"]-F["o"],axis=1); n = len(W); g = lambda k: F[k]; h, rh, lod, t, st, vic, ci, shop = g("h"),g("rh"),g("lod"),g("t"),g("st"),g("vic"),g("ci"),g("shop"); WIN, FRM = MI["window"], MI["bl_frame"]
    wd = np.clip(.34*W,1.25,1.8); left = F["left"]; o = F["o"]; nn = np.stack([d[:,1],-d[:,0]],1); mw, tr = F["wall"], F["trim"]
    da, db = np.where(left,0,W-wd), np.where(left,wd,W); wa, wb = np.where(left,wd,0), np.where(left,W,W-wd)          # door strip, window strip
    r = rnd(rh,50); bay = np.where(~shop&~F["det"]&(W>4.2)&(st>1)&(F["setb"]>7.3)&(lod>=2),np.where(vic,np.where(r<.42,1,np.where(r<.80,2,0)),np.where(F["semi"],np.where(r<.62,2,np.where(r<.75,1,0)),0)),0); bay = np.where(ci,0,bay)
    E.wall(o,F["q"],F["zb"]-1,F["f0"],mw,t)
    near = lod==3
    # ground floor door
    ns = ~shop; lo = F["f0"]; c = (da+db)/2; tall = vic; top = np.where(tall,2.52,2.08)
    k = ns&near; E.cells(o[k],d[k],da[k],db[k],lo[k],(lo+F["gf"])[k],(c-.47)[k],(c+.47)[k],lo[k],(lo+top)[k],np.where(tall,.32,.14)[k],mw[k],F["door"][k],FRM,t[k],panes=0,head=False)
    q = k&tall; E.stuck(o[q]-nn[q]*.30,d[q],(c-.36)[q],(c+.36)[q],(lo+2.14)[q],(lo+2.42)[q],WIN,None,t[q]); E.stuck(o[k]-nn[k]*np.where(tall,.30,.12)[k][:,None],d[k],(c-.27)[k],(c+.27)[k],(lo+1.15)[k],(lo+1.8)[k],MI["glass_dark"],None,t[k]); E.bar(o[k],d[k],(c-.7)[k],(c+.7)[k],(lo+top)[k],(lo+top+.2)[k],.05,tr[k],t[k]); E.bar(o[k],d[k],(c-.6)[k],(c+.6)[k],(F["zb"]-.3)[k],lo[k],.28,MI["bl_conc1"],t[k])
    k = ns&~near; E.wall(o[k],F["q"][k],lo[k],(lo+F["gf"])[k],mw[k],t[k]); E.stuck(o[k],d[k],(c-.45)[k],(c+.45)[k],F["zb"][k],(lo+2.05)[k],F["door"][k],np.where(tall,tr,FRM)[k],t[k],.09)
    # windows, one per strip and storey
    def win(k,a,b,z0,z1,ww,wh,sill,sash):
        if not k.any(): return
        w_ = np.minimum(np.broadcast_to(ww,(n,)),(b-a)-.5); m = (a+b)/2; x0, x1 = m-w_/2, m+w_/2; y0 = z0+sill; y1 = y0+wh; q = k&near
        for ss in(True,False):
            s = q&(sash==ss); E.cells(o[s],d[s],a[s],b[s],z0[s],z1[s],x0[s],x1[s],y0[s],y1[s],.13,mw[s],WIN,FRM,t[s],panes=2,split="h" if ss else "v")
        E.bar(o[q],d[q],(x0-.09)[q],(x1+.09)[q],(y0-.13)[q],y0[q],.09,tr[q],t[q]); E.bar(o[q],d[q],(x0-.1)[q],(x1+.1)[q],y1[q],(y1+.21)[q],.03,tr[q],t[q])
        s = q&vic&np.isin(F["fam"],[0,1])&(tr!=FRM); P = lambda u,z: V3(o[s]+d[s]*u[s][:,None]+nn[s]*.022,z[s]); 
        for ua,ub in((x0-.15,x0-.0),(x1+.0,x1+.15)): E.quad(P(ua,y0),P(ub,y0),P(ub,y1),P(ua,y1),tr[s],t[s])
        q = k&~near; E.stuck(o[q],d[q],x0[q],x1[q],y0[q],y1[q],WIN,np.where(vic,tr,FRM)[q],t[q],.10)
    sash = vic&(rnd(h,51)<.8); vw = lambda a,b: np.where(vic|ci,a,b)
    win(ns&(bay==0),wa,wb,lo,lo+F["gf"],vw(1.25,1.75),vw(1.7,1.25),vw(.7,.85),sash)
    k = ns&near&(bay>0); E.wall((o+d*wa[:,None])[k],(o+d*wb[:,None])[k],lo[k],(lo+F["gf"])[k],mw[k],t[k])
    for s in range(1,5):
        k0 = st>s
        if not k0.any(): break
        z0 = lo+F["gf"]+(s-1)*F["fh"]; z1 = z0+F["fh"]+np.where(st==s+1,.1,0); one = W<4.1; k = k0&~near; E.wall(o[k],F["q"][k],z0[k],z1[k],mw[k],t[k])
        win(k0&one,W*0,W,z0,z1,vw(1.2,1.4),vw(1.6,1.15),vw(.62,.9),sash); two = k0&~one; win(two&(ci&shop),W*0,W*.5,z0,z1,1.05+0*W,np.where(s==1,1.8,1.5),.7,sash); win(two&(ci&shop),W*.5,W,z0,z1,1.05+0*W,np.where(s==1,1.8,1.5),.7,sash); two &= ~(ci&shop)
        win(two,da,db,z0,z1,vw(.88,.85),vw(1.55,1.1),vw(.65,.9),sash); wide = wb-wa>3.6; bb = (bay==2)&(s==1); win(two&~bb,wa,wb,z0,z1,vw(np.where(wide,1.5,1.05),np.where(wide,1.9,1.4)),vw(1.55,1.1),vw(.65,.9),sash&~wide)
        k = two&bb&near; E.wall((o+d*wa[:,None])[k],(o+d*wb[:,None])[k],z0[k],z1[k],mw[k],t[k])
    # bays
    k = np.where(bay>0)[0]
    if len(k):
        bw = np.clip((wb-wa)[k]-.45,1.9,2.9); m = ((wa+wb)/2)[k]; pj = np.where(vic[k],.78,.62); cn = .5; o2, d2, n2 = o[k], d[k], nn[k]; mb = np.where(np.isin(F["fam"][k],[0,1,2,3])&vic[k],np.where(rnd(rh[k],52)<.7,tr[k],mw[k]),mw[k]); two = bay[k]==2; zt = np.where(two,lo[k]+F["gf"][k]+F["fh"][k]+.1,lo[k]+F["gf"][k]-.12)
        P = [o2+d2*(m-bw/2)[:,None],o2+d2*(m-bw/2+cn)[:,None]+n2*pj[:,None],o2+d2*(m+bw/2-cn)[:,None]+n2*pj[:,None],o2+d2*(m+bw/2)[:,None]]; nr3 = near[k]; tk = t[k]
        for a in range(3):
            pa, pb = P[a], P[a+1]; dd = unit(pb-pa); L = np.linalg.norm(pb-pa,axis=1); mg = np.where(a==1,.13,.11); E.wall(pa,pb,F["zb"][k]-1,lo[k],mb,tk)
            for s in(0,1):
                kk = np.ones(len(k),bool) if s==0 else two; z0 = lo[k]+(F["gf"][k] if s else 0); z1 = np.where(s==0,np.where(two,z0+F["gf"][k],zt),zt); y0 = z0+.72; y1 = np.minimum(z0+2.35,z1-.18); q = kk&nr3
                E.cells(pa[q],dd[q],0,L[q],z0[q],z1[q],mg,(L-mg)[q],y0[q],y1[q],.09,mb[q],WIN,FRM,tk[q],panes=2,split="v" if a==1 else "h"); E.bar(pa[q],dd[q],-.02,L[q]+.02,(y0-.12)[q],y0[q],.07,tr[k][q],tk[q]); q = kk&~nr3; E.wall(pa[q],pb[q],z0[q],z1[q],mb[q],tk[q]); E.stuck(pa[q],dd[q],mg+.03,(L-mg-.03)[q],y0[q],y1[q],WIN,FRM,tk[q],.04)
        # roof of the bay: hipped back into the wall, or a front gable on two-storey bays of wider houses
        gb = two&(rnd(rh[k],53)<np.where(vic[k],.42,.55))&(F["rise"][k]>2); q = np.where(~gb)[0]; rs = np.where(two,.85,.62); back = np.where(two,rs/F["tan"][k],0); e = .13; T0 = o2+d2*(m-bw/2+cn*.8)[:,None]-n2*back[:,None]; T1 = o2+d2*(m+bw/2-cn*.8)[:,None]-n2*back[:,None]
        R = [P[0]-d2*e,P[1]+n2*e-d2*e*.5,P[2]+n2*e+d2*e*.5,P[3]+d2*e]; rf = F["roof"][k]; lead = np.where((rnd(rh[k],54)<.25)&~two,MI["lead"],rf); zt2 = zt+rs; E.quad(V3(R[1],zt)[q],V3(R[2],zt)[q],V3(T1,zt2)[q],V3(T0,zt2)[q],lead[q],tk[q]); bk0 = R[0]-n2*(back*.35)[:,None]; bk1 = R[3]-n2*(back*.35)[:,None]
        E.tri(V3(bk0,zt)[q],V3(R[1],zt)[q],V3(T0,zt2)[q],lead[q],tk[q]); E.tri(V3(R[2],zt)[q],V3(bk1,zt)[q],V3(T1,zt2)[q],lead[q],tk[q]); q3 = q[nr3[q]]; E.wall(R[1][q3],R[2][q3],zt[q3]-.13,zt[q3],MI["bl_paint"],tk[q3])
        q = np.where(gb)[0]; ga = np.tan(np.radians(48)); hw = bw/2+.12; rg = hw*ga*.92; dp = rg/F["tan"][k]+.3; f0 = o2+d2*(m-hw)[:,None]+n2*pj[:,None]; f1 = o2+d2*(m+hw)[:,None]+n2*pj[:,None]; b0 = o2+d2*(m-hw)[:,None]-n2*dp[:,None]; b1 = o2+d2*(m+hw)[:,None]-n2*dp[:,None]
        gm = pick(rnd(rh[k],55),["bl_paint","bl_white2","bl_dash2"]); E.roof(f1[q],b1[q],b0[q],f0[q],zt[q]-.02,rg[q],0,0,rf[q],gm[q],tk[q],.12,.16,gA=True,gB=False); E.quad(V3(f0,zt)[q],V3(o2+d2*(m-hw)[:,None],zt)[q],V3(o2+d2*(m+hw)[:,None],zt)[q],V3(f1,zt)[q],MI["bl_paint"],tk[q])
    # shopfronts
    k = np.where(shop)[0]
    if len(k):
        o2, d2, w2, l2, t2, tp = o[k], d[k], W[k], lo[k], t[k], lo[k]+F["gf"][k]; nr3 = near[k]; dw = 1.15; q = nr3; sg = pick(rnd(h[k],56),["bl_sign1","bl_sign2","bl_sign3","bl_sign4","bl_sign5","bl_sign6"]); a0 = np.where(left[k],.25,1.45); a1 = np.where(left[k],w2-1.45,w2-.25); FD = pick(rnd(h[k],57),["bl_frame_dark","bl_frame","bl_door3","bl_door6","bl_frame_grey"])
        npn = np.where(a1-a0>4.2,3,2); 
        for j_ in range(3):
            s = q&(npn>j_); x0 = a0+(a1-a0)*j_/npn; x1 = a0+(a1-a0)*(j_+1)/npn; ca = np.where((j_==0),np.where(left[k],0,a0),x0); cb = np.where(j_==npn-1,np.where(left[k],a1,w2),x1); E.cells(o2[s],d2[s],ca[s],cb[s],l2[s]-.05,l2[s]+2.8,x0[s]+.05,x1[s]-.05,l2[s]+.5,l2[s]+2.7,.12,FD[s],MI["bl_shopglass"],FD[s],t2[s],panes=1)
        ca = np.where(left[k],a1,0); cb = np.where(left[k],w2,a0); c = (ca+cb)/2; s = q; E.cells(o2[s],d2[s],ca[s],cb[s],l2[s]-.05,l2[s]+2.8,c[s]-.46,c[s]+.46,l2[s],l2[s]+2.65,.45,FD[s],MI["bl_shopglass"],FD[s],t2[s],panes=1)
        E.wall(o2[q],o2[q]+d2[q]*w2[q][:,None],l2[q]+2.8,tp[q],mw[k][q],t2[q]); E.bar(o2[q],d2[q],.02,w2[q]-.02,l2[q]+2.78,l2[q]+3.4,.16,sg[q],t2[q],under=True); E.bar(o2[q],d2[q],0,w2[q],l2[q]+3.4,l2[q]+3.54,.26,MI["bl_paint"],t2[q],under=True)
        q = ~nr3; E.wall(o2[q],o2[q]+d2[q]*w2[q][:,None],l2[q],tp[q],mw[k][q],t2[q]); 
        for j_ in range(2): x0 = .25+(w2-.5)*j_/2; x1 = .25+(w2-.5)*(j_+1)/2; E.stuck(o2[q],d2[q],x0[q]+.05,x1[q]-.05,l2[q]+.45,l2[q]+2.65,MI["bl_shopglass"],None,t2[q])
        E.bar(o2[q],d2[q],.02,w2[q]-.02,l2[q]+2.8,l2[q]+3.45,.16,sg[q],t2[q])
    k = np.where(ci&near)[0]; E.bar(o[k],d[k],0,W[k],F["ze"][k]-.42,F["ze"][k]-.02,.2,tr[k],t[k],under=True)

def lean(E, a, b, c, d, z0, za, zb, zc, zd, mw, mr, t, ov=.12, near=False):
    """single-pitch or flat-roofed block on corners a,b (against the main house) c,d (outer), one roof height per corner"""
    E.quad(V3(b,z0),V3(c,z0),V3(c,zc),V3(b,zb),mw,t); E.quad(V3(c,z0),V3(d,z0),V3(d,zd),V3(c,zc),mw,t); E.quad(V3(d,z0),V3(a,z0),V3(a,za),V3(d,zd),mw,t)
    if near: E.quad(V3(a,z0),V3(b,z0),V3(b,zb),V3(a,za),mw,t)
    x = unit(b-a)*ov; y = unit(c-b)*ov; E.quad(V3(a-x,za+.04),V3(b+x,zb+.04),V3(c+x+y,zc+.03),V3(d-x+y,zd+.03),mr,t)

def annexes(D, E, R):
    """rear wings of terraces: two-storey outrigger sloping away from the shared wall, single-storey infill beside it"""
    k = np.where(R["sel"])[0]; m = len(k)
    if m==0: return
    G = {q:R[q][k] for q in("BL","BR","u","v","vic","odd","zb","ze","fh","gf","st","rear","roof","h","lod","tl","semi","ci","rise")}; S = R["dl"][k]; e1 = unit(G["BR"]-G["BL"]); W = np.linalg.norm(G["BR"]-G["BL"],axis=1)
    e2 = unit(G["u"]*(S[:,0]+S[:,3])[:,None]+G["v"]*(S[:,1]+S[:,4])[:,None]); q = np.stack([G["BL"]-e1*1.2,G["BR"]+e1*1.2,G["BR"]+e1*1.2+e2*45,G["BL"]-e1*1.2+e2*45],1)
    rem = shapely.intersection(D.poly[R["ix"][k]],shapely.polygons(q)); xy, own = shapely.get_coordinates(rem,return_index=True); dt = e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; r = xy-G["BL"][own]
    s = ((r[:,0]*e2[own,1]-r[:,1]*e2[own,0])/dt[own]).tolist(); t = ((e1[own,0]*r[:,1]-e1[own,1]*r[:,0])/dt[own]).tolist(); off = np.searchsorted(own,np.arange(m+1)).tolist(); hs = rnd(G["h"],60).tolist(); h2 = rnd(G["h"],61).tolist(); out = []
    Wl, vic, odd, ci = W.tolist(), G["vic"].tolist(), G["odd"].tolist(), G["ci"].tolist()
    for i in range(m):
        a, e = off[i], off[i+1]
        if e-a<4: continue
        w = Wl[i]; P = [(max(0,min(w,s[j])),t[j]) for j in range(a,e)]
        def at(x):
            best = 0
            for (s0,t0),(s1,t1) in zip(P,P[1:]):
                if (s0-x)*(s1-x)<0: best = max(best,t0+(t1-t0)*(x-s0)/(s1-s0))
            return best
        tl, tr = at(.2*w), at(.8*w); T = max(tl,tr); lo = min(tl,tr)
        if T<1.1: continue
        if ci[i]: out.append((i,0,w,0,T if abs(tl-tr)<3 else (tl+tr)/2,2,0)); continue
        if vic[i]:
            if abs(tl-tr)>1.4:
                far = [p[0] for p in P if p[1]>lo+.6]; s0, s1 = min(far), max(far); right = tr>tl
                if right: s0 = max(s0,.28*w); s1 = w
                else: s1 = min(s1,.72*w); s0 = 0
            else: right = odd[i]; f = .54+.1*hs[i]; s0, s1 = (w*(1-f),w) if right else (0,w*f)
            if s1-s0<1.2: s0, s1 = (w*.45,w) if right else (0,w*.55)
            two = T>2.2 and hs[i]<.93; d2 = min(T,5.2+2.4*h2[i]); out.append((i,s0,s1,0,d2,1 if two else 0,1 if right else 0))
            if T-d2>1.0: out.append((i,s0,s1,d2,T,0,2))
            o0, o1 = (0,s0) if right else (s1,w); l2 = lo if abs(tl-tr)>1.4 else T*(.45+.55*h2[i])
            if l2>1.1 and o1-o0>.8: out.append((i,o0,o1,0,l2,0,2))
        else:
            if abs(tl-tr)>1.4: far = [p[0] for p in P if p[1]>lo+.6]; s0, s1 = min(far), max(far)
            else: s0, s1 = 0, w
            if s1-s0>1: out.append((i,s0,s1,0,T,1 if (T>2.6 and hs[i]<.22) else 0,3))
            if lo>1.2 and s1-s0<w-1: out.append((i,0 if s0>.5 else s1,s0 if s0>.5 else w,0,lo,0,2))
    if not out: return
    O = np.array(out,float); i = O[:,0].astype(int); s0, s1, t0, t1, two, kd = O[:,1:].T; g = lambda n: G[n][i]
    P = lambda a,b: g("BL")+e1[i]*a[:,None]+e2[i]*b[:,None]; A, B, C, Dd = P(s0,t0),P(s1,t0),P(s1,t1),P(s0,t1); z0 = g("zb")-1; w = s1-s0; h = g("h"); tl = g("tl"); r = rnd(h,62)
    low = np.where(two==2,g("ze")-np.where(g("st")>2,g("fh"),.6)*np.where(r<.35,0,1),np.where(two==1,g("ze")-.95+.2*r,g("zb")+2.55+.3*r)); up = np.where(two==2,0,np.where(two==1,np.minimum(w*np.tan(np.radians(29)),g("rise")*.62+.9),np.where(kd<2,w*.42,0)))
    zl = low+np.where(kd==0,up,0); zr = low+np.where(kd==1,up,0); ln = np.where((kd>=2)&(two<2),np.where(r<.6,np.minimum((t1-t0)*.22,.9),.1),0); lt = np.where(t0>.01,.3,1)       # leans to the house wall when not against the party wall
    ln = ln*lt; mr = np.where(two==2,pick(rnd(h,63),["bl_felt1","bl_felt2","bl_felt3"]),np.where((kd<2)&(two==1),g("roof"),np.where(r<.32,pick(rnd(h,64),["bl_felt1","bl_felt2","bl_felt3"]),g("roof")))); mr = np.where((kd==2)&(r>.93)&(two==0),MI["bl_glz3"],mr)
    mw = np.where((two==0)&(rnd(h,65)<.5),pick(rnd(h,66),["bl_white2","bl_grey1","bl_dash1","bl_brown1","bl_red2"]),g("rear")); lean(E,A,B,C,Dd,z0,zl+ln,zr+ln,zr,zl,mw,mr,tl)
    WIN, FRM = MI["window"], MI["bl_frame"]; d = unit(Dd-C); q = (w>1.7)&((g("lod")>1)|(two>0)); c = w/2; hw = np.minimum(w*.28,.75); E.stuck(C[q],d[q],(c-hw)[q],(c+hw)[q],(g("zb")+.95)[q],(g("zb")+2.05)[q],WIN,FRM,tl[q]); q &= two>=1; q2 = q; E.stuck(C[q2],d[q2],(c-hw*.8)[q2],(c+hw*.8)[q2],(g("zb")+g("gf")+1.0)[q2],(g("zb")+g("gf")+2.1)[q2],WIN,FRM,tl[q2])
    q = (two==1)&(kd<2)&(g("lod")>=2)&(t1-t0>3.4); sd = kd==1; p0 = np.where(sd[:,None],Dd,B); p1 = np.where(sd[:,None],A,C); d = unit(p1-p0); LL = t1-t0
    for f in(.3,.72): c = LL*f; E.stuck(p0[q],d[q],(c-.42)[q],(c+.42)[q],(g("zb")+g("gf")+.95)[q],(g("zb")+g("gf")+2.0)[q],WIN,FRM,tl[q])

def wings(D, E, R):
    """whatever a detached house has beyond its main rectangle: side garages, porches, back extensions, cross wings"""
    k = R["sel"]
    if len(k)==0: return
    r = R["rects"][k]; X, u, v = R["X"][k], R["u"][k], R["v"][k]; P = lambda a,b: X+u*np.asarray(a)[:,None]+v*np.asarray(b)[:,None]
    rp = shapely.polygons(np.stack([P(r[:,0]-.05,r[:,2]-.05),P(r[:,1]+.05,r[:,2]-.05),P(r[:,1]+.05,r[:,3]+.05),P(r[:,0]-.05,r[:,3]+.05)],1)); rem = shapely.difference(D.poly[R["ix"][k]],rp); pt, own = shapely.get_parts(rem,return_index=True)
    ok = shapely.area(pt)>2.2; pt, own = pt[ok], own[ok]
    if len(pt)==0: return
    xy, ow = shapely.get_coordinates(pt,return_index=True); o2 = own[ow]; a = ((xy-X[o2])*u[o2]).sum(1); b = ((xy-X[o2])*v[o2]).sum(1); n = len(pt); lo = np.full((n,2),1e9); hi = -lo
    for c,w in((0,a),(1,b)): np.minimum.at(lo[:,c],ow,w); np.maximum.at(hi[:,c],ow,w)
    r, X, u, v = r[own], X[own], u[own], v[own]; k = k[own]; g = lambda q: R[q][k]; ov = np.stack([r[:,0]-lo[:,0],hi[:,0]-r[:,1],r[:,2]-lo[:,1],hi[:,1]-r[:,3]],1); sd = np.argmax(ov,1); dep = ov.max(1)      # 0 west 1 east 2 front 3 back
    u0, u1, v0, v1 = lo[:,0],hi[:,0],lo[:,1],hi[:,1]; u0 = np.where(sd==1,r[:,1],u0); u1 = np.where(sd==0,r[:,0],u1); v0 = np.where(sd==3,r[:,3],v0); v1 = np.where(sd==2,r[:,2],v1); ok = (u1-u0>.8)&(v1-v0>.8)
    A = np.select([sd==0,sd==1,sd==2],[1,2,3],0); cu = np.stack([u0,u1,u1,u0],1); cv = np.stack([v0,v0,v1,v1],1); s = np.array([[1,2,3,0],[3,0,1,2],[2,3,0,1],[0,1,2,3]])[sd]; I = np.arange(n)[:,None]; cu, cv = cu[I,s], cv[I,s]
    Q = [P(cu[:,j],cv[:,j]) for j in range(4)]; near = np.linalg.norm(Q[1]-Q[0],axis=1); h = g("h")+sd.astype(np.uint64); two = (g("st")>1)&(near*dep>12)&(near>2.6)&(rnd(h,70)<.6)&(near<g("W")*1.05); tl = g("tl"); z0 = g("zb")-1
    q = np.where(two&ok)[0]; e = unit(Q[0]-Q[3]); ex = np.minimum(near/2,3.5); a_, b_, c_, d_ = [w[q] for w in Q]; zt = (g("ze")-.05-.5*(rnd(h,71)<.4))[q]; wl = g("wall")[q]; T = tl[q]
    E.wall(b_,c_,z0[q],zt,wl,T); E.wall(c_,d_,z0[q],zt,wl,T); E.wall(d_,a_,z0[q],zt,wl,T); x = (e*ex[:,None])[q]; rs = np.tan(g("pitch")[q])*near[q]/2; E.roof(b_+x,c_,d_,a_+x,zt,rs,0,np.where(rnd(h,72)<.35,near*.5,0)[q],g("roof")[q],wl,T,.28,.14,gA=False)
    d = unit(d_-c_); L = np.linalg.norm(d_-c_,axis=1); WIN, FRM = MI["window"], MI["bl_frame"]
    for zz in(.9,3.5): E.stuck(c_,d,L/2-np.minimum(.8,L*.3),L/2+np.minimum(.8,L*.3),z0[q]+1+zz,z0[q]+1+zz+1.2,WIN,FRM,T)
    q = np.where(~two&ok)[0]; fl = rnd(h,73)[q]<.4; zt = (g("zb")+2.5+.35*rnd(h,74))[q]; up = np.where(fl,.08,np.minimum(dep[q]*.4,1.5)); lean(E,*[w[q] for w in Q],z0[q],zt+up,zt+up,zt,zt,wl:=g("wall")[q],np.where(fl,pick(rnd(h,75),["bl_felt1","bl_felt2","bl_felt3"])[q],g("roof")[q]),tl[q],.15)
    c_, d_ = Q[2][q], Q[3][q]; d = unit(d_-c_); L = np.linalg.norm(d_-c_,axis=1); s = (sd[q]!=3)&(L>2.3)&(L<4.2)&(g("lod")[q]>1); E.stuck(c_[s],d[s],(L/2-1.1)[s],(L/2+1.1)[s],z0[q][s]+1.0,z0[q][s]+3.1,MI["bl_garage"],FRM,tl[q][s]); s = ~s&(L>1.6); E.stuck(c_[s],d[s],(L/2-L*.28)[s],(L/2+L*.28)[s],z0[q][s]+1.85,z0[q][s]+3.0,WIN,FRM,tl[q][s])

def small(D, E):
    """garages, sheds and other little outbuildings"""
    k = np.where((D.cat==2)&D.emit)[0]
    if len(k)==0: return
    th = D.th[k]; e = np.stack([np.cos(th),np.sin(th)],1); f = np.stack([-e[:,1],e[:,0]],1); lo, hi = D.lo[k], D.hi[k]; sw = (hi-lo)[:,1]>(hi-lo)[:,0]; h = D.h[k]; P = lambda a,b: e*np.asarray(a)[:,None]+f*np.asarray(b)[:,None]
    Q = np.stack([P(lo[:,0],lo[:,1]),P(hi[:,0],lo[:,1]),P(hi[:,0],hi[:,1]),P(lo[:,0],hi[:,1])],1); I = np.arange(len(k))[:,None]; Q = Q[I,(np.arange(4)[None]+sw[:,None]*1)%4]; A, B, C, F = Q[:,0],Q[:,1],Q[:,2],Q[:,3]    # AB is the long side
    W = np.linalg.norm(A-F,axis=1); c = (A+C)/2; g = ground_z(c[:,0],c[:,1]); H = np.where(np.isnan(D.hk[k]),2.35+.35*rnd(h,1),np.clip(np.where(D.meas[k],D.hk[k]-.15,D.hk[k]*1.05),2.0,np.where(D.A[k]<30,np.where(D.meas[k],3.6,3.0),np.where(D.meas[k],9,5.5)))); T = D.tile[k]; lod = np.where((D.dc[k]<2900)|(D.db[k]<1300),2,1)
    mw = pick(rnd(h,2),["bl_brown1","bl_red2","bl_buff2","bl_grey1","bl_dash1","bl_conc2","bl_white2","wood"][:7],[3,3,2,2,2,2,1]); gab = (rnd(h,3)<.42)&(D.A[k]<90)&~D.touch[k]; mr = np.where(gab,pick(rnd(h,4),["bl_tile1","bl_tile3","bl_tile4","bl_slate1","bl_sroof2"]),pick(rnd(h,4),["bl_felt1","bl_felt2","bl_felt3","bl_sroof2","bl_sroof3"])); z1 = g+H
    for a,b in((A,B),(B,C),(C,F),(F,A)): E.wall(a,b,g-.8,z1,mw,T)
    q = gab; E.roof(A[q],B[q],C[q],F[q],z1[q],(W*.5*np.tan(np.radians(24)))[q],0,0,mr[q],mw[q],T[q],.15,.12); q = ~gab; x, y = unit(B-A)*.1, unit(C-B)*.1; E.quad(*[V3(p[q],(z1+dz)[q]) for p,dz in((A-x-y,.02),(B+x-y,.02),(C+x+y,.16),(F-x+y,.16))],mr[q],T[q])
    q = (W>2.3)&(W<7)&(D.A[k]>11)&(D.A[k]<75)&(lod>1); flip = rnd(h,5)<.5; o = np.where(flip[:,None],B,F); p = np.where(flip[:,None],C,A); d = unit(p-o); w2 = np.minimum(W*.78,2.4)/2; E.stuck(o[q],d[q],(W/2-w2)[q],(W/2+w2)[q],(g+.03)[q],(g+2.0)[q],pick(rnd(h,6),["bl_garage","bl_door1","bl_door3","bl_door6","bl_frame_grey"],[4,1,1,1,1])[q],MI["bl_frame_grey"],T[q],.05)

# ------------------------------------------------------------------ blocks: offices, flats, shops, schools, sheds, churches
STY = {n:i for i,n in enumerate(("punch","ribbon","curtain","deck","clad","shed","blank","church"))}
class Rec:
    """rows of numbers collected in Python, handed to the vectorised emitters at the end"""
    def __init__(s): s.f=[]; s.poly=[]; s.box=[]; s.roof=[]; s.wall=[]; s.quads=[]; s.tris=[]
def zone(D, i): return 3 if (D.dc[i]<1000 or D.db[i]<750) else (2 if (D.dc[i]<2300 or D.db[i]<1300) else 1)

def block_height(D, i, r, tree, kn, near):
    h, A, c, ci = D.hk[i], D.A[i], D.cls[i], D.dc[i]<720
    if D.meas[i]: return h
    if not np.isnan(h):
        if ci and D.ml[i] and not D.F[i]>0 and D.spec[i] is None and c not in CHURCH: return max(h*1.12, 8.5 if A>150 else 7)     # aerial estimates run low on tall city plots
        return h*1.06 if D.ml[i] and D.spec[i] is None else h
    if ci: return (9.5+4.5*r if A<400 else 12.5+6.5*r if A<1500 else 16+5.5*r) if c not in CHURCH else 9
    if c in SHEDCLS: return 7+2.5*r
    if c in CHURCH: return 7.5
    if near is not None: return near
    if c in("apartments","dormitory","hotel"): return (9.3 if A<450 else 11+4*r) if D.db[i]>1400 else 14+7*r
    if c in("school","university","college","office","hospital"): return 7+5*r if A<2500 else 9+4*r
    return 5.6+1.5*r if A<450 else 6+3*r

def inset(p, d):
    q = p.buffer(-d,join_style="mitre",mitre_limit=2.5); q = [a for a in polys(q) if a.area>4]; return max(q,key=lambda a:a.area) if q else None

def blocks(D, E):
    ix = np.where((D.cat==3)&D.emit)[0]; can = np.where((D.cat==4)&D.emit)[0]
    if len(ix)+len(can)==0: return
    R = Rec(); allb = np.where(D.cat==3)[0]; size = np.digitize(D.A,[60,180,500,1500,5000]); r0 = rnd(D.h,80)
    # median recorded height of like-sized neighbours
    kn = np.where((D.cat==3)&~np.isnan(D.hk)&(D.dc>650)&(D.spec==None))[0]; near = np.full(D.n,np.nan)
    if len(kn)>3:
        t = cKDTree(np.stack([D.x[kn]/110,D.y[kn]/110,size[kn]*.8],1)); d,j = t.query(np.stack([D.x[allb]/110,D.y[allb]/110,size[allb]*.8],1),k=4); w = np.where(d<1.5,D.hk[kn[np.minimum(j,len(kn)-1)]],np.nan)
        import warnings
        with warnings.catch_warnings(): warnings.simplefilter("ignore"); near[allb] = np.nanmedian(w,axis=1)
    H = np.zeros(D.n)
    for i in allb: H[i] = float(np.clip(block_height(D,i,r0[i],None,None,None if np.isnan(near[i]) else near[i]),2.6,100))
    g0 = np.full(D.n,1e9); np.minimum.at(g0,D.eb,ground_z(D.p[:,0],D.p[:,1])); D.g0 = g0; top = np.where(np.isnan(D.htop),g0+H,D.htop) if hasattr(D,"htop") else g0+H; top[D.cat==2] = g0[D.cat==2]+2.5; top[D.cat==4] = -99
    D.parts = {}
    for i in allb:
        if not (D.meas[i] and D.A[i]>110 and D.step[i]>2.2): continue
        L = measured.levels(D.poly[i],D.th[i])
        if len(L)>1: D.parts[i] = L; top[i] = max(g0[i]+1.8,min(z for _,z in L))
    em = np.where(np.isin(D.eb,ix))[0]; mid = (D.p+D.q)/2; erd = np.full(len(D.p),99.); face = np.zeros(len(D.p)); w = em[(D.eL[em]>2.2)]
    if len(w):
        pt = shapely.points(mid[w]); j = D.rtree.nearest(pt); ln = shapely.get_coordinates(shapely.shortest_line(pt,D.rgeom[j])).reshape(-1,2,2); v = ln[:,1]-ln[:,0]; erd[w] = np.hypot(v[:,0],v[:,1]); face[w] = (v*D.en[w]).sum(1)/np.maximum(erd[w],.1)
    st = np.searchsorted(D.eb,ix); en = np.searchsorted(D.eb,ix,side="right"); rr = [rnd(D.h,81+k) for k in range(12)]
    for i,a,b in zip(ix,st,en): one_block(D,R,i,slice(a,b),H[i],top,erd,face,[x[i] for x in rr])
    for i in can: canopy(D,R,i)
    # hand over
    if R.f: facades(E,np.array(R.f,float))
    if R.quads: q = np.concatenate([a for a,_,_ in R.quads]); E.quad(q[:,0],q[:,1],q[:,2],q[:,3],np.concatenate([m for _,m,_ in R.quads]),np.concatenate([np.full(len(a),t) for a,_,t in R.quads]))
    if R.tris: q = np.concatenate([a for a,_,_ in R.tris]); E.tri(q[:,0],q[:,1],q[:,2],np.concatenate([m for _,m,_ in R.tris]),np.concatenate([np.full(len(a),t) for a,_,t in R.tris]))
    if R.wall: w = np.array(R.wall,float); E.wall(w[:,0:2],w[:,2:4],w[:,4],w[:,5],w[:,6].astype(int),w[:,7].astype(int))
    if R.box: w = np.array(R.box,float); ex = np.stack([np.cos(w[:,2]),np.sin(w[:,2])],1); E.box(w[:,0:2],ex,np.stack([-ex[:,1],ex[:,0]],1),w[:,3],w[:,4],w[:,5],w[:,6],w[:,7].astype(int),w[:,9].astype(int),top=w[:,8].astype(int),bottom=False)
    if R.roof: w = np.array(R.roof,float); E.roof(w[:,0:2],w[:,2:4],w[:,4:6],w[:,6:8],w[:,8],w[:,9],w[:,10],w[:,11],w[:,12].astype(int),w[:,13].astype(int),w[:,14].astype(int),w[:,15],w[:,16])
    if R.poly:
        P = [(earcut(p),z,m,t) for p,z,m,t in R.poly]; n = [len(q[0][1]) for q in P]; V = np.concatenate([V3(v,z)[tr.ravel()].reshape(-1,3,3) for (v,tr),z,_,_ in P]); E.tri(V[:,0],V[:,1],V[:,2],np.repeat([q[2] for q in P],n),np.repeat([q[3] for q in P],n))

def canopy(D, R, i):
    p, t = D.poly[i], D.tile[i]; g = base = float(ground_z(D.x[i],D.y[i])); h = D.hk[i] if not np.isnan(D.hk[i]) else (2.5 if D.A[i]<40 else 4.6+(D.lvl[i]>0)*4); h = h if D.meas[i] else min(h,14); z = g+h; th = .12 if D.A[i]<40 else .45; m = MI["bl_clad2"] if D.A[i]<40 else MI["bl_clad1"]
    R.poly.append((p,z,m,t)); xy = np.asarray(p.exterior.coords)[:,:2]
    for a,b in zip(xy,xy[1:]): R.wall.append((*a,*b,z-th,z,m,t))
    q = inset(p,.35 if D.A[i]<40 else 1.2)
    if q is None: return
    L = q.exterior.length; n = int(np.clip(L/(2.6 if D.A[i]<40 else 9),4,24))
    for k in range(n): c = q.exterior.interpolate(L*k/n); w = .09 if D.A[i]<40 else .35; R.box.append((c.x,c.y,D.th[i],w,w,g-.5,z-th,MI["bl_frame_grey"],MI["bl_frame_grey"],t))

def one_block(D, R, i, es, h, top, erd, face, r):
    """choose the look of one larger building and queue its facades, roof and roof plant"""
    A, c, sp, t, poly = D.A[i], D.cls[i], D.spec[i], int(D.tile[i]), D.poly[i]; dc, db = D.dc[i], D.db[i]; ci = dc<720; bay = db<900; lod = zone(D,i); z0 = float(D.g0[i]); G = lambda *n: MI[n[int(r[11]*.9999*len(n))]]; fill = D.fill[i]
    if h<4.2 and A<260 and sp is None and c not in CHURCH and not ci: style = "punch"
    wd = min(D.hi[i]-D.lo[i]); balc = 0; shopf = 0; roofk = "flat"; wall = trim = None; glass = MI["window"]; frame = MI["bl_frame"]; fh, gf, sp_, ww, wh, sill = 3.1,3.4,3.1,1.35,1.5,.95; par = .9 if A>150 else .4
    name = D.name[i].lower(); retail = c in("retail","supermarket","commercial") or any(k in name for k in("store","retail","tesco","asda","lidl","aldi","costco","halfords","currys","warehouse","shed ","garage","motor","unit"))
    if c=="" and "hotel" in name: c = "hotel"
    if c in CHURCH or "church" in name and c=="": style = "church"
    elif c=="parking" or "car park" in name: style = "deck"
    elif c in SHEDCLS or (not ci and not bay and h<13 and A>420 and fill>.6 and wd>14 and (retail or c in("","commercial","service")) and r[0]<.86): style = "shed"
    elif c=="stadium" or c in("sports_centre","sports_hall"): style = "clad"
    elif ci or bay and h>8:
        if A<650 and h<19: style = "punch" if r[0]<.88 else "ribbon"                                        # older city plots
        elif A>4500: style = ("clad","punch","ribbon")[int(r[0]*3)]
        elif c in("office","commercial") or not bay and r[0]<.55 and c not in("apartments","dormitory","residential","hotel"): style = ("ribbon","curtain","punch")[int(r[1]*2.99)]
        else: style = "punch"
    elif c in("office","hospital","commercial") : style = "ribbon" if r[0]<.6 else "punch"
    elif c in("university","school","college") and h>9 and r[0]<.45: style = "ribbon"
    else: style = "punch"
    flats = c in("apartments","dormitory","residential","hotel") or (bay and style=="punch"); old = (ci and A<650 and h<19) or (not ci and not flats and not bay and dc<3000 and r[2]<.5 and h>6)
    if style=="punch":
        if old: wall = G("bl_stone","bl_red1","bl_port","bl_red2","bl_buff1","bl_white1","bl_red3","bl_pen1","bl_cream1","bl_stone"); trim = MI["bl_stone"] if wall!=MI["bl_stone"] else MI["bl_port"]; fh, gf, sp_, ww, wh, sill = 3.5,4.1,2.55,1.15,1.95,.8
        elif flats: wall = G("bl_red3","bl_buff1","bl_white1","bl_clad1","bl_buff3","bl_brown1","bl_white2","bl_red1") if h>9 else G("bl_red1","bl_red3","bl_buff1","bl_brown1","bl_buff2","bl_dash1"); fh, gf, sp_, ww, wh, sill = 2.95,3.1,2.9,1.5,1.55,.85; balc = int((h>10.5 or bay) and r[3]<.75 and c!="hotel"); frame = MI["bl_frame_dark"] if (h>11 and r[4]<.55) else frame
        else: wall = G("bl_conc1","bl_buff3","bl_clad4","bl_red3","bl_port","bl_buff2","bl_brown1"); fh, gf, sp_, ww, wh, sill = 3.5,4.0,2.9,1.55,1.9,.8; frame = MI["bl_frame_dark"] if r[4]<.5 else MI["bl_frame_grey"]
    elif style=="ribbon": wall = G("bl_conc1","bl_buff2","bl_clad1","bl_red3","bl_conc2","bl_brown1","bl_buff3","bl_port"); glass = G("bl_glz1","bl_glz2","bl_glz3","bl_glz4","bl_glz2","bl_glz1"); fh, gf, sp_, wh, sill = 3.6,4.0,1.65,1.75,.95; frame = MI["bl_frame_grey"] if r[4]<.6 else MI["bl_frame_dark"]
    elif style=="curtain": wall = G("bl_clad2","bl_clad3","bl_clad1"); glass = G("bl_glz1","bl_glz2","bl_glz3","bl_glz2"); fh, gf, sp_ = 3.8,4.4,1.55; frame = MI["bl_clad3"] if r[4]<.6 else MI["bl_clad1"]
    elif style=="deck": wall = G("bl_conc1","bl_conc2","bl_buff2","bl_red3"); fh, gf, sp_ = 2.9,3.0,7.5
    elif style=="clad": wall = G("bl_buff3","bl_clad4","bl_clad1","bl_port","bl_red3"); glass = MI["bl_glz2"]; fh, gf, sp_ = 4.6,5.0,4.2; frame = MI["bl_frame_dark"]
    elif style=="shed": wall = G("bl_shed1","bl_shed2","bl_shed3","bl_shed4","bl_shed5"); trim = G("bl_red3","bl_buff2","bl_brown1","bl_conc2","bl_red2"); glass = MI["bl_shopglass"]; frame = MI["bl_frame_dark"]; h = max(h,4.5)
    else: wall = G("bl_pen1","bl_pen2","bl_pen3","bl_red2"); trim = MI["bl_stone"]; h = float(np.clip(h*.8,4.5,11)) if A>120 else max(3.2,h*.8); frame = MI["bl_stone"]; glass = MI["glass_dark"]
    if sp: 
        style = sp.get("style",style); wall = MI[sp["wall"]] if "wall" in sp else wall; h = h if D.meas[i] else sp["h"]; fh = sp.get("fh",3.0 if sp.get("balc") else 3.45 if h>40 else fh); balc = sp.get("balc",0); gf = max(gf,4.2) if style!="deck" else gf; trim = wall; old = False; par = 1.1
        if style=="punch": sp_, ww, wh, sill = 2.75,1.45,1.6,.8; frame = MI["bl_frame_dark"]
        if style=="ribbon": sp_, wh, sill = 1.6,1.75,.95; glass = MI["bl_glz2"]
        if h>40 and style=="punch": glass = MI["bl_glz4"] if r[5]<.5 else MI["window"]
    trim = wall if trim is None else trim; shopf = int(ci and style in("punch","ribbon","curtain","clad") and c not in("university","school","hospital","church","residential") and dc<640) or int(retail and style!="shed")
    if shopf: gf = max(gf,4.3)
    if h<gf+1: gf = max(2.5,h-.5)
    # roof kind
    shp = D.shape[i]; pit = style not in("deck","clad","curtain","ribbon") and sp is None
    if style=="church" or (style=="shed" and fill>.72 and A<14000): roofk = "pitched"
    elif shp in("gabled","hipped","saltbox","pyramidal") and h<16: roofk = "pitched"
    elif shp!="flat" and pit and fill>.38 and D.nv[i]<46 and h<(15 if ci else 13.5) and wd<30:
        p = (.62 if A<420 else .25) if ci else (.82 if A<420 else .62 if A<1300 else .3); p *= .55 if bay else 1; roofk = "pitched" if r[6]<p else "flat"
    masses = []
    if sp and "masses" in sp and not D.meas[i]:
        lo, hi, th = D.lo[i], D.hi[i], D.th[i]; e = np.array([math.cos(th),math.sin(th)]); f = np.array([-e[1],e[0]]); 
        for a0,a1,b0,b1,hh in sp["masses"]:
            q = [e*(lo[0]+(hi[0]-lo[0])*a)+f*(lo[1]+(hi[1]-lo[1])*b) for a,b in((a0,b0),(a1,b0),(a1,b1),(a0,b1))]; masses += [(m,hh) for m in polys(shapely.intersection(poly,shapely.Polygon(q))) if m.area>90]
    rects = pitched_rects(D,i) if roofk=="pitched" else None
    if roofk=="pitched" and (not rects or sum(q[4] for q in rects)<.80*A): roofk = "flat" if style!="church" else "pitched"; rects = rects if style=="church" else None
    if roofk=="pitched" and not rects: roofk = "flat"
    parts, fit, pl = None, None, None
    if D.meas[i]:                                                            # what the laser survey says the roof is
        rc = pitched_rects(D,i) if (A<14000 and D.nv[i]<70 and (style=="church" or D.hk[i]<=22)) else None
        if style=="church": h = max(3.2,D.hk[i]*.72)
        if rc and sum(q[4] for q in rc)>=.78*A or rc and style=="church": fit = measured.spans(rc,D.th[i])
        if fit and (fit["tan"]<.09 or fit["mis"]>(1.6 if style=="church" else .55+.25*fit["tan"]) or fit["eaves"]-z0<1.8): fit = None
        if fit:
            roofk, rects = "pitched", rc; h = max(2.0,fit["eaves"]-z0); style = "punch" if style in("ribbon","curtain","deck") else style
            if style=="punch" and fit["tan"]<.2 and A>380 and fill>.6 and D.hk[i]<13 and c not in("hotel","apartments","residential","dormitory","office","university","school","college","hospital"): style = "shed"; wall = G("bl_shed1","bl_shed2","bl_shed3","bl_shed4","bl_shed5"); trim = G("bl_red3","bl_buff2","bl_brown1","bl_conc2","bl_red2"); glass = MI["bl_shopglass"]; frame = MI["bl_frame_dark"]
        elif style!="church" and sp is None and 45<A<3500 and D.hk[i]<=22 and (pl:=roofs.planes(poly,D.th[i])): roofk, rects = "planes", None; style = "punch" if style in("ribbon","curtain","deck") else style; h = max(2.0,D.hk[i]-1)
        elif style!="church" and sp is None and rc and 30<A<420 and dc>800 and D.step[i]>1.8 and D.hk[i]<13 and sum(q[4] for q in rc)>=.6*A:      # broken surface, no planes: a plain pitched roof at the surveyed height
            tan = .6; roofk, rects = "pitched", rc; w_ = max(min(q[1]-q[0],q[3]-q[2]) for q in rc); h = max(2.3,D.hk[i]-w_*tan/4); fit = dict(tan=tan,ns=[max(1,round(min(q[1]-q[0],q[3]-q[2])/11)) for q in rc]); style = "punch" if style in("ribbon","curtain","deck") else style
        elif style!="church": roofk, rects = "flat", None; parts = D.parts.get(i); h = max(2.4,D.hk[i]+(par if A>70 and D.hk[i]>4 else .1))
        if h<gf+1: gf = max(2.0,h-.5)
    nf = max(1,int(round((h-(par if roofk=="flat" else .15)-gf)/fh))+1); 
    if nf>1: fh = (h-(par if roofk=="flat" else .15)-gf)/(nf-1)
    htop = z0+h; f0 = z0+.1
    rear = G("bl_brown1","bl_red2","bl_buff2","bl_grey1","bl_brown2") if (old and ci) else wall; sign = G("bl_sign1","bl_sign2","bl_sign3","bl_sign4","bl_sign5","bl_sign6")
    base = [z0-1,f0,htop,gf,fh,nf]
    def edges(P,Q,L,nb,cov,rd,fc,base,style,extra=0):
        for k in range(len(L)):
            if L[k]<.05: continue
            zz = base[0]; S = STY[style]; n_ = int(nb[k]); road = rd[k]<24 and fc[k]>.45; ld = lod; w_ = wall
            if n_>=0 and cov[k]>.5:
                if top[n_]>=base[2]-.6: continue
                R.wall.append((*P[k],*Q[k],max(zz,top[n_]-1.2),base[2],rear,t)); continue
            if old and ci and not road: w_ = rear; ld = min(lod,2)
            if L[k]<1.5 or h<3: R.wall.append((*P[k],*Q[k],zz,base[2],w_,t)); continue
            sf = 1 if (shopf and rd[k]<20 and fc[k]>.2) else 0
            R.f.append((*P[k],*Q[k],*base,S,w_,glass,frame,trim,ld,t,sf,sp_,ww,wh,sill,balc,sign,int(r[7]*1e6)+k,int(old),int(road)))
    if pl: surveyed(D,R,i,es,pl,z0,f0,gf,fh,edges,style,erd,face,wall,t,G,old or ci or r[8]<.35,old or r[1]<.5,lod); return
    if parts: stepped(D,R,i,es,parts,z0,f0,gf,fh,par,edges,style,erd,face,wall,t,lod,r)
    else: edges(D.p[es],D.q[es],D.eL[es],D.nb[es],D.cov[es],erd[es],face[es],base,style)
    for ring in (() if parts else poly.interiors):
        xy = np.asarray(ring.coords)[:,:2]
        for a,b in zip(xy,xy[1:]):
            L = math.hypot(*(b-a))
            if L>.05: (R.f.append((*a,*b,*base,STY["punch" if style not in("ribbon","curtain") else style],rear,glass,frame,trim,min(lod,2),t,0,sp_,ww,wh,sill,0,sign,int(r[7]*1e6),0,0)) if L>2 and h>4 else R.wall.append((*a,*b,z0-1,htop,rear,t)))
    # roofs
    if roofk=="pitched":
        if style=="shed": rm = G("bl_sroof1","bl_sroof2","bl_sroof3"); tan = .17
        elif style=="church": rm = G("bl_slate1","bl_slate2","bl_slate3","bl_slate4"); tan = 1.15
        elif old or ci or r[8]<.35: rm = G("bl_slate1","bl_slate2","bl_slate3","bl_slate4"); tan = .62+.14*r[9]
        else: rm = G("bl_tile1","bl_tile2","bl_tile3","bl_tile4","bl_slate3"); tan = .52+.16*r[9]
        hip = style not in("shed","church") and r[10]<(.55 if shp=="" else 1.0*(shp=="hipped")); e = np.array([math.cos(D.th[i]),math.sin(D.th[i])]); f = np.array([-e[1],e[0]]); P = lambda a,b: tuple(e*a+f*b); gm = wall if style!="shed" else wall
        if sum(q[4] for q in rects)<.97*A: R.poly.append((poly,htop-.03,MI["bl_felt1"],t))
        if fit: tan = fit["tan"]; rm = G("bl_sroof1","bl_sroof2","bl_sroof3") if tan<.27 and rm not in(MI["bl_sroof1"],MI["bl_sroof2"],MI["bl_sroof3"]) else rm
        for kr,(x0,x1,y0,y1,_,ends) in enumerate(rects):
            w_, d_ = x1-x0, y1-y0; along = w_>=d_; ln, wd_ = (w_,d_) if along else (d_,w_); ns = fit["ns"][kr] if fit else max(1,int(math.ceil(wd_/(32 if style=="shed" else 17))))
            for s in range(ns):
                if along: a, b, c0, c1 = x0, x1, y0+wd_*s/ns, y0+wd_*(s+1)/ns; q = (P(a,c0),P(b,c0),P(b,c1),P(a,c1))
                else: a, b, c0, c1 = y0, y1, x0+wd_*s/ns, x0+wd_*(s+1)/ns; q = (P(c1,a),P(c1,b),P(c0,b),P(c0,a))
                hw = wd_/ns/2; g = f if not along else e; ea, eb = ends; q = [np.array(v) for v in q]
                if ea: q[0] = q[0]-g*hw; q[3] = q[3]-g*hw
                if eb: q[1] = q[1]+g*hw; q[2] = q[2]+g*hw
                R.roof.append((*q[0],*q[1],*q[2],*q[3],htop,hw*tan,hw if hip and not ea else 0,hw if hip and not eb else 0,rm,gm,t,.12 if (ns>1 or style in("church","shed")) else .4,.15))
        if style=="church" and A>230 and lod>=1:                                   # west tower or bellcote
            x0,x1,y0,y1,_,_ = rects[0]; along = (x1-x0)>=(y1-y0); s = min(5.2,.42*min(x1-x0,y1-y0)); q = P(x0+s/2,(y0+y1)/2) if along else P((x0+x1)/2,y0+s/2); hh = htop+min(x1-x0,y1-y0)/2*tan
            if r[3]<.45: R.box.append((*q,D.th[i],s,s,z0-1,hh+3,wall,MI["lead"],t)); R.box.append((*q,D.th[i],s+.5,s+.5,hh+2.6,hh+3.5,MI["bl_stone"],MI["lead"],t))
            else: R.box.append((*q,D.th[i],1.1,1.6,htop,hh+2.2,wall,MI["bl_stone"],t))
        if style=="punch" and lod>=2 and not ends_big(rects):
            x0,x1,y0,y1,_,_ = rects[0]; along = (x1-x0)>=(y1-y0); hw = min(x1-x0,y1-y0)/2
            if hw<8 and (old or r[1]<.5):
                for u_ in((.18,.82) if max(x1-x0,y1-y0)<22 else (.12,.5,.88)): q = P(x0+(x1-x0)*u_,(y0+y1)/2) if along else P((x0+x1)/2,y0+(y1-y0)*u_); z = htop+hw*tan; R.box.append((*q,D.th[i],.6 if along else 1.3,1.3 if along else .6,z-1.2,z+1.1,G("bl_red2","bl_brown1","bl_buff2"),MI["bl_pot"],t))
    elif not parts: flat_roof(D,R,i,poly,z0,htop,par,wall,trim if old else (MI["bl_clad1"] if style in("curtain","shed") else MI["bl_conc1"]),t,lod,r,sp and sp.get("crown"))
    if sp and sp.get("mast"): x, y = D.x[i], D.y[i]; R.box.append((x,y,D.th[i],1.6,1.6,htop,htop+sp["mast"]*.35,MI["bl_clad1"],MI["bl_clad1"],t)); R.box.append((x,y,D.th[i],.7,.7,htop,htop+sp["mast"]*.75,MI["bl_clad1"],MI["bl_clad1"],t)); R.box.append((x,y,D.th[i],.28,.28,htop,htop+sp["mast"],MI["bl_clad1"],MI["bl_clad1"],t))
    for m,hh in masses:
        m = shapely.geometry.polygon.orient(m,1.0); xy = np.asarray(m.exterior.coords)[:,:2]; p, q = xy[:-1], xy[1:]; L = np.hypot(*(q-p).T); n = len(L); fh = 3.0 if (sp.get("balc") or sp.get("fh")==3.0) else 3.5; nf = int(round((hh-1.1-4)/fh))+1; ts = sp.get("tstyle",style)
        if ts=="curtain": glass, frame, sp_ = MI["bl_glz1"], MI["bl_clad1"], 1.7
        if name.startswith("altolusso"): wall = MI["bl_white1"]
        b = [htop-3,z0+.1,z0+hh,4.0,(hh-1.1-4)/(nf-1),nf]; shopf = 0; edges(p,q,L,[-1]*n,[0]*n,[99]*n,[0]*n,b,ts); flat_roof(D,R,i,m,z0,z0+hh,1.1,wall,MI["bl_clad1"],t,lod,r,1)

def surveyed(D, R, i, es, pl, z0, f0, gf, fh, edges, style, erd, face, wall, t, G, slate, chim, lod):
    """a building under the roof planes found in the laser survey: walls run up to the roof, with windows up to the eaves and plain gables above"""
    m = pl.mesh()
    if m is None: return
    Q, sq, T, ts, peak = m; rm = G("bl_slate1","bl_slate2","bl_slate3","bl_slate4") if slate else G("bl_tile1","bl_tile2","bl_tile3","bl_tile4","bl_slate3"); rm = G("bl_sroof1","bl_sroof2","bl_sroof3") if style=="shed" else rm; pick_ = lambda s: np.where(s<.1,MI["bl_felt1"],np.where(s>2.4,wall,rm)).astype(int)
    if len(Q): R.quads.append((Q,pick_(sq),t))
    if len(T): R.tris.append((T,pick_(ts),t))
    todo = [(D.p[k],D.q[k],D.nb[k],D.cov[k],erd[k],face[k]) for k in range(es.start,es.stop)]
    for rg in D.poly[i].interiors: xy = np.asarray(rg.coords)[:,:2]; todo += [(a,b,-1,0,99,0) for a,b in zip(xy,xy[1:])]
    for a,b,nb,cov,e_,f_ in todo:
        if math.hypot(*(b-a))<.05: continue
        for A,B_,z,pp,zz in pl.eaves(a,b):
            z = max(z,z0+1.6); hh = z-z0; nf = max(1,int(round((hh-.15-gf)/fh))+1); g_ = gf if nf>1 else max(1.4,hh-.4); fl = (hh-.15-g_)/(nf-1) if nf>1 else fh; edges([A],[B_],[math.hypot(*(B_-A))],[nb],[cov],[e_],[f_],[z0-1,f0,z,g_,fl,nf],style)
            zz = np.maximum(zz,z); k = (zz[1:]+zz[:-1]-2*z>.02)&(np.hypot(*(pp[1:]-pp[:-1]).T)>.01); L = np.full(len(pp),z); q = np.stack([V3(pp[:-1],L[:-1]),V3(pp[1:],L[1:]),V3(pp[1:],zz[1:]),V3(pp[:-1],zz[:-1])],1)[k]
            if len(q): R.quads.append((q,np.full(len(q),int(wall)),t))
    if style=="punch" and lod>=2 and chim and peak[2]-z0<15: R.box.append((peak[0],peak[1],D.th[i],.6,1.3,peak[2]-1.2,peak[2]+1.0,G("bl_red2","bl_brown1","bl_buff2"),MI["bl_pot"],t))

def stepped(D, R, i, es, parts, z0, f0, gf, fh, par, edges, style, erd, face, wall, t, lod, r):
    """a building whose parts stand at different heights: every part gets its own walls and roof, walls between parts start at the lower roof"""
    P, Q, nb, cov = D.p[es], D.q[es], D.nb[es], D.cov[es]; e_, f_ = erd[es], face[es]; ln = shapely.linestrings(np.stack([P,Q],1)); shp = [p for p,_ in parts]; tops = [max(2.4,z-z0+par) for _,z in parts]; crown = D.spec[i] is not None and D.spec[i].get("crown")
    for k,(m,hh) in enumerate(zip(shp,tops)):
        nf = max(1,int(round((hh-par-gf)/fh))+1); g_ = gf if nf>1 else max(2.0,hh-par); fl = (hh-par-g_)/(nf-1) if nf>1 else fh
        for rg in (m.exterior,*m.interiors):
            xy = np.asarray(rg.coords)[:,:2]
            for a,b in zip(xy,xy[1:]):
                L = math.hypot(*(b-a))
                if L<.05: continue
                c = (a+b)/2; pt = shapely.points(c); d = shapely.distance(ln,pt); j = int(d.argmin()); n = np.array([b[1]-a[1],a[0]-b[0]])/L; args = ([a],[b],[L])
                if d[j]<.25: edges(*args,[nb[j]],[cov[j]],[e_[j]],[f_[j]],[z0-1,f0,z0+hh,g_,fl,nf],style); continue
                lo = 1e9
                for u in (.15,.5,.85):
                    w = shapely.points(a+(b-a)*u+n*.6); lo = min([lo]+[tops[q] for q,s in enumerate(shp) if q!=k and shapely.distance(s,w)<.4])
                if lo==1e9: edges(*args,[-1],[0],[99],[0],[z0-1,f0,z0+hh,g_,fl,nf],style); continue      # round an open yard
                if lo>=hh-.05: continue
                zs = z0+lo-par-.1; q = 0
                while q<nf and f0+(0 if q==0 else g_+(q-1)*fl)<zs-.05: q += 1
                if q>=nf or L<2: R.wall.append((*a,*b,zs,z0+hh,wall,t)); continue
                edges(*args,[-1],[0],[99],[0],[zs,f0+(0 if q==0 else g_+(q-1)*fl),z0+hh,g_ if q==0 else fl,fl,nf-q],style)
        flat_roof(D,R,i,m,z0,z0+hh,par,wall,MI["bl_clad1"] if style in("curtain","shed") else MI["bl_conc1"],t,lod,r,crown and hh==max(tops))
def ends_big(rects): return len(rects)>6
def pitched_rects(D, i):
    """cover a rectilinear footprint with up to six rectangles; ends that run into another part are flagged so roofs meet in valleys"""
    poly, th = D.poly[i], D.th[i]; c, s = math.cos(th), math.sin(th); xy = np.asarray(poly.exterior.coords)[:-1,:2]; U = xy[:,0]*c+xy[:,1]*s; V = -xy[:,0]*s+xy[:,1]*c; out = []; used = []
    def inside(a,b):
        ok = shapely.contains_xy(poly,a*c-b*s,a*s+b*c)
        for x0,x1,y0,y1 in used: ok &= ~((a>x0)&(a<x1)&(b>y0)&(b<y1))
        return ok
    if D.fill[i]>.93: q = [(U.min(),U.max(),V.min(),V.max())]
    else:
        for _ in range(6):
            r = bigrect(U,V,inside)
            if r is None or (r[1]-r[0])*(r[3]-r[2])<max(9,.03*D.A[i]) or min(r[1]-r[0],r[3]-r[2])<1.8: break
            used.append(r)
        q = used
    for x0,x1,y0,y1 in q:
        pts = [((x0-.5),(y0+y1)/2),((x1+.5),(y0+y1)/2)] if x1-x0>=y1-y0 else [((x0+x1)/2,y0-.5),((x0+x1)/2,y1+.5)]; end = [bool(len(q)>1 and shapely.contains_xy(poly,a*c-b*s,a*s+b*c)) for a,b in pts]; out.append((x0,x1,y0,y1,(x1-x0)*(y1-y0),end))
    return out

def flat_roof(D, R, i, poly, z0, htop, par, wall, cope, t, lod, r, crown):
    """felt or gravel roof behind a parapet, with coping, lift overruns, plant, ducts and rooflights"""
    A = poly.area; fm = (MI["bl_felt1"],MI["bl_felt2"],MI["bl_felt3"],MI["bl_gravel"])[int(r[2]*3.99)]; q = inset(poly,.32) if (A>70 and htop-z0>4.5) else None
    if q is None: R.poly.append((poly,htop-.02,fm,t)); return
    zr = htop-par; R.poly.append((q,zr,fm,t)); ring = poly.difference(q); R.poly += [(p,htop,cope,t) for p in polys(ring) if p.area>.05]
    for rg in [q.exterior,*q.interiors]:
        xy = np.asarray(rg.coords)[:,:2]
        ccw = shapely.is_ccw(rg); xy = xy[::-1] if (ccw==(rg is q.exterior)) else xy
        for a,b in zip(xy,xy[1:]): R.wall.append((*a,*b,zr,htop,wall,t))
    if A<160: return
    th = D.th[i]; e = np.array([math.cos(th),math.sin(th)]); f = np.array([-e[1],e[0]]); xy = np.asarray(q.exterior.coords)[:,:2]; U, V = xy@e, xy@f; u0,u1,v0,v1 = U.min(),U.max(),V.min(),V.max(); hsh = int(D.h[i]); taken = []; shapely.prepare(q)
    if crown:
        k = inset(poly,min(4.5,.16*math.sqrt(A)))
        if k is not None:
            hc = 3.6; m = shapely.geometry.polygon.orient(k,1.0); xy = np.asarray(m.exterior.coords)[:,:2]; R.poly.append((m,zr+hc,fm,t)); taken.append(m)
            for a,b in zip(xy,xy[1:]): R.wall.append((*a,*b,zr,zr+hc,MI["bl_clad2"],t))
            return
    n = min(4+int(A/260),26) if lod==3 else min(2+int(A/700),9); x = rnd(np.full(n*5,hsh,np.uint64)+np.arange(n*5,dtype=np.uint64),90).reshape(n,5)
    for j in range(n):
        a, b, s1, s2, k = x[j]
        if j==0: lx, ly, hh, m = 3.5+3*s1, 3+2*s2, 2.6+.5*k, wall                       # stair or lift head
        elif j==1 and A>350: lx, ly, hh, m = 5+min(8,A/250)*s1, 3.5+3*s2, 2.0+1.0*k, (MI["bl_clad2"],MI["bl_clad1"],MI["bl_shed4"])[int(k*2.99)]
        elif k<.35: lx, ly, hh, m = 1.0, 1.0+1.6*s1, 1.0+.5*s2, MI["bl_frame_grey"]
        elif k<.6: lx, ly, hh, m = 3+7*s1, .55, .6, MI["bl_clad1"]
        elif k<.8: lx, ly, hh, m = 1.5+1.5*s1, 1.2, .35, -1                              # rooflight
        else: lx, ly, hh, m = 1.8+1.5*s1, 1.6, 1.5+.8*s2, (MI["bl_clad2"],MI["bl_clad1"])[int(s1*1.99)]
        if s2<.5: lx, ly = ly, lx
        for tr in range(3):
            ca, cb = (.5+(a-.5)*(.9-.35*tr)), (.5+(b-.5)*(.9-.35*tr)); cu, cv = u0+(u1-u0)*ca, v0+(v1-v0)*cb; p = [e*(cu+dx*lx/2)+f*(cv+dy*ly/2) for dx,dy in((-1,-1),(1,-1),(1,1),(-1,1))]; bx = shapely.Polygon(p)
            if q.contains(bx) and all(not bx.intersects(o) for o in taken):
                taken.append(bx); cc = e*cu+f*cv; R.box.append((*cc,th,lx,ly,zr-.02,zr+hh,MI["bl_frame"] if m==-1 else m,MI["bl_glz3"] if m==-1 else (fm if j<2 else m),t)); break

def facades(E, F):
    """turn queued wall edges into real elevations"""
    p, q = F[:,0:2], F[:,2:4]; zb, f0, zt, gf, fh = F[:,4:9].T; nf = F[:,9].astype(int); S = F[:,10].astype(int); wall, glass, frame, trim, lod, t, shop = F[:,11:18].astype(int).T; sp, ww, wh, sill = F[:,18:22].T; balc = F[:,22]>0; sign = F[:,23].astype(int); seed = F[:,24].astype(np.uint64); old = F[:,25]>0; road = F[:,26]>0
    L = np.linalg.norm(q-p,axis=1); d = (q-p)/L[:,None]; nn = np.stack([d[:,1],-d[:,0]],1); K = np.arange(len(L)); P = lambda k,u,z,w=0: V3(p[k]+d[k]*np.asarray(u)[...,None]-nn[k]*(np.asarray(w)*np.ones(len(k)))[...,None],z)
    def rep(k, n):
        """repeat edges k n times each -> (edge index, running number)"""
        r = np.repeat(k,n); return r, np.arange(len(r))-np.repeat(_starts(n),n)
    fz = lambda k,f: np.where(f==0,f0[k],f0[k]+gf[k]+(f-1)*fh[k]); fht = lambda k,f: np.where(f==0,gf[k],fh[k])
    E.wall(p,q,zb,f0,wall,t); body = f0+gf+(nf-1)*fh; k = K[(zt-body>.02)&(S!=STY["shed"])&(S!=STY["blank"])&(S!=STY["church"])]; E.wall(p[k],q[k],body[k],zt[k],wall[k],t[k])
    # ---- shop and lobby ground floors
    sh = (shop>0)&(L>2.6)&(S!=STY["shed"])&(S!=STY["church"]); k = K[sh]; n = np.maximum(1,np.round(L[k]/3.0)).astype(int); r, c = rep(k,n); cw = L[r]/n.repeat(n); z1 = f0[r]+gf[r]; hi = lod[r]>=2
    dk = MI["bl_frame_dark"]; pier = np.where(old[r],trim[r],wall[r]); E.cells(p[r],d[r],c*cw,(c+1)*cw,f0[r],z1,c*cw+.16,(c+1)*cw-.16,f0[r]+np.where(c%4==1,.05,.45),z1-1.05,np.where(c%4==1,.5,.16),pier,MI["bl_shopglass"],dk,t[r],panes=2 if False else 1)
    E.bar(p[k],d[k],0,L[k],z1:=(f0+gf)[k]-1.0,z1+.72,.2,np.where(rnd(seed[k],1)<.75,sign[k],MI["bl_clad3"]),t[k],under=True); E.bar(p[k],d[k],-.05,L[k]+.05,z1+.72,z1+.95,.32,trim[k],t[k],under=True)
    first = sh.astype(int)
    # ---- masonry with separate windows
    k = K[(S==STY["punch"])&(nf>first)]; n = np.maximum(1,np.floor((L[k]-.3)/sp[k]*np.where(lod[k]==1,.7,1)).astype(int)); m = nf[k]-first[k]; r, c = rep(k,n*m); ncol = np.repeat(n,n*m); col = c%ncol; fl = c//ncol+first[r]; cw = L[r]/ncol; z = fz(r,fl); ht = fht(r,fl); w_ = np.minimum(ww[r],cw-.45); bal = balc[r]&(fl>0)&(((col+(seed[r]%3).astype(int))%3)<np.where(seed[r]%2==0,1,2))&(cw>2.2)&(L[r]>6)&(lod[r]>=2)
    ok = w_>.45; w_ = np.where(bal,np.minimum(cw-.5,2.0),w_); a0 = (col+.5)*cw-w_/2; a1 = a0+w_; b0 = z+np.where(bal,.08,sill[r]); b1 = np.minimum(np.where(bal,z+2.2,b0+np.where(old[r]&(fl>=nf[r]-1),wh[r]*.8,wh[r])),z+ht-.25); ok &= b1-b0>.4
    s = lod[r]==3; blank = s&~ok; E.wall(p[r[blank]]+d[r[blank]]*(col*cw)[blank][:,None],p[r[blank]]+d[r[blank]]*((col+1)*cw)[blank][:,None],z[blank],(z+ht)[blank],wall[r[blank]],t[r[blank]])
    x = s&ok
    for sash in(True,False):
        y = x&(old[r]==sash); j = r[y]; E.cells(p[j],d[j],(col*cw)[y],((col+1)*cw)[y],z[y],(z+ht)[y],a0[y],a1[y],b0[y],b1[y],np.where(old[j],.16,.2),wall[j],glass[j],frame[j],t[j],panes=2,split="h" if sash else "v")
    y = x&~bal; j = r[y]; E.bar(p[j],d[j],a0[y]-.08,a1[y]+.08,b0[y]-.13,b0[y],.09,np.where(trim[j]==wall[j],MI["bl_conc1"],trim[j]),t[j]); y = x&old[r]; j = r[y]; E.bar(p[j],d[j],a0[y]-.12,a1[y]+.12,b1[y],b1[y]+.24,.07,trim[j],t[j])
    k2 = k[lod[k]<3]; fb = f0[k2]+first[k2]*gf[k2]; E.wall(p[k2],q[k2],fb,body[k2],wall[k2],t[k2]); y = (lod[r]<3)&ok; j = r[y]; E.stuck(p[j],d[j],a0[y],a1[y],b0[y],b1[y],glass[j],np.where(old[j],trim[j],frame[j]),t[j],.08)
    # string courses and cornice on older city fronts
    k2 = K[old&road&(lod==3)&(S==STY["punch"])&(L>2)]; 
    for zz,o_,h_ in((f0+gf+.1,.1,.18),(zt-.95,.38,.32),(zt-.12,.12,.12)): E.bar(p[k2],d[k2],-.05,L[k2]+.05,zz[k2]-h_,zz[k2],o_,trim[k2],t[k2],under=True)
    # balconies
    y = np.where(bal&ok)[0]; j = r[y]
    if len(j):
        g0, g1 = a0[y]-.35, a1[y]+.35; dp = -1.35; zz = z[y]; A, B, C, Dd = P(j,g0,zz-.18),P(j,g1,zz-.18),P(j,g1,zz-.18,dp),P(j,g0,zz-.18,dp); up = lambda a,h: a+np.array([0,0,h]); sl = MI["bl_conc1"]
        E.quad(Dd,C,up(C,.2),up(Dd,.2),sl,t[j]); E.quad(up(Dd,.2),up(C,.2),up(B,.2),up(A,.2),sl,t[j]); E.quad(A,B,C,Dd,sl,t[j]); E.quad(A,Dd,up(Dd,.2),up(A,.2),sl,t[j]); E.quad(C,B,up(B,.2),up(C,.2),sl,t[j])
        gl = np.where(seed[j]%5<3,MI["bl_glz3"],MI["bl_clad3"]); 
        for a,b in((Dd,C),(A,Dd),(C,B)): E.quad(up(a,.28),up(b,.28),up(b,1.2),up(a,1.2),gl,t[j])
        E.quad(up(Dd,1.2)+V3(nn[j]*.03,0),up(C,1.2)+V3(nn[j]*.03,0),up(C,1.28)+V3(nn[j]*.03,0),up(Dd,1.28)+V3(nn[j]*.03,0),MI["bl_frame_grey"],t[j])
    # ---- strip windows
    k = K[(S==STY["ribbon"])&(nf>first)]; m = nf[k]-first[k]; r, fl = rep(k,m); fl = fl+first[r]; z = fz(r,fl); ht = fht(r,fl); b0 = z+sill[r]; b1 = np.minimum(b0+wh[r]+np.where(fl==0,.4,0),z+ht-.35); ep = np.minimum(.45,L[r]*.12); dep = .2
    E.quad(P(r,0*z,z),P(r,L[r],z),P(r,L[r],b0),P(r,0*z,b0),wall[r],t[r]); E.quad(P(r,0*z,b1),P(r,L[r],b1),P(r,L[r],z+ht),P(r,0*z,z+ht),wall[r],t[r]); 
    for ua,ub in((0*z,ep),(L[r]-ep,L[r])): E.quad(P(r,ua,b0),P(r,ub,b0),P(r,ub,b1),P(r,ua,b1),wall[r],t[r])
    y = lod[r]>=2; E.quad(*[v[y] for v in(P(r,ep,b0),P(r,L[r]-ep,b0),P(r,L[r]-ep,b0,dep),P(r,ep,b0,dep))],wall[r][y],t[r][y]); 
    nc = np.maximum(1,np.round((L[r]-2*ep)/(sp[r]*np.where(lod[r]==1,2.2,1)))).astype(int); r2, c = rep(np.arange(len(r)),nc); j = r[r2]; cw = (L[j]-2*ep[r2])/nc[r2]; u0 = ep[r2]+c*cw; E.quad(P(j,u0,b0[r2],dep),P(j,u0+cw,b0[r2],dep),P(j,u0+cw,b1[r2],dep),P(j,u0,b1[r2],dep),glass[j],t[j]); y = (lod[j]>=2)&(c>0); E.quad(*[v[y] for v in(P(j,u0-.04,b0[r2],dep-.07),P(j,u0+.04,b0[r2],dep-.07),P(j,u0+.04,b1[r2],dep-.07),P(j,u0-.04,b1[r2],dep-.07))],frame[j][y],t[j][y])
    y = (lod[j]==3); E.quad(*[v[y] for v in(P(j,u0,b0[r2]+.42*(b1-b0)[r2],dep-.05),P(j,u0+cw,b0[r2]+.42*(b1-b0)[r2],dep-.05),P(j,u0+cw,b0[r2]+.42*(b1-b0)[r2]+.06,dep-.05),P(j,u0,b0[r2]+.42*(b1-b0)[r2]+.06,dep-.05))],frame[j][y],t[j][y])
    # ---- curtain walling
    k = K[(S==STY["curtain"])&(nf>first)]; nc = np.maximum(1,np.round(L[k]/(sp[k]*np.where(lod[k]==1,2,1)))).astype(int); m = nf[k]-first[k]; r, c = rep(k,nc*m); ncol = np.repeat(nc,nc*m); col = c%ncol; fl = c//ncol+first[r]; cw = L[r]/ncol; z = fz(r,fl); ht = fht(r,fl); u0 = col*cw
    E.quad(P(r,u0+.03,z+.85),P(r,u0+cw-.03,z+.85),P(r,u0+cw-.03,z+ht),P(r,u0+.03,z+ht),glass[r],t[r]); E.quad(P(r,u0,z),P(r,u0+cw,z),P(r,u0+cw,z+.85),P(r,u0,z+.85),wall[r],t[r])
    r, c = rep(k,nc+1); u0 = np.clip(c*L[r]/np.repeat(nc,nc+1),.05,L[r]-.05); z0_ = f0[r]+first[r]*gf[r]; dp = -.14; A, B, C, Dd = [(P(r,u0+a,z0_,w),P(r,u0+a,body[r],w)) for a,w in((-.04,0),(-.04,dp),(.04,dp),(.04,0))]
    for a,b in((A,B),(B,C),(C,Dd)): E.quad(a[0],b[0],b[1],a[1],frame[r],t[r])
    r, fl = rep(k,m); z = fz(r,fl+first[r]); E.bar(p[r],d[r],0,L[r],z+.80,z+.88,.07,frame[r],t[r]); E.bar(p[r],d[r],0,L[r],z-.04,z+.04,.07,frame[r],t[r])
    # ---- car park decks
    k = K[S==STY["deck"]]; r, fl = rep(k,nf[k]); z = fz(r,fl); ht = fht(r,fl); E.quad(P(r,0*z,z+1.15,1.2),P(r,L[r],z+1.15,1.2),P(r,L[r],z+ht-.3,1.2),P(r,0*z,z+ht-.3,1.2),MI["bl_void"],t[r]); E.quad(P(r,0*z,z-.3),P(r,L[r],z-.3),P(r,L[r],z+1.15),P(r,0*z,z+1.15),wall[r],t[r]); E.quad(P(r,0*z,z+1.15),P(r,L[r],z+1.15),P(r,L[r],z+1.15,1.2),P(r,0*z,z+1.15,1.2),MI["bl_conc2"],t[r]); E.quad(P(r,0*z,z+ht-.3,1.2),P(r,L[r],z+ht-.3,1.2),P(r,L[r],z+ht-.3),P(r,0*z,z+ht-.3),MI["bl_conc2"],t[r])
    n = np.maximum(1,np.round(L[k]/7.5)).astype(int); r, c = rep(k,n+1); u0 = np.clip(c*L[r]/np.repeat(n,n+1),.2,L[r]-.2); E.quad(P(r,u0-.2,f0[r],.05),P(r,u0+.2,f0[r],.05),P(r,u0+.2,body[r],.05),P(r,u0-.2,body[r],.05),MI["bl_conc2"],t[r])
    # ---- large panelled walls with a glazed base and a few high windows
    k = K[(S==STY["clad"])]; E.wall(p[k],q[k],f0[k]+first[k]*gf[k],body[k],wall[k],t[k]); k = k[L[k]>5]; n = np.maximum(1,np.round(L[k]/8.4)).astype(int); r, c = rep(k,n); cw = L[r]/np.repeat(n,n); on = rnd(seed[r]+c.astype(np.uint64),3)
    for f in range(1,5): y = (on<.55)&(nf[r]>f)&(lod[r]>1); j = r[y]; z = f0[j]+gf[j]+(f-1)*fh[j]+1.1; E.stuck(p[j],d[j],(c*cw)[y]+1.0,((c+1)*cw)[y]-1.0,z,z+fh[j]*.45,glass[j],frame[j],t[j],.12)
    y = c>0; E.box(p[r][y]+d[r][y]*(c*cw)[y][:,None],d[r][y],nn[r][y],.7,.36,f0[r][y],(zt-.4)[r][y],trim[r][y],t[r][y]); y = first[r]==0; j = r[y]; E.stuck(p[j],d[j],(c*cw)[y]+.7,((c+1)*cw)[y]-.7,f0[j]+.3,f0[j]+3.0,glass[j],frame[j],t[j],.1)
    # ---- metal sheds: masonry plinth, ribbed cladding, loading doors, office windows
    k = K[S==STY["shed"]]; pl = f0+np.where(seed%3==0,.3,np.where(seed%3==1,1.1,2.3)); E.wall(p[k],q[k],f0[k],pl[k],trim[k],t[k]); E.wall(p[k],q[k],pl[k],zt[k],wall[k],t[k]); E.bar(p[k],d[k],0,L[k],zt[k]-.32,zt[k]+.02,.1,MI["bl_clad2"],t[k])
    n = np.floor(L[k]/6.5).astype(int); r, c = rep(k,n); cw = L[r]/np.repeat(np.maximum(n,1),n); kind = rnd(seed[r]//np.uint64(7)+c.astype(np.uint64),4); m = (c+.5)*cw; tall = np.minimum(4.3,(zt-f0)[r]-.9)
    y = (kind<.17)&(tall>2.2)&(L[r]>12); j = r[y]; E.stuck(p[j],d[j],(m-1.8)[y],(m+1.8)[y],f0[j]+.02,f0[j]+tall[y],pick(rnd(seed[j],5),["bl_shed5","bl_clad2","bl_shed2","bl_garage"]),MI["bl_clad3"],t[j],.14)
    y = (kind>.17)&(kind<np.where(road[r],.72,.34)); j = r[y]; w3 = np.where(road[j],2.4,1.1); E.stuck(p[j],d[j],m[y]-w3,m[y]+w3,f0[j]+np.where(road[j],.25,1.0),f0[j]+np.minimum(2.6,tall[y]),glass[j],frame[j],t[j],.08)
    # ---- churches: buttresses and tall lancets
    k = K[S==STY["church"]]; E.wall(p[k],q[k],f0[k],zt[k],wall[k],t[k]); k = k[L[k]>4]; n = np.maximum(1,np.floor(L[k]/3.6)).astype(int); r, c = rep(k,n); cw = L[r]/np.repeat(n,n); m = (c+.5)*cw; zh = (zt-f0)[r]; E.stuck(p[r],d[r],m-.42,m+.42,f0[r]+zh*.3,f0[r]+zh*.8,MI["glass_dark"],trim[r],t[r],.16); a = P(r,m-.58,f0[r]+zh*.8+.1,-.03); b = P(r,m+.58,f0[r]+zh*.8+.1,-.03); E.tri(a,b,P(r,m,f0[r]+zh*.8+.95,-.03),trim[r],t[r]); y = c>0; E.box(p[r][y]+d[r][y]*(c*cw)[y][:,None]+nn[r][y]*.25,d[r][y],nn[r][y],.5,.7,zb[r][y],f0[r][y]+zh[y]*.72,wall[r][y],t[r][y],top=trim[r][y])
    k = K[S==STY["blank"]]; E.wall(p[k],q[k],f0[k],zt[k],wall[k],t[k])

# ------------------------------------------------------------------ meshes
def meshes(E, col):
    import bpy
    if not E.q: return 0
    Q, qm, qt = np.concatenate(E.q), np.concatenate(E.qm), np.concatenate(E.qt); E.q = E.qm = E.qt = None
    d1, d2 = Q[:,2]-Q[:,0], Q[:,3]-Q[:,1]; ok = (np.cross(d1,d2)**2).sum(1)>4e-6; Q, qm, qt = Q[ok], qm[ok], qt[ok]
    if E.t: Tr, tm, tt = np.concatenate(E.t), np.concatenate(E.tm), np.concatenate(E.tt); ok = (np.cross(Tr[:,1]-Tr[:,0],Tr[:,2]-Tr[:,0])**2).sum(1)>4e-6; Tr, tm, tt = Tr[ok], tm[ok], tt[ok]
    else: Tr, tm, tt = np.zeros((0,3,3),np.float32), np.zeros(0,np.int16), np.zeros(0,np.int32)
    E.t = E.tm = E.tt = None; bad = ~np.isfinite(Q).all((1,2)); 
    if bad.any(): print("buildings: dropped non-finite quads",bad.sum()); Q, qm, qt = Q[~bad], qm[~bad], qt[~bad]
    o = np.argsort(qt,kind="stable"); Q, qm, qt = Q[o], qm[o], qt[o]; o = np.argsort(tt,kind="stable"); Tr, tm, tt = Tr[o], tm[o], tt[o]; made = {}
    for tl in np.union1d(qt,tt):
        a,b = np.searchsorted(qt,[tl,tl+1]); c,d = np.searchsorted(tt,[tl,tl+1]); q, t = Q[a:b], Tr[c:d]; m = np.concatenate([qm[a:b],tm[c:d]]).astype(int); nq, nt = len(q), len(t)
        v = np.concatenate([q.reshape(-1,3),t.reshape(-1,3)]); face = np.concatenate([np.repeat(np.arange(nq),4),nq+np.repeat(np.arange(nt),3)]); k = np.round((v.astype(np.float64)+(4500,4500,20))*400).astype(np.int64); key = (k[:,0]<<40)|(k[:,1]<<17)|k[:,2]
        # weld shared corners, but keep every window pane its own island (per-pane variation in the glass material)
        solo = GLASS[m][face]; kq = key[:nq*4].reshape(-1,4); kt = key[nq*4:].reshape(-1,3); dup = np.zeros(nq+nt,bool)
        for i,j in((0,1),(1,2),(2,3),(3,0),(0,2),(1,3)): dup[:nq] |= kq[:,i]==kq[:,j]
        for i,j in((0,1),(1,2),(2,0)): dup[nq:] |= kt[:,i]==kt[:,j]
        solo |= dup[face]; w = np.where(~solo)[0]; _, first, inv = np.unique(key[w],return_index=True,return_inverse=True); idx = np.empty(len(v),np.int32); idx[w] = inv; s = np.where(solo)[0]; idx[s] = len(first)+np.arange(len(s)); v = np.concatenate([v[w[first]],v[s]])
        um, lm = np.unique(m,return_inverse=True); me = bpy.data.meshes.new(f"buildings_{tl}"); me.vertices.add(len(v)); me.vertices.foreach_set("co",v.astype(np.float32).ravel()); me.loops.add(len(idx)); me.loops.foreach_set("vertex_index",idx)
        me.polygons.add(nq+nt); me.polygons.foreach_set("loop_start",np.concatenate([np.arange(nq)*4,nq*4+np.arange(nt)*3]).astype(np.int32))
        for i in um:
            if i not in made: nm = NAMES[i]; made[i] = mat(nm,*[M[nm][:3],M[nm][3],M[nm][4]],kind=M[nm][5]) if nm in M else mat(nm)
            me.materials.append(made[i])
        me.polygons.foreach_set("material_index",lm.astype(np.int32)); me.update(calc_edges=True); me.shade_flat(); ob = bpy.data.objects.new(me.name,me); col.objects.link(ob)
    return len(Q)*2+len(Tr)

def build(col, crop=None):
    t0 = time.time(); say = lambda s: VERBOSE and print(f"  buildings {time.time()-t0:6.1f}s {s}",flush=True)
    D = load(crop); say(f"loaded {D.n}"); roads(D); say("roads"); party(D); say("party walls"); classify(D); say(f"classes {np.bincount(D.cat)}")
    E = Emit(); houses(D,E); say(f"houses, quads {sum(map(len,E.q))}"); small(D,E); say(f"small, quads {sum(map(len,E.q))}")
    if "blocks" in globals(): blocks(D,E); say(f"blocks, quads {sum(map(len,E.q))}")
    n = meshes(E,col); say(f"meshes, triangles {n}"); return n
