// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

interface Dense {
    function project(uint i,uint rows,bytes calldata x,bytes calldata y)
        external view returns(int[] memory lo,int[] memory hi);
}

interface Reader { function embedding(uint id) external view returns(bytes memory); }

interface Vector {
    function rms(uint i,bytes32[6] calldata proof,bytes calldata w,bytes calldata x) external view returns(int[] memory);
    function residual(bytes calldata x) external pure returns(int[] memory);
    function rotate(bytes calldata x) external pure returns(int[] memory);
    function gate(bytes calldata x) external pure returns(int[] memory);
    function attention(bytes calldata x) external pure returns(int[] memory);
}

/// Local research fixture. Fixed addresses require preloaded state.
/// Only generate() authenticates the whole model and runs the complete loop.
contract Hybrid {
    Reader constant reader=Reader(address(131));
    Vector constant vector=Vector(address(129));
    bytes32 immutable catalog;
    uint constant NORM = 0x3020000;
    uint constant ROPE = 0x3030000;
    uint constant PLAN = 0x3040000;
    Dense constant dense=Dense(address(128));
    struct Pair { bytes a; bytes b; }
    // For local preloaded state only. The host verifies all four program digests.
    constructor(bytes32 expected) {catalog=expected;}

    function page(uint a,uint skip,uint size) private view returns(bytes memory b) {
        b=new bytes(size);
        assembly ("memory-safe") {
            if lt(extcodesize(a),add(add(skip,1),size)) {revert(0,0)}
            extcodecopy(a,add(b,32),add(skip,1),size)
        }
    }

    function embedding(uint id) private view returns(bytes memory x) {
        bytes memory data=reader.embedding(id);
        require(data.length==3072);
        x=new bytes(18432+32);
        assembly ("memory-safe") {
            mstore(x,18432)
            let p:=add(data,32)
            let end:=add(p,3072)
            let dst:=add(x,32)
            for {} lt(p,end) {p:=add(p,2)} {
                let b:=shr(240,mload(p))
                let e:=and(shr(7,b),255)
                // BF16 mantissa includes the hidden bit. Zero shifts out.
                let w:=shl(sub(e,70),or(128,and(b,127)))
                if and(lt(e,70),iszero(iszero(e))) {
                    let d:=sub(70,e)
                    let a:=or(128,and(b,127))
                    let q:=shr(d,a)
                    let rem:=sub(a,shl(d,q))
                    let half:=shl(sub(d,1),1)
                    w:=add(q,or(gt(rem,half),and(q,eq(rem,half))))
                }
                if and(b,32768) {w:=sub(0,w)}
                mstore(dst,shl(160,w))
                dst:=add(dst,12)
            }
        }
    }

    // Contract-side round to nearest, ties to even. Match the v20 binary64
    // conversion followed by binary32, then encode signed 96-bit Q64.
    function pack(int[] memory a,uint shift) private pure returns(bytes memory out) {
        out=new bytes(a.length*12+32);
        assembly ("memory-safe") {
            function top(t) -> n {
                if shr(128,t) {n:=128 t:=shr(128,t)}
                if shr(64,t) {n:=add(n,64) t:=shr(64,t)}
                if shr(32,t) {n:=add(n,32) t:=shr(32,t)}
                if shr(16,t) {n:=add(n,16) t:=shr(16,t)}
                if shr(8,t) {n:=add(n,8) t:=shr(8,t)}
                if shr(4,t) {n:=add(n,4) t:=shr(4,t)}
                if shr(2,t) {n:=add(n,2) t:=shr(2,t)}
                n:=add(n,shr(1,t))
            }
            function round(t,d) -> y {
                let q:=shr(d,t)
                let half:=shl(sub(d,1),1)
                let rem:=sub(t,shl(d,q))
                y:=shl(d,add(q,or(gt(rem,half),and(eq(rem,half),q))))
            }
            mstore(out,mul(mload(a),12))
            let dst:=add(out,32)
            let end:=add(dst,mload(out))
            let p:=add(a,32)
            for {} lt(dst,end) {dst:=add(dst,12)} {
                let t:=mload(p)
                p:=add(p,32)
                let neg:=slt(t,0)
                if neg {t:=sub(0,t)}
                let n:=top(t)
                if gt(n,52) {
                    t:=round(t,sub(n,52))
                    n:=add(n,shr(add(n,1),t))
                }
                if gt(n,23) {t:=round(t,sub(n,23))}
                let mag:=shr(shift,t)
                if or(iszero(eq(shl(shift,mag),t)),shr(95,mag)) {revert(0,0)}
                if neg {mag:=sub(0,mag)}
                mstore(dst,shl(160,mag))
            }
        }
    }

    function normalize(uint i,bytes memory x) private view returns(bytes memory) {
        bytes32[6] memory path;
        assembly ("memory-safe") {extcodecopy(add(NORM,i),path,1,192)}
        return pack(vector.rms(i,path,page(NORM+i,192,18432),x),0);
    }

    function project(uint i,uint rows,Pair memory x) private view returns(Pair memory z) {
        (int[] memory a,int[] memory b)=dense.project(i,rows,x.a,x.b);
        z.a=pack(a,45);
        if(b.length!=0) z.b=pack(b,45);
    }

    function copy(bytes memory dst,uint at,bytes memory src,uint from,uint size) private pure {
        require(at+size<=dst.length && from+size<=src.length);
        assembly ("memory-safe") {mcopy(add(add(dst,32),at),add(add(src,32),from),size)}
    }

    // One KV page per position and layer. The fixture exposes these as ephemeral code.
    uint constant CACHE=0x7000000;
    function verifyPrefix(uint prior,bytes32 expected) private view {
        bytes32 root;
        for(uint i;i<prior*28;i++) {
            uint a=CACHE+i;
            assembly ("memory-safe") {
                if iszero(eq(extcodesize(a),12289)) {revert(0,0)}
                mstore(0,root)
                mstore(32,extcodehash(a))
                root:=keccak256(0,64)
            }
        }
        require(root==expected,"prefix");
    }

    // The host captures logs from the simulation only. The returned digest binds
    // the STOP byte and the complete KV payload for each page in canonical order.
    function publish(bytes[28] memory history,bytes32 root) private returns(bytes32) {
        bytes memory buf=new bytes(344064);
        bytes memory scratch=new bytes(12289);
        for(uint t;t<history[0].length/12288;t++){
            for(uint i;i<28;i++){
                copy(scratch,1,history[i],t*12288,12288);
                copy(buf,i*12288,scratch,1,12288);
                assembly ("memory-safe") {
                    mstore(0,root)
                    mstore(32,keccak256(add(scratch,32),12289))
                    root:=keccak256(0,64)
                }
            }
            assembly ("memory-safe") {log1(add(buf,32),344064,root)}
        }
        return root;
    }

    function attend(bytes memory rotated,bytes memory history,uint prior,uint index) private view returns(bytes memory out) {
        out=new bytes(24576);
        uint n=prior+history.length/12288;
        bytes memory head=new bytes(3072+n*1536);
        for(uint g;g<8;g++){
            copy(head,0,rotated,g*3072,3072);
            for(uint t;t<prior;t++){
                uint a=CACHE+t*28+index;
                uint off=1+g*768;
                assembly ("memory-safe") {
                    let dst:=add(add(head,3104),mul(t,768))
                    extcodecopy(a,dst,off,768)
                    extcodecopy(a,add(dst,mul(n,768)),add(6144,off),768)
                }
            }
            for(uint t=prior;t<n;t++){
                uint off=(t-prior)*12288+g*768;
                copy(head,3072+t*768,history,off,768);
                copy(head,3072+(n+t)*768,history,off+6144,768);
            }
            uint mark;
            assembly ("memory-safe") {mark:=mload(64)}
            copy(out,g*3072,pack(vector.attention(head),0),0,3072);
            assembly ("memory-safe") {mstore(64,mark)}
        }
    }

    function feed(bytes memory gate,bytes memory up) private view returns(bytes memory out) {
        out=new bytes(61440);
        bytes memory pair=new bytes(24576);
        for(uint i;i<61440;i+=12288){
            copy(pair,0,gate,i,12288);
            copy(pair,12288,up,i,12288);
            copy(out,i,pack(vector.gate(pair),0),0,12288);
        }
    }

    function choose(uint first,bytes memory hidden) external view returns(uint id,bytes32 digest){
        require(msg.sender==address(this));
        bytes memory scores=project(first,64256,Pair(normalize(56,hidden),"")).a;
        digest=sha256(scores);
        assembly ("memory-safe") {
            let p:=add(scores,32)
            let best:=sar(160,mload(p))
            for {let j:=12} lt(j,mload(scores)) {j:=add(j,12)} {
                let s:=sar(160,mload(add(p,j)))
                if sgt(s,best) {id:=div(j,12) best:=s}
            }
        }
    }

    function entry(bytes memory plan,uint i) private pure returns(bytes32 word) {
        assembly ("memory-safe") {word:=mload(add(add(plan,32),mul(i,32)))}
    }

    function norms(uint i,Pair memory x) private view returns(Pair memory z){
        z.a=normalize(i,x.a);
        if(x.b.length!=0) z.b=normalize(i,x.b);
    }
    function plus(Pair memory x,Pair memory y) private view returns(Pair memory z){
        z.a=pack(vector.residual(bytes.concat(x.a,y.a)),0);
        if(x.b.length!=0) z.b=pack(vector.residual(bytes.concat(x.b,y.b)),0);
    }
    function one(bytes memory q,bytes memory k,bytes memory v,bytes memory past,bytes32 ropeHash,uint prior,uint index)
        private view returns(bytes memory att,bytes memory kv)
    {
        uint pos=prior+past.length/12288;
        bytes memory slab=page(ROPE+pos/15,0,23040);
        require(sha256(slab)==ropeHash,"position");
        bytes memory coeff=new bytes(1536);
        copy(coeff,0,slab,(pos%15)*1536,1536);
        bytes memory rotated=pack(vector.rotate(bytes.concat(q,k,coeff)),0);
        kv=new bytes(12288);
        copy(kv,0,rotated,24576,6144);
        copy(kv,6144,v,0,6144);
        att=attend(rotated,bytes.concat(past,kv),prior,index);
    }
    function layer(uint i,Pair memory x,bytes calldata past,uint prior,bytes32 ropeA,bytes32 ropeB)
        external view returns(Pair memory hidden,Pair memory kv)
    {
        require(msg.sender==address(this));
        uint[7] memory m;
        assembly ("memory-safe") {extcodecopy(PLAN,m,add(1,mul(224,i)),224)}
        Pair memory z=norms(2*i,x);
        Pair memory q=project(m[0],2048,z);
        Pair memory k=project(m[1],512,z);
        Pair memory v=project(m[2],512,z);
        Pair memory att;
        (att.a,kv.a)=one(q.a,k.a,v.a,past,ropeA,prior,i);
        // B sees A, never the reverse. Generated positions are always single.
        if(x.b.length!=0) (att.b,kv.b)=one(q.b,k.b,v.b,bytes.concat(past,kv.a),ropeB,prior,i);
        x=plus(x,project(m[3],1536,att));
        z=norms(2*i+1,x);
        Pair memory gate=project(m[4],5120,z);
        Pair memory up=project(m[5],5120,z);
        Pair memory ff;
        ff.a=feed(gate.a,up.a);
        if(x.b.length!=0) ff.b=feed(gate.b,up.b);
        hidden=plus(x,project(m[6],1536,ff));
    }

    function update(bytes memory x,bytes memory h,bytes memory y,bytes memory kv)
        private pure returns(bytes32 digest)
    {
        require(kv.length==12288 && y.length==18432);
        digest=sha256(bytes.concat(y,kv));
        copy(x,0,y,0,18432);
        // h was allocated for all steps. Only expose complete positions.
        assembly ("memory-safe") {
            let n:=mload(h)
            mcopy(add(add(h,32),n),add(kv,32),12288)
            mstore(h,add(n,12288))
        }
    }

    function layers(Pair memory x,bytes[28] memory history,bytes32 states,uint prior,bytes32 ropeA,bytes32 ropeB)
        private view returns(bytes32) {
        bytes32[28] memory deferred;
        bool duo=x.b.length!=0;
        for(uint i;i<28;i++){
                bytes memory h=history[i];
                uint mark;
                assembly ("memory-safe") {mark:=mload(64)}
                (Pair memory y,Pair memory kv)=this.layer(i,x,h,prior,ropeA,ropeB);
                states=sha256(abi.encode(states,update(x.a,h,y.a,kv.a)));
                if(duo) deferred[i]=update(x.b,h,y.b,kv.b);
                assembly ("memory-safe") {mstore(64,mark)}
            }
            if(duo) for(uint i;i<28;i++) states=sha256(abi.encode(states,deferred[i]));
        return states;
    }

    // count=0 means prefill only. Digests of states and logits are diagnostics.
    function generate(uint prior,bytes32 expected,bytes32 prevState,bytes32 prevLogits,uint[] calldata ids,uint count)
        external returns(uint[] memory tokens,bytes32 states,bytes32 logits,uint used,uint last,bytes32 root)
    {
        uint start=gasleft();
        require(ids.length>0 && ids.length<=32 && prior<8192 && count<=32,"length");
        uint steps=ids.length+(count==0?0:count-1);
        require(steps<=32 && prior+steps<=8192,"context");
        for(uint t;t<ids.length;t++) require(ids[t]<64256,"token");
        verifyPrefix(prior,expected);
        states=prevState;
        logits=prevLogits;
        bytes memory plan=page(PLAN,0,744*32);
        require(sha256(plan)==catalog,"catalog");
        tokens=new uint[](count);
        bytes[28] memory history;

        for(uint i;i<28;i++){
            bytes memory h=new bytes(steps*12288);
            assembly ("memory-safe") {mstore(h,0)}
            history[i]=h;
        }
        for(uint t;t<steps;){
            uint tick=gasleft();
            uint id=t<ids.length?ids[t]:tokens[t-ids.length];
            bool duo=t+1<ids.length;
            Pair memory x;
            x.a=embedding(id);
            if(duo) x.b=embedding(ids[t+1]);
            states=layers(x,history,states,prior,entry(plan,197+(prior+t)/15),
                duo?entry(plan,197+(prior+t+1)/15):bytes32(0));
            t+=duo?2:1;
            if(count!=0 && t>=ids.length){
                (uint next,bytes32 scores)=this.choose(uint(entry(plan,196)),duo?x.b:x.a);
                logits=sha256(abi.encode(logits,scores));
                tokens[t-ids.length]=next;
                if(next==64019 || next==1){
                    uint length=t-ids.length+1;
                    assembly ("memory-safe") {mstore(tokens,length)}
                    last=tick-gasleft();
                    break;
                }
            }
            last=tick-gasleft();
        }
        root=publish(history,expected);
        used=start-gasleft();
    }
}
