"""Only unmodified Anvil, with the v17 Vector contract and standard EVM bytecode."""
from pathlib import Path
import argparse, os, sys, json, contextlib
import layout
from layout import here, directory
previous=here.parent/'v17'
assert __debug__ and Path.cwd()==here
sys.path.insert(0,str(previous))
try:
    os.chdir(previous)
    import run
finally:os.chdir(here)
from run import (torch, Tokenizer, cache, Run, evm, clock, sha, u, live, save, np, CAP)
assert CAP==500_000_000

def artifact(version,name):
    return json.loads((version/'out'/f'{name}.sol'/(name+'.json')).read_text())

def slot(i):return '0x'+format(i,'040x')

def provision(table,ix):
    # One local-only initialization. Every payload is checked before insertion.
    pending=[]
    def chunks(base,b):
        for j in range(0,len(b),24575):
            addr=base+j//24575
            pending.append(dict(jsonrpc='2.0',id=addr,method='anvil_setCode',
                                params=[slot(addr),'0x00'+b[j:j+24575].hex()]))
    chunks(0x2000000,table)
    accounts=0
    with (directory/'data.bin').open('rb') as f:
        for i,(_,c,r,h) in enumerate(ix):
            b=f.read(2*c*r)
            assert len(b)==2*c*r and sha(u(c)+u(r)+sha(b))==h
            chunks(0x1000000+16*i,b)
            if len(pending)>=32 or i==len(ix)-1:
                result=live.send(pending)
                assert sorted(x['id'] for x in result if 'result' in x)==sorted(x['id'] for x in pending)
                accounts+=len(pending)
                pending.clear()
        assert not f.read(1)
    return accounts

class Standard(run.Packed):
    def __init__(self,a,pages):
        self.pages=pages
        super().__init__(a,'anvil','wide')
    def prime(self,unused):
        spec=json.loads((here/'results/layout.json').read_text())
        assert spec['checkpoint']==self.info['checkpoint'] and spec['original_root']==self.info['root']
        table=(directory/'table.bin').read_bytes()
        assert len(table)==spec['table_bytes'] and sha(table).hex()==spec['table']
        raw=(directory/'leaves.bin').read_bytes()
        assert len(raw)==8028*32
        leaves=[raw[i:i+32] for i in range(0,len(raw),32)]
        levels=layout.tree(leaves)
        assert levels[-1][0].hex()==spec['root']
        self.ix=[(o,w,h,d) for (o,w,h,_),d in zip(self.ix,leaves)]
        self.proofs=[b''.join(levels[k][(i>>k)^1] for k in range(13)) for i in range(8028)]
        vector=artifact(previous,'Vector')
        init=vector['bytecode']['object']+self.info['norm']
        addr=evm.send(dict(data=init))['contractAddress']
        stripes=artifact(here,'Stripes')
        assert self.selmat.hex() in stripes['methodIdentifiers'].values()
        programs={128:stripes['deployedBytecode']['object'],129:evm.rpc('eth_getCode',addr,'latest'),
                  130:artifact(previous,'Pack')['deployedBytecode']['object']}
        hashes={}
        for n,code in programs.items():
            assert len(code)<=2+24576*2
            evm.rpc('anvil_setCode',slot(n),code)
            assert evm.rpc('eth_getCode',slot(n),'latest')==code
            hashes[str(n)]=sha(bytes.fromhex(code[2:])).hex()
        ref=json.loads((previous/'results/standard.json').read_text())
        for n in ['129','130']:assert hashes[n]==ref['contracts'][n]
        self.info.update(spec,contracts=hashes,code=hashes['128'],dictionary=spec['table'])
        self.page_bound=self.chunk=self.pages
        start=clock()
        self.info.update(accounts=provision(table,self.ix),load_seconds=clock()-start)
    def layer(self,i,x):
        if i==0:self.started=clock()
        y=super().layer(i,x)
        if (i+1)%7==0:print('layer',i+1,round(clock()-self.started,3),flush=True)
        return y
    def group(self,keys,v):
        # Keep parallelism for small matrices. Never change layer or row coverage.
        if self.pages==0:raise ValueError('invalid pages')
        super().group(keys,v)

def controls(node):
    rng=np.random.default_rng(18)
    checks=[]
    for k in ('model.layers.0.mlp.gate_proj','model.layers.17.self_attn.o_proj','model.layers.27.mlp.down_proj'):
        c=node.indices[k][-1]
        v=rng.integers(1-2**61,2**61,(2,c),dtype='<i8')
        v[0,:3]=[1-2**61,0,2**61-1]
        _,_,rows,pages,msg=next(node.prepare(k,v))
        raw=node.rpc.call(128,[msg])[0]
        assert len(raw)==96+32*rows
        arr=node.a.tensor(k).numpy()
        for j in (0,1,rows//2,rows-1):
            vals=[sum(int(float(a)*2**45)*int(b) for a,b in zip(arr[j],lane)) for lane in v]
            assert int.from_bytes(raw[96+32*j:128+32*j],'big')==(vals[0]+(vals[1]<<128))%2**256
        bad=bytearray(msg);bad[196]^=1
        try:evm.rpc('eth_call',dict(to=slot(128),gas=hex(CAP),data='0x'+bad.hex()),'latest')
        except RuntimeError as e:assert 'revert' in str(e).lower()
        else:raise AssertionError('bad proof accepted')
        checks.append(dict(key=k,pages=pages,gas=int.from_bytes(raw[32:64],'big'),result=sha(raw).hex(),tamper_reverted=True))
        print(checks[-1],flush=True)
    return checks

@torch.inference_mode()
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--case',choices=['math','japan','both'],default='math')
    p.add_argument('--pages',type=int,choices=range(1,33),default=12)
    p.add_argument('--name',required=True)
    args=p.parse_args()
    if not args.name.isidentifier() or Path('results',args.name+'.json').exists():p.error('Use an unused record name')
    torch.set_num_threads(1)
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    refs=json.loads((here.parent/'v15/results/rpc.json').read_text())['runs']
    with evm.anvil():
        begin=clock()
        node=Standard(Run(single=True),args.pages)
        try:
            info=node.info
            block=evm.rpc('eth_blockNumber')
            info.update(setup=clock()-begin,start=block,runs=[])
            print('Setup',info['setup'],info['node'],flush=True)
            info['checks']=controls(node)
            for ix in {'math':[0],'japan':[1],'both':[0,1]}[args.case]:
                ref=refs[ix]
                ids=tok.encode(ref['prompt'],add_special_tokens=False).ids
                row=dict(prompt=ref['prompt'],steps=[],tokens=[])
                info['runs'].append(row)
                t0=clock()
                for j in range(2):
                    t=node.attempt(ids if not j else row['tokens'][-1:],j==0)
                    for k in ('hashes','ids','emitted','products','pages','feature_calls'):
                        assert t[k]==ref['steps'][j][k],k
                    row['steps'].append(t);row['tokens'].append(t['emitted'])
                    row['answer']=tok.decode(row['tokens'])
                    row['wall_seconds']=clock()-t0
                    if not j:row['first_wall']=row['wall_seconds']
                    print(repr(row['answer']),row['wall_seconds'],t['gas_inside'],flush=True)
                    info['end']=evm.rpc('eth_blockNumber')
                    assert info['end']==block
                    save(args.name,info)
        finally:node.rpc.close()
if __name__=='__main__':main()
