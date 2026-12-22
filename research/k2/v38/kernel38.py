"""Build a shared EVM loop and a scaled sparse-correction loop."""
import json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
def digest(b):return hashlib.sha256(b).hexdigest()
def assemble():
    src=root.parent/'v30/out/Span.sol/Span.json'
    raw=bytearray.fromhex(json.loads(src.read_text())['deployedBytecode']['object'][2:])
    assert digest(raw)=='eb43493115595fab9369541f075440ec2ed278ac5fb6f7505b854bbcd82c495d'
    # Bind the new matrix directory. Preserve size checks. The more
    # restrictive multiple-of-14 check runs in the projection prologue.
    old=bytes.fromhex('37ec84be684317250ea81e3a90b1709ca75a9ba1e1d53423d12cc0c6206085d4')
    new=bytes.fromhex(json.loads((root/'results/layout.json').read_text())['directory_sha256'])
    assert raw.count(old)==1 and raw[0x791:0x793]==bytes([96,7]) and len(new)==32
    raw=raw.replace(old,new)
    raw[0x792]=1
    # [65536,119800) dictionary, [131072,135168) adjustments.
    # We can use a fixed 1 KiB in between, without growing the heap.
    temp=0x1e000
    assert 119800+32<=temp and temp+1024<=131072
    start,stop=0x936,0x17ec
    ADD,MUL,DIV,MOD,LT,EQ,ISZERO,AND,SHL,SHR=1,2,4,6,16,20,21,22,27,28
    CDS,CDC,POP,LOAD,STORE,JUMP,JUMPI,DEST,MCOPY,ZERO=54,55,80,81,82,86,87,91,94,95
    code=bytearray()
    labels={}
    fix=[]
    def pc():return start+len(code)
    def emit(*ops):code.extend(ops)
    def label(k):
        assert k not in labels
        labels[k]=pc()
        emit(DEST)
    def push(v):
        n=max(1,(v.bit_length()+7)//8)
        emit(95+n,*v.to_bytes(n,'big'))
    def dup(d):
        assert 1<=d<=16
        emit(127+d)
    def swap(d):emit(143+d)
    def branch(k,op=JUMP):
        fix.append((len(code)+1,k))
        emit(97,0,0,op)
    # Enter with x, width, packed cursor, ... group at 7, input at 8, rows at 10.
    raw[0x869:0x879]=bytes([DEST,97,start>>8,start&255,JUMP]).ljust(16,b'\xfe')
    label('setup')
    # No external calls or allocator accesses occur while memory 0..1023
    # holds the 32 additional signed coefficients. Restore it before the tail.
    backup=120000
    assert 119800+32<=backup and backup+1024<=temp
    push(1024);emit(ZERO);push(backup);emit(MCOPY)
    push(1024);push(133120);emit(ZERO,MCOPY)
    push(1024);emit(CDS);push(temp);emit(CDC)
    dup(2);push(5);emit(SHL);dup(2);emit(ADD);swap(1)
    label('strip')
    # x, end, width, packed cursor. One eight-input strip.
    push(65504)
    for k in range(8):
        dup(2+k)
        if k:push(k*32);emit(ADD)
        emit(LOAD)
    for j in range(0,32,2):
        if j==8:
            dup(12);push(5120);emit(EQ);branch('short',JUMPI)
            labels['wide']=pc()
        dup(13)
        if j:push(11*j);emit(ADD)
        emit(LOAD)
        for b in range(2):
            dst=temp+(j+b)*32
            push(dst);emit(LOAD)
            # acc, word, a7...a0, mask
            for k in range(8):
                dup(11);dup(3);push(240-11*(8*b+k));emit(SHR,AND,LOAD)
                dup(11-k);emit(MUL,ADD)
            push(dst);emit(STORE)
        emit(POP)
    for r in (32,8):
        if r==8:label('short')
        emit(*([POP]*9))
        push(256);emit(ADD);swap(3);push(11*r);emit(ADD);swap(3)
        dup(2);dup(2);emit(LT);branch('strip',JUMPI)
        labels['exit'+str(r)]=pc()
        if r==32:branch('tail')
    label('tail')
    push(1024);push(backup);emit(ZERO,MCOPY)
    emit(POP,POP)
    dup(6);emit(LOAD);dup(7);emit(ADD);push(32);emit(ADD);swap(2)
    # p, width, limit. Compute finish, input data base, width*32 and bound.
    dup(7);push(32);emit(ADD,LOAD);push(240);emit(SHR)
    push(14);dup(2);emit(MOD);push(0xb9);emit(JUMPI)
    dup(2);emit(ADD);swap(1)
    dup(9);push(32);emit(ADD);dup(4);push(5);emit(SHL)
    dup(13);push(255);emit(AND);dup(2);emit(MUL,ZERO)
    label('test')
    # scaled position, bound, width32, x0, p, finish, width, limit
    dup(6);dup(6);emit(LT);branch('adjust',JUMPI)
    labels['final']=pc()
    emit(POP,POP,POP,POP);swap(1);emit(POP)
    dup(10);push(255);emit(AND);push(5);emit(SHL);push(temp)
    push(160);emit(LOAD);push(5);emit(SHL);push(224);emit(LOAD,ADD);push(32);emit(ADD,MCOPY)
    push(0x89a);emit(JUMP)
    label('adjust')
    dup(5);emit(LOAD)
    # Check the total displacement before eight monotone updates.
    lanes=sum(1<<(14*k) for k in range(8))
    dup(3);dup(2);push(150);emit(SHR);push(lanes*255);emit(AND)
    push(lanes);emit(MUL);push(93);emit(SHR);push(2047*32);emit(AND)
    dup(4);emit(ADD,LT,ISZERO);push(0xb9);emit(JUMPI)
    swap(1)
    for k in range(8):
        # row byte offset = floor((32*pos)/w) rounded down to 32.
        dup(2);push(243-14*k);emit(SHR);push(255*32);emit(AND,ADD)
        dup(8);dup(2);emit(DIV);push(65504);emit(AND);push(temp);emit(ADD)
        dup(5);dup(3);emit(MOD);dup(7);emit(ADD,LOAD)
        dup(4);push(237-14*k);emit(SHR);push(2016);emit(AND);push(131072);emit(ADD,LOAD,MUL)
        dup(2);emit(LOAD,ADD);swap(1);emit(STORE)
    swap(1);emit(POP);swap(4);push(14);emit(ADD);swap(4);branch('test')
    for a,k in fix:code[a:a+2]=labels[k].to_bytes(2,'big')
    assert pc()<=stop,(len(code),stop-start)
    raw[start:stop]=code.ljust(stop-start,b'\xfe')
    def cost(lo,hi):
        at=lo;gas=0
        while at<hi:
            op=raw[at]
            gas+={MUL:5,DIV:5,MOD:5,JUMP:8,JUMPI:10,DEST:1,CDS:2,POP:2,ZERO:2}.get(op,3)
            at+=1+(op-95 if 96<=op<=127 else 0)
        assert at==hi
        return gas
    rates={}
    for r in (8,32):
        rates['strip'+str(r)]=cost(labels['strip'],labels['exit'+str(r)])-(cost(labels['wide'],labels['short']) if r==8 else 0)
        rates['setup'+str(r)]=(cost(0x869,0x86e)+cost(start,labels['strip'])+384+
            cost(labels['exit'+str(r)],labels['short'] if r==32 else labels['tail'])+
            cost(labels['tail'],labels['adjust'])+3*r)
    rates['octet']=cost(labels['test'],labels['final'])+cost(labels['adjust'],pc())
    return bytes(raw),dict(sha256=digest(raw),rates=rates,bytes=len(code))
if __name__=='__main__':print(assemble()[1])
