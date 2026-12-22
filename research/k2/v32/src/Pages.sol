// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Child addresses are standard CREATE addresses, indexed by nonce 1..65535.
library Pages {
    function at(address creator, uint nonce) internal pure returns (address page) {
        require(nonce != 0 && nonce <= 65535);
        assembly ("memory-safe") {
            let a := shl(24,and(creator,0xffffffffffffffffffffffffffffffffffffffff))
            switch lt(nonce,128)
            case 1 {
                mstore(0, or(or(shl(184,0xd694),a),shl(16,nonce)))
                page := keccak256(7,23)
            }
            default {
                switch lt(nonce,256)
                case 1 {
                    mstore(0,or(or(shl(184,0xd794),a),or(0x810000,shl(8,nonce))))
                    page := keccak256(7,24)
                }
                default {
                    mstore(0,or(or(shl(184,0xd894),a),or(0x820000,nonce)))
                    page := keccak256(7,25)
                }
            }
            page := and(page,0xffffffffffffffffffffffffffffffffffffffff)
        }
    }
}
