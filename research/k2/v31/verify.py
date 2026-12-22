"""Standard library checks over the published records. Does not execute inference."""
import json,math
from pathlib import Path
here=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('enable assertions')
def read(key,v=31):return json.loads((here.parent/f'v{v}/results/{key}.json').read_text())
previous=read('precise_repair',27)
expected=previous['checkpoint']
assert expected==read('audit',30)['checkpoint']
sim=read('simulation')
assert sim['checkpoint']==expected
assert sim['shape']==[4,8,8] and math.prod(sim['shape'])==2**sim['qubits']==256
assert sim['sampled']==sim['cubes']*256 and sim['cubes']==7*7*64
assert sim['full_numerical_rank_at_1e_10']==sim['cubes'] and sim['smallest_singular']>1e-10
runs=sim['methods']
assert sorted(map(int,runs))==[0,7,56,63,192,199,248,255]
for key,m in runs.items():
    assert m['bits_per_weight']==m['tree_bits']/sim['sampled']
    assert 0<m['symbols']<=sim['sampled']
    if int(key):assert m['tree_bits']>runs['0']['tree_bits']
sizes={}
costs=read('cost')
for mode in ['plain','tree','sparse','pruned']:
    a,r=read(mode+'_archive'),read(mode+'_restore')
    cost=costs[mode]
    assert a['metadata_bytes']==20+sum(a[k] for k in ['header','scales','octree','frequencies'])
    assert a['sha256']==r['archive_sha256'] and r['checkpoint']==expected
    assert r['restored_bytes']==2*r['parameters']+29320 and r['parameters']==1078285824
    assert a['archive_bytes']<previous['total_bytes']
    assert cost['pages']==math.ceil(a['archive_bytes']/24575)
    assert cost['page_bytes']==a['archive_bytes']+cost['pages']
    assert cost['eth_at_005']==cost['creation_gas']/2e10
    if mode=='plain':assert a['octree']==0
    else:
        t=read(mode)
        assert t['total']==880803840 and t['total']>t['changed']>0
        assert t['raw_bytes']==t['total']//4096+8*t['splits']
        assert t['compressed_bytes']==a['octree']
    sizes[mode]=a['archive_bytes']
print('Compared to the same coder without a tree', {k:n-sizes['plain'] for k,n in sizes.items()})
replay=read('recovered')
assert replay['checkpoint']==expected
assert replay['archive_sha256']==read(replay['mode']+'_archive')['sha256']
assert replay['answers']==read('answers',27)['original']
assert replay['matches']==len(replay['answers']['tokens'])==16
assert replay['tokens']==sum(map(len,replay['answers']['tokens']))==64
print('Best archive',min(sizes,key=sizes.get),min(sizes.values()),'bytes saved vs v27',previous['total_bytes']-min(sizes.values()))
print('All v31 checks passed')
