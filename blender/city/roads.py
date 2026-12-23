"""Cardiff's streets, railways, bridges and traffic, from data/segment.parquet (Overture/OSM centrelines).
1. network(): centrelines -> nodes; every grade-separated crossing lifts the upper line; ramps ease the lift back to the ground
2. surfaces : carriageways, kerbs, pavements, paved streets and paths, unioned by class per tile and draped on ground_z
3. raised   : embankments with grass slopes or stone retaining walls, bridge decks with depth, parapets and piers
4. rail     : ballast, sleepers, rails, platforms;  5. UK road markings;  6. traffic and parked cars as linked instances
Areas listed as "ground_holes_xy" in landmarks/*.json are left empty: that landmark brings its own roads."""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from collections import defaultdict
from shapely import STRtree
from shapely.ops import linemerge, unary_union
from scipy.spatial import cKDTree
import scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra, connected_components
import scipy.sparse.linalg as spla

VEH,FOOT,RAIL=0,1,2; pi=math.pi
OFF={VEH:.30,FOOT:.24,RAIL:.42}                 # surface height above ground_z
# class: (carriageway width, pavement width each side, one-way width)
WID={"trunk":(12,2.5,8.4),"primary":(11,2.6,8),"secondary":(9,2.4,7),"tertiary":(8,2.2,6.5),"unclassified":(6.8,2.0,5.5),"residential":(6,1.8,5),
     "living_street":(5,0,5),"service":(4,0,4),"unknown":(3.5,0,3.5),"track":(2.8,0,2.8),"pedestrian":(8,0,8),
     "footway":(1.8,0,1.8),"path":(1.6,0,1.6),"steps":(2,0,2),"cycleway":(2.5,0,2.5),"bridleway":(2,0,2)}
SVC={"parking_aisle":5.0,"alley":3.2,"driveway":2.8}
WIDE={"Queen Street":16,"Saint Mary Street":17,"The Hayes":15,"High Street":15,"Working Street":13,"Central Square":14,"Churchill Way":13,"Charles Street":9,"Mill Lane":11,
      "Caroline Street":8,"Church Street":9,"Trinity Street":8,"Hills Street":10,"The Friary":10,"Bute Street":9}
MAIN=("trunk","primary","secondary","tertiary")
GRADE={VEH:.065,FOOT:.13,RAIL:.016}

@functools.lru_cache(None)
def holes():
    """union of every landmark's ground_holes_xy (None if there are none)"""
    ps=[]
    for f in glob.glob(f"{ROOT}/landmarks/*.json"):
        try: rings=json.load(open(f)).get("ground_holes_xy") or []
        except Exception: continue
        for r in rings:
            p=Polygon(r); ps+=polys(p if p.is_valid else p.buffer(0))
    return shapely.union_all(ps) if ps else None

@functools.lru_cache(None)
def levels():
    """[(area, xs, zs)] from "rail_level" in landmarks/*.json: tracks inside run at a set height (a function of x), on that landmark's own formation"""
    out=[]
    for f in glob.glob(f"{ROOT}/landmarks/*.json"):
        r=json.load(open(f)).get("rail_level")
        if r: out.append((Polygon(r["poly"]).buffer(0),*np.array(r["xz"],float).T))
    return out

# ====================================================================== 1. network and heights
class Line: pass
def _ivals(rules,key,val):
    out=[]
    for f in rules or []:
        v=f[key]
        if (val in v) if isinstance(v,(list,tuple)) else v==val: out.append(tuple(f["between"] or (0.,1.)))
    return out
def _load():
    x0,y0,x1,y1=bounds_xy(); m=60; lines=[]
    for r in table("segment"):
        c=r["class"]; sub=r["subclass"]; st=r["subtype"]
        if st=="water" or c is None: continue
        net=RAIL if st=="rail" else FOOT if c in("footway","path","steps","cycleway","bridleway") else VEH
        if sub in("sidewalk","crosswalk","cycle_crossing") and not _ivals(r["road_flags"],"values","is_bridge"): continue
        fl=(r["rail_flags"] if net==RAIL else r["road_flags"]) or []
        g=shapely.from_wkb(r["geometry"]); ll=shapely.get_coordinates(g); xy=np.column_stack(ll2xy(ll[:,0],ll[:,1]))
        if xy[:,0].max()<x0-m or xy[:,0].min()>x1+m or xy[:,1].max()<y0-m or xy[:,1].min()>y1+m: continue
        if pname(r)=="Battlement Walk": continue
        d=np.diff(ll,axis=0); la=np.radians((ll[1:,1]+ll[:-1,1])/2); L=np.hypot(d[:,0]*np.cos(la)*111320,d[:,1]*KY); cum=np.concatenate([[0],np.cumsum(L)])
        if cum[-1]<.3: continue
        t=cum/cum[-1]; tot=cum[-1]
        iv={k:_ivals(fl,"values","is_"+k) for k in("bridge","tunnel","covered","indoor","abandoned","link")}; iv["hole"]=[]
        lev=[(tuple(q["between"] or (0.,1.)),q["value"]) for q in r["level_rules"] or []]
        l=Line(); l.net=net; l.cls="rail" if net==RAIL else c; l.sub=sub; l.name=pname(r); l.iv=iv; l.lev=lev; l.tot=tot; l.id=r["id"]
        l.oneway=any(a["access_type"]=="denied" and (a["when"] or {}).get("heading")=="backward" and not (a["when"] or {}).get("mode") for a in r["access_restrictions"] or [])
        sl=[q["max_speed"]["value"] for q in r["speed_limits"] or [] if q.get("max_speed")]; l.speed=max(sl) if sl else 30
        l.rflag={v for f in fl for v in f["values"]}
        if net==RAIL: l.w,l.pw=3.6,0
        else:
            w,pw,ow=WID.get(c,WID["unknown"]); l.w=SVC.get(sub,w) if c=="service" else (ow if l.oneway else w); l.pw=pw
            if c=="pedestrian": l.w=WIDE.get(l.name,w)
            if sub=="link": l.w,l.pw=(5.5 if l.oneway else 8),0
            if l.speed>=50: l.pw=0; l.w=max(l.w,8.6) if sub!="link" else 6
            wr=r["width_rules"]
            if wr and wr[0]["between"] is None and wr[0]["value"]>1: l.w=float(wr[0]["value"])
        # clip to the model area, in runs
        ins=(xy[:,0]>x0-m)&(xy[:,0]<x1+m)&(xy[:,1]>y0-m)&(xy[:,1]<y1+m)
        if not ins.all():   # densify long lines first so that runs end near the edge
            n=np.maximum(1,np.ceil(np.hypot(*np.diff(xy,axis=0).T)/20).astype(int)); T=np.concatenate([np.linspace(t[i],t[i+1],n[i],endpoint=False) for i in range(len(n))]+[[t[-1]]])
            xy=np.column_stack([np.interp(T,t,xy[:,0]),np.interp(T,t,xy[:,1])]); t=T
            ins=(xy[:,0]>x0-m)&(xy[:,0]<x1+m)&(xy[:,1]>y0-m)&(xy[:,1]<y1+m)
        k=np.flatnonzero(np.diff(np.concatenate([[0],ins.astype(int),[0]])))
        for a,b in zip(k[::2],k[1::2]):
            if b-a<2: continue
            q=Line(); q.__dict__.update(l.__dict__); q.iv=dict(iv); q.xy=xy[a:b]; q.t=t[a:b]; lines.append(q)
    return lines
def _cut(l,ts):
    """insert vertices at fractions ts"""
    ts=np.array([x for x in ts if l.t[0]<x<l.t[-1]])
    if len(ts)==0: return
    T=np.unique(np.concatenate([l.t,ts])); keep=np.concatenate([[True],np.diff(T)*l.tot>.02]); e=l.t[-1]; T=T[keep]
    if T[-1]!=e: T[-1]=e
    l.xy=np.column_stack([np.interp(T,l.t,l.xy[:,0]),np.interp(T,l.t,l.xy[:,1])]); l.t=T
def _in(iv,m):
    r=np.zeros(m.shape,bool)
    for a,b in iv: r|=(m>=a)&(m<=b)
    return r
def _level(l,t):
    for (a,b),v in l.lev:
        if a-1e-9<=t<=b+1e-9: return v
    if any(a<=t<=b for a,b in l.iv["tunnel"]): return -1
    if any(a<=t<=b for a,b in l.iv["bridge"]): return 1
    return 0
def _merge(iv,gap):
    out=[]
    for a,b in sorted(iv):
        if out and a<=out[-1][1]+gap: out[-1]=(out[-1][0],max(b,out[-1][1]))
        else: out.append((a,b))
    return out
def _cum(xy): return np.concatenate([[0],np.cumsum(np.hypot(*np.diff(xy,axis=0).T))])
def _inside(l,area,minlen):
    """fraction intervals of a line that lie inside a polygon"""
    out=[]
    for q in shapely.get_parts(l.geom.intersection(area)):
        if q.geom_type!="LineString" or q.length<minlen: continue
        c=shapely.get_coordinates(q)[[0,-1]]; s=np.sort(shapely.line_locate_point(l.geom,shapely.points(c))); t=np.interp(s,_cum(l.xy),l.t); out.append((t[0],t[1]))
    return out

@functools.lru_cache(None)
def _water():
    P=[]
    for r in table("water"):
        g=geom_xy(r["geometry"])
        if "Polygon" in g.geom_type and r["class"] not in("swimming_pool","wastewater"): P+=[p for p in polys(g if g.is_valid else g.buffer(0))]
    return STRtree(P),P

