// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract Lookup {
 address constant list=0x3412B355E0FaFF195C10e456C889a2EB38D52651;
 constructor(bytes memory raw,bytes memory row){
    require(raw.length>0&&raw.length<=250&&(row.length==0||row.length==740));
    bytes memory tail=row.length==0?new bytes(3):bytes.concat(hex"010000",row);
    (bool ok,bytes memory reply)=address(0xD7ff8b8A7049c1aF1943182DCb7b6F400581d4e2).call(bytes.concat(hex"01",bytes1(uint8(raw.length)),raw,tail));
    uint out;
    if(!ok||reply.length<=2){
     if(row.length==0)out=1+choose(encode(parse(raw)));
     else out=type(uint32).max;
    }
    assembly("memory-safe"){mstore(0,out) return(0,32)}
 }
    function read(address ptr) private view returns(bytes memory w){
        require(ptr!=address(0));
        w=new bytes(ptr.code.length-1);
        assembly ("memory-safe"){extcodecopy(ptr,add(w,32),1,mload(w))}
    }

    struct Parser {
        bytes[] tokens;
        uint used;
        uint[4] nums;
        uint count;
        bool previous;
    }
    function parse(bytes memory q) private pure returns(Parser memory a){
        a.tokens=new bytes[](24);
        for(uint i;i<q.length;i++){
            uint c=uint8(q[i]);require(c<128);
            if(c>=65&&c<=90)q[i]=bytes1(uint8(c+32));
            if(c==124||c==126)a.previous=true;
        }
        for(uint i;i<q.length;){
            uint c=uint8(q[i]);
            bytes memory token;
            if(c>=48&&c<=57){
                uint n;
                do{
                    n=10*n+c-48;require(n<=1000000);
                    i++;if(i==q.length)break;
                    c=uint8(q[i]);
                }while(c>=48&&c<=57);
                if(a.count<4)a.nums[a.count]=n;
                a.count++;token=hex"23";
            }else if(c>=97&&c<=122){
                uint j=i;
                do{
                    i++;if(i==q.length)break;
                    c=uint8(q[i]);
                }while(c>=97&&c<=122);
                token=new bytes(i-j);
                assembly ("memory-safe"){mcopy(add(token,32),add(add(q,32),j),mload(token))}
            }else{
                i++;
                if(c!=43&&c!=42&&c!=37&&c!=47&&c!=45)continue;
                token=abi.encodePacked(bytes1(uint8(c)));
            }
            if(a.used<24)a.tokens[a.used++]=token;
        }
    }
    function accumulate(uint[3] memory sums,bytes memory ct,bytes memory f) private view {
        uint key=uint64(bytes8(keccak256(f)));
        assembly ("memory-safe"){
            let n:=div(mload(ct),28)
            let base:=add(ct,32)
            let lo:=0 let hi:=n
            for {} lt(lo,hi) {}{
                let mid:=shr(1,add(lo,hi))
                let minKey:=shr(192,mload(add(base,mul(mid,28))))
                if iszero(gt(minKey,key)){lo:=add(mid,1) continue}
                hi:=mid
            }
            if lo{
                let addr:=shr(96,mload(add(add(base,8),mul(sub(lo,1),28))))
                lo:=0 hi:=div(sub(extcodesize(addr),1),72)
                for {} lt(lo,hi) {}{
                    let mid:=shr(1,add(lo,hi))
                    extcodecopy(addr,0,add(1,mul(mid,72)),8)
                    if lt(shr(192,mload(0)),key){lo:=add(mid,1) continue}
                    hi:=mid
                }
                let ptr:=add(1,mul(lo,72))
                extcodecopy(addr,0,ptr,8)
                if eq(shr(192,mload(0)),key){
                    extcodecopy(addr,0,add(ptr,8),64)
                    mstore(sums,add(mload(sums),mload(0)))
                    mstore(add(sums,32),add(mload(add(sums,32)),mload(32)))
                    mstore(add(sums,64),add(mload(add(sums,64)),1))
                }
            }
        }
    }
    function encode(Parser memory a) private view returns(uint h){
        bytes memory ct=read(list);uint[3] memory sums;
        for(uint j;j<a.used;j++){
            accumulate(sums,ct,a.tokens[j]);
            if(j+1<a.used&&j+a.used<40)accumulate(sums,ct,bytes.concat(a.tokens[j],hex"20",a.tokens[j+1]));
        }
        assembly ("memory-safe"){
            let delta:=mul(sub(128,mul(3,mload(add(sums,64)))),0x0101010101010101010101010101010101010101010101010101010101010101)
            let x:=add(mload(sums),delta)
            let y:=add(mload(add(sums,32)),delta)
            for {let j:=0} lt(j,32) {j:=add(j,1)}{
                h:=or(h,shl(j,shr(7,byte(j,x))))
                h:=or(h,shl(add(32,j),shr(7,byte(j,y))))
            }
        }
    }
    function nearest(uint h,bytes memory weights,bytes memory indices,uint n) private pure returns(uint label,uint best,uint margin){
        assembly ("memory-safe"){
            function ones24(x) -> c {
                x:=sub(x,and(shr(1,x),0x5555555555555555))
                x:=add(and(x,0x3333333333333333),and(shr(2,x),0x3333333333333333))
                x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f)
                c:=and(shr(56,mul(x,0x0101010101010101)),255)
            }
            let next:=65 best:=65
            for {let i:=0} lt(i,n) {i:=add(i,1)}{
                let off:=i
                if eq(n,136){
                    let byteValue:=byte(0,mload(add(add(indices,32),shr(1,i))))
                    let v:=and(shr(mul(iszero(and(i,1)),4),byteValue),15)
                    off:=add(mul(i,16),v)
                }
                let d:=ones24(xor(h,shr(192,mload(add(add(weights,32),mul(off,8))))))
                if lt(d,best){next:=best best:=d label:=i continue}
                if lt(d,next){next:=d}
            }
            margin:=sub(next,best)
        }
    }

 function choose(uint h) private pure returns(uint){
    (uint g,,)=nearest(h,hex"61012c0e8c5565d80db307bb3d2204ce67c0e3b5addcd90ac718c86ab24e90621ec9796966a57de3b0373012dbb06d072ad4ceed03810a395eae0a8140debabb",hex"",8);
        uint code;
        bytes memory addrWeights=hex"49d233381fc7b019b54282d34eafd7d99c34fe9a8b7d3d2fd2d224de4899016307b411845ce39bcf2c5f01ae261cef0d022372678bd6d7a3a5efec255941ade1215936c891ade686547758fda50749d7fbf05887999f3540795937d56a033b05c4c3dde45cae3e2a06d0ffd2f81be6fd897b0b76986dda773abb0d43c5b4d8098b1856a1f6916823ea0361f4b32416cb";
        assembly ("memory-safe"){
            for {let i:=0} lt(i,18) {i:=add(i,1)}{
                let x:=xor(h,shr(192,mload(add(add(addrWeights,32),mul(8,i)))))
                x:=sub(x,and(shr(1,x),0x5555555555555555))
                x:=add(and(x,0x3333333333333333),and(shr(2,x),0x3333333333333333))
                x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f)
                let dist:=and(shr(56,mul(x,0x0101010101010101)),255)
                code:=or(code,shl(i,lt(dist,33)))
            }
        }
        uint j=(code*(g<2?142649:142648))>>18;
        
    return 8*j+g;
 }
}