// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Same external selectors, Q64 arithmetic and proof formats as v15.
/// Each get() reads one signed 96-bit field. Exact lengths are checked by callers.
contract Vector {
    bytes32 public immutable norms;
    constructor(bytes32 r) { norms = r; }

    function get(bytes calldata x, uint i) private pure returns (int v) {
        assembly ("memory-safe") {v := sar(160,calldataload(add(x.offset,mul(i,12))))}
    }

    function rms(uint i,bytes32[6] calldata proof,bytes calldata w,bytes calldata x)
        external view returns(int[] memory y) {
        require(i<57 && x.length==18432 && w.length==18432);
        bytes32 h=sha256(w);
        for(uint j;j<6;j++){
            h=(i&1)==0?sha256(abi.encodePacked(h,proof[j])):sha256(abi.encodePacked(proof[j],h));
            i>>=1;
        }
        require(h==norms);
        y=new int[](1536);
        // 1536 squares below 2^160. The epsilon term ensures a nonzero divisor.
        assembly ("memory-safe") {
            let sum:=0
            for {let j:=0} lt(j,18432) {j:=add(j,12)} {
                let a:=sar(160,calldataload(add(x.offset,j)))
                if iszero(lt(add(a,shl(80,1)),shl(81,1))) {revert(0,0)}
                if eq(a,sub(0,shl(80,1))) {revert(0,0)}
                sum:=add(sum,mul(a,a))
            }
            let n:=add(div(sum,1536),340282366920938463463374607431768)
            let root:=shl(92,1)
            for {} 1 {} {
                let t:=shr(1,add(root,div(n,root)))
                if iszero(lt(t,root)){break}
                root:=t
            }
            let dst:=add(y,32)
            for {let j:=0} lt(j,18432) {j:=add(j,12)} {
                let a:=sar(160,calldataload(add(x.offset,j)))
                let b:=sar(160,calldataload(add(w.offset,j)))
                mstore(dst,sdiv(mul(a,b),root))
                dst:=add(dst,32)
            }
        }
    }

    function residual(bytes calldata x) external pure returns(int[] memory y) {
        require(x.length==36864);
        y=new int[](1536);
        assembly ("memory-safe") {
            let dst:=add(y,32)
            for {let p:=x.offset} lt(p,add(x.offset,18432)) {p:=add(p,12)} {
                mstore(dst,add(sar(160,calldataload(p)),sar(160,calldataload(add(p,18432)))))
                dst:=add(dst,32)
            }
        }
    }

    function rotate(bytes calldata x) external pure returns(int[] memory y) {
        require(x.length==32256);
        y=new int[](2560);
        assembly ("memory-safe") {
            let dst:=add(y,32)
            for {let i:=0} lt(i,2560) {i:=add(i,1)} {
                let a:=sar(160,calldataload(add(x.offset,mul(i,12))))
                let b:=sar(160,calldataload(add(x.offset,mul(xor(i,32),12))))
                if iszero(and(i,32)) {b:=sub(0,b)}
                let c:=add(add(x.offset,30720),mul(and(i,63),12))
                mstore(dst,sar(64,add(mul(a,sar(160,calldataload(c))),mul(b,sar(160,calldataload(add(c,768)))))))
                dst:=add(dst,32)
            }
        }
    }

    // Same 24-term integer recurrence. r < ln(2)*2^80, so products stay below 2^161.
    function decay(uint d) private pure returns(uint result) {
        assembly ("memory-safe") {
            let k:=div(d,837963523372001241319907)
            if lt(k,81) {
                let r:=mod(d,837963523372001241319907)
                let t:=shl(80,1)
                let acc:=t
                for {let j:=1} lt(j,25) {j:=add(j,1)} {
                    t:=div(mul(t,r),shl(80,j))
                    if iszero(t){break}
                    acc:=add(acc,t)
                }
                result:=shr(k,div(shl(160,1),acc))
            }
        }
    }
    function gate(bytes calldata x) external pure returns(int[] memory y) {
        require(x.length==24576);
        y=new int[](1024);
        for(uint i;i<1024;i++) {
            int g=get(x,i);
            uint e=decay(uint(g<0?-g:g)<<16);
            assembly ("memory-safe") {
                let q:=shl(80,1)
                let num:=q
                if slt(g,0){num:=e}
                let sig:=div(shl(80,num),add(q,e))
                let b:=sar(160,calldataload(add(add(x.offset,12288),mul(i,12))))
                mstore(add(add(y,32),shl(5,i)),sar(64,mul(sar(80,mul(g,sig)),b)))
            }
        }
    }
    function attention(bytes calldata x) external pure returns(int[] memory y) {
        require(x.length%1536==0 && x.length>=4608 && x.length<=1536*8194);
        uint n=x.length/1536-2;
        y=new int[](256);
        int[] memory a=new int[](n);
        for(uint h;h<4;h++) {
            int peak=type(int).min;
            // 64 products of signed 96-bit words fit in 197 signed bits.
            assembly ("memory-safe") {
                let q:=add(x.offset,mul(h,768))
                let key:=add(x.offset,3072)
                for {let j:=0} lt(j,n) {j:=add(j,1)} {
                    let score:=0
                    for {let b:=0} lt(b,768) {b:=add(b,12)} {
                        score:=add(score,mul(sar(160,calldataload(add(q,b))),sar(160,calldataload(add(key,b)))))
                    }
                    key:=add(key,768)
                    score:=sar(51,score)
                    mstore(add(add(a,32),shl(5,j)),score)
                    if sgt(score,peak){peak:=score}
                }
            }
            int total;
            for(uint j;j<n;j++) {
                a[j]=int(decay(uint(peak-a[j])));
                total+=a[j];
            }
            // The maximum contributes decay(0) = 2^80. At most 8192 terms per sum. Weighted values fit in 190 signed bits.
            assembly ("memory-safe") {
                let v:=add(add(x.offset,3072),mul(n,768))
                let dst:=add(add(y,32),shl(11,h))
                for {let d:=0} lt(d,768) {d:=add(d,12)} {
                    let sum:=0
                    let ptr:=add(v,d)
                    for {let j:=0} lt(j,n) {j:=add(j,1)} {
                        sum:=add(sum,mul(mload(add(add(a,32),shl(5,j))),sar(160,calldataload(ptr))))
                        ptr:=add(ptr,768)
                    }
                    mstore(dst,sdiv(sum,total))
                    dst:=add(dst,32)
                }
            }
        }
    }

    function best(bytes calldata x) external pure returns(uint pos){
        require(x.length>0 && x.length<=49152 && x.length%12==0);
        assembly ("memory-safe") {
            let winner:=sar(160,calldataload(x.offset))
            for {let j:=12} lt(j,x.length) {j:=add(j,12)} {
                let s:=sar(160,calldataload(add(x.offset,j)))
                if sgt(s,winner) {winner:=s pos:=div(j,12)}
            }
        }
    }
}
