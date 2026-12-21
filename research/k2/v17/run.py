"""v17 local K2 projection/feature packs. All RPC endpoints are loopback."""
from pathlib import Path
import argparse, os, sys
here=Path(__file__).resolve().parent
old=here.parent/'v15'
sys.path[:0]=[str(old),str(here.parent/'v16')]
import live
from live import *
assert __debug__ and CAP==500000000
assert (Path.cwd()==here), 'Run in v17'
os.environ['PAGES']='27'

def record(msg,size):
    return struct.pack('>II',len(msg),size)+msg

def expand(buf):
    # Restore a sign extension dropped by Pack. All bits of the signed value survive.
    a=np.frombuffer(buf,dtype='>i8').reshape(-1,2)
    b=np.empty((len(a),4),dtype='>i8')
    b[:,:2]=a[:,:1]>>63
    b[:,2:]=a
    return b.tobytes()

class Network:
    """Send separate standard eth_call requests to an unmodified Anvil node."""
    def __init__(self):
        self.pool=ThreadPoolExecutor(max_workers=9)
    def close(self):self.pool.shutdown()
    def call(self,to,msgs,gas=CAP):
        return list(live.rpcmap(self.pool,'0x'+format(to,'040x'),msgs,gas))

class Packed(Node):
    def __init__(self,a,engine,profile):
        self.profile=profile
        self.engine=engine
        self.fast=engine=='fast'
        self.pending={}
        try:
            os.chdir(old)
            super().__init__(a,None)
        finally:os.chdir(here)
        self.info.update(engine=engine,profile=profile,pages_per_call=self.page_bound,pages_per_child=self.chunk,
                         memo_pages=self.fast and os.getenv('MEMO_PAGES')=='1' and sys.platform=='darwin')
        if engine=='anvil':
            self.rpc=Network()
        else:
            self.rpc=provider.RPC(self.fast)
            self.info['node']='revm 19.7.0'
    def prime(self,table):
        def code(a):return bytes.fromhex(evm.rpc('eth_getCode',a,'latest')[2:])
        art=json.loads((here/'out/Pack.sol/Pack.json').read_text())
        programs={128:code(self.target),129:code(self.addr),130:bytes.fromhex(art['deployedBytecode']['object'][2:])}
        self.info.update(contracts={str(i):sha(b).hex() for i,b in programs.items()})
        saved=json.loads((here.parent/'v16/results/system.json').read_text())
        for k in ('dictionary','code','checkpoint','norm','root'):assert self.info[k]==saved[k]
        for k in ('128','129'):assert self.info['contracts'][k]==saved['contracts'][k]
        self.page_bound=54
        if self.profile!='pilot':
            vector=json.loads((here/'out/Vector.sol/Vector.json').read_text())
            assert vector['methodIdentifiers']==json.loads(Path('out/Nonlinear.sol/Nonlinear.json').read_text())['methodIdentifiers']
            init=vector['bytecode']['object']+self.info['norm']
            programs[129]=code(evm.send(dict(data=init))['contractAddress'])
            self.info['contracts']['129']=sha(programs[129]).hex()
            if self.profile=='wide':
                self.page_bound=self.chunk=32
        if self.engine=='anvil':
            for i,b in programs.items():
                addr='0x'+format(i,'040x')
                evm.rpc('anvil_setCode',addr,'0x'+b.hex())
                assert code(addr)==b
            super().prime(table)
        else:
            global provider
            import provider
            self.info['accounts']=provider.install(programs,table,self.a.m,self.ix)
    def issue(self,records,category,target=130):
        assert records and all(len(v)<=2000000 for v in records)
        result=self.rpc.call(target,records,CAP)
        assert len(result)==len(records)
        self.stats[category]+=len(records)
        self.stats['transport_groups']+=1
        self.stats['raw_bytes']+=sum(map(len,records))+sum(map(len,result))
        return result
    def rpc_features(self,msgs,d):
        self.d['calls']+=len(msgs)
        parts=[record(m,64+32*d) for m in msgs]
        group=min(48,1800000//max(map(len,parts)))
        if d==256 and self.profile!='pilot':
            # Cap total attention work per call for long prefixes.
            group=min(group, max(8, 480//(max(map(len,parts))//1536)))
        records=[b'\x02'+b''.join(parts[j:j+group]) for j in range(0,len(parts),group)]
        raw=b''.join(self.issue(records,'feature_reads'))
        assert len(raw)==len(parts)*16*d
        a=np.frombuffer(raw,dtype='>i8').reshape(len(parts),d,2)
        vals=a[:,:,0]+(a[:,:,1]<0)+np.ldexp(a[:,:,1].astype('float64'),-64)
        return torch.from_numpy(vals.astype('float32'))
    def argmax(self,logits):
        def best(chunks):
            pieces=[]
            for x in chunks:
                b=qpack(x)
                pieces.append(record(self.sel['best']+u(32)+u(len(b))+b+bytes(-len(b)%32),32))
            self.d['calls']+=len(pieces)
            raw,=self.issue([b'\x03'+b''.join(pieces)],'feature_reads')
            assert len(raw)==32*len(pieces)
            return [int.from_bytes(raw[j:j+32],'big') for j in range(0,len(raw),32)]
        ids=[j*4096+k for j,k in enumerate(best(logits.split(4096)))]
        winner=ids[best([logits[ids]])[0]]
        assert winner==int(logits.argmax())
        return winner
    def group(self,keys,v):
        assert not self.pending
        if self.profile=='wide':
            all_jobs=[list(self.prepare(key,v)) for key in keys]
            outputs=self.issue([j[-1] for jobs in all_jobs for j in jobs],'projection_reads',128)
            for key,jobs in zip(keys,all_jobs):
                self.pending[key]=jobs,outputs[:len(jobs)]
                outputs=outputs[len(jobs):]
            assert not outputs
            return
        bins=[]
        for key in keys:
            jobs=list(self.prepare(key,v))
            self.pending[key]=(jobs,[None]*len(jobs))
            for j,(lane,_,rows,pages,msg) in enumerate(jobs):
                for box in bins:
                    if box[0]+pages<=54 and len(box[1])<6:break
                else:
                    box=[0,[]];bins.append(box)
                box[0]+=pages;box[1].append((key,j,rows,msg))
        single=len(v)==1
        records=[bytes([single])+b''.join(record(m,96+32*h) for k,j,h,m in items) for _,items in bins]
        for (_,items),buf in zip(bins,self.issue(records,'projection_reads')):
            pos=0
            for k,j,h,m in items:
                end=pos+96+(16 if single else 32)*h
                part=buf[pos:end];pos=end
                if single:part=part[:96]+expand(part[96:])
                self.pending[k][1][j]=part
            assert pos==len(buf)
    def rpc_mat(self,key,v):
        if key not in self.pending:
            if key.endswith('.q_proj'):keys=[key[:-6]+c+'_proj' for c in 'qkv']
            elif key.endswith('.gate_proj'):keys=[key,key[:-9]+'up_proj']
            else:keys=[key]
            self.group(keys,v)
        jobs,results=self.pending.pop(key)
        assert [r[-1] for r in jobs]==[r[-1] for r in self.prepare(key,v)]
        output=np.empty((self.indices[key][2],len(v),2),dtype='<i8')
        for (lane,j,h,pages,msg),b in zip(jobs,results):
            assert len(b)==96+32*h and b[:32]==u(64) and b[64:96]==u(32*h)
            self.stats['gas_inside']+=int.from_bytes(b[32:64],'big')
            self.stats['matrix_calls']+=1;self.stats['pages']+=pages
            block=np.frombuffer(b,offset=96,dtype='>u8').reshape(h,4)
            dst=output[j:j+h,lane:lane+2,:].view('<u8')
            dst[:,0,:]=block[:,3:1:-1]
            if lane+1<len(v):
                dst[:,1,:]=block[:,1::-1]
                dst[:,1,0]+=block[:,2]>>63
                dst[:,1,1]+=((dst[:,1,0]==0)&((block[:,2]>>63)==1))
            else:
                sign=np.where(block[:,2]>>63,np.uint64(2**64-1),np.uint64(0))
                assert (block[:,0]==sign).all() and (block[:,1]==sign).all()
        return output
    def layer(self,i,x):
        if self.profile=='pilot':return Batch.layer(self,i,x)
        def p(name,v):return self.project(f'model.layers.{i}.'+name+'_proj',v)
        def residual(x,y):return self.request([self.simple('residual',torch.cat([a,b])) for a,b in zip(x,y)])
        z=self.normalize(i*2,x)
        q,k,v=[p('self_attn.'+a,z) for a in 'qkv']
        hist=self.kv[i];start=len(hist)
        r=self.request([self.simple('rotate',torch.cat([a,b,self.table[start+j]])) for j,(a,b) in enumerate(zip(q,k))])
        att=[]
        for j,row in enumerate(r):
            query=row[:2048].view(32,64)
            hist.append(torch.stack([row[2048:].view(8,64),v[j].view(8,64)]))
            kv=torch.stack(hist)
            heads=[self.simple('attention',torch.cat([query[g*4:g*4+4],kv[:,0,g],kv[:,1,g]])) for g in range(8)]
            att.extend(heads)
        x=residual(x,p('self_attn.o',self.rpc_features(att,256).reshape(len(x),2048)))
        z=self.normalize(i*2+1,x)
        g=p('mlp.gate',z);up=p('mlp.up',z)
        ff=self.request([self.simple('gate',torch.cat([aa,bb])) for aa,bb in zip(g.reshape(-1,1024),up.reshape(-1,1024))])
        return residual(x,p('mlp.down',ff.reshape(len(x),5120)))
    def attempt(self,ids,reset,emit=True):
        self.stats=dict(pages=0,matrix_calls=0,projection_reads=0,feature_reads=0,
                        transport_groups=0,raw_bytes=0,gas_inside=0)
        if self.engine!='anvil':self.rpc.reset()
        r=self.run(ids,'eth_call',reset=reset,emit=emit)
        assert not self.pending
        r.update(self.stats)
        r['eth_calls']=r['projection_reads']+r['feature_reads']
        if self.engine!='anvil':
            s=self.rpc.s
            assert r['eth_calls']==s.calls and s.batches==r['transport_groups']
            assert s.work==(sum(h*c*((len(v)+1)//2) for _,h,c,v,_ in self.tape) if self.fast else 0)
            r.update(evm_gas=s.gas,peak=s.peak,http_posts=s.batches,io_bytes=s.bytes_io,fused_products=s.work)
        else:r['http_posts']=r['eth_calls']
        print('reads',r['eth_calls'],'bytes',r['raw_bytes'],'peak',r.get('peak'),flush=True)
        return r

@torch.inference_mode()
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--engine',choices=['anvil','stock','fast'],default='anvil')
    p.add_argument('--profile',choices=['pilot','tight','wide'],default='tight')
    p.add_argument('--case',choices=['math','japan','both'],default='both')
    p.add_argument('--tokens',type=int,default=2)
    p.add_argument('--prompt')
    p.add_argument('--name',help='Save prompt and measurements under results')
    args=p.parse_args()
    if args.name:
        if not args.name.isidentifier():p.error('Use an identifier as the result name')
        if (out/(args.name+'.json')).exists():p.error('Choose an unused name to preserve the existing record')
    torch.set_num_threads(1)
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    baseline=json.loads((here.parent/'v16/results/memo1.json').read_text())['runs']
    japan=json.loads((here.parent/'v16/results/memo8.json').read_text())['runs'][0]
    items=[(r['prompt'],r) for r in (baseline[0],japan)]
    if args.case!='both':items=items[0:1] if args.case=='math' else items[1:]
    if args.prompt is not None:items=[(args.prompt,None)]
    for text,_ in items:
        check=tok.encode(text,add_special_tokens=False).ids
        n=len(check)+int(check[:1]!=[0])
        if args.tokens<1 or n+args.tokens-1>32:
            p.error('At most 32 processed positions including start token and previous outputs')
    with evm.anvil():
        begin=clock()
        node=Packed(Run(single=True),args.engine,args.profile)
        try:
            info=node.info
            block=evm.rpc('eth_blockNumber')
            info.update(setup=clock()-begin,runs=[])
            print(info,flush=True)
            for prompt,ref in items:
                ids=tok.encode(prompt,add_special_tokens=False).ids
                if ids[:1]!=[0]:ids.insert(0,0)
                assert args.tokens>=1 and len(ids)+args.tokens-1<=32
                row=dict(prompt=prompt,steps=[],tokens=[])
                info['runs'].append(row)
                start=clock()
                for j in range(0,len(ids),6):
                    row['steps'].append(node.attempt(ids[j:j+6],j==0,j+6>=len(ids)))
                for j in range(args.tokens):
                    if j:row['steps'].append(node.attempt(row['tokens'][-1:],False))
                    t=row['steps'][-1]
                    if ref and j<len(ref['steps']):
                        for k in ('hashes','ids','emitted','products','pages','feature_calls'):
                            assert t[k]==ref['steps'][j][k], k
                    row['tokens'].append(t['emitted'])
                    row['answer']=tok.decode(row['tokens'])
                    row['wall_seconds']=clock()-start
                    if not j:row['first_wall']=row['wall_seconds']
                    print(repr(row['answer']),row['wall_seconds'],flush=True)
                    if args.name:save(args.name,info)
                    if t['emitted']==1:break
            assert evm.rpc('eth_blockNumber')==block
        finally:node.rpc.close()
if __name__=='__main__':main()
