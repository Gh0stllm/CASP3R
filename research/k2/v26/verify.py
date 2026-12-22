"""Offline record consistency checks. Use the replay scripts to verify execution."""
from pathlib import Path
import json,math
assert __debug__
here=Path(__file__).resolve().parent
def load(name,version='v26'):
    return json.loads((here.parent/version/'results'/(name+'.json')).read_text())
layout,planes,full,acc,comp=[load(k) for k in ['layout','planes','full','accelerated','comparison']]
old=load('hybrid','v25')
compact=load('trial','v25')
assert planes['checkpoint']==layout['checkpoint']==full['checkpoint']==old['checkpoint']
assert planes['tiles']*4096==layout['weights']+64256*1536==1078198272
assert len(planes['ranks'])==len(planes['bytes_excluding_tags'])==16
for hist,cost in zip(planes['ranks'],planes['bytes_excluding_tags']):
    assert len(hist)==65 and sum(hist)==planes['tiles']
    assert sum(n*min(512,16*i) for i,n in enumerate(hist))==cost
assert layout['weights']==979501056 and len(layout['sizes'])==197
assert layout['projection_bytes']==sum(layout['sizes'])
assert layout['page_count']==sum((n+24574)//24575 for n in layout['sizes'])
assert 0<=8*(layout['projection_bytes']-layout['weights']-4*layout['groups'])-layout['scale_bits']<=7*layout['groups']
assert layout['max_group']<=100000
assert full['chain']==31337 and full['probes']==9 and full['tamper']==3
assert len(full['tested'])==5 and full['pages'].keys()==full['receipts'].keys()
assert full['pages']['0x100']['size']==layout['projection_bytes']+layout['page_count']
assert full['root']==old['root']==acc['root']==comp['root']
assert full['catalog']==old['catalog']==acc['catalog']==comp['catalog']
for k in ['0x302','0x303','0x304','0x400','0x500','0x5ff']:
    assert full['pages'][k]==old['pages'][k]
assert full['page_bytes']==sum(p['size'] for p in full['pages'].values())
assert full['page_gas']==sum(p['gas'] for p in full['pages'].values())
assert full['total_estimate']==full['page_gas']+sum(p['gas'] for p in full['contracts'].values())
assert full['eth_at_005']==full['total_estimate']*.05/1e9
assert full['contracts']['dense']['runtime_sha256']==acc['programs'][0]
assert comp['programs']==acc['programs']
assert acc['accounts']==comp['accounts']==4+sum(p['count'] for p in full['pages'].values())
assert len(acc['controls'])==12
assert {(c['width'],c['mode']) for c in acc['controls']}=={
    (w,m) for w in (1536,2048,5120) for m in ('one','pair','fallback','low_gas')}
for c in acc['controls']:
    assert (c['status']==0)==(c['mode']!='low_gas')
    if c['mode']=='fallback':assert c['accelerated']==0
    if c['mode'] in ('one','pair'):assert c['accelerated']>0
test=full['prediction']
assert test['eth_calls']==1 and test['calldata_bytes']==164 and test['tokens']==load('hello_cpu','v25')['tokens']
assert test['inner_gas']==acc['runs'][0]['inner_gas']<full['cap']
for r in [acc['runs'][0],old['prediction'],compact['prediction']]:
    assert all(r[k]==test[k] for k in ('ids','tokens','states','logits'))
long=acc['runs'][1]
ref=load('solo','v23')['runs'][0]
assert all(long[k]==ref[k] for k in ('ids','tokens','states','logits','accelerated'))
assert full['cap']<long['inner_gas']<long['cap']
t=long['completed_seconds']
assert len(t)==10 and all(x<y for x,y in zip([0]+t,t+[long['seconds']]))
assert math.isclose((t[-1]-t[2])/7,long['mean_followup'])
assert [x['name'] for x in comp['runs']]==['geography','arithmetic']
for x in comp['runs']:
    cpu=load(x['name']+'_cpu')
    assert x['text']==cpu['full_text'] and x['tokens']==cpu['tokens']
    assert x['inner_gas']<x['cap']
print('Record checks passed')
print('Plane bytes before tags',sum(planes['bytes_excluding_tags']))
print('Page bytes, ETH scenario',full['page_bytes'],full['eth_at_005'])
print('Stock seconds, inner gas',test['seconds'],test['inner_gas'])
print('Custom first, mean later, whole-call seconds',t[2],long['mean_followup'],long['seconds'])
