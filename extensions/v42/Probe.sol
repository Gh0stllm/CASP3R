// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
// Run the actual v39 creation program in ephemeral state. The gateway accepts
// only compiler output from the pinned pipeline, never user-supplied bytecode.
contract Probe {
    function value(address c,bytes4 f) internal view returns(uint) {
        (bool ok,bytes memory r)=c.staticcall(abi.encodeWithSelector(f,address(this)));
        require(ok&&r.length==32);
        return abi.decode(r,(uint));
    }
    function act(address c,bytes4 f) internal returns(bool){
        (bool ok,)=c.call(abi.encodeWithSelector(f));
        return ok;
    }
    constructor(bytes memory init,bytes32 hash,bytes4[5] memory f,uint[4] memory v){
        address c;
        assembly ("memory-safe"){c:=create(0,add(init,32),mload(init))}
        require(c!=address(0)&&c.codehash==hash);
        uint flags;
        if(value(c,f[1])==0&&act(c,f[0])&&value(c,f[1])==v[0])flags|=1;
        if(v[1]>0&&value(c,f[2])==block.timestamp+v[1]&&!act(c,f[0]))flags|=2;
        if(v[2]>0&&value(c,f[4])==0){
            flags|=4;
            if(v[2]<=v[0]){
                if(act(c,f[3])&&value(c,f[1])==v[0]-v[2]&&value(c,f[4])==v[3])flags|=8;
            }
            address empty;
            assembly ("memory-safe"){empty:=create(0,add(init,32),mload(init))}
            if(empty!=address(0)&&empty.codehash==hash&&!act(empty,f[3])&&value(empty,f[4])==0)flags|=16;
        }
        bytes memory r=abi.encode(flags,block.number);
        assembly ("memory-safe"){return(add(r,32),mload(r))}
    }
}
