"""Fixed-point inference and held-out continuations. No teacher inputs beyond each prompt."""
from student import *
import sys
from tokenizers import Tokenizer

def read_model(pilot=False):
    fit=json.loads((here/'results'/('pilot_fit.json' if pilot else 'fit.json')).read_text())
    with np.load(scratch/('pilot/model.npz' if pilot else 'model.npz')) as f:
        assert all(hsh(f[k].tobytes())==v for k,v in fit['array_hashes'].items())
        return {k:f[k].astype('int64') for k in f.files}
def advance(m,ids,branch):
    p=padded(ids)
    e=m['emb'][m['imap'][p]].ravel()
    x=np.maximum(m['hidden']@e+m['bias'],0)
    logits=m['head']@x+m['offset']
    nums={int(t):i for i,t in enumerate(m['number_ids'])}
    if branch!='off' and p[-6] in nums and p[-3] in nums and p[-5] in m['operators']:
        a,b=nums[p[-6]],nums[p[-3]]
        op=int(p[-5]==m['operators'][1])
        if branch=='linear':
            z=np.zeros(128,dtype='int64')
            z[[a,b+64]]=1
        else:
            t=m['fourier']
            z=(t[a,:,:,None]*t[b,:,None,:]).ravel()
        d=(m[branch][op]@z)*m[branch+'_gain']>>16
        for j,k in enumerate(m['tokens']):
            if k in nums:logits[j]+=d[nums[k]]
    return int(m['tokens'][int(logits.argmax())])
def predict(m,ids,branch):
    out=[]
    for _ in range(4):
        out.append(advance(m,ids+out,branch))
        if out[-1]==1:break
    return out

def main():
    pilot='--pilot' in sys.argv
    m=read_model(pilot)
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    test=load('test')+([] if pilot else load('blind'))
    train=load('train')
    def pair(p):return tuple(sorted(map(int,p.split()[:3:2])))
    assert not {pair(r['prompt']) for r in train if arithmetic(r['prompt'])}&{pair(r['prompt']) for r in test if arithmetic(r['prompt'])}
    rows=[]
    for i,r in enumerate(test):
        p=r['prompt']
        answers={k:predict(m,r['ids'],k) for k in ['off','linear','teacher','checked']}
        answers['k2']=r['tokens']
        text={k:tok.decode(v) for k,v in answers.items()}
        row=dict(prompt=p,ids=r['ids'],outputs=answers,text=text)
        if arithmetic(p):
            row['correct']={k:(tok.decode(v[:2])==' '+str(truth(p))) for k,v in answers.items()}
        rows.append(row)
    stats={}
    groups=[('original16',rows[:16]),('fresh32',rows[16:48]),('pairs64',rows[48:112])]
    if not pilot:groups.extend([('blind24',rows[112:136]),('larger64',rows[136:])])
    for name,group in groups:
        stats[name]={}
        for k in text:
            stats[name][k]=dict(first=sum(x['outputs'][k][0]==x['outputs']['k2'][0] for x in group),
                                four=sum(x['outputs'][k]==x['outputs']['k2'] for x in group))
            if name in ('pairs64','larger64'):
                stats[name][k].update(correct=sum(x['correct'][k] for x in group),
                    add=sum(x['correct'][k] for x in group[::2]),sub=sum(x['correct'][k] for x in group[1::2]))
    save('pilot' if pilot else 'assessment',dict(metrics=stats,rows=rows))
    print(stats)
    for row in rows[:20]:print(row['prompt'],repr(row['text']['k2']),repr(row['text']['checked']))
if __name__=='__main__':main()
