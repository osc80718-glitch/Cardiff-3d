"""Procedural, real-scale surface detail for the shared palette. No image files.
Works in world metres on any face: U runs horizontally along the surface, V up the wall or up the roof slope."""
KIND = {}
def _k(kind,*names):
    for n in names: KIND[n]=kind
_k("brick","brick_red","brick_brown","brick_buff"); _k("rubble","pennant","limestone_old"); _k("ashlar","portland","bath","terracotta")
_k("slate","slate","slate_purple","tile_red"); _k("render","render_white","render_cream","render_grey","concrete","concrete_dark","roof_flat")
_k("asphalt","asphalt","asphalt_light","ballast"); _k("slabs","paving","paving_dark"); _k("ground","grass","grass_dark","wood_ground","earth","sand","mud","urban","garden","path","pitch")
_k("water","water_bay","water_sea","water_river"); _k("glass","glass","glass_dark","window"); _k("ribs","roof_metal","lead","copper_green"); _k("boards","cedar","wood_dark","white_wood")
_k("leaf","leaf","leaf_dark","leaf_light")

def surf_uv():
    """node group -> UV (metres along the surface, metres up it)"""
    import bpy
    g=bpy.data.node_groups.get("SurfUV")
    if g: return g
    g=bpy.data.node_groups.new("SurfUV","ShaderNodeTree"); g.interface.new_socket("UV",in_out="OUTPUT",socket_type="NodeSocketVector")
    N=g.nodes; L=g.links; out=N.new("NodeGroupOutput"); geo=N.new("ShaderNodeNewGeometry")
    def vm(op,a,b=None):
        n=N.new("ShaderNodeVectorMath"); n.operation=op
        for i,s in enumerate((a,b)):
            if s is None: continue
            if isinstance(s,tuple): n.inputs[i].default_value=s
            else: L.new(s,n.inputs[i])
        return n
    # a tiny X bias keeps the tangent defined on horizontal faces
    nb=vm("ADD",geo.outputs["True Normal"],(0,-1e-4,0)).outputs[0]
    T=vm("NORMALIZE",vm("CROSS_PRODUCT",(0,0,1),nb).outputs[0]).outputs[0]; B=vm("CROSS_PRODUCT",geo.outputs["True Normal"],T).outputs[0]
    u=vm("DOT_PRODUCT",geo.outputs["Position"],T).outputs["Value"]; v=vm("DOT_PRODUCT",geo.outputs["Position"],B).outputs["Value"]
    c=N.new("ShaderNodeCombineXYZ"); L.new(u,c.inputs[0]); L.new(v,c.inputs[1]); L.new(c.outputs[0],out.inputs[0]); return g

