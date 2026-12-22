"""Offline full-vocabulary ablation. Frozen K2 geometry plus an int8 learned context map."""
from student import *
from assess import read_model, predict
import sys
sys.path.insert(0,str(here.parent/'v27'))
from common import source,torch,F,Tokenizer
torch.set_num_threads(5)
def lift(x,interact):
    # A token interacts with its neighbors through an elementwise product.
    # The shift, shape and arithmetic are fixed for all context lengths.
    if interact:
        cross=x*(x.sum(1,keepdim=True)-x)
        x=torch.cat((x,torch.floor(cross/32)),1)
    return x.flatten(1)


def compress(w,rank):
    x=w.float()
    x=x-x.mean(0)
    vals,vecs=torch.linalg.eigh(x.T@x)
    r=vecs[:,-rank:]
    # Canonicalize the arbitrary sign of each principal axis.
    r=r*r[r.abs().argmax(0),torch.arange(rank)].sign()
    y=F.normalize(x@r)
    assert y.shape==(vocab,rank)
    return quant(y.numpy())[0],float(vals[-rank:].sum()/vals.sum())

def fit(rank,interact):
    model=source()[1]
    emb,ie=compress(model['model.embed_tokens'],rank)
    out,oe=compress(model['lm_head'],rank)
    print('retained variance',ie,oe,flush=True)
    emb=np.vstack([emb,np.zeros((1,rank),dtype='int8')])
    seq=[]
    targets=[]
    y=torch.from_numpy(out).float()
    for r in load('train'):
        if arithmetic(r['prompt']):continue
        h=r['ids'].copy()
        for tok,top,d in zip(r['tokens'],r['top'],r['delta']):
            seq.append(padded(h))
            soft=F.softmax(torch.tensor(d)/1.3,dim=0)@y[top]
            targets.append(.8*y[tok]+.2*soft)
            h.append(tok)
            if tok==1:break
    X=lift(torch.from_numpy(emb).float()[seq],interact)
    Y=torch.stack(targets)
    # Augment position-specific inputs with a shared projection over the context.
    X=torch.cat((X,X.view(len(seq),-1,rank).sum(1)/2),1)
    dual=X.shape[1]>X.shape[0]
    a=X@X.T if dual else X.T@X
    reg=.05*a.diag().sum()/X.shape[1]
    a.diagonal().add_(reg)
    z=X.T@torch.linalg.solve(a,Y) if dual else torch.linalg.solve(a,X.T@Y)
    assert torch.isfinite(z).all()
    z=z[:-rank]+z[-rank:].repeat(ctx*(1+int(interact)),1)/2
    bridge=quant(z.numpy())[0]
    # A single scale on each tensor cancels in argmax. Padding is implicit.
    data=dict(emb=emb[:-1],out=out,bridge=bridge)
    np.savez(scratch/f'transfer-{rank}-{int(interact)}.npz',**data)
    return data,dict(interact=interact,rank=rank,context=ctx,examples=len(seq),vocabulary=vocab,
        input_variance=ie,output_variance=oe,bytes=sum(v.nbytes for v in data.values()),
        hashes={k:hsh(v.tobytes()) for k,v in data.items()})

def generate(data,histories,rank,interact):
    emb=np.vstack([data['emb'],np.zeros((1,rank),dtype='int8')])
    # Float64 GEMMs compute the same integer scores here. All absolute partial
    # sums are bounded even after lifting the features, as checked below.
    assert (127+(127**2*(ctx-1)//32+1))*127**2*ctx*rank**2 < 2**53
    w=torch.from_numpy(data['bridge']).double()
    head=torch.from_numpy(data['out']).double().T.contiguous()
    result=[[] for h in histories]
    for step in range(4):
        ids=[padded(h+o) for h,o in zip(histories,result)]
        x=lift(torch.from_numpy(emb[ids]).double(),interact)
        top=((x@w)@head).argmax(1).tolist()
        for o,t in zip(result,top):
            if not o or o[-1]!=1:o.append(t)
    return result

def main(rank,interact):
    data,meta=fit(rank,interact)
    small=read_model()
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    cases=[r for r in load('test')+load('blind') if not arithmetic(r['prompt'])]+load('transfer_test')
    assert len(cases)==119 and len(set(r['prompt'] for r in cases))==119
    test={tuple(r['ids']) for r in cases}
    assert not test&{tuple(r['ids']) for r in load('train')}
    output=generate(data,[r['ids'] for r in cases],rank,interact)
    rows=[]
    emitted=set(small['tokens'])
    for r,t in zip(cases,output):
        row=dict(prompt=r['prompt'],ids=r['ids'],k2=r['tokens'],compact=predict(small,r['ids'],'off'),full=t,
                 missing_input=bool((small['imap'][r['ids']]==0).any()),
                 missing_target=any(v not in emitted for v in r['tokens']))
        for key in ['k2','compact','full']:row[key+'_text']=tok.decode(row[key])
        rows.append(row)
    report={}
    for name,g in [('previous',rows[:71]),('new',rows[71:]),('near',rows[71:95]),('far',rows[95:])]:
        report[name]=dict(n=len(g),missing_input=sum(r['missing_input'] for r in g),missing_target=sum(r['missing_target'] for r in g))
        for k in ['compact','full']:
            report[name][k]=dict(first=sum(r[k][0]==r['k2'][0] for r in g),
                                 four=sum(r[k]==r['k2'] for r in g))
    print(meta,report)
    if rank==256 and not interact:
        save('transfer',dict(fit=meta,metrics=report,rows=rows))
    else:
        save(f'transfer{rank}'+('_cross' if interact else ''),dict(fit=meta,metrics=report,
             rows=[dict(full=r['full'],full_text=r['full_text']) for r in rows]))
if __name__=='__main__':
    for rank in (256,512):
        for interact in (False,True):main(rank,interact)
