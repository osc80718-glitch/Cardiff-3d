"""compare a landmark's modelled heights with the laser survey: python check_survey.py <landmark> <out.png> [step]
Left: survey, middle: model, right: model minus survey (red = model too high, blue = too low, over +-10 m). Prints the heights building by building."""
import sys, importlib.util; sys.path.insert(0,'landmarks')
import bpy
from mathutils import Vector
from survey import *
def build(n):
    bpy.ops.wm.read_factory_settings(use_empty=True); sp=importlib.util.spec_from_file_location(n,f"{ROOT}/landmarks/{n}.py"); m=importlib.util.module_from_spec(sp); sys.modules[n]=m; sp.loader.exec_module(m); c=new_collection(n); m.build(c); return c
def tops(X,Y,z=300.):
    dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene; f=sc.ray_cast; dn=Vector((0,0,-1)); out=np.full(X.size,np.nan)
    for i,(x,y) in enumerate(zip(X.ravel(),Y.ravel())):
        h=f(dg,Vector((x,y,z)),dn)
        if h[0]: out[i]=h[1].z
    return out.reshape(X.shape)
def main(n,png,step=2.):
    from PIL import Image
    J=json.load(open(f"{ROOT}/landmarks/{n}.json")); ids=J.get("exclude_ids",[]); B=[(b,geom_xy(b["geometry"])) for b in table("building") if b["id"] in set(ids)]; build(n)
    b=np.array([g.bounds for _,g in B]) if B else np.array([Polygon(J["ground_holes_xy"][0]).bounds]); x0,y0=b[:,:2].min(0)-15; x1,y1=b[:,2:].max(0)+15; n_=max((x1-x0),(y1-y0)); step=max(step,n_/330); X,Y=np.meshgrid(np.arange(x0,x1,step),np.arange(y0,y1,step)); M=tops(X,Y); D=dtm(X,Y); H=D+above(X,Y)
    print(f"== {n} grid {X.shape} step {step:.1f}"); rows=[]
    for r,g in B:
        q=g.buffer(-1.2) if g.buffer(-1.2).area>12 else g; k=shapely.contains_xy(q,X,Y)&np.isfinite(H)
        if k.sum()<4 or g.area<60: continue
        e=k&np.isfinite(M); gd=float(np.nanpercentile(ground_z(*np.asarray(max(polys(g),key=lambda p:p.area).exterior.coords)[:,:2].T),50)); a=np.percentile(H[k],[50,97])-gd; m=(np.percentile(M[e],[50,97])-gd) if e.sum()>3 else (np.nan,np.nan); rows.append((g.area,pname(r)[:26],r["id"][:6],a[0],m[0],a[1],m[1],e.sum()/k.sum()))
    for a,nm,i,s5,m5,s9,m9,c in sorted(rows,key=lambda t:-abs(t[0]))[:45]: print(f"  {i} {nm:26s} {a:7.0f} m2 | mid: survey {s5:5.1f} model {m5:5.1f} | top: survey {s9:5.1f} model {m9:5.1f} | {'<<' if abs(s9-m9)>max(1.5,.12*s9) or abs(s5-m5)>max(1.8,.15*s5) else ''} cover {c:.2f}")
    lo=np.nanpercentile(D,5); hi=np.nanpercentile(H,99.7); G=lambda a:(np.clip(np.nan_to_num((a-lo)/(hi-lo)),0,1)**.7*255).astype(np.uint8)[...,None].repeat(3,2); d=np.clip(np.nan_to_num(M-H)/10,-1,1); w=1-abs(d); R=np.stack([np.where(d>0,1,w),w,np.where(d<0,1,w)],2); R[~np.isfinite(M)]=.3
    s=max(1,int(560/max(X.shape))); im=np.hstack([G(H),G(M),(R*255).astype(np.uint8)])[::-1]; im=im.repeat(s,0).repeat(s,1); Image.fromarray(im).save(png)
if __name__=="__main__": main(sys.argv[1],sys.argv[2],float(sys.argv[3]) if len(sys.argv)>3 else 2.)
