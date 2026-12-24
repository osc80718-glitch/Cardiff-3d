"""Roofs with several gables, hips and wings, read from the laser survey: find the planes, square them to the walls, join them at clean ridges and valleys.
Used for the bigger pitched buildings whose outline is too involved for the plain ridge-and-gable fit in buildings.py."""
import numpy as np, shapely, math
from scipy import ndimage
from scipy.spatial import cKDTree
import measured

TOL = .22
def _fit(x, y, z):
    A = np.stack([x,y,np.ones(len(x))],1); return np.linalg.lstsq(A,z,rcond=None)[0]

def _square(p, x, y, z, th):
    """turn a plane so that it falls square to the walls when it nearly does already"""
    g = math.hypot(p[0],p[1])
    if g<.09: return np.array([0,0,float(np.median(z))])
    a = math.atan2(p[1],p[0])-th; k = round(a/(math.pi/2))*math.pi/2
    if abs(a-k)>math.radians(16): return p
    d = np.array([math.cos(k+th),math.sin(k+th)]); u = x*d[0]+y*d[1]; s, c = np.linalg.lstsq(np.stack([u,np.ones(len(u))],1),z,rcond=None)[0]; return np.array([d[0]*s,d[1]*s,c])

def _pairs(P, lab):
    """for every two planes that meet: how many cells touch and how far apart the planes are there (positive: the first stands higher)"""
    n = len(P); N = np.zeros((n,n)); G = np.zeros((n,n)); Y, X = np.indices(lab.shape); x, y = X+.5, Y+.5
    for dy,dx in((0,1),(1,0),(1,1),(1,-1),(0,2),(2,0)):
        A = lab[:lab.shape[0]-dy,max(0,-dx):lab.shape[1]-max(0,dx)]; B = lab[dy:,max(0,dx):lab.shape[1]+min(0,dx)]; ax = x[:lab.shape[0]-dy,max(0,-dx):lab.shape[1]-max(0,dx)]+dx/2; ay = y[:lab.shape[0]-dy,max(0,-dx):lab.shape[1]-max(0,dx)]+dy/2; w = (A>=0)&(B>=0)&(A!=B); a, b = A[w], B[w]; h = np.stack([ax[w],ay[w],np.ones(w.sum())],1); q = np.array(P); d = (h*q[a]).sum(1)-(h*q[b]).sum(1)
        np.add.at(N,(a,b),1); np.add.at(N,(b,a),1); np.add.at(G,(a,b),d); np.add.at(G,(b,a),-d)
    return N, G/np.maximum(N,1)

def _branches(P, lab, x, y):
    """overhanging branches read as little planes floating above the roof: drop them, the roof around carries on underneath"""
    while len(P)>1:
        a = np.array([(lab==k).sum() for k in range(len(P))]); N, G = _pairs(P,lab); up = np.where(N>0,G,0); worst = [(up[k][N[k]>0].min() if (N[k]>0).any() else 0) for k in range(len(P))]
        c = [k for k in range(len(P)) if a[k]<max(16,.13*a.sum()) and worst[k]>.9]
        if not c: break
        k = max(c,key=lambda k:worst[k]); lab = np.where(lab==k,-1,np.where(lab>k,lab-1,lab)); P = P[:k]+P[k+1:]
    return P, lab

