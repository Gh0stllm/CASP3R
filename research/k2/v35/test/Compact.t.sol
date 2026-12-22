// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
import {Compact} from "../src/Compact.sol";

contract CompactTest {
    function decode(bytes calldata wire, uint layer) external pure returns(bytes memory row) {
        row=new bytes(12288*(wire.length/114688)+32);
        Compact.restore(wire,layer,row);
    }

    function check(bytes calldata wire,bytes32 root) external pure {
        Compact.verify(wire,root);
    }

    function testExactRoundTrip() external view {
        bytes[28] memory rows;
        for(uint i;i<28;i++){
            bytes memory row=new bytes(2*12288+32);
            assembly ("memory-safe") {mstore(row,24576)}
            for(uint j;j<2048;j++){
                uint shift=(j+i)%72;
                uint val=(0x800000+((j*65537+i)%0x800000))<<shift;
                if(j==0) val=0;
                if(j==1) val=1;
                if(j==2) val=0xffffff<<71;
                if(j%2==1) {unchecked {val=0-val;}}
                assembly ("memory-safe") {mstore(add(add(row,32),mul(j,12)),shl(160,val))}
            }
            rows[i]=row;
        }
        bytes memory packed=Compact.encode(rows,0);
        require(packed.length==229376);
        bytes32 before=keccak256(packed);
        bytes32 root=Compact.extend(packed,0);
        require(keccak256(packed)==before);
        this.check(packed,root);
        for(uint i;i<28;i++) require(keccak256(this.decode(packed,i))==keccak256(rows[i]));
        bytes memory suffix=Compact.encode(rows,1);
        bytes32 tail;
        assembly ("memory-safe") {tail:=keccak256(add(packed,114720),114688)}
        require(tail==keccak256(suffix));
        packed[5000]^=0x01;
        (bool ok,)=address(this).staticcall(abi.encodeCall(this.check,(packed,root)));
        require(!ok);
    }

    function testNoncanonical() external view {
        bytes memory b=new bytes(114688);
        for(uint i;i<3;i++){
            // Negative zero, overshift, unnormalized mantissa.
            b[0]=i==0?bytes1(0x80):i==1?bytes1(0x48):bytes1(0x01);
            (bool ok,)=address(this).staticcall(abi.encodeCall(this.decode,(b,0)));
            require(!ok);
        }
    }

    function impossible() external pure returns(bytes memory) {
        bytes[28] memory data;
        bytes memory b=new bytes(12320);
        assembly ("memory-safe") {mstore(b,12288) mstore(add(b,32),shl(160,0x1000001))}
        for(uint i;i<28;i++) data[i]=b;
        return Compact.encode(data,0);
    }

    function testRejectRounding() external view {
        (bool ok,)=address(this).staticcall(abi.encodeCall(this.impossible,()));
        require(!ok);
    }
}
