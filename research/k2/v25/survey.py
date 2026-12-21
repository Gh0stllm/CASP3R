"""All-matrix pilot of deterministic generators in the BF16 magnitude lattice."""
import json,sys,os
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v24'))
from state import matrices,prior,checkpoint
def entropy(freq):
    p=freq[freq>0]/freq.sum()
    return float(-(p*np.log2(p)).sum())

def base(x):
    # Least-squares additive predictor. Integer centering is deterministic.
    a=(x&32767).astype('int32')
    n,w=a.shape
    row=((a.sum(1)+w//2)//w).astype('int32')
    col=((a.sum(0)-int(row.sum())+n//2)//n).astype('int32')
    return row, col

def survey():
    count={}
    prev={}
    samples=0
    def probe(name,a,b=0):
        err=(a^b) if name.endswith('_xor') else (((a&32767)-(b&32767))&32767)|((a^b)&32768)
        f=np.bincount(err.reshape(-1),minlength=65536)
        if name not in count:count[name]=np.zeros(65536,dtype=np.int64)
        count[name]+=f
    source=sorted(matrices(),key=lambda a:int(a[0].split('.')[2]) if a[0].startswith('model.layers.') else -1)
    for name,x in source:
        r,c=base(x)
        samples+=len(r)+len(c)
        for j in range(0,len(r),512):
            a=x[j:j+512].astype('int32')
            probe('raw',a)
            probe('row',a,r[j:j+len(a),None])
            probe('column',a,c[None,:]+int(np.rint(r.mean())))
            probe('additive',a,r[j:j+len(a),None]+c[None,:])
            probe('left_raw',a[:,1:])
            probe('left_xor',a[:,1:],a[:,:-1])
            if name.startswith('model.layers.'):
                key='.'.join(name.split('.')[3:])
                i=int(name.split('.')[2])
                if i>0:
                    other=prev[key,i-1][j:j+512].astype('int32')
                    probe('previous_layer_raw',a)
                    probe('previous_layer_xor',a,other)
                    probe('previous_layer_delta',a,other)
        if name.startswith('model.layers.'): prev[key,i]=x
    return count,samples
if __name__=='__main__':
    c,s=survey()
    out=dict(checkpoint=prior['checkpoint'],coefficients=s,tests={})
    for k,v in c.items():
        out['tests'][k]=dict(n=int(v.sum()),zero_error=int(v[0]),bits=entropy(v),sign_one=int(v[32768:].sum()))
    print(out)
    (here/'results/survey.json').write_text(json.dumps(out,indent=2)+'\n')
