"""Compare exact fixed-width exception records using actual gap sequences."""
import numpy as np,os,json
from pathlib import Path
here=Path(__file__).resolve().parent
cache=Path(os.environ['K2CACHE'])
def survey():
    source=cache/'restored.safetensors'
    with source.open('rb') as f:
        meta=json.loads(f.read(int.from_bytes(f.read(8),'little')))
        base=f.tell()
    data=np.memmap(source,dtype='<u2',mode='r',offset=base)
    shapes=[v for k,v in sorted(meta.items(),key=lambda kv:kv[1]['data_offsets'][0])
           if len(v['shape'])==2 and 'embed_tokens' not in k]
    sel=np.load(cache/'v30/fit.npz')['selectors']
    anchor=np.load(cache/'v30/fit.npz')['base']
    cases={(g,s):[0,0,0] for g in range(6,10) for s in range(4,9)}
    for i,t in enumerate(shapes):
        w=t['shape'][1]
        size=w*(8 if w==5120 else 32)
        a,b=t['data_offsets']
        v=data[a//2:b//2]
        ids=np.flatnonzero(sel[i,v])
        keys=sel[i,v[ids]]
        missing=np.count_nonzero((anchor[i,v]==0)&(sel[i,v]==0)&(v!=0))
        for s in range(4,9):
            loc=ids[keys<1<<s]
            group=loc//size
            start=group*size
            gap=loc-np.maximum(np.r_[0,loc[:-1]],start)
            for g in range(6,10):
                extra=(np.maximum(gap-1,0)//((1<<g)-1))
                records=np.bincount(group,weights=1+extra,minlength=len(v)//size).astype(np.int64)
                # align to 8 bytes for the v30 loader
                align=64//np.gcd(64,g+s)
                padded=(records+align-1)//align*align
                c=cases[g,s]
                c[0]+=int(padded.sum())
                c[1]+=int(len(ids)-len(loc)+missing)
                c[2]+=int(len(loc))
    out=[]
    for (g,s),(n,k,v) in cases.items():
        out.append(dict(gap=g,selector=s,records=n,padding=n-v,literals=k,bytes=n*(g+s)//8+4*k))
    out.sort(key=lambda z:z['bytes'])
    (here/'results/survey.json').write_text(json.dumps(out,indent=2)+'\n')
    for r in out[:9]:print(r)
if __name__=='__main__':survey()
