"""Check recorded metrics without the checkpoint. Regenerate to verify execution."""
import json,math
from pathlib import Path
base=Path(__file__).resolve().parent
def load(path):return json.loads((base/path).read_text())
def entries(cap):
    ranks=[min(2**i,2**(16-i),cap) for i in range(17)]
    return sum(2*a*b for a,b in zip(ranks,ranks[1:]))
assert __debug__
r,g,c=[load('results/'+key+'.json') for key in ['ranks','gates','circuits']]
prior=load('../v23/results/full.json')
cost=load('../v23/results/cost.json')
assert r['checkpoint']==g['checkpoint']==c['checkpoint']==prior['checkpoint']
rows=list(r['matrices'].values())
assert len(rows)==c['tiles']==198
assert sum(x['blocks'] for x in rows)==r['tiles']==g['tiles']==16452
assert prior['parameters']-57*1536==r['values']==r['tiles']*65536==g['amplitudes']==g['inverse_checked']
assert min(x['min_rank'] for x in rows)==r['min_rank']==84
assert sum(x['full'] for x in rows)==r['full']==16421
assert r['budget_bytes']==cost['size']/cost['scenario_eth']
assert 2*r['tiles']*entries(11)==r['cap_bytes']<=r['budget_bytes']<r['next_cap_bytes']==2*r['tiles']*entries(12)
assert r['cap']==11
assert math.isclose(sum(x['kept'] for x in rows)/sum(x['energy'] for x in rows),r['weighted_upper'])
assert math.isclose(sum(x['mean_keep99']*x['blocks'] for x in rows)/r['tiles'],r['mean_keep99'])
assert len(g['nonzero_by_gate'])==17 and g['nonzero_by_gate'][-1]==g['amplitudes']
assert c['min_ranks']==[256]*8 and len(c['layouts'])==8
print('Checked',r['tiles'],'blocks,',r['full'],'full-rank. Weighted upper bound',r['weighted_upper'])
