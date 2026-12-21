"""Optional custom local revm run. Same Dense code, separate from stock Anvil."""
from replay23 import *
from layout23 import ct
from fixture import artifact,CAP
import provider

def preload():
    # Use the real constructor-produced runtimes, including immutable addresses.
    with evm.anvil():
        vec,_=deploy(v.b.previous,'Vector',control['norm'])
        kernel,detail=deploy(here,'Dense','')
        catalog='6bcf4fbcbcb5c66ef34b18ffdec471884ffdd0966095290868b743d6cb92aab5'
        args=u(int(vec,16)).hex()+catalog+u(int(kernel,16)).hex()+detail['runtime_sha256']
        model,_=deploy(here,'Model',args)
        addresses=(kernel,vec,model)
        programs=[bytes.fromhex(evm.rpc('eth_getCode',a,'latest')[2:]) for a in addresses]
    entries=[]
    held=[]
    def put(a,b):
        if a>=0x1000000:
            assert b[0]==0
            b=b[1:]
        held.append(b)
        entries.append(provider.Entry(a,ct.cast(b,ct.c_void_p).value,len(b)))
    for i,p in enumerate(programs):put(128+i,p)
    info=provision(put)
    assert info['catalog']==catalog
    addr=b''.join(bytes.fromhex(a[2:]) for a in addresses)
    provider.lib.init.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_size_t]
    assert provider.lib.init(addr,(provider.Entry*len(entries))(*entries),len(entries))
    return dict(programs=[sha(b).hex() for b in programs],accounts=len(entries),catalog=catalog)

def controls():
    selector=artifact(here,'Dense')['methodIdentifiers']['project(uint256,uint256,bytes,bytes)']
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
    p=argparse.ArgumentParser()
    p.add_argument('--name',required=True)
    p.add_argument('--long',action='store_true')
    args=p.parse_args()
    path=here/'results'/(args.name+'.json')
    assert args.name.isidentifier() and not path.exists()
    t=clock()
    info=preload()
    info.update(backend='custom revm 19.7.0, in-process',setup=clock()-t,runs=[])
    print(info)
    info['controls']=controls()
    provider.lib.elapsed.argtypes=[ct.c_size_t]
    provider.lib.elapsed.restype=ct.c_double
    selector=artifact(here,'Model')['methodIdentifiers']['generate(uint256[],uint256)']
    refs=json.loads((prev/'results/full.json').read_text())['runs']
    if args.long:
        seq=json.loads((here.parent/'v20/results/shape8.json').read_text())['runs'][0]
        refs=[dict(ids=seq['steps'][0]['ids'],tokens=seq['tokens'])]
    for ref in refs:
        data=bytes.fromhex(encode(selector,ref['ids'],len(ref['tokens'])))
        start=clock()
        status,gas,work,buf=provider.invoke(130,data,CAP,True)
        wall=clock()-start
        assert not status and len(buf)==32*(6+len(ref["tokens"]))
        words=[int.from_bytes(buf[i:i+32],'big') for i in range(0,len(buf),32)]
        row=dict(ids=ref['ids'],tokens=words[6:],states=buf[32:64].hex(),logits=buf[64:96].hex(),
                 seconds=wall,inner_gas=words[3],last_position_gas=words[4],accelerated=work)
        ticks=[provider.lib.elapsed(k) for k in range(1,3+len(ref["tokens"]))]
        assert 0<ticks[0]<ticks[-1]<wall and provider.lib.elapsed(len(ticks)+1)<0
        row.update(completed_seconds=ticks,decode_mean=(ticks[-1]-ticks[2])/(len(ticks)-3))
        print(row)
        for k in ('states','tokens','logits'):
            if k in ref:assert row[k]==ref[k],k
        info['runs'].append(row)
        path.write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':main()
