"""Offline consistency checks on the published records. No node or checkpoint required."""
from pathlib import Path
import math,json
if not __debug__:raise RuntimeError('Please enable assertions')
here=Path(__file__).resolve().parent
def read(key,v=30):
    return json.loads((here.parent/f'v{v}'/'results'/f'{key}.json').read_text())
def same(a,b,more=()):
    for k in ('ids','tokens','states','logits',*more):
        assert a[k]==b[k],k
def pages(d):return sum(x['count'] for x in d['pages'].values())
def reduction(a,b):return round(100*(1-b/a),3)

layout=read('layout')
survey=read('survey',29)
previous=read('twin',29)
base=read('hybrid',25)
twin=read('span')
scalar=read('stock')
audit=read('audit')
assert layout['verified']==survey['weights']==read('layout',23)['weights']==979501056
assert audit['matrices']==survey['matrices']==len(layout['sizes'])==197
for k in ['checkpoint','groups','verified','literals','adjustments']:assert audit[k]==layout[k]
assert layout['checkpoint']==base['checkpoint']==read('layout',23)['checkpoint']
assert audit['projection_sha256']==read('audit',29)['projection_sha256']
assert layout['adjustments']+layout['literals']==read('layout',29)['exceptions']
fit=next(d for d in read('fit') if d['entries']==127)
assert fit['adjusted']==layout['adjustments'] and fit['absolute']==layout['literals']
assert layout['projection_bytes']==sum(layout['sizes'])==layout['groups']*4+layout['verified']*11//8+2*(layout['adjustments']+layout['padding_and_extensions'])+4*layout['literals']
# Validate the four packed 9-bit gaps independently of the contract.
import random,itertools
rng=random.Random(30)
for rec in itertools.chain(itertools.product((0,127,128,32767,65535),repeat=4),
                           ([rng.randrange(65536) for _ in range(4)] for _ in range(10000))):
    word=int.from_bytes(b''.join(x.to_bytes(2,'big') for x in rec),'big')<<192|rng.getrandbits(192)
    span=(((word>>199 & 0x01ff01ff01ff01ff)*0x1000100010001)>>48)&2047
    assert sum(code>>7 for code in rec)==span
    assert [(word>>(235-16*j))&4064 for j in range(4)]==[32*(code&127) for code in rec]
assert layout['projection_pages']==sum(math.ceil(x/24575) for x in layout['sizes'])
assert layout['palette_bytes']==197*5056
assert layout['directory_sha256'] in (here/'src/Span.sol').read_text()
assert layout['table_sha256'] in (here/'src/Span.sol').read_text()
for run in (twin,scalar):
    assert run['chain']==31337 and run['cap']==900_000_000_000
    for k in ['root','catalog','checkpoint']:assert run[k]==base[k]
    assert run['checks']==dict(widths=[1536,2048,5120],modes=['single','pair','fallback'],
                               rejected=['table','directory','palette','adjustments','stream'])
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
assert len(sched)==5
for entry in sched:
    assert entry['total_gas']==sum(c['gas'] for c in entry['cases'])
    assert [c['sha256'] for c in entry['cases']]==[c['sha256'] for c in sched[0]['cases']]
best=min(sched,key=lambda r:r['total_gas'])
assert best['unroll']=='Span' and best['contract']==twin['contracts']['dense']
assert best['contract']['runtime_sha256'] in (here/'build.rs').read_text()
assert twin['prediction']['inner_gas']<scalar['prediction']['inner_gas']<base['prediction']['inner_gas']
assert twin['page_bytes']<previous['page_bytes'] and twin['total_estimate']<previous['total_estimate']
assert [c['sha256'] for c in best['cases']]==[c['sha256'] for c in read('schedule',29)[0]['cases']]
assert twin['prediction']['inner_gas']<previous['prediction']['inner_gas']
assert len(twin['continued'])==len(scalar['continued'])==2
for a,b,c in zip(twin['continued'],previous['continued'],scalar['continued']):
    same(a,b)
    same(a,c)
    assert a['inner_gas']<b['inner_gas'] and a['inner_gas']<c['inner_gas']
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
    for a,b in zip(exp['runs'],read('accelerated',29)['runs']):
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
assert len(current)==len(read('current',29))==len(read('cpu',29))==2
for a,b,c in zip(current,read('current',29),read('cpu',29)):
    same(a,b,['accelerated'])
    for key in ['prompt','ids','tokens','text']:assert a[key]==c[key]
    assert a['cpu_agreement'] and b['cpu_agreement']
    assert a['inner_gas']<b['inner_gas']
pairs=read('paired')
assert len(pairs)==2 and pairs[0]['version']==pairs[1]['version']
for row,record in zip(pairs,[previous,twin]):same(row['result'],record['prediction'],['inner_gas'])
print('Checked standard measurements. Page count',pages(twin))
print('Page reduction %',reduction(previous['page_bytes'],twin['page_bytes']))
print('First prediction gas reduction %',reduction(previous['prediction']['inner_gas'],twin['prediction']['inner_gas']))
print('Same-node first prediction reduction %',reduction(pairs[0]['result']['seconds'],pairs[1]['result']['seconds']))
print('Mean subsequent seconds',small['runs'][-1]['mean_followup'])
fast_pair=read('paired_fast')
assert len(fast_pair)==2
for v,row in zip([29,30],fast_pair):
    assert row['version']==v
    same(row,read('accelerated',v)['runs'][-1],['inner_gas','accelerated','range_checked'])
    t=row['completed_seconds']
    assert len(t)==10 and 0<t[0] and t==sorted(t) and t[-1]<row['seconds']
    assert row['first']==t[-8] and row['mean_followup']==(t[-1]-t[-8])/7
print('Matched private runtime follow-up seconds',[x['mean_followup'] for x in fast_pair])
print('All v30 checks passed')
