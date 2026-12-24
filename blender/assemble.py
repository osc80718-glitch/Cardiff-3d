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
CITY = ["ground", "roads", "buildings", "tanks", "trees", "horizon"]
# name: (lon, lat, height above ground aimed at, camera bearing from target, elevation, distance, lens)
# Landmarks and ranges follow index.html; positions are corrected to the surveyed footprints.
VIEWS = {
 "overview":   (-3.1720, 51.4690, 0, 168, 11, 3500, 30),
 "castle":     (-3.1816, 51.4821, 10, 205, 26, 330, 35),
 "stadium":    (-3.1826, 51.4782, 15, 235, 27, 480, 35),
 "cityhall":   (-3.1787, 51.4853, 15, 200, 20, 260, 35),
 "museum":     (-3.1776, 51.4859, 10, 165, 22, 240, 35),
 "market":     (-3.1787, 51.4802, 10, 250, 34, 230, 35),
 "stdavids":   (-3.1752, 51.4795, 10, 200, 35, 430, 35),
 "station":    (-3.1789, 51.4757, 8, 150, 24, 300, 35),
 "bute":       (-3.1870, 51.4880, 0, 200, 30, 800, 32),
 "wmc":        (-3.1633, 51.4647, 10, 238, 13, 210, 30),
 "senedd":     (-3.1622, 51.4639, 8, 220, 20, 230, 35),
 "pierhead":   (-3.1634, 51.4636, 12, 195, 15, 150, 35),
 "norwegian":  (-3.1619, 51.4614, 5, 235, 16, 110, 35),
 "barrage":    (-3.1660, 51.4480, 0, 150, 26, 1300, 32),
 "roath":      (-3.1750, 51.5067, 8, 200, 18, 230, 32),
 "llandaff":   (-3.2178, 51.4957, 16, 245, 18, 230, 35),
 "sophia":     (-3.1917, 51.4870, 5, 200, 30, 430, 35),
 # from the street
 "street_museum": (-3.177279, 51.485701, 6, 135.0, -6.15, 38.4, 16),
 "street_st_mary": (-3.178894, 51.479355, 9, 152.3, -3.20, 138.0, 24),
 "street_queen": (-3.178000, 51.481773, 8, 78.7, -3.06, 127.7, 24),
 "street_keep": (-3.181779, 51.482519, 5, 142.3, 7.18, 56.0, 24),
 "street_promenade": (-3.174899, 51.506575, 2.2, 265.9, 0.08, 63.7, 26),
 "street_roses": (-3.175653, 51.504551, 0.9, 220.1, 4.47, 26.0, 28),
}

def look(scene, samples=48, res=(1600, 900), threads=4):
    s = scene; addon_utils.enable("cycles", default_set=True)
    s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 5; s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = res; s.render.threads_mode = "FIXED"; s.render.threads = threads
    s.view_settings.view_transform = "AgX"; s.view_settings.exposure = .45; s.view_settings.look = "AgX - Medium High Contrast"; s.render.image_settings.file_format = "PNG"
    s.unit_settings.system = "METRIC"

