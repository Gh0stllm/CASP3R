"""All 8192 operator / operand triples on the 64-value grammar, on a fresh local EVM."""
from replay import *
from spectral import specialist,read_model
def run():
    data=(scratch/'student.bin').read_bytes()
    assert hsh(data)==get('layout')['sha256']
    m=read_model()
    nums,ops=m['number_ids'].tolist(),m['operators'].tolist()
    with np.load(scratch/'spectral.npz') as f:
        z,g=f['z'],f['g'].tolist()
    bos,space,eq,fmt=g
    records=[]
    train={r['prompt'] for r in load('train')}
    with evm.anvil():
        addr,sel,meta=deploy(data,'Packed')
        assert meta==get('packed')['deploy']
        for op in range(2):
            ok,off,seen=0,0,0
            digest=hashlib.sha256()
            routed=[]
            for a in range(64):
                for b in range(64):
                    ids=[bos,nums[a],ops[op],space,nums[b],eq]
                    value=a+b if op else a-b
                    valid=0<=value<64
                    y=specialist(m,ids,z,g)
                    v=specialist(m,ids+[fmt],z,g)
                    result=call(addr,sel,ids,2 if valid else 1)
                    if valid:
                        assert result['routes']==3
                        assert [y,v]==result['output']==[fmt,nums[value]],(op,a,b,result)
                        ok+=1
                        seen+=int(f"{a} {'+' if op else '-'} {b} =" in train)
                        routed.append(result)
                    else:
                        assert result['routes']==0 and v is None and y is None
                        off+=1
                    digest.update(bytes([op,a,b,result['routes']]))
                    for token in result['output']:digest.update(token.to_bytes(2,'big'))
            assert ok==2080 and off==2016
            records.append(dict(op=['-','+'][op],valid=ok,in_train=seen,unrouted=off,
                                digest=digest.hexdigest(),two_tokens=summarize(routed)))
            print(records[-1],flush=True)
    save('exhaustive',dict(sha256=hsh(data),ops=records))
if __name__=='__main__':run()
