// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// @notice Shared layout and rendering for both the deployed and temporary EVM paths.
library DayText {
    error BadBook();
    error InvalidTopics();

    function check(uint16 a,uint16 b) internal pure {
        // Zero is the single-question sentinel in the SECOND position only.
        if (a==0 || a>150 || b>150 || a==b) revert InvalidTopics();
    }

    function u16(bytes memory data,uint256 i) internal pure returns(uint256) {
        return (uint256(uint8(data[2*i]))<<8) | uint256(uint8(data[2*i+1]));
    }

    function validatePage(bytes memory data) internal pure {
        if(data.length<102 || data.length+1>=24576 ||
           u16(data,0)!=102 || u16(data,50)!=data.length) revert BadBook();
        uint256 at=102;
        for(uint256 i=1;i<=50;++i){
            uint256 end=u16(data,i);
            if(end>data.length || end<=at+2) revert BadBook();
            uint256 n=uint8(data[at]);
            uint256 f=uint8(data[at+1]);
            if(n==0 || f==0 || end<=at+2+n+f) revert BadBook();
            at=end;
        }
    }

    function slice(bytes memory src,uint256 start,uint256 len) private pure returns(string memory) {
        if(start+len>src.length) revert BadBook();
        bytes memory out=new bytes(len);
        assembly ("memory-safe") { mcopy(add(out,32), add(add(src,32),start), len) }
        return string(out);
    }

    function decode(bytes memory data,uint256 start,uint256 end)
        internal pure returns(string memory name,string memory body)
    {
        if(end<=start+2 || end>data.length) revert BadBook();
        uint256 n=uint8(data[start]);
        uint256 f=uint8(data[start+1]);
        uint256 next=start+2+n+f;
        if(n==0 || f==0 || next>=end) revert BadBook();
        name=slice(data,start+2,n);
        body=string.concat(slice(data,start+2+n,f)," ",slice(data,next,end-next));
    }

    function compare(string memory a,string memory first,string memory b,string memory second)
        internal pure returns(string memory)
    {
        return string.concat(a,"\n",first,"\n\n",b,"\n",second);
    }
}

/// @notice Runtime code is STOP followed by an immutable 50-topic page.
contract DayPage {
    constructor(bytes memory data) {
        DayText.validatePage(data);
        bytes memory code=bytes.concat(hex"00",data);
        assembly ("memory-safe") { return(add(code,32),mload(code)) }
    }
}
