"""True heights and roof shapes of ordinary buildings, read from the Welsh Government laser survey (survey.py).
stats():  height of every footprint.   gables(): eaves, rise, ridge direction and hips of a house.   spans(): the same for bigger pitched roofs.
levels(): splits a stepped building into the parts that stand at different heights. All heights are metres above sea level unless noted."""
import os, sys
import numpy as np, shapely
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from survey import _s, have, dtm, above

def surf(x, y): return dtm(x,y)+above(x,y)
def tent(b): return 1-np.abs(2*b-1)

def stats(poly):
    """10, 50 and 90 % height of the survey inside each footprint, and how many square metres were read"""
    import rasterio.features as rf; from affine import Affine
    b = shapely.total_bounds(poly); A, B, ax, ay = _s(); i0, j0 = max(0,int(b[0])-ax-2), max(0,int(b[1])-ay-2); i1, j1 = min(A.shape[1],int(b[2])-ax+3), min(A.shape[0],int(b[3])-ay+3); n = len(poly); out = np.full((3,n),np.nan)
    if i1<=i0 or j1<=j0: return (*out,np.zeros(n))
    Z = np.array(A[j0:j1,i0:i1])+np.array(B[j0:j1,i0:i1]); L = rf.rasterize(zip(poly,range(1,n+1)),out_shape=Z.shape,transform=Affine(1,0,ax+i0,0,1,ay+j0),dtype="int32")
    inner = L>0
    for s,a in((1,0),(-1,0),(1,1),(-1,1)): inner &= np.roll(L,s,a)==L
    k = np.flatnonzero((L>0)&np.isfinite(Z)); l = L.ravel()[k]-1; z = Z.ravel()[k]; q = inner.ravel()[k]; many = np.bincount(l,q,n)>=5; w = q|~many[l]; l, z = l[w], z[w]
    o = np.lexsort((z,l)); l, z = l[o], z[o]; c = np.bincount(l,minlength=n); st = np.r_[0,np.cumsum(c)[:-1]]; g = c>0
    for r,p in enumerate((.1,.5,.9)): out[r,g] = z[st[g]+np.minimum((c[g]*p).astype(int),c[g]-1)]
    return (*out,c)

AS = np.array([.1,.2,.3,.4,.5,.6,.7,.8,.9]); BS = np.array([.08,.16,.24,.33,.42,.5,.58,.67,.76,.84,.92])
def gables(FL, FR, BL, BR, half_u, half_v):
    """houses: quads front-left, front-right, back-left, back-right. ridge along the front unless a gable faces the street"""
    a, b = AS[None,:,None,None], BS[None,None,:,None]; q = lambda p: p[:,None,None,:]; P = (1-b)*((1-a)*q(FL)+a*q(FR))+b*((1-a)*q(BL)+a*q(BR)); Z = surf(P[...,0],P[...,1])
    with np.errstate(all="ignore"):
        import warnings; warnings.simplefilter("ignore")
        prof = np.nanmedian(Z[:,1:8],axis=1); mid = prof[:,4:7].mean(1); sd = (prof[:,2]+prof[:,8])/2; ru = (mid-sd)/(tent(BS[4:7]).mean()-tent(BS[2])); eu = mid+(1-tent(BS[4:7]).mean())*ru-ru
        prof = np.nanmedian(Z[:,:,2:9],axis=2); m2 = prof[:,3:6].mean(1); s2 = (prof[:,1]+prof[:,7])/2; rv = (m2-s2)/(tent(AS[3:6]).mean()-tent(AS[1])); ev = m2+(1-tent(AS[3:6]).mean())*rv-rv
        top = Z[:,:,4:7].mean(2); m = np.nanmedian(top[:,3:6],axis=1); hipA, hipB = (m-top[:,0])>.33*ru, (m-top[:,8])>.33*ru
        lvl = np.nanmedian(Z.reshape(len(Z),-1),axis=1)
        t2 = np.nanmean(Z[:,3:6],axis=1); m = np.nanmedian(t2[:,4:7],axis=1); hipF, hipK = (m-t2[:,0])>.33*rv, (m-t2[:,10])>.33*rv
    return dict(hipF=hipF,hipK=hipK,eu=eu,ru=ru,ev=ev,rv=rv,hipA=hipA,hipB=hipB,lvl=lvl,ok=np.isfinite(Z).mean((1,2))>.8)

