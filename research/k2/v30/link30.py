"""Generate a v29-compatible projection entry point with exact two-byte adjustments."""
from fit30 import here,read
import re
def generate():
    info=read('layout')
    s=(here.parent/'v29/src/Twin.sol').read_text()
    s=re.sub(r'DIRECTORY=0x[0-9a-f]+','DIRECTORY=0x'+info['directory_sha256'],s)
    s=s.replace('contract Twin {','contract Adjusted {')
    s=s.replace('mstore(64,119840)','mstore(64,135168)')
    s=s.replace('new bytes(4032);','new bytes(5088);').replace('4033','5057')
    s=s.replace('extcodecopy(addr,src,1,4032)','mstore(palette,5056)\n            extcodecopy(addr,src,1,5056)')
    s=s.replace('                src:=add(src,2)\n            }','''                src:=add(src,2)
            }
            // The signed adjustment vector follows the original matrix palette.
            for {let dst:=131072} lt(dst,135168) {dst:=add(dst,32)} {
                mstore(dst,sar(192,mload(src)))
                src:=add(src,8)
            }''')
    a=s.index('            // Each 24-bit record')
    b=s.index('    function seedFor',a)
    lines=['''            let finish:=add(p,shr(240,mload(add(data,32))))
            let pos:=0
            let bound:=mul(rows,w)
            // Four packed corrections per pass. Zero gaps with a zero adjustment pad the tail.
            for {} lt(p,finish) {p:=add(p,8)} {
                let word:=mload(p)''']
    for k in range(4):
        lines.append(f'''                {{
                    pos:=add(pos,and(shr({247-16*k},word),511))
                    if iszero(lt(pos,bound)) {{revert(0,0)}}
                    let z:=add(start,shl(5,div(pos,w)))
                    let a:=mload(add(x0,shl(5,mod(pos,w))))
                    let c:=mload(add(131072,and(shr({235-16*k},word),4064)))
                    mstore(z,add(mload(z),mul(a,c)))
                }}''')
    lines.append('''            }
            // Rare literals have an absolute position and global byte offset.
            for {} lt(p,limit) {p:=add(p,4)} {
                let word:=mload(p)
                let k:=shr(240,word)
                let off:=and(shr(224,word),65535)
                if or(iszero(lt(k,bound)),gt(off,54256)) {revert(0,0)}
                let z:=add(start,shl(5,div(k,w)))
                let a:=mload(add(x0,shl(5,mod(k,w))))
                mstore(z,add(mload(z),mul(a,sar(192,mload(add(65536,off))))))
            }
        }
    }
''')
    s=s[:a]+'\n'.join(lines)+s[b:]
    start=s.index('            uint extra;')
    stop=s.index('            load(first,at+head',start)
    s=s[:start]+'''            uint packedSize;
            uint literalSize;
            assembly ("memory-safe") {
                packedSize:=shr(240,mload(dst))
                literalSize:=and(shr(224,mload(dst)),65535)
            }
            uint extra=packedSize+literalSize;
            require(packedSize%8==0 && literalSize%4==0 && head+extra<=100000 && at+head+extra<=size,"bounds");
'''+s[stop:]
    assert 'for {let dst:=131072}' in s
    return s
if __name__=='__main__':(here/'src/Adjusted.sol').write_text(generate())
