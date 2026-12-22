// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
import {Pages} from "./Pages.sol";
/// Constructor called with eth_call. Returns SHA-256 of each complete runtime.
contract Audit {
    constructor(address creator, uint first, uint count) {
        require(count>0 && count<=128);
        bytes32[] memory receipts=new bytes32[](count);
        bytes memory scratch=new bytes(24576);
        for(uint j;j<count;j++){
            address child=Pages.at(creator,first+j);
            uint size=child.code.length;
            require(size>=2 && size<=24576);
            assembly ("memory-safe") {
                mstore(scratch,size)
                extcodecopy(child,add(scratch,32),0,size)
            }
            receipts[j]=sha256(scratch);
        }
        // A leading STOP prevents any collision with reserved code prefixes.
        assembly ("memory-safe") {
            mstore(receipts,0)
            return(add(receipts,31),add(1,mul(32,count)))
        }
    }
}
