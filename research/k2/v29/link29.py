"""Adapt v23's projection ABI. Reuse v25's authenticated embedding and model code."""
from pathlib import Path
import re,json
here=Path(__file__).resolve().parent
def kernel():
    meta=json.loads((here/'results/layout.json').read_text())
    s=(here.parent/'v23/src/Dense.sol').read_text()
    s=re.sub('DIRECTORY=0x[0-9a-f]+','DIRECTORY=0x'+meta['directory_sha256'],s)
    s=re.sub('TABLE=0x[0-9a-f]+','TABLE=0x'+meta['table_sha256'],s)
    s=s[:s.index('    function dictionary')] + '''    // Reserve a 32-byte signed weight at each of the local 11-bit indices.
    // Entries 0..31 are unused. The global int64 table follows at 65536.
    function dictionary(uint i) private view returns (bytes32 seed) {
        require(i < 197, "matrix id");
        bytes memory table;
        assembly ("memory-safe") {
            if gt(mload(64),992) {revert(0,0)}
            table := 65504
            mstore(table,54264)
            mstore(64,119840)
        }
        load(0x2000000,0,65536,54264);
        require(sha256(table)==TABLE,"dictionary");
        bytes memory palette = new bytes(4032);
        assembly ("memory-safe") {
            let src := add(palette,32)
            let addr := add(0x2060000,i)
            if iszero(eq(extcodesize(addr),4033)) {revert(0,0)}
            extcodecopy(addr,src,1,4032)
            for {let dst:=1024} lt(dst,65536) {dst:=add(dst,32)} {
                let k:=shr(240,mload(src))
                if or(gt(k,54256),and(k,7)) {revert(0,0)}
                mstore(dst,sar(192,mload(add(65536,k))))
                src:=add(src,2)
            }
        }
        seed=sha256(palette);
    }
''' +s[s.index('    function describe'):]
    for j in range(8):
        src=f'sar(192,mload(and(shr({242-11*j},t),16376)))'
        assert src in s
        s=s.replace(src,f'mload(and(shr({240-11*j},t),65504))')
    s=s[:s.index('            for {} lt(p,limit)')] + '''            // Each 24-bit record holds an 11-bit position gap and 13-bit ID.
            let pos:=0
            for {} lt(p,limit) {p:=add(p,3)} {
                let t:=mload(p)
                pos:=add(pos,shr(245,t))
                let key:=and(shr(229,t),65528)
                if or(iszero(lt(pos,mul(rows,w))),gt(key,54256)) {revert(0,0)}
                let z:=add(start,shl(5,div(pos,w)))
                let a:=mload(add(x0,shl(5,mod(pos,w))))
                mstore(z,add(mload(z),mul(a,sar(192,mload(add(65536,key))))))
            }
        }
    }
''' +s[s.index('    function evaluate'):]
    # Authenticate each palette via the existing per-matrix rolling hash.
    # Install once per projection. Reuse for fallback's two evaluations.
    s=s.replace('    function evaluate(','''    function seedFor(uint i) private view returns (bytes32 seed) {
        assembly ("memory-safe") {seed:=mload(960)}
    }
    function evaluate(''').replace('        bytes32 acc;','        bytes32 acc=seedFor(i);')
    s=s.replace('function seedFor(uint i) private view','function seedFor() private pure').replace('seedFor(i);','seedFor();')
    s=s.replace('extra%4','extra%3').replace('        dictionary();','''        bytes32 seed=dictionary(i);
        assembly ("memory-safe") {mstore(960,seed)}''')
    assert 'extra%3' in s and s.count('65504)')==8
    return s
if __name__=='__main__':(here/'src/Dense.sol').write_text(kernel())

def unroll(n,base=None):
    assert n in (1,2,4,8)
    s=kernel() if base is None else base
    if n==1:return s
    start=s.index('                for {let z:=start}')
    stop=s.index('            let limit:=',start)
    lines=[f'                for {{let z:=start}} lt(z,stopAt) {{z:=add(z,{n*32})}} {{']
    for i in range(n):
        lines+=['                    {',f'                        let t:=mload(add(p,{i*11}))',
                f'                        let v:=mload(add(z,{i*32}))']
        for j in range(8):
            lines.append(f'                        v:=add(v,mul(a{j},mload(and(shr({240-j*11},t),65504))))')
        lines+=[f'                        mstore(add(z,{i*32}),v)','                    }']
    lines+=[f'                    p:=add(p,{n*11})','                }','            }']
    return s[:start]+'\n'.join(lines)+'\n'+s[stop:]

def generate():
    for n in (2,4,8):
        (here/f'src/Wide{n}.sol').write_text(unroll(n).replace('contract Dense {',f'contract Wide{n} {{'))
if __name__=='__main__':generate()

def straight(pair):
    s=kernel()
    start=s.index('                for {let z:=start}')
    stop=s.index('            let limit:=',start)
    lines=['                let z:=start']
    for i in range(32):
        if i==8:lines.append('                if eq(rows,32) {')
        if not pair or i%2==0:
            lines+=['                    {',f'                        let t:=mload(add(p,{i*11}))']
        q=i%2 if pair else 0
        lines+=[f'                        let v{q}:=mload(add(z,{i*32}))']
        for j in range(8):
            lines.append(f'                        v{q}:=add(v{q},mul(a{j},mload(and(shr({240-j*11-88*q},t),65504))))')
        lines+=[f'                        mstore(add(z,{i*32}),v{q})']
        if (not pair) or q: lines.append('                    }')
    lines+=['                }','                p:=add(p,mul(rows,11))','            }']
    return (s[:start]+'\n'.join(lines)+'\n'+s[stop:]).replace('            let stopAt:=add(start,mul(rows,32))\n','')
if __name__=='__main__':
    for pair,name in [(False,'Flat'),(True,'Twin')]:
        (here/f'src/{name}.sol').write_text(straight(pair).replace('contract Dense {',f'contract {name} {{'))
