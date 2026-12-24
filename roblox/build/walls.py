"""Step 2a: the repeating wall pictures (4 window bays wide, 4 rows high: two upper floors, ground floor, plain wall), photographed from
small walls built with the Blender model's own window, brick and shopfront code.   walls.py [name ...]"""
from photo import *
import buildings as B, shapely
MI = B.MI; W = lambda *n: [MI[k] for k in n]
def emit(E, col):
    for o in list(col.objects): bpy.data.objects.remove(o)
    B.meshes(E, col)
def cells(E, x0, z0, w, h, n, ww, wh, sill, wall, glass, frame, trim, split="h", arch=False, panes=2, dep=.14, lintel=True):
    """n equal bays with a set-back window each"""
    k = np.arange(-1, n+1); o = np.column_stack([np.full(len(k), x0), np.zeros(len(k))]); d = np.tile([1., 0.], (len(k), 1)); a = (k+.5)*w-ww/2
    E.cells(o, d, k*w, (k+1)*w, z0, z0+h, a, a+ww, z0+sill, z0+sill+wh, dep, wall, glass, frame, 0, panes=panes, split=split)
    if lintel: E.bar(o, d, a-.1, a+ww+.1, np.full(len(k), z0+sill-.14), z0+sill, .09, trim, 0); E.bar(o, d, a-.12, a+ww+.12, np.full(len(k), z0+sill+wh), z0+sill+wh+.22, .05, trim, 0)
