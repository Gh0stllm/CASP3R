"""Model page preparation for a private Anvil or an optional accelerated replay."""
from pathlib import Path
import os,sys,ctypes as ct,math,json,hashlib
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'v30'))
sys.path.insert(0,str(base.parent/'v35'))
from kernel import assemble
cwd=Path.cwd()
try:
    import replay30 as prev
finally:
    os.chdir(cwd)
import torch
from tokenizers import Tokenizer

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
def compact(row):
    assert row[:384]==row[384:768] and row[768:1152]==row[1152:]
    data=row[:384]+row[768:1152]
    out=bytearray()
    for i in range(0,768,12):
        v=int.from_bytes(data[i:i+12],'big',signed=True)
        m=abs(v)
        shift=max(0,m.bit_length()-24)
        assert (m>>shift)<<shift==m and shift<=71
        out.extend(((int(v<0)<<31)|(shift<<24)|(m>>shift)).to_bytes(4,'big'))
    return bytes(out)
def slabs_for(coeff):
    rows=list(map(compact,coeff))
    slabs=[b''.join(rows[i:i+95]).ljust(24320,bytes(1)) for i in range(0,8192,95)]
    assert len(slabs)==87
    return slabs
def preload(put):
    coeff=positions()
    slabs=slabs_for(coeff)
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
    programs=[assemble()[0],bind(base.parent/'v34','Vector',bytes.fromhex(prev.control['norm'])),
              bind(base,'Hybrid',bytes.fromhex(info['catalog'])),bind(prev.v25,'Reader',bytes.fromhex(roots['root']))]
    hashes=[sha(x).hex() for x in programs]
    orig=json.loads((prev.here/'results/accelerated.json').read_text())['programs']
    assert all(hashes[j]==orig[j] for j in (3,))
    assert hashes[1]=='56e9949a6fdf2685ac2e12e90451c7f7dcbe62a2a87fd5c0f475474c073a03d4'
    assert hashes[0]=='b2c6abbc01194f5818cdfe8a341b9605f368c34c9dde21eacb48b7b703d3619b'
    assert hashes[2]=='63b2073e35bdae6f9dcc02322ba302b9fdbcf2db18d594267b49c4da3e9a1d43'
    for j,b in enumerate(programs):put(128+j,b)
    return dict(info,root=roots['root'],programs=hashes,checkpoint=prev.control['checkpoint'])
