"""Laser survey (build_survey.py) -> data/ground.npz: street-level ground on a 5 m local grid, true to about 10 cm in open places.
ground_z is a continuous LAND surface that carries on across rivers and the bay; water is drawn lower, in holes cut in it.
Under buildings, water and the castle's mound (which castle.py models) the ground is carried across from what lies round them."""
from survey import *
from survey import _s
from scipy import ndimage as nd
C=5; BIG=40; x0,y0,x1,y1=bounds_xy(); gx0,gy0=[math.floor((v-200)/BIG)*BIG for v in(x0,y0)]; gx1,gy1=[math.ceil((v+200)/BIG)*BIG for v in(x1,y1)]
xs=np.arange(gx0,gx1+1,C,dtype=float); ys=np.arange(gy0,gy1+1,C,dtype=float)
def raster(ps,ax,ay,h,w,hole=True):
    """1 m mask of polygons"""
    from PIL import Image, ImageDraw
    im=Image.new("1",(w,h),0); d=ImageDraw.Draw(im); P=lambda c:[(float(x-ax),float(y-ay)) for x,y in np.asarray(c)[:,:2]]
    for g in ps:
        for p in polys(g):
            d.polygon(P(p.exterior.coords),fill=1)
            if hole: [d.polygon(P(q.coords),fill=0) for q in p.interiors]
    return np.asarray(im)
def fill(z,bad,sig=(2,5,12,30,80,220)):
    """carry the ground across the gaps: nearest scales first, wider ones only where nothing closer is known"""
    out=np.where(bad,0,z).astype("f4"); need=bad.copy(); base=out.copy(); ok=(~bad).astype("f4")
    for s in sig:
        if not need.any(): break
        k=max(1,int(s//4)); w=nd.gaussian_filter(ok[::k,::k],s/k,truncate=3); v=nd.gaussian_filter(base[::k,::k],s/k,truncate=3); r,c=np.nonzero(need); a=nd.map_coordinates(w,[r/k,c/k],order=1,mode="nearest"); b=nd.map_coordinates(v,[r/k,c/k],order=1,mode="nearest"); q=a>.04; out[r[q],c[q]]=b[q]/a[q]; need[r[q],c[q]]=False
    if need.any(): i=nd.distance_transform_edt(need,return_distances=False,return_indices=True); out=out[tuple(i)]
    # soften the joins inside the filled parts only
    m=nd.gaussian_filter(out,4); e=np.clip(nd.distance_transform_edt(bad)/6,0,1); return out*(1-e)+m*e
def snap(z,tol):
    """drop wiggles below tol, coarse lattice first, so that flat streets stay flat and need few triangles"""
    k=BIG//C
    while k>1:
        h=k//2; n=z.copy(); a=z[::k,::k]; e=(a[:-1]+a[1:])/2; f=(a[:,:-1]+a[:,1:])/2; m=(a[:-1,:-1]+a[1:,:-1]+a[:-1,1:]+a[1:,1:])/4
        for (r,c),v in(((slice(h,None,k),slice(0,None,k)),e),((slice(0,None,k),slice(h,None,k)),f),((slice(h,None,k),slice(h,None,k)),m)): q=n[r,c]; v=v[:q.shape[0],:q.shape[1]]; n[r,c]=np.where(np.abs(q-v)<tol,v,q)
        z=n; k=h
    return z
def finish(Z,sx,sy,sig=2.5,tol=.2,save=True):
    G=nd.gaussian_filter(Z,sig); X,Y=np.meshgrid(xs,ys); z=snap(nd.map_coordinates(G,[Y-sy-.5,X-sx-.5],order=1,mode="nearest"),tol)
    if save: np.savez_compressed(DATA+"/ground.npz",z=z.astype("f4"),x0=float(gx0),y0=float(gy0),cell=float(C)); print(z.shape,z.min(),z.max())
    return z
if __name__=="__main__":
    A,B,sx,sy=_s(); Z=np.array(A); h,w=Z.shape; bad=~np.isfinite(Z)
    bad|=nd.binary_dilation(raster([geom_xy(b["geometry"]) for b in table("building")],sx,sy,h,w,False),iterations=2); W=[(r,geom_xy(r["geometry"])) for r in table("water")]
    wet=raster([g for r,g in W if "Polygon" in g.geom_type and g.area>60],sx,sy,h,w); bad|=nd.binary_dilation(wet,iterations=2)
    cas=json.load(open(ROOT+"/landmarks/castle.json"))["ground_holes_xy"]; cm=raster([Polygon(r).buffer(0).buffer(-5) for r in cas],sx,sy,h,w); green=11.7; Z[cm]=green; bad&=~cm; print("castle green",float(np.nanmedian(dtm(*np.random.default_rng(0).uniform((-260,520),(-160,590),(4000,2)).T))))
    Z=fill(np.nan_to_num(Z),bad); sea=raster([g for r,g in W if "Polygon" in g.geom_type and (r["subtype"]=="ocean" or r["class"] in("sea","ocean"))],sx,sy,h,w); Z=np.where(sea,np.maximum(Z,6.5),Z)
    # never let the land dip under the water beside it
    lv=np.zeros((h,w),"f4")-99
    for r,g in W:
        if "Polygon" not in g.geom_type or g.area<60: continue
        i0,j0,i1,j1=[int(v) for v in(max(g.bounds[0]-sx-9,0),max(g.bounds[1]-sy-9,0),min(g.bounds[2]-sx+10,w),min(g.bounds[3]-sy+10,h))]
        if i1-i0<2 or j1-j0<2: continue
        m=raster([g],sx+i0,sy+j0,j1-j0,i1-i0); X,Y=np.meshgrid(np.arange(i0,i1,8)+sx+.5,np.arange(j0,j1,8)+sy+.5); q=np.asarray(water_z(r,g,X,Y),float); v=float(np.nanmedian(q[m[::8,::8]])) if m[::8,::8].any() else float(np.nanmedian(q)); q=np.repeat(np.repeat(np.where(np.isfinite(q),q,v),8,0),8,1)[:j1-j0,:i1-i0]
        S=lv[j0:j1,i0:i1]; mm=nd.binary_dilation(m,iterations=7); S[mm]=np.maximum(S[mm],q[mm])
    Z=np.maximum(Z,lv+.55); np.save(DATA+'/_land.npy',Z.astype('f4')); finish(Z,sx,sy)
