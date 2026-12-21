"""Expose two private routines only in a temporary build for numeric tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil, subprocess
from fixture import here, artifact, v, Run, control, np, sha, evm, u, slot
from generate import deploy

def call(addr,selector,msg):
    raw=evm.rpc('eth_call',dict(to=addr,gas=hex(49_000_000),data='0x'+selector+msg.hex()),'latest')
    result=bytes.fromhex(raw[2:])
    size=int.from_bytes(result[32:64],'big')
    assert result[:32]==u(32) and len(result)>=64+size
    return result[64:64+size]

def reject(addr,selector,msg):
    try:
        call(addr,selector,msg)
    except RuntimeError as exc:
        assert 'revert' in str(exc).lower()
        return
    raise AssertionError('expected rejection')

def exercise(temp):
    shutil.copy(here/'foundry.toml',temp)
    (temp/'src').mkdir()
    lines=(here/'src/Model.sol').read_text().splitlines()
    for j,line in enumerate(lines):
        if 'function embedding(' in line or 'function pack(' in line:
            lines[j]=line.replace('private','public')
    (temp/'src/Model.sol').write_text('\n'.join(lines)+'\n')
    subprocess.run(['forge','build','--offline','--root',str(temp),'--quiet'],check=True)
    sels=artifact(temp,'Model')['methodIdentifiers']
    vec,_=deploy(v.b.previous,'Vector',control['norm'])
    addr,_=deploy(temp,'Model',u(int(vec,16)).hex()+bytes(32).hex())
    pack=sels['pack(int256[],uint256)']
    n=0
    for scale in [0,45]:
        vals=[0]
        for e in range(24,94):
            # Just below, at, and above half-way between binary32 values.
            for lsb in (0,1):
                for step in (-1,0,1):
                    t=(((1<<23)+lsb)<<(e-23))+(1<<(e-24))+step
                    vals.extend((t<<scale,-(t<<scale)))
        encoded=b''.join(x.to_bytes(32,'big',signed=True) for x in vals)
        answer=call(addr,pack,u(64)+u(scale)+u(len(vals))+encoded)
        expected=b''.join((int(np.float32(float(x)/(1<<scale)))).to_bytes(12,'big',signed=True) for x in vals)
        assert answer==expected
        n+=len(vals)
    reject(addr,pack,u(64)+u(45)+u(1)+u(1))
    reject(addr,pack,u(64)+u(0)+u(1)+u(1<<95))
    print(n,'signed rounding cases and two rejection tests passed')
    a=Run(single=True)
    data=a.arr('model.embed_tokens')
    ids={0,6,7,895,896,64255}
    tiny=rounded=0
    for i in range(0,len(data),512):
        w=data[i:i+512]
        e=(w>>7)&255
        mask=((w&32767)!=0)&(e<70)
        tiny+=int(mask.sum())
        ids.update(i+int(t) for t in np.where(mask)[0])
    assert tiny==29
    emb=sels['embedding(uint256,bytes32)']
    for i in sorted(ids):
        j=i//7
        start=7*j
        page=data[start:start+7].astype('>u2').tobytes().ljust(21504,b'\0')
        bucket=bytearray(4096)
        bucket[32*(j%128):32*(j%128+1)]=sha(page)
        for address,blob in [(0x3000000+j,page),(0x3010000+j//128,bucket)]:
            evm.rpc('anvil_setCode',slot(address),'0x00'+blob.hex())
        msg=u(i)+sha(bucket)
        f=(data[i].astype('<u4')<<16).view('<f4').astype('float64')
        q=np.ldexp(f,64)
        rounded+=int((np.rint(q)!=q).sum())
        expected=b''.join(int(x).to_bytes(12,'big',signed=True) for x in np.rint(q))
        assert call(addr,emb,msg)==expected
        reject(addr,emb,u(i)+bytes(32))
        evm.rpc('anvil_setCode',slot(0x3000000+j),'0x00'+(bytes([page[0]^1])+page[1:]).hex())
        reject(addr,emb,msg)
    print(len(ids),'embedding rows passed,',rounded,'individual rounded values,',2*len(ids),'tamper checks')

if __name__=='__main__':
    with TemporaryDirectory() as tmp, evm.anvil():
        exercise(Path(tmp))
