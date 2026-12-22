// SPDX-License-Identifier: MIT
pragma solidity ^0.8.30;
import {Hybrid} from "../src/Hybrid.sol";

contract Rows is Hybrid {
    constructor() Hybrid(bytes32(0)) {}
    function check(bytes memory slab) external pure returns(bytes32){
        require(slab.length==24320);
        bytes memory data=new bytes(95*1536);
        for(uint i=0;i<95;i++){
            bytes memory row=expand(slab,i);
            assembly ("memory-safe") { mcopy(add(add(data,32),mul(i,1536)),add(row,32),1536) }
        }
        return sha256(data);
    }
}
