"""Cardiff Bay Barrage, 1999: the working parts. The embankment, rock armour, lock basins, roads and paths come from the city layers (they are all on the map);
this adds the five sluices, the lock gates, the lifting-bridge girders and barriers, the control building and the quayside railings.
Positions are from OSM; gate, gantry and tower heights are estimates."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cathays as CP
from cathays import *
import bay as BY
D=np.array((.851,-.525)); N_=np.array((.525,.851)); GZ=8.95                      # along the locks towards the sea; across them (= along the road)
LOCKS=[((801.9,-3431.2),(828.4,-3447.6)),((817.0,-3406.9),(843.3,-3423.4)),((829.0,-3377.6),(864.2,-3399.6))]
SLUICES=[(827.1,-3317.5),(834.4,-3305.9),(841.6,-3294.7),(848.9,-3283.2),(855.8,-3271.8)]
def rail(k,a,z,h=1.1,step=2.0,m="bay_steel"):
    """post-and-rail fence along a polyline"""
    a=np.asarray(a,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(a,axis=0).T))]; v=np.linspace(0,s[-1],max(2,int(s[-1]/step)+1)); P=np.column_stack([np.interp(v,s,a[:,0]),np.interp(v,s,a[:,1])])
    for p in P: k.bx(p[0],p[1],z,.07,.07,h,m)
    for p,q in zip(P,P[1:]): [k.beam((*p,z+u),(*q,z+u),.03 if u<h else .04,m,4) for u in(h*.35,h*.68,h)]
def gates(col):
    k=K("barrage_lock_gates",(0,0),0,0); z0,z1=-1.5,GZ+.25
    for a,b in LOCKS:
        a,b=np.array(a),np.array(b)
        for c,s in((a-D*5.2,-1),(b+D*5.2,1)):
            for e in(-1,1):                                                  # two curved leaves meeting in mid-channel
                P=[c+N_*e*5.35*(1-t)+D*s*(2.6*math.sin(t*pi/2)) for t in np.linspace(0,1,9)]; Q=[p-D*s*.7 for p in P]
                for i in range(8):
                    f=Fr(P[i],P[i+1]) if e*s>0 else Fr(P[i+1],P[i]); rbox(k,f,0,f.L,z0,z1,-.18,0,"gate_steel"); [rbox(k,f,0,f.L,z,z+.16,-.5,.12,"gate_steel") for z in(1.4,3.0,4.6,6.2)]; rbox(k,f,0,f.L,z1,z1+.09,-1.0,.15,"bay_steel")
                rail(k,P,z1+.09); rail(k,Q,z1+.09); q=c+N_*e*6.6; k.bx(q[0],q[1],GZ+.1,1.5,1.5,1.25,"concrete",math.atan2(D[1],D[0])); k.bx(q[0],q[1],GZ+1.35,1.1,1.1,.5,"gate_steel",math.atan2(D[1],D[0]))
                q=c+N_*e*8.6-D*s*2; k.frustum(q[0],q[1],GZ,GZ+6.2,.09,.06,"bay_steel",8); k.bx(q[0],q[1],GZ+5.4,.5,.3,1.0,"black_metal",math.atan2(D[1],D[0])); k.bx(q[0],q[1]-.17,GZ+6.0,.2,.06,.2,"sig_red")
    k.finish(col)
def bridges(col):
    """lifting spans that carry the road over each lock"""
    k=K("barrage_bridges",(0,0),0,0); a=math.atan2(N_[1],N_[0])
    for c in((776.1,-3417.0),(791.3,-3392.9),(807.7,-3366.4)):
        c=np.array(c)
        for s in(-1,1):
            f=Fr(c+D*s*5.0-N_*8.3,c+D*s*5.0+N_*8.3); G=Polygon([(0,GZ-.7),(16.6,GZ-.7),(16.6,GZ+.9),(13,GZ+1.55),(3.6,GZ+1.55),(0,GZ+.9)]); rel(k,f,G,-.16,.16,"gate_steel",back=True); [rbox(k,f,x-.05,x+.05,GZ-.6,GZ+1.35,-.24,.24,"gate_steel") for x in np.arange(1.2,16,1.6)]
        for s in(-1,1):                                                      # barriers standing open, wig-wag lights
            for e in(-1,1): q=c+N_*s*10.5+D*e*4.4; k.bx(q[0],q[1],GZ+.2,.5,.4,1.05,"concrete",a); [k.beam((*(q-D*e*.04*i),GZ+1.1+i*.75),(*(q-D*e*.04*(i+1)),GZ+1.1+(i+1)*.75),.05,"sig_red" if i%2 else "clock_white",6) for i in range(6)]; q=q+N_*s*1.2; k.frustum(q[0],q[1],GZ,GZ+3,.05,.05,"bay_steel",8); k.bx(q[0],q[1],GZ+2.5,.7,.7,.5,"black_metal",a)
    b="gate_mint"                                                             # overhead balance beams with counterweights, pale turquoise in the photographs
    for c in((776.1,-3417.0),(791.3,-3392.9),(807.7,-3366.4)):
        c=np.array(c); P=lambda n,d,z:(*(c+N_*n+D*d),GZ+z)
        for s in(-1,1):
            k.beam(P(-9.4,s*5.2,0),P(-8.0,s*4.9,7.2),.42,b,4); k.beam(P(-6.4,s*5.2,0),P(-7.8,s*4.9,7.2),.36,b,4); k.beam(P(-8.7,s*5.05,3.4),P(-7.1,s*5.05,3.4),.2,b,4); k.beam(P(-14.6,s*4.7,8.3),P(-7.9,s*4.7,7.6),.46,b,4); k.beam(P(-7.9,s*4.7,7.6),P(6.6,s*4.7,7.0),.34,b,4); k.beam(P(6.5,s*4.7,7.0),P(7.2,s*5.0,.6),.08,"bay_steel",6)
        for n in(-7.9,-2.5,2.5,6.5): k.beam(P(n,-4.7,7.6-.04*(n+7.9)),P(n,4.7,7.6-.04*(n+7.9)),.2,b,4)
        k.bx(*P(-14.4,0,0)[:2],GZ+6.9,3.0,10.4,2.3,b,a)
    k.finish(col)
def sluices(col):
    k=K("barrage_sluices",(0,0),0,0); u=np.array((.529,.848)); v=np.array((.848,-.529)); a=math.atan2(u[1],u[0]); top=GZ+.35
    for i,c in enumerate(SLUICES):
        c=np.array(c)
        for s in(-1,1):                                                       # pier heads with hydraulic rams
            q=c+u*s*5.55; k.bx(q[0],q[1],-3,2.3,11.5,top+3,"concrete",a); rel(k,Fr(q+u*.95-v*2.4,q+u*.95+v*2.4),Polygon([(0,top),(4.8,top),(4.8,top+.8)]+[(1.4+3.4*math.cos(t),top+.8+2.7*math.sin(t)) for t in np.linspace(.12,pi/2,9)]+[(0,top+3.5)]),-1.9,0,"housing",back=True); [k.frustum(*(q+v*3.1+u*w),top-.5,top+6.4,.15,.15,"black_metal",10) for w in(-.55,.55)]; [k.frustum(*(q+v*3.1+u*w),top+6.4,top+6.8,.24,.24,"black_metal",10) for w in(-.55,.55)]; [k.beam((*(q-u*s*.9+v*w),top+2.7),(*(q-u*s*1.5+v*(w+2.6)),2.2),.13,"bay_steel",8) for w in(-1,1)]
        q=c+v*3.0; k.bx(q[0],q[1],1.2,8.7,.35,6.5,"gate_steel",a); [k.bx(*(q+v*.3),z,8.7,.4,.22,"gate_steel",a) for z in(2,3.6,5.2,6.8)]                  # gate leaf with its girders
        q=c-v*.2; k.bx(q[0],q[1],top+3.4,13.2,1.5,.35,"gate_steel",a); k.bx(q[0],q[1],top+3.75,2.6,1.3,.9,"concrete",a); [rail(k,[q-u*6.5+v*w,q+u*6.5+v*w],top+3.75) for w in(-.7,.7)]
        for w in(-5.5,5.6): rail(k,[c-u*6.8+v*w,c+u*6.8+v*w],top)
    k.finish(col)
def control(col):
    """control building, from photographs: a grey metal box with a ribbon of windows, cantilevered on raking legs from a low block"""
    k=K("barrage_control",(0,0),0,GZ); d=np.array((-.976,.216)); n=np.array((-.216,-.976)); a=math.atan2(d[1],d[0]); o=np.array((863.5,-3376.1)); P=lambda x,y:tuple(o+d*x+n*y)
    lo=BY.foot("273c6990",.8).intersection(Polygon([P(-30,-20),P(2,-20),P(2,20),P(-30,20)])); lo=max(polys(lo),key=lambda q:q.area); k.prism(lo,-1,4.3,"ctl_clad",top="roof_metal"); k.prism(lo.buffer(.15,join_style=2),4.3,4.6,"concrete_dark",top="roof_metal"); k.prism(Polygon([P(1,-3.6),P(8,-3.6),P(8,3.6),P(1,3.6)]),-1,5.6,"ctl_clad"); [rbox(k,Fr(P(x,-3.61),P(x+1.6,-3.61)),0,1.6,.1,2.4,0,.05,"door_bronze") for x in(3.2,)]
    w=5.0; S=[(-5,5.6),(16.5,5.6),(24.5,7.0),(24.5,10.9),(-5,10.0)]                       # side profile of the box
    for s in(-1,1): q=[P(x,s*w) for x,_ in S]; k.add([(*p,z) for p,(_,z) in zip(q,S)],[tuple(range(5)) if s<0 else tuple(range(5))[::-1]],"ctl_clad")
    for (x0,z0),(x1,z1),m in((S[0],S[1],"ctl_clad"),(S[1],S[2],"ctl_clad"),(S[2],S[3],"ctl_clad"),(S[3],S[4],"roof_metal"),(S[4],S[0],"ctl_clad")): k.add([(*P(x0,-w),z0),(*P(x0,w),z0),(*P(x1,w),z1),(*P(x1,-w),z1)],[(0,1,2,3),(3,2,1,0)],m)
    for f in(Fr(P(9,-w-.03),P(24.4,-w-.03)),Fr(P(24.4,w+.03),P(9,w+.03)),Fr(P(24.53,-w),P(24.53,w))): BY.curtain(k,f,8.2,9.75,w=1.55,rows=1,m="bay_glass"); rbox(k,f,-.2,f.L+.2,9.8,9.92,0,1.0,"ctl_clad")
    for x in(10.5,19.5):
        for s in(-1,1): k.beam((*P(x,s*3.2),0),(*P(x+2.4,s*3.6),6.1),.17,"dark_frame",8); k.beam((*P(x+4.2,s*3.2),0),(*P(x+2.4,s*3.6),6.1),.17,"dark_frame",8)
    k.frustum(*P(2,0),10.2,16,.09,.05,"bay_steel",8); k.bx(*P(5,1),10.2,2.4,1.6,.9,"roof_metal",a)
    for i,h in(("39f13633",3.4),("9a02ed54",2.6)):
        try: q=BY.foot(i,.2)
        except StopIteration: continue
        k.prism(q,-1,h,"concrete",top="roof_metal"); k.prism(q.buffer(.2,join_style=2),h,h+.2,"concrete_dark")
    k.finish(col)
def gantry(col):
    """tall mint-green lifting frame beside the sluices: outline from the map, 20 m level and two open wells from the laser survey"""
    from shapely import affinity
    P=BY.foot("d7d0ce04",0); c=np.asarray(P.minimum_rotated_rectangle.exterior.coords)[:4]; e=[c[1]-c[0],c[2]-c[1]]; i=int(np.hypot(*e[1])>np.hypot(*e[0])); L,W=np.hypot(*e[i]),np.hypot(*e[1-i]); u=e[i]/L; v=np.array((-u[1],u[0])); o=c.mean(0); a=math.atan2(u[1],u[0]); k=K("barrage_gantry",(0,0),0,0); T=20.4; m="gate_mint"
    for s in(-1,1):
        q=o+v*s*(W/2-.6); k.bx(q[0],q[1],T-1.5,L,1.2,1.5,m,a); q=o+u*s*(L/2-.6); k.bx(q[0],q[1],T-1.4,1.2,W,1.4,m,a); k.beam((*(o-u*L*.46+v*s*(W/2-.6)),GZ+7.5),(*(o+u*L*.46+v*s*(W/2-.6)),GZ+7.5),.16,m,8); rail(k,[o-u*L/2+v*s*(W/2-.1),o+u*L/2+v*s*(W/2-.1)],T)
        for x in(-.47,-.16,.16,.47): q=o+u*x*L+v*s*(W/2-.6); k.bx(q[0],q[1],GZ-1,.7,.7,T-GZ-.4,m,a)
        for x0,x1 in((-.47,-.16),(.16,.47)): k.beam((*(o+u*x0*L+v*s*(W/2-.6)),GZ+.4),(*(o+u*x1*L+v*s*(W/2-.6)),GZ+7.4),.13,m,8)
    k.bx(o[0],o[1],T-.5,L*.4,W-1.4,.5,"gate_steel",a); k.bx(o[0],o[1],T,3.4,2.6,1.7,"housing",a); k.finish(col)
def railings(col):
    k=K("barrage_railings",(0,0),0,0); Z=sbox(735,-3490,900,-3255)
    for r in table("infrastructure"):
        if r["class"] not in("fence","chain"): continue
        for l in shapely.get_parts(geom_xy(r["geometry"]).intersection(Z)):
            if l.geom_type=="LineString" and l.length>2: rail(k,l.coords,GZ+.2,step=2.4)
    k.finish(col)
def build(col):
    CP._mats(); BY.bay_mats(); mat("gate_steel",(92,106,118),.5,.35,kind="plain"); mat("gate_mint",(150,202,190),.5,.1,kind="plain"); mat("housing",(186,190,190),.55,.1,kind="plain"); mat("ctl_clad",(168,174,178),.42,.45,kind="ribs"); mat("sig_red",(168,40,34),.4,0,kind="plain")
    for f in(gates,bridges,sluices,control,gantry,railings): f(col)
    import fit; fit.refit(col,[dict(only=("barrage_control",),poly=Point(856,-3374).buffer(30),pts=[(0,0),(4.6,3.9),(10.9,9.2),(16,14.2)],g=GZ)])      # heights from the laser survey

