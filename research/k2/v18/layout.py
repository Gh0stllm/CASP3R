"""Build and verify the eight-column layout from all 8,028 original K2 pages."""
import hashlib, json, os, struct, sys
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v15'))
from archive import cache, hashfile, digest, sha

BASE=1024
BLOCK=8
directory=cache/'stripe18'
def word(x):return int(x).to_bytes(32,'big')

def index():
    data=(here.parent/'v15/results/index.bin').read_bytes()
    assert sha(data).hex()=='7054175d5c42e65abe8e365e2b9424162d95365e3c3a0a42ad902f5be418debc'
    return list(struct.iter_unpack('>QHH32s',data))

def tree(hashes):
    levels=[hashes+[bytes(32)]*(8192-len(hashes))]
    while len(levels[-1])>1:
        row=levels[-1]
        levels.append([sha(a+b) for a,b in zip(row[::2],row[1::2])])
    return levels

def build():
    assert __debug__
    directory.mkdir(exist_ok=True)
    source=cache/'restored.safetensors'
    assert hashfile(source)==digest
    raw=np.memmap(source,'<u2','r')
    ix=index()
    orig=tree([d for _,_,_,d in ix])[-1][0].hex()
    assert orig=='6c2230f53bb8d389974e6622f6b61531647e17affdb430d51073e2a3ed8e3f34'
    seen=np.zeros(65536,dtype=bool)
    for off,c,r,h in ix:
        w=raw[off//2:off//2+c*r]
        assert sha(word(c)+word(r)+sha(w))==h
        seen[w]=True
    values=np.flatnonzero(seen)
    assert len(values)==6782 and BASE+8*len(values)<65536
    real=(values.astype('uint32')<<16).view('float32').astype('float64')*(2**45)
    assert np.all(np.isfinite(real)) and np.array_equal(real,real.astype('int64'))
    assert abs(real).max()<2**48
    table=real.astype('>i8').tobytes()
    enc=np.zeros(65536,dtype='>u2')
    enc[values]=BASE+8*np.arange(len(values))
    leaves=[]
    total=0
    with (directory/'data.part').open('wb') as f:
        for off,c,r,_ in ix:
            w=raw[off//2:off//2+c*r].reshape(r,c)
            stripe=w.reshape(r,c//BLOCK,BLOCK).transpose(1,0,2)
            code=enc[stripe].copy(order='C')
            decoded=values[(code.astype('int32')-BASE)//8].transpose(1,0,2).reshape(r,c)
            assert np.array_equal(decoded,w) and np.all(enc[values]%8==0)
            data=code.tobytes()
            leaves.append(sha(word(c)+word(r)+sha(data)))
            f.write(data)
            total+=c*r
    assert total==979501056
    root=tree(leaves)[-1][0].hex()
    info=dict(checkpoint=digest,original_root=orig,root=root,table=sha(table).hex(),
              table_bytes=len(table),values=len(values),weights=total,weight_bytes=total*2,
              pages=len(ix),stripe=BLOCK,base=BASE)
    manifest=here/'results/layout.json'
    if manifest.exists():assert json.loads(manifest.read_text())==info
    else:manifest.write_text(json.dumps(info,indent=2)+'\n')
    (directory/'data.part').replace(directory/'data.bin')
    (directory/'table.bin').write_bytes(table)
    (directory/'leaves.bin').write_bytes(b''.join(leaves))
    print(info)
if __name__=='__main__':build()
