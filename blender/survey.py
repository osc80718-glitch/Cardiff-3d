"""look up the laser survey at local x,y: dtm = bare ground (m), above = height of trees and buildings over it (m); nan where nothing was surveyed"""
from common import *
@functools.lru_cache(None)
def _s(): q=json.load(open(DATA+"/survey.json")); return np.load(DATA+"/dtm.npy",mmap_mode="r"),np.load(DATA+"/ndsm.npy",mmap_mode="r"),q["x0"],q["y0"]
def have(): return os.path.exists(DATA+"/survey.json")
def _at(A,x,y):
    _,_,x0,y0=_s(); i=np.floor(np.asarray(x,float)-x0).astype(int); j=np.floor(np.asarray(y,float)-y0).astype(int); ok=(i>=0)&(j>=0)&(i<A.shape[1])&(j<A.shape[0]); return np.where(ok,A[np.clip(j,0,A.shape[0]-1),np.clip(i,0,A.shape[1]-1)],np.nan)
def dtm(x,y): return _at(_s()[0],x,y)
def above(x,y): return _at(_s()[1],x,y)
def window(x0,y0,x1,y1):
    """(dtm, above, x of first column, y of first row) for a box"""
    A,B,a,b=_s(); i0,j0=max(0,int(x0)-a),max(0,int(y0)-b); i1,j1=min(A.shape[1],int(x1)-a),min(A.shape[0],int(y1)-b); return np.array(A[j0:j1,i0:i1]),np.array(B[j0:j1,i0:i1]),a+i0,b+j0
