"""Compare coefficient palette sizes and correction formats on all projection matrices."""
from pathlib import Path
import json,sys,os
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v23'))
from layout23 import Run,matrix_groups,np,sha,cache,clock,spec,estimate,limit,u
store=cache/'v29'
store.mkdir(exist_ok=True)
def save(name,r):
    (here/'results'/(name+'.json')).write_text(json.dumps(r,indent=2)+'\n')

def survey(a,groups):
    keys=list(groups)
    values=np.zeros((len(keys),65536),dtype='int64')
    for i,k in enumerate(keys):
        x=a.arr(k).reshape(-1)
        for j in range(0,len(x),1<<21):
            values[i]+=np.bincount(x[j:j+(1<<21)],minlength=65536)
    total=values.sum(0)
    assert total.sum()==spec['weights']
    order=np.argsort(-total,kind='stable')
    order=order[(total[order]>0)&(order!=0)]
    ids=np.r_[np.uint16(0),order].astype('uint16')
    scores=values[:,ids[1:]]
    sorted_values=np.sort(scores,axis=1)[:,::-1]
    counts=[]
    for n in (991,1503,1759,1919,2015,2031,2043,4063):
        counts.append(dict(slots=n,global_exceptions=int(scores[:,n:].sum()),
                  local_exceptions=int(sorted_values[:,n:].sum())))
    save('survey',dict(weights=int(total.sum()),matrices=len(keys),palette=counts))
    print(counts,flush=True)
    np.save(store/'hist.npy',values)
    return ids
if __name__=='__main__':survey(Run(single=True),matrix_groups())
