"""All neural kernels through loopback eth_call. No network services or external keys."""
from batch import *
from concurrent.futures import ThreadPoolExecutor
import threading,http.client
ROOT='6c2230f53bb8d389974e6622f6b61531647e17affdb430d51073e2a3ed8e3f34'
CAP=int(os.getenv('CALL_CAP','500000000'))
assert 1_000_000<=CAP<=500_000_000
local=threading.local()
def send(req):
    if not hasattr(local,'conn'):local.conn=http.client.HTTPConnection('127.0.0.1',evm.port,timeout=180)
    c=local.conn
    c.request('POST','/',json.dumps(req).encode(),{'Content-Type':'application/json'})
    r=c.getresponse();data=r.read()
    assert r.status==200,str(data[:120])
    return json.loads(data)
def rpcmap(pool,addr,msgs,gas):
    def call(m):
        t=send(dict(jsonrpc='2.0',id=1,method='eth_call',params=[dict(to=addr,data='0x'+m.hex(),gas=hex(gas)),'latest']))
        assert 'result' in t,str(t)[:220]
        return bytes.fromhex(t['result'][2:])
    return pool.map(call,msgs)
def wordtable():
    raw=np.arange(65536,dtype='>u2').view('<u2').astype('uint32')
    e=(raw>>7)&255
    values=np.where((e>=89)&(e<=129),raw,0)
    scaled=np.ldexp((values<<16).view('<f4').astype('float64'),45)
    assert (scaled==np.trunc(scaled)).all() and abs(scaled).max()<2**48
    return scaled.astype('>i8').tobytes()