def texture(m,kind,rgb,rough):
    """rgb = linear base colour; adds colour variation, joints and bump to material m"""
    if not kind: return
    nt=m.node_tree; N=nt.nodes; L=nt.links; b=next(n for n in N if n.type=="BSDF_PRINCIPLED")
    geo=N.new("ShaderNodeNewGeometry"); P=geo.outputs["Position"]
    def uv():
        n=N.new("ShaderNodeGroup"); n.node_tree=surf_uv(); return n.outputs[0]
    def scaled(v,s):
        n=N.new("ShaderNodeVectorMath"); n.operation="MULTIPLY"; n.inputs[1].default_value=s; L.new(v,n.inputs[0]); return n.outputs[0]
    def noise(v,scale,detail=4,ro=.55):
        n=N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value=scale; n.inputs["Detail"].default_value=detail; n.inputs["Roughness"].default_value=ro; L.new(v,n.inputs["Vector"]); return n.outputs[0]
    def rng(f,a,c,lo=.3,hi=.7):
        n=N.new("ShaderNodeMapRange"); n.inputs[1].default_value=lo; n.inputs[2].default_value=hi; n.inputs[3].default_value=a; n.inputs[4].default_value=c; L.new(f,n.inputs[0]); return n.outputs[0]
    def math_(op,a,c):
        n=N.new("ShaderNodeMath"); n.operation=op
        for i,s in enumerate((a,c)):
            if isinstance(s,(int,float)): n.inputs[i].default_value=s
            else: L.new(s,n.inputs[i])
        return n.outputs[0]
    def tone(col,val):                      # multiply a colour by a value
        n=N.new("ShaderNodeVectorMath"); n.operation="SCALE"; L.new(col,n.inputs[0]); L.new(val,n.inputs["Scale"]); return n.outputs[0]
    def mix(f,a,c):
        n=N.new("ShaderNodeMix"); n.data_type="RGBA"; ins=[i for i in n.inputs if i.type=="RGBA"]; L.new(f,n.inputs[0])
        for s,i in zip((a,c),ins):
            if isinstance(s,tuple): i.default_value=(*s[:3],1)
            else: L.new(s,i)
        return next(o for o in n.outputs if o.type=="RGBA")
    def bump(h,strength,dist):
        n=N.new("ShaderNodeBump"); n.inputs["Strength"].default_value=strength; n.inputs["Distance"].default_value=dist; L.new(h,n.inputs["Height"]); L.new(n.outputs[0],b.inputs["Normal"])
    def bricks(w,h,mortar,c1,c2,cm,off=.5):
        n=N.new("ShaderNodeTexBrick"); L.new(uv(),n.inputs["Vector"]); n.offset=off
        for k,v in(("Color1",c1),("Color2",c2),("Mortar",cm)): n.inputs[k].default_value=(*v,1)
        for k,v in(("Scale",1),("Mortar Size",mortar),("Mortar Smooth",.2),("Brick Width",w),("Row Height",h)): n.inputs[k].default_value=v
        return n.outputs["Color"],n.outputs[1]
    sh=lambda f,t=(1,1,1):tuple(max(0,min(1,c*f*k)) for c,k in zip(rgb,t))
    base=N.new("ShaderNodeRGB"); base.outputs[0].default_value=(*rgb,1); C=base.outputs[0]
    big=noise(P,.11,3)                      # patches ~9 m: neighbouring houses differ
    streak=noise(scaled(P,(1.3,1.3,.12)),1.0,5)   # rain streaks down walls
    if kind=="brick":
        C,j=bricks(.225,.075,.006,sh(1.12,(1,.96,.92)),sh(.80),(.42,.38,.33)); C=tone(tone(C,rng(big,.72,1.22)),rng(streak,.82,1.1)); bump(j,.35,.006)
    elif kind=="ashlar":
        C,j=bricks(.9,.38,.006,sh(1.04),sh(.93,(1,.99,.96)),sh(.62)); C=tone(tone(C,rng(big,.9,1.06)),rng(streak,.80,1.06)); bump(j,.3,.008)
    elif kind=="rubble":
        C,j=bricks(.46,.21,.012,sh(1.2,(1,.96,.9)),sh(.68),sh(.62,(1,.95,.88)),.37); C=tone(tone(C,rng(noise(P,2.6,5),.75,1.22)),rng(streak,.78,1.1)); bump(noise(P,5,5),.45,.03)
    elif kind=="slate":
        C,j=bricks(.26,.21,.007,sh(1.22),sh(.74,(1,1,1.04)),sh(.35)); C=tone(C,rng(big,.72,1.2)); C=mix(rng(noise(P,.8,6,.65),0,.45,.52,.8),C,(.105,.11,.055)); bump(j,.4,.008)
    elif kind=="render":
        C=tone(tone(C,rng(big,.86,1.08)),rng(streak,.74,1.06)); bump(noise(P,14,3),.12,.01)
    elif kind=="asphalt":
        C=tone(tone(C,rng(noise(P,.35,5),.72,1.25)),rng(noise(P,22,2),.82,1.18)); bump(noise(P,30,2),.25,.01)
    elif kind=="slabs":
        C,j=bricks(.6,.45,.007,sh(1.08),sh(.88),sh(.5)); C=tone(C,rng(noise(P,.3,5),.78,1.12)); bump(j,.2,.005)
    elif kind=="pavers":     # long granite planks in mixed pink-buff and grey
        C,j=bricks(1.2,.4,.006,sh(1.16,(1.10,1,.90)),sh(.70,(.94,1,1.06)),sh(.42),.37); C=tone(tone(C,rng(noise(P,.22,4),.86,1.12)),rng(noise(P,3.0,3),.9,1.08)); bump(j,.2,.004)
    elif kind=="ground":
        C=tone(tone(C,rng(noise(P,.035,5),.70,1.25)),rng(noise(P,1.7,6,.7),.72,1.25)); C=mix(rng(noise(P,.09,4),0,.35,.5,.75),C,sh(1.15,(1.35,1.05,.75))); C=tone(C,rng(noise(P,42,3,.75),.62,1.42)); bump(math_("ADD",noise(P,5,5,.7),math_("MULTIPLY",noise(P,60,2,.7),.35)),.6,.06)      # blades and crumbs close up
    elif kind=="water":
        C=tone(C,rng(noise(P,.006,4),.75,1.35)); f=1.6 if "sea" in m.name else 1.0
        h=math_("ADD",noise(scaled(P,(1,.55,1)),.35/f,5,.6),math_("MULTIPLY",noise(P,1.9,3),.25)); bump(h,.22*f,.35); b.inputs["IOR"].default_value=1.33
    elif kind=="glass":
        r=geo.outputs["Random Per Island"]; w=N.new("ShaderNodeTexWhiteNoise"); w.noise_dimensions="1D"; L.new(r,w.inputs["W"])   # one value per pane
        C=mix(rng(r,0,.45,.72,.95),tone(C,rng(w.outputs[0],.55,1.5,0,1)),(.42,.39,.33)); bump(noise(P,.5,2),.03,.05)      # some panes show blinds/curtains
    elif kind=="ribs":
        t=N.new("ShaderNodeTexWave"); t.wave_type="BANDS"; t.bands_direction="X"; t.inputs["Scale"].default_value=.7; L.new(uv(),t.inputs["Vector"]); bump(t.outputs[1],.35,.03)
        C=tone(tone(C,rng(big,.82,1.12)),rng(noise(P,.9,6),.8,1.12))
    elif kind=="boards":
        C,j=bricks(3.6,.15,.006,sh(1.12),sh(.84),sh(.45)); C=tone(C,rng(noise(P,1.2,5),.82,1.12)); bump(j,.4,.01)
    elif kind=="leaf":
        o=N.new("ShaderNodeObjectInfo"); C=tone(tone(C,rng(noise(P,.05,2),.72,1.3)),rng(noise(P,2.4,4,.7),.55,1.45)); C=mix(rng(o.outputs["Random"],0,.3,0,1),C,sh(1.25,(1.35,1.05,.6))); bump(noise(P,3.5,4,.8),.9,.25)
    else:  # plain: light weathering
        C=tone(C,rng(noise(P,.8,4),.9,1.08))
    L.new(C,b.inputs["Base Color"])
    if kind not in("water","glass"): L.new(rng(noise(P,1.1,4),max(.05,rough-.12),min(1,rough+.08)),b.inputs["Roughness"])
