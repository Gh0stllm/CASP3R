"""Independent greedy reference using K2's original BF16 tensors and CPU float32 math."""
from pathlib import Path
import json,sys,hashlib,math,os,re
from jinja2.sandbox import ImmutableSandboxedEnvironment
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'v27'))
import evaluate as ev
import torch,torch.nn.functional as F
from evaluate import norm
from archive import revision,digest
torch.set_grad_enabled(False)
tok=ev.Tokenizer.from_file(str(ev.cache/'tokenizer.json'))
meta=json.loads((ev.cache/'info.json').read_text())
assert meta['sha']==revision
c=meta['config']
en=ImmutableSandboxedEnvironment(trim_blocks=True,lstrip_blocks=True,extensions=['jinja2.ext.loopcontrols'])
def fail(msg):raise ValueError(msg)
en.globals['raise_exception']=fail
tpl=en.from_string(re.sub(r'\{%-?\s*(?:end)?generation\s*-?%\}','',c['chat_template_jinja']))
def chat(msgs):
    text=tpl.render(messages=[dict(role='user' if i%2==0 else 'assistant',content=m,**({'think_faster':''} if i%2 else {})) for i,m in enumerate(msgs)],add_generation_prompt=True,reasoning_effort='low',**c['tokenizer_config'])
    return tok.encode(text,add_special_tokens=False).ids

def run(dialogues,weights,limit=70):
    assert 0<limit<=512
    batch=[chat(m) for m in dialogues]
    assert max(map(len,batch))+limit-1<=8192
    b=len(batch);n=max(map(len,batch));left=torch.tensor([n-len(row) for row in batch])
    inp=torch.tensor([[0]*(n-len(row))+row for row in batch])
    ks=[torch.empty((b,8,n+limit,64)) for _ in range(28)];vs=[torch.empty_like(t) for t in ks]
    done=[False]*b;out=[[] for _ in batch];seen=0
    corr=lambda n:32*math.log(8192/(n*2*math.pi))/math.log(1e6)
    low,high=math.floor(corr(128)),math.ceil(corr(4))
    ramp=((torch.arange(32).float()-low)/(high-low)).clamp(0,1)
    f=1./(1e6**(torch.arange(32).float()/32.))
    angles=torch.outer(torch.arange(n+limit).float(),f*(1-ramp)+f/16*ramp).repeat(1,2)
    cos=angles.cos();sin=angles.sin()
    for t in range(limit):
        steps=inp.shape[1];idx=torch.arange(seen,seen+steps);pos=(idx[None,:]-left[:,None]).clamp_min(0)
        C=cos[pos][:,None];S=sin[pos][:,None]
        end=seen+steps;cols=torch.arange(end)
        ok=(cols[None,None,:]>=left[:,None,None])&(cols[None,None,:]<=idx[None,:,None])
        mask=torch.zeros((b,1,steps,end));mask.masked_fill_(~ok[:,None],-1e30)
        x=weights['model.embed_tokens'][inp]
        for i in range(28):
            prefix='model.layers.%d.'%i
            def mat(x,key):return F.linear(x,weights[prefix+key])
            a=norm(x,weights[prefix+'input_layernorm'])
            def project(k):return mat(a,'self_attn.'+k+'_proj').view(b,steps,-1,64).transpose(1,2)
            def rotate(x):
                a1,a2=x.chunk(2,-1)
                return (x*C+torch.cat([-a2,a1],-1)*S)*1.2772588722239782
            q=rotate(project('q'))
            ks[i][:,:,seen:end]=rotate(project('k'));vs[i][:,:,seen:end]=project('v')
            score=q@ks[i][:,:,:end].repeat_interleave(4,1).transpose(-1,-2)/8
            y=(score+mask).softmax(-1)@vs[i][:,:,:end].repeat_interleave(4,1)
            x=x+mat(y.transpose(1,2).reshape(b,steps,2048),'self_attn.o_proj')
            a=norm(x,weights[prefix+'post_attention_layernorm'])
            x=x+mat(F.silu(mat(a,'mlp.gate_proj'))*mat(a,'mlp.up_proj'),'mlp.down_proj')
        scores=F.linear(norm(x[:,-1],weights['model.norm']),weights['lm_head'])
        assert torch.isfinite(scores).all()
        inp=scores.argmax(1)[:,None]
        if t<2:
            ref=ev.next_scores(weights,[a+o for a,o in zip(batch,out)])
            assert inp.flatten().tolist()==ref.argmax(1).tolist()
        seen=end
        for j,a in enumerate(inp.flatten().tolist()):
            if done[j]:continue
            out[j].append(a)
            if a in (1,64019) or len(batch[j])+len(out[j])>=8193:done[j]=True
        if all(done):break
    results=[]
    for m,ids,o in zip(dialogues,batch,out):
        msg=tok.decode(o[o.index(64053)+1:]).strip() if 64053 in o else ''
        row=dict(prompt=m[-1],input_tokens=len(ids),output_tokens=len(o),answer=msg,completed=o[-1] in (1,64019),token_digest=hashlib.sha256(b''.join(i.to_bytes(32,'big') for i in o)).hexdigest())
        print(row)
        results.append(row)
    return results

if __name__=='__main__':
    from example import story,questions,frame
    weights={k:v.float() for k,v in ev.read('original').items()}
    turns=[]; history=story.copy()
    for q in questions:
        [row]=run([frame(history,q)],weights)
        turns.append(row)
        history.extend([q,row['answer']])
        (base/'results/reference.json').write_text(json.dumps(dict(checkpoint=digest,turns=turns),indent=2,ensure_ascii=False)+'\n')
        if not row['completed'] or not row['answer']:break
