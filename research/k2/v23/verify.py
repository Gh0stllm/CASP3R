"""Standard-library consistency checks for the published local records."""
import json, hashlib
from pathlib import Path

assert __debug__
base=Path(__file__).resolve().parent
def read(name):
    return json.loads((base/name).read_text())
def combine(digests):
    h=bytes(32)
    for digest in digests:
        h=hashlib.sha256(h+bytes.fromhex(digest)).digest()
    return h.hex()

layout=read('results/layout.json')
cost=read('results/cost.json')
full=read('results/full.json')
old=read('../v22/results/full.json')
proof=read('../v22/results/reference.json')
prior=read('../v22/results/footprint.json')
assert full['checkpoint']==layout['checkpoint']==old['checkpoint']
assert full['parameters']==old['parameters']==layout['weights']+64256*1536+57*1536
assert layout['projection_bytes']==sum(layout['sizes'])==layout['weights']*11//8+4*(layout['groups']+layout['exceptions'])
assert layout['projection_pages']==sum((n+24574)//24575 for n in layout['sizes'])
assert len(layout['sizes'])==197 and layout['group_max']<=100000
assert cost['catalog']==full['catalog']
parts=list(cost['parts'].values())
assert sum(p['gas'] for p in parts)==cost['est_page_gas']
assert sum(p['size'] for p in parts)==cost['size']
assert sum(p['pages'] for p in parts)==full['aux_accounts']+layout['projection_pages']+4
assert cost['size']==full['aux_bytes']+layout['projection_bytes']+layout['projection_pages']+layout['table_bytes']+197*96+4
assert cost['reduction']==1-cost['size']/prior['byte_count']
assert cost['gas_reduction']==1-cost['est_page_gas']/prior['estimated_creation_gas']
assert len(cost['sample_receipts'])==20 and cost['scenario_eth']==cost['est_page_gas']*0.05/1e9
assert full['chain']==31337 and full['probes']==9 and full['tamper']==3
assert len(full['runs'])==len(old['runs'])==len(proof)==2
for j,(test,ref,checks) in enumerate(zip(full['runs'],old['runs'],proof)):
    assert all(test[k]==ref[k] for k in ('ids','tokens','answer','states','logits'))
    assert test['eth_calls']==1 and test['calldata_bytes']==292 and test['result_bytes']==256
    assert test['tokens']==read('../v15/results/bos%d_cpu.json'%(1-j))['tokens']
    assert test['states']==combine(h for pos in checks['states'] for h in pos)
    assert test['logits']==combine(checks['logits'])
    assert 0<test['last_position_gas']<test['inner_gas']<full['cap']
print('Anvil checks passed. Page bytes',cost['size'],'estimated gas',cost['est_page_gas'])
short=read('results/short.json')
assert len(short['runs'])==2
for a,b in zip(short['runs'],full['runs']):
    assert all(a[k]==b[k] for k in ('ids','tokens','states','logits','inner_gas','last_position_gas'))
long=read('../v20/results/shape8.json')['runs'][0]
records=[short,read('results/eight.json'),read('results/solo.json')]
for f in records:
    assert f['catalog']==full['catalog']
    assert f['programs']==[full[k]['runtime_sha256'] for k in ('kernel','vector','model')]
    assert len(f['controls'])==12 and f['controls']==short['controls']
    assert all((r['status']==2)==(r['mode']=='low_gas') for r in f['controls'])
    for r in f['runs']:
        ticks=r['completed_seconds']
        assert len(ticks)==len(r['tokens'])+2 and ticks[-1]<r['seconds']
        assert all(a<b for a,b in zip([0]+ticks,ticks))
        assert r['decode_mean']==(ticks[-1]-ticks[2])/(len(ticks)-3)
        assert r['accelerated']==(3+len(r['tokens'])-1)*(layout['weights']-64256*1536)+len(r['tokens'])*64256*1536
        if f is not short:
            assert r['ids']==long['steps'][0]['ids'] and r['tokens']==long['tokens']
            assert all(r[k]==records[1]['runs'][0][k] for k in ('states','logits','inner_gas','last_position_gas'))
        print('Custom revm',r['tokens'],round(ticks[2],3),round(r['decode_mean'],3),round(r['seconds'],3))
