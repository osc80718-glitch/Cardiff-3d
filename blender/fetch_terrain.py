"""Fetch AWS Terrain Tiles (z13 geotiff) over the Cardiff bbox -> data/dem.npz (lat/lon-mercator grid)."""
import math, io, os, urllib.request, numpy as np, tifffile
from concurrent.futures import ThreadPoolExecutor
W,S,E,N=-3.226,51.440,-3.146,51.514; Z=13
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"data/dem.npz")
fx=lambda lon:(lon+180)/360*2**Z
fy=lambda lat:(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*2**Z
xs=range(int(fx(W)),int(fx(E))+1); ys=range(int(fy(N)),int(fy(S))+1)
def g(xy):
    u=f"https://s3.amazonaws.com/elevation-tiles-prod/geotiff/{Z}/{xy[0]}/{xy[1]}.tif"
    return xy,tifffile.imread(io.BytesIO(urllib.request.urlopen(u,timeout=40).read())).astype("f4")
T=dict(ThreadPoolExecutor(8).map(g,[(x,y) for x in xs for y in ys]))
A=np.block([[T[x,y] for x in xs] for y in ys])
np.savez_compressed(OUT,elev=A,x0=xs[0],y0=ys[0],z=Z,px=T[xs[0],ys[0]].shape[0])
print(A.shape,A.min(),A.max(),np.percentile(A,[5,50,95]))
