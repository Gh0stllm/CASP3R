"""Check published record consistency without accessing the checkpoint or an RPC."""
from pathlib import Path
import json
assert __debug__
here=Path(__file__).resolve().parent

def read(name):
    return json.loads((here/'results'/f'{name}.json').read_text())

layout=read('layout')
signs=read('signs')
survey=read('survey')
trial=read('trial')
hybrid=read('hybrid')
accel=read('accelerated')
cpu=read('hello_cpu')
stock=read('stock23')
custom=read('control23')
old=read('../../v23/results/full')
long=read('../../v23/results/solo')['runs'][0]
cost=read('../../v23/results/cost')
for r in (layout,signs,survey,trial,hybrid,stock):
    assert r['checkpoint']==old['checkpoint']
mats=layout['matrices']
assert len(mats)==198 and len({m['name'] for m in mats})==198
assert layout['parameters']==old['parameters']==1078285824
assert sum(m['height']*m['width'] for m in mats)==signs['signs']==old['parameters']-57*1536
assert survey['tests']['raw']['n']==signs['signs']==signs['raw_bytes']*8
assert signs['coeff_bits']==survey['coefficients']==sum(m['height']+m['width'] for m in mats)
for m in mats:
    assert m['chosen']==int(m['residual']+m['generator']<m['raw'])
    assert m['generator']==2*(m['height']+m['width'])
assert layout['payload']==sum(m['residual'] if m['chosen'] else m['raw'] for m in mats)
assert layout['raw_all']==sum(m['raw'] for m in mats)
assert layout['generated']==sum(m['chosen'] for m in mats)
assert layout['predictors']==sum(m['generator'] for m in mats if m['chosen'])
assert layout['offsets']==sum(4*(1+m['height']//16) for m in mats)
assert layout['bytes']==sum(layout[k] for k in ['header','norm_bytes','descriptors','tables','offsets','predictors','payload'])
saving=layout['raw_all']-layout['payload']-layout['predictors']-layout['tables']//2
assert saving==4231656
assert trial['pages']['stream']['size']==layout['bytes']+trial['pages']['stream']['count']
assert len(trial['probes'])==205 and {x[0] for x in trial['probes']}==set(range(198))
assert len(trial['sample_receipts'])==17 and len(trial['rejected'])==5
assert hybrid['root']==accel['root'] and hybrid['catalog']==accel['catalog']
assert hybrid['contracts']['dense']==stock['kernel']
assert hybrid['contracts']['reader']['runtime_sha256']==accel['programs'][3]
assert accel['accounts']==sum(d['count'] for d in hybrid['pages'].values())+4
assert stock['chain']==31337 and stock['runs'][0]['tokens']==cpu['tokens']==[13]
base=cost['est_page_gas']+sum(stock[k]['gas'] for k in ('vector','kernel','model'))
print('v23',cost['size'],base,base*.05/1e9)
for label,r in [('full',trial),('hybrid',hybrid)]:
    assert r['chain']==31337 and r['cap']==stock['cap']
    assert r['page_bytes']==sum(d['size'] for d in r['pages'].values())
    assert r['page_gas']==sum(d['gas'] for d in r['pages'].values())
    assert r['total_estimate']==r['page_gas']+sum(d['gas'] for d in r['contracts'].values())
    assert r['eth_at_005']==r['total_estimate']*.05/1e9
    assert r['prediction']['eth_calls']==1 and r['prediction']['calldata_bytes']==164
    print(label,r['page_bytes'],r['total_estimate'],r['eth_at_005'],r['prediction']['seconds'])
for x in [custom,trial['prediction'],hybrid['prediction'],accel['runs'][0]]:
    assert all(x[k]==stock['runs'][0][k] for k in ('ids','states','logits','tokens'))
assert custom['inner_gas']==stock['runs'][0]['inner_gas']
assert hybrid['prediction']['inner_gas']==accel['runs'][0]['inner_gas']
assert len(long['tokens'])==8
assert all(accel['runs'][1][k]==long[k] for k in ('ids','tokens','states','logits','accelerated'))
print('Records agree. Re-run the harness to verify execution.')