def lighting(scene):
    w = bpy.data.worlds.new("Cardiff sky"); scene.world = w
    if not w.use_nodes: w.use_nodes = True
    nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    N, L = nt.nodes, nt.links; co = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(co.outputs["Generated"], sep.inputs[0])
    def math_(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.elements[0].position = 0; cr.elements[0].color = (.60, .72, .86, 1); cr.elements[1].position = .7; cr.elements[1].color = (.075, .19, .52, 1)
    e = cr.elements.new(.10); e.color = (.40, .57, .83, 1); e = cr.elements.new(.30); e.color = (.19, .36, .71, 1); L.new(sep.outputs["Z"], ramp.inputs[0])
    # fair-weather clouds on a flat ceiling: direction / (height + a little), thinning into haze at the horizon
    h = math_("ADD", math_("MAXIMUM", sep.outputs["Z"], 0.0), .10); cx = N.new("ShaderNodeCombineXYZ"); L.new(math_("DIVIDE", sep.outputs["X"], h), cx.inputs[0]); L.new(math_("DIVIDE", sep.outputs["Y"], h), cx.inputs[1]); cx.inputs[2].default_value = 3.7
    no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .62; no.inputs["Detail"].default_value = 9; no.inputs["Roughness"].default_value = .56; no.inputs["Distortion"].default_value = .25; L.new(cx.outputs[0], no.inputs["Vector"])
    cv = N.new("ShaderNodeMapRange"); cv.interpolation_type = "SMOOTHSTEP"; cv.inputs["From Min"].default_value = .50; cv.inputs["From Max"].default_value = .68; L.new(no.outputs[0], cv.inputs[0])
    fade = N.new("ShaderNodeMapRange"); fade.inputs["From Min"].default_value = .0; fade.inputs["From Max"].default_value = .12; L.new(sep.outputs["Z"], fade.inputs[0]); amt = math_("MULTIPLY", math_("MULTIPLY", cv.outputs[0], fade.outputs[0]), .88)
    sh = N.new("ShaderNodeValToRGB"); sh.color_ramp.elements[0].position = .52; sh.color_ramp.elements[0].color = (.95, .96, .98, 1); sh.color_ramp.elements[1].position = .80; sh.color_ramp.elements[1].color = (.60, .64, .71, 1); L.new(no.outputs[0], sh.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(amt, mx.inputs[0]); q = [i for i in mx.inputs if i.type == "RGBA"]; L.new(ramp.outputs[0], q[0]); L.new(sh.outputs[0], q[1]); L.new([o for o in mx.outputs if o.type == "RGBA"][0], bg.inputs[0])
    bg.inputs[1].default_value = .95
    l = bpy.data.lights.new("Sun", "SUN"); l.energy = 4.0; l.angle = .012; l.color = (1, .93, .82)
    o = bpy.data.objects.new("Sun", l); scene.collection.objects.link(o)
    d = Vector((math.sin(math.radians(215)) * .8, math.cos(math.radians(215)) * .8, .72))   # afternoon sun, south-west
    o.rotation_euler = d.to_track_quat("Z", "Y").to_euler()

def step_aside(s, r=9.0):
    """nobody stands right in front of a street camera"""
    import numpy as np; bpy.context.view_layer.update()
    C = np.array([o.matrix_world.translation[:] for o in s.collection.all_objects if o.type == "CAMERA"]); K = ("man", "man_coat", "woman", "woman_coat", "student", "standing", "child"); n = 0
    try: K = tuple(sys.modules["trees"].PEOPLE)
    except (KeyError, AttributeError): pass
    for o in s.collection.all_objects:
        if o.type != "MESH" or not o.modifiers or not o.name.split(".")[0].endswith(tuple("_" + k for k in K)): continue
        me = o.data; v = np.empty(len(me.vertices) * 3, "f4"); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
        near = (np.linalg.norm(v[:, None, :] - C[None], axis=2) < r).any(1)
        if near.any():
            import bmesh; b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in np.flatnonzero(near)], context="VERTS"); b.to_mesh(me); b.free(); n += int(near.sum())
    print("moved out of the cameras' way:", n)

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
        c.data.clip_end = 60000; s.collection.objects.unlink(c); cams.objects.link(c)
    step_aside(s)
    s.camera = bpy.data.objects["cam_overview"]
    if "horizon" in bpy.data.collections: load(f"{ROOT}/city/horizon.py").haze(s)
    tx = bpy.data.texts.new("README"); tx.write("Cardiff in Blender. Built by blender/assemble.py.\nMap data (c) OpenStreetMap contributors (ODbL) via Overture Maps Foundation. Elevation: Mapzen/AWS Terrain Tiles; ground, heights and trees: Welsh Government LiDAR 2020-23 (Open Government Licence v3).\nTree check: High Resolution Canopy Height Maps by WRI and Meta (CC BY 4.0, imagery (c) 2016 Maxar).\nSurroundings and grass: contains modified Copernicus Sentinel data 2023.\n1 unit = 1 m, +Y north, origin lon -3.1780 lat 51.4770.\n")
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
