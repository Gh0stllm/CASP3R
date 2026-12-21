"""Compare v17 feature outputs and boundary behavior with v15 on vanilla Anvil."""
import hashlib,json,random,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path('../v15').resolve()))
import evm
def u(n,size=32):return (n%(1<<(size*8))).to_bytes(size,'big')
def sha(x):return hashlib.sha256(x).digest()
def artifact(root,name):
    return json.loads(Path(root,f'out/{name}.sol/{name}.json').read_text())
def test():
    assert __debug__
    rand=random.Random(1701)
    def val(n):return u(n,12)
    def array(n,bits=94):
        return b''.join(val(rand.randrange(-(1<<bits),1<<bits)) for _ in range(n))
    w=array(1536,68)
    proof=[sha(u(i)) for i in range(6)]
    root=sha(w)
    for sibling in proof:root=sha(root+sibling)
    orig=artifact('../v15','Nonlinear')
    new=artifact('.','Vector')
    assert orig['methodIdentifiers']==new['methodIdentifiers']
    sel={k.split('(')[0]:bytes.fromhex(v) for k,v in new['methodIdentifiers'].items()}
    def invoke(addr,msg):
        try:
            result=evm.rpc('eth_call',dict(to=addr,data='0x'+msg.hex(),gas=hex(500000000)),'latest')
            return bytes.fromhex(result[2:])
        except RuntimeError as err:
            if 'revert' not in str(err):raise
            return None
    def slot(i):return '0x'+format(i,'040x')
    def deploy(art,suffix=b''):
        return evm.send(dict(data=art['bytecode']['object']+suffix.hex()))['contractAddress']
    def simple(k,x):return sel[k]+u(32)+u(len(x))+x+bytes(-len(x)%32)
    log=[]
    with evm.anvil():
        a,b=[deploy(art,root) for art in (orig,new)]
        evm.rpc('anvil_setCode',slot(129),evm.rpc('eth_getCode',b,'latest'))
        pack=deploy(artifact('.','Pack'))
        def compare(name,msg,ok=True):
            before,after=invoke(a,msg),invoke(b,msg)
            assert before==after and (after is not None)==ok,name
            log.append(dict(case=name,input=sha(msg).hex(),output=sha(after).hex() if ok else 'reverted'))
            return after
        def rms(x):return sel['rms']+u(0)+b''.join(proof)+u(288)+u(320+len(w))+u(len(w))+w+u(len(x))+x
        compare('rms',rms(array(1536,79)))
        compare('rms zero',rms(bytes(18432)))
        for k in [1<<80,-(1<<80),(1<<80)-1,1-(1<<80)]:
            compare('rms '+str(k),rms(val(k)+bytes(18420)),abs(k)<(1<<80))
        bad=bytearray(rms(bytes(18432)));bad[42]^=1
        compare('wrong proof',bytes(bad),False)
        for n in [1,2,7,16,32]:
            for bits in (64,95):
                compare(f'attention {n}x{bits}',simple('attention',array((n+2)*128,bits)))
        for k,n in [('gate',2048),('residual',3072),('rotate',2688),('best',4096)]:
            for bits in [63,66,95]:
                compare(k+' '+str(bits),simple(k,array(n,bits)))
            compare('bad length '+k,simple(k,array(n+1)),False)
        tie=compare('argmax tie',simple('best',val(0)+val(7)+val(7)))
        assert tie==u(1)
        compare('attention too long',simple('attention',array(35*128)),False)
        data=[simple('residual',array(3072)) for _ in range(2)]
        raw=[invoke(b,m) for m in data]
        def rec(m,length):return struct.pack('>II',len(m),length)+m
        payload=b'\x02'+b''.join(rec(m,len(r)) for m,r in zip(data,raw))
        expected=b''.join(r[i+16:i+32] for r in raw for i in range(64,len(r),32))
        assert invoke(pack,payload)==expected
        # Even at the positive input limit the gate output fits in 127 bits.
        huge=simple('gate',val((1<<95)-1)*2048)
        assert len(invoke(pack,b"\x02"+rec(huge,64+32*1024)))==16*1024
        failures=[payload[:-1],payload+b'0',b'\x04'+payload[1:],b'\x02'+rec(data[0],96),
                  b'\x02'+rec(bytes(bad),64+32*1536)]
        for msg in failures:assert invoke(pack,msg) is None
        # Replace only the ephemeral test callee with an oversized int[] response.
        # ABI head 32, length 1, value 2^127. Pack must reject truncation.
        evm.rpc('anvil_setCode',slot(129),'0x60205f5260016020526001607f1b60405260605ff3')
        assert invoke(slot(129),b'test')==u(32)+u(1)+u(1<<127)
        assert invoke(pack,b'\x02'+rec(b'test',96)) is None
        print(len(log),'feature comparisons, two successful packs and',len(failures)+1,'reverted packs')
        print('Test digest',sha(json.dumps(log,sort_keys=True).encode()).hex())
if __name__=='__main__':test()
