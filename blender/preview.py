"""Quick look at one landmark module (or city module) in Blender/Cycles.
python preview.py landmarks/castle.py --out renders/_castle_a.png --az 200 --el 25 --dist 250 [--at x,y,z] [--ctx 250] [--samples 24] [--res 960x600] [--lens 35]
az = compass bearing the camera looks FROM the target (0 = camera is north of it, 180 = camera south). Grey boxes = OSM neighbours."""
import argparse, importlib.util, sys, time
from common import *
import bpy, addon_utils
from mathutils import Vector
def setup_scene(samples=24,res=(960,600),threads=2):
    bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable("cycles",default_set=True)
    s=bpy.context.scene; s.render.engine="CYCLES"; s.cycles.device="CPU"; s.cycles.samples=samples; s.cycles.use_denoising=True
    s.render.resolution_x,s.render.resolution_y=res; s.render.threads_mode="FIXED"; s.render.threads=threads; s.cycles.max_bounces=4
    s.view_settings.view_transform="AgX"; s.view_settings.exposure=0.0
    w=bpy.data.worlds.new("Sky"); s.world=w
    if not w.use_nodes: w.use_nodes=True
    bg=next(n for n in w.node_tree.nodes if n.type=="BACKGROUND"); bg.inputs[0].default_value=(.50,.66,.90,1); bg.inputs[1].default_value=.9
    L=bpy.data.lights.new("Sun","SUN"); L.energy=4.2; L.angle=.01; L.color=(1,.95,.86); o=bpy.data.objects.new("Sun",L); s.collection.objects.link(o)
    o.rotation_euler=(math.radians(50),0,math.radians(35)); return s   # sun in the south-east... shadows fall NW
def camera(target,az,el,dist,lens=35,name="Cam"):
    a,e=math.radians(az),math.radians(el); t=Vector(target); p=t+Vector((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))*dist
    c=bpy.data.cameras.new(name); c.lens=lens; c.clip_end=30000; c.clip_start=.5; o=bpy.data.objects.new(name,c); bpy.context.scene.collection.objects.link(o)
    o.location=p; o.rotation_euler=(t-p).to_track_quat("-Z","Y").to_euler(); bpy.context.scene.camera=o; return o
def load(path):
    sp=importlib.util.spec_from_file_location(os.path.basename(path)[:-3],path); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
def main(a):
    t=time.time(); setup_scene(a.samples,tuple(map(int,a.res.split("x")))); m=load(a.module); col=new_collection("lm")
    if a.crop: m.build(col,crop=tuple(map(float,a.crop.split(","))))
    else: m.build(col)
    bpy.context.view_layer.update()
    pts=np.array([o.matrix_world@Vector(c) for o in col.all_objects if o.type=="MESH" for c in o.bound_box]); lo,hi=pts.min(0),pts.max(0)
    tgt=tuple(map(float,a.at.split(","))) if a.at else tuple((lo+hi)/2)
    tris=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in col.all_objects if o.type=="MESH")
    if a.ctx>0:
        g=MB("ctx"); r=max(a.ctx*3,a.dist*1.5); g.drape(sbox(tgt[0]-r,tgt[1]-r,tgt[0]+r,tgt[1]+r),0,"grass",40); ids,ps=reserved()
        for b,p in buildings_near(tgt[0],tgt[1],a.ctx):
            if b["id"] in ids or any(q.contains(p.representative_point()) for q in ps): continue
            z=base_z(p); g.prism(p,z-1,z+(b["height"] or 7),"render_grey")
        g.finish(new_collection("ctx"))
    camera(tgt,a.az,a.el,a.dist,a.lens); bpy.context.scene.render.filepath=os.path.abspath(a.out); bpy.ops.render.render(write_still=True)
    print(f"PREVIEW {a.out} bbox {lo.round(1)} {hi.round(1)} objects {len(col.all_objects)} tris {tris} {time.time()-t:.0f}s")
if __name__=="__main__":
    a=argparse.ArgumentParser(); a.add_argument("module"); a.add_argument("--out",required=True); a.add_argument("--az",type=float,default=200); a.add_argument("--el",type=float,default=28)
    a.add_argument("--dist",type=float,default=250); a.add_argument("--at"); a.add_argument("--crop",help="city modules: x0,y0,x1,y1"); a.add_argument("--ctx",type=float,default=200); a.add_argument("--samples",type=int,default=24); a.add_argument("--res",default="960x600"); a.add_argument("--lens",type=float,default=35)
    a=a.parse_args()
    with slot(): main(a)
