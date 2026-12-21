"""CPU reference for the dense K2 checkpoint, float32 inference from BF16 weights."""
from archive import *
import torch,math
import torch.nn.functional as F
from tokenizers import Tokenizer
torch.set_num_threads(4)
prompts=['The capital of France is Paris. The capital of Japan is','The native currency of Ethereum is']
def norm(x,w):return x*torch.rsqrt(x.square().mean(-1,keepdim=True)+1.e-6)*w
def rope(x):
    corr=lambda n:32*math.log(8192/(n*2*math.pi))/math.log(1e6)
    low,high=math.floor(corr(128)),math.ceil(corr(4))
    ramp=((torch.arange(32).float()-low)/(high-low)).clamp(0,1)
    f=1./(1e6**(torch.arange(32).float()/32.))
    omega=f*(1-ramp)+f/16*ramp
    angles=torch.outer(torch.arange(x.shape[1]).float(),omega).repeat(1,2)
    a,b=x.chunk(2,-1)
    return (x*angles.cos()+torch.cat([-b,a],-1)*angles.sin())*1.2772588722239782
@torch.inference_mode()
def main():
    path=cache/'restored.safetensors'
    assert hashfile(path)==digest
    with open(path,'rb') as z:
        ns=int.from_bytes(z.read(8),'little');meta=json.loads(z.read(ns))
    m=np.memmap(path,mode='c',dtype='<u2',offset=ns+8)
    def get(name):
        v=meta[name+'.weight'];l,r=v['data_offsets']
        return torch.from_numpy(m[l//2:r//2]).view(torch.bfloat16).reshape(v['shape']).float()
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    data=[]
    prompt=os.getenv('PROMPT',prompts[1])
    ids=tok.encode(prompt,add_special_tokens=False).ids
    nstart=len(ids)
    for step in range(int(os.getenv('STEPS','7'))):
        x=get('model.embed_tokens')[ids]
        n=len(ids)
        for i in range(28):
            base='model.layers.%d.'%i
            def mat(x,key):return F.linear(x,get(base+key))
            a=norm(x,get(base+'input_layernorm'))
            def project(k):return mat(a,'self_attn.'+k+'_proj').view(n,-1,64).transpose(0,1)
            q,k,v=rope(project('q')),rope(project('k')),project('v')
            score=q@k.repeat_interleave(4,0).transpose(1,2)/8
            causal=torch.ones(n,n,dtype=torch.bool).triu(1)
            y=score.masked_fill(causal,-torch.inf).softmax(-1)@v.repeat_interleave(4,0)
            x=x+mat(y.transpose(0,1).reshape(n,2048),'self_attn.o_proj')
            a=norm(x,get(base+'post_attention_layernorm'))
            x=x+mat(F.silu(mat(a,'mlp.gate_proj'))*mat(a,'mlp.up_proj'),'mlp.down_proj')
        act=norm(x[-1],get('model.norm'))
        scores=get('lm_head')@act
        top=scores.topk(5).indices.tolist()
        data.append(dict(winner=top[0],top5=top,logit=float(scores[top[0]]),margin=float(scores[top[0]]-scores[top[1]])))
        ids.append(top[0])
        if top[0]==1:break
    print(ids,tok.decode(ids))
    save(os.getenv('NAME','sequence')+'_cpu',dict(prompt=prompt,tokens=ids[nstart:],full_text=tok.decode(ids),steps=data))
if __name__=='__main__':main()
