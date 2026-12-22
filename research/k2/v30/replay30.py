"""End-to-end private stock Anvil deployment fixture. No external RPC endpoints."""
from bootstrap import *
import subprocess,tempfile
def provision(put):
    meta=json.loads((here/'results/layout.json').read_text())
    def write(first,b):
        for q in range(0,len(b),limit):
            put(first+q//limit,b'\0'+b[q:q+limit])
    table=(store/'table.bin').read_bytes()
    desc=(store/'descriptor.bin').read_bytes()
    palettes=(store/'palettes.bin').read_bytes()
    for name,data in [('table',table),('directory',desc),('palettes',palettes)]:
        assert sha(data).hex()==meta[name+'_sha256']
    write(0x2000000,table)
    write(0x2050000,desc)
    first=0x1000000
    with (store/'projection.bin').open('rb') as f:
        for i,n in enumerate(meta['sizes']):
            block=f.read(n)
            assert len(block)==n and desc[96*i:96*i+64]==u(first)+u(n)
            write(0x2060000+i,palettes[i*5056:i*5056+5056])
            write(first,block)
            first+=(n+limit-1)//limit
        assert not f.read(1) and first==0x1000000+meta['projection_pages']
    roots={}
    def keep(a,b):
        if a==0x3040000:
            b=b[:1+229*32]
            roots['catalog']=sha(b[1:]).hex()
        if a>=0x3020000:put(a,b)
    install(Run(single=True),matrix_groups(),keep)
    stream=extract()
    write(0x4000000,stream)
    hashes=b''.join(sha(stream[q:q+limit]) for q in range(0,len(stream),limit))
    catalog=bytearray()
    for j in range(0,len(hashes),16384):
        b=hashes[j:j+16384]
        put(0x5000000+j//16384,b'\0'+b)
        catalog.extend(sha(b))
    put(0x5ffffff,b'\0'+catalog)
    roots['root']=sha(catalog).hex()
    prior=json.loads((v25/'results/hybrid.json').read_text())
    assert all(prior[k]==x for k,x in roots.items())
    return roots

def setup(name="Adjusted"):
    jobs=[]
    samples={}
    info=dict(node=evm.rpc('web3_clientVersion'),chain=int(evm.rpc('eth_chainId'),16),
              cap=CAP,pages={},contracts={},checkpoint=control['checkpoint'])
    def flush():
        if jobs:
            res=live.send(jobs)
            assert sorted(d['id'] for d in res if 'result' in d)==sorted(d['id'] for d in jobs)
            jobs.clear()
    def put(addr,code):
        assert code[0]==0 and 1<len(code)<=24576
        key=hex(addr>>16)
        item=info['pages'].setdefault(key,dict(count=0,size=0,gas=0))
        item['size']+=len(code);item['gas']+=estimate(code);item['count']+=1
        samples.setdefault(key,code)
        if key=='0x100' and addr%8192==0:samples[hex(addr)]=code
        jobs.append(dict(id=addr,jsonrpc='2.0',method='anvil_setCode',params=[slot(addr),'0x'+code.hex()]))
        if len(jobs)==32:flush()
    info.update(provision(put))
    flush()
    c=info['contracts']
    vec,c['vector']=deploy(v.b.previous,'Vector',control['norm'])
    dense,c['dense']=deploy(here,name,'')
    reader,c['reader']=deploy(v25,'Reader',info['root'])
    args=u(int(vec,16)).hex()+info['catalog']+u(int(dense,16)).hex()+c['dense']['runtime_sha256']
    args+=u(int(reader,16)).hex()+c['reader']['runtime_sha256']
    model,c['model']=deploy(v25,'Hybrid',args)
    info['page_bytes']=sum(d['size'] for d in info['pages'].values())
    info['page_gas']=sum(d['gas'] for d in info['pages'].values())
    info['total_estimate']=info['page_gas']+sum(d['gas'] for d in c.values())
    info['eth_at_005']=info['total_estimate']*.05/1e9
    info['receipts']={}
    for k,b in samples.items():
        r=evm.send(dict(data='0x'+construction(b).hex()))
        cost=int(r['gasUsed'],16)
        assert cost==estimate(b) and evm.rpc('eth_getCode',r['contractAddress'],'latest')=='0x'+b.hex()
        info['receipts'][k]=cost
    print('setup',info['page_bytes'],info['total_estimate'],len(samples),flush=True)
    return info,dense,model

def main():
    with chain():
        t=clock()
        name="Span" if "--span" in sys.argv else "Adjusted"
        dest="span" if name=="Span" else "stock"
        info,kernel,model=setup(name)
        info['setup_seconds']=clock()-t
        from checks30 import check
        info['checks']=check(kernel)
        ref=json.loads((v29/'results/twin.json').read_text())
        info['prediction']=prev.predict(model,ref['prediction'])
        save(dest,info)
        if '--short' in sys.argv:return
        info['continued']=[]
        for r in ref['continued']:
            info['continued'].append(prev.predict(model,r))
            save(dest,info)
if __name__=='__main__':main()
