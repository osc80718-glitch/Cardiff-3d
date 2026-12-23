"""Fetch open map data for Cardiff (Overture Maps, elevation tiles) into data/.
Overture: (c) OpenStreetMap contributors and others, ODbL. Elevation: AWS Terrain Tiles."""
import sys, os, json, concurrent.futures as cf
import pyarrow.dataset as ds, pyarrow.fs as pafs, pyarrow.compute as pc, pyarrow.parquet as pq
import shapely, shapely.wkb
REL = "2026-12-16.0"
BBOX = (-3.226, 51.440, -3.146, 51.514)  # w,s,e,n
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
THEMES = {
 "building": ("buildings","building"), "building_part": ("buildings","building_part"),
 "segment": ("transportation","segment"), "water": ("base","water"),
 "land_use": ("base","land_use"), "land": ("base","land"), "infrastructure": ("base","infrastructure"),
}
fs = pafs.S3FileSystem(anonymous=True, region="us-west-2")
def get(name):
    theme, typ = THEMES[name]
    d = ds.dataset(f"overturemaps-us-west-2/release/{REL}/theme={theme}/type={typ}/", filesystem=fs, format="parquet")
    w,s,e,n = BBOX
    b = lambda f: ds.field("bbox", f)
    t = d.to_table(filter=(b("xmin")<e)&(b("xmax")>w)&(b("ymin")<n)&(b("ymax")>s))
    pq.write_table(t, f"{OUT}/{name}.parquet", compression="zstd")
    return name, t.num_rows, t.schema.names
if __name__ == "__main__":
    for name in (sys.argv[1:] or THEMES):
        print(*get(name), flush=True)
