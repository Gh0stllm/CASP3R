// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract Facts36 {
 constructor(bytes memory data){bytes memory result=bytes.concat(hex"00",data);assembly ("memory-safe"){return(add(result,32),mload(result))}}
}
contract Chat36 {
 struct Context {bytes15 nick;bytes15 answer;uint8 topic;uint8 voice;}
 mapping(address=>mapping(uint32=>Context)) public chats;
 function classify(bytes calldata input) private view returns(uint y){
   assembly {
    
function unpack(v) -> z {
 let m:=0x03030303030303030303030303030303
 z:=add(or(shl(128,and(v,m)),and(shr(4,v),m)),or(shl(128,and(shr(2,v),m)),and(shr(6,v),m)))
}
function maximum(s) -> val,idx {
 let hi:=0x8080808080808080808080808080808080808080808080808080808080808080
 let step:=0x0101010101010101010101010101010101010101010101010101010101010101
 let sel:=and(s,hi)
 switch sel
 case 0 {
   let v:=or(s,hi)
   let b:=0
   if and(hi,sub(v,add(b,0x4040404040404040404040404040404040404040404040404040404040404040))) {b:=add(b,0x4040404040404040404040404040404040404040404040404040404040404040)}
   if and(hi,sub(v,add(b,0x2020202020202020202020202020202020202020202020202020202020202020))) {b:=add(b,0x2020202020202020202020202020202020202020202020202020202020202020)}
   if and(hi,sub(v,add(b,0x1010101010101010101010101010101010101010101010101010101010101010))) {b:=add(b,0x1010101010101010101010101010101010101010101010101010101010101010)}
   if and(hi,sub(v,add(b,0x0808080808080808080808080808080808080808080808080808080808080808))) {b:=add(b,0x0808080808080808080808080808080808080808080808080808080808080808)}
   if and(hi,sub(v,add(b,0x0404040404040404040404040404040404040404040404040404040404040404))) {b:=add(b,0x0404040404040404040404040404040404040404040404040404040404040404)}
   if and(hi,sub(v,add(b,0x0202020202020202020202020202020202020202020202020202020202020202))) {b:=add(b,0x0202020202020202020202020202020202020202020202020202020202020202)}
   if and(hi,sub(v,add(b,0x0101010101010101010101010101010101010101010101010101010101010101))) {b:=add(b,0x0101010101010101010101010101010101010101010101010101010101010101)}
   val:=and(b,255)
   sel:=and(hi,sub(v,b))
 }
 default {val:=128}
 let one:=and(sel,sub(0,sel))
 idx:=byte(0,mul(shr(7,one),0x000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f))
}

    function lookup(k) -> r {
      mstore(0,k)
      let h:=mod(keccak256(0,32),765)
      for {} 1 {} {
        extcodecopy(0x00ba8a70f7baa6d7f00cbe1105d83202d4eb34b5e1,0,add(1,shl(5,h)),32)
        r:=mload(0)
        if or(iszero(r),eq(shr(128,r),k)){break}
        h:=mod(add(h,1),765)
      }
    }
    let s:=0 let n:=0 let caps:=0 let j:=0
    let end:=add(input.offset,input.length)
    for {let i:=input.offset} lt(i,end) {j:=add(j,1)} {
      let v:=calldataload(i)
      let l:=byte(0,v)
      i:=add(i,add(l,1))
      if or(or(iszero(l),gt(l,15)),or(gt(i,end),gt(j,127))){revert(0,0)}
      if gt(j,47){continue}
      let c:=byte(1,v)
      if and(eq(l,1),or(eq(c,63),or(eq(c,33),eq(c,59)))){continue}
      if and(and(gt(j,0),gt(l,1)),and(gt(c,64),lt(c,91))){caps:=add(caps,1)}
      let shift:=shl(3,sub(15,l))
      let k:=or(shl(shift,shr(add(128,shift),v)),0x00202020202020202020202020202020)
      if and(gt(c,47),lt(c,58)){k:=0x01232020202020202020202020202020}
      let row:=lookup(k)
      if row {s:=add(s,unpack(row)) n:=add(n,2)}
    }
    if caps {
      if gt(caps,8){caps:=8}
      s:=add(s,mul(caps,unpack(lookup(0x01402020202020202020202020202020))))
      n:=add(n,mul(caps,2))
    }
    let val,ix:=maximum(s)
    if gt(val,n){y:=ix}
   }
 }
 function generate(uint label,bytes15 nick,bytes15 answer) private view returns(bytes memory out){
    assembly {
      
function unpack(v) -> z {
 let m:=0x03030303030303030303030303030303
 z:=add(or(shl(128,and(v,m)),and(shr(4,v),m)),or(shl(128,and(shr(2,v),m)),and(shr(6,v),m)))
}
function maximum(s) -> val,idx {
 let hi:=0x8080808080808080808080808080808080808080808080808080808080808080
 let step:=0x0101010101010101010101010101010101010101010101010101010101010101
 let sel:=and(s,hi)
 switch sel
 case 0 {
   let v:=or(s,hi)
   let b:=0
   if and(hi,sub(v,add(b,0x1010101010101010101010101010101010101010101010101010101010101010))) {b:=add(b,0x1010101010101010101010101010101010101010101010101010101010101010)}
   if and(hi,sub(v,add(b,0x0808080808080808080808080808080808080808080808080808080808080808))) {b:=add(b,0x0808080808080808080808080808080808080808080808080808080808080808)}
   if and(hi,sub(v,add(b,0x0404040404040404040404040404040404040404040404040404040404040404))) {b:=add(b,0x0404040404040404040404040404040404040404040404040404040404040404)}
   if and(hi,sub(v,add(b,0x0202020202020202020202020202020202020202020202020202020202020202))) {b:=add(b,0x0202020202020202020202020202020202020202020202020202020202020202)}
   if and(hi,sub(v,add(b,0x0101010101010101010101010101010101010101010101010101010101010101))) {b:=add(b,0x0101010101010101010101010101010101010101010101010101010101010101)}
   val:=and(b,255)
   sel:=and(hi,sub(v,b))
 }
 default {val:=128}
 let one:=and(sel,sub(0,sel))
 idx:=byte(0,mul(shr(7,one),0x000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f))
}

      function append(p,t) -> end {
        let l:=0
        for {} and(lt(l,15),iszero(iszero(byte(l,t)))) {l:=add(l,1)} {}
        mstore(p,t)
        end:=add(p,l)
      }
      out:=mload(64)
      let start:=add(out,32) let next:=start
      let buf:=add(start,352)
      let prev:=0 let older:=0
      let personal:=and(iszero(iszero(nick)),iszero(or(or(eq(label,6),eq(label,7)),or(eq(label,21),eq(label,22)))))
      for {let step:=0} lt(step,18) {step:=add(step,1)} {
        let intro:=and(personal,iszero(older))
        let c:=label
        if intro {c:=1}
        extcodecopy(0x00637fb8acb942cb45b492f4b29dae61fe89d5570c,buf,add(1,shl(6,c)),64)
        extcodecopy(0x00637fb8acb942cb45b492f4b29dae61fe89d5570c,add(buf,64),add(1,shl(6,add(32,intro))),64)
        extcodecopy(0x00637fb8acb942cb45b492f4b29dae61fe89d5570c,add(buf,128),add(1,shl(6,add(34,prev))),64)
        extcodecopy(0x00637fb8acb942cb45b492f4b29dae61fe89d5570c,add(buf,192),add(1,shl(6,add(162,older))),64)
        let best:=0 let id:=0
        for {let j:=0} lt(j,4) {j:=add(j,1)} {
          let p:=add(buf,shl(4,j))
          let s:=add(add(unpack(shr(128,mload(p))),unpack(shr(128,mload(add(p,64))))),add(unpack(shr(128,mload(add(p,128)))),unpack(shr(128,mload(add(p,192))))))
          let val,ix:=maximum(s)
          if gt(val,best){best:=val id:=add(shl(5,j),ix)}
        }
        if iszero(id){break}
        older:=prev prev:=id
        extcodecopy(0x00637fb8acb942cb45b492f4b29dae61fe89d5570c,0,add(18561,shl(4,id)),16)
        let word:=mload(0)
        let token:=byte(0,word)
        if and(gt(next,start),iszero(or(eq(token,44),or(eq(token,46),eq(token,63))))) {
          mstore8(next,32) next:=add(next,1)
        }
        if eq(token,64){word:=nick}
        if eq(token,36){word:=answer}
        next:=append(next,word)
      }
      mstore(out,sub(next,start))
      mstore(64,buf)
    }
 }
 function field(bytes memory a,uint i) private pure returns(bytes15 w){
    assembly {w:=and(mload(add(add(a,32),i)),0xffffffffffffffffffffffffffffff0000000000000000000000000000000000)}
 }
 function lastWord(bytes calldata a) private pure returns(bytes15 w){
    for(uint j;j<a.length;){
        uint n=uint8(a[j++]);uint c=uint8(a[j]);
        if((c>=65&&c<=90)||(c>=97&&c<=122))w=bytes15(a[j:j+n]);j+=n;
    }
 }
 function legacy(bytes calldata a,bytes calldata proof) private returns(bytes memory value){
    bytes memory q=new bytes(a.length);uint p;
    for(uint j;j<a.length;){
        uint n=uint8(a[j++]);
        if(p>0)q[p++]=0x20;
        assembly("memory-safe"){calldatacopy(add(add(q,32),p),add(a.offset,j),n)}
        j+=n;p+=n;
    }
    if(p>250)return value;
    assembly("memory-safe"){mstore(q,p)}
    bytes memory tail=proof.length==0?new bytes(3):bytes(proof);
    if(tail.length<3||tail.length!=3+(uint8(tail[0])==0?0:740)+uint(uint8(tail[1]))*256+uint(uint8(tail[2])))return value;
    (bool ok,bytes memory s)=address(0x00d7ff8b8a7049c1af1943182dcb7b6f400581d4e2).call(bytes.concat(hex"01",bytes1(uint8(p)),q,tail));
    if(!ok||s.length<2)return value;
    assembly("memory-safe"){let len:=sub(mload(s),2) value:=add(s,2) mstore(value,len)}
 }
 // Build the previous contracts' request packets here, using only word boundaries and punctuation.
 function specialist(bytes calldata a,uint y) private returns(bytes15 result){
    bytes memory b=new bytes(y==4?a.length*8+4:a.length+20);
    uint p=3;uint header=2;uint n;uint sentences;uint request;uint total;
    for(uint j;j<=a.length;){
        uint l;uint c=46;
        if(j<a.length){l=uint8(a[j++]);c=uint8(a[j]);}
        if(l<=1&&(c==46||c==33||c==59||c==63)){
            if(n>0){
                ++sentences;
                if(y==4){if(n!=5)return result;}
                else {
                  if(n>32||sentences>16)return result;
                  if(c==63){if(request!=0)return result;request=header;n+=128;}
                  b[header]=bytes1(uint8(n));header=p++;
                }
                n=0;
            }
            if(l==0)break;
        } else {
            n++;total++;
            if(y==4){
                if(l>8)return result;
                if(p==3)p=2;
                assembly("memory-safe"){calldatacopy(add(add(b,32),p),add(a.offset,j),l)}
                p+=8;
            } else {
                b[p++]=bytes1(uint8(l));
                assembly("memory-safe"){calldatacopy(add(add(b,32),p),add(a.offset,j),l)}
                p+=l;
            }
        }
        j+=l;
    }
    if(sentences<2||sentences>32||total>128)return result;
    b[0]=0x01;b[1]=bytes1(uint8(sentences));
    if(y!=4){
        --p;
        if(request==0)return result;
        if(y==3&&request!=2){
            uint end=request+1;
            for(uint j;j<(uint8(b[request])&127);j++)end+=1+uint8(b[end]);
            uint len=end-request;
            bytes memory part=new bytes(len);
            assembly("memory-safe"){
                let temp:=add(part,32) let st:=add(b,34)
                mcopy(temp,add(add(b,32),request),len)
                mcopy(add(st,len),st,sub(request,2))
                mcopy(st,temp,len)
            }
        }
    }
    assembly("memory-safe"){mstore(b,p)}
    address target=y==2?address(0x00bce33c2bae2037fe324c2e76d69362e805eb1dfc):y==3?address(0x0004e11a0135410f62fa9a0c9150e94dc9fb0ee623):address(0x0091f72dadf949883164d47f60840d1bacde2f6843);
    (bool ok,bytes memory s)=target.call(b);
    if(!ok||s.length<1)return result;
    uint count=uint8(s[0]);
    if(count==254)return bytes15("yes");
    if(count==255)return bytes15("no");
    if(count==0||(count==1&&y!=2))return result;
    if(y==4)return bytes15(bytes8(field(s,1+(count-1)*8)));
    return bytes15(bytes16(field(s,2+(count-1)*16)));
 }
 function voiceRoute(bytes calldata a) private view returns(uint y,bool probe){
  assembly {
   
function unpack(v) -> z {
 let m:=0x03030303030303030303030303030303
 z:=add(or(shl(128,and(v,m)),and(shr(4,v),m)),or(shl(128,and(shr(2,v),m)),and(shr(6,v),m)))
}
function maximum(s) -> val,idx {
 let hi:=0x8080808080808080808080808080808080808080808080808080808080808080
 let step:=0x0101010101010101010101010101010101010101010101010101010101010101
 let sel:=and(s,hi)
 switch sel
 case 0 {
   let v:=or(s,hi)
   let b:=0
   if and(hi,sub(v,add(b,0x4040404040404040404040404040404040404040404040404040404040404040))) {b:=add(b,0x4040404040404040404040404040404040404040404040404040404040404040)}
   if and(hi,sub(v,add(b,0x2020202020202020202020202020202020202020202020202020202020202020))) {b:=add(b,0x2020202020202020202020202020202020202020202020202020202020202020)}
   if and(hi,sub(v,add(b,0x1010101010101010101010101010101010101010101010101010101010101010))) {b:=add(b,0x1010101010101010101010101010101010101010101010101010101010101010)}
   if and(hi,sub(v,add(b,0x0808080808080808080808080808080808080808080808080808080808080808))) {b:=add(b,0x0808080808080808080808080808080808080808080808080808080808080808)}
   if and(hi,sub(v,add(b,0x0404040404040404040404040404040404040404040404040404040404040404))) {b:=add(b,0x0404040404040404040404040404040404040404040404040404040404040404)}
   if and(hi,sub(v,add(b,0x0202020202020202020202020202020202020202020202020202020202020202))) {b:=add(b,0x0202020202020202020202020202020202020202020202020202020202020202)}
   if and(hi,sub(v,add(b,0x0101010101010101010101010101010101010101010101010101010101010101))) {b:=add(b,0x0101010101010101010101010101010101010101010101010101010101010101)}
   val:=and(b,255)
   sel:=and(hi,sub(v,b))
 }
 default {val:=128}
 let one:=and(sel,sub(0,sel))
 idx:=byte(0,mul(shr(7,one),0x000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f))
}

   function lex(k) -> meta {
    mstore(0,k)
    let i:=mod(keccak256(0,32),1023)
    for {} 1 {i:=mod(add(i,1),1023)}{
      extcodecopy(0x00253f188cf459eeae05c2c0d90fec3c80f02cc735,0,add(1,mul(i,24)),24)
      let key:=shr(128,mload(0))
      if iszero(key){leave}
      if eq(key,k){meta:=shr(64,mload(0)) leave}
    }
   }
   function phrase(k) -> meta {
    if iszero(k){leave}
    mstore(0,k)
    let i:=and(keccak256(0,32),1023)
    for {} 1 {i:=and(add(i,1),1023)}{
      extcodecopy(0x00341cd424d33bafb06dc4ab065ad588286dc264ca,0,add(1,mul(i,20)),20)
      let key:=shr(128,mload(0))
      if iszero(key){leave}
      if eq(key,k){meta:=and(shr(96,mload(0)),0xffffffff) leave}
    }
   }
   function bestOf(a1,a2)->z{z:=a1 if gt(a2,z){z:=a2}}
   function scan(i,end) -> direct,score,baseline {
    let cnt:=0 let n:=0 let anchor:=0 let ex:=0 let h:=0 let closed:=0 let numbers:=0 let dash:=0
    for {} lt(i,end) {} {
     let w:=calldataload(i)
     let l:=byte(0,w)
     i:=add(i,add(l,1))
     if or(or(iszero(l),gt(l,15)),gt(i,end)){revert(0,0)}
     cnt:=add(cnt,1)
     if gt(cnt,24){leave}
     let c:=byte(1,w)
     if and(eq(l,1),or(or(eq(c,33),eq(c,46)),or(eq(c,59),eq(c,63)))) {closed:=1 continue}
     if closed {leave}
     if or(or(eq(c,43),eq(c,42)),or(eq(c,37),eq(c,47))){leave}
     if eq(c,45){dash:=1 continue}
     if and(gt(c,47),lt(c,58)){numbers:=add(numbers,1)}
     let shift:=shl(3,sub(15,l))
     let key:=or(and(shl(shift,shr(add(128,shift),w)),0xffffffffffffffffffffffffffffff),0x202020202020202020202020202020)
     let u:=lex(key) if or(iszero(u),shr(32,u)){baseline:=or(baseline,256)}
     let token:=and(u,1023)
     if eq(token,1023){continue}
     n:=add(n,1)
     h:=or(shl(10,h),token)
     ex:=and(shr(10,u),63)
     anchor:=bestOf(anchor,and(shr(16,u),2047))
     if and(shr(27,u),31) {
       for {let j:=2} and(lt(j,5),iszero(gt(j,n))) {j:=add(j,1)} {
         if and(shr(add(25,j),u),1){
           anchor:=bestOf(anchor,shr(6,phrase(and(h,sub(shl(mul(j,10),1),1)))))
         }
       }
     }
     if eq(anchor,1024){direct:=513 leave}
     if token {
       extcodecopy(0x00358d23d98b1d49977c965f6cd756ecc6e66df768,0,add(1,shl(4,token)),16)
       score:=add(score,unpack(shr(128,mload(0))))
       baseline:=add(baseline,2)
     }
    }
    if or(iszero(n),and(dash,gt(numbers,1))){leave}
    if gt(n,1){
     ex:=0
     if lt(n,13){ex:=and(phrase(h),63)}
    }
    if ex {direct:=ex leave}
    if anchor {direct:=add(and(anchor,31),1) leave}
    direct:=256
   }
   let act,s,base:=scan(a.offset,add(a.offset,a.length))
   probe:=or(iszero(act),gt(base,255)) base:=and(base,255) if act {
     switch act
     case 256 {
      let top,k:=maximum(s)
      if gt(top,add(base,1)){
       let hi:=0x8080808080808080808080808080808080808080808080808080808080808080
       let sel:=and(hi,sub(or(hi,s),mul(top,0x0101010101010101010101010101010101010101010101010101010101010101)))
       if iszero(and(sel,sub(sel,1))){y:=add(256,k)}
      }
     }
     default {y:=sub(act,1)}
   }
  }
 }
 function wider(bytes calldata a) private view returns(uint best) {
   assembly {
    let mem:=mload(64)
    // Fresh zeroed two-byte score slots, up to two nonzero input weights per token.
    calldatacopy(mem,calldatasize(),544)
    let val:=13
    let end:=add(a.offset,a.length)
    let n:=0
    for {let i:=a.offset} lt(i,end) {} {
        let w:=calldataload(i)
        let l:=byte(0,w)
        let c:=byte(1,w)
        i:=add(i,add(1,l))
        n:=add(n,1)
        if or(or(iszero(l),gt(l,15)),gt(i,end)){revert(0,0)}
        if or(gt(n,24),and(gt(c,47),lt(c,58))){best:=0 break}
        if eq(l,1) {
           if or(or(eq(c,43),eq(c,42)),or(eq(c,37),eq(c,47))){best:=0 break}
           if and(lt(i,end),or(or(eq(c,46),eq(c,63)),or(eq(c,59),eq(c,33)))){best:=0 break}
           continue
        }
        let shift:=shl(3,sub(15,l))
        let k:=or(and(shl(shift,shr(add(128,shift),w)),0xffffffffffffffffffffffffffffff),0x202020202020202020202020202020)
        if or(or(eq(k,0x737175617265202020202020202020),eq(k,0x637562652020202020202020202020)),or(or(eq(k,0x737175617265732020202020202020),eq(k,0x637562657320202020202020202020)),or(eq(k,0x737175617265642020202020202020),eq(k,0x637562656420202020202020202020)))){best:=0 break}
        mstore(0,k)
        let h:=and(keccak256(0,32),2047)
        let x:=0
        for {} 1 {h:=and(add(1,h),2047)} {
           let page:=0x00ea9758501bb7cf7c002fec6ab5e399ee18baca08
           if gt(h,1023){page:=0x0002059ba5fc73a2cc5b6cab5b61e3e90d82adb51a}
           extcodecopy(page,0,add(1,mul(20,and(h,1023))),20)
           let key:=shr(128,mload(0))
           if iszero(key){break}
           if eq(key,k){x:=and(shr(96,mload(0)),0xffffffff) break}
        }
        for {} x {x:=shr(16,x)}{
           let id:=and(shr(8,x),255)
           let loc:=add(mem,shl(1,id))
           let z:=add(shr(240,mload(loc)),and(x,255))
           mstore8(loc,shr(8,z)) mstore8(add(loc,1),z)
           if or(gt(z,val),and(eq(z,val),lt(id,best))){val:=z best:=id}
        }
    }
   }
 }
 function language(uint m,uint s,bytes15 nick) private view returns(bytes memory out){
    assembly {
      function clause(dest,page,v,style,buf) -> end {
        end:=dest
        if eq(style,4){leave}
        let p:=0
        let bias:=add(add(buf,8),shl(2,style))
        // Every emitted word includes its own whitespace. The caller skips the first leading space.
        for {} 1 {} {
           extcodecopy(page,end,v,20)
           let record:=mload(end)
           end:=add(end,byte(16,record))
           let t:=byte(17,record)
           switch and(t,3)
           case 0 {leave}
           case 1 {v:=and(shr(96,record),65535)}
           default {
              extcodecopy(page,buf,add(v,20),56)
              let z:=add(mload(bias),mload(add(add(buf,24),p)))
              let val:=byte(0,z)
              let k:=240
              if gt(byte(1,z),val){val:=byte(1,z) k:=224}
              if gt(byte(2,z),val){val:=byte(2,z) k:=208}
              if gt(byte(3,z),val){k:=192}
              v:=and(shr(k,mload(buf)),65535)
           }
           p:=and(t,28)
        }
      }
      out:=mload(64)
      let start:=add(out,33)
      let buf:=add(start,800)
      extcodecopy(0x00358d23d98b1d49977c965f6cd756ecc6e66df768,buf,add(10241,mul(sub(m,1),32)),32)
      let meta:=mload(buf)
      let page:=shr(96,meta)
      let dest:=start
      if nick {
         mstore(dest,nick)
         for {} byte(0,mload(dest)) {dest:=add(dest,1)}{}
         mstore8(dest,44) dest:=add(dest,2)
      }
      let a:=clause(sub(dest,1),page,and(shr(80,meta),65535),byte(add(24,s),meta),buf)
      let end:=clause(a,page,and(shr(64,meta),65535),byte(add(28,s),meta),buf)
      if eq(sub(a,sub(dest,1)),sub(end,a)){
        if eq(keccak256(sub(dest,1),sub(end,a)),keccak256(a,sub(end,a))){end:=a}
      }
      out:=add(out,1)
      if and(iszero(iszero(nick)),iszero(eq(byte(0,mload(dest)),73))){mstore8(dest,or(32,byte(0,mload(dest))))}
      mstore(out,sub(end,start)) mstore(end,0) mstore(64,add(buf,96))
    }
 }
 function isTask(bytes calldata a) private pure returns(bool ok){
   for(uint i;i<a.length;){
     uint n=uint8(a[i++]);uint c=uint8(a[i]);
     if(c>=48&&c<=57)return true;
     if(n>=4&&n<=7){
       bytes memory tok=a[i:i+n];
       for(uint j;j<n;j++)tok[j]=bytes1(uint8(tok[j])|32);
       bytes32 h=keccak256(tok);
       if(h==keccak256('square')||h==keccak256('squares')||h==keccak256('squared')||h==keccak256('cube')||h==keccak256('cubes')||h==keccak256('cubed'))return true;
     }
     i+=n;
   }
 }
 function evidence(bytes calldata a,uint y) private pure returns(bool ok){assembly {
 for {let i:=a.offset} lt(i,add(a.offset,a.length)) {} {
 let w:=calldataload(i) let l:=byte(0,w) i:=add(i,add(1,l)) let k:=or(shr(sub(248,mul(8,l)),and(w,sub(shl(248,1),1))),and(sub(shl(mul(8,l),1),1),0x202020202020202020202020202020))
 switch y
 case 6 {
 if eq(k,0x6e616d65){ok:=1 break}
 if eq(k,0x63616c6c){ok:=1 break}
 if eq(k,0x72656d656d626572){ok:=1 break}
 if eq(k,0x63616c6c6564){ok:=1 break}
 }
 case 7 {
 if eq(k,0x6e616d65){ok:=1 break}
 if eq(k,0x63616c6c){ok:=1 break}
 if eq(k,0x72656d656d626572){ok:=1 break}
 if eq(k,0x63616c6c6564){ok:=1 break}
 }
 case 10 {
 if eq(k,0x726573756c74){ok:=1 break}
 if eq(k,0x616e73776572){ok:=1 break}
 if eq(k,0x726570656174){ok:=1 break}
 if eq(k,0x6c617374){ok:=1 break}
 if eq(k,0x70726576696f7573){ok:=1 break}
 }
 case 14 {
 if eq(k,0x626c6f636b636861696e){ok:=1 break}
 if eq(k,0x626c6f636b636861696e73){ok:=1 break}
 if eq(k,0x636861696e){ok:=1 break}
 if eq(k,0x626c6f636b){ok:=1 break}
 }
 case 21 {
 if eq(k,0x7265736574){ok:=1 break}
 if eq(k,0x636c656172){ok:=1 break}
 if eq(k,0x666f72676574){ok:=1 break}
 if eq(k,0x6f766572){ok:=1 break}
 }
 } } }
 address immutable facts36;
 mapping(address=>mapping(uint32=>uint8)) private previous36;
 constructor(bytes memory data){
  require(keccak256(data)==0x4f3ca09944a8e5108d546cb874cfea3d264e78d6827d35dafa0e19ef013c2b6e);
  facts36=address(new Facts36(data));
 }
 function fact36(uint id) private view returns(bytes memory main,bytes memory detail){
  address page=facts36;
  assembly ("memory-safe") {
   let p:=mload(64)
   extcodecopy(page,p,add(1,mul(sub(id,1),6)),6)
   let meta:=mload(p)
   let start:=shr(240,meta)
   let n:=and(shr(224,meta),65535)
   let m:=and(shr(208,meta),65535)
   main:=p
   mstore(p,n)
   extcodecopy(page,add(p,32),start,n)
   detail:=add(p,and(add(n,63),not(31)))
   mstore(detail,m)
   extcodecopy(page,add(detail,32),add(start,n),m)
   mstore(64,add(detail,and(add(m,63),not(31))))
  }
 }
 function classify36(bytes calldata a) private view returns(uint flags,uint best,uint value,uint backup,uint alt){
  address page=facts36;
  assembly ("memory-safe"){
   let scores:=mload(64)
   calldatacopy(scores,calldatasize(),1824)
   let end:=add(a.offset,a.length)
   for {let i:=a.offset let j:=0} lt(i,end) {j:=add(j,1)} {
    let v:=calldataload(i)
    let n:=byte(0,v)
    i:=add(i,add(n,1))
    if or(or(iszero(n),gt(n,15)),or(gt(i,end),gt(j,127))){revert(0,0)}
    if gt(j,23){continue}
    let shift:=mul(sub(15,n),8)
    let k:=or(shl(shift,shr(add(128,shift),v)),0x00202020202020202020202020202020)
    mstore(0,k)
    let digest:=keccak256(0,32)
    let slot:=mod(digest,503)
    let row:=0
    for {} 1 {} {
     extcodecopy(page,0,add(337,mul(slot,32)),32)
     row:=mload(0)
     if or(iszero(row),eq(shr(128,row),k)){break}
     slot:=mod(add(slot,1),503)
    }
    if row {
     flags:=or(flags,byte(16,row))
     for {let c:=17} lt(c,31) {c:=add(c,2)} {
      let label:=byte(c,row)
      if iszero(label){break}
      let offset:=add(scores,mul(32,label))
      mstore(offset,add(mload(offset),byte(add(c,1),row)))
     }
    }
   }
   let domain:=and(flags,15)
   if and(domain,8){
    if and(domain,2){domain:=and(domain,7)}
    if and(domain,8){domain:=8}
   }
   if and(domain,4){domain:=4}
   if domain {
    for {let j:=1} lt(j,57) {j:=add(j,1)} {
     let mask:=1
     if gt(j,19){mask:=3}
     if gt(j,40){mask:=4}
     if gt(j,48){mask:=8}
     if gt(j,51){mask:=3}
     if gt(j,53){mask:=4}
     if gt(j,55){mask:=1}
     if and(domain,mask){
      let s:=mload(add(scores,mul(j,32)))
      if gt(s,value){backup:=best alt:=value best:=j value:=s continue}
      if gt(s,alt){backup:=j alt:=s}
     }
    }
   }
  }
 }
 function possible36(bytes calldata a) private pure returns(bool found){
  bytes memory filter=hex"ae8a01000000000000a78701a1d701e19201000000d79801000000022201000000000000fe27010000000000008f410100000098aa03cf2401000000d04801982901000000000000000000815d013cd101a450012d20010000008540010000000000009fde01a00808000000c59c016a4b01ecdf050000002c4d010000002ad70197b801000000d6d80152f4010000000000008a5d01000000017d01880a0154aa01200701704a01dbfb010a340110260180f401c19410000000000000000000000000d31910000000000000345c01000000000000000000b9ba01000000000000000000b69501bbc0011ab101408a01a4b00400000072f701b81a010af205f2e101000000000000000000f7db8500000000000092aa01b83008000000000000000000ff4c010000007e2301d2ba013477017a5701000000000000000000e08301000000000000000000000000000000000000000000000000dcac01a48b01cc3d01000000a8be050000000000000000005988015fe40175f60124d201911e01d5d708cae10100000088df0104da01000000000000000000716c01cc7b08be3a01000000000000000000000000f6d301fd128894d005c275100000000000000000000000000000000000008f4601e63901915c01354a01cdb3013f6c01012c240000000000000000000000000000006d8908000000000000000000000000000000f21e01000000a74301000000000000000000be3105000000000000dc9f01000000a71c01000000000000000000118c0100000095fa012a1b054dde011eac0587cb05d56b430000000000005e84014a3f05273701000000f25701a89501a07601c8d9011d00019c9b018c4b88000000000000000000f10201000000000000000000000000000000000000a84401cd3a01681301222c80cda9080000000a5b013a9d01000000e5d8014fd601000000582e01c39401b6a801d8bc015d0901456008ece701d8e801458d01e6ac018f1701b10b0166a5082fbe0145c901bdc740b8240134b101dd1701000000e8f00100000000000000000020cb01524001e73f01364301c92901f179014c4c018dd6011daa019eb0019a5901898a08591b0106010100ad0105e4085737010000002a0a01f107018711015569019c2b0115b50189d101ef55010000000000000000003eb6010000000000005ba2010000000000000000000013018c5c010000000000004c650100000095600100000000000000000000000000000000000000000000000092190146b501a865010000001cd5010000000000000000000000000000005fe7080000004dd001";
  uint mask;
  assembly ("memory-safe"){
   let end:=add(a.offset,a.length)
   for {let i:=a.offset let j:=0} and(lt(i,end),lt(j,24)) {j:=add(j,1)} {
    let v:=calldataload(i)
    let n:=byte(0,v)
    i:=add(i,add(n,1))
    let shift:=mul(sub(15,n),8)
    let k:=or(shl(shift,shr(add(128,shift),v)),0x00202020202020202020202020202020)
    mstore(0,k)
    let h:=keccak256(0,32)
    let idx:=mod(h,317)
    for {} 1 {} {
     let entry:=shr(232,mload(add(add(filter,32),mul(idx,3))))
     if iszero(entry){break}
     if eq(shr(8,entry),shr(240,h)){mask:=or(mask,and(entry,255)) break}
     idx:=mod(add(idx,1),317)
    }
   }
   found:=iszero(iszero(and(mask,1)))
   if and(eq(and(mask,3),2),iszero(and(mask,4))){found:=0}
   if and(eq(and(mask,10),10),iszero(and(mask,4))){found:=0}
   if and(eq(and(mask,18),18),iszero(and(mask,4))){found:=0}
   if eq(and(mask,96),96){found:=1}
  }
 }
 function knowledge36(uint32 thread,bytes calldata a) private returns(bytes memory out){
  if(!possible36(a))return out;
  (uint flags,uint best,uint score,uint other,uint next)=classify36(a);
  if(flags&8!=0&&flags&2!=0&&best!=50){uint intent=self36(a); if(intent!=0){best=intent;score=80;other=0;next=0;}}
  if(flags==0)return out;
  if(flags&128!=0){delete previous36[msg.sender][thread];return out;}
  uint dom=flags&15;
  bool follow;
  if(dom==0){
    if(flags&16==0&&flags&32==0)return out;
    uint prev=previous36[msg.sender][thread];
    if(prev==0)return out;
    if(flags&32!=0){
      follow=true;best=prev;
    }else{
      if(!has36(a))return out;
      if(prev<=19)best=2;
      else if(prev>=41&&prev<=48)best=42;
      else return out;
    }
  }else if(score<8){return out;}
  if(best==0)return out;
  if(!follow)previous36[msg.sender][thread]=uint8(best);
  (bytes memory main,bytes memory detail)=fact36(best);
  if(follow){
    uint linked=best==1?2:best==2?3:best==3?4:best==20?21:best==41?43:best==43?44:best==44?45:best==13?14:best==19?20:best==21?22:0;
    if(linked==0)return bytes.concat(detail,hex"2e");
    previous36[msg.sender][thread]=uint8(linked);
    (main,detail)=fact36(linked);
    return bytes.concat(main,hex"2e20",detail,hex"2e");
  }
  if(flags&64!=0&&best!=4&&best!=42&&best!=27&&best!=47){
    return bytes("I can explain the technology, but I cannot read a live market price or network status.");
  }
  if((best==2&&other==4)||(best==4&&other==2)||(best==3&&other==4)||(best==4&&other==3)){
   (bytes memory second,)=fact36(other);
   return bytes.concat(main,hex"2e20",second,hex"2e");
  }
  return bytes.concat(main,hex"2e20",detail,hex"2e");
 }
 function self36(bytes calldata a) private pure returns(uint intent){
  for(uint i;i<a.length;){
   uint n=uint8(a[i++]);
   bytes15 w=bytes15(a[i:i+n])|bytes15(0x202020202020202020202020202020);
   if(w==bytes15("you            ")||w==bytes15("yourself       ")||w==bytes15("casper         ")||w==bytes15("casp           "))intent=51;
   if(w==bytes15("weight         ")||w==bytes15("weights        "))return 50;
   i+=n;
  }
 }
 function has36(bytes calldata a) private pure returns(bool){
  for(uint i;i<a.length;){
   uint n=uint8(a[i++]);
   bytes15 w=bytes15(a[i:i+n])|bytes15(0x202020202020202020202020202020);
   if(w==bytes15("founder        ")||w==bytes15("founded        ")||w==bytes15("created        ")||w==bytes15("invented       ")||w==bytes15("started        ")||w==bytes15("built          "))return true;
   i+=n;
  }
  return false;
 }

 function turn(uint32 thread,bytes calldata a,bytes calldata proof) private returns(bytes memory){
    bytes memory retrieved=knowledge36(thread,a);
    if(retrieved.length!=0)return bytes.concat(hex"40",bytes2(uint16(retrieved.length)),retrieved);
    (uint m,bool probe)=voiceRoute(a);
    Context memory z=chats[msg.sender][thread];
    uint y;
    uint prev=z.voice;
    uint style=z.topic>>6;
    z.topic&=63;
    if(m==512){
       m=0;y=classify(a);
       if(y==1&&!isTask(a)){m=wider(a);if(m==0)m=31;}
       else if(y==0)m=31;else if(y==11)m=1;
    }else if(m==0||m>=256||m==23||m==31){
       uint k=probe?wider(a):0;
       if(k!=0)m=k;
       else if(m>=256){
           m-=256;
           if(m==28||m==26||m==3||m==23)m=31;
       }
       if(m==0){
          y=classify(a);
          if(y==5)m=12;
          if(y==8)m=21;
          if(y==9)m=31;
          if(y==11)m=1;
          if(y==20)m=22;
          if(y==12&&prev!=0)m=23;
          if(y==0)m=31;
          if(y==1&&!isTask(a))m=31;
          if(y==6||y==7||y==10||y==14||y==21) {
             if(!evidence(a,y))m=31;
          }
       }
    }
    if(m==23&&prev==0&&z.topic!=0){m=0;y=12;}
    if(m!=0){
       if(m==23&&prev!=0)m=prev;
       style=prev==m?(style+1)%4:(m>=32?a.length%4:0);
       z.topic|=uint8(style<<6);
       z.voice=uint8(m);
       bool greet=m==12||m==13||m==18||m==19||m==21||m==22||m==24||m==30;
       bytes memory response=language(m,style,greet?z.nick:bytes15(0));
       chats[msg.sender][thread]=z;
       return bytes.concat(bytes1(uint8(m<=31?32+m:64)),bytes2(uint16(response.length)),response);
    }
    bool dropVoice=prev!=0&&((y>=1&&y<=4)||(y>=13&&y<=19)||y==21);
    if(dropVoice)z.voice=0;
    uint cond=y;bytes15 value;bytes memory text;
    if(y==1){
        text=legacy(a,proof);
        if(text.length==0)cond=31;
        else if(text.length<=15) {
            value=field(text,0);
            if(text.length<15)value=bytes15(uint120(value) & (type(uint120).max<<((15-text.length)*8)));
            z.answer=value;
        }
    }else if(y>=2&&y<=4){
        value=specialist(a,y);
        if(value==0)cond=31;
        else z.answer=value;
    }else if(y==6)z.nick=lastWord(a);
    else if(y==7&&z.nick==0)cond=22;
    else if(y==10){value=z.answer;if(value==0)cond=23;}
    else if(y==12&&z.topic!=0)cond=z.topic+11;
    else if(y>=13&&y<=19)z.topic=uint8(y);
    else if(y==21)z=Context(0,0,0,0);
    if(cond!=1)text=generate(cond,z.nick,value);
    if(z.voice!=0)z.topic|=uint8(style<<6);
    if(dropVoice||(y>=1&&y<=4&&value!=0)||y==6||(y>=13&&y<=19)||y==21)chats[msg.sender][thread]=z;
    return bytes.concat(bytes1(uint8(y)),bytes2(uint16(text.length)),text);
 }
 fallback(bytes calldata a) external returns(bytes memory out){
    uint n=uint8(a[0]);require(n>0&&n<=32);uint j=1;
    for(uint i;i<n;++i){
        uint32 id=uint32(bytes4(a[j:j+4]));j+=4;
        uint l=uint16(bytes2(a[j:j+2]));j+=2;require(l>0);
        bytes calldata q=a[j:j+l];j+=l;
        uint b=uint16(bytes2(a[j:j+2]));j+=2;
        out=bytes.concat(out,turn(id,q,a[j:j+b]));j+=b;
    }
    require(j==a.length);
    assembly("memory-safe"){log0(add(out,32),mload(out))}
 }
}
