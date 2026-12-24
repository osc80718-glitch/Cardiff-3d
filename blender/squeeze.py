"""Pack cardiff.blend much tighter, without changing anything in it: python squeeze.py cardiff.blend out.blend
Blender's own fast compression leaves it above common upload limits. The result is an ordinary compressed .blend (zstd frames with a seek table, as Blender writes them)."""
import sys, struct, time, zstandard as z
from multiprocessing import Pool
STEP = 1<<25
def pack(b): return z.ZstdCompressor(level=19,compression_params=None).compress(b), len(b)
def blocks(path):
    with open(path,"rb") as f:
        r = z.ZstdDecompressor().stream_reader(f,read_across_frames=True); buf = bytearray()
        while True:
            b = r.read(1<<22)
            if b: buf += b
            while len(buf)>=STEP or (buf and not b): yield bytes(buf[:STEP]); del buf[:STEP]
            if not b: return
if __name__ == "__main__":
    a, o = sys.argv[1:3]; n = int(sys.argv[3]) if len(sys.argv)>3 else 2; T = []; t = time.time()
    with Pool(n) as p, open(o,"wb") as f:
        for c,d in p.imap(pack,blocks(a)): f.write(c); T.append((len(c),d))
        body = b"".join(struct.pack("<II",*q) for q in T)+struct.pack("<IBI",len(T),0,0x8F92EAB1); f.write(struct.pack("<II",0x184D2A5E,len(body))+body)
    print(f"{sum(q[1] for q in T)/1e6:.0f} MB unpacked, {sum(q[0] for q in T)/2**20:.0f} MiB packed, {time.time()-t:.0f}s")
