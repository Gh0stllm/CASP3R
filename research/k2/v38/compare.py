"""Compare complete output buffers on ordinary Anvil for every supported width."""
from kernel38 import assemble,root,digest
import sys,json,random
sys.path.insert(0,str(root.parent/'v35'))
sys.path.insert(0,str(root.parent/'v36'))
import stock38 as stock
from fixture36 import prev,artifact
from wire import word
def compare():
    program,meta=assemble()
    sel=bytes.fromhex(artifact(prev.here,'Span')['methodIdentifiers']['project(uint256,uint256,bytes,bytes)'])
    tests=[]
    for width in (1536,2048,5120):
        _,(_,idx,w,h)=min(((k,d) for k,d in prev.matrix_groups().items() if d[2]==width),key=lambda t:t[1][3])
        for mode in ('single','paired','fallback','extreme','zeros'):
            def inputs(seed):
                rng=random.Random(seed)
                values=[rng.randint(-1000000,1000000)<<47 for _ in range(w)]
                if mode=='fallback':values[0]=1
                if mode=='extreme':values=[(1<<94)-1 if j%3 else -((1<<94)-1) for j in range(w)]
                if mode=='zeros':values=[0]*w
                return word(12*w)+b''.join(x.to_bytes(12,'big',signed=True) for x in values)
            tx=sel+word(idx)+word(h)+word(128)+word(160+12*w)+inputs(10)
            tx+=word(0) if mode in ('single','extreme') else inputs(31)
            tests.append((mode,w,tx))
    with stock.chain() as (rpc,port):
        stock.install(rpc)
        addr=prev.slot(128)
        def run(tx):
            return digest(bytes.fromhex(rpc.rpc("eth_call",dict(to=addr,data="0x"+tx.hex(),gas=hex(stock.CAP)),"latest")[2:]))
        results=json.loads((root.parent/'v37/results/compare.json').read_text())['tests']
        assert all((k,w)==(r['mode'],r['width']) for (k,w,_),r in zip(tests,results))
        rpc.rpc('anvil_setCode',addr,'0x'+program.hex())
        for row,(_,_,tx) in zip(results,tests):
            row['candidate']=run(tx)
            assert row['candidate']==row['baseline'],row
            print(row['width'],row['mode'],'ok',flush=True)
        # Fail closed on incomplete octets and altered secondary slots.
        tx=tests[0][2]
        idx=int.from_bytes(tx[4:36],'big')
        def fetch(slot):
            return bytes.fromhex(rpc.rpc('eth_getCode',prev.slot(slot),'latest')[2:])
        first=int.from_bytes(fetch(0x2050000)[1+96*idx:33+96*idx],'big')
        failures=[]
        for label,slot in [('partial octet',first),('changed low slot',0x2060000+idx)]:
            original=fetch(slot)
            damaged=bytearray(original)
            if slot==first:damaged[1:3]=(2).to_bytes(2,'big')
            else:damaged[1+4032+64*8+7]^=1
            rpc.rpc('anvil_setCode',prev.slot(slot),'0x'+damaged.hex())
            answer=rpc.send(dict(jsonrpc='2.0',id=1,method='eth_call',
                                 params=[dict(to=addr,data='0x'+tx.hex(),gas=hex(stock.CAP)),'latest']))
            assert 'revert' in answer['error']['message'].lower(),answer.get('error')
            rpc.rpc('anvil_setCode',prev.slot(slot),'0x'+original.hex())
            assert run(tx)==results[0]['baseline']
            failures.append(label)
        meta['rejected']=failures
        (root/'results/compare.json').write_text(json.dumps(dict(meta,tests=results),indent=2)+'\n')
if __name__=='__main__':compare()