one = lambda *v: [np.array([float(q)]) for q in v]
def plain(E, z0, h, w, m): E.wall(np.array([[-w, 0.]]), np.array([[5*w, 0.]]), z0, z0+h, m, 0)
def strip(E, z0, z1, out, w, m): E.bar(np.array([[-w, 0.]]), np.array([[1., 0.]]), *one(0, 6*w, z0, z1, out), m, 0, under=True)
def sash(E, wall, trim, w=2.7, h=3.2):
    G, F = MI["window"], MI["bl_frame"]
    cells(E, 0, 0, w, h, 4, 1.12, 1.8, .72, wall, G, F, trim); cells(E, 0, h, w, h, 4, 1.05, 1.62, .78, wall, G, F, trim); strip(E, h-.1, h+.06, .06, w, trim)
    for k in range(-1, 5):                                                    # ground floor: door, window, door, window
        o, d = np.array([[k*w, 0.]]), np.array([[1., 0.]]); z = 2*h
        if k % 2 == 0: E.cells(o, d, *one(0, w, z, z+h, w/2-.5, w/2+.5, z, z+2.35, .3), wall, MI[["bl_door1", "bl_door2", "bl_door4", "bl_door3"][k//2 % 4]], F, 0, panes=0); E.stuck(o-np.array([[0, -.28]]), d, *one(w/2-.38, w/2+.38, z+1.98, z+2.26), G, None, 0); E.bar(o, d, *one(w/2-.66, w/2+.66, z+2.35, z+2.6, .1), trim, 0); [E.bar(o, d, *one(w/2+a, w/2+a+.16, z, z+2.35, .05), trim, 0) for a in (-.66, .5)]
        else: E.cells(o, d, *one(0, w, z, z+h, w/2-.8, w/2+.8, z+.72, z+2.5, .14), wall, G, F, 0, panes=2, split="v"); E.bar(o, d, *one(w/2-.9, w/2+.9, z+.58, z+.72, .09), trim, 0); E.bar(o, d, *one(w/2-.95, w/2+.95, z+2.5, z+2.74, .05), trim, 0)
    plain(E, 3*h, h, w, wall); return w*4, h*4
def modern(E, wall, trim, frame="bl_frame_dark", w=3.0, h=3.0, balc=True, panel=None):
    G, F = MI["window"], MI[frame]; cells(E, 0, 0, w, h, 4, 1.7, 1.6, .75, wall, G, F, trim, "v", lintel=False); cells(E, 0, h, w, h, 4, 1.7, 1.6, .75, wall, G, F, trim, "v", lintel=False)
    if panel:
        for z in (0, h):
            for k in range(-1, 5): E.bar(np.array([[k*w, 0.]]), np.array([[1., 0.]]), *one(w/2+.95, w/2+1.35, z+.1, z+h-.12, .02), MI[panel], 0)
    for z in (h, 2*h): strip(E, z-.12, z+.06, .03, w, trim)
    cells(E, 0, 2*h, w, h, 4, 2.2, 2.35, .12, wall, G, F, trim, "v", lintel=False); plain(E, 3*h, h, w, wall); return w*4, h*4
def ribbon(E, wall, glass, w=3.2, h=3.5):
    F = MI["bl_frame_grey"]
    for r, (sill, wh) in enumerate(((.95, 1.75), (.95, 1.75), (.35, 2.6))):
        z = r*h; plain(E, z, sill, w, wall); plain(E, z+sill+wh, h-sill-wh, w, wall)
        for k in range(-2, 10): o = np.array([[k*w/2, .16]]); d = np.array([[1., 0.]]); E.wall(o, o+d*w/2, z+sill, z+sill+wh, MI[glass], 0); E.bar(o, d, *one(-.03, .03, z+sill, z+sill+wh, .06), F, 0); E.bar(o, d, *one(0, w/2, z+sill+wh*.4, z+sill+wh*.4+.05, .04), F, 0)
        E.quad(*[np.array([p]) for p in ((-w, 0, z+sill), (5*w, 0, z+sill), (5*w, .16, z+sill), (-w, .16, z+sill))], wall, 0)
    plain(E, 3*h, h, w, wall); return w*4, h*4
def curtain(E, w=3.2, h=3.7):
    for r in range(3):
        z = r*h
        for k in range(-2, 10): o = np.array([[k*w/2, .05]]); d = np.array([[1., 0.]]); E.wall(o, o+d*w/2, z+(.8 if r < 2 else .15), z+h, MI[("bl_glz1", "bl_glz2", "bl_glz1", "bl_glz3")[(k*7+r*3) % 4]], 0); E.wall(o, o+d*w/2, z, z+(.8 if r < 2 else .15), MI["bl_clad3"], 0); E.bar(o, d, *one(-.035, .035, z, z+h, .13), MI["bl_clad1"], 0)
        for a in (0, .8): strip(E, z+a-.04, z+a+.04, .06, w, MI["bl_clad1"])
    for k in range(-2, 10): E.wall(np.array([[k*w/2, .02]]), np.array([[k*w/2+w/2-.02, .02]]), 3*h, 4*h, MI["bl_clad2"], 0)
    plain(E, 3*h, h, w, MI["bl_clad3"]); return w*4, h*4
def deck(E, w=3.75, h=2.9):
    m = MI["bl_conc1"]
    for r in range(3): z = r*h; plain(E, z-.3, 1.45, w, m); E.wall(np.array([[-w, 1.2]]), np.array([[5*w, 1.2]]), z+1.0, z+h, MI["bl_void"], 0); [E.bar(np.array([[k*w, 0.]]), np.array([[1., 0.]]), *one(-.2, .2, z, z+h, .03), MI["bl_conc2"], 0) for k in (0, 2, 4)]
    plain(E, 3*h-.3, h+.3, w, m); return w*4, h*4
def shed(E, w=5., h=4.):
    m, F, G = MI["bl_shed1"], MI["bl_frame_dark"], MI["bl_shopglass"]; plain(E, 0, 4*h, w, m)
    for k in range(-1, 5):
        o, d = np.array([[k*w, 0.]]), np.array([[1., 0.]])
        E.stuck(o, d, *one(.6, w-.6, 1.8, 2.9), G, F, 0, .1); E.stuck(o, d, *one(.6, w-.6, h+1.8, h+2.9), G, F, 0, .1)
        if k % 2 == 0: E.stuck(o, d, *one(.6, w-.6, 2*h, 2*h+3.4), MI["bl_clad2"], MI["bl_clad3"], 0, .15)
        else: E.stuck(o, d, *one(.5, 2.6, 2*h+.9, 2*h+2.5), G, F, 0, .1); E.stuck(o, d, *one(3.3, 4.3, 2*h, 2*h+2.2), MI["bl_door1"], F, 0, .1)
    return w*4, h*4
def window(E):
    """single windows used on backs and gables: sash, wide casement, garage door, church lancet"""
    F, G = MI["bl_frame"], MI["window"]; d = np.array([[1., 0.]])
    for k, (mw, mg, sp, pn) in enumerate((("bl_stone", G, "h", 2), ("bl_frame", G, "v", 2), ("bl_frame", MI["bl_garage"], "h", 0), ("bl_stone", MI["glass_dark"], "v", 2))): E.cells(np.array([[k*1., 0.]]), d, *one(0, 1, 0, 4, .07, .93, .08, 3.92, .07), MI[mw], mg, F, 0, panes=pn, split=sp)
    return 4., 4.
DEF = {"s_red": (sash, MI["bl_red2"], MI["bl_stone"]), "s_brown": (sash, MI["bl_brown1"], MI["bl_conc1"]), "s_buff": (sash, MI["bl_buff1"], MI["bl_stone"]), "s_stone": (sash, MI["bl_port"], MI["bl_stone"]), "s_pen": (sash, MI["bl_pen1"], MI["bl_stone"]), "s_white": (sash, MI["bl_white1"], MI["bl_paint"]),
 "m_red": (modern, MI["bl_red3"], MI["bl_conc1"]), "m_buff": (modern, MI["bl_buff3"], MI["bl_port"]), "m_white": (modern, MI["bl_white2"], MI["bl_clad2"]), "m_clad": (modern, MI["bl_clad1"], MI["bl_clad2"], "bl_frame_dark", 3., 3., True, "bl_clad3"), "m_conc": (modern, MI["bl_conc1"], MI["bl_conc2"], "bl_frame_grey"),
 "ribbon": (ribbon, MI["bl_conc1"], "bl_glz2"), "ribbon2": (ribbon, MI["bl_red3"], "bl_glz4"), "curtain": (curtain,), "deck": (deck,), "shed": (shed,), "window": (window,)}
if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); s = scene(8, 2, False); cam = camera(s); col = bpy.data.collections.new("w"); s.collection.children.link(col); os.makedirs(f"{WORK}/walls", exist_ok=True)
    for n in sys.argv[1:] or DEF:
        f, *a = DEF[n]; E = B.Emit(); w, h = f(E, *a); emit(E, col); c, A = shoot(s, cam, (w/2, 0, h/2), (1., 0.), w, h, 1024, 1024, 4., 5., f"{WORK}/walls/{n}.exr"); np.save(f"{WORK}/walls/{n}.npy", srgb8(c*np.minimum(1, A[..., None])+.03*(1-A[..., None]))); print(n, w, h, flush=True)
