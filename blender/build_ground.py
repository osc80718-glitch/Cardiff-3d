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
def roath(g):
    """Roath Park: the smoothed heights lose the dam. The lake (level 21.8) stands above the gardens, which lie in a shallow valley below the promenade."""
    st=lambda t:(lambda u:u*u*(3-2*u))(np.clip(t,0,1)); pick=lambda t,i:next(geom_xy(r["geometry"]) for r in table(t) if r["id"].startswith(i))
    lake=Polygon(pick("water","4bf8eedf").exterior); gd=pick("land_use","ede053e9"); b=gd.bounds
    j=np.where((ys>2850)&(ys<4200))[0]; i=np.where((xs>-20)&(xs<420))[0]; X,Y=np.meshgrid(xs[i],ys[j]); P=shapely.points(X,Y); h=g[np.ix_(j,i)].astype(float)
    w=(1-st((shapely.distance(lake,P)-8)/30))*(Y>3278); h=h+w*np.maximum(0,22.6-h)
    long=shapely.union_all([gd,shapely.box(112,3270,284,3330),shapely.box(150,2860,232,2960)]); d=np.where(shapely.contains(long,P),shapely.distance(long.exterior,P),0.)
    floor=19.2+.35*np.clip((Y-2950)/290,0,1)+.7*np.clip((172-X)/50,0,1); w=st(d/24)*(Y<3278)*st((Y-2880)/60); h=h+w*np.minimum(0,floor-h)
    g=g.copy(); g[np.ix_(j,i)]=h; return g
g=roath(g)
np.savez_compressed(DATA+"/ground.npz",z=g.astype("f4"),x0=x0,y0=y0,cell=C); print(g.shape,g.min(),g.max())
for nm,x,y in [("castle",-222,578),("stadium",-319,133),("cityhall",-53,920),("station",-83,-111),("wmc",1019,-1348),("norwegian",1115,-1735),("scott",209,3306),("llandaff",-2762,2084),("penarth",416,-3782),("sophia",-970,1112)]: print(nm,round(ground_z(x,y),1),end="; ")
