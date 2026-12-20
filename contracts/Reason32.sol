// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract Reason32 {
 fallback() external {
  assembly {
   function fail() { revert(0,0) }
   function take(i) -> b { b:=byte(0,calldataload(i)) }
   function lookup(k) -> r {
    mstore(0,or(k,shl(128,3)))
    let z:=keccak256(0,32)
    let b:=and(z,127)
    let shift:=0
    switch shr(5,b)
    case 0 {shift:=0x011b0300070300070012070501010a0001040001010005010b00000200010a04}
    case 1 {shift:=0x000011020304080701000b000207030606000702040801000003010602000a01}
    case 2 {shift:=0x0101010109050b0a000202000a0a050f0201070702000e000109030102070000}
    default {shift:=0x020a050306000b030010121a08030f060000120000090700000d00060115010f}
    let h:=mod(add(shr(7,z),byte(and(b,31),shift)),765)
    extcodecopy(0x1ff61279e8a415718e3ccf8d4aeaf0b976c6d6b6,0,add(1,shl(5,h)),32)
    r:=mload(0)
    if iszero(eq(shr(128,r),k)) {r:=0}
   }
   function addPlanes(v) -> a {
    let m:=0x03030303030303030303030303030303
    a:=add(or(shl(128,and(v,m)),and(shr(4,v),m)),or(shl(128,and(shr(2,v),m)),and(shr(6,v),m)))
   }
   function clause(i,dst) -> pos,question,n {
    let h:=take(i)
    question:=shr(7,h)
    n:=and(h,127)
    if or(iszero(n),gt(n,32)) {fail()}
    pos:=add(i,1)
    let score:=0
    let count:=0
    let baseline:=0
    let bad:=0
    mstore(add(dst,32),0)
    mstore(add(dst,64),0)
    for {let j:=0} lt(j,n) {j:=add(j,1)} {
     let v:=calldataload(pos)
     let l:=byte(0,v)
     if or(iszero(l),gt(l,15)) {fail()}
     pos:=add(pos,add(1,l))
     let shift:=shl(3,sub(15,l))
     let original:=shl(shift,shr(add(128,shift),v))
     let k:=or(original,0x00202020202020202020202020202020)
     let row:=lookup(k)
     switch row
     case 0 {
      if lt(byte(1,v),91) {
       count:=add(count,1)
       if lt(count,3) { mstore(add(dst,shl(5,count)),original) }
      }
     }
     default {
      switch and(row,0xffffffffffffffffffffffffffffffff)
      case 0 {bad:=1}
      case 1 {}
      default {
       score:=add(score,addPlanes(row))
       baseline:=add(baseline,2)
      }
     }
    }
    let label:=0
    let hi:=0x8080808080808080808080808080808080808080808080808080000000000000
    let sel:=and(score,hi)
    if iszero(sel) {
     let v:=or(score,hi)
     let stride:=0x0101010101010101010101010101010101010101010101010101000000000000
     let val:=0
     if and(hi,sub(v,add(val,0x4040404040404040404040404040404040404040404040404040000000000000))) { val:=add(val,0x4040404040404040404040404040404040404040404040404040000000000000) }
     if and(hi,sub(v,add(val,0x2020202020202020202020202020202020202020202020202020000000000000))) { val:=add(val,0x2020202020202020202020202020202020202020202020202020000000000000) }
     if and(hi,sub(v,add(val,0x1010101010101010101010101010101010101010101010101010000000000000))) { val:=add(val,0x1010101010101010101010101010101010101010101010101010000000000000) }
     if and(hi,sub(v,add(val,0x0808080808080808080808080808080808080808080808080808000000000000))) { val:=add(val,0x0808080808080808080808080808080808080808080808080808000000000000) }
     if and(hi,sub(v,add(val,0x0404040404040404040404040404040404040404040404040404000000000000))) { val:=add(val,0x0404040404040404040404040404040404040404040404040404000000000000) }
     if and(hi,sub(v,add(val,0x0202020202020202020202020202020202020202020202020202000000000000))) { val:=add(val,0x0202020202020202020202020202020202020202020202020202000000000000) }
     if and(hi,sub(v,add(val,0x0101010101010101010101010101010101010101010101010101000000000000))) { val:=add(val,0x0101010101010101010101010101010101010101010101010101000000000000) }

     if gt(val,mul(baseline,stride)) {sel:=and(hi,sub(v,val))}
    }
    if and(iszero(iszero(sel)),iszero(and(sel,sub(sel,1)))) {
     label:=byte(0,mul(shr(7,sel),0x201f1e1d1c1b1a191817161514131211100f0e0d0c0b0a090807060504030201))
    }
    if or(or(bad,iszero(label)),or(gt(count,2),or(eq(count,1),and(iszero(question),iszero(count))))) {label:=0}
    mstore(dst,label)
   }
   // Names at 0x800, reachability at 0xc00, ordering at 0x1000.
   function idx(w,n) -> j {
    for {} lt(j,n) {j:=add(j,1)} {if eq(mload(add(0x800,shl(5,j))),w) {leave}}
   }
   function insert(w,n) -> j,m {
    j:=idx(w,n) m:=n
    if eq(j,n) {
     mstore(add(0x800,shl(5,j)),w)
     mstore(add(0xc00,shl(5,j)),0)
     m:=add(n,1)
    }
   }
   function reach(j) -> r { r:=mload(add(0xc00,shl(5,j))) }
   function predict(q,end,out) -> next {
    next:=add(out,1)
    mstore8(out,0)
    let k:=sub(mload(q),1)
    let n:=0
    for {let p:=0x100} lt(p,end) {p:=add(p,96)} {
     if iszero(mload(p)) {leave}
     let delta:=xor(sub(mload(p),1),k)
     if and(iszero(eq(p,q)),lt(delta,2)) {
      let x,y
      x,n:=insert(mload(add(p,32)),n)
      y,n:=insert(mload(add(p,64)),n)
      if iszero(delta) {let t:=x x:=y y:=t}
      mstore(add(0xc00,shl(5,x)),or(reach(x),shl(y,1)))
     }
    }
    if iszero(n) {leave}
    for {let j:=0} lt(j,n) {j:=add(j,1)} {
     let mask:=shl(j,1)
     let r:=reach(j)
     if and(mask,r) {leave}
     if r {
      for {let p:=0xc00} lt(p,add(0xc00,shl(5,n))) {p:=add(p,32)} {
       let v:=mload(p)
       if and(mask,v) {mstore(p,or(v,r))}
      }
     }
    }
    if mload(add(q,32)) {
     if lt(k,2) {leave}
     let x:=idx(mload(add(q,64)),n)
     let y:=idx(mload(add(q,32)),n)
     if or(eq(x,n),eq(y,n)) {leave}
     if and(reach(x),shl(y,1)) {mstore8(out,254)}
     if and(lt(k,22),iszero(iszero(and(reach(y),shl(x,1))))) {mstore8(out,255)}
     leave
    }
    let endName:=0
    let seen:=0
    let full:=1
    for {let j:=0} lt(j,n) {j:=add(j,1)} {
     let r:=reach(j)
     let w:=mload(add(0x800,shl(5,j)))
     if iszero(r) {
      if endName {leave}
      endName:=w
     }
     let d:=0
     for {} r {r:=and(r,sub(r,1))} {d:=add(d,1)}
     if and(seen,shl(d,1)) {full:=0}
     seen:=or(seen,shl(d,1))
     mstore(add(0x1000,shl(5,d)),w)
    }
    if iszero(endName) {leave}
    if iszero(full) {n:=1}
    mstore8(out,n)
    for {} n {} {
     n:=sub(n,1)
     mstore(next,shl(128,mload(add(0x1000,shl(5,n)))))
     next:=add(next,16)
    }
   }
   let batch:=take(0)
   if or(iszero(batch),gt(batch,64)) {fail()}
   let i:=1
   let o:=0x1500
   for {} batch {batch:=sub(batch,1)} {
    let m:=take(i)
    if or(lt(m,2),gt(m,16)) {fail()}
    i:=add(i,1)
    let q:=0
    let p:=0x100
    let total:=0
    for {} m {m:=sub(m,1)} {
     let flag,n
     i,flag,n:=clause(i,p)
     total:=add(total,n)
     if flag {if q {fail()} q:=p}
     p:=add(p,96)
    }
    if or(iszero(q),gt(total,128)) {fail()}
    o:=predict(q,p,o)
   }
   if iszero(eq(i,calldatasize())) {fail()}
   log0(0x1500,sub(o,0x1500))
   return(0x1500,sub(o,0x1500))
  }
 }
}
