"""Assemble an EVM strip for the exact v30 Span runtime. No new opcodes."""
from pathlib import Path
import json,hashlib
root=Path(__file__).resolve().parent
source='eb43493115595fab9369541f075440ec2ed278ac5fb6f7505b854bbcd82c495d'
def digest(data):return hashlib.sha256(data).hexdigest()
def assemble():
    raw=bytearray.fromhex(json.loads((root.parent/'v30/out/Span.sol/Span.json').read_text())['deployedBytecode']['object'][2:])
    assert digest(raw)==source
    start,stop=0xa5f,0x17ec
    assert raw[start]==raw[stop]==raw[0x869]==0x5b
    code=bytearray()
    def emit(*ops):code.extend(ops)
    def push(v):
        if v<256:emit(0x60,v)
        else:emit(0x61,v>>8,v&255)
    def dup(d):
        assert 1<=d<=16
        emit(0x7f+d)
    ADD,MUL,EQ,AND,SHL,SHR,POP,LOAD,STORE,JUMP,JUMPI,DEST=1,2,20,22,27,28,80,81,82,86,87,91
    # Entry top first: input cursor, width, packed cursor, ..., rows at depth 10.
    # Hold the narrow-group flag, destination, mask, and eight inputs on stack.
    emit(DEST);dup(10);push(255);emit(AND);push(8);emit(EQ)
    push(160);emit(LOAD);push(5);emit(SHL);push(224);emit(LOAD,ADD);push(32);emit(ADD)
    push(65504)
    for k in range(8):
        dup(4+k)
        if k:push(k*32);emit(ADD)
        emit(LOAD)
    for j in range(0,32,2):
        dup(14)
        if j:push(11*j);emit(ADD)
        emit(LOAD)
        for b in range(2):
            dup(11)
            if j+b:push((j+b)*32);emit(ADD)
            emit(0x80,LOAD)
            # Top first: accumulator, destination, packed word, a7 ... a0, mask.
            for k in range(8):
                dup(12);dup(4);push(240-11*(8*b+k));emit(SHR,AND,LOAD)
                dup(12-k);emit(MUL,ADD)
            emit(0x90,STORE)
        emit(POP)
        if j==6:
            dup(11);fixup=len(code)+1;push(65535);emit(JUMPI)
            wide=len(code)
    tail=len(code)
    code[fixup:fixup+2]=(start+tail).to_bytes(2,'big')
    emit(DEST,*([POP]*11))
    push(256);emit(ADD,0x91);dup(10);push(255);emit(AND);push(11);emit(MUL,ADD,0x91)
    push(0x869);emit(JUMP)
    assert len(code)<=stop-start
    raw[start:stop]=code.ljust(stop-start,b'\xfe')
    def cost(data):
        pc=gas=0
        while pc<len(data):
            op=data[pc]
            pc+=1+max(0,op-95) if op in (96,97) else 1
            gas+={DEST:1,MUL:5,POP:2,JUMP:8,JUMPI:10}.get(op,3)
        assert pc==len(data)
        return gas
    # Unchanged guard at 0x869 through the branch to this strip.
    guard=cost(raw[0x869:0x879])
    small=guard+cost(code[:wide])+cost(code[tail:])
    big=guard+cost(code)
    return bytes(raw),dict(sha256=digest(raw),narrow=small,wide=big,strip_bytes=len(code),runtime_bytes=len(raw))
if __name__=='__main__':print(assemble()[1])
