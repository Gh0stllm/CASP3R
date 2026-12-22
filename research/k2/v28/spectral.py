"""Fit a shared readout in the frequency domain. Inference only needs integer products."""
from assess import read_model,advance
from student import *
from tokenizers import Tokenizer

def learn(m,rows):
    nums=m['number_ids'].tolist()
    ops=m['operators'].tolist()
    t=m['fourier']/127.
    fit=[]
    for op in ops:
        records=[r for r in rows if arithmetic(r['prompt']) and r['ids'][2]==op]
        # Learn the joint phase at each frequency from verified training targets.
        x=np.array([features(nums.index(r['ids'][1]),nums.index(r['ids'][4])) for r in records],dtype='float64').reshape(-1,32,4)/(127**2)
        y=t[[truth(r['prompt']) for r in records]]
        z=np.stack([np.linalg.lstsq(x[:,i],y[:,i],rcond=1e-7)[0] for i in range(32)])
        assert np.isfinite(z).all()
        fit.append(z)
    coeff,scale=quant(np.stack(fit))
    # Read common formatting from verified training examples. No prompt or answer table.
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    grammar=set()
    for r in rows:
        if arithmetic(r['prompt']):
            ix=r['ids']
            answer=tok.encode(' '+str(truth(r['prompt'])),add_special_tokens=False).ids
            assert len(answer)==2 and answer[1]==nums[truth(r['prompt'])]
            grammar.add((ix[0],ix[3],ix[5],answer[0]))
    assert len(grammar)==1
    return coeff.astype('int64'),scale,list(grammar.pop())

def specialist(m,ids,z,g):
    if len(ids) not in (6,7) or [ids[0],ids[3],ids[5]]!=g[:3] or (len(ids)==7 and ids[6]!=g[3]):return None
    nums=m['number_ids'].tolist()
    ops=m['operators'].tolist()
    if ids[1] not in nums or ids[4] not in nums or ids[2] not in ops:return None
    a,b=nums.index(ids[1]),nums.index(ids[4])
    # Refuse to route outside the 64-element domain. The gate never supplies the result.
    if (ids[2]==ops[0] and a<b) or (ids[2]==ops[1] and a>63-b): return None
    if len(ids)==6:return g[3]
    emb=m['fourier']
    v=(emb[a,:,:,None]*emb[b,:,None,:]).reshape(32,4)
    y=(v[:,:,None]*z[ops.index(ids[2])]).sum(1)
    return nums[int((emb*y).sum((1,2)).argmax())]

def generate(m,ids,z,g):
    out=[]
    for _ in range(4):
        h=ids+out
        ans=specialist(m,h,z,g)
        if ans is None:ans=advance(m,h,'off')
        out.append(ans)
        if ans==1:break
    return out

def challenge():
    import random
    # Distinct from both prior test sets. Both outputs in [0, 63].
    pairs=random.Random(2802).sample([(a,b) for a in range(48,62) for b in range(1,64-a)],32)
    return [f'{a} {op} {b} =' for a,b in pairs for op in ['+','-']]

def main():
    m=read_model()
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    assert [tok.decode([int(n)]) for n in m['operators']]==[' -',' +']
    train=load('train')
    z,scale,g=learn(m,train)
    np.savez(scratch/'spectral.npz',z=z,g=np.array(g))
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    data=load('test')+load('blind')+load('extra')
    assert len(set(r['prompt'] for r in train+data))==len(train)+len(data)
    rows=[]
    for r in data:
        pred=generate(m,r['ids'],z,g)
        row=dict(text=tok.decode(pred),output=pred,exact=pred==r['tokens'])
        if arithmetic(r['prompt']):
            target=' '+str(truth(r['prompt']))
            row.update(value=tok.decode(pred[:2])==target,k2_value=tok.decode(r['tokens'][:2])==target)
        rows.append(row)
    metrics={}
    for name,lo,hi in [('v27',0,16),('fresh',16,48),('small',48,112),('blind',112,136),('larger',136,200),('extra',200,264)]:
        s=rows[lo:hi]
        metrics[name]=dict(n=len(s),four=sum(x['exact'] for x in s))
        if len(s)==64:
            metrics[name].update(student=sum(x['value'] for x in s),k2=sum(x['k2_value'] for x in s))
    print(metrics)
    save('spectral',dict(coeff_sha256=hsh(z.astype('int8').tobytes()),format=g,scale=scale,metrics=metrics,rows=rows,
                         extra=[dict(prompt=x['prompt'],ids=x['ids'],tokens=x['tokens']) for x in data[200:]]))

if __name__=='__main__':main()