def find(poly, th):
    """planes [(a,b,c)] in local metres, the survey cells and which plane each belongs to; None when the roof is not made of sloping planes"""
    x0, y0, x1, y1 = poly.bounds; ox, oy = math.floor(x0), math.floor(y0); X, Y = np.meshgrid(np.arange(ox,x1+1)+.5,np.arange(oy,y1+1)+.5); q = poly.buffer(-.4)
    if q.is_empty or X.size>40000: return None
    m = shapely.contains_xy(q,X,Y); n = int(m.sum())
    if n<20: return None
    Z = np.where(m,measured.surf(X,Y),np.nan); m &= np.isfinite(Z); x, y = X-ox, Y-oy; Z0 = np.where(m,Z,0); K = np.ones((3,3)); full = ndimage.convolve(m.astype(int),K.astype(int),mode="constant")==9
    kx = np.array([[-1,0,1]]*3)/6.; sm = ndimage.correlate(Z0,K/9,mode="constant"); gx = ndimage.correlate(Z0,kx,mode="constant"); gy = ndimage.correlate(Z0,kx.T,mode="constant")
    res = np.zeros_like(Z0)
    for dy in(-1,0,1):
        for dx in(-1,0,1): res = np.maximum(res,np.abs(np.roll(np.roll(Z0,-dy,0),-dx,1)-(sm+gx*dx+gy*dy)))
    res = np.where(full,res,9); lab = np.full(Z.shape,-1); P = []; order = np.argsort(res.ravel()); tries = 0; dead = np.zeros(Z.shape,bool); C8 = np.ones((3,3))
    for k in order:
        i, j = divmod(int(k),Z.shape[1])
        if res[i,j]>.3 or tries>45 or len(P)>=16: break
        if lab[i,j]>=0 or dead[i,j]: continue
        tries += 1; p = np.array([gx[i,j],gy[i,j],sm[i,j]-gx[i,j]*x[i,j]-gy[i,j]*y[i,j]]); w = None
        for it in range(4):
            near = (np.abs(Z0-(p[0]*x+p[1]*y+p[2]))<TOL)&m&(lab<0); L, _ = ndimage.label(near,C8)
            if L[i,j]==0: break
            w = L==L[i,j]
            if w.sum()<5: break
            p = _fit(x[w],y[w],Z[w])
        dead[i,j] = True
        if w is None or w.sum()<8 or np.hypot(p[0],p[1])>1.55: continue
        lab[w] = len(P); P.append(_square(p,x[w],y[w],Z[w],th))
    if not P: return None
    P, lab = _branches(P,lab,x,y)
    a = np.array([(lab==k).sum() for k in range(len(P))]); g = np.array([math.hypot(p[0],p[1]) for p in P]); known = a.sum()/m.sum(); slope = a[(g>.2)&(g<1.8)].sum()/a.sum()
    if known<(.4 if len(P)>1 else .6) or slope<.4: return None            # trees hang over part of many roofs: the planes that show carry on under them
    N, G = _pairs(P,lab); steps = N[np.abs(G)>1.1].sum()/max(1,N.sum())
    if steps>.42 and len(P)>2: return None
    w = lab>=0; return dict(steps=steps,P=np.array(P),o=(ox,oy),xy=np.stack([x[w],y[w]],1),lab=lab[w],known=known,slope=slope,z=Z[w],err=float(np.abs(Z[w]-(np.array(P)[lab[w]]*np.stack([x[w],y[w],np.ones(w.sum())],1)).sum(1)).mean()))

