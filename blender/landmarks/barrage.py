"""Cardiff Bay Barrage, 1999: the working parts. The embankment, rock armour, lock basins, roads and paths come from the city layers (they are all on the map);
this adds the five sluices, the lock gates, the lifting-bridge girders and barriers, the control building and the quayside railings.
Positions are from OSM; gate, gantry and tower heights are estimates."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cathays as CP
from cathays import *
import bay as BY
D=np.array((.851,-.525)); N_=np.array((.525,.851)); GZ=7.2                      # along the locks towards the sea; across them (= along the road)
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
    k.finish(col)
def sluices(col):
    k=K("barrage_sluices",(0,0),0,0); u=np.array((.529,.848)); v=np.array((.848,-.529)); a=math.atan2(u[1],u[0]); top=GZ+.35
    for i,c in enumerate(SLUICES):
        c=np.array(c)
        for s in(-1,1):                                                       # pier heads with hydraulic rams
            q=c+u*s*5.55; k.bx(q[0],q[1],-3,2.3,11.5,top+3,"concrete",a); k.bx(q[0],q[1],top,1.7,3.0,3.1,"concrete",a); k.bx(q[0],q[1],top+3.1,2.1,3.4,.3,"concrete_dark",a); [k.beam((*(q-u*s*.9+v*w),top+2.7),(*(q-u*s*1.5+v*(w+2.6)),2.2),.13,"bay_steel",8) for w in(-1,1)]
        q=c+v*3.0; k.bx(q[0],q[1],1.2,8.7,.35,6.5,"gate_steel",a); [k.bx(*(q+v*.3),z,8.7,.4,.22,"gate_steel",a) for z in(2,3.6,5.2,6.8)]                  # gate leaf with its girders
        q=c-v*.2; k.bx(q[0],q[1],top+3.4,13.2,1.5,.35,"gate_steel",a); k.bx(q[0],q[1],top+3.75,2.6,1.3,.9,"concrete",a); [rail(k,[q-u*6.5+v*w,q+u*6.5+v*w],top+3.75) for w in(-.7,.7)]
        for w in(-5.5,5.6): rail(k,[c-u*6.8+v*w,c+u*6.8+v*w],top)
    k.finish(col)
def control(col):
    """control building: long low block with a glazed lookout over the locks"""
    p=BY.foot("273c6990",.8); k=K("barrage_control",(0,0),0,GZ); H=BY.office(k,BY.ring_(p),2,3.0,"render_white" if "render_white" in PAL else "concrete","hywel_roof",win=1.6,hw=1.4,bay=3.0,base="concrete_dark"); c=np.array((872.5,-3380.0)); R=circ(c[0],c[1],4.4,20)
    for f in edges(R): BY.curtain(k,f,H+.3,H+3.3,w=1.4,rows=1,m="bay_glass"); rbox(k,f,0,f.L,H-.2,H+.5,-.05,.1,"concrete")
    lathe(k,c[0],c[1],H+3.3,[(5.2,0),(5.3,.18),(5.0,.3),(.4,1.3)],28,"hywel_roof"); k.frustum(c[0],c[1],H+4.5,H+12,.12,.05,"bay_steel",8); [k.beam((c[0]-1.2,c[1],H+z),(c[0]+1.2,c[1],H+z),.03,"bay_steel",5) for z in(8,9.6)]
    for i,h in(("39f13633",3.2),("d7d0ce04",2.2),("9a02ed54",2.6)):
        try: q=BY.foot(i,.2)
        except StopIteration: continue
        k.prism(q,-1,h,"concrete",top="roof_metal"); k.prism(q.buffer(.2,join_style=2),h,h+.2,"concrete_dark")
    k.finish(col)
def railings(col):
    k=K("barrage_railings",(0,0),0,0); Z=sbox(735,-3490,900,-3255)
    for r in table("infrastructure"):
        if r["class"] not in("fence","chain"): continue
        for l in shapely.get_parts(geom_xy(r["geometry"]).intersection(Z)):
            if l.geom_type=="LineString" and l.length>2: rail(k,l.coords,GZ+.2,step=2.4)
    k.finish(col)
def build(col):
    CP._mats(); BY.bay_mats(); mat("gate_steel",(92,106,118),.5,.35,kind="plain"); mat("sig_red",(168,40,34),.4,0,kind="plain")
    for f in(gates,bridges,sluices,control,railings): f(col)