def spans(rects, th):
    """bigger pitched roofs: best number of parallel gables for the rectangles of pitched_rects -> eaves, slope (tan), spans per rectangle, misfit"""
    c, s = np.cos(th), np.sin(th); tot = sum(r[4] for r in rects); E = T = M = 0.; NS = []; eav = []
    for x0,x1,y0,y1,area,_ in rects:
        w, d = x1-x0, y1-y0; along = w>=d; wd = min(w,d); nb = int(max(9,min(60,wd*1.3))); a, b = np.meshgrid(np.linspace(.12,.88,11),(np.arange(nb)+.5)/nb,indexing="ij"); u = x0+(a if along else b)*w; v = y0+(b if along else a)*d
        Z = surf(u*c-v*s,u*s+v*c)
        if np.isfinite(Z).mean()<.7: return None
        p = np.nanmedian(Z,axis=0); best = None; bb = (np.arange(nb)+.5)/nb; use = (bb*wd>.7)&((1-bb)*wd>.7)
        for ns in range(1,max(2,int(wd/6.5)+1)):
            f = tent((bb*ns)%1.); A = np.stack([f[use],np.ones(use.sum())],1); (r,e),*_ = np.linalg.lstsq(A,p[use],rcond=None); mis = float(np.abs(p[use]-A@[r,e]).mean())+.05*(ns-1); tan = r/(wd/ns/2)
            if best is None or mis<best[0]: best = (mis,r,e,ns,tan)
        mis,r,e,ns,tan = best; sp = float(np.nanmedian(np.abs(Z-p[None]))); E += e*area/tot; T += tan*area/tot; M += (mis+.5*sp)*area/tot; NS.append(ns); eav.append(e)
    return dict(eaves=E,tan=T,mis=M,ns=NS,each=eav)

def levels(poly, th, least=45, step=1.7, most=9):
    """[(polygon, height)] for the parts of a stepped building, or [] when it is all one level. parts found at ground level are left out"""
    import rasterio.features as rf; from affine import Affine
    c, s = np.cos(th), np.sin(th); xy = shapely.get_coordinates(poly); U = xy[:,0]*c+xy[:,1]*s; V = -xy[:,0]*s+xy[:,1]*c; u0, v0 = U.min()-2, V.min()-2; nx, ny = int(U.max()-u0+3), int(V.max()-v0+3); X, Y = np.meshgrid(u0+np.arange(nx)+.5,v0+np.arange(ny)+.5)
    wx, wy = X*c-Y*s, X*s+Y*c; ins = shapely.contains_xy(poly,wx,wy); Z = surf(wx,wy); g = np.nanmedian(Z[ins]) if ins.any() else np.nan
    if not np.isfinite(g): return []
    Z = ndimage.median_filter(np.where(np.isfinite(Z),Z,g),3); core = ndimage.binary_erosion(ins); flat = core&((ndimage.maximum_filter(Z,3)-ndimage.minimum_filter(Z,3))<1.5); L, n = ndimage.label(flat)
    if n<1: return []
    ar = np.bincount(L.ravel(),minlength=n+1); keep = np.where(ar>=12)[0]; keep = keep[keep>0]
    if len(keep)<2: return []
    L = np.where(np.isin(L,keep),L,0); near = ndimage.distance_transform_edt(L==0,return_distances=False,return_indices=True); L = L[near[0],near[1]]; full = ndimage.binary_dilation(ins,iterations=2); L[~full] = 0
    ids = np.unique(L[ins]); H = {k:float(np.median(Z[(L==k)&core])) for k in ids if k and ((L==k)&core).any()}; N = {k:int(((L==k)&ins).sum()) for k in H}
    def pairs():
        r = set()
        for a,b in((L[:,1:],L[:,:-1]),(L[1:],L[:-1])): w = (a!=b)&(a>0)&(b>0); r |= {(min(p,q),max(p,q)) for p,q in zip(a[w].tolist(),b[w].tolist())}
        return [p for p in r if p[0] in H and p[1] in H]
    least = max(least,.02*ins.sum())
    while len(H)>1:
        P = pairs()
        if not P: break
        cost = [(abs(H[a]-H[b])*(.35 if min(N[a],N[b])<least else 1)-(3 if min(N[a],N[b])<least*.5 else 0),a,b) for a,b in P]; q, a, b = min(cost)
        if q>=step and len(H)<=most and min(N.values())>=least: break
        if q>=step and min(N.values())<least: k = min(N,key=N.get); q, a, b = min((abs(H[a]-H[b]),a,b) for a,b in P if k in(a,b)) if any(k in p for p in P) else min(cost)
        big, sm = (a,b) if N[a]>=N[b] else (b,a); L[L==sm] = big
        if N[sm]>.35*N[big]: H[big] = float(np.median(Z[(L==big)&core]))
        N[big] += N[sm]; del H[sm], N[sm]
    if len(H)<2: return []
    for _ in range(2): cnt = np.stack([ndimage.uniform_filter((L==k).astype("f4"),3) for k in H]); m = np.array(list(H))[cnt.argmax(0)]; L = np.where(L>0,m,0)
    G, K = [], []
    for g,k in rf.shapes(L.astype("int32"),mask=L>0,transform=Affine(1,0,u0,0,1,v0)): p = shapely.geometry.shape(g); G.append(shapely.transform(p,lambda a: np.stack([a[:,0]*c-a[:,1]*s,a[:,0]*s+a[:,1]*c],1))); K.append(int(k))
    try: G = shapely.coverage_simplify(np.array(G),1.3)
    except Exception: pass
    out = []
    for p,k in zip(G,K):
        p = p if p.is_valid else p.buffer(0)
        for m in shapely.get_parts(shapely.intersection(p,poly)):
            if m.geom_type=="Polygon" and m.area>9: out.append((shapely.geometry.polygon.orient(m,1.0),H[k]))
    return out
