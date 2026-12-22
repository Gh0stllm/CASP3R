"""Offline consistency checks on the published records. No node or checkpoint required."""
from pathlib import Path
import math,json
if not __debug__:raise RuntimeError('Please enable assertions')
here=Path(__file__).resolve().parent
def read(key,v=29):
    return json.loads((here.parent/f'v{v}'/'results'/f'{key}.json').read_text())
def same(a,b,more=()):
    for k in ('ids','tokens','states','logits',*more):
        assert a[k]==b[k],k
def pages(d):return sum(x['count'] for x in d['pages'].values())
def reduction(a,b):return round(100*(1-b/a),3)

layout=read('layout')
survey=read('survey')
base=read('hybrid',25)
twin=read('twin')
scalar=read('stock')
audit=read('audit')
assert layout['verified']==survey['weights']==read('layout',23)['weights']==979501056
assert audit['matrices']==survey['matrices']==len(layout['sizes'])==197
for k in ['checkpoint','groups','verified','exceptions']:assert audit[k]==layout[k]
assert layout['checkpoint']==base['checkpoint']==read('layout',23)['checkpoint']
assert layout['exceptions']==next(x['local_exceptions'] for x in survey['palette'] if x['slots']==2015)
assert layout['projection_bytes']==sum(layout['sizes'])==layout['groups']*4+layout['verified']*11//8+3*(layout['exceptions']+layout['gap_extensions'])
assert layout['projection_pages']==sum(math.ceil(x/24575) for x in layout['sizes'])
assert layout['palette_bytes']==197*2016*2
assert layout['directory_sha256'] in (here/'src/Twin.sol').read_text()
assert layout['table_sha256'] in (here/'src/Twin.sol').read_text()
for run in (twin,scalar):
    assert run['chain']==31337 and run['cap']==900_000_000_000
    for k in ['root','catalog','checkpoint']:assert run[k]==base[k]
    assert run['checks']==dict(widths=[1536,2048,5120],modes=['single','pair','fallback'],
                               rejected=['table','directory','palette','stream'])
    assert run['page_bytes']==sum(x['size'] for x in run['pages'].values())
    assert run['page_gas']==sum(x['gas'] for x in run['pages'].values())
    for key,name in [('0x100','projection'),('0x206','palette'),('0x200','table'),('0x205','descriptor')]:
        g=run['pages'][key]
        assert g['size']==layout[name+'_bytes']+g['count']
    for key in ['0x302','0x303','0x304','0x400','0x500','0x5ff']:assert run['pages'][key]==base['pages'][key]
    assert run['total_estimate']==run['page_gas']+sum(x['gas'] for x in run['contracts'].values())
    assert math.isclose(run['eth_at_005'],run['total_estimate']*5e-11)
    assert len(run['receipts'])==17 and run['receipts']['0x100']==run['receipts']['0x1000000']
    same(run['prediction'],base['prediction'])
assert twin['pages']==scalar['pages']
sched=read('schedule')
assert len(sched)==6
for entry in sched:
    assert entry['total_gas']==sum(c['gas'] for c in entry['cases'])
    assert [c['sha256'] for c in entry['cases']]==[c['sha256'] for c in sched[0]['cases']]
best=min(sched,key=lambda r:r['total_gas'])
assert best['unroll']=='Twin' and best['contract']==twin['contracts']['dense']
assert best['contract']['runtime_sha256'] in (here/'build.rs').read_text()
assert twin['prediction']['inner_gas']<scalar['prediction']['inner_gas']<base['prediction']['inner_gas']
original=read('baseline')
same(original,base['prediction'],['inner_gas'])
assert len(twin['continued'])==2
for a,b in zip(twin['continued'],read('full',23)['runs']):
    same(a,b)
    assert a['inner_gas']<b['inner_gas']
for a in [twin['prediction'],*twin['continued']]:
    assert a['eth_calls']==1 and a['calldata_bytes']==100+32*len(a['ids'])
    assert a['result_bytes']==32*(6+len(a['tokens']))
wide,small=read('wide'),read('accelerated')
assert wide['controls']==small['controls'] and len(small['controls'])==12
for c in small['controls']:
    assert c['status']==(2 if c['mode']=='low_gas' else 0)
    if c['mode']=='fallback':assert c['accelerated']==0
    if c['mode'] in ('one','pair'):assert c['accelerated']>0
for exp in (wide,small):
    assert exp['accounts']==pages(twin)+4 and exp['programs'][0]==best['contract']['runtime_sha256']
    assert len(exp['runs'])==2
    same(exp['runs'][0],twin['prediction'],['inner_gas'])
    for a,b in zip(exp['runs'],read('accelerated',25)['runs']):
        same(a,b,['accelerated'])
        assert a['inner_gas']<b['inner_gas']
        assert a['range_checked']<=a['accelerated']
        assert (a['range_checked']==0)==(exp is wide)
        t=a['completed_seconds']
        n=len(a['tokens'])
        assert t==sorted(t) and 0<t[0] and t[-1]<a['seconds']
        if n>1:assert a['mean_followup']==(t[-1]-t[-n])/(n-1)
for a,b in zip(small['runs'],wide['runs']):same(a,b,['inner_gas','accelerated'])
current=read('current')
assert len(current)==len(read('previous'))==len(read('cpu'))==2
for a,b,c in zip(current,read('previous'),read('cpu')):
    same(a,b,['accelerated'])
    for key in ['prompt','ids','tokens','text']:assert a[key]==c[key]
    assert a['cpu_agreement'] and b['cpu_agreement']
    assert a['inner_gas']<b['inner_gas']
print('All v29 checks passed. Page count',pages(twin))
print('Page reduction %',reduction(base['page_bytes'],twin['page_bytes']))
print('First prediction gas reduction %',reduction(original['inner_gas'],twin['prediction']['inner_gas']))
print('Same-node first prediction reduction %',reduction(original['seconds'],twin['prediction']['seconds']))
print('Mean subsequent seconds',small['runs'][-1]['mean_followup'])
