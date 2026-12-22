"""Decode the saved executable projection bytes independently with NumPy.
The C encoder, its inverse, PyTorch, Foundry and the training code are not used.
"""
from pathlib import Path
from hashlib import sha256
import numpy as np
import os,json
here=Path(__file__).resolve().parent
cache=Path(os.environ['K2CACHE'])
root=cache/'v30'

def audit():
    report=json.loads((here.parent/'v30/results/layout.json').read_text())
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
    groups=verified=adjustments=literals=0
    first=0x1000000
    combined=sha256()
    with source.open('rb') as original,(root/'projection.bin').open('rb') as f:
        for i,t in enumerate(tensors):
            h,w=t['shape']
            assert t['dtype']=='BF16'
            original.seek(base+t['data_offsets'][0])
            palette=palettes[i*5056:i*5056+5056]
            entries=np.frombuffer(palette[:4032],dtype='>u2')
            delta=np.frombuffer(palette[4032:],dtype='>i8')
            assert delta[0]==0
            assert np.all(entries%8==0)
            lut=coefficients[entries//8]
            assert lut[0]==0
            acc=sha256(palette).digest()
            rows=8 if w==5120 else 32
            start=f.tell()
            for _ in range(0,h,rows):
                header=f.read(4)
                short=int.from_bytes(header[:2],'big')
                length=short+int.from_bytes(header[2:],'big')
                raw=f.read(rows*w*11//8)
                tail=f.read(length)
                assert len(tail)==length and length%4==0 and short%8==0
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
                codes=np.frombuffer(tail[:short],dtype='>u2')
                # v37 computes positions in bytes. Reproduce the aligned bit slices
                # directly from four packed big-endian codes, then derive the two
                # byte addresses separately and reconstruct the original element.
                words=np.frombuffer(tail[:short],dtype='>u8').astype('uint64')
                scaled=np.stack([((words << (16*j)) >> 50)&(511<<5) for j in range(4)],axis=1).reshape(-1)
                bytepos=np.cumsum(scaled)
                assert np.all(bytepos < 32*rows*w)
                row_offsets=(bytepos//w)&65504
                column_offsets=bytepos%(w*32)
                pos=(row_offsets//32)*w+(column_offsets//32)
                assert np.array_equal(pos,np.cumsum(codes>>7))
                assert np.all(row_offsets<32*rows)
                keys=np.stack([((words << (16*j)) >> 43)&4064 for j in range(4)],axis=1).reshape(-1)>>5
                assert np.array_equal(keys,codes&127)
                valid=keys!=0
                assert (pos<len(reconstructed)).all()
                loc=pos[valid].astype(np.int64)
                assert np.all(np.diff(loc)>0)
                reconstructed[loc]+=delta[keys[valid]]
                raw=np.frombuffer(tail[short:],dtype='>u2').reshape(-1,2)
                assert np.all(raw[:,1]%8==0) and np.all(reconstructed[raw[:,0]]==0)
                assert np.all(np.diff(raw[:,0].astype(np.int64))>0)
                reconstructed[raw[:,0]]+=coefficients[raw[:,1]//8]
                bits=np.ldexp(reconstructed.astype('<f4'),-45).view('<u4')
                assert np.all((bits&65535)==0)
                assert np.array_equal(np.ldexp(bits.view('<f4').astype('float64'),45),reconstructed)
                payload=(bits>>16).astype('<u2').tobytes()
                assert original.read(len(payload))==payload
                combined.update(payload)
                adjustments+=int(valid.sum())
                literals+=len(raw)
                verified+=len(reconstructed)
                groups+=1
            n=f.tell()-start
            assert directory[i*96:i*96+96]==first.to_bytes(32,'big')+n.to_bytes(32,'big')+acc
            first+=(n+24574)//24575
        assert not f.read(1)
    assert verified==report['verified'] and adjustments==report['adjustments'] and literals==report['literals'] and groups==report['groups']
    result=dict(checkpoint=digest.hexdigest(),projection_sha256=combined.hexdigest(),verified=verified,
                adjustments=adjustments,literals=literals,groups=groups,matrices=len(tensors))
    old=json.loads((here.parent/'v29/results/audit.json').read_text())
    assert combined.hexdigest()==old['projection_sha256'] and adjustments+literals==old['exceptions']
    print(result)
    (here/'results/audit.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':audit()
