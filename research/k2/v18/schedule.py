"""Replace one compiler-generated block with a fixed standard EVM stack schedule."""
import hashlib
import json
from pathlib import Path

EXPECTED='cb1320be4152956e37e9acd57241f80ceb1fbfec740106d9fa39136d9cc6649f'
ENTRY=0x3f2
LIMIT=0x4d9
OUTER=0x3d8

def scheduled(code):
    if hashlib.sha256(code).hexdigest()!=EXPECTED:
        raise ValueError('Stripes runtime changed. Recheck stack and jump boundaries before scheduling.')
    # Stack top first at ENTRY and OUTER: x, p, last, start_minus_32, ...
    # x and p point to the next input and weight strip. The verified page has
    # 1..80 rows. Each input is 32 bytes and each encoded weight is 2 bytes.
    buf=bytearray()
    def op(*args):buf.extend(args)
    def push(n):
        if n<=255:op(0x60,n)
        else:op(0x61,n>>8,n&255)
    def dup(n):
        assert 1<=n<=16
        op(0x7f+n)
    ADD,MUL,LT,SHR,SAR=0x01,0x02,0x10,0x1c,0x1d
    POP,LOAD,STORE,JUMP,JUMPI,DEST=0x50,0x51,0x52,0x56,0x57,0x5b
    op(DEST)
    for j in reversed(range(8)):
        dup(8-j)
        if j:push(32*j);op(ADD)
        op(LOAD)
    dup(11)                     # last
    dup(13);push(32);op(ADD)    # z, the output pointer
    dup(12)                     # p
    # p, z, last, a0..a7, x, old_p, last, start_minus_32, ...
    loop=ENTRY+len(buf)
    op(DEST)
    dup(2);op(LOAD)             # existing partial sum
    for j in range(8):
        dup(2)
        if j:push(2*j);op(ADD)
        op(LOAD);push(240);op(SHR,LOAD);push(192);op(SAR)
        dup(6+j);op(MUL,ADD)
    dup(3);op(STORE)
    push(16);op(ADD,0x90);push(32);op(ADD,0x90)
    dup(3);dup(3);op(LT);push(loop);op(JUMPI)
    op(0x9b)                    # SWAP12, replace old_p with p
    op(*([POP]*11))
    push(256);op(ADD);push(OUTER);op(JUMP)
    assert len(buf)<=LIMIT-ENTRY and code[LIMIT]==DEST and code[OUTER]==DEST
    # Unreachable STOP padding keeps every other program counter unchanged.
    return code[:ENTRY]+bytes(buf).ljust(LIMIT-ENTRY,b'\0')+code[LIMIT:]

if __name__=='__main__':
    p=Path('out/Stripes.sol/Stripes.json')
    b=bytes.fromhex(json.loads(p.read_text())['deployedBytecode']['object'][2:])
    out=scheduled(b)
    print('0x'+out.hex())
