"""The country beyond the modelled city: Vale, valleys and hills, Penarth, the coast and the Bristol Channel, out to about 25 km, so that no view ends at a cut edge.
Real heights (data/far.npz) with an open satellite photo (data/far.jpg) laid over them; needs fetch_far.py. haze() adds the blue of distance to every picture."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
import bpy

SKY = (.57, .69, .82)      # the sky at the horizon in assemble.lighting()

def steps(a, b, first, grow, last):
    """distances from a to b, short steps first"""
    out = [a]; s = first; d = 1 if b>a else -1
    while abs(b-out[-1])>s*1.3: out.append(out[-1]+d*s); s = min(s*grow,last)
    return out+[b]

def material(sea):
    m = bpy.data.materials.new("far_sea" if sea else "far_land"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type=="BSDF_PRINCIPLED")
    im = bpy.data.images.get("far.jpg") or bpy.data.images.load(f"{DATA}/far.jpg"); im.name = "far.jpg"
    if not im.packed_file: im.pack()
    t = N.new("ShaderNodeTexImage"); t.image = im; t.extension = "EXTEND"; h = N.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = .62 if sea else .92; h.inputs["Value"].default_value = .60 if sea else 1.3
    L.new(t.outputs[0],h.inputs["Color"]); L.new(h.outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .22 if sea else 1; b.inputs["Specular IOR Level"].default_value = .5 if sea else .1
    if sea:
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .05; n.inputs["Detail"].default_value = 8; c = N.new("ShaderNodeTexCoord"); u = N.new("ShaderNodeBump"); u.inputs["Strength"].default_value = .25; u.inputs["Distance"].default_value = 1.5
        L.new(c.outputs["Object"],n.inputs["Vector"]); L.new(n.outputs[0],u.inputs["Height"]); L.new(u.outputs[0],b.inputs["Normal"])
    return m

def build(col, crop=None):
    from scipy.ndimage import map_coordinates
    f = np.load(f"{DATA}/far.npz"); Z = f["z"]; W, S, E, N = f["box"]; x0, y0, x1, y1 = bounds_xy()
    lon = lambda x: LON0+x/KX; lat = lambda y: LAT0+y/KY; fx = [(W-LON0)*KX+60,(E-LON0)*KX-60]; fy = [(S-LAT0)*KY+60,(N-LAT0)*KY-60]
    high = lambda x,y: map_coordinates(Z,[(N-lat(y))/(N-S)*Z.shape[0]-.5,(lon(x)-W)/(E-W)*Z.shape[1]-.5],order=1,mode="nearest")
    X = np.array(steps(x0,fx[0],40,1.09,500)[::-1]+list(np.linspace(x0,x1,round((x1-x0)/30)+1)[1:-1])+steps(x1,fx[1],40,1.09,500)); Y = np.array(steps(y0,fy[0],40,1.09,500)[::-1]+list(np.linspace(y0,y1,round((y1-y0)/30)+1)[1:-1])+steps(y1,fy[1],40,1.09,500))
    gx, gy = np.meshgrid(X,Y); cx, cy = np.clip(gx,x0+3,x1-3), np.clip(gy,y0+3,y1-3); d = np.hypot(np.maximum(np.maximum(x0-gx,gx-x1),0),np.maximum(np.maximum(y0-gy,gy-y1),0)); inside = (gx>x0+1)&(gx<x1-1)&(gy>y0+1)&(gy<y1-1)
    w = np.clip(d/600,0,1); w = w*w*(3-2*w); near = np.asarray(ground_z(cx.ravel(),cy.ravel()),float).reshape(gx.shape); far = high(gx,gy); z = near*(1-w)+far*w-.25; z = np.where(inside,z-9,z); z = np.where(z<SEA_Z+.35,np.minimum(z,SEA_Z-1.5),z)      # meets the city's own ground at its edge and dives under it
    ny, nx = gx.shape; i = (np.arange(ny-1)[:,None]*nx+np.arange(nx-1)); q = np.stack([i,i+1,i+nx+1,i+nx],-1).reshape(-1,4); deep = inside.ravel()[q].all(1); q = q[~deep]
    def mesh(name, V, F, sea):
        me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F.tolist()); uv = me.uv_layers.new(name="UVMap"); li = np.empty(len(me.loops),"i4"); me.loops.foreach_get("vertex_index",li); P = V[li]; uv.data.foreach_set("uv",np.column_stack([(lon(P[:,0])-W)/(E-W),(lat(P[:,1])-S)/(N-S)]).ravel().astype("f4"))
        me.materials.append(material(sea)); me.polygons.foreach_set("use_smooth",np.ones(len(me.polygons),bool)); me.update(); o = bpy.data.objects.new(name,me); col.objects.link(o)
    V = np.column_stack([gx.ravel(),gy.ravel(),z.ravel()]); mesh("far_land",V,q,False)
    e = 70; xs, ys = [fx[0],x0-e,x1+e,fx[1]], [fy[0],y0-e,y1+e,fy[1]]; P = np.array([(a,b,SEA_Z-.06) for b in ys for a in xs]); mesh("far_sea",P,np.array([(j*4+k,j*4+k+1,j*4+k+5,j*4+k+4) for j in range(3) for k in range(3) if (j,k)!=(1,1)]),True)

def haze(scene, reach=60000.):
    """blue of distance: mixes the horizon colour in with depth (nothing at 100 m, a tenth at 4 km, half at 25 km: a clear day); the sky is left alone"""
    for l in scene.view_layers: l.use_pass_z = True
    g = bpy.data.node_groups.new("Haze","CompositorNodeTree"); g.interface.new_socket("Image",in_out="OUTPUT",socket_type="NodeSocketColor"); N, L = g.nodes, g.links; r = N.new("CompositorNodeRLayers"); r.scene = scene; o = N.new("NodeGroupOutput")
    def m(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)): n.inputs[i].default_value = v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    d = r.outputs["Depth"]; k = m("SUBTRACT",1.,m("POWER",2.71828,m("MULTIPLY",d,-1/reach))); k = m("MULTIPLY",k,m("LESS_THAN",d,90000.)); x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; c = [s for s in x.inputs if s.type=="RGBA"]; L.new(k,x.inputs[0]); L.new(r.outputs["Image"],c[0]); c[1].default_value = (*SKY,1); L.new([s for s in x.outputs if s.type=="RGBA"][0],o.inputs[0]); scene.compositing_node_group = g; scene.render.use_compositing = True; scene.render.compositor_device = "CPU"
