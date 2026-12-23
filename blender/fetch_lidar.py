"""Laser survey of Cardiff, 1 m (Welsh Government LiDAR 2020-2022, Open Government Licence v3) -> data/lidar/*.tif
dsm = top of everything (roofs, tree tops), dtm = bare ground. The tile list comes from the DataMapWales catalogue."""
from common import *
import os, json, time, urllib.request, urllib.parse, concurrent.futures as cf
OUT=DATA+"/lidar"; CAT="https://datamap.gov.wales/geoserver/ows"
def get(u,f=None):
    if f and os.path.exists(f) and os.path.getsize(f)>1000: return f
    for k in range(4):
        try:
            b=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0"}),timeout=90).read()
            if not f: return b
            open(f+".part","wb").write(b); os.replace(f+".part",f); return f
        except Exception as e:
            err=e; time.sleep(2*2**k)
    raise err
if __name__=="__main__":
    os.makedirs(OUT,exist_ok=True)
    q=dict(service="WFS",version="1.0.0",request="GetFeature",typename="geonode:welsh_government_lidar_tile_catalogue_2020_2023",outputFormat="json",bbox="314600,171400,320700,180300")
    F=json.loads(get(CAT+"?"+urllib.parse.urlencode(q)))["features"]; J=[(f["properties"][k+"_link"],f'{OUT}/{f["properties"]["british_gr"]}_{k}.tif') for f in F for k in("dsm","dtm")]
    with cf.ThreadPoolExecutor(4) as ex: r=list(ex.map(lambda j:get("https://"+j[0].strip(),j[1]),J))
    print(len(F),"tiles",len(r),"files",round(sum(os.path.getsize(f) for f in r)/1e6),"MB")
