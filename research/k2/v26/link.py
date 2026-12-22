"""Splice just the dyadic dot product and its stream layout into v23."""
from pathlib import Path
import json,re
root=Path(__file__).resolve().parent
meta=json.loads((root/'results/layout.json').read_text())
s=(root.parent/'v23/src/Dense.sol').read_text()
for tag,key in [('TABLE','table'),('DIRECTORY','directory')]:
    s=re.sub(tag+'=0x[0-9a-f]+;',tag+'=0x'+meta[key]+';',s)
s=s.replace('54264','16896').replace('55328','17952')
s=s[:s.index('    function dot')]+'''    // Each byte contributes one exact signed significand. A prefix chooses
    // the two powers of two for consecutive columns, or explicit scale bytes.
    function dot(bytes memory data,int[] memory input,int[] memory out,uint offset,uint rows) private pure {
        assembly ("memory-safe") {
            function pair(t,at,digits,x) -> sum,next {
                let scales:=shl(at,t)
                let d:=mload(add(1536,shl(2,shr(244,scales))))
                let a:=byte(1,d)
                let b:=byte(2,d)
                next:=add(at,byte(0,d))
                if eq(a,255) {
                    let tail:=shl(next,t)
                    a:=byte(0,tail)
                    b:=byte(1,tail)
                    next:=add(next,16)
                }
                let v:=sar(240,mload(add(1024,shl(1,byte(0,digits)))))
                let w:=sar(240,mload(add(1024,shl(1,byte(1,digits)))))
                sum:=add(mul(mload(x),shl(a,v)),mul(mload(add(x,32)),shl(b,w)))
            }
            let start:=add(add(out,32),shl(5,offset))
            let stopAt:=add(start,shl(5,rows))
            let p:=add(data,36)
            let bits:=shl(3,add(p,mul(rows,mload(input))))
            let end:=add(add(input,32),shl(5,mload(input)))
            for {let x:=add(input,32)} lt(x,end) {x:=add(x,256)} {
                for {let z:=start} lt(z,stopAt) {z:=add(z,32)} {
                    let digits:=mload(p)
                    let t:=mload(shr(3,bits))
                    let skew:=and(bits,7)
                    let a,n:=pair(t,skew,digits,x)
                    let b,m:=pair(t,n,shl(16,digits),add(x,64))
                    let c,q:=pair(t,m,shl(32,digits),add(x,128))
                    let d,r:=pair(t,q,shl(48,digits),add(x,192))
                    mstore(z,add(mload(z),add(add(a,b),add(c,d))))
                    bits:=add(sub(bits,skew),r)
                    p:=add(p,8)
                }
            }
            if iszero(eq(shr(3,add(bits,7)),add(add(data,32),mload(data)))) {revert(0,0)}
        }
    }
'''+s[s.index('    function evaluate'):]
s=s.replace('4+r*width*11/8','4+r*width').replace('extra%4==0 && head+extra<=100000','extra>0 && head+extra<=100000')
(root/'src/Dense.sol').write_text(s)
