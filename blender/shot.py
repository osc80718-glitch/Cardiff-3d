"""One sunlit picture of a small area with every city layer plus chosen landmarks (assemble.py does the whole city).
python shot.py out.png --crop x0,y0,x1,y1 --at x,y,z --az 200 --el 12 --dist 250 [--lm castle,cathays] [--skip trees] [--lens 35] [--res 960x600] [--samples 32]"""
import argparse, time, traceback
from common import *
import bpy, assemble as A
from preview import camera, load
a=argparse.ArgumentParser(); a.add_argument("out"); a.add_argument("--crop",required=True); a.add_argument("--at",default="0,0,0"); a.add_argument("--cam",action="append",help="extra pictures from the same build: name:x,y,z,az,el,dist,lens (out is then a folder prefix)"); a.add_argument("--lm",default=""); a.add_argument("--skip",default="")
for n,d in(("az",200),("el",12),("dist",250),("lens",35)): a.add_argument("--"+n,type=float,default=d)
a.add_argument("--res",default="960x600"); a.add_argument("--samples",type=int,default=32); a.add_argument("--threads",type=int,default=2); a=a.parse_args(); f=lambda s:tuple(map(float,s.split(",")))
with slot():
    t=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; A.look(s,a.samples,tuple(map(int,a.res.split("x"))),a.threads); A.lighting(s)
    for m,crop in [(f"city/{n}.py",f(a.crop)) for n in A.CITY if n not in a.skip.split(",")]+[(f"landmarks/{n}.py",None) for n in a.lm.split(",") if n]:
        c=new_collection(os.path.basename(m)[:-3])
        try: load(f"{ROOT}/{m}").build(c,**({"crop":crop} if crop else {})); print("built",m,round(time.time()-t),flush=True)
        except Exception: print("FAILED",m,traceback.format_exc()[-600:],flush=True)
    for n,v in [(q.split(":")[0],f(q.split(":")[1])) for q in a.cam] if a.cam else [("",(*f(a.at),a.az,a.el,a.dist,a.lens))]:
        camera(v[:3],*v[3:]); o=a.out+n+".png" if a.cam else a.out; s.render.filepath=os.path.abspath(o); bpy.ops.render.render(write_still=True); print("DONE",o,round(time.time()-t),flush=True)
