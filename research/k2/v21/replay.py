"""No state editing, override, or native projection hook. All addresses come from receipts."""
import argparse, binascii, http.client, json, os, sys, threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
here=Path(__file__).resolve().parent
assert __debug__ and Path.cwd()==here
root=Path(os.environ['K2CACHE'])
assert root.is_absolute()
if '--probe' not in sys.argv:
    os.environ['K2CACHE']=str(root/'replay21')
sys.path.insert(0,str(here.parent/'v18'))
try:
    os.chdir(here.parent/'v18')
    import benchmark as b
finally:
    os.chdir(here)
from benchmark import layout, evm, live, torch, np, Tokenizer, Run, sha, u, artifact, clock, save
b.run.CAP=50_000_000

class Network:
    def __init__(self,targets):
        self.targets=targets
        self.local=threading.local()
        self.pool=ThreadPoolExecutor(max_workers=10)
    def close(self):
        self.pool.shutdown()
    def call(self,to,msgs,gas):
        # Encode directly to bytes. Large messages otherwise spend a second pass
        # escaping a string that consists exclusively of hexadecimal digits.
        prefix=('{"jsonrpc":"2.0","id":1,"method":"eth_call","params":[{"to":"'+
                self.targets[to]+'","gas":"'+hex(gas)+'","data":"0x').encode()
        def one(m):
            if not hasattr(self.local,'conn'):
                self.local.conn=http.client.HTTPConnection('127.0.0.1',evm.port,timeout=180)
            c=self.local.conn
            data=prefix+binascii.hexlify(m)+b'"},"latest"]}'
            c.request('POST','/',data,{'Content-Type':'application/json'})
            r=c.getresponse()
            out=r.read()
            assert r.status==200, (r.status,out[:160])
            item=json.loads(out)
            assert 'result' in item,str(item)[:180]
            return bytes.fromhex(item['result'][2:])
        return list(self.pool.map(one,msgs))

