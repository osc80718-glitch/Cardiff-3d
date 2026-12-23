"""1 m canopy height map of Cardiff -> data/canopy.npz. Real tree positions and heights as seen from satellite.
High Resolution Canopy Height Maps by WRI and Meta (2024), CC BY 4.0, source imagery (c) 2016 Maxar; AWS Open Data bucket dataforgood-fb-data."""
from common import *
import rasterio, os
from rasterio.windows import from_bounds
os.environ.setdefault("CURL_CA_BUNDLE",os.environ.get("SSL_CERT_FILE") or "/etc/ssl/certs/ca-certificates.crt")
T="031313031"; U=f"/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{T}.tif"
R=6378137.0; mx=lambda lon:math.radians(lon)*R; my=lambda lat:math.log(math.tan(math.pi/4+math.radians(lat)/2))*R
if __name__=="__main__":
    x0,y0,x1,y1=bounds_xy(); a,b=xy2ll(x0-60,y0-60),xy2ll(x1+60,y1+60)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif",GDAL_HTTP_MAX_RETRY=4,GDAL_HTTP_RETRY_DELAY=2):
        with rasterio.open(U) as d:
            print(d.profile["dtype"],d.shape,d.crs,d.res,"nodata",d.nodata); w=from_bounds(mx(a[0]),my(a[1]),mx(b[0]),my(b[1]),d.transform).round_offsets().round_lengths(); A=d.read(1,window=w); t=d.window_transform(w)
    np.savez_compressed(DATA+"/canopy.npz",h=A,t=np.array(t)[:6]); print(A.shape,A.dtype,"max",A.max(),"share over 3 m",round(float((A>3).mean()),3))
