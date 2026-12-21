"""Optional private v23 interpreter. Only the unchanged Dense kernel is accelerated."""
from hybrid import (pages,old,here,sha,evm,v,deploy,control,u,slot,CAP,artifact,json,chain)
from fast import provider,ct,encode
import time

def setup():
    entries=[]
    keep=[]
    info={}
    def put(a,b):
        if 0x3000000<=a<0x3020000:return
        if a==0x3040000:
            b=b[:1+229*32]
            info['catalog']=sha(b[1:]).hex()
        if a>=0x1000000:
            assert b[0]==0
            b=b[1:]
        keep.append(b)
        entries.append(provider.Entry(a,ct.cast(b,ct.c_void_p).value,len(b)))
    info['root']=pages(put)
    with chain():
        vec,_=deploy(v.b.previous,'Vector',control['norm'])
        dense,d=deploy(old,'Dense','')
        reader,r=deploy(here,'Reader',info['root'])
        # v23's local provider maps three constructor addresses and uses
        # numeric addresses directly for all additional accounts.
        evm.rpc('anvil_setCode',slot(131),evm.rpc('eth_getCode',reader,'latest'))
        args=u(int(vec,16)).hex()+info['catalog']+u(int(dense,16)).hex()+d['runtime_sha256']
        args+=u(131).hex()+r['runtime_sha256']
        model,_=deploy(here,'Hybrid',args)
        addresses=[dense,vec,model]
        info['programs']=[]
        for i,a in enumerate(addresses+[slot(131)]):
            b=bytes.fromhex(evm.rpc('eth_getCode',a,'latest')[2:])
            info['programs'].append(sha(b).hex())
            put(128+i,b)
    addr=b''.join(bytes.fromhex(a[2:]) for a in addresses)
    provider.lib.init.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_size_t]
    assert provider.lib.init(addr,(provider.Entry*len(entries))(*entries),len(entries))
    return dict(info,accounts=len(entries),backend='v23 custom revm, numeric Reader address 131')

def main():
    dest=here/'results/accelerated.json'
    assert __debug__ and not dest.exists()
    start=time.perf_counter()
    info=setup()
    info.update(setup=time.perf_counter()-start,runs=[])
    print(info)
    selector=artifact(here,'Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    for ref in [json.loads((here/'results/control23.json').read_text()),
                json.loads((old/'results/solo.json').read_text())['runs'][0]]:
        data=bytes.fromhex(encode(selector,ref['ids'],len(ref['tokens'])))
        start=time.perf_counter()
        status,gas,work,b=provider.invoke(130,data,CAP,True)
        elapsed=time.perf_counter()-start
        assert not status and len(b)==32*(6+len(ref['tokens']))
        words=[int.from_bytes(b[i:i+32],'big') for i in range(0,len(b),32)]
        row=dict(ids=ref['ids'],tokens=words[6:],states=b[32:64].hex(),logits=b[64:96].hex(),
                 inner_gas=words[3],accelerated=work,seconds=elapsed)
        print(row)
        for k in ('tokens','states','logits','accelerated'):assert row[k]==ref[k],k
        info['runs'].append(row)
    dest.write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':main()
