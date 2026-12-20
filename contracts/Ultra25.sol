// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract Ultra25 {
    address immutable legacy;
    address immutable book;
    address immutable pages;
    address immutable list;
    bytes32 immutable root;
    mapping(uint=>bytes) pinned;
    constructor(address old,address codebook,address sentencePages,address catalog,bytes32 commit) {
        legacy=old;book=codebook;pages=sentencePages;list=catalog;root=commit;
    }
    function read(address ptr) private view returns(bytes memory w){
        require(ptr!=address(0));
        w=new bytes(ptr.code.length-1);
        assembly ("memory-safe"){extcodecopy(ptr,add(w,32),1,mload(w))}
    }
    function verify(uint id,bytes calldata proof) private view returns(bytes memory row){
        require(id<1141186&&proof.length==740);
        row=proof[:68];
        bytes32 z=keccak256(row);
        for(uint i=68;i<740;i+=32){
            bytes32 w=bytes32(proof[i:i+32]);
            z=id&1==0?keccak256(abi.encodePacked(z,w)):keccak256(abi.encodePacked(w,z));
            id>>=1;
        }
        require(z==root);
    }
    function pin(uint[] calldata ids,bytes calldata proofs) external{
        require(ids.length*740==proofs.length);
        for(uint i=0;i<ids.length;i++){
            require(pinned[ids[i]].length==0);
            pinned[ids[i]]=verify(ids[i],proofs[i*740:(i+1)*740]);
        }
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
    function choose(bytes memory q,uint h,bytes calldata proof) private view returns(uint id){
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
        uint pos=8*j+g;
        bytes memory v;
        if(proof.length==0){v=pinned[pos];require(v.length==68);}
        else v=verify(pos,proof);
        uint dist;uint gap;
        (id,dist,gap)=nearest(h,read(book),v,136);
        if((id<96||id>=129)&&(dist>20||gap<2))id=135;
    }
    function result(int a) private pure returns(bytes memory s){
        if(a<0)return bytes.concat(hex"2d",result(-a));
        uint x=uint(a);
        if(x==0)return bytes("0");
        while(x>0){s=bytes.concat(bytes1(uint8(48+x%10)),s);x/=10;}
    }
    function calc(uint k,Parser memory r) private pure returns(bytes memory){
        bool two=k<=5||(k>=12&&k<=16)||k==20||(k>=28&&k<=31);
        if(r.count!=(two?2:k==23?4:3))return bytes("");
        int a=int(r.nums[0]);int b=int(r.nums[1]);int c=int(r.nums[2]);
        if(b==0&&(k==4||k==5||k==15||k==16))return bytes("");
        if(k==0||k==12)return result(a+b);
        if(k==1||k==13)return result(a-b);
        if(k==2)return result(b-a);
        if(k==3||k==14||k==28)return result(a*b);
        if(k==4||k==15)return result(a/b);
        if(k==5||k==16)return result(a%b);
        if(k==6)return result(a*b-c);
        if(k==7)return result(a+b-c);
        if(k==8)return result(a-b+c);
        if(k==9||k==22)return result((a+b)*c);
        if(k==10||k==21)return result(a*b+c);
        if(k==11)return result((a-b)*c);
        if(k==17||k==32)return result(a+b+c);
        int mx=a>b?a:b;if(c>mx)mx=c;
        int mn=a<b?a:b;if(c<mn)mn=c;
        if(k==18||k==24)return result(mx);
        if(k==19||k==25)return result(mn);
        if(k==20)return result(a>b?a-b:b-a);
        if(k==23&&r.nums[3]==1)return result(b);
        if(k==26)return result(a+b+c-mn-mx);
        if(k==27)return result(mx-mn);
        if(k==29)return result(60*a+b);
        if(k==30)return result(1000*a+b);
        if(k==31)return result(2*(a+b));
        return bytes("");
    }
        function paragraph(uint id,uint hcode) private view returns(bytes memory out){
        address ix=pages;address ptr;
        assembly ("memory-safe"){
            extcodecopy(ix,0,add(1,mul(id,20)),20)
            ptr:=shr(96,mload(0))
        }
        bytes memory page=read(ptr);
        bytes memory labels=hex"0ff0f00f3c3cc3c3";
        
        out=new bytes(3200);
        assembly ("memory-safe"){
            function ones23(x) -> c {
                x:=sub(x,and(shr(1,x),0x5555555555555555))
                x:=add(and(x,0x3333333333333333),and(shr(2,x),0x3333333333333333))
                x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f)
                c:=and(shr(56,mul(x,0x0101010101010101)),255)
            }
            function u16(p) -> x {x:=shr(240,mload(p))}
            function u64(p) -> x {x:=shr(192,mload(p))}
            function advance(p,edges,h) -> token{
                let end:=add(edges,u16(add(p,6)))
                let best:=500
                for {let a:=add(edges,u16(p))} lt(a,end) {a:=add(a,26)}{
                    let x:=ones23(xor(h,u64(a)))
                    let y:=ones23(xor(h,u64(add(a,8))))
                    let z:=ones23(xor(h,u64(add(a,16))))
                    let d:=add(x,add(shl(1,y),shl(2,z)))
                    if lt(d,best){best:=d token:=u16(add(a,24))}
                }
            }
            let b:=add(page,32)
            let edges:=add(b,u16(b))
            let text:=add(b,u16(add(b,2)))
            let dest:=add(out,32)
            let len:=0
            for {let role:=0} lt(role,4) {role:=add(role,1)}{
                let context:=xor(xor(and(hcode,0xffffffff0000ffff),shl(16,u16(add(add(labels,32),mul(role,2))))),and(shr(16,hcode),65535))
                let prev:=add(b,4)
                let state:=0
                for {let k:=0} lt(k,26) {k:=add(k,1)}{
                    let word:=advance(prev,edges,xor(shl(32,state),context))
                    if iszero(word){break}
                    state:=or(and(shl(16,state),0xffffffff),u16(add(prev,4)))
                    prev:=add(add(b,4),mul(word,6))
                    let start:=u16(add(prev,2))
                    let n:=sub(u16(add(prev,8)),start)
                    if len {mstore8(add(dest,len),32) len:=add(len,1)}
                    mcopy(add(dest,len),add(text,start),n)
                    len:=add(len,n)
                }
            }
            mstore(out,len)
        }
    }

    function one(bytes memory raw,bytes calldata proof,bytes calldata prior) private returns(bytes memory out){
        bytes memory q=bytes.concat(raw);
        Parser memory a=parse(q);
        uint h=encode(a);
        uint id=choose(q,h,proof);
        if(a.previous)id=135;
        if(id<96)out=paragraph(id,h);
        else if(id<129)out=calc(id-96,a);
                else if(id==129)out=hex"48656c6c6f21205768617420776f756c6420796f75206c696b6520746f2074616c6b2061626f75743f";
        else if(id==130)out=hex"49276d2047483053542c20616e206578706572696d656e74616c206c616e6775616765206d6f64656c2e";
        else if(id==131)out=hex"492063616e206578706c61696e206120746f7069632c2068656c7020776974682061206d657373616765206f7220776f726b207468726f75676820612063616c63756c6174696f6e2e";
        else if(id==132)out=hex"596f752772652077656c636f6d6521";
        else if(id==133)out=hex"476f6f64627965212048617665206120676f6f64206461792e";
        else if(id==134)out=hex"5768617420646f20796f752063616c6c206120736c656570696e672064696e6f736175723f20412064696e6f2d736e6f72652e";
        if(out.length>0){require(prior.length==0);return out;}
        (bool ok,bytes memory y)=legacy.call(abi.encodePacked(hex"0201",uint8(raw.length),raw,uint16(prior.length),prior));
        require(ok&&y.length>=2);
        assembly ("memory-safe"){
            out:=add(y,2)
            mstore(out,sub(mload(y),2))
        }
    }
    fallback(bytes calldata input) external returns(bytes memory resultData){
        uint n=uint8(input[0]);uint j=1;
        for(uint i;i<n;i++){
            uint end=j+1+uint8(input[j]);bytes memory q=input[j+1:end];j=end;
            uint length=uint8(input[j++])==0?0:740;
            uint old=uint16(bytes2(input[j:j+2]));j+=2;
            bytes memory s=one(q,input[j:j+length],input[j+length:j+length+old]);
            j+=length+old;
            resultData=bytes.concat(resultData,uint16(s.length)==s.length?bytes2(uint16(s.length)):bytes2(0),s);
        }
        require(j==input.length);
        assembly ("memory-safe"){log0(add(resultData,32),mload(resultData))}
    }
}
