"""Single-call K2 replay. All JSON-RPC endpoints are private loopback."""
from layout23 import *
from fixture import chain,CAP,artifact
from client import read,encode
from concurrent.futures import ThreadPoolExecutor
import subprocess,tempfile,argparse

def provision(put):
    info=json.loads(index.read_text())
    def write(first,b):
        for q in range(0,len(b),limit):
            put(first+q//limit,b'\0'+b[q:q+limit])
    table=(directory/'table.bin').read_bytes()
    desc=(directory/'descriptor.bin').read_bytes()
    assert sha(table).hex()==info['table_sha256'] and sha(desc).hex()==info['directory_sha256']
    write(0x2000000,table)
    write(0x2050000,desc)
    first=0x1000000
    with file.open('rb') as f:
        for i,n in enumerate(info['sizes']):
            block=f.read(n)
            assert len(block)==n and desc[96*i:96*i+64]==u(first)+u(n)
            write(first,block)
            first+=(n+limit-1)//limit
        assert not f.read(1) and first==0x1000000+info['projection_pages']
    return install(Run(single=True),matrix_groups(),put)

def setup():
    pending=[]
    def flush():
        if pending:
            result=live.send(pending)
            assert sorted(r['id'] for r in result if 'result' in r)==[q['id'] for q in sorted(pending,key=lambda x:x['id'])]
            pending.clear()
    def put(i,code):
        pending.append(dict(jsonrpc='2.0',id=i,method='anvil_setCode',params=[slot(i),'0x'+code.hex()]))
        if len(pending)==32: flush()
    t=clock()
    info=provision(put)
    flush()
    vec,info['vector']=deploy(v.b.previous,'Vector',control['norm'])
    kernel,info['kernel']=deploy(here,'Dense','')
    args=u(int(vec,16)).hex()+info['catalog']+u(int(kernel,16)).hex()+info['kernel']['runtime_sha256']
    model,info['model']=deploy(here,'Model',args)
    info.update(block=evm.rpc('eth_blockNumber'),chain=int(evm.rpc('eth_chainId'),16),cap=CAP,
                checkpoint=spec['checkpoint'],setup=clock()-t,node=evm.rpc('web3_clientVersion'))
    return info,kernel,model

def check(kernel):
    selector=artifact(here,'Dense')['methodIdentifiers']['project(uint256,uint256,bytes,bytes)']
    a=Run(single=True)
    def probe(width,paired,kind):
        key,(unused,i,w,h)=min(((k,d) for k,d in matrix_groups().items() if d[2]==width),key=lambda t:t[1][3])
        def vec(j):
            vals=[int((k*37+j)%255-127)<<61 for k in range(w)]
            if kind=='fallback':vals[7]=1
            return vals
        def packed(vs):return live.dyn(b''.join(n.to_bytes(12,'big',signed=True) for n in vs))
        x=vec(0)
        y=vec(213) if paired else []
        data=selector+(u(i)+u(h)+u(128)+u(128+32+12*w)+packed(x)+packed(y)).hex()
        out,_=read(evm.port,kernel,data,CAP)
        scaled=np.ldexp((a.arr(key).astype('<u4')<<16).view('<f4').astype('float64'),45).astype('int64')
        for j,z in enumerate((x,y)):
            offset=int.from_bytes(out[32*j:32*j+32],'big')
            assert int.from_bytes(out[offset:offset+32],'big')==(h if z else 0)
            if z:
                base=np.array([(k*37+213*j)%255-127 for k in range(w)],dtype='int64')
                if kind=='fallback': base[7]=0
                vals=scaled@base
                expected=[(int(value)<<61)+(int(scaled[q,7]) if kind=='fallback' else 0) for q,value in enumerate(vals)]
                assert b''.join(n.to_bytes(32,'big',signed=True) for n in expected)==out[offset+32:offset+32+32*h],(width,kind,j)
        return data
    for w in (1536,2048,5120):
        probe(w,False,'single')
        probe(w,True,'pair')
        data=probe(w,True,'fallback')
        print('projection checks',w)
    offset=96*int(data[8:72],16)
    first=int.from_bytes((directory/'descriptor.bin').read_bytes()[offset:offset+32],'big')
    for addr in [0x2000000,0x2050000,first]:
        original=evm.rpc('eth_getCode',slot(addr),'latest')
        changed=original[:70]+format(int(original[70:72],16)^1,'02x')+original[72:]
        evm.rpc('anvil_setCode',slot(addr),changed)
        try:read(evm.port,kernel,data,CAP)
        except ValueError as e:assert 'revert' in str(e)
        else:raise AssertionError('accepted damage')
        finally:evm.rpc('anvil_setCode',slot(addr),original)
    print('rejects substitutions')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--name',required=True)
    p.add_argument('--parallel',action='store_true')
    p.add_argument('--prompt')
    p.add_argument('--tokens',type=int,default=1)
    args=p.parse_args()
    path=here/'results'/(args.name+'.json')
    assert args.name.isidentifier() and not path.exists()
    info,kernel,model=setup()
    print('ready',info)
    check(kernel)
    selector=artifact(here,'Model')['methodIdentifiers']['generate(uint256[],uint256)']
    tokenizer=v.Tokenizer.from_file(str(cache/'tokenizer.json'))
    info.update(parallel=args.parallel,probes=9,tamper=3,runs=[])
    refs=json.loads((prev/'results/full.json').read_text())['runs'] if args.prompt is None else [
        dict(ids=tokenizer.encode('<|begin_of_text|>'+args.prompt,add_special_tokens=False).ids)]
    def call(ref):
        ids=ref['ids']
        count=len(ref['tokens']) if 'tokens' in ref else args.tokens
        assert count>0 and len(ids)+count<=33
        print('generating',ids)
        with tempfile.TemporaryDirectory() as tmp:
            r=json.loads(subprocess.check_output([sys.executable,'-I','-S','-B',str(prev/'client.py'),
                         str(evm.port),model,selector,str(CAP),str(count),*map(str,ids)],cwd=tmp))
        r.update(ids=ids,answer=tokenizer.decode(r['tokens']))
        print('result',r)
        if 'tokens' in ref:
            for k in ('states','logits','tokens','answer'):assert r[k]==ref[k],k
        return r
    t=clock()
    with ThreadPoolExecutor(max_workers=2 if args.parallel else 1) as pool:
        for r in pool.map(call,refs):
            info['runs'].append(r)
            info['wall_seconds']=clock()-t
            assert info['block']==evm.rpc('eth_blockNumber')
            path.write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':
    with chain(): main()