@functools.lru_cache(None)
def network():
    lines=_load(); L=[]; H=holes()
    for l in lines:                                   # what is never drawn
        if "is_abandoned" in l.rflag and l.net==RAIL and not l.iv["bridge"]: continue
        if l.cls=="pedestrian" and "is_covered" in l.rflag: continue      # arcades are inside buildings
        if l.iv["indoor"] and l.iv["indoor"][0]==(0.,1.): continue
        if l.sub=="parking_aisle" and any(v<0 for _,v in l.lev): continue
        l.geom=shapely.linestrings(l.xy); L.append(l)
    if H is not None:
        shapely.prepare(H)
        for l in L:
            if H.intersects(l.geom): l.iv["hole"]=_inside(l,H,.05)
    # water without a bridge flag still needs a deck
    wt,wp=_water(); wi,li=STRtree([l.geom for l in L]).query(wp,predicate="intersects")
    byl=defaultdict(list)
    for a,b in zip(li,wi): byl[a].append(wp[b])
    for a,ps in byl.items():
        l=L[a]; e=3/l.tot; l.iv["bridge"]=l.iv["bridge"]+[(u-e,v+e) for u,v in _inside(l,shapely.union_all(ps),3 if l.net!=FOOT else 4)]
    # grade-separated crossings
    act=[i for i,l in enumerate(L) if l.net!=FOOT or l.iv["bridge"]]; G=[L[i].geom for i in act]; tr=STRtree(G); a,b=tr.query(G,predicate="crosses"); k=a<b; a,b=a[k],b[k]
    X=[]; odd=[]; cum=[_cum(L[i].xy) for i in act]
    for i,j in zip(a,b):
        A,B=L[act[i]],L[act[j]]
        for p in shapely.get_parts(shapely.intersection(G[i],G[j])):
            if p.geom_type!="Point": continue
            q=np.array([p.x,p.y])
            if H is not None and H.contains(p): continue
            if np.hypot(*(A.xy-q).T).min()<.03 and np.hypot(*(B.xy-q).T).min()<.03: continue
            sa,sb=G[i].line_locate_point(p),G[j].line_locate_point(p); ta,tb=np.interp(sa,cum[i],A.t),np.interp(sb,cum[j],B.t); la,lb=_level(A,ta),_level(B,tb)
            if la==lb:
                fa,fb=any(u<=ta<=v for u,v in A.iv["bridge"]),any(u<=tb<=v for u,v in B.iv["bridge"])
                if fa!=fb: la,lb=int(fa),int(fb)
                else:
                    if A.net!=B.net and FOOT not in(A.net,B.net) or (A.cls in MAIN and B.cls in MAIN): odd.append((A.cls,A.name,B.cls,B.name,p.x,p.y,la))
                    continue
            U,D,tu,td,su,sd,ci,cj=(A,B,ta,tb,sa,sb,cum[i],cum[j]) if la>lb else (B,A,tb,ta,sb,sa,cum[j],cum[i])
            if D.net==FOOT: continue                                                    # subways and towpaths just pass under
            if any(u<=td<=v and (v-u)*D.tot>80 for u,v in D.iv["tunnel"]): continue
            if D.cls=="pedestrian" and U.net==VEH: continue
            def dirn(M,c,s): e=min(max(np.searchsorted(c,s)-1,0),len(M.xy)-2); v=M.xy[e+1]-M.xy[e]; return v/(np.hypot(*v)+1e-9)
            du,dd=dirn(U,ci,su),dirn(D,cj,sd); sn=max(abs(du[0]*dd[1]-du[1]*dd[0]),.3); cs=abs(du@dd)
            half=min((D.w/2+max(D.pw,.6)+.8)/sn+U.w/2*cs/sn,38)
            C=5.7 if U.net==FOOT else 5.6 if U.net==RAIL else 5.9
            if D.cls in("service","unknown","track") : C-=1.0
            x=Line(); x.U,x.D,x.tu,x.td,x.half,x.C,x.p=U,D,tu,td,half,C,q; X.append(x)
            U.iv["bridge"]=U.iv["bridge"]+[(tu-half/U.tot,tu+half/U.tot)]
    network.odd=odd
    # split at rule changes, densify
    for l in L:
        l.iv["bridge"]=_merge(l.iv["bridge"],4/l.tot)
        _cut(l,[v for k in("bridge","tunnel","hole") for ab in l.iv[k] for v in ab])   # never at the crossing itself: that would join the two levels
        d=np.hypot(*np.diff(l.xy,axis=0).T); step=20 if l.net==RAIL else 12; n=np.maximum(1,np.ceil(d/step).astype(int))
        T=np.concatenate([np.linspace(l.t[i],l.t[i+1],n[i],endpoint=False) for i in range(len(n))]+[[l.t[-1]]])
        l.xy=np.column_stack([np.interp(T,l.t,l.xy[:,0]),np.interp(T,l.t,l.xy[:,1])]); l.t=T; m=(T[1:]+T[:-1])/2
        l.eb=_in(l.iv["bridge"],m); tn=np.zeros(len(m),bool); l.eh=_in(l.iv["hole"],m)
        for u,v in l.iv["tunnel"]:
            if (v-u)*l.tot>(120 if l.net==RAIL else 60) and not (l.net==RAIL and abs(l.xy[:,1]-1249).min()<60): tn|=(m>=u)&(m<=v)
        if l.net==FOOT: tn|=_in(l.iv["tunnel"],m)
        l.et=tn; l.eb&=~(tn|l.eh); l.el=np.array([_level(l,v) for v in m]); l.d=np.hypot(*np.diff(l.xy,axis=0).T)
    # nodes
    key={}; nx=[]
    for l in L:
        ids=np.empty(len(l.xy),int)
        for i,(x,y) in enumerate(l.xy):
            k=(l.net,round(x*20),round(y*20)); n=key.get(k)
            if n is None: n=key[k]=len(nx); nx.append((x,y,l.net))
            ids[i]=n
        l.n=ids
    nx=np.array(nx); N=len(nx); net=nx[:,2].astype(int); xy=nx[:,:2]
    gz=ground_z(xy[:,0],xy[:,1]); base=gz+np.array([OFF[0],OFF[1],OFF[2]])[net]
    ea=np.concatenate([l.n[:-1] for l in L]); eb_=np.concatenate([l.n[1:] for l in L]); el=np.concatenate([l.d for l in L]); br=np.concatenate([l.eb for l in L]); tn=np.concatenate([l.et for l in L]); eh=np.concatenate([l.eh for l in L])
    gr=np.concatenate([np.full(len(l.d),.045 if l.speed>=50 and l.net==VEH else .4 if l.cls=="steps" else GRADE[l.net]) for l in L]); lv=np.concatenate([l.el for l in L]); li=np.concatenate([np.full(len(l.d),i) for i,l in enumerate(L)])
    ok=~(tn|eh)
    # where one railway flies over another the two climb and fall more steeply and must not be tied together
    rx=np.array([x.p for x in X if x.U.net==RAIL and x.D.net==RAIL]).reshape(-1,2); mx=(xy[ea]+xy[eb_])/2
    fly=(net[ea]==RAIL)&(cKDTree(rx).query(mx)[0]<330) if len(rx) else np.zeros(len(ea),bool); gr=np.where(fly,.036,gr)
    # ties: parallel tracks and dual carriageways rise together
    dr=(xy[eb_]-xy[ea])/np.maximum(el,1e-6)[:,None]; dual=np.array([l.net==VEH and l.oneway and l.cls in("trunk","primary") and l.sub!="link" for l in L])[li]
    ta,tb,tw=[],[],[]
    for sel,R,rule in((np.flatnonzero((net[ea]==RAIL)&ok),13,"par"),(np.flatnonzero(dual&ok),16,"opp")):
        if len(sel)<2: continue
        T=cKDTree(mx[sel]); pr=T.query_pairs(R+4,output_type="ndarray"); i,j=sel[pr[:,0]],sel[pr[:,1]]; dot=(dr[i]*dr[j]).sum(1); v=mx[j]-mx[i]
        off=np.abs(dr[i,0]*v[:,1]-dr[i,1]*v[:,0]); al=np.abs((dr[i]*v).sum(1)); lvd=np.abs(lv[i]-lv[j])
        k=(li[i]!=li[j])&(al<12)&(off<R)&(off>2)&(lvd==0)&~(fly[i]&(off>5.5))&((np.abs(dot)>.97) if rule=="par" else (dot<-.95)); i,j=i[k],j[k]
        u=xy[ea[j]]-xy[ea[i]]; ta+=[ea[i]]; tb+=[ea[j]]; tw+=[.03+np.abs((dr[i]*u).sum(1))*np.maximum(gr[i],gr[j])]      # moving along the line costs the normal gradient
    ta=np.concatenate(ta) if ta else np.zeros(0,int); tb=np.concatenate(tb) if tb else np.zeros(0,int); tw=np.concatenate(tw) if tw else np.zeros(0)
    I=np.concatenate([ea[ok],ta]); J=np.concatenate([eb_[ok],tb]); W=np.concatenate([np.maximum(el[ok]*gr[ok],1e-4),tw])
    # bridge components: straight between abutments
    bi=np.flatnonzero(br&ok); deg_b=np.bincount(np.r_[ea[bi],eb_[bi]],minlength=N); deg=np.bincount(np.r_[ea[ok],eb_[ok]],minlength=N)
    free=(deg_b>1)&(deg_b==deg); w=1/np.maximum(el[bi],.05); Lap=sp.coo_matrix((np.r_[w,w,-w,-w],(np.r_[ea[bi],eb_[bi],ea[bi],eb_[bi]],np.r_[ea[bi],eb_[bi],eb_[bi],ea[bi]])),(N,N)).tocsr()
    fr=np.flatnonzero(free); fx=np.flatnonzero((deg_b>0)&~free); LU=spla.splu((Lap[fr][:,fr]+sp.identity(len(fr))*1e-9).tocsc()) if len(fr) else None
    def straight(z):
        q=z.copy()
        if LU is not None: q[fr]=LU.solve(-(Lap[fr][:,fx]@z[fx]))
        return q
    nc,comp=connected_components(sp.coo_matrix((np.ones(len(bi)),(ea[bi],eb_[bi])),(N,N)),directed=False)
    clen=np.bincount(comp[ea[bi]],weights=el[bi],minlength=nc)
    M=400.0
    def spread(F,W,sources):
        A=sp.coo_matrix((np.r_[W,np.maximum(M-F[sources],1e-3)],(np.r_[I,np.full(len(sources),N)],np.r_[J,sources])),(N+1,N+1)).tocsr()
        d=dijkstra(A,directed=False,indices=N)[:N]; return M-d
    # the long viaducts stand well clear of the ground even where the map shows nothing under them (estimated 6.5-8 m)
    prt=np.unique(np.r_[ea[tn],eb_[tn]]); prt=prt[(net[prt]==VEH)&(deg[prt]>0)]; cap=np.full(N,1e9)
    if len(prt):
        A=sp.coo_matrix((np.r_[W,np.full(len(prt),1e-3)],(np.r_[I,np.full(len(prt),N)],np.r_[J,prt])),(N+1,N+1)).tocsr(); cap=dijkstra(A,directed=False,indices=N)[:N]
    big=np.zeros(N,bool); hs=np.zeros(N)
    for l in L:
        if l.net==VEH and l.speed>=30 and l.cls in("trunk","primary") and l.eb.any():
            e=np.flatnonzero(l.eb)
            for run in np.split(e,np.flatnonzero(np.diff(e)>1)+1):
                if l.d[run].sum()>250: n=l.n[run[0]:run[-1]+2]; big[n]=True; hs[n]=8.0 if "Butetown" in l.name else 6.8
    vf=np.where(big,base+np.minimum(hs,cap*.85),base); Zs=np.full(N,-1e9); Zs[big]=vf[big]; flat=np.full(N,np.nan)
    for a,xs,zs in levels(): k=np.flatnonzero((net==RAIL)&shapely.contains_xy(a,xy[:,0],xy[:,1])); flat[k]=np.interp(xy[k,0],xs,zs); Zs[k]=flat[k]
    for x in X:
        l=x.U; k=np.abs(l.t-x.tu)*l.tot<=x.half+.5; x.nu=l.n[k]; x.nd=x.D.n[np.argmin(np.abs(x.D.t-x.td))]
        if len(x.nu)==0: x.nu=l.n[[np.argmin(np.abs(l.t-x.tu))]]
    z=base.copy()
    for it in range(6):
        new=Zs.copy()
        for x in X: new[x.nu]=np.maximum(new[x.nu],z[x.nd]+x.C)
        z0=straight(np.maximum(z,new)); so=np.flatnonzero((new>base+.02)|(z0>base+.05)); F=np.maximum(new,np.where(z0>base+.05,z0,-1e9)); zz=np.maximum(base,spread(F,W,so)) if len(so) else base
        dz=np.abs(zz-z).max(); z=zz; Zs=np.maximum(Zs,new)
        if dz<.03: break
    # ease the kinks
    r=z>base+.02; near=r.copy()
    for _ in range(3): near[I[near[J]]]=True; near[J[near[I]]]=True
    A=sp.coo_matrix((np.ones(2*len(I)),(np.r_[I,J],np.r_[J,I])),(N,N)).tocsr(); dA=np.maximum(np.asarray(A.sum(1)).ravel(),1); fl=np.maximum(base,Zs-.15)
    for _ in range(25): z=np.where(near,np.maximum(fl,.4*z+.6*(A@z)/dA),z)
    z=np.where(near&(z-base<.05),base,z)
    z=np.where(np.isfinite(flat),flat,z)
    # a path on a road bridge: the deck already has pavements, so drop it; beside a motorway viaduct it shares the deck height
    def ends(net_): return [(l,i) for l in L if (l.net==FOOT)==net_ and l.net!=RAIL for i in np.flatnonzero(l.eb)]
    vb,fb=ends(False),ends(True); lift=[]
    if vb and fb:
        mid=lambda E:np.array([(l.xy[i]+l.xy[i+1])/2 for l,i in E]); dd=lambda E:np.array([(l.xy[i+1]-l.xy[i])/max(l.d[i],1e-6) for l,i in E])
        mv,mf,dv,df=mid(vb),mid(fb),dd(vb),dd(fb); T=cKDTree(mv); qd,qi=T.query(mf,k=6,distance_upper_bound=22)
        for a,(l,i) in enumerate(fb):
            for d_,b_ in zip(qd[a],qi[a]):
                if not np.isfinite(d_): break
                v,j=vb[b_]; lat=abs(dv[b_][0]*(mf[a]-mv[b_])[1]-dv[b_][1]*(mf[a]-mv[b_])[0])
                if abs(dv[b_]@df[a])<.9: continue
                if v.pw>0 and lat<v.w/2+v.pw+4: l.et[i]=True; l.eb[i]=False; break
                if v.pw==0 and lat<16: lift+=[(l.n[i],z[v.n[j]]),(l.n[i+1],z[v.n[j+1]])]; break
    if lift: so=np.array([n for n,_ in lift]); z[so]=np.maximum(z[so],[q for _,q in lift])
    # footpaths meeting a raised road start at its height
    vk={(k[1],k[2]):n for k,n in key.items() if k[0]==VEH}; fs=[]
    for k,n in key.items():
        if k[0]==FOOT:
            v=vk.get((k[1],k[2]))
            if v is not None and z[v]>base[v]+.3: fs.append((n,z[v]+.02))
    fs+=[(n,z[n]) for n,_ in lift]
    if fs:
        F=z.copy(); so=np.array([n for n,_ in fs]); F[so]=np.maximum(F[so],[q for _,q in fs]); z2=spread(F,W,so); fm=net==FOOT; z=np.where(fm,np.maximum(z,z2),z)
    for l in L: l.z=z[l.n]; l.g=gz[l.n]; l.h=l.z-base[l.n]
    network.deg=deg; network.flat=np.isfinite(flat); network.xy=xy; network.net=net; network.X=X; network.zn=z; network.base=base; network.iters=it
    return L

