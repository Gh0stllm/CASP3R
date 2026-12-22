"""Batched CPU reference. Each candidate continues its own prompt greedily."""
from common import *
prompts=[
    'Hello','The capital of Japan is',
    'The capital of Italy is','2 + 3 =','The native currency of Ethereum is',
    'The opposite of hot is','The chemical formula for water is',
    'The largest planet in our solar system is','A triangle has three',
    'One hour contains 60','The square root of 81 is',
    'The next number in 2, 4, 6, 8,','Monday, Tuesday, Wednesday,',
    'In Python, a function definition starts with','def add(a, b):\n    return',
    'On Ethereum, gas is used to']
def next_scores(weights,batch):
    b=len(batch)
    n=max(map(len,batch))
    ids=torch.tensor([v+[0]*(n-len(v)) for v in batch])
    x=weights['model.embed_tokens'][ids].float()
    mask=torch.ones((n,n),dtype=torch.bool).triu(1)
    for i in range(28):
        base='model.layers.%d.'%i
        def mat(x,key):return F.linear(x,weights[base+key].float())
        a=norm(x,weights[base+'input_layernorm'].float())
        def project(k):return mat(a,'self_attn.'+k+'_proj').view(b,n,-1,64).transpose(1,2)
        def rotate(x):return rope(x.flatten(0,1)).view_as(x)
        q,k,v=rotate(project('q')),rotate(project('k')),project('v')
        score=q@k.repeat_interleave(4,1).transpose(-1,-2)/8
        y=score.masked_fill(mask,-torch.inf).softmax(-1)@v.repeat_interleave(4,1)
        x=x+mat(y.transpose(1,2).reshape(b,n,2048),'self_attn.o_proj')
        a=norm(x,weights[base+'post_attention_layernorm'].float())
        x=x+mat(F.silu(mat(a,'mlp.gate_proj'))*mat(a,'mlp.up_proj'),'mlp.down_proj')
    last=x[torch.arange(b),[len(v)-1 for v in batch]]
    result=F.linear(norm(last,weights['model.norm'].float()),weights['lm_head'].float())
    assert torch.isfinite(result).all()
    return result

def read(label):
    file=src if label=='original' else scratch/(label+'.safetensors')
    expected=digest if label=='original' else json.loads((here/'results'/(label+'.json')).read_text())['expanded']
    assert hashfile(file)==expected
    with file.open('rb') as f:
        size=int.from_bytes(f.read(8),'little')
        meta=json.loads(f.read(size))
    data=np.memmap(file,dtype='<u2',mode='c',offset=size+8)
    weights={}
    for key,e in meta.items():
        a,b=e['data_offsets']
        weights[key[:-7]]=torch.from_numpy(data[a//2:b//2]).view(torch.bfloat16).view(e['shape'])
    return weights

@torch.inference_mode()
def evaluate(label,tok):
    w=read(label)
    batch=[tok.encode('<|begin_of_text|>'+p,add_special_tokens=False).ids for p in prompts]
    n=[len(v) for v in batch]
    finished=set()
    for step in range(4):
        outs=next_scores(w,batch)
        if step==0:first=outs.clone()
        for j,v in enumerate(outs.argmax(1).tolist()):
            if j in finished:continue
            batch[j].append(v)
            if v==1:finished.add(j)
    ids=[v[k:] for v,k in zip(batch,n)]
    return dict(tokens=ids,text=[tok.decode(v) for v in ids]),first

def main():
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    baseline,scores=evaluate('original',tok)
    for j,k in enumerate(('geography','arithmetic'),start=2):
        assert baseline['tokens'][j][:2]==json.loads((here.parent/'v26/results'/(k+'_cpu.json')).read_text())['tokens']
    assert baseline['tokens'][1]==json.loads((here.parent/'v23/results/solo.json').read_text())['runs'][0]['tokens'][:4]
    print('original',baseline['text'])
    report=dict(checkpoint=digest,prompts=prompts,original=baseline,models={})
    for label in ('vectors','rank','combined'):
        row,got=evaluate(label,tok)
        row['first_matches']=int((scores.argmax(1)==got.argmax(1)).sum())
        row['sequence_matches']=sum(a==b for a,b in zip(row['tokens'],baseline['tokens']))
        row['mean_first_kl']=float(F.kl_div(got.double().log_softmax(1),scores.double().softmax(1),reduction='batchmean'))
        row['top5_hits']=int((got.topk(5).indices==scores.argmax(1)[:,None]).any(1).sum())
        report['models'][label]=row
        print(label,row['first_matches'],row['sequence_matches'],row['top5_hits'],row['mean_first_kl'],row['text'][:4])
    save('answers',report)
if __name__=='__main__':main()
