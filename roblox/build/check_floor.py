"""Check: is the invisible floor made in the set-up test exactly under the drawn ground?   check_floor.py floor_made.json"""
from core import *
F = np.array(json.load(open(sys.argv[1]))); s = F[F[:, 8] == 0]; B = F[F[:, 8] == 1]; D = np.array(json.load(open(f"{WORK}/data/deck.json"))).reshape(-1, 7); o = load("ground"); r = np.random.default_rng(1)
from scipy.spatial import cKDTree
t = cKDTree(s[:, [0, 2]]); res = {}
for k in ("asphalt", "asphalt2", "setts", "pave", "path", "hard", "grass"):
    P, _ = o.get(k); P = P.astype(float); a = .5*np.linalg.norm(np.cross(P[:,1]-P[:,0], P[:,2]-P[:,0]), axis=1); i = r.choice(len(P), 6000, p=a/a.sum()); b = r.dirichlet((1, 1, 1), 6000); q = (P[i]*b[..., None]).sum(1); x, y, z = q[:,0]/STUD, q[:,2]/STUD, -q[:,1]/STUD
    best = np.full(6000, -1e9); d, n = t.query(np.c_[x, z], k=10)
    for c in range(10):
        f = s[n[:, c]]; inside = (np.abs(x-f[:,0]) <= f[:,6]/2+.6) & (np.abs(z-f[:,2]) <= f[:,7]/2+.6); h = f[:,1]-(f[:,3]*(x-f[:,0])+f[:,5]*(z-f[:,2]))/f[:,4]; best = np.where(inside, np.maximum(best, h), best)
    for x0, y0, z0, x1, y1, z1, w in D:                                        # bridge decks
        dx, dz = x1-x0, z1-z0; L = math.hypot(dx, dz)
        if L < .01: continue
        u = ((x-x0)*dx+(z-z0)*dz)/L; v = np.abs((x-x0)*dz-(z-z0)*dx)/L; m = (u > -.3) & (u < L+.3) & (v < w/2+.1); h = y0+(y1-y0)*u/L; m &= h < y+3/STUD; best = np.where(m, np.maximum(best, h), best)
    e = (y-best)*STUD; ok = best > -1e8; bad = ok & (np.abs(e) > .35); BAD = globals().setdefault('BAD', []); BAD += [(k, x[j]*STUD, -z[j]*STUD, e[j]) for j in np.flatnonzero(bad)]; res[k] = [round(float(v), 3) for v in (ok.mean(), np.median(e[ok]), *np.percentile(e[ok], (1, 99)), np.abs(e[ok]).max())]
print("group: covered, middle, 1%, 99%, worst difference (m), drawn minus floor"); [print(k, v) for k, v in res.items()]

b = np.array([q[1:] for q in BAD]); print("points more than 35 cm out:", len(b), "of 42000")
c = {}
for x, y, e in b: c.setdefault((round(x/40)*40, round(y/40)*40), []).append(e)
for k, v in sorted(c.items(), key=lambda q: -len(q[1]))[:14]: print(k, len(v), round(float(np.median(v)), 2))
