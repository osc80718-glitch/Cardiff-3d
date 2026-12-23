"""data/lidar/*.tif -> data/dtm.npy, data/ndsm.npy: bare ground (m) and height of things above it (m), 1 m local grid, row 0 = south. data/survey.json holds the corner.
The half-metre shift was found by matching walls to the mapped building outlines."""
from common import *
import rasterio
from pyproj import Transformer
from scipy import ndimage as nd
DE,DN=.35,-.35; T=Transformer.from_crs(4326,27700,always_xy=True)
if __name__=="__main__":
    x0,y0,x1,y1=[int(math.floor(v)) for v in bounds_xy()]; x0-=60;y0-=60;x1+=60;y1+=60; W,H=x1-x0,y1-y0
    E0,N0,E1,N1=314000,171000,321000,181000; big={k:np.full((N1-N0,E1-E0),np.nan,"f4") for k in("dsm","dtm")}
    for f in sorted(glob.glob(DATA+"/lidar/*.tif")):
        d=rasterio.open(f); a=d.read(1).astype("f4"); a[(a<-50)|(a>400)]=np.nan; b=d.bounds; i,j=int(b.left)-E0,int(b.bottom)-N0; big[f[-7:-4]][j:j+1000,i:i+1000]=a[::-1]
    out={k:np.lib.format.open_memmap(f"{DATA}/{n}.npy","w+","f4",(H,W)) for k,n in(("dtm","dtm"),("dsm","ndsm"))}
    # the map projections differ by a smooth, almost linear change: exact on a coarse grid, straight lines between
    gx=np.arange(x0,x1+100,100.); gy=np.arange(y0,y1+100,100.); lon,lat=xy2ll(*np.meshgrid(gx,gy)); GE,GN=T.transform(lon,lat); xs=np.arange(W)+.5
    for s in range(0,H,500):
        n=min(500,H-s); q=[(np.arange(s,s+n)+.5)/100,xs/100]; r,c=np.meshgrid(*q,indexing="ij"); e=nd.map_coordinates(GE,[r,c],order=1)+DE-E0-.5; m=nd.map_coordinates(GN,[r,c],order=1)+DN-N0-.5
        for k in big: out[k][s:s+n]=nd.map_coordinates(big[k],[m,e],order=1,mode="constant",cval=np.nan)
    out["dsm"][:]=np.maximum(out["dsm"]-out["dtm"],0); json.dump(dict(x0=x0,y0=y0),open(DATA+"/survey.json","w")); print(out["dtm"].shape,"missing share",round(float(np.isnan(out["dtm"][::7,::7]).mean()),3))
