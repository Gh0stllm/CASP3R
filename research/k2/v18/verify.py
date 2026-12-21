"""Offline consistency check. Use the replay instructions for actual inference."""
import json
from pathlib import Path
from schedule import EXPECTED

def read(stem):
    return json.loads(Path(stem+'.json').read_text())

def total(row,key):
    return sum(step[key] for step in row['steps'])

def compare():
    if not __debug__:raise RuntimeError('Enable Python assertions')
    baseline=read('../v15/results/rpc')
    small=read('../v15/results/custom')
    layout=read('results/layout')
    assert layout['original_root']==baseline['root']
    assert layout['weight_bytes']==baseline['weight_bytes']==2*layout['weights']
    assert layout['table_bytes']==8*layout['values'] and layout['base']+layout['table_bytes']<=65536
    scheduled=read('results/scheduled')
    assert scheduled['code']=='ec1fad89af88452635d64c031655d7ceb5612609e04b57d4b3ff8d3dd8fec37b'
    for name,pages,cap in [('stripes',12,500),('scheduled',12,500),('cap50',8,50),('balance',32,500),
                           ('isolated50',8,50),('isolatedBalance',32,500)]:
        d=read('results/'+name)
        for k,v in layout.items():assert d[k]==v,k
        assert d['engine']=='anvil' and d['node']==baseline['node'] and d['chain']==31337
        assert d['start']==d['end'] and not d['memo_pages']
        assert d['pages_per_call']==pages and d['cap']==cap*1000000
        assert d.get('balance',False)==(name in ('balance','isolatedBalance'))
        assert d['norm']==baseline['norm'] and d['checkpoint']==baseline['checkpoint']
        assert d['contracts']['128']==d['code']==(EXPECTED if name=='stripes' else scheduled['code'])
        for k in ['129','130']:assert d['contracts'][k]==read('../v17/results/standard')['contracts'][k]
        assert len(d['checks'])==3 and all(x['tamper_reverted'] and 0<x['gas']<d['cap'] for x in d['checks'])
        assert len(d['runs'])==(2 if name=='scheduled' else 1)
        for i,r in enumerate(d['runs']):
            prior=baseline['runs'][i]
            assert r['prompt']==prior['prompt'] and r['tokens']==prior['tokens']==read('../v15/results/bos%d_cpu'%i)['tokens']
            assert r['answer']==prior['answer'] and len(r['steps'])==len(r['tokens'])==2
            assert [s['emitted'] for s in r['steps']]==r['tokens']
            for s,t in zip(r['steps'],prior['steps']):
                for k in ['hashes','emitted','ids','pages','products','feature_calls']:assert s[k]==t[k], k
                assert s['eth_calls']==s['http_posts']==s['projection_reads']+s['feature_reads']
                assert s['projection_reads']==s['matrix_calls']
            assert r['wall_seconds']>=total(r,'seconds')+total(r,'audit_seconds')
            base=small['runs'][0] if cap==50 else prior
            old_calls=total(base,'matrix_calls')+total(base,'feature_calls')
            def pct(k):return round(100*(1-total(r,k)/total(base,k)),2)
            if name in ('balance','cap50'):
                print(name, 'concurrent control only, timing excluded')
                continue
            if name in ('isolated50','isolatedBalance'):
                repeat=read('results/'+('cap50' if cap==50 else 'balance'))
                assert d['checks']==repeat['checks']
                for a,b in zip(r['steps'],repeat['runs'][0]['steps']):
                    for k in ('gas_inside','pages','eth_calls','raw_bytes','hashes','emitted'):
                        assert a[k]==b[k],k
            print(name,repr(r['answer']),dict(wall=round(r['wall_seconds'],3),compute=round(total(r,'seconds'),3),
                   wall_per_token=round(r['wall_seconds']/2,3),reads=total(r,'eth_calls'),
                   projection_gas=total(r,'gas_inside'),time_saved_pct=pct('seconds'),
                   projection_saved_pct=pct('gas_inside'),reads_saved_pct=round(100*(1-total(r,'eth_calls')/old_calls),2)))
    samples=read('results/differential')
    assert {s['width'] for s in samples}=={1536,2048,5120}
    assert all(s['gas'][0]>s['gas'][1]>0 for s in samples)
    print('Records agree. Matrix rows checked separately',sum(s['rows'] for s in samples))
if __name__=='__main__':compare()
