// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
/// Bounded batch of equal-size read-only requests, on the local v16 fixture.
contract Bundle {
    fallback(bytes calldata raw) external returns (bytes memory answer) {
        uint size=uint(bytes32(raw[0:32]));
        uint len=uint(bytes32(raw[32:64]));
        require(size>=4 && size<=100000 && len>=32 && len<=100000);
        uint n=(raw.length-64)/size;
        require(n>0 && n<=32 && raw.length==64+n*size);
        answer=new bytes(n*len);
        assembly ("memory-safe") {
            let tmp:=mload(0x40)
            for {let i:=0} lt(i,n) {i:=add(i,1)} {
                calldatacopy(tmp,add(64,mul(size,i)),size)
                if iszero(staticcall(gas(),129,tmp,size,add(add(answer,32),mul(len,i)),len)){revert(0,0)}
                if iszero(eq(returndatasize(),len)){revert(0,0)}
            }
        }
    }
}
