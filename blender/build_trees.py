"""Laser survey + satellite canopy map -> data/trees.npz: every tree in Cardiff, where it stands, how tall it is and how wide its crown is.
The laser (2020-22) gives position and height; roughness tells leaves and branches from roofs and lorries; the satellite canopy map (WRI and Meta) settles doubtful spots."""
from survey import *
from survey import _s
from scipy import ndimage as nd
from build_ground import raster
from fetch_trees import R
def canopy(x0,y0,w,h):
    """satellite canopy height on the 1 m survey grid"""
    c=np.load(DATA+"/canopy.npz"); H=c["h"]; t=c["t"]; lon,_=xy2ll(x0+np.arange(w)+.5,0); _,lat=xy2ll(0,y0+np.arange(h)+.5); X=np.radians(lon)*R; Y=np.log(np.tan(math.pi/4+np.radians(lat)/2))*R
    cc=np.clip(np.round((X-t[2])/t[0]-.5).astype(int),0,H.shape[1]-1); rr=np.clip(np.round((Y-t[5])/t[4]-.5).astype(int),0,H.shape[0]-1); return H[rr[:,None],cc[None,:]].astype("f4")
def tallest_first(G,ok,k,lo,hi,hmin,c0=.9):
    """G smoothed height, 1 m cells: take the tallest point, clear a crown's width round it, repeat"""
    top=(G==nd.maximum_filter(G,size=3))&ok&(G>=hmin); E=nd.distance_transform_edt(ok); d=np.clip(k*G+c0,lo,hi); cand=top|(ok&(G>=hmin)&(E>=d*.6)); r,c=np.nonzero(cand); o=np.argsort(-(G[r,c]+top[r,c]*2.5),kind="stable"); r,c=r[o],c[o]; D=d[r,c]; B=np.zeros(G.shape,bool); out=[]; disc={}; hh,ww=G.shape
    for i,j,q in zip(r.tolist(),c.tolist(),D.tolist()):
        if B[i,j]: continue
        out.append((i,j)); q=round(q*2)/2; n=int(math.ceil(q)); m=disc.get(q)
        if m is None: y,x=np.ogrid[-n:n+1,-n:n+1]; m=disc[q]=(x*x+y*y<=(q*.95)**2*1.0)
        a,b,e,f=max(0,i-n),min(hh,i+n+1),max(0,j-n),min(ww,j+n+1); B[a:b,e:f]|=m[a-i+n:b-i+n,e-j+n:f-j+n]
    return np.array(out).reshape(-1,2)
def impostors(H,C,T,top,rad):
    """things the satellite shows no leaves on and the laser finds man-made: new roofs, tanks, vans, masts, cranes, even the big wheel at the Bay"""
    c=nd.maximum_filter(C,size=11)[T[:,0],T[:,1]]; out=np.zeros(len(T),bool); g=np.arange(-1,2)
    for n in np.nonzero(c<2)[0]:
        a,b=T[n]; t=top[n]; w=max(int(np.ceil(min(max(rad[n],2),5)))+2,8); P=H[max(0,a-w):a+w+1,max(0,b-w):b+w+1]; S=np.lib.stride_tricks.sliding_window_view(P,(3,3)); m=S.mean((2,3)); gx=(S*g[None,None,None,:]).sum((2,3))/6; gy=(S*g[None,None,:,None]).sum((2,3))/6
        s=(S-m[...,None,None]-gx[...,None,None]*g-gy[...,None,None]*g[:,None]).std((2,3)); y,x=np.ogrid[:s.shape[0],:s.shape[1]]; y=y+1+max(0,a-w)-a; x=x+1+max(0,b-w)-b; v=int(np.ceil(min(max(rad[n],2),5)))+1; near=(np.abs(y)<=v)&(np.abs(x)<=v); q=s[near&(S.min((2,3))>.55*t)]
        if len(q)<2: out[n]=t>=7; continue                                # too thin to have a surface: a mast or a cable
        q=np.median(q); roof=((np.abs(m-t)<2.5)&(s<.08)).sum()                # smooth surface at the same height right beside it
        out[n]=q<.17 or (t>=9 and roof>=14) or (c[n]<1 and ((t>=15 and q<.30) or t>=25))
    return out
