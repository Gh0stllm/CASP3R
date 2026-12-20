// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract UltraSeries {
    address immutable prior;
    uint immutable version;
    address immutable directory;
    constructor(address old, uint release, address catalog){
        require(release>=26&&release<=30);
        prior=old;version=release;directory=catalog;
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
    
    // Fixed-width rows on bytecode pages. The first eight bytes identify the lexical feature.
    function ptr(uint index) private view returns(address p){
        address d=directory;
        assembly ("memory-safe"){extcodecopy(d,0,add(1,mul(index,20)),20) p:=shr(96,mload(0))}
    }
    function embedding(uint offset,bytes memory w) private view returns(uint vec){
        uint k=uint64(bytes8(keccak256(w)));
        address p=ptr(offset+(k>>(offset==0?63:offset==2?64:60)));
        assembly ("memory-safe"){
            let lo:=0 let hi:=div(sub(extcodesize(p),1),40)
            for {} lt(lo,hi) {} {
                let m:=shr(1,add(lo,hi))
                extcodecopy(p,0,add(1,mul(m,40)),8)
                if lt(shr(192,mload(0)),k){lo:=add(m,1) continue}
                hi:=m
            }
            let pos:=add(1,mul(lo,40))
            extcodecopy(p,0,pos,40)
            vec:=0x0101010101010101010101010101010101010101010101010101010101010101
            if eq(shr(192,mload(0)),k){vec:=mload(8)}
        }
    }
    function codeWord(bytes memory w) private pure returns(uint){
        bytes32 h=keccak256(w);
        if(h==keccak256('code')||h==keccak256('python')||h==keccak256('function')||h==keccak256('comprehension'))return 1;
        if(h==keccak256('square')||h==keccak256('squares')||h==keccak256('squared')||h==keccak256('cube')||h==keccak256('cubes')||h==keccak256('cubed'))return 2;
        return 0;
    }
    function encodeFast(Parser memory a,uint off) private view returns(uint h){
        uint x=uint(0x0101010101010101010101010101010101010101010101010101010101010101)*(128-a.used);
        uint seen;
        for(uint i;i<a.used;i++){
            bytes memory w=a.tokens[i];
            if(w.length==1&&w[0]==0x23)seen++;
            else if(off==0&&version>=27&&keccak256(w)!=keccak256('python')&&keccak256(w)!=keccak256('print'))w=bytes.concat(bytes1(uint8(48+seen)),w);
            x+=embedding(off,w);
        }
        assembly ("memory-safe"){
            for {let j:=0} lt(j,32) {j:=add(j,1)}{h:=or(h,shl(j,shr(7,byte(j,x))))}
        }
    }
    function nearest(uint h,address page,uint count,uint first,uint second,uint n) private view returns(uint y,uint best,uint gap){
        uint runner;
        assembly ("memory-safe"){
            function d(x) -> z {
                x:=sub(x,and(shr(1,x),0x55555555))
                x:=add(and(x,0x33333333),and(shr(2,x),0x33333333))
                x:=and(add(x,shr(4,x)),0x0f0f0f0f)
                z:=and(shr(24,mul(x,0x01010101)),255)
            }
            best:=33 let next:=33
            for {let j:=0} lt(j,count) {j:=add(j,1)} {
                let i:=add(first,j)
                if eq(n,8){
                    if gt(j,15){i:=add(second,sub(j,16))}
                    if gt(i,170){continue}
                }
                if lt(n,5){
                    let need:=3
                    if or(or(lt(i,6),and(gt(i,11),lt(i,17))),and(gt(i,27),lt(i,32))){need:=2}
                    if eq(i,23){need:=4}
                    if iszero(eq(need,n)){continue}
                }
                extcodecopy(page,0,add(1,mul(i,4)),4)
                let dist:=d(xor(h,shr(224,mload(0))))
                if or(lt(dist,best),and(eq(dist,best),lt(i,y))){runner:=y next:=best best:=dist y:=i continue}
                if lt(dist,next){next:=dist runner:=i}
            }
            gap:=sub(next,best)
        }
        if(n==9)gap=runner;
    }
    function textAt(address page,uint slot) private view returns(bytes memory ans){
        assembly ("memory-safe"){
            extcodecopy(page,0,add(1,mul(slot,2)),4)
            let a:=shr(240,mload(0)) let b:=and(shr(224,mload(0)),65535)
            ans:=mload(64) mstore(ans,sub(b,a))
            mstore(64,add(ans,and(add(63,sub(b,a)),not(31))))
            extcodecopy(page,add(ans,32),add(a,1),sub(b,a))
        }
    }
    function fast(Parser memory a) private view returns(bytes memory){
        if(a.previous)return bytes("");
        if(a.count>=2&&a.count<=4){
            (uint y,uint d,)=nearest(encodeFast(a,0),ptr(19),33,0,0,version>=28?a.count:5);
            if(d<=14)return calc(y,a);
        }else if(version>=28){
            uint flags;
            for(uint j;j<a.used;j++)flags|=codeWord(a.tokens[j]);
            if(flags==3){
                (uint y,uint d,)=nearest(encodeFast(a,2),ptr(20),11,0,0,5);
                if(y<10&&d<=14)return textAt(ptr(22),y);
            }else if(version>=29&&a.count==0){
                uint h=encodeFast(a,3);
                address p=ptr(21);
                (uint g,,uint g2)=nearest(h,p,11,176,0,9);
                (uint y,uint d,uint gap)=nearest(h,p,version==29?16:32,(g-176)*16,(g2-176)*16,8);
                if(y<160&&d<=(version==29?11:10)&&gap>=1)return textAt(ptr(23+y/40),y%40);
            }
        }
        return bytes("");
    }
    fallback(bytes calldata input) external returns(bytes memory resultData){
        uint n=uint8(input[0]);uint j=1;
        for(uint i;i<n;i++){
            uint start=j;uint end=j+1+uint8(input[j]);bytes memory q=input[j+1:end];j=end;
            uint length=uint8(input[j++])==0?0:740;
            uint old=uint16(bytes2(input[j:j+2]));j+=2+length+old;
            bytes memory s=fast(parse(q));
            if(s.length==0){
                (bool ok,bytes memory b)=prior.call(bytes.concat(hex"01",input[start:j]));
                require(ok&&b.length>=2);resultData=bytes.concat(resultData,b);
            }else{
                require(old+length==0);
                resultData=bytes.concat(resultData,bytes2(uint16(s.length)),s);
            }
        }
        require(j==input.length);
        assembly ("memory-safe"){log0(add(resultData,32),mload(resultData))}
    }
}
