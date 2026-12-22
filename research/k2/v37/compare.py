"""Compare complete output buffers on ordinary Anvil for every supported width."""
from kernel37 import assemble,root,digest
import sys,json,random
sys.path.insert(0,str(root.parent/'v35'))
sys.path.insert(0,str(root.parent/'v36'))
import stock36 as stock
from fixture35 import prev,artifact
from wire import read,word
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
        results=[dict(mode=kind,width=w,baseline=run(tx)) for kind,w,tx in tests]
        rpc.rpc('anvil_setCode',addr,'0x'+program.hex())
        for row,(_,_,tx) in zip(results,tests):
            row['candidate']=run(tx)
            assert row['candidate']==row['baseline'],row
            print(row['width'],row['mode'],'ok',flush=True)
        (root/'results/compare.json').write_text(json.dumps(dict(meta,tests=results),indent=2)+'\n')
if __name__=='__main__':compare()
