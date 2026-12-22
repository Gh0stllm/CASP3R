"""Preload local revm, without any public provider or transaction."""
from pathlib import Path
import os,sys,ctypes as ct,math,json,hashlib
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'v30'))
cwd=Path.cwd()
try:
    import accelerated30 as prev
finally:
    os.chdir(cwd)
import torch
from tokenizers import Tokenizer
provider=prev.provider
sha=lambda b:hashlib.sha256(b).digest()
CAP=9_000_000_000_000
def save(name,obj):
    dest=base/'results'/(name+'.json')
    dest.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def artifact(directory,name):
    return json.loads((directory/f'out/{name}.sol/{name}.json').read_text())
def bind(directory,name,word=None):
    d=artifact(directory,name)['deployedBytecode']
    code=bytearray.fromhex(d['object'][2:])
    if word is not None:
        [refs]=d['immutableReferences'].values()
        assert len(word)==32
        for r in refs:
            i=r['start']
            assert r['length']==32 and code[i:i+32]==bytes(32)
            code[i:i+32]=word
    else:assert not d.get('immutableReferences')
    assert len(code)<=24576
    return bytes(code)
def positions():
    # Same YaRN frequency rule and float32 order as v15.
    corr=lambda n:32*math.log(8192/(n*2*math.pi))/math.log(1e6)
    lo,hi=math.floor(corr(128)),math.ceil(corr(4))
    ramp=((torch.arange(32).float()-lo)/(hi-lo)).clamp(0,1)
    f=1./(1e6**(torch.arange(32).float()/32))
    ang=torch.outer(torch.arange(8192).float(),f*(1-ramp)+f/16*ramp).repeat(1,2)
    coeff=torch.cat([ang.cos(),ang.sin()],1)*1.2772588722239782
    assert torch.equal(coeff[:32],prev.live.coefficients())
    return [prev.live.q64(row) for row in coeff]
def preload(put):
    coeff=positions()
    slabs=[b''.join(coeff[i:i+15]).ljust(23040,b'\0') for i in range(0,8192,15)]
    assert len(slabs)==547
    info={}
    def emit(a,b):
        if 0x3030000<=a<0x3030020:
            assert b==b'\0'+coeff[a-0x3030000]
            return
        if a==0x3040000:
            assert len(b)==1+229*32
            b=b[:1+197*32]+b''.join(map(sha,slabs))
            info['catalog']=sha(b[1:]).hex()
        put(a,b)
    roots=prev.provision(emit)
    for j,slab in enumerate(slabs):
        put(0x3030000+j,b'\0'+slab)
    programs=[bind(prev.here,'Span'),bind(base,'Vector',bytes.fromhex(prev.control['norm'])),
              bind(base,'Hybrid',bytes.fromhex(info['catalog'])),bind(prev.previous,'Reader',bytes.fromhex(roots['root']))]
    hashes=[sha(x).hex() for x in programs]
    orig=json.loads((prev.here/'results/accelerated.json').read_text())['programs']
    assert all(hashes[j]==orig[j] for j in (0,3))
    assert hashes[1]=='56e9949a6fdf2685ac2e12e90451c7f7dcbe62a2a87fd5c0f475474c073a03d4'
    assert hashes[2]=='7f414c62a3b9df792856f49cb2d1c58b3549e7cec8d4731099f90092e447eb08'
    for j,b in enumerate(programs):put(128+j,b)
    return dict(info,root=roots['root'],programs=hashes,checkpoint=prev.control['checkpoint'])
def setup():
    entries=[];keep=[];total=0
    def put(a,b):
        nonlocal total
        if a>=0x1000000:
            assert b[0]==0
            total+=len(b)
            b=b[1:]
        keep.append(b)
        entries.append(provider.Entry(a,ct.cast(b,ct.c_void_p).value,len(b)))
    info=preload(put)
    addr=b''.join(i.to_bytes(20,'big') for i in (128,129,130))
    provider.lib.init.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_size_t]
    assert provider.lib.init(addr,(provider.Entry*len(entries))(*entries),len(entries))
    return dict(info,pages=len(entries)-4,page_bytes=total)
