"""pano.py's pictures -> phone/img/*.jpg and phone/spots.js.   python phone/make.py folder_with_pngs"""
import sys, os, json, math
from PIL import Image
src, here = sys.argv[1], os.path.dirname(os.path.abspath(__file__)); os.makedirs(here + "/img", exist_ok=True)
info = json.load(open(src + "/spots.json"))
S = [("centre", "Above the city centre", "Tap a label to go there"), ("castle", "Cardiff Castle", "From above Castle Street"), ("keep", "Castle keep", "Inside the castle walls"), ("stadium", "Principality Stadium", "Beside the River Taff"),
     ("stmary", "St Mary Street", "Standing in the street"), ("queen", "Queen Street", "The main shopping street"), ("cityhall", "City Hall", "Cathays Park from the air"), ("museum", "National Museum", "At the foot of the steps"),
     ("station", "Central station", "The platforms and Central Square"), ("bayair", "Cardiff Bay", "Pierhead, Senedd and Millennium Centre"), ("plass", "Millennium Centre", "Standing on Roald Dahl Plass"), ("roath", "Roath Park Lake", "On the promenade"), ("roses", "Rose garden", "Roath Park")]
S = [s for s in S if os.path.exists(f"{src}/{s[0]}.png")]
AIR = {"centre": 3200, "castle": 900, "stadium": 900, "cityhall": 900, "station": 900, "bayair": 900}
# where a place's label points, when it isn't simply the place's subject: stand on the spot itself
def aim(n): return info[n]["at"] if n in ("centre", "stmary", "queen", "roses", "roath", "plass") else info[n]["subject"]
out = []
for n, name, note in S:
    im = Image.open(f"{src}/{n}.png").convert("RGB"); im.save(f"{here}/img/{n}.jpg", quality=86, optimize=True, progressive=True); im.resize((1024, 512), Image.LANCZOS).save(f"{here}/img/{n}_s.jpg", quality=70, optimize=True)
    y = 1024 - max(-1, min(.6, info[n]["pitch0"] if n != "centre" else -.45)) / math.pi * 2048; k = im.width / 4096; im.crop([int(v * k) for v in (1498, y - 305, 2598, y + 305)]).resize((330, 183), Image.LANCZOS).save(f"{here}/img/{n}_t.jpg", quality=78)
    a, links = info[n]["at"], []
    for m, *_ in S:
        if m == n or n not in AIR: continue
        d = [p - q for p, q in zip(aim(m), a)]; h = math.hypot(d[0], d[1])
        if h > AIR[n] or h < 25: continue
        links.append((h, {"id": m, "yaw": round((math.atan2(d[0], d[1]) - info[n]["yaw0"] + math.pi) % (2 * math.pi) - math.pi, 4), "pitch": round(math.atan2(d[2], h), 4)}))
    out.append({"id": n, "name": name, "note": note, "pitch": round(max(info[n]["pitch0"], -.5) if n != "centre" else -.3, 3), "links": [l for _, l in sorted(links, key=lambda t: t[0])]})
open(here + "/spots.js", "w").write("const SPOTS=[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n];\n"); print(len(out), "places", sum(os.path.getsize(f"{here}/img/{f}") for f in os.listdir(here + "/img")) / 1e6, "MB")
