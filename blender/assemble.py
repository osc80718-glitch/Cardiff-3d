"""Join every module into one Blender scene.
python assemble.py                      build cardiff.blend
python assemble.py --render castle,...  render named cameras from cardiff.blend into renders/
python assemble.py --render all [--samples 64] [--res 1920x1080]"""
import argparse, glob, sys, time, traceback
from common import *
import bpy, addon_utils
from mathutils import Vector
from preview import camera, load

BLEND = f"{ROOT}/cardiff.blend"
CITY = ["ground", "roads", "buildings", "trees"]
# name: (lon, lat, height above ground aimed at, camera bearing from target, elevation, distance, lens)
# Landmarks and ranges follow index.html; positions are corrected to the surveyed footprints.
VIEWS = {
 "overview":   (-3.1745, 51.4715, 0, 165, 24, 3900, 32),
 "castle":     (-3.1816, 51.4821, 10, 205, 26, 330, 35),
 "stadium":    (-3.1826, 51.4782, 15, 235, 27, 480, 35),
 "cityhall":   (-3.1787, 51.4853, 15, 200, 20, 260, 35),
 "museum":     (-3.1776, 51.4859, 10, 165, 22, 240, 35),
 "market":     (-3.1787, 51.4802, 10, 250, 34, 230, 35),
 "stdavids":   (-3.1752, 51.4795, 10, 200, 35, 430, 35),
 "station":    (-3.1792, 51.4760, 8, 5, 24, 330, 35),
 "bute":       (-3.1870, 51.4880, 0, 200, 30, 800, 32),
 "wmc":        (-3.1633, 51.4647, 12, 205, 18, 270, 35),
 "senedd":     (-3.1622, 51.4639, 8, 220, 20, 230, 35),
 "pierhead":   (-3.1634, 51.4636, 12, 195, 15, 150, 35),
 "norwegian":  (-3.1619, 51.4614, 5, 235, 16, 110, 35),
 "barrage":    (-3.1660, 51.4480, 0, 150, 26, 1300, 32),
 "roath":      (-3.1750, 51.5067, 8, 200, 18, 230, 32),
 "llandaff":   (-3.2178, 51.4957, 16, 245, 18, 230, 35),
 "sophia":     (-3.1917, 51.4870, 5, 200, 30, 430, 35),
}

def look(scene, samples=48, res=(1600, 900), threads=4):
    s = scene; addon_utils.enable("cycles", default_set=True)
    s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 5; s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = res; s.render.threads_mode = "FIXED"; s.render.threads = threads
    s.view_settings.view_transform = "AgX"; s.render.image_settings.file_format = "PNG"
    s.unit_settings.system = "METRIC"

def lighting(scene):
    w = bpy.data.worlds.new("Cardiff sky"); scene.world = w
    if not w.use_nodes: w.use_nodes = True
    nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    geo = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = (.78, .85, .93, 1)
    ramp.color_ramp.elements[1].position = .55; ramp.color_ramp.elements[1].color = (.20, .40, .78, 1)
    nt.links.new(geo.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = .85
    l = bpy.data.lights.new("Sun", "SUN"); l.energy = 4.0; l.angle = .012; l.color = (1, .93, .82)
    o = bpy.data.objects.new("Sun", l); scene.collection.objects.link(o)
    d = Vector((math.sin(math.radians(215)) * .8, math.cos(math.radians(215)) * .8, .72))   # afternoon sun, south-west
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

def build(only=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.name = "Cardiff"; look(s); lighting(s)
    mods = [f"{ROOT}/city/{c}.py" for c in CITY] + sorted(f for f in glob.glob(f"{ROOT}/landmarks/*.py") if not os.path.basename(f).startswith("_"))
    bad = []
    for f in mods:
        n = os.path.basename(f)[:-3]
        if only and n not in only: continue
        t = time.time(); k = len(bpy.data.objects); col = new_collection(n)
        try: load(f).build(col)
        except Exception: traceback.print_exc(); bad.append(n)
        tris = sum(len(o.data.loops) - 2 * len(o.data.polygons) for o in col.all_objects if o.type == "MESH")
        print(f"MODULE {n:14s} {len(bpy.data.objects)-k:4d} objects {tris:9,d} tris {time.time()-t:5.0f}s", flush=True)
    cams = new_collection("cameras")
    for n, (lo, la, h, az, el, dist, lens) in VIEWS.items():
        x, y = map(float, ll2xy(lo, la)); c = camera((x, y, ground_z(x, y) + h), az, el, dist, lens, "cam_" + n)
        s.collection.objects.unlink(c); cams.objects.link(c)
    s.camera = bpy.data.objects["cam_overview"]
    tx = bpy.data.texts.new("README"); tx.write("Cardiff in Blender. Built by blender/assemble.py.\nMap data (c) OpenStreetMap contributors (ODbL) via Overture Maps Foundation. Elevation: Mapzen/AWS Terrain Tiles.\n1 unit = 1 m, +Y north, origin lon -3.1780 lat 51.4770.\n")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print(f"SAVED {BLEND} {os.path.getsize(BLEND)/1e6:.0f} MB; failed: {bad or 'none'}")
    return bad

def render(names, samples, res, prefix=""):
    bpy.ops.wm.open_mainfile(filepath=BLEND); s = bpy.context.scene; look(s, samples, res)
    for n in names:
        t = time.time(); s.camera = bpy.data.objects["cam_" + n]; s.render.filepath = f"{ROOT}/renders/{prefix}{n}.png"
        bpy.ops.render.render(write_still=True); print(f"RENDERED {n} {time.time()-t:.0f}s", flush=True)

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--render"); a.add_argument("--only"); a.add_argument("--samples", type=int, default=64); a.add_argument("--res", default="1600x900"); a.add_argument("--prefix", default="")
    a = a.parse_args()
    if a.render: render(list(VIEWS) if a.render == "all" else a.render.split(","), a.samples, tuple(map(int, a.res.split("x"))), a.prefix)
    else: sys.exit(bool(build(a.only and a.only.split(","))))