class Reader(b.Standard):
    def deploy(self,name,init):
        r=evm.send(dict(data=init))
        address=r['contractAddress']
        code=bytes.fromhex(evm.rpc('eth_getCode',address,'latest')[2:])
        assert 0<len(code)<=24576 and int(r['gasUsed'],16)<=16777216
        self.deployed.append(dict(name=name,address=address,gas=int(r['gasUsed'],16),
                                  size=len(code),sha256=sha(code).hex()))
        return address

    def store(self,name,data):
        result=b''
        for j in range(0,len(data),24575):
            code=b'\x00'+data[j:j+24575]
            init=b'\x61'+len(code).to_bytes(2,'big')+bytes.fromhex('80600a5f395ff3')+code
            addr=self.deploy(name,'0x'+init.hex())
            assert self.deployed[-1]['sha256']==sha(code).hex()
            result+=u(int(addr,16))
        return result

    def __init__(self,a):
        self.a=a
        self.profile='wide'
        self.engine='anvil'
        self.fast=False
        self.pending={}
        self.deployed=[]
        self.kv=[[] for _ in range(28)]
        self.table=live.coefficients()
        keys=[f'model.layers.{i}.{k}' for i in range(28)
              for k in ('input_layernorm','post_attention_layernorm')]+['model.norm']
        weights=[live.q64(a.tensor(k)) for k in keys]
        levels=[[sha(w) for w in weights]+[bytes(32)]*7]
        for _ in range(6):
            prev=levels[-1]
            levels.append([sha(x+y) for x,y in zip(prev[::2],prev[1::2])])
        norm=levels[-1][0].hex()
        vector=artifact(b.previous,'Vector')
        self.sel={k.split('(')[0]:bytes.fromhex(v) for k,v in vector['methodIdentifiers'].items()}
        self.width={self.sel[k]:v for k,v in dict(rms=1536,residual=1536,rotate=2560,gate=1024,attention=256).items()}
        self.normdata=[]
        for i,w in enumerate(weights):
            proof=b''.join(levels[j][(i>>j)^1] for j in range(6))
            self.normdata.append(self.sel['rms']+u(i)+proof+u(9*32)+u(10*32+len(w))+live.dyn(w))
        self.d=dict(root=norm,calls=0)
        vector_addr=self.deploy('Vector',vector['bytecode']['object']+norm)
        ref=json.loads((here.parent/'v20/results/shape8.json').read_text())
        assert self.deployed[-1]['sha256']==ref['contracts']['129'] and norm==ref['norm']
        pack=self.deploy('Features',artifact(here,'Features')['bytecode']['object']+u(int(vector_addr,16)).hex())
        spec=json.loads((here.parent/'v18/results/layout.json').read_text())
        directory=layout.directory
        table=(directory/'table.bin').read_bytes()
        assert sha(table).hex()==spec['table']
        addresses=self.store('dictionary',table)
        witness=artifact(here,'Witness')
        self.selmat=bytes.fromhex(next(v for k,v in witness['methodIdentifiers'].items() if k.startswith('project(')))
        self.target=self.deploy('Witness',witness['bytecode']['object']+addresses.hex())
        self.rpc=Network({128:self.target,130:pack})
        self.info=dict(chain=31337,node=evm.rpc('web3_clientVersion'),cap=b.run.CAP,
                       setup_contracts=list(self.deployed),setup_gas=sum(x['gas'] for x in self.deployed),
                       norm=norm,**spec)
        raw=(directory/'leaves.bin').read_bytes()
        assert len(raw)==8028*32
        leaves=[raw[i:i+32] for i in range(0,len(raw),32)]
        tree=layout.tree(leaves)
        assert tree[-1][0].hex()==spec['root']
        self.paths=[b''.join(tree[k][(i>>k)^1] for k in range(13)) for i in range(8028)]
        self.indices={}
        self.offsets=[0]
        self.data=np.memmap(directory/'data.bin',mode='r',dtype='u1')
        ix=layout.index()
        for name,v in sorted(a.meta.items(),key=lambda x:x[1]['data_offsets'][0]):
            if len(v['shape'])!=2 or 'embed_tokens' in name:
                continue
            h,c=v['shape']
            per=122880//c
            self.indices[name[:-7]]=len(self.offsets)-1,per,h,c
            for j in range(0,h,per):
                rows=min(h-j,per)
                i=len(self.offsets)-1
                assert ix[i][:3]==(29320+v['data_offsets'][0]+2*j*c,c,rows)
                start=self.offsets[-1]
                end=start+2*c*rows
                assert sha(u(c)+u(rows)+sha(self.data[start:end]))==leaves[i]
                self.offsets.append(end)
        assert self.offsets[-1]==len(self.data)==spec['weight_bytes'] and len(self.offsets)==8029
        self.cached={}

    def prepare(self,key,v):
        idx,per,h,c=self.indices[key]
        for lane in range(0,len(v),2):
            a=np.zeros((c,2),dtype='>i8')
            a[:,:min(2,len(v)-lane)]=v[lane:lane+2].T
            packed=live.dyn(a.tobytes())
            for j in range(0,h,per*3):
                start=idx+j//per
                rows=min(h-j,per*3)
                n=(rows+per-1)//per
                mask=0
                parts=[]
                for k in range(start,start+n):
                    if k in self.cached:
                        parts.append(self.cached[k])
                        mask|=1<<(k-start)
                    else:
                        parts.append(memoryview(self.data[self.offsets[k]:self.offsets[k+1]]))
                length=416*n+32+sum(map(len,parts))
                msg=b''.join([self.selmat,u(start),u(c),u(rows),u(160),u(192+length),u(length),
                              *self.paths[start:start+n],u(mask),*parts,packed])
                yield lane,j,rows,n,msg

    def issue(self,records,category,target=130):
        t=clock()
        results=super().issue(records,category,target)
        key=category+'_seconds'
        self.stats[key]=self.stats.get(key,0.)+clock()-t
        if target==128:
            peak=max(int.from_bytes(v[32:64],'big') for v in results)
            self.stats['peak_inside']=max(self.stats.get('peak_inside',0),peak)
            self.stats['projection_input']=self.stats.get('projection_input',0)+sum(map(len,records))
        return results

