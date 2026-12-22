"""Audit 64 x 64 Boolean factors of every BF16 weight matrix."""
import sys,ctypes as ct,json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v24'))
from state import matrices,prior,np
def main():
    c=ct.CDLL(str(here/'factors.so')).scan
    c.argtypes=[ct.c_void_p,ct.c_size_t,ct.c_size_t,ct.c_void_p]
    c.restype=ct.c_int
    bins=np.zeros((16,65),dtype='uint64')
    for k,x in matrices():
        assert c(x.ctypes.data,*x.shape,bins.ctypes.data)==1
    assert np.all(bins.sum(axis=1)*4096==prior['parameters']-87552)
    sizes=np.minimum(4096,128*np.arange(65))
    costs=(bins.astype('int64')@sizes)//8
    out=dict(checkpoint=prior['checkpoint'],tiles=int(bins[0].sum()),
             ranks=bins.tolist(),bytes_excluding_tags=costs.tolist())
    (here/'results/planes.json').write_text(json.dumps(out,indent=2)+'\n')
    print(costs, costs.sum())
if __name__=='__main__':main()
