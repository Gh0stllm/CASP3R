// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Lossless projection lookup on a preloaded local EVM.
contract Dense {
    bytes32 constant DIRECTORY=0x15aedc9e138e0d9b6a8765f7674cdbfffa11e4bc3dfcc012b12fdc2a0a82c156;
    bytes32 constant TABLE=0x6081cdfe11f1fc15f1d9154860c1c87ae5a81e8f915467a7749371dee9702063;

    function load(uint first,uint at,uint dst,uint size) private view {
        assembly ("memory-safe") {
            let a:=add(first,div(at,24575))
            let pos:=mod(at,24575)
            for {} size {} {
                let n:=sub(24575,pos)
                if gt(n,size) {n:=size}
                if lt(extcodesize(a),add(add(n,pos),1)) {revert(0,0)}
                extcodecopy(a,dst,add(pos,1),n)
                size:=sub(size,n)
                dst:=add(dst,n)
                pos:=0
                a:=add(a,1)
            }
        }
    }
    function dictionary() private view {
        bytes memory table;
        assembly ("memory-safe") {
            if gt(mload(64),992){revert(0,0)}
            table:=992
            mstore(table,54264)
            mstore(64,55328)
        }
        load(0x2000000,0,1024,54264);
        require(sha256(table)==TABLE,"dictionary");
    }
    function describe(uint i) private view returns(uint first,uint size,bytes32 root){
        bytes memory dir=new bytes(18912);
        assembly ("memory-safe") {extcodecopy(0x2050000,add(dir,32),1,18912)}
        require(i<197 && sha256(dir)==DIRECTORY,"directory");
        assembly ("memory-safe") {
            let p:=add(add(dir,32),mul(i,96))
            first:=mload(p)
            size:=mload(add(p,32))
            root:=mload(add(p,64))
        }
    }
    function shift(bytes calldata x) private pure returns(uint s,bool exact){
        assembly ("memory-safe") {
            let magnitude:=0
            let pattern:=0
            for {let i:=0} lt(i,x.length) {i:=add(i,12)} {
                let a:=sar(160,calldataload(add(x.offset,i)))
                pattern:=or(pattern,a)
                if slt(a,0) {a:=sub(0,a)}
                magnitude:=or(magnitude,a)
            }
            for {} shr(add(64,s),magnitude) {s:=add(s,1)} {}
            exact:=eq(pattern,shl(s,shr(s,pattern)))
        }
    }
    function dot(bytes memory data,int[] memory input,int[] memory out,uint offset,uint rows) private pure {
        assembly ("memory-safe") {
            let w:=mload(input)
            let x0:=add(input,32)
            let end:=add(x0,mul(w,32))
            let start:=add(add(out,32),mul(offset,32))
            let stopAt:=add(start,mul(rows,32))
            let p:=add(data,36)
            for {let x:=x0} lt(x,end) {x:=add(x,256)} {
                let a0:=mload(add(x,0))
                let a1:=mload(add(x,32))
                let a2:=mload(add(x,64))
                let a3:=mload(add(x,96))
                let a4:=mload(add(x,128))
                let a5:=mload(add(x,160))
                let a6:=mload(add(x,192))
                let a7:=mload(add(x,224))
                for {let z:=start} lt(z,stopAt) {z:=add(z,32)} {
                    let t:=mload(p)
                    let v:=mload(z)
                    v:=add(v,mul(a0,sar(192,mload(and(shr(242,t),16376)))))
                    v:=add(v,mul(a1,sar(192,mload(and(shr(231,t),16376)))))
                    v:=add(v,mul(a2,sar(192,mload(and(shr(220,t),16376)))))
                    v:=add(v,mul(a3,sar(192,mload(and(shr(209,t),16376)))))
                    v:=add(v,mul(a4,sar(192,mload(and(shr(198,t),16376)))))
                    v:=add(v,mul(a5,sar(192,mload(and(shr(187,t),16376)))))
                    v:=add(v,mul(a6,sar(192,mload(and(shr(176,t),16376)))))
                    v:=add(v,mul(a7,sar(192,mload(and(shr(165,t),16376)))))
                    mstore(z,v)
                    p:=add(p,11)
                }
            }
            let limit:=add(add(data,32),mload(data))
            for {} lt(p,limit) {p:=add(p,4)} {
                let t:=shr(224,mload(p))
                let pos:=shr(16,t)
                let key:=and(t,65535)
                if or(iszero(lt(pos,mul(rows,w))),gt(key,55280)) {revert(0,0)}
                let z:=add(start,shl(5,div(pos,w)))
                let a:=mload(add(x0,shl(5,mod(pos,w))))
                mstore(z,add(mload(z),mul(a,sar(192,mload(key)))))
            }
        }
    }
    function evaluate(uint i,uint rows,int[] memory input) private view returns(int[] memory out){
        (uint first,uint size,bytes32 root)=describe(i);
        uint width=input.length;
        uint r=width==5120?8:32;
        uint head=4+r*width*11/8;
        require(rows>0 && rows%r==0 && rows<=64256);
        out=new int[](rows);
        bytes memory group=new bytes(100032);
        uint dst;
        assembly ("memory-safe") {dst:=add(group,32)}
        uint at;
        bytes32 acc;
        for(uint j;j<rows;j+=r){
            load(first,at,dst,head);
            uint extra;
            assembly ("memory-safe") {extra:=shr(224,mload(dst))}
            require(extra%4==0 && head+extra<=100000 && at+head+extra<=size,"bounds");
            load(first,at+head,dst+head,extra);
            assembly ("memory-safe") {mstore(group,add(head,extra))}
            acc=sha256(abi.encode(acc,sha256(group)));
            dot(group,input,out,j,r);
            at+=head+extra;
        }
        require(at==size && acc==root,"matrix");
    }
    function single(uint i,uint rows,bytes calldata x) private view returns(int[] memory) {
        int[] memory a=new int[](x.length/12);
        assembly ("memory-safe") {
            let dst:=add(a,32)
            for {let j:=0} lt(j,x.length) {j:=add(j,12)} {
                mstore(dst,sar(160,calldataload(add(x.offset,j))))
                dst:=add(dst,32)
            }
        }
        return evaluate(i,rows,a);
    }
    function project(uint i,uint rows,bytes calldata x,bytes calldata y)
        external view returns(int[] memory lo,int[] memory hi)
    {
        dictionary();
        require(x.length==18432 || x.length==24576 || x.length==61440);
        if(y.length==0) return (single(i,rows,x),new int[](0));
        require(x.length==y.length);
        (uint sx,bool ax)=shift(x);
        (uint sy,bool ay)=shift(y);
        if(!ax || !ay) return (single(i,rows,x),single(i,rows,y));
        // Two signed lanes. 64 input bits + 48 weight bits + 13 accumulation bits < 127.
        int[] memory a=new int[](x.length/12);
        assembly ("memory-safe") {
            let dst:=add(a,32)
            for {let j:=0} lt(j,x.length) {j:=add(j,12)} {
                let l:=sar(add(160,sx),calldataload(add(x.offset,j)))
                let h:=sar(add(160,sy),calldataload(add(y.offset,j)))
                mstore(dst,add(l,shl(128,h)))
                dst:=add(dst,32)
            }
        }
        lo=evaluate(i,rows,a);
        hi=new int[](rows);
        assembly ("memory-safe") {
            for {let j:=32} iszero(gt(j,shl(5,rows))) {j:=add(j,32)} {
                let b:=mload(add(lo,j))
                let l:=signextend(15,b)
                mstore(add(lo,j),shl(sx,l))
                mstore(add(hi,j),shl(sy,add(sar(128,b),slt(l,0))))
            }
        }
    }
}
