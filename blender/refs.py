"""Look up reference photos on Wikimedia Commons (for LOOKING only: never put them in the model or repo).
python refs.py castle "Cardiff Castle" [-n 4] [--pick clock,tower]  -> "Cardiff Castle" is the exact Commons CATEGORY name; prints titles, saves small JPEGs + a contact sheet"""
import argparse, io, json, os, re, time, urllib.error, urllib.parse, urllib.request
from PIL import Image, ImageDraw
OUT="/tmp/claude-0/s/431414795594/scratchpad/refs"; UA={"User-Agent":"reference-photo-lookup/1.0"}
import fcntl
def get(u):
    """one request at a time across every process, spaced out, obeying Retry-After"""
    os.makedirs(OUT,exist_ok=True)
    with open(f"{OUT}/.lock","a+") as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        for k in range(6):
            time.sleep(1.5)
            try: return urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read()
            except urllib.error.HTTPError as e:
                if e.code!=429 or k==5: raise
                w=int(e.headers.get("retry-after") or 20)
                if w>90: raise
                time.sleep(w+2)
if __name__=="__main__":
    a=argparse.ArgumentParser(); a.add_argument("tag"); a.add_argument("query"); a.add_argument("-n",type=int,default=4); a.add_argument("--pick",help="only titles containing any of these comma-separated words"); a.add_argument("--search",action="store_true"); a=a.parse_args()
    tag=re.sub(r"\W+","_",a.tag); d=f"{OUT}/{tag}"; os.makedirs(d,exist_ok=True)
    def ask(**k): return json.loads(get("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"action":"query","format":"json","prop":"imageinfo","iiprop":"url|mime","iiurlwidth":960,**k})))
    # category listing needs no search service; search is only the fallback
    if a.search: raw=ask(generator="search",gsrsearch=a.query+" filetype:bitmap",gsrnamespace=6,gsrlimit=a.n)
    else: raw=ask(generator="categorymembers",gcmtitle="Category:"+a.query,gcmtype="file",gcmlimit=60)
    ims=[]
    if "error" in raw: raise SystemExit(f"API ERROR (not an empty result): {raw['error'].get('code')}: {raw['error'].get('info','')[:200]}")
    pages=[p for p in raw.get("query",{}).get("pages",{}).values() if p.get("imageinfo") and p["imageinfo"][0].get("mime")=="image/jpeg"]
    print(len(pages),"photos listed:",*[p["title"][5:60] for p in pages[:40]],sep="\n  ")
    if a.pick: pages=[p for p in pages if any(w.lower() in p["title"].lower() for w in a.pick.split(","))]
    if not pages: print("NOTHING MATCHED. Check the exact Commons category name (or try --search).")
    pages=pages[::max(1,len(pages)//a.n)][:a.n]
    for i,p in enumerate(pages):
        try: im=Image.open(io.BytesIO(get(p["imageinfo"][0]["thumburl"]))).convert("RGB")
        except Exception as e: print(i,"skipped",p["title"],e); continue
        im.save(f"{d}/{i}.jpg",quality=85); print(f"{d}/{i}.jpg",im.size,p["title"]); t=im.copy(); t.thumbnail((480,360)); ims.append((i,t))
    if ims:
        S=Image.new("RGB",(3*490,((len(ims)+2)//3)*370),"white")
        for k,(i,t) in enumerate(ims): S.paste(t,((k%3)*490,(k//3)*370)); ImageDraw.Draw(S).text(((k%3)*490+6,(k//3)*370+4),str(i),fill="red")
        S.save(f"{d}/sheet.jpg",quality=85); print("SHEET",f"{d}/sheet.jpg")
