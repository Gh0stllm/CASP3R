"""Offline consistency checks of v32 reports. No RPC required, no third-party packages."""
import base64,json,hashlib,statistics,zlib,math
from pathlib import Path
assertions=__debug__
if not assertions:raise RuntimeError('Enable assertions')
here=Path(__file__).resolve().parent
def read(key,version=32):
    return json.loads((here.parent/f'v{version}'/'results'/f'{key}.json').read_text())
d=read('deployment')
layout=read('layout')
ref=read('span',30)
a=read('alternatives')
s=read('signs')
m=read('model')
assert d['hardfork']=='osaka' and d['chain_id']==31337
assert d['block_gas_limit']==900_000_000_000 and d['gas_limit_per_tx']==2**24
gas=read('gas')
raw=zlib.decompress(base64.b64decode(gas['data'],validate=True))
n=gas['count']
assert len(raw)==3*n and n==d['transactions']==layout['transactions']==20538
values=[(raw[i]<<16)|(raw[i+n]<<8)|raw[i+2*n] for i in range(n)]
csv=''.join(f'{i},{v}\n' for i,v in enumerate(values)).encode()
assert hashlib.sha256(csv).hexdigest()==d['gas_csv_sha256']
assert sum(values)==d['gas'] and min(values)==d['low'] and max(values)==d['peak']<d['gas_limit_per_tx']
assert statistics.median(values)==d['median']
for i,g in d['samples'].items():assert g==values[int(i)]
assert layout['sha256']==d['batch_sha256']
assert layout['page_bytes']==ref['page_bytes']==m['audit']['bytes']
assert layout['input_bytes']==layout['page_bytes']+2*n+2*d['pages']
assert {k:v['count'] for k,v in ref['pages'].items()}==layout['counts']
start=1
for k,(slot,nonce) in sorted(layout['ranges'].items(),key=lambda p:p[1][1]):
    assert nonce==start and hex(slot>>16)==k
    start+=layout['counts'][k]
assert start-1==d['pages']==n*3==m['audit']['pages']==61614
assert m['audit']['calls']==math.ceil(d['pages']/m['audit']['max_batch'])
assert m['factory']==d['factory']['address']
assert m['checkpoint']==ref['checkpoint']==s['checkpoint']==read('pruned_restore',31)['checkpoint']
assert ref['catalog']==layout['catalog'] and ref['root']==layout['root']
assert len(m['contracts'])==4 and m['transactions']==n+5
assert m['gas']==d['gas']+d['factory']['gas']+sum(v['gas'] for v in m['contracts'].values())
assert all(0<v['gas']<=2**24 and 0<v['bytes']<=24576 for v in [*m['contracts'].values(),d['factory']])
assert math.isclose(m['at_005_eth'],m['gas']*50_000_000/1e18)
assert m['max_price_wei']==10**18//m['gas']
assert (m['max_price_wei']+1)*m['gas']>10**18
assert a['archive_sha256']==read('pruned_archive',31)['sha256']
assert a['archive_bytes']==read('pruned_archive',31)['archive_bytes']
assert a['calldata_floor_gas']==21000*a['calldata_chunks']+40*a['archive_bytes']-30*a['zero_bytes']
assert a['max_bytes_deposit_only']==10**18//d['local_price_wei']//200
assert s['bytes']*8==s['parameters']==1078285824 and s['tensors']==255
assert s['zlib_creation_gas']>a['budget_gas'] and s['zlib_bytes']>a['max_bytes_deposit_only']
assert all(s['budget_bits_per_weight_at_005']<v<=1 for v in s['conditioned_bits_per_sign'].values())
assert len(read('negative')['denied'])==7
print('Reconstructed gas from all local page transactions',sum(values))
print('Total with factory and programs',m['gas'],'gas. Price threshold in wei',m['max_price_wei'])
def checkrun(r):
    assert r['factory']==m['factory']
    assert r['probes']==[dict(width=x['width'],sha256=x['sha256']) for x in read('schedule',30)[-1]['cases']]
    p=r['prediction']
    for k in ['ids','tokens','logits','states','calldata_bytes','eth_calls','result_bytes']:
        assert p[k]==ref['prediction'][k]
    assert p['inner_gas']>2**24 and p['seconds']>0
checkrun(m)
assert m['regular_gas_error']
u=read('upgrade')
checkrun(u)
for name in ('vector','reader'):assert u['contracts'][name]==m['contracts'][name]
for name in ('model','kernel'):
    assert u['contracts'][name]['address']!=m['contracts'][name]['address']
    assert u['contracts'][name]['sha256']!=m['contracts'][name]['sha256']
assert u['additional_pages']==0 and u['transactions']==2
assert u['gas']==sum(u['contracts'][k]['gas'] for k in ('model','kernel'))
assert math.isclose(u['eth_at_005'],u['gas']*5e-11)
print('Incremental program replacement gas',u['gas'])
print('Deployment and upgrade checks passed')
extra=read('continuation')
assert extra['controller']==m['contracts']['model']['address']
test=extra['prediction']
for key in ['ids','tokens','states','logits','calldata_bytes','eth_calls','result_bytes']:
    assert test[key]==ref['continued'][0][key]
assert test['inner_gas']>m['prediction']['inner_gas']
assert extra['prompt'].strip()=='The capital of Japan is' and extra['completion'].strip()=='Tokyo,'
print('Original controller two-token replay matched v30')
print('All v32 record checks passed')
