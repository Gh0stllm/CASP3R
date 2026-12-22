"""Unmodified revm dispatch tests for the model control and extended attention."""
from chat34 import *
def check():
    setup()
    sig=bytes.fromhex(artifact(base,'Vector')['methodIdentifiers']['attention(bytes)'])
    word=lambda i:i.to_bytes(32,'big')
    field=lambda i:i.to_bytes(12,'big',signed=True)
    cases=[]
    for n in (0,1,32,128,129,512,2048,4096,8192,8193):
        # Equal logits make attention the exact average. Verify negative and positive lanes.
        payload=bytes(3072+n*768)+b''.join(field((2*t+1)*(j-31)) for t in range(n) for j in range(64))
        status,gas,work,result=provider.invoke(129,sig+word(32)+word(len(payload))+payload,CAP,False)
        assert work==0
        if n in (0,8193):assert status==1
        else:
            expected=word(32)+word(256)+b''.join((n*(j-31)).to_bytes(32,'big',signed=True) for j in range(64))*4
            assert status==0 and expected==result
        cases.append(dict(positions=n,status=status,gas=gas))
    print(cases)
    bad=[]
    for n,ids,count in ((0,[],1),(0,[0],33),(0,[0]*33,0),(0,[0]*32,2),(0,[64256],1),
                        (8192,[0],1),(8191,[0],2),(8191,[0,0],0)):
        status,gas,work,result=provider.invoke(130,bytes.fromhex(encode(n,ZERO,ZERO,ZERO,ids,count)),CAP,False)
        assert status==1 and work==0
        bad.append(dict(prior=n,input_tokens=len(ids),max_id=max(ids,default=None),count=count,status=status))
    ref=json.loads((prev.here/'results/span.json').read_text())['prediction']
    data=bytes.fromhex(encode(0,ZERO,ZERO,ZERO,ref['ids'],1))
    start=time.perf_counter()
    normal=provider.invoke(130,data,CAP,False)
    elapsed=time.perf_counter()-start
    assert trim(2)==normal[3][160:192].hex()
    trim(0)
    fast=provider.invoke(130,data,CAP,True)
    assert normal[0]==0 and normal[2]==0 and normal[:2]==fast[:2] and normal[3]==fast[3] and fast[2]>0
    assert normal[3][32:64].hex()==ref['states'] and normal[3][64:96].hex()==ref['logits']
    d=dict(attention=cases,rejected=bad,standard_seconds=elapsed,standard_gas=normal[1],fast_gas=fast[1],standard_sha256=sha(normal[3]).hex(),fast_sha256=sha(fast[3]).hex())
    print('Unaccelerated control',elapsed);save('bounds',d)
if __name__=='__main__':check()
