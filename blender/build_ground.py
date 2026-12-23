"""dem.npz (surface model, includes rooftops) -> ground.npz: street-level ground on a 10 m local grid.
ground_z is a continuous LAND surface that carries on across rivers/bay; water is drawn lower, in holes cut in it."""
from common import *
from scipy import ndimage as nd
C=10.0; x0,y0,x1,y1=bounds_xy(); x0-=200;y0-=200;x1+=200;y1+=200
xs=np.arange(x0,x1,C); ys=np.arange(y0,y1,C); X,Y=np.meshgrid(xs,ys); lon,lat=xy2ll(X,Y)
d=np.load(DATA+"/dem.npz"); A=d["elev"]; n=int(d["px"]); Z=int(d["z"])
fx=((lon+180)/360*2**Z-int(d["x0"]))*n-.5; fy=((1-np.arcsinh(np.tan(np.radians(lat)))/math.pi)/2*2**Z-int(d["y0"]))*n-.5
dem=nd.map_coordinates(A,[fy,fx],order=1,mode="nearest")
low=nd.percentile_filter(dem,15,size=21)            # 210 m window: drop rooftops/trees
steep=nd.gaussian_filter(nd.maximum_filter(low,9)-nd.minimum_filter(low,9),4)
k=np.clip((steep-8)/10,0,1)                          # keep real hills (Penarth Head) sharper
g=nd.gaussian_filter(low,6)*(1-k)+nd.gaussian_filter(dem,3)*k
g=np.maximum(g,7.2+0.0*g); g=nd.gaussian_filter(g,2.5)
np.savez_compressed(DATA+"/ground.npz",z=g.astype("f4"),x0=x0,y0=y0,cell=C); print(g.shape,g.min(),g.max())
for nm,x,y in [("castle",-222,578),("stadium",-319,133),("cityhall",-53,920),("station",-83,-111),("wmc",1019,-1348),("norwegian",1115,-1735),("scott",209,3306),("llandaff",-2762,2084),("penarth",416,-3782),("sophia",-970,1112)]: print(nm,round(ground_z(x,y),1),end="; ")
