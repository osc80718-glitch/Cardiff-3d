"""Cardiff's streets, railways, bridges and traffic, from data/segment.parquet (Overture/OSM centrelines).
1. network(): centrelines -> nodes; every grade-separated crossing lifts the upper line; ramps ease the lift back to the ground
2. surfaces : carriageways, kerbs, pavements, paved streets and paths, unioned by class per tile and draped on ground_z
3. raised   : embankments with grass slopes or stone retaining walls, bridge decks with depth, parapets and piers
4. rail     : ballast, sleepers, rails, platforms;  5. UK road markings;  6. traffic and parked cars as linked instances
Areas listed as "ground_holes_xy" in landmarks/*.json are left empty: that landmark brings its own roads."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from collections import defaultdict
from shapely import STRtree
from shapely.ops import linemerge, unary_union
from scipy.spatial import cKDTree
import scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra, connected_components
import scipy.sparse.linalg as spla

VEH,FOOT,RAIL=0,1,2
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
    vf=np.where(big,base+np.minimum(hs,cap*.85),base); Zs=np.full(N,-1e9); Zs[big]=vf[big]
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
    network.deg=deg; network.xy=xy; network.net=net; network.X=X; network.zn=z; network.base=base; network.iters=it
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
        V=np.concatenate(s.V); F=np.concatenate(s.F); M=np.concatenate(s.M); me=bpy.data.meshes.new(s.name)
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
    if n in OWN: c,r,m,k=OWN[n]; return mat(n,c,r,m,kind=k)
    return mat(n)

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
        st=np.where(l.et,3,np.where(l.eb,2,np.where((l.h[1:]>.06)|(l.h[:-1]>.06),1,0))); st=np.where(l.eh,0,st); k=np.flatnonzero(np.r_[True,np.diff(st)!=0]); l.st=st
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
