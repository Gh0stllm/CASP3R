"""Decode the saved executable projection bytes independently with NumPy.
The C encoder, its inverse, PyTorch, Foundry and the training code are not used.
"""
from pathlib import Path
from hashlib import sha256
import numpy as np
import os,json
here=Path(__file__).resolve().parent
cache=Path(os.environ['K2CACHE'])
root=cache/'v29'

def audit():
    report=json.loads((here/'results/layout.json').read_text())
    data=(root/'table.bin').read_bytes()
    palettes=(root/'palettes.bin').read_bytes()
    directory=(root/'descriptor.bin').read_bytes()
    for name,b in [('table',data),('palettes',palettes),('directory',directory)]:
        assert sha256(b).hexdigest()==report[name+'_sha256']
    coefficients=np.frombuffer(data,dtype='>i8')
    bits=np.ldexp(coefficients.astype('<f4'),-45).view('<u4')
    assert np.all((bits&65535)==0)
    values=(bits>>16).astype('<u2')
    assert np.array_equal(np.ldexp(bits.view('<f4').astype('float64'),45),coefficients)
    source=cache/'restored.safetensors'
    digest=sha256()
    with source.open('rb') as f:
        for b in iter(lambda:f.read(4<<20),b''):digest.update(b)
        assert digest.hexdigest()==report['checkpoint']
        f.seek(0)
        meta=json.loads(f.read(int.from_bytes(f.read(8),'little')))
        base=f.tell()
    tensors=[v for k,v in sorted(meta.items(),key=lambda kv:kv[1]['data_offsets'][0])
             if len(v['shape'])==2 and 'embed_tokens' not in k]
    assert len(tensors)==197
    groups=verified=exceptions=0
    first=0x1000000
    combined=sha256()
    with source.open('rb') as original,(root/'projection.bin').open('rb') as f:
        for i,t in enumerate(tensors):
            h,w=t['shape']
            assert t['dtype']=='BF16'
            original.seek(base+t['data_offsets'][0])
            palette=palettes[i*4032:i*4032+4032]
            entries=np.frombuffer(palette,dtype='>u2')
            assert np.all(entries%8==0)
            lut=values[entries//8]
            assert lut[0]==0
            acc=sha256(palette).digest()
            rows=8 if w==5120 else 32
            start=f.tell()
            for _ in range(0,h,rows):
                header=f.read(4)
                length=int.from_bytes(header,'big')
                raw=f.read(rows*w*11//8)
                tail=f.read(length)
                assert len(tail)==length and length%3==0
                acc=sha256(acc+sha256(header+raw+tail).digest()).digest()
                # Bit-slice 11-byte blocks by column, then undo the row interleave.
                block=np.frombuffer(raw,dtype=np.uint8).reshape(-1,11).T.astype('uint32')
                index=np.empty((8,len(block[0])),dtype=np.uint16)
                for j in range(8):
                    q,r=divmod(j*11,8)
                    v=(block[q]<<8)|block[q+1]
                    if r<=5:index[j]=(v>>(5-r))&2047
                    else:index[j]=(((v<<8)|block[q+2])>>(13-r))&2047
                assert index.min()>=32
                reconstructed=lut[index.T-32].reshape(-1,rows,8).transpose(1,0,2).reshape(-1)
                gaps=np.frombuffer(tail,dtype=np.uint8).reshape(-1,3).T.astype('uint32')
                rec=(gaps[0]<<16)|(gaps[1]<<8)|gaps[2]
                pos=np.cumsum(rec>>13)
                keys=rec&8191
                valid=keys!=0
                assert (reconstructed[pos[valid]]==0).all()
                reconstructed[pos[valid]]=values[keys[valid]]
                payload=reconstructed.astype('<u2',copy=False).tobytes()
                assert original.read(len(payload))==payload
                combined.update(payload)
                exceptions+=int(valid.sum())
                verified+=len(reconstructed)
                groups+=1
            n=f.tell()-start
            assert directory[i*96:i*96+96]==first.to_bytes(32,'big')+n.to_bytes(32,'big')+acc
            first+=(n+24574)//24575
        assert not f.read(1)
    assert verified==report['verified'] and exceptions==report['exceptions'] and groups==report['groups']
    result=dict(checkpoint=digest.hexdigest(),projection_sha256=combined.hexdigest(),verified=verified,
                exceptions=exceptions,groups=groups,matrices=len(tensors))
    print(result)
    (here/'results/audit.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':audit()
