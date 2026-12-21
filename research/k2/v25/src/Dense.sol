// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {Generator} from "./Generator.sol";

contract Dense is Generator {
    constructor(bytes32 commitment) Generator(commitment) {}
    function evaluate(uint i,uint rows,int[] memory input) private view returns(int[] memory out) {
        require(rows%16==0 && rows>0 && rows<=64256);
        out=new int[](rows);
        for(uint r;r<rows;r+=16) {
            uint mark;
            assembly ("memory-safe") {mark:=mload(64)}
            int[16] memory values=this.dot(i,r/16,input);
            assembly ("memory-safe") {
                mcopy(add(add(out,32),shl(5,r)),values,512)
                mstore(64,mark)
            }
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
