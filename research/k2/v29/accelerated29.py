"""Optional v29 local revm replay. Only the pinned Twin hot loop is accelerated."""
from replay29 import *
from fast import provider,ct,encode
import time
previous=v25

def setup():
    entries=[]
    keep=[]
    info={}
    def put(a,b):
        if a>=0x1000000:
            assert b[0]==0
            b=b[1:]
        keep.append(b)
        entries.append(provider.Entry(a,ct.cast(b,ct.c_void_p).value,len(b)))
    info.update(provision(put))
    with chain():
        vec,_=deploy(v.b.previous,'Vector',control['norm'])
        dense,d=deploy(here,'Twin','')
        reader,r=deploy(previous,'Reader',info['root'])
        # v23's local provider maps three constructor addresses and uses
        # numeric addresses directly for all additional accounts.
        evm.rpc('anvil_setCode',slot(131),evm.rpc('eth_getCode',reader,'latest'))
        args=u(int(vec,16)).hex()+info['catalog']+u(int(dense,16)).hex()+d['runtime_sha256']
        args+=u(131).hex()+r['runtime_sha256']
        model,_=deploy(previous,'Hybrid',args)
        addresses=[dense,vec,model]
        info['programs']=[]
        for i,a in enumerate(addresses+[slot(131)]):
            b=bytes.fromhex(evm.rpc('eth_getCode',a,'latest')[2:])
            info['programs'].append(sha(b).hex())
            put(128+i,b)
    addr=b''.join(bytes.fromhex(a[2:]) for a in addresses)
    provider.lib.init.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_size_t]
    assert provider.lib.init(addr,(provider.Entry*len(entries))(*entries),len(entries))
    return dict(info,accounts=len(entries),backend='v29 custom revm, numeric Reader address 131')

def controls():
    selector=artifact(here,'Twin')['methodIdentifiers']['project(uint256,uint256,bytes,bytes)']
    results=[]
    for width in (1536,2048,5120):
        key,(_,i,w,h)=min(((k,d) for k,d in matrix_groups().items() if d[2]==width),key=lambda t:t[1][3])
        for kind in ['one','pair','fallback','low_gas']:
            def payload(j):
                vals=[int((k*19+j)%97-48)<<60 for k in range(w)]
                if kind=='fallback': vals[29]=1
                return live.dyn(b''.join(v.to_bytes(12,'big',signed=True) for v in vals))
            packet=bytes.fromhex(selector)+u(i)+u(h)+u(128)+u(160+12*w)+payload(0)
            packet+=payload(7) if kind in ('pair','fallback') else u(0)
            cap=9000000 if kind=='low_gas' else CAP
            normal=provider.invoke(128,packet,cap,False)
            quick=provider.invoke(128,packet,cap,True)
            print(w,kind,normal[:3],quick[:3])
            assert normal[:2]==quick[:2] and normal[3]==quick[3]
            assert (normal[0]!=0)==(kind=='low_gas')
            if kind in ('one','pair'):assert quick[2]==h*w
            if kind=='fallback':assert quick[2]==0
            results.append(dict(width=w,mode=kind,status=quick[0],gas=quick[1],
                                accelerated=quick[2],sha256=sha(quick[3]).hex()))
    return results

def main():
    dest=here/'results'/('wide.json' if '--wide' in sys.argv else 'accelerated.json')
    assert __debug__
    start=time.perf_counter()
    info=setup()
    info.update(setup=time.perf_counter()-start,runs=[])
    print(info)
    info["controls"]=controls()
    if '--check' in sys.argv:return
    selector=artifact(previous,'Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    provider.lib.elapsed.argtypes=[ct.c_size_t]
    provider.lib.elapsed.restype=ct.c_double
    provider.lib.take_small.restype=ct.c_uint64
    provider.lib.take_small()
    for ref in [json.loads((previous/'results/control23.json').read_text()),
                json.loads((here.parent/'v23/results/solo.json').read_text())['runs'][0]]:
        data=bytes.fromhex(encode(selector,ref['ids'],len(ref['tokens'])))
        start=time.perf_counter()
        cap=CAP
        status,gas,work,b=provider.invoke(130,data,cap,True)
        elapsed=time.perf_counter()-start
        assert not status and len(b)==32*(6+len(ref['tokens']))
        words=[int.from_bytes(b[i:i+32],'big') for i in range(0,len(b),32)]
        row=dict(ids=ref['ids'],tokens=words[6:],states=b[32:64].hex(),logits=b[64:96].hex(),
                 inner_gas=words[3],accelerated=work,seconds=elapsed)
        steps=(len(ref['ids'])+1)//2+len(ref['tokens'])-1
        ticks=[provider.lib.elapsed(i+1) for i in range(steps)]
        assert 0<ticks[0]<=ticks[-1]<elapsed and provider.lib.elapsed(steps+1)<0
        row.update(completed_seconds=ticks,cap=cap)
        if len(ref['tokens'])>1:
            row['mean_followup']=(ticks[-1]-ticks[-len(ref['tokens'])])/(len(ref['tokens'])-1)
        row['range_checked']=provider.lib.take_small()
        assert (row['range_checked']==0)==('--wide' in sys.argv)
        print(row)
        for k in ('tokens','states','logits','accelerated'):assert row[k]==ref[k],k
        if len(ref['tokens'])==1:assert row['inner_gas']==json.loads((here/'results/twin.json').read_text())['prediction']['inner_gas']
        info['runs'].append(row)
    dest.write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':main()
