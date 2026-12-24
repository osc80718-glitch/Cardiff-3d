"""Straight-on pictures of the detailed Blender models, used as wall textures. Colour and soft contact shadows only: Roblox adds its own sun."""
from core import *
import time, bpy, addon_utils, OpenEXR
from mathutils import Matrix, Vector
def scene(samples=24, threads=4, keep=True):
    s = bpy.context.scene; addon_utils.enable("cycles", default_set=True); s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = samples; s.cycles.use_denoising = False; s.cycles.max_bounces = 3; s.cycles.diffuse_bounces = 1; s.render.threads_mode = "FIXED"; s.render.threads = threads
    s.render.use_persistent_data = keep; s.render.film_transparent = True; s.view_settings.view_transform = "Standard"; s.render.resolution_percentage = 100; s.cycles.pixel_filter_type = "BOX" if False else "BLACKMAN_HARRIS"
    f = s.render.image_settings
    try: f.media_type = "MULTI_LAYER_IMAGE"
    except Exception: pass
    f.file_format = "OPEN_EXR_MULTILAYER"; f.color_depth = "16"; v = s.view_layers[0]
    for p in ("use_pass_diffuse_color", "use_pass_glossy_color", "use_pass_glossy_direct", "use_pass_glossy_indirect", "use_pass_ambient_occlusion", "use_pass_emit", "use_pass_transmission_color"): setattr(v, p, True)
    w = bpy.data.worlds.new("photo"); s.world = w; w.light_settings.distance = 1.6; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); N, L = nt.nodes, nt.links
    # what windows mirror: pale sky above, dim street below
    co = N.new("ShaderNodeTexCoord"); se = N.new("ShaderNodeSeparateXYZ"); r = N.new("ShaderNodeValToRGB"); m = N.new("ShaderNodeMapRange"); m.inputs[1].default_value = -.5; m.inputs[2].default_value = .7; L.new(co.outputs["Generated"], se.inputs[0]); L.new(se.outputs[2], m.inputs[0]); L.new(m.outputs[0], r.inputs[0])
    e = r.color_ramp.elements; e[0].position = .30; e[0].color = (.05, .055, .06, 1); e[1].position = 1; e[1].color = (.30, .46, .72, 1); q = e.new(.46); q.color = (.16, .17, .18, 1); q = e.new(.55); q.color = (.62, .70, .80, 1); b = N.new("ShaderNodeBackground"); o = N.new("ShaderNodeOutputWorld"); L.new(r.outputs[0], b.inputs[0]); L.new(b.outputs[0], o.inputs[0]); return s
def camera(s):
    c = bpy.data.cameras.new("photo"); c.type = "ORTHO"; o = bpy.data.objects.new("photo", c); s.collection.objects.link(o); s.camera = o; return o
def shoot(s, cam, mid, right, w, h, px, py, back, deep, tmp):
    """picture of a wall w x h metres centred on mid; right = unit vector along it; back = camera distance, deep = how far behind the wall it sees"""
    r = Vector((*right, 0)); n = Vector((right[1], -right[0], 0)); cam.matrix_world = Matrix.Translation(Vector(mid)+n*back) @ Matrix((r, Vector((0, 0, 1)), n)).transposed().to_4x4(); cam.data.clip_start = .02; cam.data.clip_end = back+deep
    s.render.resolution_x, s.render.resolution_y = px, py; a, b = w/px, h/py; s.render.pixel_aspect_x, s.render.pixel_aspect_y = (a/b, 1) if a >= b else (1, b/a); cam.data.sensor_fit = "HORIZONTAL"; cam.data.ortho_scale = w if a >= b else w; s.render.filepath = tmp; bpy.ops.render.render(write_still=True)
    f = tmp if os.path.exists(tmp) else tmp+".exr"; P = {}
    with OpenEXR.File(f, separate_channels=True) as F:
        for q in F.parts: P.update({(k if "." in k else f"{q.header.get('name', '')}.{k}"): np.array(v.pixels, "f4") for k, v in q.channels.items()})
    os.remove(f)
    def ch(*names):
        for k, v in P.items():
            if any(k.endswith(n) for n in names): return v
        raise KeyError(f"{names} not in {list(P)}")
    g = lambda a, b: np.stack([ch(f"{a}.{c}", f"{b}.{c}") for c in "RGB"], -1); A = ch("Combined.A"); al = np.maximum(A, 1e-3)[..., None]
    col = (g("DiffCol", "Diffuse Color")*(.42+.58*np.clip(g("AO", "Ambient Occlusion")/al, 0, 1))+g("GlossCol", "Glossy Color")*(g("GlossDir", "Glossy Direct")+g("GlossInd", "Glossy Indirect"))+g("Emit", "Emission")*.6)/al; return np.clip(col, 0, 4), A
def srgb8(c): c = np.clip(c, 0, 1); return (np.where(c <= .0031308, c*12.92, 1.055*c**(1/2.4)-.055)*255+.5).astype("u1")
