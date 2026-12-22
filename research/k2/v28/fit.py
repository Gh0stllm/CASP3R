"""Fit language logits with distillation, and fit numeric residuals using only train.json."""
from student import *
import torch,sys
from torch import nn
from torch.nn import functional as F
from tokenizers import Tokenizer
torch.set_num_threads(4)
torch.manual_seed(2801)

def dataset(rows,checked):
    source=sorted({i for r in rows for i in r['ids']+r['tokens']})
    out=sorted({i for r in rows for i in r['tokens']})
    incoming=np.zeros(vocab+1,dtype='int32')
    incoming[source]=np.arange(1,len(source)+1)
    outgoing={k:j for j,k in enumerate(out)}
    xs=[];ys=[];soft=[];math=[]
    for r in rows:
        prefix=list(r['ids'])
        tokens=list(zip(r['tokens'],r['top'],r['delta']))
        if arithmetic(r['prompt']) and checked:
            correct=checked[truth(r['prompt'])]
            if list(r['tokens'][:2])!=correct:tokens=tokens[:2]
            tokens[:2]=[(t,[t],[0.]) for t in correct]
        for tok,top,d in tokens:
            xs.append(padded(prefix))
            ys.append(outgoing[tok])
            scores=np.zeros(len(out),dtype=np.float32)
            for k,delta in zip(top,d):
                if k in outgoing:scores[outgoing[k]]=np.exp(delta/1.3)
            soft.append(scores/scores.sum())
            math.append(arithmetic(r['prompt']))
            if tok==1:break
            prefix.append(tok)
    return incoming,out,torch.LongTensor(incoming[xs]),torch.LongTensor(ys),torch.tensor(np.stack(soft)),torch.tensor(math)

class Net(nn.Module):
    def __init__(self,n,m):
        super().__init__()
        self.embed=nn.Embedding(n,dim,padding_idx=0)
        self.l1=nn.Linear((ctx+1)*dim,width)
        self.l2=nn.Linear(width,m)
    def forward(self,x):
        b=self.embed(x)
        h=self.l1(torch.cat([b.flatten(1),b.sum(1)/3],1))
        return self.l2(F.relu(h))

def language(rows,checked):
    imap,tokens,x,y,soft,num=dataset(rows,checked)
    n=int(imap.max())+1
    net=Net(n,len(tokens))
    optimizer=torch.optim.AdamW(net.parameters(),lr=0.008,weight_decay=0.012)
    trace=[]
    for epoch in range(100):
        optimizer.param_groups[0]['lr']=0.0005+0.008*(1+math.cos(math.pi*epoch/100))/2
        order=torch.randperm(len(y))
        for idx in order.split(256):
            logits=net(x[idx])
            hard=F.cross_entropy(logits,y[idx],reduction='none')
            dist=-(F.log_softmax(logits/1.3,dim=1)*soft[idx]).sum(1)
            loss=((0.8*hard+0.2*dist)*torch.where(num[idx],0.28,1.)).mean()
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
        if epoch%10==0 or epoch==99:
            with torch.no_grad():
                acc=(net(x).argmax(1)==y).float()
                trace.append(dict(epoch=epoch+1,language=float(acc[~num].mean()),arithmetic=float(acc[num].mean())))
                print(trace[-1],flush=True)
    e,w,b,v,c=[p.detach().numpy() for p in net.parameters()]
    # Fold the bag of tokens into each position so the EVM needs only one matrix.
    a=w[:,:ctx*dim]+np.tile(w[:,ctx*dim:]/3,(1,ctx))
    emb,es=quant(e)
    hidden,ws=quant(a)
    head,vs=quant(v)
    bias=np.rint(b/(es*ws)).astype('int32')
    offset=np.rint(c/(es*ws*vs)).astype('int32')
    report=dict(seed=2801,epochs=100,input_types=n-1,output_types=len(tokens),
                examples=len(rows),positions=len(y),training=trace,logit_unit=es*ws*vs,
                parameters=sum(p.numel() for p in net.parameters()))
    return dict(imap=imap,tokens=np.array(tokens),emb=emb,hidden=hidden,bias=bias,head=head,offset=offset),report

def numeric(rows,metadata):
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    numbers=[tok.encode(str(i),add_special_tokens=False).ids for i in range(64)]
    assert all(len(row)==1 for row in numbers)
    labels=[row[0] for row in numbers]
    cases=[r for r in rows if arithmetic(r['prompt'])]
    ops=sorted({r['ids'][2] for r in cases})
    assert len(ops)==2
    lookup={t:i for i,t in enumerate(labels)}
    result={'number_ids':np.array(labels),'operators':np.array(ops),'fourier':basis()}
    counts=[]
    for op in ops:
        group=[r for r in cases if r['ids'][2]==op]
        X=[];Y=[];T=[];L=[]
        for r in group:
            ids=r['ids']
            assert len(ids)==6
            a,b=lookup[ids[1]],lookup[ids[4]]
            X.append(features(a,b).astype('float64')/(127**2))
            Y.append(truth(r['prompt']))
            T.append(lookup.get(r['tokens'][1],64) if r['tokens'][0]==222 else 64)
            L.append(np.r_[np.eye(64)[a],np.eye(64)[b]])
        counts.append(dict(token=op,n=len(Y),teacher_correct=int(np.sum(np.array(Y)==T))))
        for key,Z,targets in [('linear',L,Y),('teacher',X,T),('checked',X,Y)]:
            z=np.array(Z)
            design=torch.from_numpy(z)
            Ymat=torch.from_numpy(np.eye(65)[targets][:,:64])
            mat=design.T@design+0.25*torch.eye(128,dtype=torch.double)
            rhs=design.T@Ymat
            solved=torch.linalg.solve(mat,rhs)
            assert torch.isfinite(solved).all() and float((mat@solved-rhs).abs().max())<1e-8
            weights=solved.numpy()
            result.setdefault(key,[]).append(weights.T)
    metadata['numeric_train']=counts
    for key in ('linear','teacher','checked'):
        coeff,s=quant(np.stack(result[key]))
        result[key]=coeff
        unit=1 if key=='linear' else 127**2
        # Convert a learned unit score to a 64-logit residual.
        result[key+'_gain']=np.array(round(64*s/metadata['logit_unit']/unit*65536),dtype='int64')
    return result

if __name__=='__main__':
    train=load('train')
    pilot='--pilot' in sys.argv
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    checked=None if pilot else [tok.encode(' '+str(i),add_special_tokens=False).ids for i in range(64)]
    arrays,metadata=language(train,checked)
    arrays.update(numeric(train,metadata))
    dest=scratch/'pilot' if pilot else scratch
    dest.mkdir(exist_ok=True)
    np.savez(dest/'model.npz',**arrays)
    metadata['array_hashes']={k:hsh(a.tobytes()) for k,a in arrays.items()}
    save('pilot_fit' if pilot else 'fit',metadata)
    print(metadata['numeric_train'])
