"""Local v16 experiment. Uses v15 sources and JSON-RPC during every neural stage."""
import provider
import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v15'))
import live
from live import *
old=here.parent/'v15'
class Session(live.Node):
    def __init__(self,a,mode=True):
        self.fast=mode
        if os.getenv('MEMO_PAGES')=='1' and (sys.platform!='darwin' or not mode):
            raise ValueError('MEMO_PAGES requires the macOS optimized path')
        prev=Path.cwd()
        try:
            os.chdir(old)
            with evm.anvil():super().__init__(a,None)
        finally:os.chdir(prev)
        self.info.update(node='revm 19.7.0, local v16 fixture',fast=mode,memo_pages=os.getenv("MEMO_PAGES")=="1")
        self.pool=self.rpc=provider.RPC(mode)
    def prime(self,table):
        t=clock()
        def code(addr):return bytes.fromhex(evm.rpc('eth_getCode',addr,'latest')[2:])
        assert self.info['code']=='075ae0f80271064394f7e00c9528bb841daace09c61c5f479b43ed6795002d35'
        assert self.info['dictionary']=='9041f7a446945fe5876206a5af0e58572c52d913d0cba88a10a5f5337f92a84b'
        assert self.info['norm']=='290b2c83102a8264d12dd78b2c440511d3c44b53d1a3951decb8ee56bcac9c0e'
        bundle=json.loads((here/'out/Bundle.sol/Bundle.json').read_text())
        programs={128:code(self.target),129:code(self.addr),130:bytes.fromhex(bundle['deployedBytecode']['object'][2:])}
        count=provider.install(programs,table,self.a.m,self.ix)
        self.info.update(accounts=count,load_seconds=clock()-t,contracts={str(i):sha(y).hex() for i,y in programs.items()})
        self.target=128
        print('ready',self.info['load_seconds'],flush=True)
    def rpc_features(self,msgs,d):
        n=len(msgs);self.d['calls']+=n
        if n==1:return vector(self.rpc.call(129,msgs)[0],1,d)
        group=8
        packs=[u(len(msgs[0]))+u(64+32*d)+b''.join(msgs[j:j+group]) for j in range(0,n,group)]
        return vector(b''.join(self.rpc.call(130,packs)),n,d)
    def argmax(self,logits):
        def best(x):
            b=qpack(x)
            return self.sel['best']+u(32)+u(len(b))+b+bytes(-len(b)%32)
        chunks=logits.split(4096)
        rows=self.rpc.call(129,[best(v) for v in chunks])
        ids=[j*4096+int.from_bytes(v,'big') for j,v in enumerate(rows)]
        top=ids[int.from_bytes(self.rpc.call(129,[best(logits[ids])])[0],'big')]
        self.d['calls']+=len(rows)+1
        assert top==int(logits.argmax())
        return top
    def layer(self,i,x):return Batch.layer(self,i,x)
    def attempt(self,ids,reset,emit=True):
        self.rpc.reset()
        r=self.step(ids,reset,emit)
        s=self.rpc.s
        r.update(eth_calls=s.calls,http_posts=s.batches,evm_gas=s.gas,peak=s.peak,io_bytes=s.bytes_io,fused_products=s.work)
        assert s.work==(sum(h*c*((len(v)+1)//2) for _,h,c,v,_ in self.tape) if self.fast else 0)
        return r
    def compare(self,full=False):
        rng=np.random.default_rng(1600);tests=[]
        def check(msg,gas=CAP,expect=0):
            a=provider.invoke(128,msg,gas,True)
            b=provider.invoke(128,msg,gas,False)
            assert a[0]==b[0]==expect and a[1]==b[1] and a[3]==b[3],(a[:3],b[:3],a[3][:110],b[3][:110])
            tests.append(dict(input=sha(msg).hex(),status=a[0],gas=a[1],words=a[2],result=sha(a[3]).hex()))
            return a[1]
        for name in ('model.layers.0.self_attn.q_proj','model.layers.17.self_attn.o_proj','model.layers.27.mlp.down_proj'):
            c=self.indices[name][-1]
            v=rng.integers(1-2**61,2**61,(2,c),dtype='<i8')
            v[0,:3]=[1-2**61,0,2**61-1]
            jobs=list(self.prepare(name,v))
            msg=jobs[0][-1]
            g=check(msg)
            print('checked',name,g,flush=True)
            if full:
                if len(jobs)>1:check(jobs[-1][-1])
                check(msg,g)
                check(msg,g-1,2)
                bad=bytearray(msg);bad[196]^=1;check(bytes(bad),CAP,1)
                check(msg[:-16]+b'\x7f'*16,CAP,1)
                check(msg,5000000,2)
        return tests
def mapping(client,addr,msgs,limit):return client.call(addr,msgs,limit)
live.rpcmap=mapping
@torch.inference_mode()
def main():
    torch.set_num_threads(1)
    start=clock()
    os.environ.setdefault('PAGES','24')
    node=Session(Run(single=True),os.getenv('STOCK')!='1')
    try:
        tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
        info=node.info;info['setup']=clock()-start
        info['checks']=node.compare(os.getenv('FULL')=='1')
        info['runs']=[]
        ref=json.loads((old/'results/rpc.json').read_text())
        for index in map(int,os.getenv('CASES','0 1').split()):
            case=ref['runs'][index]
            text=case['prompt'];ids=tok.encode(text,add_special_tokens=False).ids
            row=dict(prompt=text,tokens=[],steps=[])
            info['runs'].append(row)
            for j in range(int(os.getenv('STEPS','2'))):
                r=node.attempt(ids if not j else row['tokens'][-1:],j==0)
                if j<2:
                    for field in ('ids','emitted','hashes','products','pages'):
                        assert r[field]==case['steps'][j][field],(j,field,r[field])
                row['tokens'].append(r['emitted']);row['steps'].append(r)
                row['answer']=tok.decode(row['tokens'])
                print('reply',repr(row['answer']),r['eth_calls'],r['http_posts'],r['peak'],flush=True)
                save(os.getenv('NAME','v16'),info)
                if r['emitted']==1:break
    finally:node.rpc.close()
if __name__=='__main__':main()
