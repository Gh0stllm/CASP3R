// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

// Data addresses on an ephemeral development chain. Each starts with STOP.
// Only exact hash-bound values are interpreted. No storage or external writes.
contract Stripes {
    bytes32 constant ROOT=0x61eee3374f2ff3c8e551550c13dcf26abf9de3d1cef1458fe46dd245ded8a946;
    bytes32 constant dictionary=0x20c150e3eeb9f94f71b301af86db8df42bb2f8cfc23a877206df28a0a4a08dfd;

    function load(uint a,bytes memory data,uint size) internal view {
        assembly ("memory-safe") {
            mstore(data,size)
            let p:=add(data,32)
            for {} size {} {
                let n:=size
                if gt(n,24575){n:=24575}
                if iszero(eq(extcodesize(a),add(n,1))){revert(0,0)}
                extcodecopy(a,p,1,n)
                p:=add(p,n)
                size:=sub(size,n)
                a:=add(a,1)
            }
        }
    }
    function verify(uint index,uint width,uint rows,bytes memory page,bytes calldata proof) private view {
        load(0x1000000+16*index,page,2*width*rows);
        bytes32 h=sha256(abi.encode(width,rows,sha256(page)));
        for(uint i;i<13;i++){
            bytes32 sibling=bytes32(proof[i*32:i*32+32]);
            h=(index&1)==0?sha256(abi.encode(h,sibling)):sha256(abi.encode(sibling,h));
            index>>=1;
        }
        require(h==ROOT,"proof");
    }

    // Each page consists of eight-column strips. Reuse eight input words
    // across the full row set. Committed 16-bit values are byte offsets
    // into a signed 64-bit dictionary at memory address 1024.
    function dot(bytes memory page, bytes memory input, bytes memory answer,
                 uint offset, uint width, uint rows) private pure {
        assembly ("memory-safe") {
            let p:=add(page,32)
            let start:=add(add(answer,32),shl(5,offset))
            let last:=add(start,shl(5,rows))
            let end:=add(add(input,32),shl(5,width))
            for {let x:=add(input,32)} lt(x,end) {x:=add(x,256)} {
                let a0:=mload(add(x,0))
                let a1:=mload(add(x,32))
                let a2:=mload(add(x,64))
                let a3:=mload(add(x,96))
                let a4:=mload(add(x,128))
                let a5:=mload(add(x,160))
                let a6:=mload(add(x,192))
                let a7:=mload(add(x,224))
                for {let z:=start} lt(z,last) {z:=add(z,32)} {
                    let sum:=mload(z)
                    sum:=add(sum,mul(a0,sar(192,mload(shr(240,mload(add(p,0)))))))
                    sum:=add(sum,mul(a1,sar(192,mload(shr(240,mload(add(p,2)))))))
                    sum:=add(sum,mul(a2,sar(192,mload(shr(240,mload(add(p,4)))))))
                    sum:=add(sum,mul(a3,sar(192,mload(shr(240,mload(add(p,6)))))))
                    sum:=add(sum,mul(a4,sar(192,mload(shr(240,mload(add(p,8)))))))
                    sum:=add(sum,mul(a5,sar(192,mload(shr(240,mload(add(p,10)))))))
                    sum:=add(sum,mul(a6,sar(192,mload(shr(240,mload(add(p,12)))))))
                    sum:=add(sum,mul(a7,sar(192,mload(shr(240,mload(add(p,14)))))))
                    mstore(z,sum)
                    p:=add(p,16)
                }
            }
        }
    }

    function project(uint index,uint width,uint total,bytes calldata proof,bytes calldata pair) external view returns(bytes memory answer,uint used){
        uint start=gasleft();
        require(width==1536 || width==2048 || width==5120);
        uint step=122880/width;
        require(total>0 && total<=step*32 && pair.length==width*16);
        uint count=(total+step-1)/step;
        require(index+count<=8028 && proof.length==416*count);
        bytes memory table;
        assembly ("memory-safe") {
            if gt(mload(64),992) {revert(0,0)}
            table:=992
            mstore(64,55328)
        }
        load(0x2000000,table,54256);
        require(sha256(table)==dictionary,"dictionary");
        bytes memory page=new bytes(245792);
        bytes memory input=new bytes(width*32);
        answer=new bytes(total*32);
        assembly ("memory-safe") {
            for {let i:=0} lt(i,width) {i:=add(i,1)} {
                let a:=calldataload(add(pair.offset,mul(16,i)))
                let v:=sar(192,a)
                let t:=signextend(7,shr(128,a))
                let bound:=shl(61,1)
                if or(iszero(lt(add(v,bound),shl(1,bound))),iszero(lt(add(t,bound),shl(1,bound)))){revert(0,0)}
                mstore(add(add(input,32),shl(5,i)),add(v,shl(128,t)))
            }
        }
        for(uint j;j<count;j++){
            uint rows=total-j*step;
            if(rows>step)rows=step;
            verify(index+j,width,rows,page,proof[j*416:j*416+416]);
            dot(page,input,answer,j*step,width,rows);
        }
        used=start-gasleft();
    }
}