def controls(node):
    rng=np.random.default_rng(21)
    checks=[]
    def reject(msg):
        try:
            evm.rpc('eth_call',dict(to=node.target,gas=hex(b.run.CAP),data='0x'+msg.hex()),'latest')
        except RuntimeError as exc:
            assert 'revert' in str(exc).lower()
        else:
            raise AssertionError('accepted invalid witness')

    for key in ('model.layers.0.mlp.gate_proj','model.layers.17.self_attn.o_proj','model.layers.27.mlp.down_proj'):
        first,_,_,c=node.indices[key]
        v=rng.integers(1-2**61,2**61,(2,c),dtype='<i8')
        v[0,:3]=[1-2**61,0,2**61-1]
        _,_,rows,n,msg=next(node.prepare(key,v))
        raw,=node.rpc.call(128,[msg],b.run.CAP)
        assert len(raw)==96+32*rows
        matrix=node.a.tensor(key).numpy()
        for j in range(rows):
            vals=[sum(int(float(w)*2**45)*int(x) for w,x in zip(matrix[j],lane)) for lane in v]
            assert int.from_bytes(raw[96+32*j:128+32*j],'big')==(vals[0]+(vals[1]<<128))%2**256
        for pos in (196,196+n*416+32):
            bad=bytearray(msg)
            bad[pos]^=1
            reject(bad)
        check=dict(width=c,rows=rows,bytes=len(msg),gas=int.from_bytes(raw[32:64],'big'),
                   digest=sha(raw[96:]).hex(),bad_page=True,bad_proof=True)
        if not checks:
            # An optional real cache promotion after a successful streamed call.
            before=len(node.deployed)
            data=bytes(node.data[node.offsets[first]:node.offsets[first+1]])
            node.cached[first]=node.store('sample',data)
            warm=next(node.prepare(key,v))[-1]
            other,=node.rpc.call(128,[warm],b.run.CAP)
            assert other[96:]==raw[96:]
            bad=bytearray(warm)
            bad[196+n*416+32:196+n*416+64]=bytes(32)
            reject(bad)
            costs=node.deployed[before:]
            check.update(cache_bytes=len(data),cache_contracts=len(costs),cache_gas=sum(x['gas'] for x in costs),
                         warm_bytes=len(warm),warm_gas=int.from_bytes(other[32:64],'big'),bad_cache=True)
            node.cached.clear()
        print(check,flush=True)
        checks.append(check)
    return checks

@torch.inference_mode()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--probe',action='store_true')
    parser.add_argument('--name',required=True)
    parser.add_argument('--case',choices=['math','japan','both'],default='math')
    args=parser.parse_args()
    if not args.name.isidentifier() or Path('results',args.name+'.json').exists():
        parser.error('new output name required')
    if not args.probe:
        pub=json.loads(Path('results/publication.json').read_text())
        assert pub['recovered_transactions']==11825 and pub['checkpoint']==layout.digest
        layout.build()
    torch.set_num_threads(1)
    tok=Tokenizer.from_file(str(root/'tokenizer.json'))
    refs=json.loads((here.parent/'v18/results/scheduled.json').read_text())['runs']
    with evm.anvil():
        start=clock()
        node=Reader(Run(single=True))
        try:
            info=node.info
            info.update(setup_seconds=clock()-start,probe=args.probe,runs=[])
            info['checks']=controls(node)
            if args.probe:
                print('setup gas',info['setup_gas'])
                return
            info.update(start=evm.rpc('eth_blockNumber'),publication_root=pub['root'])
            for i in {'math':[0],'japan':[1],'both':[0,1]}[args.case]:
                ref=refs[i]
                row=dict(prompt=ref['prompt'],tokens=[],steps=[])
                info['runs'].append(row)
                ids=tok.encode(row['prompt'],add_special_tokens=False).ids
                t0=clock()
                for j,expected in enumerate(ref['steps']):
                    assert not node.cached
                    s=node.attempt(ids if not j else row['tokens'][-1:],j==0)
                    for k in ('hashes','products','emitted','ids','pages','feature_calls'):
                        assert s[k]==expected[k],k
                    row['steps'].append(s)
                    row['tokens'].append(s['emitted'])
                    row['answer']=tok.decode(row['tokens'])
                    row['wall_seconds']=clock()-t0
                    if not j:
                        row['first_wall']=row['wall_seconds']
                    info['end']=evm.rpc('eth_blockNumber')
                    assert info['start']==info['end']
                    print(repr(row['answer']),row['wall_seconds'],s['eth_calls'],flush=True)
                    save(args.name,info)
        finally:
            node.rpc.close()

if __name__=='__main__':
    main()
