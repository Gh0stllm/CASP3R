"""Choose a shared set of exact differences per K2 projection. No training or rounding."""
from pathlib import Path
import os,ctypes as ct,json
import numpy as np
here=Path(__file__).resolve().parent
cache=Path(os.environ['K2CACHE'])
store=cache/'v30'
store.mkdir(exist_ok=True)
def save(k,d):(here/'results'/(k+'.json')).write_text(json.dumps(d,indent=2)+'\n')
def read(k):return json.loads((here/'results'/(k+'.json')).read_text())

def fit():
    hist=np.load(cache/'v29/hist.npy')
    assert hist.shape==(197,65536) and int(hist.sum())==979501056
    fn=ct.CDLL(str(store/'cover.so')).cover
    fn.argtypes=[ct.c_int,ct.c_int]+[ct.c_void_p]*5
    fn.restype=ct.c_int
    base=np.zeros_like(hist,dtype='uint16')
    selectors=np.zeros_like(base)
    shifts=np.zeros((197,256),dtype='int64')
    saves=np.zeros(256,dtype='int64')
    zeros=np.zeros_like(saves)
    for i,h in enumerate(hist):
        order=np.argsort(-h,kind='stable')
        ids=np.r_[0,order[(h[order]!=0)&(order!=0)]].astype('uint16')
        weights=np.ldexp((ids.astype('<u4')<<16).view('<f4').astype('float64'),45)
        x=weights.astype('int64')
        assert np.all(x==weights) and np.abs(x).max()<2**48
        count=h[ids]
        anchors=np.zeros_like(ids)
        adj=np.zeros_like(ids)
        n=fn(len(x),2015,x.ctypes.data,count.ctypes.data,shifts[i].ctypes.data,
             anchors.ctypes.data,adj.ctypes.data)
        assert 1<=n<=255
        anchors[:2016]=np.arange(2016)
        assert np.array_equal(x[adj>0],(x[anchors]+shifts[i,adj])[adj>0])
        assert int(anchors.max())<=2015
        base[i,ids]=anchors
        selectors[i,ids]=adj
        np.add.at(saves,adj[2016:],count[2016:])
        np.add.at(zeros,adj[2016:],count[2016:]*(anchors[2016:]==0))
        if i%25==0:print(i,int(saves.sum()),flush=True)
    assert saves.sum()==13676800
    report=[]
    for n in [15,31,63,127,255]:
        covered=int(saves[1:n+1].sum())
        report.append(dict(entries=n,adjusted=covered,nonzero_anchors=covered-int(zeros[1:n+1].sum()),
                           absolute=int(saves.sum())-covered,coverage=covered/int(saves.sum())))
    print(report)
    np.savez(store/'fit.npz',base=base,selectors=selectors,shifts=shifts)
    save('fit',report)
if __name__=='__main__':fit()