def main():
    A,N,x0,y0=_s(); H=np.nan_to_num(np.array(N)); h,w=H.shape; C=canopy(x0,y0,w,h); bl=raster([geom_xy(b["geometry"]) for b in table("building")],x0,y0,h,w,False); wet=raster([g for r in table("water") for g in [geom_xy(r["geometry"])] if "Polygon" in g.geom_type and g.area>300],x0,y0,h,w)
    M=nd.median_filter(H,3); off=nd.binary_dilation(bl,iterations=1); M[off]=0; M[nd.binary_dilation(np.nan_to_num(np.array(A),nan=9)<3.4,iterations=5)]=0          # nothing grows below high tide: those are piers and lock walls
    Hx=H.copy(); Hx[off]=0
    d2=np.abs(H[:, :-2]-2*H[:,1:-1]+H[:,2:]); a=np.zeros_like(H); a[:,1:-1]=d2; d2=np.abs(H[:-2]-2*H[1:-1]+H[2:]); a[1:-1]=(a[1:-1]+d2)/2; rough=nd.uniform_filter(np.minimum(a,4),5)          # roofs are smooth planes, trees are not
    tree=((rough>.55)|((rough>.3)&(C>=3)))&(M>=2.2)&~(wet&(C<2)); tree=nd.binary_opening(tree,iterations=1); tree=nd.binary_dilation(tree,iterations=1)&(M>=1.8)
    G=nd.gaussian_filter(np.where(tree,np.maximum(M,0),0),1.5); ok=tree&(G>=2.0); T=tallest_first(G,ok,.42,2.6,8.6,2.8,.8); n=len(T); mk=np.zeros(H.shape,np.int32); mk[T[:,0],T[:,1]]=np.arange(1,n+1); dist,(I,J)=nd.distance_transform_edt(mk==0,return_indices=True); lab=np.where(tree&(dist<9.5),mk[I,J],0); area=np.bincount(lab.ravel(),minlength=n+1)[1:]
    top=nd.maximum_filter(np.where(tree,np.minimum(Hx,M+3),0),size=5)[T[:,0],T[:,1]]
    # doubtful ones: slivers along walls (the outlines and the survey differ by up to a metre or two) and wires over the railway
    nb=nd.distance_transform_edt(~bl)<2.7; edge=np.bincount(lab.ravel(),weights=nb.ravel(),minlength=n+1)[1:]/np.maximum(area,1); sat=nd.maximum_filter(C,size=5)[T[:,0],T[:,1]]; rl=[geom_xy(r["geometry"]) for r in table("segment") if r["subtype"]=="rail"]; near=np.zeros(n,bool); near[shapely.STRtree(rl).query(shapely.points(T[:,1]+x0+.5,T[:,0]+y0+.5),predicate="dwithin",distance=5.5)[0]]=True
    keep=(area>=np.where(sat>=3,5,9))&(top>=3)&(top<42)&~((edge>.55)&((sat<3)|(area<14)))&~(near&((sat<3)|(area<12))); print("dropped",int((~keep).sum()),"of",n); T,top,area=T[keep],top[keep],area[keep]
    # lower tips on the skirt of a big crown belong to that crown
    from scipy.spatial import cKDTree
    rad=np.sqrt(area/math.pi); K=cKDTree(T); nn,ix=K.query(T,k=7); big=(top[ix]*.74>top[:,None])&(nn<rad[ix]*1.05+rad[:,None]*.55)&(rad[:,None]<3.3)&(rad[ix]>rad[:,None]*1.15); own=np.where(big.any(1),ix[np.arange(len(T)),np.argmax(big,1)],-1); g=own>=0; np.add.at(area,own[g],area[g]*.8); T,top,area=T[~g],top[~g],area[~g]; print("merged",int(g.sum()))
    low=(M>=.9)&(M<3.0)&(rough>.16)&(C>=1)&~wet&~tree; low=nd.binary_opening(low,iterations=1); L=tallest_first(nd.gaussian_filter(np.where(low,M,0),.8),low,.5,1.8,2.6,.8,1.0)
    rad=np.sqrt(area/math.pi); sat=nd.maximum_filter(C,size=5)[T[:,0],T[:,1]]; slim=top/np.maximum(rad,.3); bad=impostors(H,C,T,top,rad)|((top>9)&(slim>6.5)&(sat<.34*top))|((top>16)&(slim>5)&(sat<3))|((top>22)&(sat<.15*top)); print("not trees after all",int(bad.sum())); T,top,area=T[~bad],top[~bad],area[~bad]
    xy=lambda q:np.column_stack([q[:,1]+x0+.5,q[:,0]+y0+.5]).astype("f4"); np.savez_compressed(DATA+"/trees.npz",tree=np.column_stack([xy(T),top,np.sqrt(area/math.pi)]).astype("f4"),shrub=np.column_stack([xy(L),M[L[:,0],L[:,1]]]).astype("f4")); np.save(DATA+"/_treemask.npy",np.packbits(tree,axis=1))
    print("trees",len(T),"height pct",np.percentile(top,[5,25,50,75,95]).round(1),"crown r",np.percentile(np.sqrt(area/math.pi),[5,25,50,75,95]).round(1),"shrubs",len(L))
if __name__=="__main__": main()
