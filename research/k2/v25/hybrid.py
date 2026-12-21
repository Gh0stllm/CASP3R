"""Keep v23 projection lookup and pay the rANS cost only on embedding reads."""
from trial import (here,sha,file,evm,v,live,slot,deploy,control,u,estimate,PAGE,
                   chain,CAP,artifact,read,json,subprocess,sys,tempfile,Run)
from replay23 import provision
import struct
old=here.parent/'v23'

def extract():
    # Retain descriptor 1, its decoder, predictors, offsets and 4,016 groups.
    with file.open('rb') as f:
        f.seek(20)
        h,w,p,o,t=struct.unpack('>5I',f.read(20))
        assert (h,w)==(64256,1536) and o==p+2*(h+w)
        f.seek(t)
        table=f.read(65536)
        f.seek(p)
        coeff=f.read(o-p)
        n=h//16+1
        pointers=struct.unpack('>'+str(n)+'I',f.read(4*n))
        assert f.tell()==pointers[0]
        data=f.read(pointers[-1]-pointers[0])
        delta=40+len(table)-p
        return (bytes(20)+struct.pack('>5I',h,w,p+delta,o+delta,40)+table+coeff+
                b''.join((q+delta).to_bytes(4,'big') for q in pointers)+data)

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

def main():
    path=here/'results/hybrid.json'
    assert __debug__ and not path.exists()
    info=dict(node=evm.rpc('web3_clientVersion'),chain=int(evm.rpc('eth_chainId'),16),
              cap=CAP,pages={},contracts={},checkpoint=control['checkpoint'])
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
        jobs.append(dict(id=addr,jsonrpc='2.0',method='anvil_setCode',params=[slot(addr),'0x'+code.hex()]))
        if len(jobs)==32:flush()
    info['root']=pages(put)
    flush()
    c=info['contracts']
    vec,c['vector']=deploy(v.b.previous,'Vector',control['norm'])
    dense,c['dense']=deploy(old,'Dense','')
    reader,c['reader']=deploy(here,'Reader',info['root'])
    args=u(int(vec,16)).hex()+info['catalog']+u(int(dense,16)).hex()+c['dense']['runtime_sha256']
    args+=u(int(reader,16)).hex()+c['reader']['runtime_sha256']
    model,c['model']=deploy(here,'Hybrid',args)
    info['page_bytes']=sum(d['size'] for d in info['pages'].values())
    info['page_gas']=sum(d['gas'] for d in info['pages'].values())
    info['total_estimate']=info['page_gas']+sum(d['gas'] for d in c.values())
    info['eth_at_005']=info['total_estimate']*.05/1e9
    print('hybrid setup',info['page_bytes'],info['total_estimate'])
    info['block']=evm.rpc('eth_blockNumber')
    select=artifact(here,'Reader')['methodIdentifiers']['embedding(uint256)']
    ids=[0,16977]
    a=Run(single=True)
    info['tested']=[0,15,16,16977,64255]
    for i in info['tested']:
        result,_=read(evm.port,reader,select+u(i).hex(),CAP)
        assert result==u(32)+u(3072)+a.arr('model.embed_tokens')[i].astype('>u2').tobytes()
    select=artifact(here,'Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    with tempfile.TemporaryDirectory() as cwd:
        raw=subprocess.check_output([sys.executable,'-I','-S','-B',str(here.parent/'v22/client.py'),
            str(evm.port),model,select,str(CAP),'1',*map(str,ids)],cwd=cwd)
    got=json.loads(raw)
    got['ids']=ids
    print('hybrid result',got)
    assert evm.rpc('eth_blockNumber')==info['block']
    ref=json.loads((here/'results/control23.json').read_text())
    assert all(got[k]==ref[k] for k in ['ids','tokens','states','logits'])
    info['prediction']=got
    path.write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':
    with chain():main()
