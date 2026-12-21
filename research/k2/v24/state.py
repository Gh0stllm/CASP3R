"""16-qubit amplitude-state and matrix product state screening, offline only."""
import sys, os, json, hashlib, time
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
checkpoint=Path(os.environ['K2CACHE'])/'restored.safetensors'
prior=json.loads((here.parent/'v23/results/full.json').read_text())
cost=json.loads((here.parent/'v23/results/cost.json').read_text())
assert __debug__

def matrices():
    digest=hashlib.sha256()
    with checkpoint.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<22),b''):digest.update(chunk)
        assert digest.hexdigest()==prior['checkpoint']
        f.seek(0)
        meta=json.loads(f.read(int.from_bytes(f.read(8),'little')))
        offset=f.tell()
    for name,item in sorted(meta.items()):
        if len(item['shape'])!=2: continue
        assert item['dtype']=='BF16' and all(n%256==0 for n in item['shape'])
        yield name,np.memmap(checkpoint,mode='r',dtype='<u2',offset=offset+item['data_offsets'][0],shape=tuple(item['shape']))

def blocks(matrix):
    # Each block uses 8 row bits followed by 8 column bits.
    for j in range(0,len(matrix),256):
        yield np.ascontiguousarray(matrix[j:j+256].reshape(256,-1,256).transpose(1,0,2))

def elements(cap):
    r=[min(1<<i,1<<(16-i),cap) for i in range(17)]
    return sum(2*x*y for x,y in zip(r,r[1:]))

def analyze():
    budget=cost['size']/cost['scenario_eth']
    n=(prior['parameters']-57*1536)//65536
    cap=max(i for i in range(1,257) if elements(i)*2*n<=budget)
    print(n,cap,2*elements(cap)*n,flush=True)
    start=time.perf_counter()
    stats={}
    for idx,(name,x) in enumerate(matrices()):
        ranks=[];upper=[];keep=[];square=[]
        for b in blocks(x):
            f=(b.astype('<u4')<<16).view('<f4').astype('float64')
            norm=np.linalg.norm(f,axis=(1,2))
            assert (norm>0).all() and np.isfinite(norm).all()
            state=f/norm[:,None,None]
            s=np.linalg.svd(state,compute_uv=False)
            p=s*s
            assert np.allclose(p.sum(1),1,rtol=0,atol=1e-11)
            ranks.extend((s>s[:,0:1]*256*np.finfo('float64').eps).sum(1).tolist())
            upper.extend(p[:,:cap].sum(1).tolist())
            keep.extend((1+(np.cumsum(p,1)<.99).sum(1)).tolist())
            square.extend((norm*norm).tolist())
        stats[name]=dict(blocks=len(ranks),full=ranks.count(256),min_rank=min(ranks),
                         mean_keep99=float(np.mean(keep)),mean_upper=float(np.mean(upper)),
                         max_upper=max(upper),energy=sum(square),kept=float(np.dot(square,upper)))
        if idx%25==0: print(idx,time.perf_counter()-start,flush=True)
    assert len(stats)==198 and sum(t['blocks'] for t in stats.values())==n
    result=dict(checkpoint=prior['checkpoint'],tiles=n,qubits=16,values=n*65536,budget_bytes=budget,
                cap=cap,cap_bytes=n*2*elements(cap),next_cap_bytes=n*2*elements(cap+1),
                full=sum(v['full'] for v in stats.values()),min_rank=min(v['min_rank'] for v in stats.values()),
                mean_keep99=sum(v['blocks']*v['mean_keep99'] for v in stats.values())/n,
                weighted_upper=sum(v['kept'] for v in stats.values())/sum(v['energy'] for v in stats.values()),
                mean_upper=sum(v['blocks']*v['mean_upper'] for v in stats.values())/n,
                max_upper=max(v['max_upper'] for v in stats.values()))
    print(result)
    result['matrices']=stats
    (here/'results/ranks.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__': analyze()
