"""Create real code pages in ephemeral Anvil, then use only ordinary eth_call."""
from student import *
import sys
sys.path.insert(0,str(here.parent/'v15'))
sys.path.insert(0,str(here.parent/'v22'))
import evm
from client import encode,read

def word(n):return n.to_bytes(32,'big')
def get(name):return json.loads((here/'results'/(name+'.json')).read_text())
def deploy(model,name):
    pages=[]
    fees=[]
    for i in range(0,len(model),24575):
        code=b'\0'+model[i:i+24575]
        init=b'\x61'+len(code).to_bytes(2,'big')+bytes.fromhex('80600a5f395ff3')+code
        r=evm.send(dict(data='0x'+init.hex()))
        pages.append(r['contractAddress'])
        fees.append(int(r['gasUsed'],16))
        assert evm.rpc('eth_getCode',pages[-1],'latest')=='0x'+code.hex()
    art=json.loads((here/f'out/{name}.sol/{name}.json').read_text())
    def creation(root):
        args=word(64)+root+word(len(pages))+b''.join(word(int(addr,16)) for addr in pages)
        return art['bytecode']['object']+args.hex()
    try:
        evm.rpc('eth_call',dict(data=creation(bytes(32)),gas=hex(15_000_000)),'latest')
        raise AssertionError('bad root accepted')
    except RuntimeError as e:
        assert 'digest' in str(e),str(e)
    r=evm.send(dict(data=creation(bytes.fromhex(hsh(model)))))
    addr=r['contractAddress']
    fee=int(r['gasUsed'],16)
    size=(len(evm.rpc('eth_getCode',addr,'latest'))-2)//2
    gas=sum(fees)+fee
    meta=dict(page_gas=fees,contract_gas=fee,total_gas=gas,gas_price_gwei=0.05,
              example_eth=gas*5/10**11,student_bytes=len(model),sha256=hsh(model),
              evaluator_code_bytes=size,total_code_bytes=size+len(model)+len(pages),
              bad_root_rejected=True,chain_id=31337)
    print(meta,flush=True)
    return addr,art['methodIdentifiers']['predict(uint256[],uint256)'],meta

def call(addr,sel,ids,count):
    data=encode(sel,ids,count)
    result,seconds=read(evm.port,addr,data,50_000_000)
    words=[int.from_bytes(result[j:j+32],'big') for j in range(0,len(result),32)]
    assert len(result)%32==0 and words[0]==96 and words[3]==len(words)-4 and 0<words[3]<=count
    return dict(output=words[4:],gas=words[1],routes=words[2],ms=round(seconds*1000,4),calldata_bytes=len(data)//2)

def summarize(rows):
    def stats(k):
        x=sorted(r[k] for r in rows)
        return dict(min=x[0],median=float(np.median(x)),p95=x[math.ceil(len(x)*.95)-1],max=x[-1])
    return dict(n=len(rows),inner_gas=stats('gas'),local_ms=stats('ms'))

def main(name):
    model=(scratch/'student.bin').read_bytes()
    assert hsh(model)==get('layout')['sha256']
    spec=get('spectral')
    cases=get('assessment')['rows']+spec['extra']
    assert len(cases)==len(spec['rows'])==264
    rows=[]
    with evm.anvil():
        addr,sel,meta=deploy(model,name)
        for i,(r,reference) in enumerate(zip(cases,spec['rows'])):
            got=call(addr,sel,r['ids'],4)
            assert got['output']==reference['output'],(i,r['prompt'],got,reference)
            assert got['routes']==(3 if arithmetic(r['prompt']) else 0),(i,got)
            rows.append(got)
            if i%50==0:print(i,got,flush=True)
        for ids,count in [([],4),([0],0),([0],5),([0]*33,4),([64256],4)]:
            try:
                call(addr,sel,ids,count)
                raise AssertionError('invalid input accepted')
            except ValueError as e:
                assert 'revert' in str(e)
        edge=[]
        m=np.load(scratch/'model.npz')
        nums,ops=m['number_ids'].tolist(),m['operators'].tolist()
        bos,space,eq,fmt=spec['format']
        for a,op,b in [(0,0,0),(63,0,63),(0,1,63),(63,1,0),(32,1,32),(63,1,63),(0,0,1),(0,0,63)]:
            ids=[bos,nums[a],ops[op],space,nums[b],eq]
            got=call(addr,sel,ids,2)
            value=a+b if op else a-b
            valid=0<=value<=63
            assert got['routes']==(3 if valid else 0)
            if valid:assert got['output']==[fmt,nums[value]]
            edge.append(dict(a=a,op=op,b=b,routed=valid,output=got['output']))
        for k,v in [(0,1),(1,64000),(2,64000),(3,0),(4,64000),(5,0),(6,0)]:
            bad=ids+[fmt]
            bad[1]=nums[30]
            bad[4]=nums[1]
            bad[k]=v
            assert call(addr,sel,bad,1)['routes']==0
    metrics={k:summarize([r for r in rows if r['routes']==v]) for k,v in [('neural',0),('joint',3)]}
    print(metrics)
    save('evm' if name=='Student' else 'packed',dict(deploy=meta,metrics=metrics,edges=edge,invalid_reverted=5,bad_grammar_unrouted=7,rows=rows))
if __name__=='__main__':
    for name in ('Student','Packed'): main(name)
