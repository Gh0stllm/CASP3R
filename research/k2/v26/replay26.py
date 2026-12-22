"""Stock Anvil, same v25 controller and embedding reader, paired dyadic projections."""
from paired import here,folder,report,limit,sha,u,Run,matrix_groups,json,sys,np,hashlib
previous=here.parent/'v25'
sys.path.insert(0,str(previous))
from hybrid import extract,evm,v,live,slot,deploy,control,estimate,chain,CAP,artifact,read,subprocess,tempfile
from layout23 import install,construction
import argparse

def provision(put):
    meta=json.loads(report.read_text())
    table=(folder/'table.bin').read_bytes()
    desc=(folder/'directory.bin').read_bytes()
    assert sha(table).hex()==meta['table'] and sha(desc).hex()==meta['directory']
    put(0x2000000,b'\0'+table)
    put(0x2050000,b'\0'+desc)
    first=0x1000000
    digest=hashlib.sha256()
    with (folder/'stream.bin').open('rb') as f:
        for i,n in enumerate(meta['sizes']):
            assert desc[96*i:96*i+64]==u(first)+u(n)
            while n:
                b=f.read(min(limit,n))
                assert len(b)==min(limit,n)
                digest.update(b)
                put(first,b'\0'+b)
                first+=1
                n-=len(b)
        assert not f.read(1) and digest.hexdigest()==meta['projection_sha256']
    install(Run(single=True),matrix_groups(),put)

PAGE=limit
def pages(put):
    provision(put)
    stream=extract()
    hashes=bytearray()
    for j in range(0,len(stream),PAGE):
        b=stream[j:j+PAGE]
        put(0x4000000+j//PAGE,b'\0'+b)
        hashes.extend(sha(b))
    catalog=bytearray()
    for j in range(0,len(hashes),16384):
        b=hashes[j:j+16384]
        put(0x5000000+j//16384,b'\0'+b)
        catalog.extend(sha(b))
    put(0x5ffffff,b'\0'+catalog)
    return sha(catalog).hex()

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
    first=int.from_bytes((folder/'directory.bin').read_bytes()[offset:offset+32],'big')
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
    args=p.parse_args()
    assert args.name.isidentifier()
    path=here/'results'/(args.name+'.json')
    assert __debug__ and not path.exists()
    info=dict(node=evm.rpc('web3_clientVersion'),chain=int(evm.rpc('eth_chainId'),16),
              cap=CAP,pages={},contracts={},checkpoint=control['checkpoint'])
    samples={}
    jobs=[]
    def flush():
        if not jobs:return
        res=live.send(jobs)
        assert sorted(d['id'] for d in res if 'result' in d)==sorted(d['id'] for d in jobs)
        jobs.clear()
    def put(addr,code):
        if 0x3000000<=addr<0x3020000:return
        if addr==0x3040000:
            code=code[:1+229*32]
            info['catalog']=sha(code[1:]).hex()
        assert code[0]==0 and 1<len(code)<=24576
        item=info['pages'].setdefault(hex(addr>>16),dict(count=0,size=0,gas=0))
        item['size']+=len(code);item['gas']+=estimate(code);item['count']+=1
        samples.setdefault(hex(addr>>16),code)
        jobs.append(dict(id=addr,jsonrpc='2.0',method='anvil_setCode',params=[slot(addr),'0x'+code.hex()]))
        if len(jobs)==32:flush()
    info['root']=pages(put)
    flush()
    c=info['contracts']
    vec,c['vector']=deploy(v.b.previous,'Vector',control['norm'])
    dense,c['dense']=deploy(here,'Dense','')
    reader,c['reader']=deploy(previous,'Reader',info['root'])
    args=u(int(vec,16)).hex()+info['catalog']+u(int(dense,16)).hex()+c['dense']['runtime_sha256']
    args+=u(int(reader,16)).hex()+c['reader']['runtime_sha256']
    model,c['model']=deploy(previous,'Hybrid',args)
    info['page_bytes']=sum(d['size'] for d in info['pages'].values())
    info['page_gas']=sum(d['gas'] for d in info['pages'].values())
    info['total_estimate']=info['page_gas']+sum(d['gas'] for d in c.values())
    info['eth_at_005']=info['total_estimate']*.05/1e9
    print('hybrid setup',info['page_bytes'],info['total_estimate'])
    info['receipts']={}
    for k,code in samples.items():
        rec=evm.send(dict(data='0x'+construction(code).hex()))
        assert evm.rpc('eth_getCode',rec['contractAddress'],'latest')=='0x'+code.hex()
        assert int(rec['gasUsed'],16)==estimate(code)
        info['receipts'][k]=estimate(code)
    check(dense)
    info.update(probes=9,tamper=3)
    info['block']=evm.rpc('eth_blockNumber')
    select=artifact(previous,'Reader')['methodIdentifiers']['embedding(uint256)']
    ids=[0,16977]
    a=Run(single=True)
    info['tested']=[0,15,16,16977,64255]
    for i in info['tested']:
        result,_=read(evm.port,reader,select+u(i).hex(),CAP)
        assert result==u(32)+u(3072)+a.arr('model.embed_tokens')[i].astype('>u2').tobytes()
    select=artifact(previous,'Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    print('running prediction',ids)
    with tempfile.TemporaryDirectory() as cwd:
        raw=subprocess.check_output([sys.executable,'-I','-S','-B',str(here.parent/'v22/client.py'),
            str(evm.port),model,select,str(CAP),'1',*map(str,ids)],cwd=cwd)
    got=json.loads(raw)
    got['ids']=ids
    print('hybrid result',got)
    assert evm.rpc('eth_blockNumber')==info['block']
    ref=json.loads((previous/'results/control23.json').read_text())
    assert all(got[k]==ref[k] for k in ['ids','tokens','states','logits'])
    info['prediction']=got
    path.write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':
    with chain():main()
