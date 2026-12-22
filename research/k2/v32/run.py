"""Authenticate deployed runtimes, then call with token IDs in an isolated subprocess."""
from deploy import *
import tempfile
def word(value):return format(int(value,16) if isinstance(value,str) else value,'064x')
def raw_call(node,data,addr=None,gas=GAS):
    args=dict(data=data,gas=hex(gas))
    if addr:args.update(to=addr)
    return bytes.fromhex(node.rpc('eth_call',args,'latest')[2:])
def inspect_pages(node,addr):
    template=art('Audit')['bytecode']['object']+word(addr)
    digest=hashlib.sha256()
    n=cnt=calls=peak=0
    group=[]
    def flush():
        nonlocal calls,peak
        first=n-len(group)+1
        got=raw_call(node,template+word(first)+word(len(group)))
        assert got==b'\0'+b''.join(group),first
        digest.update(got[1:])
        calls+=1
        peak=max(peak,len(group))
        group.clear()
    for b in batches():
        assert int.from_bytes(b[:2],'big')==n+1
        i=2
        while i<len(b):
            length=int.from_bytes(b[i:i+2],'big')
            i+=2
            p=b[i:i+length]
            assert p[0]==0 and len(p)==length
            group.append(hashlib.sha256(p).digest())
            cnt+=length
            n+=1
            i+=length
            if len(group)==128:flush()
    if group:flush()
    assert n==61614 and cnt==ref['page_bytes']
    return dict(pages=n,bytes=cnt,calls=calls,max_batch=peak,sha256_of_hashes=digest.hexdigest())
def programs(node,creator):
    c={}
    f=word(creator)
    c['vector']=node.deploy('Vector',record(20,'batch')['norm'],17)
    assert c['vector']['sha256']==ref['contracts']['vector']['runtime_sha256']
    c['kernel']=node.deploy('Span',f)
    c['reader']=node.deploy('Reader',ref['root']+f)
    args=word(c['vector']['address'])+ref['catalog']
    for key in ['kernel','reader']:
        args+=word(c[key]['address'])+c[key]['sha256']
    c['model']=node.deploy('Hybrid',args+f)
    return c
def probes(node,kernel):
    cases=record(30,'schedule')[-1]['cases']
    select=art('Span')['methodIdentifiers']['project(uint256,uint256,bytes,bytes)']
    replies=[]
    for row in cases:
        w=row['width']
        def vector(d):
            raw=b''.join(((((j*31+d)%213)-106)<<61).to_bytes(12,'big',signed=True) for j in range(w))
            return word(len(raw))+raw.hex()
        data='0x'+select+word(row['index'])+word(row['height'])+word(128)+word(160+12*w)+vector(0)+vector(17)
        actual=raw_call(node,data,kernel,READ_CAP)
        value=hashlib.sha256(actual).hexdigest()
        assert row['sha256']==value
        replies.append(dict(width=w,sha256=value))
    return replies
def predict(node,model,expected):
    sel=art('Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    block=node.rpc('eth_blockNumber')
    with tempfile.TemporaryDirectory() as tmp:
        cmd=[sys.executable,'-I','-S','-B',str(root.parent/'v22/client.py'),str(node.port),model,sel,str(READ_CAP),
             str(len(expected['tokens'])),*map(str,expected['ids'])]
        result=json.loads(subprocess.check_output(cmd,cwd=tmp))
    assert node.rpc('eth_blockNumber')==block
    result['ids']=expected['ids']
    for key in ['tokens','states','logits']:assert result[key]==expected[key],key
    print('checked prediction',result,flush=True)
    return result
def replay(node,report):
    factory=report['factory']['address']
    assert node.rpc('eth_chainId')=='0x7a69' and int(node.rpc('eth_getTransactionCount',factory,'latest'),16)==61615
    assert int(node.rpc('eth_blockNumber'),16)==1+report['transactions']
    result=dict(factory=factory,checkpoint=ref['checkpoint'])
    result['audit']=inspect_pages(node,factory)
    print('audited',result['audit'],flush=True)
    c=result['contracts']=programs(node,factory)
    gas=report['gas']+report['factory']['gas']+sum(entry['gas'] for entry in c.values())
    n=int(node.rpc('eth_blockNumber'),16)
    assert n==report['transactions']+5
    result.update(gas=gas,transactions=n,at_005_eth=gas*PRICE/1e18,max_price_wei=10**18//gas)
    save('model',result)
    print('deployments',n,gas,flush=True)
    result['probes']=probes(node,c['kernel']['address'])
    model=c['model']['address']
    print('three widths verified',flush=True)
    sel=art('Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    small='0x'+sel+word(64)+word(1)+word(2)+word(0)+word(16977)
    try:raw_call(node,small,model,GAS)
    except RuntimeError as e:
        assert 'revert' in str(e) or 'out of gas' in str(e).lower()
        result['regular_gas_error']=str(e)[:160]
    else:raise AssertionError('unexpected success')
    result['prediction']=predict(node,model,ref['prediction'])
    save('model',result)
