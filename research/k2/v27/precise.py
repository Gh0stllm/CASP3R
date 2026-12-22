"""Refit finite frequencies with greedy marginal likelihood at 15-bit precision."""
import repair as r
from common import *
import heapq,math,ctypes as ct
def better(freq):
    a=np.zeros_like(freq,dtype='uint16')
    for i,counts in enumerate(freq):
        row=a[i]
        nz=np.flatnonzero(counts)
        if not len(nz):
            row[0]=32768
            continue
        row[nz]=1
        q=[(-int(counts[j])*math.log(2),int(j)) for j in nz]
        heapq.heapify(q)
        for _ in range(32768-len(nz)):
            _,j=heapq.heappop(q)
            row[j]+=1
            heapq.heappush(q,(-int(counts[j])*math.log1p(1/int(row[j])),j))
    return a
def index(freq):
    assert np.all(freq.sum(1)==32768)
    f=freq.astype('uint32')
    enc=((f<<16)|(np.cumsum(f,1)-f)).astype('uint32')
    dec=np.stack([np.repeat(np.arange(4096,dtype='uint16'),row) for row in f])
    return enc,dec
def make():
    f=ct.CDLL(str(here/'wide.so'))
    for name in ('count','encode','decode'):
        getattr(f,name).argtypes=getattr(r.lib,name).argtypes
        getattr(f,name).restype=getattr(r.lib,name).restype
    return f

if __name__=='__main__':
    label='none' if sys.argv[1:]==['--control'] else 'spread'
    mode='precise_control' if label=='none' else 'precise'
    result=r.run(label,lib=make(),make_table=better,lookup=index,mode=mode)
    save(mode+'_repair',result)
    print(result)
