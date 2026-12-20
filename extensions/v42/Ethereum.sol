// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
import {DayText} from "./DayPage.sol";

/// @notice Read-only creation call. The caller pins init code and all 150 entries.
contract Ethereum {
    constructor(uint16 a,uint16 b,bytes memory table) {
        DayText.check(a,b);
        if(table.length<302 || DayText.u16(table,0)!=302 ||
           DayText.u16(table,150)!=table.length) revert DayText.BadBook();
        (string memory one,string memory result)=lookup(table,a);
        if(b!=0){
            (string memory two,string memory second)=lookup(table,b);
            result=DayText.compare(one,result,two,second);
        }
        bytes memory reply=abi.encode(result,block.number);
        assembly ("memory-safe") { return(add(reply,32),mload(reply)) }
    }

    function lookup(bytes memory table,uint16 id)
        private pure returns(string memory name,string memory body)
    {
        uint256 start=DayText.u16(table,id-1);
        if(start<302) revert DayText.BadBook();
        return DayText.decode(table,start,DayText.u16(table,id));
    }
}
