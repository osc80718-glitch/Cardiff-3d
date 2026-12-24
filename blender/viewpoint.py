"""camera spots with a clear view: python viewpoint.py tx,ty,height_above_ground near,far az0,az1 [eye]   (az = compass bearing from the target to the camera)"""
from survey import *
import sys
def find(tx,ty,th,near,far,a0,a1,eye=1.7,n=6):
    tz=float(np.nan_to_num(dtm(tx,ty)))+th; out=[]
    for a in np.arange(a0,a1+.1,3):
        for d in np.arange(near,far+.1,2):
            x=tx+d*math.sin(math.radians(a)); y=ty+d*math.cos(math.radians(a)); g=float(dtm(x,y))
            if not np.isfinite(g): continue
            q=np.arange(-2,2.1,1); X,Y=np.meshgrid(x+q,y+q)
            if np.nanmax(above(X,Y))>.9 and eye<15: continue
            z=g+eye; t=np.linspace(.03,.93,int(d)); H=dtm(x+(tx-x)*t,y+(ty-y)*t)+above(x+(tx-x)*t,y+(ty-y)*t); m=np.nanmin(z+(tz-z)*t-H); w=0
            for o in(-.22,-.11,.11,.22): ux,uy=(tx-x)*math.cos(o)-(ty-y)*math.sin(o),(tx-x)*math.sin(o)+(ty-y)*math.cos(o); H=dtm(x+ux*t[:len(t)*2//3],y+uy*t[:len(t)*2//3])+above(x+ux*t[:len(t)*2//3],y+uy*t[:len(t)*2//3]); w+=np.nanmin(z+(tz-z)*t[:len(t)*2//3]-H)>.2
            if m>.15: out.append((w,m,round(x,1),round(y,1),int(a),int(d)))
    return sorted(out,reverse=True)[:n]
if __name__=="__main__":
    t=list(map(float,sys.argv[1].split(","))); r=list(map(float,sys.argv[2].split(","))); a=list(map(float,sys.argv[3].split(",")))
    for q in find(*t,*r,*a,*(map(float,sys.argv[4:5]))): print("clear sides %d margin %.1f at %.1f,%.1f bearing %d dist %d"%q)