class Roof:
    def __init__(s, poly, th, F):
        s.poly, s.th, s.F, s.P = poly, th, F, F["P"]; s.tree = cKDTree(F["xy"]); n = len(s.P); X = np.column_stack([F["xy"],np.ones(len(F["xy"]))]); H = X@s.P.T; lab = F["lab"]; s.rel = np.zeros((n,n),int)
        pr = s.tree.query_pairs(2.3,output_type="ndarray"); pr = pr[lab[pr[:,0]]!=lab[pr[:,1]]] if len(pr) else pr; S = np.zeros((n,n)); N = np.zeros((n,n)); G = np.zeros((n,n))
        for u,v in((0,1),(1,0)):
            if len(pr): a, b = pr[:,u], pr[:,v]; d = H[a,lab[b]]-H[a,lab[a]]; np.add.at(S,(lab[a],lab[b]),np.sign(np.where(np.abs(d)<.04,0,d))); np.add.at(N,(lab[a],lab[b]),1); np.add.at(G,(lab[a],lab[b]),np.abs(d))
        mean = S/np.maximum(N,1); gap = G/np.maximum(N,1); s.rel = np.where((N>0)&(gap<1.3)&(mean>.1)&(mean.T>.1),1,np.where((N>0)&(gap<1.3)&(mean<-.1)&(mean.T<-.1),-1,0))      # 1 ridge or hip, -1 valley, 0 step
    def at(s, xy):
        """height and plane number at points"""
        xy = np.asarray(xy,float).reshape(-1,2)-s.F["o"]; d, k = s.tree.query(xy,k=min(14,len(s.F["lab"]))); L = s.F["lab"][k]; H = np.column_stack([xy,np.ones(len(xy))])@s.P.T; me = L[:,0]; r = np.arange(len(xy)); z = H[r,me].copy(); who = me.copy()
        for c in range(1,L.shape[1]):
            j = L[:,c]; near = (d[:,c]<d[:,0]+2.0)&(j!=me); rel = s.rel[me,j]; h = H[r,j]; close = np.abs(h-H[r,me])<1.4
            w = near&close&(rel==1)&(h<z); z[w] = h[w]; who[w] = j[w]; w = near&close&(rel==-1)&(h>z); z[w] = h[w]; who[w] = j[w]
        return z, who
    def mesh(s, over=.3):
        """quads (n,4,3), triangles (n,3,3) and the slope of each"""
        q = s.poly.simplify(.12); q = q if q.geom_type=="Polygon" and not q.is_empty else s.poly; P = q.buffer(over,join_style="mitre",mitre_limit=2.5); P = P if P.geom_type=="Polygon" else s.poly; c, sn = math.cos(s.th), math.sin(s.th)
        rot = lambda a: np.stack([a[...,0]*c+a[...,1]*sn,-a[...,0]*sn+a[...,1]*c],-1); inv = lambda a: np.stack([a[...,0]*c-a[...,1]*sn,a[...,0]*sn+a[...,1]*c],-1); C = rot(shapely.get_coordinates(P)); lo, hi = C.min(0), C.max(0); st = max(.6,math.sqrt(s.poly.area/1400)); nu, nv = np.maximum(1,np.ceil((hi-lo)/st)).astype(int)
        U = np.linspace(lo[0],hi[0],nu+1); V = np.linspace(lo[1],hi[1],nv+1); cu, cv = np.meshgrid((U[1:]+U[:-1])/2,(V[1:]+V[:-1])/2,indexing="ij"); cc = inv(np.stack([cu,cv],-1)); on = shapely.contains_xy(P,cc[...,0],cc[...,1])
        if not on.any(): return None
        gu, gv = np.meshgrid(U,V,indexing="ij"); XY = inv(np.stack([gu,gv],-1)); pad = np.pad(on,1); cnt = pad[1:,1:].astype(int)+pad[:-1,1:]+pad[1:,:-1]+pad[:-1,:-1]; edge = (cnt>0)&(cnt<4); e = np.argwhere(edge); pts = XY[edge]; B = P.boundary
        t = shapely.line_locate_point(B,shapely.points(pts)) if B.geom_type=="LineString" else None
        if t is not None: near = shapely.get_coordinates(shapely.line_interpolate_point(B,t))
        else: near = shapely.get_coordinates(shapely.shortest_line(shapely.points(pts),B)).reshape(-1,2,2)[:,1]
        mv = np.hypot(*(near-pts).T)<1.05*st; pts = np.where(mv[:,None],near,pts); K = shapely.get_coordinates(P); d, j = cKDTree(pts).query(K); w = d<.8*st; pts[j[w]] = K[w]; XY[edge] = pts
        z, who = s.at(XY.reshape(-1,2)); z = z.reshape(gu.shape); who = who.reshape(gu.shape); W = np.concatenate([XY,z[...,None]],-1)
        a, b, cx, dx = W[:-1,:-1], W[1:,:-1], W[1:,1:], W[:-1,1:]; same = on&(who[:-1,:-1]==who[1:,:-1])&(who[1:,:-1]==who[1:,1:])&(who[1:,1:]==who[:-1,1:]); inner = same&~(edge[:-1,:-1]|edge[1:,:-1]|edge[1:,1:]|edge[:-1,1:]); lab = np.where(inner,who[:-1,:-1],-1); Q = []; done = ~inner
        for i in range(nu):                                                  # join level runs of cells on one plane into bigger quads
            j = 0
            while j<nv:
                if done[i,j]: j += 1; continue
                l = lab[i,j]; j1 = j
                while j1+1<nv and not done[i,j1+1] and lab[i,j1+1]==l: j1 += 1
                i1 = i
                while i1+1<nu and not done[i1+1,j:j1+1].any() and (lab[i1+1,j:j1+1]==l).all(): i1 += 1
                done[i:i1+1,j:j1+1] = True; Q.append((W[i,j],W[i1+1,j],W[i1+1,j1+1],W[i,j1+1])); j = j1+1
        r = on&~inner; A, Bq, Cq, Dq = a[r], b[r], cx[r], dx[r]; k = np.abs(A[:,2]-Cq[:,2])<=np.abs(Bq[:,2]-Dq[:,2])
        T = np.concatenate([np.stack([A,Bq,Cq],1)[k],np.stack([A,Cq,Dq],1)[k],np.stack([A,Bq,Dq],1)[~k],np.stack([Bq,Cq,Dq],1)[~k]]); Q = np.array(Q).reshape(-1,4,3)
        def slope(f):
            n = np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0]); return np.hypot(n[:,0],n[:,1])/np.maximum(np.abs(n[:,2]),1e-6), n[:,2]
        sq, _ = slope(Q) if len(Q) else (np.zeros(0),0); area = np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1); T = T[area>1e-4]; ts, nz = slope(T); T[nz<0] = T[nz<0][:,::-1]; k = np.unravel_index(np.argmax(np.where(edge|(cnt==0),-1e9,z)),z.shape); return Q, sq, T, ts, W[k]
    def eaves(s, a, b):
        """wall top along a footprint edge: pieces (start, end, lowest height, points along the piece with heights)"""
        L = math.hypot(*(b-a)); n = max(2,int(L/.55)+1); u = np.linspace(0,1,n); nr = np.array([b[1]-a[1],a[0]-b[0]])/L; p = a+(b-a)*u[:,None]; z, _ = s.at(p-nr*.12); cut = [0]+[k+1 for k in range(n-1) if abs(z[k+1]-z[k])>max(1.0,2.0*L/(n-1))]+[n]; out = []
        for k0,k1 in zip(cut,cut[1:]):
            A = p[k0] if k0==0 else (p[k0]+p[k0-1])/2; B = p[k1-1] if k1==n else (p[k1-1]+p[k1])/2; pp = np.concatenate([[A],p[k0:k1],[B]]); zz = np.concatenate([[z[k0]],z[k0:k1],[z[k1-1]]]); out.append((A,B,float(zz.min()),pp,zz))
        return out

def planes(poly, th):
    F = find(poly,th); return Roof(poly,th,F) if F else None
