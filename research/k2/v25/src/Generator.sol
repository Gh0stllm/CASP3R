// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Authenticated random access to 16 rows at a time. Addresses belong to
/// the private fixture. The constructor commits to the full page directory.
contract Generator {
    bytes32 public immutable root;
    constructor(bytes32 expected) {root=expected;}

    function data(uint a) private view returns(bytes memory b) {
        uint size=address(uint160(a)).code.length;
        require(size>1 && size<=24576,"missing");
        b=new bytes(size-1);
        assembly ("memory-safe") {extcodecopy(a,add(b,32),1,sub(size,1))}
    }
    function check(bytes memory catalog,uint i,bytes memory b) private pure {
        require((i+1)*32<=catalog.length);
        bytes32 wanted;
        assembly ("memory-safe") {wanted:=mload(add(add(catalog,32),mul(i,32)))}
        require(sha256(b)==wanted,"page");
    }
    function fetch(uint pos,uint len) private view returns(bytes memory dst){
        bytes memory catalog=data(0x3000000-1);
        require(sha256(catalog)==root,"root");
        dst=new bytes(len);
        uint done;
        while(done<len){
            uint idx=pos/24575;
            uint off=pos%24575;
            bytes memory list=data(0x2000000+idx/512);
            check(catalog,idx/512,list);
            bytes memory b=data(0x1000000+idx);
            check(list,idx%512,b);
            uint size=b.length-off;
            if(size>len-done) size=len-done;
            require(size!=0);
            assembly ("memory-safe") {mcopy(add(add(dst,32),done),add(add(b,32),off),size)}
            done+=size;
            pos+=size;
        }
    }
    function word(bytes memory b,uint at) private pure returns(uint z){
        assembly ("memory-safe") {z:=shr(224,mload(add(add(b,32),at)))}
    }
    function restore(uint i,uint g) public view returns(bytes memory raw){
        require(i<198,"matrix");
        bytes memory desc=fetch(i*20,20);
        uint height=word(desc,0);
        uint w=word(desc,4);
        uint pred=word(desc,8);
        require(g<height/16 && (w==1536 || w==2048 || w==5120),"shape");
        bytes memory rows=pred==0?new bytes(32):fetch(pred+32*g,32);
        bytes memory cols=pred==0?new bytes(w*2):fetch(pred+2*height,2*w);
        bytes memory table=fetch(word(desc,16),65536);
        bytes memory offsets=fetch(word(desc,12)+4*g,8);
        uint start=word(offsets,0);
        uint n=word(offsets,4)-start;
        require(n>=4 && n<=16*w*4+32);
        bytes memory src=fetch(start,n);
        raw=new bytes(32*w+32);
        assembly ("memory-safe") {
            function refill(state,ptr,end) -> x,p {
                x:=state
                p:=ptr
                for {} lt(x,8388608) {} {
                    if iszero(lt(p,end)) {revert(0,0)}
                    x:=or(shl(8,x),byte(0,mload(p)))
                    p:=add(p,1)
                }
            }
            mstore(raw,mul(w,32))
            let out:=add(raw,32)
            let x:=shr(224,mload(add(src,32)))
            if or(lt(x,8388608),gt(x,2147483647)){revert(0,0)}
            let p:=add(src,36)
            let end:=add(add(src,32),n)
            let stopCol:=add(add(cols,32),mul(w,2))
            for {let r:=add(rows,32)} lt(r,add(rows,64)) {r:=add(r,2)} {
                let base:=shr(240,mload(r))
                for {let c:=add(cols,32)} lt(c,stopCol) {c:=add(c,2)} {
                    let t:=shr(224,mload(add(add(table,32),shl(2,and(16383,x)))))
                    x:=add(mul(and(2047,shr(10,t)),shr(14,x)),and(t,1023))
                    x,p:=refill(x,p,end)
                    let diff:=or(shl(4,shr(21,t)),and(x,15))
                    let mag:=and(32767,add(add(base,shr(240,mload(c))),diff))
                    mstore(out,shl(240,or(mag,shl(11,and(x,16)))))
                    out:=add(out,2)
                    x,p:=refill(shr(5,x),p,end)
                }
            }
            if or(iszero(eq(p,end)),iszero(eq(x,8388608))) {revert(0,0)}
        }
    }
    function embedding(uint id) external view returns(bytes memory row){
        require(id<64256);
        bytes memory b=restore(1,id/16);
        row=new bytes(3072);
        assembly ("memory-safe") {mcopy(add(row,32),add(add(b,32),mul(mod(id,16),3072)),3072)}
    }
    function dot(uint i,uint g,int[] calldata input) external view returns(int[16] memory sums){
        require(i!=1);
        bytes memory b=restore(i,g);
        require(input.length*32==b.length);
        assembly ("memory-safe") {
            let p:=add(b,32)
            let end:=add(input.offset,shl(5,input.length))
            for {let j:=sums} lt(j,add(sums,512)) {j:=add(j,32)} {
                let total:=0
                for {let q:=input.offset} lt(q,end) {q:=add(q,32)} {
                    let a:=shr(240,mload(p))
                    let weight:=shl(sub(and(shr(7,a),255),89),or(128,and(a,127)))
                    if and(a,32768){weight:=sub(0,weight)}
                    total:=add(total,mul(weight,calldataload(q)))
                    p:=add(p,2)
                }
                mstore(j,total)
            }
        }
    }
}
