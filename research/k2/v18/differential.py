"""Verify every row on selected full and partial pages with unmodified Anvil."""
import json
import struct
from pathlib import Path
from benchmark import artifact, here, layout, directory, sha, u, slot, evm, np, live
from schedule import scheduled

def install(base,b):
    for j in range(0,len(b),24575):
        evm.rpc('anvil_setCode',slot(base+j//24575),'0x00'+b[j:j+24575].hex())

def call(addr,data):
    return bytes.fromhex(evm.rpc('eth_call',dict(to=slot(addr),data='0x'+data.hex(),
                                                    gas=hex(50_000_000)),'latest')[2:])

def rejects(addr,data):
    try:call(addr,data)
    except RuntimeError as e:
        assert 'revert' in str(e).lower()
        return
    raise AssertionError('invalid input accepted')

def check():
    assert __debug__
    artifact_data=artifact(here,'Stripes')
    selector=bytes.fromhex(next(v for k,v in artifact_data['methodIdentifiers'].items() if k.startswith('project(')))
    raw=bytes.fromhex(artifact_data['deployedBytecode']['object'][2:])
    optimized=scheduled(raw)
    ix=layout.index()
    leaves=(directory/'leaves.bin').read_bytes()
    tree=layout.tree([leaves[i:i+32] for i in range(0,len(leaves),32)])
    table=(directory/'table.bin').read_bytes()
    source=layout.cache/'restored.safetensors'
    seen=set()
    rng=np.random.default_rng(1801)
    offset=0
    rows=[]
    with evm.anvil(),source.open('rb') as original,(directory/'data.bin').open('rb') as striped:
        evm.rpc('anvil_setCode',slot(128),'0x'+raw.hex())
        evm.rpc('anvil_setCode',slot(129),'0x'+optimized.hex())
        install(0x2000000,table)
        for i,(off,c,r,h) in enumerate(ix):
            size=c*r*2
            pos=offset
            offset+=size
            if (c,r) in seen:continue
            seen.add((c,r))
            original.seek(off)
            b=original.read(size)
            assert sha(u(c)+u(r)+sha(b))==h
            w=np.frombuffer(b,dtype='<u2').reshape(r,c)
            scaled=(w.astype('uint32')<<16).view('float32').astype('float64')*(2**45)
            assert np.array_equal(scaled,scaled.astype('int64'))
            striped.seek(pos)
            data=striped.read(size)
            install(0x1000000+16*i,data)
            proof=b''.join(tree[k][(i>>k)^1] for k in range(13))
            header=selector+u(i)+u(c)+u(r)+u(160)+u(608)+live.dyn(proof)
            v=rng.integers(1-2**61,2**61,size=(c,2),dtype='<i8')
            v[:3]=[[1-2**61,2**61-1],[0,0],[2**61-1,1-2**61]]
            msg=header+live.dyn(v.astype('>i8').tobytes())
            # Scalar Python arithmetic on the original checkpoint, independent of
            # the reordered addresses and table used by both EVM kernels.
            lanes=[int(a)+(int(b)<<128) for a,b in v]
            expected=b''.join(u(sum(int(k)*x for k,x in zip(row,lanes))%(2**256)) for row in scaled)
            gas=[]
            for addr in (128,129):
                result=call(addr,msg)
                assert result[:32]==u(64) and result[64:]==u(32*r)+expected
                gas.append(int.from_bytes(result[32:64],'big'))
                bad=bytearray(msg);bad[196]^=1
                rejects(addr,bad)
                rejects(addr,msg[:-16]+struct.pack('>qq',1<<61,0))
                rejects(addr,msg[:-16]+struct.pack('>qq',0,-(1<<61)-1))
            assert gas[1]<gas[0]
            rows.append(dict(index=i,width=c,rows=r,output=sha(expected).hex(),gas=gas))
        install(0x2000000,bytes([table[0]^1])+table[1:])
        for addr in (128,129):rejects(addr,msg)
    assert {c for c,r in seen}=={1536,2048,5120}
    print(len(rows),'page shapes,',sum(x['rows'] for x in rows),'rows,',len(rows)*6+2,'expected reverts')
    path=Path('results/differential.json')
    if path.exists():assert json.loads(path.read_text())==rows
    else:path.write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':check()