# ====================================================================== geometry helpers
class Geo:
    """triangles by material, kept as numpy arrays and written with foreach_set"""
    def __init__(s,name): s.name=name; s.V=[]; s.F=[]; s.M=[]; s.mats=[]; s.n=0
    def add(s,V,F,m):
        V=np.asarray(V,"f8").reshape(-1,3); F=np.asarray(F,int).reshape(-1,3)
        if len(F)==0: return
        if m not in s.mats: s.mats.append(m)
        s.V.append(V); s.F.append(F+s.n); s.M.append(np.full(len(F),s.mats.index(m))); s.n+=len(V)
    def quads(s,a,b,c,d,m):
        """arrays of corners (n,3), counter-clockwise seen from outside"""
        n=len(a)
        if n==0: return
        i=np.arange(n); s.add(np.concatenate([a,b,c,d]),np.concatenate([np.column_stack([i,i+n,i+2*n]),np.column_stack([i,i+2*n,i+3*n])]),m)
    def tris(s): return sum(len(f) for f in s.F)
    def finish(s,col,smooth=False):
        import bpy
        if not s.F: return None
        V=np.concatenate(s.V); F=np.concatenate(s.F); M=np.concatenate(s.M)
        if not len(F): return None
        u,F=np.unique(F,return_inverse=True); V=V[u]; F=F.reshape(-1,3); me=bpy.data.meshes.new(s.name)
        me.vertices.add(len(V)); me.vertices.foreach_set("co",V.astype("f4").ravel()); me.loops.add(3*len(F)); me.loops.foreach_set("vertex_index",F.astype("i4").ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start",np.arange(0,3*len(F),3,dtype="i4"))
        for m in s.mats: me.materials.append(rmat(m))
        me.polygons.foreach_set("material_index",M.astype("i4")); me.polygons.foreach_set("use_smooth",np.full(len(F),smooth)); me.update(calc_edges=True); me.validate()
        o=bpy.data.objects.new(s.name,me); col.objects.link(o); return o
OWN={ # name: (rgb, roughness, metallic, kind)
 "road_main":((66,66,69),.9,0,"asphalt"),"road_res":((80,79,80),.92,0,"asphalt"),"road_svc":((92,91,90),.93,0,"asphalt"),"cycle_red":((112,74,64),.92,0,"asphalt"),
 "pavement":((136,132,125),.88,0,"slabs"),"pavement_tar":((104,102,100),.93,0,"asphalt"),"kerb":((166,162,154),.85,0,None),"setts":((132,116,104),.85,0,"slabs"),
 "granite_paving":((158,152,144),.8,0,"slabs"),"tarpath":((112,108,102),.93,0,"asphalt"),"dirtpath":((132,118,96),.95,0,"ground"),
 "mark_white":((206,205,198),.75,0,None),"mark_yellow":((196,160,58),.75,0,None),
 "rail_ballast":((88,81,75),.97,0,"asphalt"),"sleeper":((126,121,113),.9,0,None),"rail_steel":((124,108,96),.45,.6,None),"rail_top":((176,176,176),.25,.9,None),
 "bridge_steel":((78,88,86),.55,.2,None),"retaining":((112,104,95),.92,0,"rubble"),"embank":((84,96,56),.95,0,"ground"),"platform_edge":((214,212,204),.7,0,None),
 "galv":((150,154,156),.45,.7,None),"deck_wood":((128,112,92),.85,0,"boards")}
def rmat(n):
    if n in OWN: c,r,m,k=OWN[n]; M=mat(n,c,r,m,kind=k)
    else: M=mat(n)
    if n.startswith("mark_") and not M.get("no_shadow"):                        # paint sits a few cm above the tarmac mesh, so it must not cast a shadow
        t=M.node_tree; o=next(q for q in t.nodes if q.type=="OUTPUT_MATERIAL"); s=o.inputs["Surface"].links[0].from_socket; x=t.nodes.new("ShaderNodeMixShader"); l=t.nodes.new("ShaderNodeLightPath"); c=t.nodes.new("ShaderNodeBsdfTransparent")
        t.links.new(l.outputs["Is Shadow Ray"],x.inputs[0]); t.links.new(s,x.inputs[1]); t.links.new(c.outputs[0],x.inputs[2]); t.links.new(x.outputs[0],o.inputs["Surface"]); M["no_shadow"]=1
    return M

def _box(): return sbox(*bounds_xy())
@functools.lru_cache(None)
def _rough(cell=20):
    """how far the ground strays from a flat 20 m cell: such cells are cut finer"""
    x0,y0,x1,y1=bounds_xy(); xs=np.arange(math.floor(x0/cell)-3,math.ceil(x1/cell)+3); ys=np.arange(math.floor(y0/cell)-3,math.ceil(y1/cell)+3); X,Y=np.meshgrid(xs*cell,ys*cell)
    f=lambda u,v:ground_z(X+u*cell,Y+v*cell); a,b,c,d=f(0,0),f(1,0),f(0,1),f(1,1); e=0
    for u,v in((.5,.5),(.25,.25),(.75,.75),(.25,.75),(.75,.25),(.5,0),(0,.5)):
        e=np.maximum(e,np.abs(f(u,v)-((a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v)))
    e=np.maximum(e,np.abs(a+d-b-c)/4); return e,int(xs[0]),int(ys[0])
def clip_rect(a,r):
    """fast rectangle clip; the odd polygon that GEOS' fast path rejects goes through a normal intersection"""
    try: return shapely.clip_by_rect(a,*r)
    except shapely.errors.GEOSException:
        if len(a)==1: b=a[0].bounds; return shapely.intersection(a if a[0].is_valid else shapely.make_valid(a),sbox(max(r[0],b[0]-1),max(r[1],b[1]-1),min(r[2],b[2]+1),min(r[3],b[3]+1)))
        h=len(a)//2; return np.concatenate([clip_rect(a[:h],r),clip_rect(a[h:],r)])
def cells(g,cell=20,fine=.03):
    """polygons of g cut on the 20 m grid (10/5 m where the ground is curved)"""
    ps=[p for p in polys(g)]
    if not ps: return []
    E,i0,j0=_rough(); ps=np.array(ps,object); out=[]
    B=shapely.bounds(ps)
    def strips(ps,B,ax,c):
        lo=np.floor(B[:,ax]/c+1e-9).astype(int); hi=np.ceil(B[:,ax+2]/c-1e-9).astype(int); one=hi-lo<=1; res=[(lo[one],ps[one])]; many=ps[~one]
        if len(many):
            l2,h2=lo[~one],hi[~one]
            for k in range(l2.min(),h2.max()):
                s=(l2<=k)&(h2>k)
                if not s.any(): continue
                q=shapely.get_parts(clip_rect(many[s],(k*c,-1e6,(k+1)*c,1e6) if ax==0 else (-1e6,k*c,1e6,(k+1)*c))); q=q[(shapely.get_type_id(q)==3)]; q=q[shapely.area(q)>.004]; res.append((np.full(len(q),k),q))
        return np.concatenate([a for a,_ in res]),np.concatenate([b for _,b in res])
    I,ps=strips(ps,B,0,cell); order=np.argsort(I,kind="stable"); I,ps=I[order],ps[order]
    for a,b in zip(*(lambda u:(u,np.r_[u[1:],len(I)]))(np.flatnonzero(np.r_[True,np.diff(I)>0]) if len(I) else np.zeros(0,int))):
        q=ps[a:b]; J,q=strips(q,shapely.bounds(q),1,cell)
        if len(q)==0: continue
        e=E[np.clip(J-j0,0,E.shape[0]-1),np.clip(I[a]-i0,0,E.shape[1]-1)]; out.append(q[e<=fine])
        for lo,hi,c in((fine,4*fine,10),(4*fine,1e9,5)):
            r=q[(e>lo)&(e<=hi)]
            if len(r):
                k,r=strips(r,shapely.bounds(r),0,c)
                if len(r): _,r=strips(r,shapely.bounds(r),1,c); out.append(r)
    return np.concatenate(out) if out else []
def tri(ps):
    """many small polygons -> one vertex and one triangle array"""
    V=[];F=[];n=0
    for p in ps:
        rings=[shapely.get_coordinates(p.exterior)[:-1]]+[shapely.get_coordinates(r)[:-1] for r in p.interiors]; v=rings[0] if len(rings)==1 else np.vstack(rings)
        if len(v)<3: continue
        if len(v)==3: t=np.array([[0,1,2]])
        elif len(v)==4 and len(rings)==1 and p.area>.999*shapely.convex_hull(p).area: t=np.array([[0,1,2],[0,2,3]])
        else: t=mapbox_earcut.triangulate_float64(v,np.cumsum([len(r) for r in rings]).astype("u4")).reshape(-1,3).astype(int)
        V.append(v); F.append(t+n); n+=len(v)
    if not V: return np.zeros((0,2)),np.zeros((0,3),int)
    V=np.concatenate(V); F=np.concatenate(F); a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]; cr=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
    F[cr<0]=F[cr<0][:,::-1]; return V,F[np.abs(cr)>1e-4]
def lay(G,g,zf,m):
    """polygon laid on a surface: zf(x,y) gives its height"""
    V,F=tri(cells(g))
    if len(F): G.add(np.column_stack([V,zf(V[:,0],V[:,1])]),F,m)
def ground(off): return lambda x,y:ground_z(x,y)+off
def rings(g,seg=0):
    """boundary polylines (closed), exterior CCW and holes CW, so the outside is always on the right"""
    out=[]
    for p in polys(g):
        p=shapely.geometry.polygon.orient(p,1.0)
        for r in [p.exterior,*p.interiors]:
            a=shapely.get_coordinates(shapely.segmentize(r,seg) if seg else r); k=np.r_[True,np.hypot(*np.diff(a,axis=0).T)>.02]; a=a[k]
            if len(a)>3: out.append(a)
    return out
def normals(a,closed):
    """right-hand normals with mitre, for a polyline"""
    d=np.diff(a,axis=0); d/=np.maximum(np.hypot(*d.T),1e-9)[:,None]; n=np.column_stack([d[:,1],-d[:,0]])
    if closed: p=np.vstack([n[-1],n]); q=np.vstack([n,n[0]])
    else: p=np.vstack([n[0],n]); q=np.vstack([n,n[-1]])
    m=p+q; L=np.maximum((m*m).sum(1)/2,.35); return m/L[:,None]
def buf(lines,r,cap="flat",q=3): return shapely.buffer(np.asarray(lines,object),np.asarray(r,float),quad_segs=q,cap_style=cap,join_style="round")

# ====================================================================== 2. chunks and ground-level surfaces
class Chunk: pass
def chunks():
    """runs of edges in one state: 'g' on the ground, 'e' raised on an embankment, 'b' bridge deck"""
    L=network(); out=[]; adj=defaultdict(set)
    for l in L:
        st=np.where(l.et,3,np.where(l.eb,2,np.where((l.h[1:]>.06)|(l.h[:-1]>.06),1,0))); st=np.where(l.eh,0,st); st=np.where(network.flat[l.n[1:]]&network.flat[l.n[:-1]]&(st==1),0,st); k=np.flatnonzero(np.r_[True,np.diff(st)!=0]); l.st=st
        for i in range(len(st)): adj[l.n[i]].add((id(l),i,st[i])); adj[l.n[i+1]].add((id(l),i,st[i]))
        for a,b in zip(k,np.r_[k[1:],len(st)]):
            if st[a]==3: continue
            c=Chunk(); c.l=l; c.a=a; c.b=b; c.st="geb"[st[a]]; c.xy=l.xy[a:b+1]; c.z=l.z[a:b+1]; c.h=l.h[a:b+1]; c.n=l.n[a:b+1]; c.len=l.d[a:b].sum()
            if c.len<.05: continue
            c.line=shapely.linestrings(c.xy); c.net=l.net; c.w=l.w; c.pw=l.pw; c.cls=l.cls; out.append(c)
    chunks.adj=adj; return out
def kind(l):
    c=l.cls
    if c in MAIN or c=="unclassified": return "main"
    if c in("residential","living_street"): return "res"
    if c in("service","unknown","track"): return "svc"
    if c=="pedestrian": return "ped"
    return c
TILE=400
def _runs(q,near):
    """parts of a path that are not just the pavement beside a road (drops stretches of 10 m or more inside `near`)"""
    s=np.arange(.5,q.length,2.0); a=shapely.get_coordinates(shapely.line_interpolate_point(q,s)); f=shapely.contains_xy(near,a[:,0],a[:,1])
    if not f.any(): return [q]
    k=np.flatnonzero(np.r_[True,np.diff(f.astype(int))!=0]); e=np.r_[k[1:],len(f)]; out=[]; st=None
    for i,j in zip(k,e):
        if f[i] and (j-i)*2>=10:
            if st is not None: out.append((st,s[i-1])); st=None
        elif st is None and not f[i]: st=0 if i==0 else s[i]-2
    if st is not None: out.append((st,q.length))
    return [shapely.ops.substring(q,u,v) for u,v in out if v-u>4]
def star_arms(C):
    """arms of every junction of ground-level roads: node -> [(chunk, outward polyline)]"""
    adj=chunks.adj; star=defaultdict(list)
    for c in C:
        if c.st!="g" or c.net!=VEH or kind(c.l) not in("main","res"): continue
        star[c.n[0]].append((c,c.xy)); star[c.n[-1]].append((c,c.xy[::-1]))
        for i in range(1,len(c.xy)-1):
            if network.deg[c.n[i]]>2: star[c.n[i]]+=[(c,c.xy[i:]),(c,c.xy[:i+1][::-1])]
    return {n:A for n,A in star.items() if len(A)>=3 and all(q in(0,3) for _,_,q in adj[n])}
def surfaces(C,clip,cut,star):
    """ground-level polygons of one tile by material. cut = footprint of embankments"""
    adj=chunks.adj; S={}; H=holes(); g=[c for c in C if c.st=="g"]; by=defaultdict(list); U=lambda *a:shapely.union_all(np.array(a,object)); D=shapely.difference; E=Polygon()
    big=clip.buffer(45,join_style="mitre")
    for c in g: by[kind(c.l) if c.net!=RAIL else "rail"].append(c)
    ln=lambda cs:shapely.clip_by_rect(np.array([c.line for c in cs],object),*big.bounds)
    def area(cs,extra=lambda c:0):
        if not cs: return E
        b=buf(ln(cs),[c.w/2+extra(c) for c in cs]); P=[];R=[]
        for c in cs:
            for n,p in((c.n[0],c.xy[0]),(c.n[-1],c.xy[-1])):
                if all(q in(0,3) for _,_,q in adj[n]): P.append(p); R.append(c.w/2+extra(c))
        return shapely.union_all(np.r_[b,shapely.buffer(shapely.points(np.array(P)),np.array(R),quad_segs=3)] if P else b)
    fil={"main":[],"res":[]}; arms=[];aw=[];idx=[];who=[]; k=0; x0,y0,x1,y1=clip.bounds; seen=set()
    for c in by["main"]+by["res"]:
        for n in c.n:
            if n in seen or n not in star: continue
            seen.add(n); p=network.xy[n]
            if not(x0-20<p[0]<x1+20 and y0-20<p[1]<y1+20): continue
            for d,xy in star[n]:
                s=_cum(xy); e=min(15,s[-1]); arms.append(np.vstack([xy[s<e-.01],[np.interp(e,s,xy[:,0]),np.interp(e,s,xy[:,1])]])); aw.append(d.w/2); idx.append(k)
            who.append("main" if any(kind(d.l)=="main" for d,_ in star[n]) else "res"); k+=1
    if arms:
        pol=buf([shapely.linestrings(q) for q in arms],aw); f=shapely.buffer(shapely.buffer(shapely.multipolygons(pol,indices=np.array(idx)),3.2,quad_segs=4),-3.2,quad_segs=2)
        for w,q in zip(who,f): fil[w].append(q)
    main=U(area(by["main"]),*fil["main"]); res=U(area(by["res"]),*fil["res"]); ped=area(by["ped"]); svc=area(by["svc"]); road=U(main,res); res=D(res,main); svc=D(svc,road); kerbed=U(road,svc); ped=D(ped,kerbed)
    zone=area([c for c in g if c.pw>0],lambda c:c.pw); pave=D(D(zone,shapely.buffer(kerbed,.12,quad_segs=2)),ped); hard=U(zone,kerbed,ped); near=shapely.buffer(hard,2.2,quad_segs=2); shapely.prepare(near); done=[hard]; core=shapely.buffer(hard,-.3,quad_segs=1)
    for name,cl in(("foot",("footway",)),("cycle",("cycleway",)),("path",("path","bridleway")),("steps",("steps",))):
        keep=[]; cs=[c for k in cl for c in by[k]]
        for w in {c.w for c in cs}:
            q_=D(shapely.union_all(ln([c for c in cs if c.w==w])),core)
            for q in shapely.get_parts(shapely.line_merge(q_)):
                if q.geom_type=="LineString" and q.length>1.5: keep+=[shapely.buffer(r,w/2,quad_segs=2,cap_style="round") for r in _runs(q,near)]
        S[name]=D(U(*keep),U(*done)) if keep else E
        if keep: done.append(S[name])
    S.update(main=main,res=res,svc=svc,ped=ped,pave=pave)
    out=lambda g:shapely.intersection(D(g,H),clip) if H is not None and H.intersects(clip) else shapely.intersection(g,clip)
    for k in list(S):
        v=S[k]
        if cut is not None and k in("svc","ped","pave","foot","steps","cycle","path"): v=D(v,cut)
        S[k]=out(v)
    # outlines: kerb lines (where a pavement meets a carriageway) and outer edges, kept with the hard surface on their left
    zb=shapely.buffer(zone,.05,quad_segs=1); S["kerbline"]=[out(q) for q in _lines(kerbed)]; S["zone"]=zb; S["edge"]=[out(q) for q in _lines(hard)]; S["footedge"]=[out(q) for q in _lines(U(*done[1:]))] if len(done)>1 else []
    return S
def _lines(g): return [shapely.linestrings(a) for a in rings(g,18)]
def tiles(crop):
    x0,y0,x1,y1=bounds_xy() if crop is None else crop; t=TILE; B=sbox(max(x0,bounds_xy()[0]),max(y0,bounds_xy()[1]),min(x1,bounds_xy()[2]),min(y1,bounds_xy()[3]))
    return [shapely.intersection(sbox(i*t,j*t,(i+1)*t,(j+1)*t),B) for i in range(math.floor(x0/t),math.ceil(x1/t)) for j in range(math.floor(y0/t),math.ceil(y1/t)) if sbox(i*t,j*t,(i+1)*t,(j+1)*t).intersection(B).area>1]
def pmap(f,xs,n=4):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(n) as ex: return list(ex.map(f,xs))

# ====================================================================== 3. ribbons: embankments, bridges, track
def ribbon(G,P,Q,m,keep=None):
    """quads between two polylines; seen from the left-hand line P to the right-hand line Q it faces up"""
    a,b,c,d=P[:-1],Q[:-1],Q[1:],P[1:]
    if keep is not None: a,b,c,d=a[keep],b[keep],c[keep],d[keep]
    G.quads(a,b,c,d,m)
def loft(G,a,z,n,prof,mats,keep=None):
    """profile [(offset to the right, height)] walked over the top from left to right; keep = {segment: mask}"""
    P=[np.column_stack([a+n*np.reshape(o,(-1,1)),z+dz]) for o,dz in prof]
    for i,m in enumerate(mats):
        if m: ribbon(G,P[i],P[i+1],m,(keep or {}).get(i))
def clean(c):
    k=np.r_[True,np.hypot(*np.diff(c.xy,axis=0).T)>.02]; return c.xy[k],c.z[k]
def surf(c): return {"main":"road_main","res":"road_res","ped":"granite_paving"}.get(kind(c.l),"road_svc") if c.net==VEH else {"steps":"setts","cycleway":"cycle_red","path":"dirtpath","bridleway":"dirtpath"}.get(c.cls,"tarpath")
class Near:
    """distance queries against chunk centre lines"""
    def __init__(s,C): s.C=C; s.t=STRtree([c.line for c in C]) if C else None; s.w=np.array([c.w/2 for c in C]); s.id=np.array([id(c) for c in C])
    def hit(s,p,own=None,pad=0.):
        """True where a point lies on another chunk's surface (half width + pad)"""
        r=np.zeros(len(p),bool)
        if s.t is None or len(p)==0: return r
        a,b=s.t.query(shapely.points(p),predicate="dwithin",distance=9+pad); d=shapely.distance(shapely.points(p[a]),s.t.geometries[b]); k=d<s.w[b]+pad
        if own is not None: k&=s.id[b]!=id(own)
        r[a[k]]=True; return r
def raised(C,G):
    """embankments ('e') and bridge decks ('b'); returns the footprint of the embankments"""
    E=[c for c in C if c.st!="g"]; foot=[]
    if not E: return None
    x=np.concatenate([c.xy for c in E]); lo,hi=x.min(0)-40,x.max(0)+40
    obs=[p for b in table("building") for p in polys(geom_xy(b["geometry"])) if lo[0]<p.bounds[2] and p.bounds[0]<hi[0] and lo[1]<p.bounds[3] and p.bounds[1]<hi[1]]
    obs+=list(buf([c.line for c in C if c.st=="g" and c.net==VEH and c.len>6],[c.w/2+c.pw+.3 for c in C if c.st=="g" and c.net==VEH and c.len>6])); T=STRtree(obs)
    up={n:Near([c for c in E if (c.net==RAIL)==(n==RAIL) and c.net!=FOOT]) for n in(VEH,RAIL)}; low=Near([c for c in C if c.st=="g" and c.net!=FOOT and c.len>4])
    def free(p):
        i,d=T.query_nearest(shapely.points(p),return_distance=True,all_matches=False); r=np.full(len(p),99.); r[i[0]]=d; return r
    for j,c in enumerate(E):
        a,z=clean(c)
        if len(a)<2: continue
        n=normals(a,False); z=z+(j%7)*.0015; hw=c.w/2+(c.pw if c.net==VEH else .35 if c.net==RAIL else .15); md=(a[1:]+a[:-1])/2; nm=(n[1:]+n[:-1])/2; others=up[RAIL if c.net==RAIL else VEH]; top=surf(c) if c.net!=RAIL else "rail_ballast"
        inner=[others.hit(md+nm*s*(hw+.3),c,.35) for s in(-1,1)] if c.net!=FOOT else [np.zeros(len(md),bool)]*2
        if c.net==VEH and c.pw>0: prof=[(-hw,.12),(-c.w/2,.12),(-c.w/2,0),(c.w/2,0),(c.w/2,.12),(hw,.12)]; mt=["pavement","kerb",top,"kerb","pavement"]; e=.12
        else: prof=[(-hw,0),(hw,0)]; mt=[top]; e=0
        loft(G,a,z,n,prof,mt)
        if c.st=="e":
            side=[]
            for s in(-1,1):
                p=a+n*s*hw; drop=np.maximum(z+e-(ground_z(p[:,0],p[:,1])-.25),.05); run=np.clip(np.minimum(free(p)-.3,1.55*drop),.04,None)
                q=p+n*s*run[:,None]; low_=np.column_stack([q,ground_z(q[:,0],q[:,1])-.25]); hi_=np.column_stack([p,z+e]); steep=float(np.median(run/drop))<.75; big=float(drop.max())>.9
                m="retaining" if steep and big else "embank" if c.net!=FOOT and not steep else "concrete"
                ribbon(G,*((low_,hi_) if s<0 else (hi_,low_)),m); side.append(q)
                if steep and c.net!=RAIL and big:                        # wall along the top of a retaining wall
                    k=(drop[1:]>.9)&~inner[(s+1)//2]; o=s*hw; pr=[(o-.15,e-.02),(o-.15,e+1.05),(o+.15,e+1.05),(o+.15,e-.02)]; loft(G,a,z,n,pr,["retaining","kerb","retaining"],{0:k,1:k,2:k}) if c.net==VEH else rail_fence(G,a,z,n,o,k)
            f=Polygon(np.vstack([side[0],side[1][::-1]])); foot.append(f if f.is_valid else f.buffer(0))
        else:
            dp=.45 if c.net==FOOT else 1.2 if c.net==RAIL else 1.7 if c.len>70 else 1.0; m="bridge_steel" if c.net!=VEH else "concrete"; H_=.12 if c.net==FOOT else 1.0 if c.net==VEH else .95; t=.12 if c.net==FOOT else .3
            for s,inn in zip((-1,1),inner):
                k=~inn; o=s*hw; q=s*(hw+t); pr=[(q,-dp),(q,e+H_),(o,e+H_),(o,e-.02)]; pr=pr if s<0 else pr[::-1]; loft(G,a,z,n,pr,[m]*3,{0:k,1:k,2:k})
                if c.net==FOOT: rail_fence(G,a,z+H_,n,s*(hw+.05),k)
            loft(G,a,z,n,[(hw+t,-dp),(-hw-t,-dp)],["concrete_dark" if c.net==VEH else m])
            s_=_cum(a); at=lambda v:(np.array([np.interp(v,s_,a[:,0]),np.interp(v,s_,a[:,1])]),float(np.interp(v,s_,z)))
            def block(v,wd,th,m_):
                p,zz=at(v); i=min(max(np.searchsorted(s_,v)-1,0),len(a)-2); d=(a[i+1]-a[i]); d=d/np.hypot(*d); r=np.array([d[1],-d[0]]); zb=min(float(ground_z(*p)),BAY_Z)-2.5 if zz-dp-float(ground_z(*p))<30 else 0; zt=zz-dp+.05
                if zt-float(ground_z(*p))<.6 and th<1.2: return
                q=np.array([p+d*u*th/2+r*w_*wd for u,w_ in((-1,-1),(-1,1),(1,1),(1,-1))]); B=np.column_stack([q,np.full(4,zb)]); A=np.column_stack([q,np.full(4,zt)]); i=np.arange(4); k=(i+1)%4; G.quads(B[i],B[k],A[k],A[i],m_)
            ends=network.deg
            for v,nd in((.4,c.n[0]),(s_[-1]-.4,c.n[-1])):
                if any(q in(0,1) for _,_,q in chunks.adj[nd]) and s_[-1]>3: block(v,hw+t,1.3,"retaining" if c.net!=VEH else "concrete")
            if s_[-1]>30:
                k=int(s_[-1]//(24 if c.net==VEH else 20)); vs=np.linspace(0,s_[-1],k+2)[1:-1]; ps=np.array([at(v)[0] for v in vs]); bad=low.hit(ps,c,1.6)
                for v,b in zip(vs,bad):
                    if not b: block(v,hw*(.62 if c.net==VEH else .7 if c.net==RAIL else .3),1.1 if c.net!=FOOT else .5,"concrete" if c.net!=RAIL else "retaining")
    # round the joints between raised pieces
    seen=set(); th=np.linspace(0,2*np.pi,17)[:-1]; ring=np.column_stack([np.cos(th),np.sin(th)]); fan=np.array([(0,i,i+1) for i in range(1,15)])
    for c in E:
        if c.net==RAIL: continue
        for nd,p,zz in((c.n[0],c.xy[0],c.z[0]),(c.n[-1],c.xy[-1],c.z[-1])):
            if (nd,c.net) in seen or network.deg[nd]<2: continue
            seen.add((nd,c.net)); G.add(np.column_stack([p+ring*(c.w/2-.05),np.full(16,zz-.004)]),fan,surf(c))
    return shapely.union_all(np.array(foot,object)) if foot else None
def rail_fence(G,a,z,n,o,keep):
    """handrail with posts along one side of a path"""
    for h in(.55,1.05): loft(G,a,z,n,[(o-.03,h-.03),(o-.03,h+.03),(o+.03,h+.03),(o+.03,h-.03),(o-.03,h-.03)],["galv"]*4,{i:keep for i in range(4)})
    s=_cum(a); v=np.arange(.2,s[-1],2.2); i=np.clip(np.searchsorted(s,v)-1,0,len(a)-2); v,i=v[keep[i]],i[keep[i]]
    if len(v)==0: return
    P=np.column_stack([np.interp(v,s,a[:,0]),np.interp(v,s,a[:,1])]); N=np.column_stack([np.interp(v,s,n[:,0]),np.interp(v,s,n[:,1])]); Z=np.interp(v,s,z); posts(G,P+N*o,Z,1.05,.03,"galv")
def posts(G,p,z,h,r,m):
    q=[p+np.array(d)*r for d in((-1,-1),(1,-1),(1,1),(-1,1))]; lo=[np.column_stack([v,z]) for v in q]; hi=[np.column_stack([v,z+h]) for v in q]
    for i in range(4): j=(i+1)%4; G.quads(lo[i],lo[j],hi[j],hi[i],m)
    G.quads(*hi,m)
def track(C,G):
    """ballast and rails for every line; returns sleeper positions and headings"""
    S=[]
    for j,c in enumerate(C):
        if c.net!=RAIL: continue
        a,z=clean(c)
        if len(a)<2: continue
        n=normals(a,False); z=z+(j%7)*.0015
        if c.st=="g": loft(G,a,z,n,[(-2.75,-.5),(-1.8,0),(1.8,0),(2.75,-.5)],["rail_ballast"]*3)
        for g in(-.7525,.7525): loft(G,a,z,n,[(g-.036,.05),(g-.036,.2),(g+.036,.2),(g+.036,.05)],["rail_steel","rail_top","rail_steel"])
        s=_cum(a); v=np.arange(.33,s[-1],.65); i=np.clip(np.searchsorted(s,v)-1,0,len(a)-2); d=(a[i+1]-a[i]); S.append(np.column_stack([np.interp(v,s,a[:,0]),np.interp(v,s,a[:,1]),np.interp(v,s,z),np.arctan2(d[:,1],d[:,0])]))
    return np.concatenate(S) if S else np.zeros((0,4))
def platforms(C,G,box):
    R=[c for c in C if c.net==RAIL]; H=holes()
    if not R: return
    pt=np.concatenate([c.xy for c in R]); pz=np.concatenate([c.z for c in R]); T=cKDTree(pt)
    for r in table("infrastructure"):
        if r["class"]!="platform": continue
        g=geom_xy(r["geometry"]); g=g.buffer(1.6,cap_style="flat") if "Line" in g.geom_type else g
        for p in polys(g):
            c=p.representative_point()
            if not box.contains(c) or (H is not None and H.contains(c)) or any(a.contains(c) for a,_,_ in levels()): continue
            d,i=T.query((c.x,c.y))
            if d>40: continue
            z=float(pz[i])+1.1; V,F=tri(polys(p.buffer(-.55))); G.add(np.column_stack([V,np.full(len(V),z)]),F,"pavement_tar"); V,F=tri(polys(p.difference(p.buffer(-.55)))); G.add(np.column_stack([V,np.full(len(V),z)]),F,"kerb")
            q=polys(p.buffer(-.62).difference(p.buffer(-.74))); V,F=tri(q); G.add(np.column_stack([V,np.full(len(V),z+.012)]),F,"mark_white")
            for a in rings(p,10): lo=ground_z(a[:,0],a[:,1])-.6; ribbon(G,np.column_stack([a,np.full(len(a),z)]),np.column_stack([a,np.minimum(lo,z-1.2)]),"retaining")

# ====================================================================== 4. ground-level streets
def tile(C,box,cut,star,H):
    """everything on the ground in one tile"""
    G=Geo("t"); x0,y0,x1,y1=box.bounds; near=[c for c in C if c.bb[0]<x1+60 and c.bb[2]>x0-60 and c.bb[1]<y1+60 and c.bb[3]>y0-60]
    if cut is not None: cut=shapely.intersection(cut,sbox(x0-2,y0-2,x1+2,y1+2)); cut=None if cut.is_empty else cut
    if not any(c.st=="g" and c.net!=RAIL for c in near): return G
    S=surfaces(near,box,cut,star)
    for k,m,o in(("main","road_main",.30),("res","road_res",.30),("svc","road_svc",.30),("ped","granite_paving",.31),("pave","pavement",.42),("foot","tarpath",.24),("cycle","cycle_red",.24),("path","dirtpath",.22),("steps","setts",.26)): lay(G,S[k],ground(o),m)
    pv=S["pave"]; shapely.prepare(pv); shapely.prepare(S["zone"])
    def lines(L):
        for g in L:
            for q in shapely.get_parts(shapely.line_merge(g) if g.geom_type=="MultiLineString" else g):
                if q.geom_type=="LineString" and q.length>.05: yield shapely.get_coordinates(q)
    for a in lines(S["kerbline"]):
        n=normals(a,False); m=(a[1:]+a[:-1])/2+(n[1:]+n[:-1])/2*.22; k=shapely.contains_xy(pv,m[:,0],m[:,1])
        if k.any(): z=ground_z(a[:,0],a[:,1]); A=np.column_stack([a,z+.29]); T=np.column_stack([a,z+.425]); q=a+n*.125; O=np.column_stack([q,ground_z(q[:,0],q[:,1])+.425]); ribbon(G,A,T,"kerb",k); ribbon(G,T,O,"kerb",k)
    for a in lines(S["edge"]):
        n=normals(a,False); m=(a[1:]+a[:-1])/2-(n[1:]+n[:-1])/2*.15; k=shapely.contains_xy(pv,m[:,0],m[:,1]); z=ground_z(a[:,0],a[:,1])
        for h,w in((.42,k),(.305,~k)): ribbon(G,np.column_stack([a,z+h]),np.column_stack([a+n*.03,z-.1]),"kerb" if h>.4 else "road_svc",w)
    for a in lines(S["footedge"]): z=ground_z(a[:,0],a[:,1]); ribbon(G,np.column_stack([a,z+.24]),np.column_stack([a+normals(a,False)*.12,z-.05]),"tarpath")
    return G

# ====================================================================== 5. markings
class Path2:
    """a chunk's centre line with arc length, for offsets and dashes"""
    def __init__(s,a,z=None): s.a=a; s.s=_cum(a); s.n=normals(a,False); s.z=z; s.L=s.s[-1]
    def at(s,v,o=0.):
        P=np.column_stack([np.interp(v,s.s,s.a[:,0]),np.interp(v,s.s,s.a[:,1])]); N=np.column_stack([np.interp(v,s.s,s.n[:,0]),np.interp(v,s.s,s.n[:,1])]); return P+N*np.reshape(o,(-1,1))
    def h(s,p,v): return ground_z(p[:,0],p[:,1])+.36 if s.z is None else np.interp(v,s.s,s.z)+.02
    def dash(s,G,o,w,v0,v1,m):
        """painted rectangles from arc length v0 to v1 at offset o"""
        if len(v0)==0: return
        c=[(s.at(v,o+d*w/2),v) for v,d in((v0,-1),(v0,1),(v1,1),(v1,-1))]; G.quads(*[np.column_stack([p,s.h(p,v)]) for p,v in c],m)
def _spans(L,step,mark,gaps):
    v=np.arange(step*.3,L-mark*.5,step); e=np.minimum(v+mark,L); k=np.ones(len(v),bool)
    for a,r in gaps: k&=(e<a-r)|(v>a+r)
    return v[k],e[k]
def _solid(L,gaps,st=8.):
    cut=[0.]; out=[]
    for a,r in sorted(gaps): out.append((cut[-1],a-r)); cut.append(max(cut[-1],a+r))
    out.append((cut[-1],L)); V=[]
    for a,b in out:
        if b-a>1: t=np.linspace(a,b,max(2,int((b-a)/st)+2)); V+=list(zip(t[:-1],t[1:]))
    V=np.array(V).reshape(-1,2); return V[:,0],V[:,1]
def markings(C,star,G):
    deg=network.deg; inner=lambda p:np.hypot(p[0],p[1]-300)
    for c in C:
        if c.net!=VEH: continue
        k=kind(c.l)
        if k not in("main","res"): continue
        a,z=clean(c)
        if len(a)<2 or c.len<4: continue
        P=Path2(a,None if c.st=="g" else z); s=_cum(c.xy); gaps=[];gm=[]
        for i,nd in enumerate(c.n):
            if nd in star:
                A=star[nd]; r=max(d.w/2 for d,_ in A)+3.5; gaps.append((s[i],r))
                if sum(kind(d.l)=="main" for d,_ in A)>=3 or k=="res": gm.append((s[i],r+1.5))
        fast=c.l.speed>=50; ow=c.l.oneway
        if k=="main" and c.w>5.4:
            if not ow: P.dash(G,0.,.1,*_spans(P.L,6,2 if c.l.speed<40 else 3,gm),"mark_white")
            elif c.w>=7: P.dash(G,0.,.1,*_spans(P.L,9,2,gm),"mark_white")
        if fast or (k=="main" and c.pw==0 and c.w>6):
            for o in(-1,1): P.dash(G,o*(c.w/2-.35),.15,*_solid(P.L,gaps),"mark_white")
        elif inner(a[len(a)//2])<(1500 if k=="main" else 900) and c.st=="g":
            for o in(-1,1):
                for q in(.22,.42): P.dash(G,o*(c.w/2-q),.07,*_solid(P.L,gaps),"mark_yellow")
    rank={"main":2,"res":1}
    for nd,A in star.items():                       # give-way lines on the minor arms
        u=[]
        for d,xy in A:
            s=_cum(xy); e=min(8,s[-1]); q=np.array([np.interp(e,s,xy[:,0]),np.interp(e,s,xy[:,1])])-xy[0]; u.append(q/(np.hypot(*q)+1e-9))
        best=min(((u[i]@u[j]-1.2*(rank[kind(A[i][0].l)]+rank[kind(A[j][0].l)])-.4*(A[i][0].l.name==A[j][0].l.name),i,j) for i in range(len(A)) for j in range(i)),default=None)
        if best is None: continue
        _,i,j=best; R=max(A[i][0].w,A[j][0].w)/2
        for m,(d,xy) in enumerate(A):
            if m in(i,j) or _cum(xy)[-1]<R+6: continue
            P=Path2(xy[np.r_[True,np.hypot(*np.diff(xy,axis=0).T)>.02]]); sn=max(abs(u[i][0]*u[m][1]-u[i][1]*u[m][0]),.5); v=(R+.25)/sn; o1=d.w/2-.25; os=np.arange(-o1 if d.l.oneway else .1,o1-.4,.9)
            if d.l.oneway and np.array_equal(xy[0],d.xy[0]): continue                     # leaving the junction only
            for r in(0,.45): P_=np.full(len(os),v+r); qs=[(P.at(P_+f,os+g),P_) for f,g in((0,0),(0,.6),(.2,.6),(.2,0))]; G.quads(*[np.column_stack([p,P.h(p,w)]) for p,w in qs],"mark_white")
            if not d.l.oneway: v0=np.arange(v+1.2,min(v+14,P.L-3),6.); P.dash(G,0.,.1,v0,np.minimum(v0+4,P.L),"mark_white")
def crossings(C,star,G,box):
    """zebras with beacons, signal crossings with studs, stop lines and signal heads; returns the poles (x,y,z,heading)"""
    R=[c for c in C if c.net==VEH and c.st=="g" and kind(c.l) in("main","res")]; H=holes(); sig=[];bel=[]
    if not R: return sig,bel
    T=STRtree([c.line for c in R]); nodes=np.array([network.xy[n] for n in star]) if star else np.zeros((0,2)); NT=cKDTree(nodes) if len(nodes) else None
    for r in table("infrastructure"):
        if r["class"] not in("crossing","traffic_signals"): continue
        g=geom_xy(r["geometry"]); p=np.array([g.x,g.y])
        if not box.contains(g) or (H is not None and H.contains(g)): continue
        i,d=T.query_nearest(g,return_distance=True,all_matches=False)
        if len(i)==0 or d[0]>4: continue
        c=R[i[0]]; a,_=clean(c)
        if len(a)<2: continue
        P=Path2(a); v=float(c.line.line_locate_point(g)); tg=dict(r["source_tags"] or []); hw=c.w/2; i=min(max(np.searchsorted(P.s,v)-1,0),len(a)-2); dv=a[i+1]-a[i]; yaw=math.atan2(dv[1],dv[0]); D=NT.query(p)[0] if NT else 99
        if r["class"]=="crossing":
            mk=" ".join((tg.get("crossing",""),tg.get("crossing:markings",""),tg.get("crossing_ref","")))
            if D<hw+1 or v<2 or v>P.L-2: continue
            if "zebra" in mk or tg.get("crossing")=="marked":
                o=np.arange(-hw+.25,hw-.5,1.1); q=[(P.at(np.full(len(o),v+f),o+e),np.full(len(o),v)) for f,e in((-1.3,0),(-1.3,.55),(1.3,.55),(1.3,0))]; G.quads(*[np.column_stack([x,P.h(x,w)]) for x,w in q],"mark_white")
                for s in(-1,1): e=P.at(np.array([v+s*1.7]),s*(hw+.5))[0]; bel.append((*e,float(ground_z(*e))+.42,yaw))
            elif "signals" in mk or "pelican" in mk or "puffin" in mk or "toucan" in mk:
                for f in(-1.4,1.4): o=np.arange(-hw+.3,hw-.2,.5); q=[(P.at(np.full(len(o),v+f+x),o+y),np.full(len(o),v)) for x,y in((-.06,-.06),(-.06,.06),(.06,.06),(.06,-.06))]; G.quads(*[np.column_stack([x,P.h(x,w)]) for x,w in q],"mark_white")
                for s in(-1,1):
                    e=P.at(np.array([v-s*2.0]),-s*(hw+.45))[0]; sig.append((*e,float(ground_z(*e))+.42,yaw if s>0 else yaw+pi))
                    if s>0 or not c.l.oneway: o=np.array([-hw+.2 if s>0 or c.l.oneway else .05]); w=(hw*2-.4) if c.l.oneway else hw-.25; q=[(P.at(np.array([v-s*2.9+x]),o+y),np.array([v])) for x,y in((-.12,0),(-.12,w),(.12,w),(.12,0))]; G.quads(*[np.column_stack([x,P.h(x,w_)]) for x,w_ in q],"mark_white")
        elif 3<D<32:
            t=nodes[NT.query(p)[1]]-p; s=1 if t@dv>0 else -1; w=hw*2-.4 if c.l.oneway else hw-.25; o=np.array([-hw+.2 if s>0 or c.l.oneway else .05]); q=[(P.at(np.array([v+x]),o+y),np.array([v])) for x,y in((-.15,0),(-.15,w),(.15,w),(.15,0))]; G.quads(*[np.column_stack([x,P.h(x,w_)]) for x,w_ in q],"mark_white")
            e=P.at(np.array([v+s*1.0]),-s*(hw+.45))[0]; sig.append((*e,float(ground_z(*e))+.42,yaw if s>0 else yaw+pi))
    return sig,bel

# ====================================================================== 6. vehicles and street furniture (linked instances)
def vehicle(kind_):
    """road vehicle facing +X, built from cross-sections: painted body, set-in glazing, wheels, lamps, UK plates"""
    import trees as TR
    mb=MB("proto_"+kind_); paint=TR.rampmat("car_paint",[(58,60,64),(24,25,27),(196,197,196),(140,144,148),(44,58,88),(104,108,112),(116,34,34),(30,32,36),(206,206,203),(70,84,100),(78,80,82),(52,66,58)],.28,7.7); gl=mat("car_glass",(22,26,30),.08,.0,kind="plain"); dk=mat("car_dark",(26,26,28),.75,0,kind="plain"); al=mat("car_alloy",(150,152,155),.35,.7,kind="plain")
    wh=mat("van_white",(204,205,203),.35,0,kind="plain"); hl=mat("car_lamp",(214,218,220),.1,0,kind="plain"); rl=mat("car_rear",(120,20,20),.25,0,kind="plain"); py=mat("plate_yellow",(196,164,60),.5,0,kind="plain"); pw=mat("plate_white",(206,206,200),.5,0,kind="plain")
    # stations: x, half width, underside, shoulder, roof height, roof half width; G = greenhouse from station i to i+1 glazed on top
    if kind_=="car_hatch": W=[(2.03,.62,.30,.58,0,0),(1.95,.80,.20,.70,0,0),(1.45,.88,.18,.86,0,0),(.98,.89,.18,.96,0,0),(.20,.89,.18,.98,1.42,.60),(-.55,.89,.18,.99,1.47,.61),(-1.40,.88,.18,1.0,1.42,.58),(-1.88,.86,.20,1.02,0,0),(-2.02,.80,.26,.92,0,0)]; ax=(1.28,-1.28); r=.315
    elif kind_=="car_saloon": W=[(2.32,.62,.30,.58,0,0),(2.22,.82,.20,.70,0,0),(1.60,.90,.18,.84,0,0),(1.02,.91,.18,.93,0,0),(.25,.91,.18,.95,1.40,.58),(-.60,.91,.18,.96,1.44,.59),(-1.20,.90,.18,.97,1.38,.56),(-1.85,.89,.18,.98,0,0),(-2.26,.84,.22,.94,0,0),(-2.34,.74,.30,.84,0,0)]; ax=(1.42,-1.36); r=.325
    elif kind_=="car_suv": W=[(2.20,.70,.38,.74,0,0),(2.12,.86,.28,.88,0,0),(1.60,.93,.26,1.02,0,0),(1.10,.94,.26,1.10,0,0),(.40,.94,.26,1.12,1.62,.66),(-.55,.94,.26,1.13,1.67,.67),(-1.75,.93,.26,1.14,1.62,.65),(-2.08,.91,.28,1.15,0,0),(-2.20,.84,.36,1.02,0,0)]; ax=(1.36,-1.34); r=.36
    elif kind_=="van": W=[(2.65,.72,.38,.80,0,0),(2.55,.92,.26,.98,0,0),(2.15,.98,.24,1.18,0,0),(1.55,.99,.24,1.25,1.98,.82),(.75,.99,.24,1.28,2.18,.88),(-2.60,.99,.24,1.28,2.18,.88),(-2.68,.97,.26,1.26,2.12,.86)]; ax=(1.72,-1.62); r=.34; paint=TR.rampmat("van_paint",[(204,205,203),(200,201,200),(70,74,80),(206,206,203),(150,154,158),(40,50,74)],.35,3.3)
    if kind_!="bus":
        S=[]
        for x,h,b,s,z,rw in W: t=z or s; q=rw or h*.86; S.append([(x,h*.93,b),(x,h,b+.17),(x,h,(b+s)/2+.05),(x,h*.975,s),(x,q,t-(.03 if z else -.01)),(x,q*.8,t+(.02 if z else .03))])
        for i in range(len(S)-1):
            A,B=S[i],S[i+1]; za,zb=W[i][4],W[i+1][4]; cab=bool(za or zb); side=gl if cab and not(kind_=="van" and W[i][0]<.8) else paint; roof=gl if (bool(za)!=bool(zb)) else paint
            for sd in(1,-1):
                v=lambda p:(p[0],p[1]*sd,p[2])
                for j in range(5): m=(dk if j==0 else side if j==3 else roof if j==4 and roof==gl else paint); q=[v(A[j]),v(A[j+1]),v(B[j+1]),v(B[j])]; mb.add(q if sd>0 else q[::-1],[(0,1,2,3)],m)
            q=[(A[5][0],A[5][1],A[5][2]),(A[5][0],-A[5][1],A[5][2]),(B[5][0],-B[5][1],B[5][2]),(B[5][0],B[5][1],B[5][2])]; mb.add(q,[(0,1,2,3)],roof)
            q=[(A[0][0],A[0][1],A[0][2]),(A[0][0],-A[0][1],A[0][2]),(B[0][0],-B[0][1],B[0][2]),(B[0][0],B[0][1],B[0][2])]; mb.add(q[::-1],[(0,1,2,3)],dk)
        for P,fl in((S[0],0),(S[-1],1)): R=[(x,y,z) for x,y,z in P]+[(x,-y,z) for x,y,z in P[::-1]]; mb.add(R if fl==0 else R[::-1],[tuple(range(12))],paint if kind_!="van" or fl==0 else paint)
        for i in range(len(S)-1):                                # pillars and roof rails
            if W[i][4] or W[i+1][4]:
                for sd in(1,-1): mb.beam((S[i][4][0],S[i][4][1]*sd,S[i][4][2]),(S[i+1][4][0],S[i+1][4][1]*sd,S[i+1][4][2]),.03,paint,5)
            if W[i][4] and 0<i<len(S)-1:
                for sd in(1,-1): mb.beam((S[i][3][0]-.02,S[i][3][1]*sd,S[i][3][2]),(S[i][4][0]-.02,S[i][4][1]*sd,S[i][4][2]),.03,dk if i>4 else paint,4)
        L0,L1=W[1],W[-2]; mb.box(W[0][0]-.02,0,(W[0][2]+W[0][3])/2-.02,.05,W[0][1]*1.35,.16,dk); mb.box(W[0][0]+.0,0,W[0][2]+.04,.05,.52,.11,pw); mb.box(W[-1][0]-.0,0,(W[-1][2]+W[-1][3])/2+.05,.05,.52,.11,py)
        for sd in(1,-1): mb.box(L0[0]-.02,sd*L0[1]*.80,L0[3]-.12,.22,L0[1]*.36,.13,hl); mb.box(L1[0]-.06,sd*L1[1]*.86,L1[3]-.28,.16,L1[1]*.3,.22,rl); mb.box(W[3][0]-.25,sd*(W[3][1]+.09),W[3][3]+.02,.14,.18,.13,paint)
        hwm=max(w[1] for w in W)
    else:                                                       # 10.5 m double-decker in the local green
        gr=mat("bus_green",(58,104,74),.35,0,kind="plain"); cr=mat("bus_cream",(200,192,164),.4,0,kind="plain"); mb.box(0,0,.32,10.5,2.5,.72,gr); mb.box(0,0,1.04,10.4,2.44,1.0,gl); mb.box(0,0,2.04,10.5,2.5,.55,cr); mb.box(-.05,0,2.59,10.3,2.44,.95,gl); mb.box(-.05,0,3.54,10.3,2.46,.66,gr); mb.box(-.1,0,4.2,9.8,2.2,.08,cr); r=.48; ax=(2.75,-3.0); hwm=1.25
        for x in np.arange(-5.1,5.2,1.7):
            for sd in(1,-1): mb.box(x,sd*1.235,1.04,.09,.06,1.0,gr); mb.box(x,sd*1.235,2.59,.09,.06,.95,gr)
        mb.box(5.24,0,2.12,.06,1.7,.38,dk); mb.box(4.2,1.25,.38,1.1,.05,1.75,gl); [mb.box(5.22,sd*.95,.62,.1,.36,.2,hl) for sd in(1,-1)]; [mb.box(-5.22,sd*1.05,.9,.1,.2,.4,rl) for sd in(1,-1)]; mb.box(-5.24,0,.55,.05,.55,.12,py); mb.box(5.26,0,.5,.05,.55,.12,pw)
    for x in ax:
        for sd in(1,-1):
            y=sd*hwm; n=16; c=[(math.cos(2*pi*i/n),math.sin(2*pi*i/n)) for i in range(n)]
            def disc(rad,yy,m): V=[(x+rad*u,yy,r+rad*w) for u,w in c]; mb.add(V if sd<0 else V[::-1],[tuple(range(n))],m)
            disc(r*1.17,y+sd*.004,dk); disc(r,y+sd*.022,"black_metal"); disc(r*.66,y+sd*.03,al); disc(r*.2,y+sd*.036,dk)
            A=[(x+r*u,y+sd*.022,r+r*w) for u,w in c]; B=[(x+r*u,y-sd*.22,r+r*w) for u,w in c]
            for i in range(n): k=(i+1)%n; q=[A[i],A[k],B[k],B[i]]; mb.add(q if sd<0 else q[::-1],[(0,1,2,3)],"black_metal")
    return TR.hidden(mb)
def signal():                                                     # traffic light on a 3.4 m pole; traffic travelling +X looks at it
    import trees as TR
    mb=MB("proto_signal"); g="black_metal"; mb.frustum(0,0,-.3,3.3,.057,.057,g,8); mb.box(-.02,0,2.35,.2,.32,.95,g); mb.box(.0,0,2.28,.03,.46,1.1,g)
    for z,c in((3.1,(170,36,30)),(2.82,(70,52,22)),(2.54,(22,60,40))): mb.box(-.13,0,z-.09,.03,.19,.19,mat(f"signal_{c[0]}",c,.3,0,kind="plain")); mb.box(-.19,0,z+.1,.14,.22,.02,g)
    mb.box(0,.12,1.0,.14,.1,.24,mat("plate_yellow",(196,164,60),.5,0,kind="plain")); return TR.hidden(mb)
def beacon():
    import trees as TR
    mb=MB("proto_beacon"); 
    for i in range(6): mb.frustum(0,0,-.2+i*.42,.22+i*.42,.045,.045,"black_metal" if i%2 else mat("beacon_white",(206,206,203),.5,0,kind="plain"),8,caps=False)
    am=mat("beacon_amber",(206,130,40),.35,0,kind="plain"); T=[(.17*math.cos(a),2.5+.17*math.sin(a)) for a in np.linspace(-1.5,1.5,7)]
    for (r0,z0),(r1,z1) in zip(T,T[1:]): mb.frustum(0,0,z0,z1,r0,r1,am,12,caps=False); return TR.hidden(mb)
def sleeper():
    import trees as TR
    mb=MB("proto_sleeper"); mb.box(0,0,-.06,.26,2.55,.125,rmat("sleeper")); return TR.hidden(mb)
def put(name,proto,P,col,rot=None):
    """P: rows of x,y,z,heading"""
    import trees as TR
    if len(P)==0: return
    P=np.asarray(P,float); k=np.zeros((len(P),3)); k[:,2]=P[:,3]; TR.instancer(name,proto,P[:,:3],np.ones((len(P),3)),k,col)
def traffic(C,star,box):
    """parked cars along the terraces and in car-park bays, moving traffic keeping left; -> {vehicle: rows}"""
    r=np.random.default_rng(11); H=holes(); out=defaultdict(list)
    bl=[geom_xy(b["geometry"]).centroid for b in table("building")]; BT=cKDTree(np.array([(p.x,p.y) for p in bl])); cars=("car_hatch","car_saloon","car_suv","van"); allc=Near([c for c in C if c.net==VEH and kind(c.l) in("main","res","svc")])
    def add(P,pr):
        k=r.choice(len(pr),len(P),p=pr)
        for i,n in enumerate(cars): out[n].append(P[k==i])
    for c in C:
        if c.net!=VEH or c.len<12 or "Barrage" in c.l.name: continue                 # the barrage road is closed to public traffic
        k=kind(c.l); a,z=clean(c); g=c.st=="g"
        if len(a)<2: continue
        P=Path2(a,None if g else z); s=_cum(c.xy); gaps=[(s[i],max(d.w/2 for d,_ in star[n])+6.5) for i,n in enumerate(c.n) if n in star]+[(0,3),(P.L,3)]
        if k=="res" and g and c.w>=4.8:
            for sd in((-1,1) if c.w>=5.8 else (r.choice((-1,1)),)):
                v=np.arange(3.,P.L-2,5.7); v=v+r.uniform(-.35,.35,len(v)); q=P.at(v,sd*(c.w/2-.98)); den=np.array([len(x) for x in BT.query_ball_point(q,26)]); ok=r.random(len(v))<np.where(den>=7,.72,np.where(den>=4,.3,.08))
                for x,rr in gaps: ok&=abs(v-x)>rr
                ok&=~allc.hit(q,c,1.2); v,q=v[ok],q[ok]
                if len(v)==0: continue
                d=P.at(v+.5)-P.at(v-.5); yaw=np.arctan2(d[:,1],d[:,0])+np.where(r.random(len(v))<(.85 if sd<0 else .15),0,pi)+r.normal(0,.02,len(v)); add(np.column_stack([q,ground_z(q[:,0],q[:,1])+.31,yaw]),[.44,.2,.27,.09])
        elif k=="main" or (k=="res" and c.w<4.8):
            gp=26 if c.cls=="trunk" else 42 if c.cls=="primary" else 70; lanes=[(-c.w/4,0),(c.w/4,0 if c.l.oneway else pi)] if c.w>6.4 or not c.l.oneway else [(0,0)]
            for o,h in lanes:
                v=np.cumsum(r.exponential(gp,int(P.L/gp*2)+3)+8); v=v[v<P.L-3]
                if len(v)==0: continue
                q=P.at(v,o); d=P.at(v+.5)-P.at(v-.5); yaw=np.arctan2(d[:,1],d[:,0])+h; X=np.column_stack([q,(P.h(q,v)-(.05 if g else .015)),yaw]); bus=(r.random(len(v))<.05)&(c.l.speed<=40)&(c.w>6.4); out["bus"].append(X[bus]); add(X[~bus],[.42,.22,.24,.12])
    for q in table("infrastructure"):
        if q["class"]!="parking_space" or (q["level"] or 0)!=0: continue
        g=geom_xy(q["geometry"])
        if "Polygon" not in g.geom_type or not 7<g.area<30 or not box.contains(g.centroid): continue
        if r.random()<.62: _,_,lx,ly,an=obb(g); an=an if lx>=ly else an+pi/2; p=g.centroid; add(np.array([[p.x,p.y,float(ground_z(p.x,p.y))+.32,an+(pi if r.random()<.4 else 0)]]),[.44,.2,.27,.09])
    res={}
    for n,v in out.items():
        P=np.concatenate(v) if v else np.zeros((0,4))
        if len(P): k=shapely.contains_xy(box,P[:,0],P[:,1]); k&=~shapely.contains_xy(H,P[:,0],P[:,1]) if H is not None else True; P=P[k]
        res[n]=P
    return res

def build(col,crop=None):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); t0=time.time(); say=lambda s:print(f"  roads {time.time()-t0:6.1f}s {s}",flush=True)
    box=_box() if crop is None else sbox(*crop).intersection(_box()); H=holes(); C=chunks(); star=star_arms(C)
    for c in C: c.bb=(*c.xy.min(0),*c.xy.max(0))
    if crop is not None: b=box.buffer(60).bounds; C=[c for c in C if c.bb[0]<b[2] and c.bb[2]>b[0] and c.bb[1]<b[3] and c.bb[3]>b[1]]; ids={id(c) for c in C}; star={n:A for n,A in star.items() if box.buffer(30).contains(shapely.points(network.xy[n]))}
    say(f"{len(C)} chunks"); _rough(); keep=box if H is None else box.difference(H); shapely.prepare(keep)
    def done(G,cull=True):
        if cull:
            for i in range(len(G.F)): V=G.V[i]; F=G.F[i]; o=F.min() if len(F) else 0; base=sum(len(v) for v in G.V[:i]); c=V[F-base].mean(1); k=shapely.contains_xy(keep,c[:,0],c[:,1]); G.F[i]=F[k]; G.M[i]=G.M[i][k]
        n=G.tris(); G.finish(col); return n
    N=0; G=Geo("roads_raised"); cut=raised(C,G); N+=done(G); say(f"raised {N}"); G=Geo("roads_track"); S=track(C,G); platforms(C,G,box); N+=done(G); say("track")
    if len(S): S=S[shapely.contains_xy(keep,S[:,0],S[:,1])]; put("roads_sleepers",sleeper(),S,col)
    if cut is not None: shapely.prepare(cut)
    Ts=tiles(crop); R=pmap(lambda b:tile(C,b,cut,star,H),Ts); say("surfaces"); groups=defaultdict(list)
    for b,g in zip(Ts,R): c=b.centroid; groups[(int(c.x//1600),int(c.y//1600))].append(g)
    for k,L in groups.items():
        M_=Geo(f"roads_{k[0]}_{k[1]}")
        for g in L:
            for V,F,m in zip(g.V,g.F,g.M):
                if len(F): b=F.min(); M_.add(V,F-b_off(g,V),g.mats[int(m[0])])
        N+=done(M_,False)
    say("streets"); G=Geo("roads_markings"); markings(C,star,G); sig,bel=crossings(C,star,G,box); N+=done(G); say("markings")
    put("roads_signals",signal(),sig,col); put("roads_beacons",beacon(),bel,col); n=0
    for k,P in traffic(C,star,box).items():
        if len(P): put("roads_"+k,vehicle(k),P,col); n+=len(P)
    say(f"done: {N} triangles, {n} vehicles, {len(sig)} signals"); return N
def b_off(g,V):
    o=0
    for v in g.V:
        if v is V: return o
        o+=len(v)
