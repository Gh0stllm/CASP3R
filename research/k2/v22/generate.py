"""Run from v22. Stream fixture code once, then use a clean stdlib subprocess."""
import argparse, json, subprocess, sys, tempfile
from fixture import (v,evm,live,Run,sha,slot,u,here,clock,artifact,chain,CAP,spec,control,np)
from client import read,encode

def install(a, groups, measure=None):
    pending=[]
    total=accounts=0
    def put(addr,data,flush=False):
        nonlocal total,accounts
        assert 0<len(data)<24576
        total+=len(data)+1
        accounts+=1
        if measure is not None:
            measure(addr,b'\0'+data)
            return
        pending.append(dict(jsonrpc='2.0',id=addr,method='anvil_setCode',params=[slot(addr),'0x00'+data.hex()]))
        if len(pending)>=32 or flush:
            result=live.send(pending)
            assert sorted(t['id'] for t in result if 'result' in t)==sorted(t['id'] for t in pending)
            pending.clear()
    names=['self_attn.'+s+'_proj' for s in 'qkvo']+['mlp.'+s+'_proj' for s in ('gate','up','down')]
    keys=[f'model.layers.{i}.'+s for i in range(28) for s in names]+['lm_head']
    shapes=[(1536,2048),(1536,512),(1536,512),(2048,1536),(1536,5120),(1536,5120),(5120,1536)]
    assert [groups[k][2:] for k in keys]==shapes*28+[(1536,64256)]
    plan=b''.join(u(groups[k][1]) for k in keys)
    norms=[f'model.layers.{i}.'+s for i in range(28) for s in ('input_layernorm','post_attention_layernorm')]+['model.norm']
    w=[live.q64(a.tensor(k)) for k in norms]
    levels=[[sha(b) for b in w]+[bytes(32)]*7]
    while len(levels[-1])>1:
        t=levels[-1]
        levels.append([sha(t[i]+t[i+1]) for i in range(0,len(t),2)])
    assert levels[-1][0].hex()==control['norm']
    for i,b in enumerate(w):
        proof=b''.join(levels[j][(i>>j)^1] for j in range(6))
        put(0x3020000+i,proof+b)
    for j,row in enumerate(live.coefficients()):
        data=live.q64(row)
        put(0x3030000+j,data)
        plan+=sha(data)
    embed=a.arr('model.embed_tokens')
    assert embed.shape==(64256,1536)
    buckets=bytearray()
    for j in range(0,64256,7):
        values=embed[j:j+7]
        e=(values>>7)&255
        assert np.all(((values&32767)==0)|((e>=63)&(e<158)))
        data=values.astype('>u2').tobytes().ljust(21504,b'\0')
        put(0x3000000+j//7,data)
        buckets.extend(sha(data))
    for o in range(0,len(buckets),4096):
        data=bytes(buckets[o:o+4096]).ljust(4096,b'\0')
        put(0x3010000+o//4096,data)
        plan+=sha(data)
    assert len(plan)==301*32
    put(0x3040000,plan,True)
    return dict(catalog=sha(plan).hex(),aux_bytes=total,aux_accounts=accounts,
                parameters=sum(int(np.prod(s['shape'])) for s in a.meta.values()))

def deploy(path,name,args):
    art=artifact(path,name)
    r=evm.send(dict(data=art['bytecode']['object']+args))
    addr=r['contractAddress']
    code=bytes.fromhex(evm.rpc('eth_getCode',addr,'latest')[2:])
    assert 0<len(code)<=24576
    return addr,dict(code_bytes=len(code),runtime_sha256=sha(code).hex(),gas=int(r['gasUsed'],16))

def fold(hashes):
    x=bytes(32)
    for h in hashes:
        x=sha(x+bytes.fromhex(h))
    return x.hex()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--name',required=True)
    p.add_argument('--cases',type=int,choices=[1,2],default=2)
    p.add_argument('--prompt',help='Use a new completion prompt instead of the reference tests')
    p.add_argument('--tokens',type=int,default=1)
    args=p.parse_args()
    output=here/'results'/(args.name+'.json')
    assert args.name.isidentifier() and not output.exists()
    tokenizer=v.Tokenizer.from_file(str(v.cache/'tokenizer.json'))
    if args.prompt is None:
        refs=json.loads((here/'results/reference.json').read_text())
    else:
        ids=tokenizer.encode('<|begin_of_text|>'+args.prompt,add_special_tokens=False).ids
        if not 1<=args.tokens<=33-len(ids):
            p.error('Allow 32 processed positions, including BOS and feedback')
        refs=[dict(ids=ids)]
    start=clock()
    hashes=v.provision(spec,True)
    assert sha(hashes).hex()==spec['tile_hashes_sha256']
    groups,levels=v.tiles.directory_tree(hashes)
    assert levels[-1][0].hex()==spec['root']
    info=install(Run(single=True),groups)
    vector,vector_info=deploy(v.b.previous,'Vector',control['norm'])
    model,model_info=deploy(here,'Model',u(int(vector,16)).hex()+info['catalog'])
    selectors=artifact(here,'Model')['methodIdentifiers']
    selector=selectors['generate(uint256[],uint256)']
    block=evm.rpc('eth_blockNumber')
    info.update(node=evm.rpc('web3_clientVersion'),chain=int(evm.rpc('eth_chainId'),16),cap=CAP,
                checkpoint=spec['checkpoint'],tile_bytes=spec['code_bytes'],tiles=spec['tiles'],
                vector=vector_info,model=model_info,block=block,setup_seconds=clock()-start,runs=[])
    print('setup',info)
    def reject(data,reason):
        try:
            read(evm.port,model,data,CAP)
        except ValueError as exc:
            assert reason in str(exc),exc
        else:
            raise AssertionError('accepted invalid data')
    reject(encode(selector,[64256],1),'token')
    reject(encode(selector,[0],33),'length')
    original=evm.rpc('eth_getCode',slot(0x1000000),'latest')
    evm.rpc('anvil_setCode',slot(0x1000000),'0x00')
    reject(encode(selector,[0],1),'tiles')
    evm.rpc('anvil_setCode',slot(0x1000000),original)
    info['rejected']=['invalid token','overlong context','changed projection']
    for ref in refs[:args.cases]:
        ids=ref['ids']
        count=len(ref['tokens']) if args.prompt is None else args.tokens
        print('generating',ids)
        with tempfile.TemporaryDirectory() as cwd:
            raw=subprocess.check_output([sys.executable,'-I','-S','-B',str(here/'client.py'),str(evm.port),
                                         model,selector,str(CAP),str(count),*map(str,ids)],cwd=cwd)
        result=json.loads(raw)
        print(result)
        answer=tokenizer.decode(result['tokens'])
        print('completion',repr(answer))
        if args.prompt is None:
            assert result['tokens']==ref['tokens'] and answer==ref['answer']
            assert result['states']==fold(h for t in ref['states'] for h in t)
            assert result['logits']==fold(ref['logits'])
        else:
            info['prompt']=args.prompt
        assert evm.rpc('eth_blockNumber')==block
        info['runs'].append(dict(ids=ids,answer=answer,**result))
        output.write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    with chain():
        main()
