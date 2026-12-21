"""Authenticated, code-resident stream on an ephemeral private chain only."""
import sys
from build import here,file,record,sha,np,json,time,prior
sys.path.insert(0,str(here.parent/'v23'))
from layout23 import evm,v,live,slot,Run,install,deploy,control,u,estimate,construction
from fixture import chain,CAP,artifact
from client import read,encode
import tempfile,subprocess,argparse
PAGE=24575

def setup():
    layout=json.loads(record.read_text())
    info=dict(checkpoint=layout['checkpoint'],node=evm.rpc('web3_clientVersion'),cap=CAP,
              chain=int(evm.rpc('eth_chainId'),16),pages={},contracts={},probes=[])
    samples={}
    jobs=[]
    def flush():
        if jobs:
            res=live.send(jobs)
            assert sorted(d['id'] for d in res if 'result' in d)==sorted(d['id'] for d in jobs)
            jobs.clear()
    def put(addr,data,key):
        code=b'\0'+data
        assert len(code)<=24576
        gas=estimate(code)
        entry=info['pages'].setdefault(key,dict(size=0,gas=0,count=0))
        entry['size']+=len(code);entry['gas']+=gas;entry['count']+=1
        samples.setdefault(key,code)
        if addr%4800==0:samples[str(addr)]=code
        if gas>estimate(samples.get('peak',b'\0')):samples['peak']=code
        jobs.append(dict(id=addr,jsonrpc='2.0',method='anvil_setCode',params=[slot(addr),'0x'+code.hex()]))
        if len(jobs)==32:flush()
    assert file.stat().st_size==layout['bytes']
    leaf=bytearray()
    with file.open('rb') as f:
        for i,b in enumerate(iter(lambda:f.read(PAGE),b'')):
            put(0x1000000+i,b,'stream')
            leaf.extend(sha(b))
    cat=bytearray()
    for i in range(0,len(leaf),16384):
        group=bytes(leaf[i:i+16384])
        put(0x2000000+i//16384,group,'hashes')
        cat.extend(sha(group))
    put(0x2ffffff,bytes(cat),'hashes')
    info['root']=sha(cat).hex()
    groups={m['name'][:-7]:(0,i,m['width'],m['height']) for i,m in enumerate(layout['matrices'])}
    assert groups['model.embed_tokens'][1]==1
    a=Run(single=True)
    def keep(addr,code):
        if addr==0x3040000:
            plan=code[1:1+229*32]
            put(addr,plan,'plan')
            info['catalog']=sha(plan).hex()
        elif 0x3020000<=addr<0x3040000:
            put(addr,code[1:],'norms_positions')
    install(a,groups,keep)
    flush()
    contracts=info['contracts']
    vec,contracts['vector']=deploy(v.b.previous,'Vector',control['norm'])
    dense,contracts['dense']=deploy(here,'Dense',info['root'])
    args=u(int(vec,16)).hex()+info['catalog']+u(int(dense,16)).hex()+contracts['dense']['runtime_sha256']
    model,contracts['model']=deploy(here,'Model',args)
    info['page_bytes']=sum(d['size'] for d in info['pages'].values())
    info['page_gas']=sum(d['gas'] for d in info['pages'].values())
    info['total_estimate']=info['page_gas']+sum(d['gas'] for d in contracts.values())
    info['eth_at_005']=info['total_estimate']*.05/1e9
    info['sample_receipts']=[]
    for name,code in samples.items():
        rec=evm.send(dict(data='0x'+construction(code).hex()))
        addr=rec['contractAddress']
        assert evm.rpc('eth_getCode',addr,'latest')=='0x'+code.hex()
        assert int(rec['gasUsed'],16)==estimate(code)
        info['sample_receipts'].append([name,len(code),estimate(code),sha(code).hex()])
        # Separate creation samples have no references from the model.
    info['block']=evm.rpc('eth_blockNumber')
    print('setup',info['page_bytes'],info['total_estimate'],info['eth_at_005'],len(samples))
    return info,model,dense,a,layout

def probe(info,dense,a,layout):
    selectors=artifact(here,'Dense')['methodIdentifiers']
    def request(name,msg):
        return read(evm.port,dense,selectors[name]+msg.hex(),CAP)[0]
    def check(i,g,project):
        row=layout['matrices'][i]
        x=a.arr(row['name'][:-7])[16*g:16*g+16]
        msg=u(i)+u(g)
        result=request('restore(uint256,uint256)',msg)
        assert result==u(32)+u(x.size*2)+x.astype('>u2').tobytes(),(i,g)
        if project:
            scaled=np.ldexp((x.astype('<u4')<<16).view('<f4').astype('float64'),45)
            assert np.array_equal(scaled,scaled.astype('int64')) and abs(scaled).max()<2**48
            q=np.array([((j*37+7)%255)-127 for j in range(row['width'])],dtype=object)
            values=b''.join(int(b).to_bytes(32,'big',signed=True) for b in q)
            expect=scaled.astype('int64')@q
            got=request('dot(uint256,uint256,int256[])',msg+u(96)+u(len(q))+values)
            assert got==b''.join(int(b).to_bytes(32,'big',signed=True) for b in expect)
        info['probes'].append([i,g,sha(result[64:]).hex()])
    for i,m in enumerate(layout['matrices']):
        check(i,(37*i+13)%(m['height']//16),i!=1)
        if i%50==0:print('verified matrix',i)
    for i in (0,1,197):
        check(i,0,False)
        check(i,layout['matrices'][i]['height']//16-1,False)
    for i in (0,15,16,64255):
        row=a.arr('model.embed_tokens')[i].astype('>u2').tobytes()
        assert request('embedding(uint256)',u(i))==u(32)+u(3072)+row
    info['rejected']=[]
    for addr in [0x1000000,0x2000000,0x2ffffff]:
        original=evm.rpc('eth_getCode',slot(addr),'latest')
        bad=original[:50]+format(int(original[50:52],16)^1,'02x')+original[52:]
        evm.rpc('anvil_setCode',slot(addr),bad)
        try: request('restore(uint256,uint256)',u(0)+u(0))
        except ValueError as e:
            assert 'revert' in str(e)
            info['rejected'].append(hex(addr))
        else: raise AssertionError('unverified input')
        finally: evm.rpc('anvil_setCode',slot(addr),original)
    for i,g in [(198,0),(0,4016)]:
        try: request('restore(uint256,uint256)',u(i)+u(g))
        except ValueError as e:
            assert 'revert' in str(e)
            info['rejected'].append([i,g])
        else:raise AssertionError('invalid range')
    check(0,0,False)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--name',required=True)
    p.add_argument('--prompt')
    args=p.parse_args()
    dest=here/'results'/(args.name+'.json')
    assert args.name.isidentifier() and not dest.exists()
    t=time.perf_counter()
    info,model,dense,a,layout=setup()
    info['setup_seconds']=time.perf_counter()-t
    t=time.perf_counter()
    probe(info,dense,a,layout)
    info['probe_seconds']=time.perf_counter()-t
    print('probe',len(info['probes']),info['probe_seconds'])
    dest.write_text(json.dumps(info,indent=2)+'\n')
    if args.prompt is not None:
        tok=v.Tokenizer.from_file(str(v.cache/'tokenizer.json'))
        ids=tok.encode('<|begin_of_text|>'+args.prompt,add_special_tokens=False).ids
        assert 1<=len(ids)<=2
        selector=artifact(here,'Model')['methodIdentifiers']['generate(uint256[],uint256)']
        print('running',ids)
        with tempfile.TemporaryDirectory() as cwd:
            raw=subprocess.check_output([sys.executable,'-I','-S','-B',str(here.parent/'v22/client.py'),
                str(evm.port),model,selector,str(CAP),'1',*map(str,ids)],cwd=cwd)
        got=json.loads(raw)
        got.update(ids=ids,prompt=args.prompt,completion=tok.decode(got['tokens']))
        print('generated',got)
        assert evm.rpc('eth_blockNumber')==info['block']
        info['prediction']=got
        dest.write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':
    with chain(): main()
