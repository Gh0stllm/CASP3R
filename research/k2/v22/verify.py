"""Consistency check for published records. For actual execution see generate.py."""
from pathlib import Path
from hashlib import sha256
import json, sys
from client import encode

base=Path(__file__).resolve().parent
assert __debug__
def read(name):
    return json.loads((base/name).read_text())

def folded(items):
    h=bytes(32)
    for s in items:
        assert len(s)==64
        h=sha256(h+bytes.fromhex(s)).digest()
    return h.hex()

spec=read('../v20/results/layout.json')
bench=read('../v20/results/batch.json')
refs=read('results/reference.json')
report=read('results/'+(sys.argv[1] if len(sys.argv)>1 else 'full')+'.json')
assert report['chain']==31337 and report['checkpoint']==spec['checkpoint']
assert report['tile_bytes']==spec['code_bytes'] and report['tiles']==spec['tiles']
assert report['parameters']==spec['weights']+64256*1536+57*1536==1078285824
assert report['aux_accounts']==9180+72+57+32+1
assert report['aux_bytes']==9180*21505+72*4097+57*18625+32*1537+9633
assert report['vector']['runtime_sha256']==bench['contracts']['129']
assert all(report[k]['code_bytes']<=24576 for k in ('model','vector'))
assert report['rejected']==['invalid token','overlong context','changed projection']
assert len(refs)==len(report['runs'])==2
for i,(ref,result) in enumerate(zip(refs,report['runs'])):
    row=bench['runs'][1-i]
    cpu=read('../v15/results/bos%d_cpu.json'%(1-i))
    assert result['ids']==ref['ids']==row['steps'][0]['ids']
    assert result['tokens']==ref['tokens']==row['tokens']==cpu['tokens']
    assert result['answer']==ref['answer']==row['answer']
    assert len(ref['states'])==7 and all(len(s)==28 for s in ref['states'])
    assert len(ref['logits'])==len(result['tokens'])==2
    assert folded(x for state in ref['states'] for x in state)==result['states']
    assert folded(ref['logits'])==result['logits']
    assert result['calldata_bytes']==len(encode('00000000',result['ids'],2))//2==292
    assert result['result_bytes']==256 and result['eth_calls']==1
    assert 0<result['last_position_gas']<result['inner_gas']<report['cap']
    assert result['seconds']>0
    print(cpu['full_text'],result['inner_gas'],'gas',round(result['seconds'],2),'s')
print('Verified records for 392 layer states with KV, 4 logit arrays and 4 greedy decisions.')

footprint=read('results/footprint.json')
assert footprint['catalog']==report['catalog']
assert footprint['byte_count']==report['tile_bytes']+report['aux_bytes']==7002976135
assert footprint['pages']==report['tiles']+report['aux_accounts']==329982
assert len(footprint['samples'])==17
assert footprint['peak_gas']==max(s['local_creation_gas'] for s in footprint['samples'])
assert footprint['estimated_creation_gas']==1529711457703
assert 200*footprint['byte_count'] < footprint['estimated_creation_gas'] <= footprint['pages']*footprint['peak_gas']
print('Storage estimate matches the model catalog and byte counts.')

fresh=read('results/fresh.json')
cpu=read('results/fresh_cpu.json')
assert cpu['prompt']=='<|begin_of_text|>'+fresh['prompt']
assert fresh['catalog']==report['catalog'] and fresh['checkpoint']==report['checkpoint']
assert fresh['model']['runtime_sha256']==report['model']['runtime_sha256']
test,=fresh['runs']
assert test['tokens']==cpu['tokens']==[294] and test['ids']==[0,55243,394,316]
assert fresh['prompt']+test['answer']==cpu['full_text']
assert test['eth_calls']==1 and test['calldata_bytes']==228 and test['result_bytes']==224
print('Custom prompt matched the independent CPU next-token ID:',test['tokens'][0])
