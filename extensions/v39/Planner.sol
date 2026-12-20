// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
// CASP3R v37. Bounded sparse classifier. Run as an ephemeral creation call only.
contract Planner {
    constructor(string memory request) {
        bytes memory text=bytes(string.concat(request," "));
        require(text.length<=769);
        uint256 start; uint256 scores;
        for(uint256 i=0;i<text.length;i++){
            uint8 c=uint8(text[i]);
            if(c>=65 && c<=90){text[i]=bytes1(c+32);continue;}
            if((c>=97&&c<=122)||(c>=48&&c<=57))continue;
            if(i>start && i-start<=24){
                bytes32 key;
                assembly ("memory-safe"){key:=keccak256(add(add(text,32),start),sub(i,start))}
                scores+=lookup(key);
            }
            start=i+1;
        }
        bytes memory result=abi.encode(scores);
        assembly ("memory-safe"){return(add(result,32),mload(result))}
    }
    function lookup(bytes32 key) private pure returns(uint256) {
        if (key==keccak256("20")) return 0x00000000000000000000001b;
        if (key==keccak256("erc20")) return 0x00000000000000000000001d;
        if (key==keccak256("tokens")) return 0x00000000000000000000001e;
        if (key==keccak256("supply")) return 0x00000000000000000000001d;
        if (key==keccak256("erc")) return 0x00000000000000000000001b;
        if (key==keccak256("token")) return 0x00000000000000000000001f;
        if (key==keccak256("currency")) return 0x00000000000000000000001b;
        if (key==keccak256("burnable")) return 0x00000000000000000000001b;
        if (key==keccak256("coin")) return 0x00000000000000000000001b;
        if (key==keccak256("symbol")) return 0x00000000000000000000001b;
        if (key==keccak256("holders")) return 0x00000000000000000000001b;
        if (key==keccak256("coins")) return 0x00000000000000000000001b;
        if (key==keccak256("fungible")) return 0x00000000000000000000001b;
        if (key==keccak256("ticker")) return 0x00000000000000000000001b;
        if (key==keccak256("pausable")) return 0x00000000000000000000001b;
        if (key==keccak256("cryptocurrency")) return 0x00000000000000000000001b;
        if (key==keccak256("issue")) return 0x00000000000000000000001b;
        if (key==keccak256("vote")) return 0x0000000000000000001b0000;
        if (key==keccak256("election")) return 0x0000000000000000001b0000;
        if (key==keccak256("ballot")) return 0x0000000000000000001d0000;
        if (key==keccak256("choices")) return 0x0000000000000000001d0000;
        if (key==keccak256("voting")) return 0x0000000000000000001e0000;
        if (key==keccak256("options")) return 0x0000000000000000001b0000;
        if (key==keccak256("community")) return 0x0000000000000000001b0000;
        if (key==keccak256("poll")) return 0x0000000000000000001d0000;
        if (key==keccak256("votes")) return 0x0000000000000000001b0000;
        if (key==keccak256("candidates")) return 0x0000000000000000001b0000;
        if (key==keccak256("elections")) return 0x0000000000000000001b0000;
        if (key==keccak256("polls")) return 0x0000000000000000001b0000;
        if (key==keccak256("referendum")) return 0x0000000000000000001b0000;
        if (key==keccak256("register")) return 0x000000000000001d00000000;
        if (key==keccak256("documents")) return 0x000000000000001b00000000;
        if (key==keccak256("records")) return 0x000000000000001e00000000;
        if (key==keccak256("certificates")) return 0x000000000000001b00000000;
        if (key==keccak256("registry")) return 0x000000000000001e00000000;
        if (key==keccak256("store")) return 0x000000000000001d00000000;
        if (key==keccak256("save")) return 0x000000000000001d00000000;
        if (key==keccak256("key")) return 0x000000000000001d00000000;
        if (key==keccak256("value")) return 0x000000000000001b00000000;
        if (key==keccak256("document")) return 0x000000000000001b00000000;
        if (key==keccak256("record")) return 0x000000000000001b00000000;
        if (key==keccak256("certification")) return 0x000000000000001b00000000;
        if (key==keccak256("revoke")) return 0x000000000000001b00000000;
        if (key==keccak256("certificate")) return 0x000000000000001b00000000;
        if (key==keccak256("counter")) return 0x00000000001f000000000000;
        if (key==keccak256("capped")) return 0x00000000001b000000000000;
        if (key==keccak256("tally")) return 0x00000000001b000000000000;
        if (key==keccak256("count")) return 0x00000000001f000000000000;
        if (key==keccak256("increment")) return 0x00000000001b000000000000;
        if (key==keccak256("decrement")) return 0x00000000001b000000000000;
        if (key==keccak256("clicks")) return 0x00000000001b000000000000;
        if (key==keccak256("decrease")) return 0x00000000001b000000000000;
        if (key==keccak256("increase")) return 0x00000000001b000000000000;
        if (key==keccak256("visits")) return 0x00000000001b000000000000;
        if (key==keccak256("guestbook")) return 0x0000001f0000000000000000;
        if (key==keccak256("messages")) return 0x0000001e0000000000000000;
        if (key==keccak256("message")) return 0x0000001d0000000000000000;
        if (key==keccak256("board")) return 0x0000001b0000000000000000;
        if (key==keccak256("guest")) return 0x0000001d0000000000000000;
        if (key==keccak256("post")) return 0x0000001b0000000000000000;
        if (key==keccak256("greetings")) return 0x0000001b0000000000000000;
        if (key==keccak256("friends")) return 0x0000001b0000000000000000;
        if (key==keccak256("wall")) return 0x0000001b0000000000000000;
        if (key==keccak256("leave")) return 0x0000001b0000000000000000;
        if (key==keccak256("allowlist")) return 0x001b00000000000000000000;
        if (key==keccak256("members")) return 0x001d00000000000000000000;
        if (key==keccak256("whitelist")) return 0x001d00000000000000000000;
        if (key==keccak256("membership")) return 0x001b00000000000000000000;
        if (key==keccak256("allow")) return 0x001b00000000000000000000;
        if (key==keccak256("member")) return 0x001b00000000000000000000;
        if (key==keccak256("approved")) return 0x001d00000000000000000000;
        if (key==keccak256("whitelisted")) return 0x001b00000000000000000000;
        if (key==keccak256("accounts")) return 0x001b00000000000000000000;
        return 0;
    }
}