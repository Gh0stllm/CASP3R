// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Exact wire representation for signed Q64 values emitted by Hybrid.pack.
/// A nonzero magnitude is m << e, where m has at most 24 significant bits.
/// Each word is sign:1 | shift:7 | magnitude:24, in big-endian order.
library Compact {
    uint internal constant STRIDE=114688; // 28 layers * 1024 lanes * 4 bytes

    function encode(bytes[28] memory rows,uint skip) internal pure returns(bytes memory out) {
        uint n=rows[0].length/12288-skip;
        out=new bytes(n*STRIDE+32);
        assembly ("memory-safe") {mstore(out,sub(mload(out),32))}
        // Write in wire order. A final 32-byte store can overlap the next word.
        for(uint t;t<n;t++) for(uint i;i<28;i++){
            bytes memory row=rows[i];
            require(row.length==(n+skip)*12288);
            uint offset=(t+skip)*12288;
            uint dest=t*STRIDE+i*4096;
            assembly ("memory-safe") {
                function shift(x) -> s {
                    if shr(64,x) {s:=64 x:=shr(64,x)}
                    if shr(32,x) {s:=add(s,32) x:=shr(32,x)}
                    if shr(16,x) {s:=add(s,16) x:=shr(16,x)}
                    if shr(8,x) {s:=add(s,8) x:=shr(8,x)}
                    if shr(4,x) {s:=add(s,4) x:=shr(4,x)}
                    if shr(2,x) {s:=add(s,2) x:=shr(2,x)}
                    s:=add(s,shr(1,x))
                    s:=mul(gt(s,23),sub(s,23))
                }
                let p:=add(add(row,32),offset)
                let dst:=add(add(out,32),dest)
                for {let end:=add(p,12288)} lt(p,end) {p:=add(p,12)} {
                    let x:=sar(160,mload(p))
                    let neg:=slt(x,0)
                    if neg {x:=sub(0,x)}
                    let e:=shift(x)
                    let m:=shr(e,x)
                    if or(shr(95,x),iszero(eq(shl(e,m),x))) {revert(0,0)}
                    let word:=or(shl(31,neg),or(shl(24,e),m))
                    mstore(dst,shl(224,word))
                    dst:=add(dst,4)
                }
            }
        }
    }

    // Decode one layer of the prefix into a preallocated history. The final
    // overlapping store uses 20 bytes of reserved space before the new rows.
    function restore(bytes calldata data,uint layer,bytes memory h) internal pure {
        uint n=data.length/STRIDE;
        require(data.length%STRIDE==0 && layer<28 && h.length>=n*12288+20);
        assembly ("memory-safe") {
            let dst:=add(h,32)
            let p:=add(data.offset,mul(layer,4096))
            for {let t:=0} lt(t,n) {t:=add(t,1)} {
                let end:=add(p,4096)
                for {} lt(p,end) {p:=add(p,4)} {
                    let word:=shr(224,calldataload(p))
                    let e:=and(shr(24,word),127)
                    let m:=and(word,0xffffff)
                    let neg:=shr(31,word)
                    if or(gt(e,71),or(and(neg,iszero(m)),and(iszero(iszero(e)),lt(m,0x800000)))) {revert(0,0)}
                    let x:=shl(e,m)
                    if neg {x:=sub(0,x)}
                    mstore(dst,shl(160,x))
                    dst:=add(dst,12)
                }
                p:=add(p,110592)
            }
            mstore(h,mul(n,12288))
        }
    }

    // One incremental SHA-256 commitment per position. A client can branch
    // anywhere using only the bytes returned by eth_call.
    function verify(bytes calldata data,bytes32 expected) internal pure {
        bytes32 root;
        require(data.length%STRIDE==0);
        for(uint p;p<data.length;p+=STRIDE){
            uint mark;
            assembly ("memory-safe") {mark:=mload(64)}
            root=sha256(abi.encode(root,sha256(data[p:p+STRIDE])));
            assembly ("memory-safe") {mstore(64,mark)}
        }
        require(root==expected,"prefix");
    }

    function extend(bytes memory data,bytes32 root) internal pure returns(bytes32) {
        require(data.length%STRIDE==0);
        for(uint p;p<data.length;p+=STRIDE){
            // Temporarily use the word immediately before the slice as its length.
            bytes memory part;
            bytes32 saved;
            assembly ("memory-safe") {part:=add(data,p) saved:=mload(part) mstore(part,114688)}
            bytes32 digest=sha256(part);
            assembly ("memory-safe") {mstore(part,saved)}
            root=sha256(abi.encode(root,digest));
        }
        return root;
    }
}
