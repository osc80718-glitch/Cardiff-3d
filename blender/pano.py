"""360-degree pictures from the finished cardiff.blend, for the phone viewer.
python pano.py outdir WIDTH SAMPLES all|name[,name...]   also writes spots.json: where the other places are, seen from each picture"""
import sys, os, time, math, json
import assemble as A
from common import ll2xy, ground_z
from mathutils import Vector
import bpy
# name: (assemble.py view, how far from its subject compared with that view) or (lon, lat, metres above the ground, view it faces)
SPOTS = {"centre": (-3.1795, 51.4803, 210, "castle"), "castle": ("castle", .5), "keep": ("street_keep", 1), "stadium": ("stadium", .5), "stmary": ("street_st_mary", 1), "queen": ("street_queen", 1),
         "cityhall": ("cityhall", .55), "museum": ("street_museum", 1), "station": ("station", .5), "bay": ("pierhead", .7), "plass": (-3.16395, 51.46425, 1.8, "wmc"), "bayair": (-3.1650, 51.4625, 130, "senedd"), "roath": ("street_promenade", 1), "roses": ("street_roses", 1)}
def subject(v):
    lo, la, h = A.VIEWS[v][:3]; x, y = map(float, ll2xy(lo, la)); return Vector((x, y, ground_z(x, y) + h))
def place(n):
    p = SPOTS[n]
    if len(p) == 2:
        t = subject(p[0]); return t + (bpy.data.objects["cam_" + p[0]].matrix_world.translation - t) * p[1], t
    x, y = map(float, ll2xy(p[0], p[1])); return Vector((x, y, ground_z(x, y) + p[2])), subject(p[3])
if __name__ == "__main__":
    out, w, samples, names = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4].split(",")
    if names == ["all"]: names = list(SPOTS)
    bpy.ops.wm.open_mainfile(filepath=A.BLEND); s = bpy.context.scene; A.look(s, samples, (w, w // 2)); os.makedirs(out, exist_ok=True)
    info = {}
    for n in SPOTS:
        c, t = place(n); f = t - c; info[n] = {"yaw0": math.atan2(f.x, f.y), "pitch0": math.atan2(f.z, math.hypot(f.x, f.y)), "at": [round(v, 2) for v in c], "subject": [round(v, 2) for v in t]}
    json.dump(info, open(f"{out}/spots.json", "w"), indent=1); print("loaded", flush=True)
    for n in names:
        if os.path.exists(f"{out}/{n}.png"): continue
        t0 = time.time(); c, _ = place(n); d = bpy.data.cameras.new("pano"); d.type = "PANO"
        if hasattr(d, "panorama_type"): d.panorama_type = "EQUIRECTANGULAR"
        else: d.cycles.panorama_type = "EQUIRECTANGULAR"
        d.clip_start = .1; d.clip_end = 60000; o = bpy.data.objects.new("pano_" + n, d); s.collection.objects.link(o); o.location = c
        o.rotation_euler = (math.pi / 2, 0, -info[n]["yaw0"])            # level; the middle of the picture faces the subject
        s.camera = o; s.render.filepath = os.path.abspath(f"{out}/{n}.png"); bpy.ops.render.render(write_still=True); print(f"PANO {n} {time.time()-t0:.0f}s", flush=True)
