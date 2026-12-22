// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
import {Pages} from "./Pages.sol";

/// Private rehearsal. The only permitted output is inert, STOP-prefixed data.
contract Factory {
    address private immutable owner = msg.sender;

    function locate(uint n) external view returns (address) {
        return Pages.at(address(this),n);
    }

    // Wire data: 2-byte start nonce followed by 1..3 (2-byte length, runtime bytes) pairs.
    fallback() external {
        require(msg.sender==owner && msg.data.length>=6);
        uint nonce = uint16(bytes2(msg.data[:2]));
        uint cursor=2;
        for (uint k;cursor<msg.data.length;k++){
            require(k<3);
            uint len = uint16(bytes2(msg.data[cursor:cursor+2]));
            cursor+=2;
            require(len>=2 && len<=24576 && cursor+len<=msg.data.length && msg.data[cursor]==0);
            address expected=Pages.at(address(this),nonce+k);
            assembly ("memory-safe") {
                let p:=mload(64)
                // PUSH2 len, DUP1 PUSH1 10 PUSH0 CODECOPY PUSH0 RETURN
                mstore(p,shl(176,or(0x61000080600a5f395ff3,shl(56,len))))
                calldatacopy(add(p,10),cursor,len)
                let a:=create(0,p,add(10,len))
                if or(iszero(a),iszero(eq(a,expected))) { revert(0,0) }
                if iszero(eq(extcodehash(a),keccak256(add(p,10),len))) { revert(0,0) }
            }
            cursor+=len;
        }
    }
}
