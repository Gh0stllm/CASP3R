// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Lossless projection lookup on a preloaded local EVM.
contract Dense {
    bytes32 constant DIRECTORY=0x0513c7e86c3e15e05849e69a115ae5bb05197be42e461c7a7ed374063b42914e;
    bytes32 constant TABLE=0xaab9a13bc838033f76a53bd4dd08aefc16d14a2dbdc8dd227457c0b661db3aae;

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
            mstore(table,16896)
            mstore(64,17952)
        }
        load(0x2000000,0,1024,16896);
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
    // Each byte contributes one exact signed significand. A prefix chooses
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
    function evaluate(uint i,uint rows,int[] memory input) private view returns(int[] memory out){
        (uint first,uint size,bytes32 root)=describe(i);
        uint width=input.length;
        uint r=width==5120?8:32;
        uint head=4+r*width;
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
            require(extra>0 && head+extra<=100000 && at+head+extra<=size,"bounds");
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
