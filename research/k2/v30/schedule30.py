"""Compare generated row schedules using three K2 matrices and two input vectors."""
from replay30 import *
def run():
    meta=json.loads((here/'results/layout.json').read_text())
    groups=matrix_groups()
    cases=[]
    for width in (1536,2048,5120):
        key,(unused,i,w,h)=min(((k,d) for k,d in groups.items() if d[2]==width),key=lambda t:t[1][3])
        cases.append((key,i,w,h))
    def put(addr,code):
        assert 1<len(code)<=24576
        evm.rpc('anvil_setCode',slot(addr),'0x'+code.hex())
    def load(addr,raw):
        for q in range(0,len(raw),limit):put(addr+q//limit,b'\0'+raw[q:q+limit])
    directory=(store/'descriptor.bin').read_bytes()
    load(0x2050000,directory)
    load(0x2000000,(store/'table.bin').read_bytes())
    palettes=(store/'palettes.bin').read_bytes()
    with (store/'projection.bin').open('rb') as f:
        for k,i,w,h in cases:
            f.seek(sum(meta['sizes'][:i]))
            load(int.from_bytes(directory[i*96:i*96+32],'big'),f.read(meta['sizes'][i]))
            load(0x2060000+i,palettes[i*5056:(i+1)*5056])
    harness,_=deploy(here,'Measure','')
    probe=artifact(here,'Measure')['methodIdentifiers']['run(address,bytes)']
    method=artifact(here,'Adjusted')['methodIdentifiers']['project(uint256,uint256,bytes,bytes)']
    ref={}
    results=[]
    for n in ["Adjusted","Loop1","Loop2","Shared","Span"]:
        addr,contract=deploy(here,n,'')
        rows=[]
        for k,i,w,h in cases:
            def vector(d):
                return live.dyn(b''.join(((((j*31+d)%213)-106)<<61).to_bytes(12,'big',signed=True) for j in range(w)))
            data=bytes.fromhex(method)+u(i)+u(h)+u(128)+u(160+12*w)+vector(0)+vector(17)
            call=probe+(u(int(addr,16))+u(64)+u(len(data))+data+bytes((-len(data))%32)).hex()
            raw,seconds=read(evm.port,harness,call,CAP)
            assert len(raw)==64
            gas=int.from_bytes(raw[:32],'big')
            digest=raw[32:].hex()
            assert ref.setdefault(i,digest)==digest
            rows.append(dict(width=w,height=h,index=i,gas=gas,sha256=digest,seconds=seconds))
        r=dict(unroll=n,contract=contract,cases=rows,total_gas=sum(a['gas'] for a in rows))
        print(n,contract['code_bytes'],r['total_gas'],flush=True)
        results.append(r)
    prior=json.loads((v29/'results/schedule.json').read_text())[-1]
    assert all([c['sha256'] for c in run['cases']]==[c['sha256'] for c in prior['cases']] for run in results)
    save('schedule',results)
if __name__=='__main__':
    with chain():run()
