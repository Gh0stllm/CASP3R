// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

// Data addresses on an ephemeral development chain. Each starts with STOP.
// Only exact hash-bound values are interpreted. No storage or external writes.
contract Pages {
    bytes32 constant ROOT=0x6c2230f53bb8d389974e6622f6b61531647e17affdb430d51073e2a3ed8e3f34;
    bytes32 public immutable dictionary;
    constructor(bytes32 d){dictionary=d;}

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
    function dot(bytes memory table,bytes memory page,bytes memory input,bytes memory answer,uint offset,uint width,uint rows) private pure {
        assembly ("memory-safe") {
            let p:=add(page,32)
            let tab:=add(table,32)
            let end:=add(add(input,32),mul(width,32))
            let dst:=add(add(answer,32),mul(offset,32))
            for {let i:=0} lt(i,rows) {i:=add(i,1)} {
                let s:=0
                for {let x:=add(input,32)} lt(x,end) {x:=add(x,1024)} {
                    s:=add(s,mul(mload(add(x,0)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,0)))))))))
                    s:=add(s,mul(mload(add(x,32)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,2)))))))))
                    s:=add(s,mul(mload(add(x,64)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,4)))))))))
                    s:=add(s,mul(mload(add(x,96)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,6)))))))))
                    s:=add(s,mul(mload(add(x,128)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,8)))))))))
                    s:=add(s,mul(mload(add(x,160)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,10)))))))))
                    s:=add(s,mul(mload(add(x,192)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,12)))))))))
                    s:=add(s,mul(mload(add(x,224)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,14)))))))))
                    s:=add(s,mul(mload(add(x,256)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,16)))))))))
                    s:=add(s,mul(mload(add(x,288)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,18)))))))))
                    s:=add(s,mul(mload(add(x,320)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,20)))))))))
                    s:=add(s,mul(mload(add(x,352)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,22)))))))))
                    s:=add(s,mul(mload(add(x,384)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,24)))))))))
                    s:=add(s,mul(mload(add(x,416)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,26)))))))))
                    s:=add(s,mul(mload(add(x,448)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,28)))))))))
                    s:=add(s,mul(mload(add(x,480)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,30)))))))))
                    s:=add(s,mul(mload(add(x,512)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,32)))))))))
                    s:=add(s,mul(mload(add(x,544)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,34)))))))))
                    s:=add(s,mul(mload(add(x,576)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,36)))))))))
                    s:=add(s,mul(mload(add(x,608)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,38)))))))))
                    s:=add(s,mul(mload(add(x,640)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,40)))))))))
                    s:=add(s,mul(mload(add(x,672)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,42)))))))))
                    s:=add(s,mul(mload(add(x,704)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,44)))))))))
                    s:=add(s,mul(mload(add(x,736)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,46)))))))))
                    s:=add(s,mul(mload(add(x,768)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,48)))))))))
                    s:=add(s,mul(mload(add(x,800)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,50)))))))))
                    s:=add(s,mul(mload(add(x,832)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,52)))))))))
                    s:=add(s,mul(mload(add(x,864)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,54)))))))))
                    s:=add(s,mul(mload(add(x,896)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,56)))))))))
                    s:=add(s,mul(mload(add(x,928)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,58)))))))))
                    s:=add(s,mul(mload(add(x,960)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,60)))))))))
                    s:=add(s,mul(mload(add(x,992)),sar(192,mload(add(tab,shl(3,shr(240,mload(add(p,62)))))))))
                    p:=add(p,64)
                }
                mstore(dst,s)
                dst:=add(dst,32)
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
        bytes memory table=new bytes(524288);
        load(0x2000000,table,524288);
        require(sha256(table)==dictionary,"dictionary");
        bytes memory page=new bytes(245760);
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
            dot(table,page,input,answer,j*step,width,rows);
        }
        used=start-gasleft();
    }
}
