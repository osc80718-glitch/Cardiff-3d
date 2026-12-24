"""Step 5: CardiffMap.rbxm = the set-up script and its data. Uses rojo (build tool for Roblox files)."""
from core import *
import subprocess, shutil
Z = {}
for f in sorted(os.listdir(f"{RBX}/map")):                                    # the exact size and middle of every mesh, so that the set-up script can put right whatever the importer changed
    if not f.endswith(".glb"): continue
    b = open(f"{RBX}/map/{f}", "rb").read(); g = json.loads(b[20:20+struct.unpack("<I", b[12:16])[0]]); d = Z.setdefault(f, {})
    for n in g["nodes"]:
        a = g["accessors"][g["meshes"][n["mesh"]]["primitives"][0]["attributes"]["POSITION"]]; lo, hi, t = [np.array(v, float) for v in (a["min"], a["max"], n["translation"])]; assert n["name"] not in d; d[n["name"]] = [round(float(v), 3) for v in (*np.maximum(hi-lo, .001), *(t+(lo+hi)/2))]
json.dump(Z, open(f"{WORK}/data/sizes.json", "w")); P = f"{WORK}/package"; shutil.rmtree(P, ignore_errors=True); os.makedirs(f"{P}/CardiffMap/Data"); shutil.copy(f"{RBX}/Setup.luau", f"{P}/CardiffMap/Setup.luau"); n = 0
for f in sorted(os.listdir(f"{WORK}/data")):
    t = json.dumps(json.load(open(f"{WORK}/data/{f}")), separators=(",", ":")); assert "]=]" not in t
    for i in range(0, len(t), 150000): open(f"{P}/CardiffMap/Data/{f[:-5]}_{i//150000+1}.luau", "w").write("return [=["+t[i:i+150000]+"]=]\n"); n += 1
json.dump(dict(name="CardiffMap", tree={"$path": "CardiffMap"}), open(f"{P}/default.project.json", "w")); print("data scripts", n); subprocess.run([os.environ.get("ROJO", "rojo"), "build", P, "-o", f"{RBX}/map/CardiffMap.rbxm"], check=True); print(os.path.getsize(f"{RBX}/map/CardiffMap.rbxm")//1000, "kB")