class Node(Batch):
    def __init__(self,a,pool):
        super().__init__(a)
        self.pool=pool;self.chunk=int(os.getenv('PAGES','12'));assert 1<=self.chunk<=32
        self.info=dict(chain=31337,node=evm.rpc('web3_clientVersion'),cap=CAP,pages_per_call=self.chunk,checkpoint=digest,root=ROOT,norm=self.d['root'])
        self.ix=list(struct.iter_unpack('>QHH32s',(out/'index.bin').read_bytes()))
        assert len(self.ix)==8028
        tree=[[v[3] for v in self.ix]+[bytes(32)]*164]
        while len(tree[-1])>1:
            prev=tree[-1];tree.append([sha(prev[j]+prev[j+1]) for j in range(0,len(prev),2)])
        assert tree[-1][0].hex()==ROOT
        self.proofs=[b''.join(tree[j][(i>>j)^1] for j in range(13)) for i in range(8028)]
        self.indices={};idx=0
        for k,v in sorted(a.meta.items(),key=lambda kv:kv[1]['data_offsets'][0]):
            if len(v['shape'])!=2 or 'embed_tokens' in k:continue
            h,c=v['shape'];per=122880//c
            self.indices[k[:-7]]=idx,per,h,c
            for j in range(0,h,per):
                assert self.ix[idx][:3]==(29320+v['data_offsets'][0]+2*j*c,c,min(per,h-j))
                idx+=1
        assert idx==8028 and len(self.indices)==197
        table=wordtable()
        art=json.load(open('out/Pages.sol/Pages.json'))
        self.selmat=bytes.fromhex(next(v for k,v in art['methodIdentifiers'].items() if k.startswith('project(')))
        rec=evm.send(dict(data=art['bytecode']['object']+sha(table).hex()))
        self.target=rec['contractAddress']
        self.info.update(dictionary=sha(table).hex(),code=sha(bytes.fromhex(evm.rpc('eth_getCode',self.target,'latest')[2:])).hex())
        self.prime(table);self.reset()
    def prime(self,table):
        t=clock();batch=[];accounts=0
        def chunks(base,b):
            for j in range(0,len(b),24575):
                addr=base+j//24575
                batch.append(dict(jsonrpc='2.0',id=addr,method='anvil_setCode',params=['0x'+format(addr,'040x'),'0x00'+b[j:j+24575].hex()]))
        chunks(0x2000000,table)
        with (cache/'restored.safetensors').open('rb') as f:
            for i,(off,c,r,hh) in enumerate(self.ix):
                f.seek(off);b=f.read(2*c*r);assert sha(u(c)+u(r)+sha(b))==hh
                chunks(0x1000000+16*i,b)
                if len(batch)>=24 or i==8027:
                    ans=send(batch)
                    assert sorted(z['id'] for z in ans if 'result' in z)==sorted(z['id'] for z in batch)
                    accounts+=len(batch);batch.clear()
                if i%2000==0:print('load',i,round(clock()-t,2),flush=True)
        self.info.update(accounts=accounts,weight_bytes=sum(2*c*r for _,c,r,_ in self.ix),load_seconds=clock()-t)
        print('loaded',self.info['load_seconds'],flush=True)
    def reset(self):
        self.stats=dict(matrix_calls=0,pages=0,gas_inside=0,max_inside=0,over_50m=0,input_bytes=0,output_bytes=0)
    def rpc_features(self,msgs,d):
        self.d['calls']+=len(msgs);self.d['calldata']+=sum(map(len,msgs))
        return vector(b''.join(rpcmap(self.pool,self.addr,msgs,49000000)),len(msgs),d)
    def prepare(self,key,v):
        idx,per,h,c=self.indices[key]
        for lane in range(0,len(v),2):
            a=np.zeros((c,2),dtype='>i8')
            a[:,:min(2,len(v)-lane)]=v[lane:lane+2].T
            packed=a.tobytes()
            for j in range(0,h,per*self.chunk):
                start=idx+j//per
                count=min(h-j,per*self.chunk)
                num=(count+per-1)//per
                proof=b''.join(self.proofs[start:start+num])
                msg=self.selmat+u(start)+u(c)+u(count)+u(160)+u(192+len(proof))+dyn(proof)+dyn(packed)
                yield lane,j,count,num,msg
    def rpc_mat(self,key,v):
        idx,per,h,c=self.indices[key];n=len(v)
        jobs=list(self.prepare(key,v))
        dest=np.empty((h,n,2),dtype='<i8')
        for (lane,j,count,num,msg),b in zip(jobs,rpcmap(self.pool,self.target,[z[-1] for z in jobs],CAP)):
            assert len(b)==96+32*count and b[:32]==u(64) and b[64:96]==u(32*count)
            used=int.from_bytes(b[32:64],'big')
            d=self.stats;d['gas_inside']+=used;d['max_inside']=max(used,d['max_inside'])
            d['over_50m']+=int(used>50_000_000);d['matrix_calls']+=1;d['pages']+=num
            d['input_bytes']+=len(msg);d['output_bytes']+=len(b)
            block=np.frombuffer(b,offset=96,dtype='>u8').reshape(count,4)
            dst=dest[j:j+count,lane:lane+2,:].view('<u8')
            dst[:,0,:]=block[:,3:1:-1]
            if lane+1<n:
                dst[:,1,:]=block[:,1::-1]
                dst[:,1,0]+=block[:,2]>>63
                dst[:,1,1]+=((dst[:,1,0]==0)&((block[:,2]>>63)==1))
            else:assert ((block[:,0]==block[:,1])&(block[:,0]==np.where(block[:,2]>>63,np.uint64(2**64-1),np.uint64(0)))).all()
        return dest
    def layer(self,i,x):
        y=super().layer(i,x)
        if i%4==3 or i==0:print('layer',i+1,'elapsed',round(clock()-self.started,2),'calls',self.stats['matrix_calls'],flush=True)
        return y
    def step(self,ids,reset,emit=True):
        self.reset();self.started=clock()
        r=self.run(ids,'eth_call',reset=reset,emit=emit)
        r.update(self.stats);return r
    def checks(self):
        key='model.layers.0.self_attn.q_proj';v=np.random.default_rng(42).integers(-2**57,2**57,(2,1536),dtype=np.int64)
        result=self.rpc_mat(key,v)
        w=self.a.tensor(key).numpy()
        for j in (0,32,959,1535):
            for lane in (0,1):
                ref=sum(int(float(a)*2**45)*int(b) for a,b in zip(w[j],v[lane]))
                assert ref==int.from_bytes(result[j,lane].tobytes(),'little',signed=True)
        msg=next(self.prepare(key,v))[-1]
        bad=bytearray(msg);bad[196]^=1
        for data,limit,label in [(bytes(bad),CAP,'proof'),(msg,50000000,'standard')]:
            try:evm.rpc('eth_call',dict(to=self.target,data='0x'+data.hex(),gas=hex(limit)),'latest')
            except RuntimeError as exc:self.info[label]=str(exc)[:180]
            else:self.info[label]='accepted'
        assert 'revert' in self.info['proof'].lower()
        self.info['sample_gas']=self.stats['max_inside']
        print('probe',self.info,flush=True)
@torch.inference_mode()
def main():
    torch.set_num_threads(1)
    with evm.anvil(),ThreadPoolExecutor(max_workers=8) as pool:
        t=clock();node=Node(Run(single=True),pool)
        node.info['init_seconds']=clock()-t
        node.checks()
        tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
        ref=json.load(open(out/'bos_probes.json'))
        start=evm.rpc('eth_blockNumber');node.info.update(start=start,runs=[])
        for idx in map(int,os.getenv('CASES','0 1').split()):
            p=ref[idx]['prompt']
            ids=tok.encode(p,add_special_tokens=False).ids
            result=dict(prompt=p,steps=[],tokens=[]);node.info['runs'].append(result)
            for j in range(2):
                step=node.step(ids if j==0 else result['tokens'][-1:],reset=j==0)
                assert step['hashes']==ref[idx]['steps'][j]['hashes'],step
                result['steps'].append(step);result['tokens'].append(step['emitted'])
                result['answer']=tok.decode(result['tokens'])
                print('reply',repr(result['answer']),flush=True)
                node.info['end']=evm.rpc('eth_blockNumber')
                assert node.info['end']==start
                save('rpc',node.info)
            assert result['tokens']==ref[idx]['tokens']
if __name__=='__main__':main()
