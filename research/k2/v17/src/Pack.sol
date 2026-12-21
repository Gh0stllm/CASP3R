// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Ephemeral test fixture. Addresses hold the unchanged Pages and Nonlinear code.
/// First byte is mode. Each record uses 4 bytes each for input and output sizes.
/// 0 paired projection, 1 single projection, 2 Q64 vector, 3 argmax index.
contract Pack {
    fallback(bytes calldata raw) external returns(bytes memory result) {
        require(raw.length>9 && raw.length<=2000000);
        assembly ("memory-safe") {
            let mode:=byte(0,calldataload(0))
            if gt(mode,3) {revert(0,0)}
            let target:=add(128,gt(mode,1))
            let limit:=calldatasize()
            let n:=0
            let size:=0
            let mx:=0
            for {let p:=1} lt(p,limit) {} {
                let s:=shr(224,calldataload(p))
                let r:=shr(224,calldataload(add(p,4)))
                if or(or(lt(s,4),gt(s,120000)),or(mod(r,32),gt(r,100000))) {revert(0,0)}
                if gt(s,mx) {mx:=s}
                if gt(r,mx) {mx:=r}
                switch mode
                case 0 {if lt(r,128) {revert(0,0)} size:=add(size,r)}
                case 1 {if lt(r,128) {revert(0,0)} size:=add(size,add(96,shr(1,sub(r,96))))}
                case 2 {if lt(r,96) {revert(0,0)} size:=add(size,shr(1,sub(r,64)))}
                case 3 {if iszero(eq(r,32)) {revert(0,0)} size:=add(size,32)}
                p:=add(p,add(8,s))
                if gt(p,limit) {revert(0,0)}
                n:=add(n,1)
            }
            if or(gt(n,64),gt(size,2000000)) {revert(0,0)}
            result:=mload(64)
            mstore(result,size)
            let dst:=add(result,32)
            let tmp:=and(add(add(dst,size),63),not(31))
            mstore(64,and(add(add(tmp,mx),31),not(31)))
            for {let p:=1} lt(p,limit) {} {
                let s:=shr(224,calldataload(p))
                let r:=shr(224,calldataload(add(p,4)))
                p:=add(p,8)
                calldatacopy(tmp,p,s)
                p:=add(p,s)
                if iszero(staticcall(gas(),target,tmp,s,tmp,r)) {revert(0,0)}
                if iszero(eq(returndatasize(),r)) {revert(0,0)}
                switch mode
                case 1 {
                    mcopy(dst,tmp,96)
                    dst:=add(dst,96)
                    for {let z:=96} lt(z,r) {z:=add(z,32)} {
                        let v:=mload(add(tmp,z))
                        if iszero(eq(signextend(15,v),v)) {revert(0,0)}
                        mstore(dst,shl(128,v))
                        dst:=add(dst,16)
                    }
                }
                case 2 {
                    if or(iszero(eq(mload(tmp),32)),iszero(eq(mload(add(tmp,32)),shr(5,sub(r,64))))) {revert(0,0)}
                    for {let z:=64} lt(z,r) {z:=add(z,32)} {
                        let v:=mload(add(tmp,z))
                        if iszero(eq(signextend(15,v),v)) {revert(0,0)}
                        mstore(dst,shl(128,v))
                        dst:=add(dst,16)
                    }
                }
                default {mcopy(dst,tmp,r) dst:=add(dst,r)}
            }
            if iszero(eq(dst,add(add(result,32),size))) {revert(0,0)}
        }
    }
}
