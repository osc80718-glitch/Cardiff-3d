"""The country around the city, for the horizon: heights (AWS Terrain Tiles, z10) -> data/far.npz, and colours (Sentinel-2, 3 June 2023, 20 m) -> data/far.jpg.
Contains modified Copernicus Sentinel data 2023 (free and open licence), Sentinel-2 L2A cloud-optimised GeoTIFFs on the Registry of Open Data on AWS."""
import io, math, os, concurrent.futures as cf, urllib.request as U
os.environ.setdefault("CURL_CA_BUNDLE",os.environ.get("SSL_CERT_FILE") or "/etc/ssl/certs/ca-certificates.crt"); os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN","EMPTY_DIR")
import numpy as np, rasterio
from rasterio.transform import from_bounds
from rasterio.warp import reproject, Resampling
from rasterio.vrt import WarpedVRT
from PIL import Image
D = os.path.join(os.path.dirname(os.path.abspath(__file__)),"data"); W, S_, E, N = -3.75, 51.20, -2.87, 51.75
def dem(cell=.0012):
    Z = 10; n = 2**Z; tx = lambda lo: int((lo+180)/360*n); ty = lambda la: int((1-math.asinh(math.tan(math.radians(la)))/math.pi)/2*n); w, h = round((E-W)/cell), round((N-S_)/(cell*.62)); out = np.full((h,w),np.nan,"f4"); T = from_bounds(W,S_,E,N,w,h)
    def tile(k): return U.urlopen(U.Request(f"https://s3.amazonaws.com/elevation-tiles-prod/geotiff/{Z}/{k[0]}/{k[1]}.tif",headers={"User-Agent":"python"}),timeout=60).read()
    ks = [(x,y) for x in range(tx(W),tx(E)+1) for y in range(ty(N),ty(S_)+1)]
    with cf.ThreadPoolExecutor(6) as X: raw = list(X.map(tile,ks))
    for b in raw:
        with rasterio.open(io.BytesIO(b)) as r:
            t = np.full((h,w),np.nan,"f4"); reproject(rasterio.band(r,1),t,dst_transform=T,dst_crs="EPSG:4326",dst_nodata=np.nan,resampling=Resampling.bilinear); out = np.where(np.isfinite(t),t,out)
    np.savez_compressed(f"{D}/far.npz",z=out,box=[W,S_,E,N]); print("heights",out.shape,np.nanmin(out),np.nanmax(out),"missing",int(np.isnan(out).sum()))
def photo(px=.000288):
    w, h = round((E-W)/px), round((N-S_)/(px*.62)); T = from_bounds(W,S_,E,N,w,h); out = np.zeros((3,h,w),"u1"); B = "/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/30/U/"
    def one(p):
        with rasterio.open(B+p+"/TCI.tif",overview_level=0) as r, WarpedVRT(r,crs="EPSG:4326",transform=T,width=w,height=h,resampling=Resampling.bilinear) as v: return v.read()
    with cf.ThreadPoolExecutor(2) as X:
        for a in X.map(one,["VC/2023/6/S2A_30UVC_20230603_0_L2A","VB/2023/6/S2A_30UVB_20230603_0_L2A"]): k = (out.max(0)==0)&(a.max(0)>0); out[:,k] = a[:,k]
    l = out.astype('f4').max(0); k = np.where(l>90,(90+75*(1-np.exp(-(l-90)/75)))/np.maximum(l,1),1); out = (out*k).astype('u1')      # bright roofs and bare fields toned down, or they glare
    Image.fromarray(out.transpose(1,2,0)).save(f"{D}/far.jpg",quality=92); print("colours",out.shape,"missing %.2f%%"%((out.max(0)==0).mean()*100),os.path.getsize(f"{D}/far.jpg")//1000,"kB")
def green():
    """how green the city itself is, 10 m squares (NDVI: about .1 for tarmac and roofs, .7 and more for grass and trees) -> data/green.npz"""
    import sys; sys.path.insert(0,os.path.dirname(D)); from common import bounds_xy, KX, KY, LON0, LAT0
    x0,y0,x1,y1 = [round(v,-1) for v in bounds_xy()]; w, h = round((x1-x0)/10), round((y1-y0)/10); T = from_bounds(LON0+x0/KX,LAT0+y0/KY,LON0+x1/KX,LAT0+y1/KY,w,h); B = "/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/30/U/VC/2023/6/S2A_30UVC_20230603_0_L2A/"
    def band(b):
        with rasterio.open(B+b+".tif") as r, WarpedVRT(r,crs="EPSG:4326",transform=T,width=w,height=h,resampling=Resampling.bilinear) as v: return v.read(1).astype("f4")
    with cf.ThreadPoolExecutor(2) as X: r, n = X.map(band,["B04","B08"])
    v = (n-r)/np.maximum(n+r,1); np.savez_compressed(f"{D}/green.npz",v=v,x0=x0,y1=y1); print("green",v.shape,np.percentile(v,[5,25,50,75,95]).round(2),"red",r.min(),"nir",n.max())
if __name__ == "__main__":
    with cf.ThreadPoolExecutor(3) as X: [f.result() for f in (X.submit(dem),X.submit(photo),X.submit(green))]
