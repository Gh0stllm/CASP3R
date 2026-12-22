// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
import {Pages} from "./Pages.sol";

/// Lossless projection lookup with nonce-indexed CREATE pages.
contract Lean {
    address private immutable factory;
    constructor(address creator){factory=creator;}

    bytes32 constant DIRECTORY=0x37ec84be684317250ea81e3a90b1709ca75a9ba1e1d53423d12cc0c6206085d4;
    bytes32 constant TABLE=0xd6c3c17de46251de25cbdc3be0ef952954228a9efe85a01a1279e17a1ead857e;

    function load(uint first,uint at,uint dst,uint size) private view {
        uint cursor=first+at/24575;
        uint pos=at%24575;
        while(size!=0){
            address page=Pages.at(factory,cursor++);
            assembly ("memory-safe") {
                let n:=sub(24575,pos)
                if gt(n,size) {n:=size}
                if lt(extcodesize(page),add(add(n,pos),1)) {revert(0,0)}
                extcodecopy(page,dst,add(pos,1),n)
                size:=sub(size,n)
                dst:=add(dst,n)
                pos:=0
            }
        }
    }
    // Reserve a 32-byte signed weight at each of the local 11-bit indices.
    // Entries 0..31 are unused. The global int64 table follows at 65536.
    function dictionary(uint i) private view returns (bytes32 seed) {
        require(i < 197, "matrix id");
        bytes memory table;
        assembly ("memory-safe") {
            if gt(mload(64),992) {revert(0,0)}
            table := 65504
            mstore(table,54264)
            mstore(64,135168)
        }
        load(1,0,65536,54264);
        require(sha256(table)==TABLE,"dictionary");
        address addr=Pages.at(factory,61418+i);
        bytes memory palette = new bytes(5088);
        assembly ("memory-safe") {
            let src := add(palette,32)
            if iszero(eq(extcodesize(addr),5057)) {revert(0,0)}
            mstore(palette,5056)
            extcodecopy(addr,src,1,5056)
            for {let dst:=1024} lt(dst,65536) {dst:=add(dst,32)} {
                let k:=shr(240,mload(src))
                if or(gt(k,54256),and(k,7)) {revert(0,0)}
                mstore(dst,sar(192,mload(add(65536,k))))
                src:=add(src,2)
            }
            // The signed adjustment vector follows the original matrix palette.
            for {let dst:=131072} lt(dst,135168) {dst:=add(dst,32)} {
                mstore(dst,sar(192,mload(src)))
                src:=add(src,8)
            }
        }
        seed=sha256(palette);
    }
    function describe(uint i) private view returns(uint first,uint size,bytes32 root){
        bytes memory dir=new bytes(18912);
        address directory=Pages.at(factory,4);
        assembly ("memory-safe") {extcodecopy(directory,add(dir,32),1,18912)}
        require(i<197 && sha256(dir)==DIRECTORY,"directory");
        assembly ("memory-safe") {
            let p:=add(add(dir,32),mul(i,96))
            first:=mload(p)
            size:=mload(add(p,32))
            root:=mload(add(p,64))
        }
        first=first-0x1000000+5;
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
                let z:=start
                    {
                        let t:=mload(add(p,0))
                        let v0:=mload(add(z,0))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,0),v0)
                        let v1:=mload(add(z,32))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,32),v1)
                    }
                    {
                        let t:=mload(add(p,22))
                        let v0:=mload(add(z,64))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,64),v0)
                        let v1:=mload(add(z,96))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,96),v1)
                    }
                    {
                        let t:=mload(add(p,44))
                        let v0:=mload(add(z,128))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,128),v0)
                        let v1:=mload(add(z,160))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,160),v1)
                    }
                    {
                        let t:=mload(add(p,66))
                        let v0:=mload(add(z,192))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,192),v0)
                        let v1:=mload(add(z,224))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,224),v1)
                    }
                if eq(rows,32) {
                    {
                        let t:=mload(add(p,88))
                        let v0:=mload(add(z,256))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,256),v0)
                        let v1:=mload(add(z,288))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,288),v1)
                    }
                    {
                        let t:=mload(add(p,110))
                        let v0:=mload(add(z,320))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,320),v0)
                        let v1:=mload(add(z,352))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,352),v1)
                    }
                    {
                        let t:=mload(add(p,132))
                        let v0:=mload(add(z,384))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,384),v0)
                        let v1:=mload(add(z,416))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,416),v1)
                    }
                    {
                        let t:=mload(add(p,154))
                        let v0:=mload(add(z,448))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,448),v0)
                        let v1:=mload(add(z,480))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,480),v1)
                    }
                    {
                        let t:=mload(add(p,176))
                        let v0:=mload(add(z,512))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,512),v0)
                        let v1:=mload(add(z,544))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,544),v1)
                    }
                    {
                        let t:=mload(add(p,198))
                        let v0:=mload(add(z,576))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,576),v0)
                        let v1:=mload(add(z,608))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,608),v1)
                    }
                    {
                        let t:=mload(add(p,220))
                        let v0:=mload(add(z,640))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,640),v0)
                        let v1:=mload(add(z,672))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,672),v1)
                    }
                    {
                        let t:=mload(add(p,242))
                        let v0:=mload(add(z,704))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,704),v0)
                        let v1:=mload(add(z,736))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,736),v1)
                    }
                    {
                        let t:=mload(add(p,264))
                        let v0:=mload(add(z,768))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,768),v0)
                        let v1:=mload(add(z,800))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,800),v1)
                    }
                    {
                        let t:=mload(add(p,286))
                        let v0:=mload(add(z,832))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,832),v0)
                        let v1:=mload(add(z,864))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,864),v1)
                    }
                    {
                        let t:=mload(add(p,308))
                        let v0:=mload(add(z,896))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,896),v0)
                        let v1:=mload(add(z,928))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,928),v1)
                    }
                    {
                        let t:=mload(add(p,330))
                        let v0:=mload(add(z,960))
                        v0:=add(v0,mul(a0,mload(and(shr(240,t),65504))))
                        v0:=add(v0,mul(a1,mload(and(shr(229,t),65504))))
                        v0:=add(v0,mul(a2,mload(and(shr(218,t),65504))))
                        v0:=add(v0,mul(a3,mload(and(shr(207,t),65504))))
                        v0:=add(v0,mul(a4,mload(and(shr(196,t),65504))))
                        v0:=add(v0,mul(a5,mload(and(shr(185,t),65504))))
                        v0:=add(v0,mul(a6,mload(and(shr(174,t),65504))))
                        v0:=add(v0,mul(a7,mload(and(shr(163,t),65504))))
                        mstore(add(z,960),v0)
                        let v1:=mload(add(z,992))
                        v1:=add(v1,mul(a0,mload(and(shr(152,t),65504))))
                        v1:=add(v1,mul(a1,mload(and(shr(141,t),65504))))
                        v1:=add(v1,mul(a2,mload(and(shr(130,t),65504))))
                        v1:=add(v1,mul(a3,mload(and(shr(119,t),65504))))
                        v1:=add(v1,mul(a4,mload(and(shr(108,t),65504))))
                        v1:=add(v1,mul(a5,mload(and(shr(97,t),65504))))
                        v1:=add(v1,mul(a6,mload(and(shr(86,t),65504))))
                        v1:=add(v1,mul(a7,mload(and(shr(75,t),65504))))
                        mstore(add(z,992),v1)
                    }
                }
                p:=add(p,mul(rows,11))
            }
            let limit:=add(add(data,32),mload(data))
            let finish:=add(p,shr(240,mload(add(data,32))))
            let pos:=0
            let bound:=mul(rows,w)
            for {} lt(p,finish) {p:=add(p,8)} {
                let word:=mload(p)
                // Gaps are non-negative. Checking their sum bounds every update in the quartet.
                let span:=and(shr(48,mul(and(shr(199,word),0x01ff01ff01ff01ff),0x1000100010001)),2047)
                if iszero(lt(add(pos,span),bound)) {revert(0,0)}
                {
                    pos:=add(pos,and(shr(247,word),511))
                    let z:=add(start,shl(5,div(pos,w)))
                    let a:=mload(add(x0,shl(5,mod(pos,w))))
                    let c:=mload(add(131072,and(shr(235,word),4064)))
                    mstore(z,add(mload(z),mul(a,c)))
                }
                {
                    pos:=add(pos,and(shr(231,word),511))
                    let z:=add(start,shl(5,div(pos,w)))
                    let a:=mload(add(x0,shl(5,mod(pos,w))))
                    let c:=mload(add(131072,and(shr(219,word),4064)))
                    mstore(z,add(mload(z),mul(a,c)))
                }
                {
                    pos:=add(pos,and(shr(215,word),511))
                    let z:=add(start,shl(5,div(pos,w)))
                    let a:=mload(add(x0,shl(5,mod(pos,w))))
                    let c:=mload(add(131072,and(shr(203,word),4064)))
                    mstore(z,add(mload(z),mul(a,c)))
                }
                {
                    pos:=add(pos,and(shr(199,word),511))
                    let z:=add(start,shl(5,div(pos,w)))
                    let a:=mload(add(x0,shl(5,mod(pos,w))))
                    let c:=mload(add(131072,and(shr(187,word),4064)))
                    mstore(z,add(mload(z),mul(a,c)))
                }
            }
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
    function seedFor() private pure returns (bytes32 seed) {
        assembly ("memory-safe") {seed:=mload(960)}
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
        bytes32 acc=seedFor();
        for(uint j;j<rows;j+=r){
            load(first,at,dst,head);
            uint packedSize;
            uint literalSize;
            assembly ("memory-safe") {
                packedSize:=shr(240,mload(dst))
                literalSize:=and(shr(224,mload(dst)),65535)
            }
            uint extra=packedSize+literalSize;
            require(packedSize%8==0 && literalSize%4==0 && head+extra<=100000 && at+head+extra<=size,"bounds");
            load(first,at+head,dst+head,extra);
            assembly ("memory-safe") {mstore(group,add(head,extra))}
            // Only the two digests occupy scratch space, regardless of matrix height.
            assembly ("memory-safe") {
                mstore(0,acc)
                if iszero(staticcall(gas(),2,dst,mload(group),32,32)) {revert(0,0)}
                if iszero(staticcall(gas(),2,0,64,0,32)) {revert(0,0)}
                acc:=mload(0)
            }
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
        bytes32 seed=dictionary(i);
        assembly ("memory-safe") {mstore(960,seed)}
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
