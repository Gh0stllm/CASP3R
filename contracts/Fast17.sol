// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract Page16 {
    constructor(bytes memory body) {
        bytes memory data=bytes.concat(hex"00",body);
        assembly ("memory-safe") {return(add(data,32),mload(data))}
    }
}
contract Fast17 {
    address public immutable head;
    bytes32 public immutable commitment;
    uint public immutable depth;
    uint public immutable mask;
    mapping(uint=>address) public pages;
    bytes32 public immutable expertRoot;
    uint public immutable expertDepth;
    uint public immutable expertCount;
    uint public immutable scale;
    constructor(bytes32 digest,uint levels,bytes memory classifier,bytes32 er,uint ed,uint size,uint den) {
        require(ed<=22 && ed>=10 && size<=uint(1)<<ed && size>(uint(1)<<(ed-1)) && den>0 && den<=256);
        expertRoot=er;expertDepth=ed;expertCount=size;scale=den;
        require(levels>=10 && levels<=22 && classifier.length==2048);
        head=address(new Page16(classifier));
        commitment=digest;
        depth=levels;
        mask=(4<<levels)-1;
    }
    function pin(uint[] calldata ids,bytes calldata proofs) external {
        uint height=depth;uint stride=64+height*32;
        require(ids.length>0 && proofs.length==ids.length*stride);
        for(uint i;i<ids.length;i++){
            uint k=ids[i];uint offset=i*stride;
            require(k<=mask/4 && pages[k]==address(0));
            bytes memory body=proofs[offset:offset+64];
            bytes32 node=keccak256(body);
            for(uint j=0;j<height;j++){
                uint p=offset+64+32*j;
                bytes32 side=bytes32(proofs[p:p+32]);
                node=((k>>j)&1)==0 ? keccak256(abi.encodePacked(node,side)) : keccak256(abi.encodePacked(side,node));
            }
            require(node==commitment);
            pages[k]=address(new Page16(body));
        }
    }
    function pinExpert(uint[] calldata ids,bytes calldata proofs) external {
        uint pos;
        for(uint i=0;i<ids.length;i++) {
            uint k=ids[i];
            require(k<expertCount && pages[k+0x10000000]==address(0));
            uint width=1+17*uint(uint8(proofs[pos]));
            require(width<=2313);
            bytes calldata body=proofs[pos:pos+width];
            pos+=width;
            bytes32 node=keccak256(body);
            for(uint j=0;j<expertDepth;j++) {
                bytes32 sib=bytes32(proofs[pos:pos+32]);pos+=32;
                node=(k>>j)&1==0 ? keccak256(abi.encodePacked(node,sib)) : keccak256(abi.encodePacked(sib,node));
            }
            require(node==expertRoot);
            pages[k+0x10000000]=address(new Page16(body));
        }
        require(pos==proofs.length);
    }
    function predict(uint192 state,uint8 count,bytes calldata proofs) external view returns(bytes memory y) {
        require(count>0);
        y=new bytes(count);
        address outputs=head;
        bytes memory matrix=new bytes(2048);
        uint filter=mask;
        bytes32 root=commitment;
        uint height=depth;
        uint[4] memory cfg=[uint(expertRoot),expertDepth,expertCount,scale];
        assembly ("memory-safe") {
            function ones(x) -> n {
                x:=sub(x,and(shr(1,x),0x55555555555555555555555555555555))
                x:=add(and(x,0x33333333333333333333333333333333),and(shr(2,x),0x33333333333333333333333333333333))
                x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f)
                n:=and(shr(120,mul(x,0x01010101010101010101010101010101)),255)
            }
            // A binary counter per lane. Each row contributes one plus its ternary value.
            function plus(a,b,c,d,e,x) -> aa,bb,cc,dd,ee {
                aa:=xor(a,x) x:=and(a,x)
                bb:=xor(b,x) x:=and(b,x)
                cc:=xor(c,x) x:=and(c,x)
                dd:=xor(d,x) ee:=or(e,and(d,x))
            }
            function witness(k,p,h,anchor) -> data {
                calldatacopy(0,p,64)
                let node:=keccak256(0,64)
                data:=p
                p:=add(p,64)
                for {let j:=0} lt(j,h) {j:=add(j,1)}{
                    let at:=shl(5,and(k,1))
                    mstore(at,node)
                    mstore(xor(at,32),calldataload(p))
                    node:=keccak256(0,64)
                    k:=shr(1,k)
                    p:=add(p,32)
                }
                if iszero(eq(node,anchor)){revert(0,0)}
            }
            function residual(st,ptr,mem,config) -> end {
                let x:=2166136261
                for {let j:=0} lt(j,192) {j:=add(j,32)}{
                    x:=and(mul(xor(x,and(shr(j,st),0xffffffff)),16777619),0xffffffff)
                }
                x:=and(mul(xor(x,shr(16,x)),2246822519),0xffffffff)
                let key:=mod(xor(x,shr(13,x)),mload(add(config,64)))
                mstore(0,add(key,0x10000000)) mstore(32,pages.slot)
                let cached:=sload(keccak256(0,64))
                let data:=add(mem,4352)
                end:=ptr
                switch cached
                case 0 {
                    let len:=add(1,mul(17,byte(0,calldataload(ptr))))
                    if gt(len,2313){revert(0,0)}
                    calldatacopy(data,ptr,len)
                    let node:=keccak256(data,len)
                    end:=add(ptr,len)
                    let dep:=mload(add(config,32))
                    for {let j:=0} lt(j,dep) {j:=add(j,1)}{
                        let at:=shl(5,and(key,1))
                        mstore(at,node) mstore(xor(at,32),calldataload(end))
                        node:=keccak256(0,64)
                        key:=shr(1,key) end:=add(end,32)
                    }
                    if iszero(eq(node,mload(config))){revert(0,0)}
                }
                default {extcodecopy(cached,data,1,sub(extcodesize(cached),1))}
                calldatacopy(mem,calldatasize(),4352)
                let last:=add(add(data,1),mul(17,byte(0,mload(data))))
                for {let p:=add(data,1)} lt(p,last) {p:=add(p,17)}{
                    let r:=mload(p)
                    let id:=byte(0,r)
                    if gt(id,135){revert(0,0)}
                    mstore(add(mem,shl(5,id)),and(shr(120,r),0xffffffffffffffffffffffffffffffff))
                }
            }
            function choose(h,mem,mat,scale_) -> winner {
                let best:=0xffffff
                for {let j:=0} lt(j,128) {j:=add(j,16)} {
                    let group:=ones(xor(h,mload(add(add(mem,4096),shl(5,shr(4,j))))))
                    for {let i:=j} lt(i,add(j,16)) {i:=add(i,4)} {
                        let p:=add(add(mat,32),shl(4,i))
                        let r:=add(mem,shl(5,i))
                        let full:=or(h,shl(128,h))
                        {
                            let x:=xor(full,mload(add(p,0)))
                            x:=sub(x,and(shr(1,x),0x5555555555555555555555555555555555555555555555555555555555555555))
                            x:=add(and(x,0x3333333333333333333333333333333333333333333333333333333333333333),and(shr(2,x),0x3333333333333333333333333333333333333333333333333333333333333333))
                            x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f)
                            x:=mul(x,0x01010101010101010101010101010101)
                            {
                                let delta:=mload(add(r,0))
                                let subscore:=64
                                if delta {subscore:=ones(xor(h,delta))}
                                let score:=add(group,add(shl(2,subscore),mul(scale_,byte(0,x))))
                                if lt(score,best) {best:=score winner:=add(i,0)}
                            }
                            {
                                let delta:=mload(add(r,32))
                                let subscore:=64
                                if delta {subscore:=ones(xor(h,delta))}
                                let score:=add(group,add(shl(2,subscore),mul(scale_,byte(16,x))))
                                if lt(score,best) {best:=score winner:=add(i,1)}
                            }
                        }
                        {
                            let x:=xor(full,mload(add(p,32)))
                            x:=sub(x,and(shr(1,x),0x5555555555555555555555555555555555555555555555555555555555555555))
                            x:=add(and(x,0x3333333333333333333333333333333333333333333333333333333333333333),and(shr(2,x),0x3333333333333333333333333333333333333333333333333333333333333333))
                            x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f)
                            x:=mul(x,0x01010101010101010101010101010101)
                            {
                                let delta:=mload(add(r,64))
                                let subscore:=64
                                if delta {subscore:=ones(xor(h,delta))}
                                let score:=add(group,add(shl(2,subscore),mul(scale_,byte(0,x))))
                                if lt(score,best) {best:=score winner:=add(i,2)}
                            }
                            {
                                let delta:=mload(add(r,96))
                                let subscore:=64
                                if delta {subscore:=ones(xor(h,delta))}
                                let score:=add(group,add(shl(2,subscore),mul(scale_,byte(16,x))))
                                if lt(score,best) {best:=score winner:=add(i,3)}
                            }
                        }
                    }
                }
            }
            let mem:=mload(64)
            mstore(64,add(mem,6752))
            let cursor:=proofs.offset
            let all:=0xffffffffffffffff
            extcodecopy(outputs,add(matrix,32),1,2048)

            for {let j:=0} lt(j,count) {j:=add(j,1)} {
                let a:=0 let b:=0 let c:=0 let d:=0 let e:=0
                for {let i:=1} lt(i,9) {i:=add(i,1)} {
                    let x:=xor(and(state,sub(shl(mul(i,8),1),1)),mul(i,2654435761))
                    x:=and(mul(and(xor(x,shr(32,x)),0xffffffff),2246822519),0xffffffff)
                    let index:=and(xor(x,shr(16,x)),filter)
                    let k:=shr(2,index)
                    mstore(0,k) mstore(32,pages.slot)
                    let ptr:=sload(keccak256(0,64))
                    let offset:=shl(4,and(index,3))
                    let word:=0
                    switch ptr
                    case 0 {
                        let p:=witness(k,cursor,height,root)
                        word:=shr(128,calldataload(add(p,offset)))
                        cursor:=add(cursor,add(64,shl(5,height)))
                    }
                    default {
                        extcodecopy(ptr,0,add(1,offset),16)
                        word:=shr(128,mload(0))
                    }
                    a,b,c,d,e:=plus(a,b,c,d,e,shr(64,word))
                    a,b,c,d,e:=plus(a,b,c,d,e,and(not(word),all))
                }
                let h:=or(d,e)
                h:=or(shl(64,h),xor(h,all))
                cursor:=residual(state,cursor,mem,cfg)
                let index:=choose(h,mem,matrix,mload(add(cfg,96)))
                mstore8(add(add(y,32),j),index)
                if iszero(index){mstore(y,add(j,1)) break}
                state:=and(or(shl(8,state),index),0xffffffffffffffffffffffffffffffffffffffffffffffff)
            }
            if iszero(eq(cursor,add(proofs.offset,proofs.length))){revert(0,0)}
        }
    }
}
