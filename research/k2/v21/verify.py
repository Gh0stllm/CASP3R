"""Offline consistency checks. The full benchmark requires the actual replay."""
from decimal import Decimal
from pathlib import Path
import json
from quote import quote


def read(name):
    return json.loads(Path(name+'.json').read_text())


def main():
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    a=read('results/archive')
    p=read('results/publication')
    d=read('results/full')
    repeat=read('results/formatted')
    assert repeat['checks']==d['checks'] and repeat['setup_gas']==d['setup_gas']
    assert repeat['checkpoint']==d['checkpoint'] and repeat['root']==d['root']
    assert repeat['publication_root']==p['root'] and repeat['setup_contracts'][0]==d['setup_contracts'][0]
    m=read('results/mirror')
    base=read('../v18/results/scheduled')
    assert p['archive']==a['archive_sha256'] and p['archive_bytes']==a['archive_bytes']==1418896399
    assert a['byte_mismatches']==0
    assert a['source_sha256']==a['roundtrip_sha256']==p['checkpoint']==base['checkpoint']
    assert p['root']==d['publication_root'] and p['chain']==31337
    assert p['input_bytes']==p['archive_bytes']+548*p['transactions']+(-p['archive_bytes']%32)
    assert set(p['rejected'])=={'payload','proof','duplicate'}
    assert p['largest_gas']<=16777216
    assert all(s['gas']<=16777216 and s['size']<=24576 for s in d['setup_contracts'])
    assert len(d['setup_contracts'])==6 and not d['probe']
    assert d['root']==base['root'] and d['table']==base['table']
    assert m['root']==read('../v20/results/layout')['root'] and m['stream']
    assert d['setup_contracts'][0]['sha256']==m['contracts']['129']
    assert len(d['checks'])==3 and all(c['bad_page'] and c['bad_proof'] for c in d['checks'])
    sample=d['checks'][0]
    assert sample['bad_cache'] and sample['bytes']-sample['warm_bytes']==sample['cache_bytes']-32*sample['cache_contracts']
    for name,run in [('direct',d),('formatted',repeat),('mirror',m)]:
        assert run['checkpoint']==p['checkpoint'] and run['norm']==base['norm']
        assert run['node']==p['client'] and run['chain']==31337
        assert run['start']==run['end'] and run['cap']==50_000_000
        assert len(run['runs'])==2 and run['weights']==979501056
        for i,(r,old) in enumerate(zip(run['runs'],base['runs'])):
            cpu=read(f'../v15/results/bos{i}_cpu')
            assert r['tokens']==old['tokens']==cpu['tokens']
            assert r['prompt']==old['prompt'] and r['answer']==old['answer']
            assert len(r['steps'])==len(r['tokens'])==2
            for j,s in enumerate(r['steps']):
                for k in ['ids','products','hashes','pages','emitted','feature_calls']:
                    assert s[k]==old['steps'][j][k],k
                assert s['eth_calls']==s['feature_reads']+s['projection_reads']==s['http_posts']
                assert 0<s.get('peak_inside',s.get('max_inside'))<run['cap']
                if name!='mirror':
                    for k in ['projection_input','gas_inside','peak_inside','raw_bytes']:
                        assert s[k]==d['runs'][i]['steps'][j][k],k
                    assert s['projection_input']>=2*run['weights']
                    assert s['eth_calls']==[8251,3015][j]
            assert r['wall_seconds']>=sum(s['seconds']+s['audit_seconds'] for s in r['steps'])
            print(name,repr(r['answer']), 'wall',round(r['wall_seconds'],3),'follow-up',
                  round(r['wall_seconds']-r['first_wall'],3),'reads',sum(s['eth_calls'] for s in r['steps']))
    assert quote(Decimal('0.05'))==57062190120


if __name__=='__main__':
    main()
