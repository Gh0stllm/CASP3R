// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract Store18 {
    constructor(bytes memory w) {
        bytes memory x=bytes.concat(hex"00",w);
        assembly ("memory-safe"){return(add(x,32),mload(x))}
    }
}
interface IExpert {
    function predict(uint192 state,uint8 count,bytes calldata proofs) external view returns(bytes memory);
}
contract Ultra22 {
    IExpert public immutable bank;
    uint public immutable classes;
    uint public immutable size;
    bytes32 public immutable digest;
    address public immutable texts;
    address public cache;
    uint immutable vocab;
    constructor(address model,bytes32 commit,uint v,uint n,bytes memory dictionary,address[4] memory pages,address[8] memory fresh){layer0=fresh[0];layer1=fresh[1];layer2=fresh[2];layer3=fresh[3];layer4=fresh[4];layer5=fresh[5];layer6=fresh[6];layer7=fresh[7];
        lx=pages[0];book=pages[1];primary=pages[2];follow=pages[3];
        require(v>0 && v<=256 && n>0 && n%32==0 && n<=640 && dictionary.length<=24000);
        bank=IExpert(model);vocab=v;classes=n;digest=commit;
        size=16*v+8+1024+1024+8*(n+160)+16*(n+n/32);
        require(size<24576);
        uint prior=2*(n+1);
        for(uint i;i<=n;i++) {
            uint off=256*uint(uint8(dictionary[2*i]))+uint8(dictionary[2*i+1]);
            require(off>=prior && off<=prior+32);
            prior=off;
        }
        require(prior==dictionary.length);
        texts=address(new Store18(dictionary));
    }
    function read(address ptr) private view returns(bytes memory w){
        require(ptr!=address(0));
        w=new bytes(ptr.code.length-1);
        assembly ("memory-safe"){extcodecopy(ptr,add(w,32),1,mload(w))}
    }
    function lookup(bytes memory w,uint v,uint key) internal pure returns(bool,uint) {
        uint total=v;
        assembly ("memory-safe"){
            let lo:=0 let hi:=v
            let base:=add(w,32)
            for {} lt(lo,hi) {}{
                let mid:=shr(1,add(lo,hi))
                let val:=shr(192,mload(add(base,shl(4,mid))))
                if lt(val,key){lo:=add(mid,1) continue}
                hi:=mid
            }
            v:=lo
        }
        if(v>=total)return (false,0);
        uint entry;
        assembly ("memory-safe"){entry:=shr(128,mload(add(add(w,32),shl(4,v))))}
        return (entry>>64==key,uint64(entry));
    }
    function parse(bytes memory q,bytes memory w,uint v) internal pure returns(uint[] memory rows,uint[] memory nums) {
        rows=new uint[](32);nums=new uint[](q.length);
        uint n;uint count;uint i;
        while(i<q.length) {
            uint start=i;uint c=uint8(q[i]);uint key;
            if(c>=48 && c<=57){
                uint a;
                do{
                    a=a*10+c-48;require(a<=1000000);
                    if(++i==q.length)break;
                    c=uint8(q[i]);
                }while(c>=48 && c<=57);
                nums[count++]=a;
                key=uint64(bytes8(keccak256(bytes("#"))));
            }else{
                assembly ("memory-safe"){
                    let at:=add(q,32)
                    let end:=mload(q)
                    for {} lt(i,end) {}{
                        let ch:=byte(0,mload(add(at,i)))
                        if and(gt(ch,64),lt(ch,91)){ch:=add(ch,32) mstore8(add(at,i),ch)}
                        if iszero(and(gt(ch,96),lt(ch,123))){break}
                        i:=add(i,1)
                    }
                }
                if(i==start){
                    require(c<128);i++;
                    if(c!=37&&c!=42&&c!=43&&c!=47&&c!=45)continue;
                }
                assembly ("memory-safe"){key:=shr(192,keccak256(add(add(q,32),start),sub(i,start)))}
            }
            (bool yes,uint mask)=lookup(w,v,key);
            if(yes){require(n<32);rows[n++]=mask;}
        }
        assembly ("memory-safe"){mstore(rows,n) mstore(nums,count)}
    }
    function hidden(uint[] memory words,bytes memory weights,uint v,uint hint) internal pure returns(uint h){
        assembly ("memory-safe"){
            function ones(x) -> n {
                x:=sub(x,and(shr(1,x),0x55555555555555555555555555555555))
                x:=add(and(x,0x33333333333333333333333333333333),and(shr(2,x),0x33333333333333333333333333333333))
                x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f)
                n:=and(shr(120,mul(x,0x01010101010101010101010101010101)),255)
            }
            let all:=0xffffffffffffffff
            let cnt:=mload(words)
            let mid:=shr(1,add(cnt,1))
            let planes:=mload(64)
            mstore(64,add(planes,224))
            calldatacopy(planes,calldatasize(),224)
            let prev:=all
            let total:=0
            let query:=shr(192,mload(add(add(weights,32),shl(4,v))))
            for {let i:=1} iszero(gt(i,cnt)) {i:=add(i,1)}{
                let x:=mload(add(words,shl(5,i)))
                let repeats:=add(1,shl(1,lt(ones(xor(x,query)),33)))
                total:=add(total,repeats)
                for {let j:=0} lt(j,repeats) {j:=add(j,1)}{
                    let a:=x
                    for {let p:=planes} a {p:=add(p,32)}{
                        let y:=mload(p)
                        mstore(p,xor(y,a))
                        a:=and(y,a)
                    }
                }
                if eq(i,mid){
                    let limit:=shr(1,add(total,1))
                    prev:=all
                    for {let p:=planes} lt(p,add(planes,224)) {p:=add(p,32)}{
                        switch and(limit,1)
                        case 1 {prev:=and(prev,mload(p))}
                        default {prev:=or(prev,mload(p))}
                        limit:=shr(1,limit)
                    }
                }
            }
            let encoded:=or(shl(64,prev),xor(prev,all))
            let table:=add(add(weights,40),shl(4,v))
            let signal:=shr(192,mload(add(table,shl(3,hint))))
            let start:=add(table,1024)
            let p0:=mload(add(planes,0))
            let p1:=mload(add(planes,32))
            let p2:=mload(add(planes,64))
            let p3:=mload(add(planes,96))
            let p4:=mload(add(planes,128))
            let p5:=mload(add(planes,160))
            for {let i:=0} lt(i,64) {i:=add(i,1)}{
                let z:=and(1,shr(i,p0))
                z:=or(z,shl(1,and(1,shr(i,p1))))
                z:=or(z,shl(2,and(1,shr(i,p2))))
                z:=or(z,shl(3,and(1,shr(i,p3))))
                z:=or(z,shl(4,and(1,shr(i,p4))))
                z:=or(z,shl(5,and(1,shr(i,p5))))
                z:=or(z,shl(6,and(1,shr(i,mload(add(planes,192))))))
                let delta:=ones(xor(encoded,shr(128,mload(add(start,shl(4,i))))))
                let value:=add(add(mul(4,sub(mul(2,z),total)),sub(62,delta)),shl(2,and(1,shr(i,signal))))
                h:=or(h,shl(i,iszero(slt(value,0))))
            }
            h:=or(shl(64,h),xor(h,all))
        }
    }
    function head(bytes memory w,uint off,uint len,uint h) private pure returns(uint winner){
        assembly ("memory-safe"){
            function ones(x) -> n {
                x:=sub(x,and(shr(1,x),0x55555555555555555555555555555555))
                x:=add(and(x,0x33333333333333333333333333333333),and(shr(2,x),0x33333333333333333333333333333333))
                x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f0f)
                n:=and(shr(120,mul(x,0x01010101010101010101010101010101)),255)
            }
            let p:=add(add(w,32),off)
            let best:=129
            for {let i:=0} lt(i,len) {i:=add(i,1)}{
                let d:=ones(xor(h,shr(128,mload(add(p,shl(4,i))))))
                if lt(d,best){winner:=i best:=d}
            }
        }
    }
    function answer(uint id) internal view returns(bytes memory out) {
        address lib=texts;
        assembly ("memory-safe"){
            extcodecopy(lib,0,add(1,mul(2,id)),4)
            let i:=shr(240,mload(0))
            let n:=sub(and(shr(224,mload(0)),65535),i)
            out:=mload(64)
            mstore(out,n)
            mstore(64,add(add(out,32),and(add(n,31),not(31))))
            extcodecopy(lib,add(out,32),add(i,1),n)
        }
    }
    function decimal(int x) internal pure returns(bytes memory out){
        uint a=uint(x<0?-x:x);uint n=x<0?2:1;
        for(uint z=a;z>=10;z/=10)n++;
        out=new bytes(n);
        if(x<0)out[0]='-';
        do{out[--n]=bytes1(uint8(48+a%10));a/=10;}while(a>0);
    }
    function calc(uint r,uint j,uint[] memory nums) internal pure returns(bytes memory){
        bool m=r==1;
        bool three=m?((j>=6 && j<=9)||j==11):(j>=5&&j<=7);
        if(nums.length!=(three?3:2))return bytes("DEFER");
        int a=int(nums[0]);int b=int(nums[1]);int c=three?int(nums[2]):int(0);
        if(j==0)return decimal(a+b);
        if(j==1)return decimal(a-b);
        if(m){
            if(j==2)return decimal(b-a);
            if(j==3)return decimal(a*b);
            if(j<=5){if(b==0)return bytes("DEFER");return decimal(j==4?a/b:a%b);}
            if(j==6)return decimal((a+b)*c);
            if(j==7)return decimal(a*b+c);
            if(j==8)return decimal(a+b-c);
            if(j==9)return decimal(a-b+c);
            if(j==10)return decimal(a>b?a-b:b-a);
            if(c!=2*b-a)return bytes("DEFER");
            return decimal(2*c-b);
        }
        if(j==2)return decimal(a*b);
        if(j<=4){if(b==0)return bytes("DEFER");return decimal(j==3?a/b:a%b);}
        if(j==5)return decimal(a+b+c);
        if(j==6){int z=a>b?a:b;return decimal(z>c?z:c);}
        if(j==7){int z=a<b?a:b;return decimal(z<c?z:c);}
        if(j==8){if(b!=2)return bytes("DEFER");return decimal(a*a);}
        return decimal(a>b?a-b:b-a);
    }

    function decode(bytes memory w,uint ctx,uint[] memory nums) private view returns(bytes memory out) {
        uint n=classes;uint G=n/32;
        uint p=16*vocab+2056;
        uint m=p+8*n;uint scores=m+1280;
        uint token;uint used;
        out=new bytes(5120);
        for(uint j;j<160;j++){
            uint v;
            assembly ("memory-safe"){
                let data:=add(w,32)
                let a:=shr(192,mload(add(add(data,p),shl(3,token))))
                let b:=shr(192,mload(add(add(data,m),shl(3,j))))
                let z:=or(and(a,b),and(or(a,b),shr(64,ctx)))
                v:=or(shl(64,z),xor(z,0xffffffffffffffff))
            }
            uint hi=head(w,scores,G,v);
            token=hi*32+head(w,scores+16*(G+hi*32),32,v);
            if(token==0)break;
            if(j==0&&token<=22)return calc(token<=12?1:2,token<=12?token-1:token-13,nums);
            if(j==0&&token==23)return bytes("DEFER");
            bytes memory literal=answer(token);
            assembly ("memory-safe"){
                mstore(add(add(out,32),used),mload(add(literal,32)))
                used:=add(used,mload(literal))
            }
        }
        assembly ("memory-safe"){mstore(out,used)}
    }
    address immutable lx;
    address immutable book;
    address immutable primary;
    address immutable follow;
    function chatInput(bytes memory q,uint first,uint end,bytes memory keys) private pure returns(uint ctx){
        assembly ("memory-safe"){
            let ptr:=add(q,32)
            let keybase:=add(keys,32)
            let planes:=mload(64)
            mstore(64,add(planes,256))
            calldatacopy(planes,calldatasize(),256)
            let count:=0 let total:=0
            for {let i:=first} and(lt(i,end),lt(count,32)) {} {
                let from:=i
                for {} lt(i,end) {}{
                    let c:=byte(0,mload(add(ptr,i)))
                    if and(gt(c,64),lt(c,91)){c:=add(c,32) mstore8(add(ptr,i),c)}
                    if iszero(and(gt(c,96),lt(c,123))){break}
                    i:=add(i,1)
                }
                if eq(from,i){i:=add(i,1) continue}
                let key:=shr(192,keccak256(add(ptr,from),sub(i,from)))
                let lo:=0 let hi:=1357
                for {} lt(lo,hi) {}{
                    let mid:=shr(1,add(lo,hi))
                    let val:=shr(192,mload(add(keybase,mul(17,mid))))
                    if lt(val,key){lo:=add(mid,1) continue}
                    hi:=mid
                }
                if eq(lo,1357){continue}
                let value:=mload(add(keybase,mul(17,lo)))
                if iszero(eq(key,shr(192,value))){continue}
                count:=add(count,1)
                let v:=and(shr(128,value),0xffffffffffffffff)
                let g:=byte(16,value)
                total:=add(total,g)
                for {let j:=0} lt(j,g) {j:=add(j,1)}{
                    let a:=v
                    for {let p:=planes} a {p:=add(p,32)}{
                        let y:=mload(p)
                        mstore(p,xor(y,a))
                        a:=and(y,a)
                    }
                }
            }
            let limit:=shr(1,add(total,1))
            ctx:=0xffffffffffffffff
            for {let p:=planes} lt(p,add(planes,256)) {p:=add(p,32)}{
                switch and(limit,1)
                case 1 {ctx:=and(ctx,mload(p))}
                default {ctx:=or(ctx,mload(p))}
                limit:=shr(1,limit)
            }
        }
    }
    function nearest(bytes memory blockData,uint off,uint count,uint stride,uint h) private pure returns(uint id,uint best,uint gap){
        assembly ("memory-safe"){
            function bitcount(x) -> c {
                x:=sub(x,and(shr(1,x),0x5555555555555555))
                x:=add(and(x,0x3333333333333333),and(shr(2,x),0x3333333333333333))
                x:=and(add(x,shr(4,x)),0x0f0f0f0f0f0f0f0f)
                c:=and(shr(56,mul(x,0x0101010101010101)),255)
            }
            let p:=add(add(blockData,32),off)
            best:=65
            let runner:=65
            for {let i:=0} lt(i,count) {i:=add(i,1)}{
                let bits:=shr(192,mload(add(p,mul(stride,i))))
                let d:=bitcount(xor(h,bits))
                if lt(d,best){runner:=best best:=d id:=i continue}
                if lt(d,runner){runner:=d}
            }
            gap:=sub(runner,best)
        }
    }
    function speak(bytes memory dict,uint topic,bool next) private view returns(bytes memory out) {
        bytes memory mem=read(next?follow:primary);
        uint base=next?2256:880;uint n=next?215:108;
        uint index=next?13605:4488;uint payload=next?17061:8288;
        uint prev;uint used;
        out=new bytes(2048);
        for(uint j;j<64;j++){
            uint start;uint edgeEnd;uint h;
            assembly ("memory-safe"){
                let d:=add(dict,32)
                let b:=add(d,base)
                let vec:=xor(mload(add(b,mul(8,topic))),mload(add(b,mul(8,add(n,j)))))
                h:=xor(shr(192,vec),0xffffffffffffffff)
                let slot:=mload(add(add(d,index),mul(4,prev)))
                start:=shr(240,slot)
                edgeEnd:=and(shr(208,slot),65535)
            }
            (uint id,,)=nearest(mem,start*10,edgeEnd-start,10,h);
            assembly ("memory-safe"){prev:=shr(240,mload(add(add(mem,40),mul(10,add(start,id)))))}
            if(prev==0)break;
            assembly ("memory-safe"){
                let d:=add(dict,32)
                let slot:=mload(add(add(d,index),mul(4,prev)))
                let pos:=and(shr(224,slot),65535)
                let len:=sub(and(shr(192,slot),65535),pos)
                if used {mstore8(add(add(out,32),used),32) used:=add(used,1)}
                mstore(add(add(out,32),used),mload(add(add(d,payload),pos)))
                used:=add(used,len)
            }
        }
        assembly ("memory-safe"){mstore(out,used)}
    }
    function dialogue(bytes memory q,bytes memory original) private view returns(bytes memory,uint){
        uint end=0;while(end<q.length && q[end]!=0x7c)end++;
        bool next=end<q.length;
        if(!next && keccak256(original)!=keccak256(bytes("DEFER")))return (original,0);
        bytes memory keys=read(lx);bytes memory dict=read(book);
        (uint id,uint dist,uint gap)=nearest(dict,0,108,8,chatInput(q,0,end,keys));
        if(id==0 || dist>23 || gap<7)return (original,0);
        if(next){
            (uint action,,)=nearest(dict,8*108,2,8,chatInput(q,end+1,q.length,keys));
            id+=action*(108-1);
        }
        return (speak(dict,id,next),id);
    }
    address immutable layer0;
    address immutable layer1;
    address immutable layer2;
    address immutable layer3;
    address immutable layer4;
    address immutable layer5;
    address immutable layer6;
    address immutable layer7;
    struct Lex22 {
        bytes[] tok;
        uint[] group;
        uint total;
        uint first;
        bool pipe;
    }
    function split22(bytes memory q) internal pure returns(Lex22 memory a){
        a.tok=new bytes[](q.length);a.group=new uint[](q.length);
        uint g=0;
        for(uint i;i<q.length;){
            uint8 c=uint8(q[i]);
            if(c==124)a.pipe=true;
            if(c==126){a.first=a.total;g++;}
            if(c==33||c==46||c==63||c==44||c==59)g++;
            bool digit=c>=48&&c<=57;
            if(!digit&&(c<97||c>122)){i++;continue;}
            uint from=i;
            do{
                i++;
                if(i==q.length)break;
                c=uint8(q[i]);
            }while(digit?(c>=48&&c<=57):(c>=97&&c<=122));
            bytes memory word=new bytes(i-from);
            assembly ("memory-safe"){mcopy(add(word,32),add(add(q,32),from),mload(word))}
            a.group[a.total]=g;a.tok[a.total++]=word;
        }
    }
    function elem22(bytes memory w) internal pure returns(bytes memory){
        return uint8(w[0])<58?bytes("#"):w;
    }
    function feat22(uint key) internal view returns(uint ent){
        address target;
        target=layer0;if(key>=3909034720841856231)target=layer1;if(key>=7802487377979441000)target=layer2;if(key>=11699737441793395925)target=layer3;if(key>=15838688377676500013)target=layer4;
        assembly ("memory-safe"){
            let lo:=0 let hi:=div(sub(extcodesize(target),1),28)
            for {} lt(lo,hi) {}{
                let mid:=shr(1,add(lo,hi))
                extcodecopy(target,0,add(1,mul(mid,28)),8)
                if lt(shr(192,mload(0)),key){lo:=add(mid,1) continue}
                hi:=mid
            }
            extcodecopy(target,0,add(1,mul(lo,28)),28)
            if eq(shr(192,mload(0)),key){ent:=mload(0)}
        }
    }
    function rank22(uint[] memory scores,uint p,uint z) internal pure returns(uint id,uint top,uint gap){
        uint runner;
        for(uint i;i<z;i++){
            uint c=scores[p+i];
            if(c>top){runner=top;id=i;top=c;}
            else if(c>runner)runner=c;
        }
        gap=top-runner;
    }
    function classifier22(Lex22 memory a) internal view returns(uint id,uint top,uint gap,uint intro){
        uint[] memory scores=new uint[](165);
        uint count=a.total-a.first;uint lim=count>64?64:count;
        for(uint i;i<lim;i++){
            bytes memory single=elem22(a.tok[a.first+i]);
            add22(scores,single,i<4);
            if(i+1<count&&i+count<64)add22(scores,bytes.concat(single,hex"20",elem22(a.tok[a.first+i+1])),i<3);
        }
        (id,top,gap)=rank22(scores,0,150);
        (uint sty,uint val,)=rank22(scores,150,15);
        if(sty!=0&&val>=26&&id>6&&id<136&&!(id<=27&&sty>=7)&&id!=11&&id!=12&&id!=126&&id!=127)intro=150-1+sty;
    }
    function add22(uint[] memory scores,bytes memory feature,bool leading) internal view{
        uint ent=feat22(uint64(bytes8(keccak256(feature))));
        if(ent==0)return;
        assembly ("memory-safe"){
            let dest:=add(scores,32)
            for {let x:=8} lt(x,24) {x:=add(x,2)}{
                let p:=add(dest,mul(byte(x,ent),32))
                mstore(p,add(mload(p),sub(byte(add(x,1),ent),128)))
            }
            if leading {
                dest:=add(dest,mul(150,32))
                for {let x:=24} lt(x,28) {x:=add(x,2)}{
                    let p:=add(dest,mul(byte(x,ent),32))
                    mstore(p,add(mload(p),sub(byte(add(x,1),ent),128)))
                }
            }
        }
    }
    function speak22(bytes memory dict,uint topic) internal view returns(bytes memory out){
        out=new bytes(2048);
        uint used;uint prev;
        bytes memory mem=read(layer6);
        bytes memory mem2=read(layer7);
        for(uint j;j<64;j++){
            uint start;uint edgeEnd;uint h;
            assembly ("memory-safe"){
                let d:=add(dict,32)
                h:=xor(shr(192,xor(mload(add(d,mul(8,topic))),mload(add(d,mul(8,add(164,j)))))),0xffffffffffffffff)
                let slot:=mload(add(add(d,1824),mul(4,prev)))
                start:=shr(240,slot)
                edgeEnd:=and(shr(208,slot),65535)
            }
            bytes memory pool=mem;
            if(start>=2150){start-=2150;edgeEnd-=2150;pool=mem2;}
            (uint id,,)=nearest(pool,start*10,edgeEnd-start,10,h);
            assembly ("memory-safe"){prev:=shr(240,mload(add(add(pool,40),mul(10,add(start,id)))))}
            if(prev==0)break;
            assembly ("memory-safe"){
                let d:=add(dict,32)
                let slot:=mload(add(add(d,1824),mul(4,prev)))
                let pos:=and(shr(224,slot),65535)
                let len:=sub(and(shr(192,slot),65535),pos)
                if used {mstore8(add(add(out,32),used),32) used:=add(used,1)}
                mstore(add(add(out,32),used),mload(add(add(d,6212),pos)))
                used:=add(used,len)
            }
        }
        assembly ("memory-safe"){mstore(out,used)}
    }
    function phrase22(uint id,bytes32 h) internal pure returns(bool){
                if(id==142)return h==keccak256("my name is")||h==keccak256("call me")||h==keccak256("my name to")||h==keccak256("my nickname is");
        if(id==143)return h==keccak256("i live in")||h==keccak256("i moved to")||h==keccak256("i am from")||h==keccak256("my city is")||h==keccak256("my hometown is")||h==keccak256("i now live in");
        if(id==144)return h==keccak256("dog is named")||h==keccak256("cat is named")||h==keccak256("pet is named")||h==keccak256("dog is called")||h==keccak256("cat is called")||h==keccak256("puppy is called")||h==keccak256("cat s name is")||h==keccak256("dog s name is")||h==keccak256("my dog is")||h==keccak256("my cat is")||h==keccak256("pet s name is")||h==keccak256("puppy is named")||h==keccak256("kitten is called");
        if(id==145)return h==keccak256("favorite color is")||h==keccak256("favourite colour is")||h==keccak256("favorite colour is")||h==keccak256("favourite color is")||h==keccak256("i picked")||h==keccak256("i chose")||h==keccak256("i prefer")||h==keccak256("changed my mind to");
        if(id==146)return h==keccak256("keys in")||h==keccak256("keys on")||h==keccak256("wallet in")||h==keccak256("wallet on")||h==keccak256("phone in")||h==keccak256("phone on")||h==keccak256("bag in")||h==keccak256("book on")||h==keccak256("tickets in")||h==keccak256("keys under")||h==keccak256("wallet under")||h==keccak256("book in")||h==keccak256("tickets on");
        if(id==147)return h==keccak256("favorite drink is")||h==keccak256("favourite drink is")||h==keccak256("i prefer")||h==keccak256("i want")||h==keccak256("i ordered")||h==keccak256("i chose")||h==keccak256("i drink")||h==keccak256("i picked");
        if(id==148)return h==keccak256("meet on")||h==keccak256("meeting on")||h==keccak256("lunch on")||h==keccak256("moved to")||h==keccak256("changed to")||h==keccak256("rescheduled to")||h==keccak256("instead on")||h==keccak256("meet next")||h==keccak256("meeting is on")||h==keccak256("meet this")||h==keccak256("now on")||h==keccak256("lunch to")||h==keccak256("meeting to");
        return false;
    }
    function remember22(Lex22 memory a,uint id) internal pure returns(bytes memory ans){
        if(id==149)return a.total>a.first?a.tok[a.total-1]:bytes("");
        uint limit=a.first==0?a.total:a.first;
        for(uint j;j<limit;j++){
            bytes memory phrase;
            for(uint k=j;k<limit&&k<j+5;k++){
                if(a.group[k]!=a.group[j])break;
                phrase=k==j?a.tok[k]:bytes.concat(phrase,hex"20",a.tok[k]);
                uint end=k+1;
                if(end>=limit||a.group[end]!=a.group[j]||!phrase22(id,keccak256(phrase)))continue;
                if(id==146){
                    ans=a.tok[k];
                    for(uint p=end;p<end+4&&p<limit&&a.group[p]==a.group[k];p++)ans=bytes.concat(ans,hex"20",a.tok[p]);
                    continue;
                }
                bytes32 h=keccak256(a.tok[end]);
                if(h==keccak256("what")||h==keccak256("who")||h==keccak256("where")||h==keccak256("how")||h==keccak256("called")||h==keccak256("named")||h==keccak256("my")||h==keccak256("a")||h==keccak256("the")||h==keccak256("in")||h==keccak256("on")||h==keccak256("to")||h==keccak256("is")||h==keccak256("i")||h==keccak256("you"))continue;
                if(id==148&&!(h==keccak256("monday")||h==keccak256("tuesday")||h==keccak256("wednesday")||h==keccak256("thursday")||h==keccak256("friday")||h==keccak256("saturday")||h==keccak256("sunday")))continue;
                ans=bytes.concat(a.tok[end]);
                if((id<=144||id==148)&&uint8(ans[0])>=97)ans[0]=bytes1(uint8(ans[0])-32);
            }
        }
    }
    function math22(Lex22 memory a,uint id) internal pure returns(bytes memory){
        uint[3] memory nums;uint count;bool afterMinutes;
        for(uint j=a.first;j<a.total;j++){
            bytes memory w=a.tok[j];
            if(uint8(w[0])>57)continue;
            if(count==3)return bytes("");
            if(j+2<a.total&&keccak256(a.tok[j+1])==keccak256("minutes")&&keccak256(a.tok[j+2])==keccak256("after"))afterMinutes=true;
            for(uint k;k<w.length;k++)nums[count]=nums[count]*10+uint8(w[k])-48;
            count++;
        }
        uint x=nums[0];uint y=nums[1];uint z=nums[2];
        if(id==141){
            if(count!=3)return bytes("");
            if(afterMinutes)(x,y,z)=(y,z,x);
            if(x>=24||y>=60)return bytes("");
            uint w=(x*60+y+z)%1440;
            return bytes.concat(decimal(int(w/60)),w%60<10?bytes(":0"):bytes(":"),decimal(int(w%60)));
        }
        if(count!=2)return bytes("");
        if(x<y)(x,y)=(y,x);
        if(id==136)return decimal(int(x+y));
        if(id==137||id==138)return decimal(int(x-y));
        if(id==139)return decimal(int(x*y));
        if(y==0||x%y!=0)return bytes("");
        return decimal(int(x/y));
    }
    function improve22(bytes memory q,bytes memory prevReply,uint prevRoute) internal view returns(bytes memory){
        Lex22 memory a=split22(q);
        if(a.pipe)return prevReply;
        (uint id,uint score,uint gap,uint intro)=classifier22(a);
        if(id==0)return prevReply;
        bytes memory val;
        if(id>=142){
            if(score<21&&a.first==0)return prevReply;
            val=remember22(a,id);
        }else if(id>=136){
            if(score<34||gap<10)return prevReply;
            val=math22(a,id);
        }else{
            if(score<31||gap<12)return prevReply;
            if(keccak256(prevReply)!=keccak256(bytes("DEFER"))&&a.first==0){
                if(prevRoute!=0){if(id!=prevRoute)return prevReply;}
                else if(score<106||gap<26)return prevReply;
            }
        }
        if(id>=136&&val.length==0)return prevReply;
        bytes memory dict=read(layer5);
        bytes memory body=speak22(dict,id);
        if(id>=136){
            for(uint k;k<body.length;k++)if(body[k]==0x23){
                bytes memory out=new bytes(body.length+val.length-1);
                assembly ("memory-safe"){
                    let dest:=add(out,32)
                    mcopy(dest,add(body,32),k)
                    mcopy(add(dest,k),add(val,32),mload(val))
                    mcopy(add(add(dest,k),mload(val)),add(add(body,33),k),sub(sub(mload(body),k),1))
                }
                return out;
            }
        }
        if(intro>0)return bytes.concat(speak22(dict,intro),hex"20",body);
        return body;
    }
    function one(bytes memory q,bytes memory w,bytes calldata proof) private view returns(bytes memory) {
        uint192 state;
        for(uint i=q.length>24?q.length-24:0;i<q.length;i++)state=(state<<8)|uint8(q[i]);
        bytes memory hint=bank.predict(state,1,proof);
        (uint[] memory rows,uint[] memory nums)=parse(q,w,vocab);
        (bytes memory response,uint route)=dialogue(q,decode(w,hidden(rows,w,vocab,uint8(hint[0])),nums));return improve22(q,response,route);
    }
    fallback(bytes calldata input) external returns(bytes memory result) {
        uint mode=uint8(input[0]);uint count=uint8(input[1]);uint pos=2;
        require(mode<=2 && (count>0 || mode==1));
        bytes memory w;
        if(mode==2)w=read(cache);
        else{
            pos+=size;w=input[2:pos];require(keccak256(w)==digest);
            if(mode==1){require(cache==address(0));cache=address(new Store18(w));}
        }
        for(uint i;i<count;i++){
            uint n=uint8(input[pos++]);require(n>0);
            bytes memory q=input[pos:pos+n];pos+=n;
            uint len=uint16(bytes2(input[pos:pos+2]));pos+=2;
            bytes memory a=one(q,w,input[pos:pos+len]);pos+=len;
            result=bytes.concat(result,bytes2(uint16(a.length)),a);
        }
        require(pos==input.length);
        assembly ("memory-safe"){log0(add(result,32),mload(result))}
    }
}
