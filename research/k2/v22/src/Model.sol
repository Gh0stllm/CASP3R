// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

interface Vector {
    function rms(uint i,bytes32[6] calldata proof,bytes calldata w,bytes calldata x) external view returns(int[] memory);
    function residual(bytes calldata x) external pure returns(int[] memory);
    function rotate(bytes calldata x) external pure returns(int[] memory);
    function gate(bytes calldata x) external pure returns(int[] memory);
    function attention(bytes calldata x) external pure returns(int[] memory);
}

/// Local research fixture. Fixed addresses require preloaded state.
/// Only generate() authenticates the whole model and runs the complete loop.
contract Model {
    Vector immutable vector;
    bytes32 immutable catalog;
    uint constant EMB = 0x3000000;
    uint constant BUCKET = 0x3010000;
    uint constant NORM = 0x3020000;
    uint constant ROPE = 0x3030000;
    uint constant PLAN = 0x3040000;
    bytes32 constant TILES = 0xfc9d927638820eb16f48b5c25c15e044ac43453818c4b7893ad71d21be6d694c;

    constructor(Vector v, bytes32 expected) {
        require(sha256(address(v).code)==0x1c1e5b5c1132c50fb8798474f068be76a8c6c83f37507c9dcd0e78e270dd6d9e);
        vector=v;
        catalog=expected;
    }

    // Separate frame releases the ten MB hash list before processing positions.
    function verifyTiles() external view {
        bytes memory all=new bytes(320640*32);
        assembly ("memory-safe") {
            let p:=add(all,32)
            for {let j:=0} lt(j,320640) {j:=add(j,1)} {
                mstore(p,extcodehash(add(0x1000000,j)))
                p:=add(p,32)
            }
        }
        require(sha256(all)==TILES,"tiles");
    }

    function page(uint a,uint skip,uint size) private view returns(bytes memory b) {
        b=new bytes(size);
        assembly ("memory-safe") {
            if lt(extcodesize(a),add(add(skip,1),size)) {revert(0,0)}
            extcodecopy(a,add(b,32),add(skip,1),size)
        }
    }

    function embedding(uint id,bytes32 root) private view returns(bytes memory x) {
        uint chunk=id/7;
        bytes memory bucket=page(BUCKET+chunk/128,0,4096);
        require(sha256(bucket)==root,"bucket");
        bytes32 expected;
        assembly ("memory-safe") {expected:=mload(add(add(bucket,32),mul(mod(chunk,128),32)))}
        bytes memory data=page(EMB+chunk,0,21504);
        require(sha256(data)==expected,"embedding");
        x=new bytes(18432+32);
        assembly ("memory-safe") {
            mstore(x,18432)
            let p:=add(add(data,32),mul(mod(id,7),3072))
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

    // One lane. A Q64 input times a Q45 coefficient gives a Q109 sum.
    // Even 5120 products of 96- and 48-bit magnitudes fit a signed EVM word.
    function project(uint first,uint rows,bytes memory x) private view returns(bytes memory) {
        uint width=x.length/12;
        int[] memory input=new int[](width);
        int[] memory sums=new int[](rows);
        bytes memory scratch=new bytes(512);
        assembly ("memory-safe") {
            let end:=add(add(input,32),shl(5,width))
            let src:=add(x,32)
            for {let p:=add(input,32)} lt(p,end) {p:=add(p,32)} {
                mstore(p,sar(160,mload(src)))
                src:=add(src,12)
            }
            let finish:=add(add(sums,32),shl(5,rows))
            let tmp:=add(scratch,32)
            let tile:=add(0x1000000,first)
            for {let dst:=add(sums,32)} lt(dst,finish) {dst:=add(dst,512)} {
                for {let p:=add(input,32)} lt(p,end) {p:=add(p,6144)} {
                    let size:=sub(end,p)
                    if gt(size,6144) {size:=6144}
                    if iszero(staticcall(gas(),tile,p,size,tmp,512)) {revert(0,0)}
                    if iszero(eq(returndatasize(),512)) {revert(0,0)}
                    tile:=add(tile,1)
                    for {let j:=0} lt(j,512) {j:=add(j,32)} {
                        let s:=add(dst,j)
                        mstore(s,add(mload(s),mload(add(tmp,j))))
                    }
                }
            }
        }
        return pack(sums,45);
    }

    function copy(bytes memory dst,uint at,bytes memory src,uint from,uint size) private pure {
        require(at+size<=dst.length && from+size<=src.length);
        assembly ("memory-safe") {mcopy(add(add(dst,32),at),add(add(src,32),from),size)}
    }

    function attend(bytes memory rotated,bytes memory history) private view returns(bytes memory out) {
        out=new bytes(24576);
        uint n=history.length/12288;
        bytes memory head=new bytes(3072+n*1536);
        for(uint g;g<8;g++){
            copy(head,0,rotated,g*3072,3072);
            for(uint t;t<n;t++){
                uint off=t*12288+g*768;
                copy(head,3072+t*768,history,off,768);
                copy(head,3072+(n+t)*768,history,off+6144,768);
            }
            copy(out,g*3072,pack(vector.attention(head),0),0,3072);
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

    // Isolate transient buffers per layer. The parent holds the growing KV cache.
    function layer(uint i,bytes memory x,bytes calldata past,bytes32 ropeHash)
        external view returns(bytes memory hidden,bytes memory current)
    {
        require(msg.sender==address(this));
        uint[7] memory m;
        assembly ("memory-safe") {extcodecopy(PLAN,m,add(1,mul(224,i)),224)}
        bytes memory z=normalize(2*i,x);
        bytes memory coeff=page(ROPE+past.length/12288,0,1536);
        require(sha256(coeff)==ropeHash,"position");
        bytes memory rotated=pack(vector.rotate(bytes.concat(
            project(m[0],2048,z),project(m[1],512,z),coeff)),0);
        current=new bytes(12288);
        copy(current,0,rotated,24576,6144);
        copy(current,6144,project(m[2],512,z),0,6144);
        bytes memory att=attend(rotated,bytes.concat(past,current));
        x=pack(vector.residual(bytes.concat(x,project(m[3],1536,att))),0);
        z=normalize(2*i+1,x);
        bytes memory ff=feed(project(m[4],5120,z),project(m[5],5120,z));
        hidden=pack(vector.residual(bytes.concat(x,project(m[6],1536,ff))),0);
    }

    function choose(uint first,bytes memory hidden) external view returns(uint id,bytes32 digest){
        require(msg.sender==address(this));
        bytes memory scores=project(first,64256,normalize(56,hidden));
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

    function generate(uint[] calldata ids,uint count)
        external view returns(uint[] memory tokens,bytes32 states,bytes32 logits,uint used,uint last)
    {
        uint start=gasleft();
        require(ids.length>0 && count>0 && ids.length+count<=33,"length");
        for(uint t;t<ids.length;t++) require(ids[t]<64256,"token");
        uint steps=ids.length+count-1;
        bytes memory plan=page(PLAN,0,301*32);
        require(sha256(plan)==catalog,"catalog");
        this.verifyTiles();
        tokens=new uint[](count);
        bytes[28] memory history;
        for(uint i;i<28;i++){
            bytes memory h=new bytes(steps*12288);
            assembly ("memory-safe") {mstore(h,0)}
            history[i]=h;
        }
        for(uint t;t<steps;t++){
            uint tick=gasleft();
            uint id=t<ids.length?ids[t]:tokens[t-ids.length];
            bytes memory x=embedding(id,entry(plan,229+id/896));
            for(uint i;i<28;i++){
                bytes memory h=history[i];
                uint mark;
                assembly ("memory-safe") {mark:=mload(64)}
                (bytes memory y,bytes memory kv)=this.layer(i,x,h,entry(plan,197+t));
                require(kv.length==12288 && y.length==18432);
                states=sha256(abi.encode(states,sha256(bytes.concat(y,kv))));
                copy(x,0,y,0,18432);
                // Capacity allocated once above. Only expose completed positions.
                assembly ("memory-safe") {
                    let n:=mload(h)
                    mcopy(add(add(h,32),n),add(kv,32),12288)
                    mstore(h,add(n,12288))
                    // Neither y nor kv escapes the iteration.
                    mstore(64,mark)
                }
            }
            if(t+1>=ids.length){
                (uint next,bytes32 scores)=this.choose(uint(entry(plan,196)),x);
                logits=sha256(abi.encode(logits,scores));
                tokens[t+1-ids.length]=next;
            }
            last=tick-gasleft();
        }
        used=start-gasleft();
    }
}
