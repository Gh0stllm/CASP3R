"""CPU greedy teacher with batched incremental KV. No teacher forcing at evaluation."""
import json,sys,time,hashlib,os
from pathlib import Path
from corpus import here,prompts
sys.path.insert(0,str(here.parent/'v27'))
from common import source,torch,Tokenizer,cache,digest,F,norm,rope
scratch=cache/'v28'
scratch.mkdir(exist_ok=True)
torch.set_num_threads(6)
@torch.inference_mode()
def sample(w,seq):
    b=len(seq)
    n=len(seq[0])
    assert all(len(x)==n for x in seq)
    ids=torch.tensor(seq)
    kv=[]
    mask=torch.ones(n,n,dtype=torch.bool).triu(1)
    outputs=[]
    def rotate(z,pos):
        x=z.flatten(0,1)
        if pos:
            x=F.pad(x,(0,0,pos,0))
        return rope(x)[:,pos:].reshape(z.shape)
    for step in range(4):
        x=w['model.embed_tokens'][ids]
        t=ids.shape[1]
        pos=n+step-1 if step else 0
        for i in range(28):
            base='model.layers.%d.'%i
            def linear(x,key):return F.linear(x,w[base+key])
            a=norm(x,w[base+'input_layernorm'])
            def proj(k):return linear(a,'self_attn.'+k+'_proj').view(b,t,-1,64).transpose(1,2)
            q,k,v=rotate(proj('q'),pos),rotate(proj('k'),pos),proj('v')
            if step:
                k=torch.cat((kv[i][0],k),2)
                v=torch.cat((kv[i][1],v),2)
                kv[i]=(k,v)
            else:kv.append((k,v))
            score=q@k.repeat_interleave(4,1).transpose(-1,-2)/8
            if step==0:score.masked_fill_(mask,-torch.inf)
            y=score.softmax(-1)@v.repeat_interleave(4,1)
            x=x+linear(y.transpose(1,2).reshape(b,t,2048),'self_attn.o_proj')
            a=norm(x,w[base+'post_attention_layernorm'])
            x=x+linear(F.silu(linear(a,'mlp.gate_proj'))*linear(a,'mlp.up_proj'),'mlp.down_proj')
        logits=F.linear(norm(x[:,-1],w['model.norm']),w['lm_head'])
        top=logits.topk(8)
        ids=top.indices[:,:1]
        outputs.append((top.indices.tolist(),(top.values-top.values[:,:1]).tolist()))
    return [dict(ids=seq[j],tokens=[out[0][j][0] for out in outputs],top=[out[0][j] for out in outputs],
                 delta=[[round(v,4) for v in out[1][j]] for out in outputs]) for j in range(b)]

def main():
    start=time.monotonic()
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    train,test=prompts()
    alltext=train+test
    seq=[tok.encode('<|begin_of_text|>'+p,add_special_tokens=False).ids for p in alltext]
    assert len(set(map(tuple,seq)))==len(seq)
    w={k:v.float() for k,v in source()[1].items()}
    order=sorted(set(map(len,seq)),key=lambda l:-sum(len(s)==l for s in seq))
    rows={}
    for n in order:
        indices=[j for j,v in enumerate(seq) if len(v)==n]
        for i in range(0,len(indices),192):
            ix=indices[i:i+192]
            dest=scratch/('teacher_%03d_%04d.json'%(n,i))
            if dest.exists():
                data=json.loads(dest.read_text())
                assert [x['ids'] for x in data]==[seq[j] for j in ix]
            else:
                data=sample(w,[seq[j] for j in ix])
                dest.write_text(json.dumps(data))
            rows.update(zip(ix,data))
            print(len(rows),len(seq),n,round(time.monotonic()-start,2),flush=True)
    for split,first,count in [('train',0,len(train)),('test',len(train),len(test))]:
        data=[dict(rows[j],prompt=alltext[j]) for j in range(first,first+count)]
        (scratch/(split+'.json')).write_text(json.dumps(data))
    control=json.loads((here.parent/'v27/results/answers.json').read_text())['original']
    assert [r['tokens'] for r in data[:16]]==control['tokens']
    meta=dict(checkpoint=digest,train=len(train),test=len(test),unique=len(seq),max_len=max(map(len,seq)),
              prompt_sha256=hashlib.sha256(json.dumps(alltext).encode()).hexdigest())
    (here/'results/teacher.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta)
if __name__=='__main__':main()
