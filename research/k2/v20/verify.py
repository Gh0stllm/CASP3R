"""Check committed records and recompute metrics. Does not run a model."""
import json
from pathlib import Path


def load(name):
    return json.loads(Path(name+'.json').read_text())


def verify():
    if not __debug__:
        raise RuntimeError('Run without -O')
    ref = load('../v19/results/uniform8')
    prev = ref['runs'][0]
    base = load('../v18/results/scheduled')
    spec = load('results/layout')
    assert spec['checkpoint'] == ref['checkpoint'] == base['checkpoint']
    assert spec['original_root'] == ref['original_root'] == base['original_root']
    assert spec['tiles'] == 320640 and spec['tile_columns'] == 192
    assert spec['weights'] == ref['weights'] == 979501056
    assert spec['max_tile_bytes'] <= 24576 and spec['groups'] == 8172
    assert spec['root'] in Path('src/Tiles.sol').read_text()
    for key in ['code_bytes','tiles']:
        print(key, spec[key], 'saved %', round(100*(1-spec[key]/ref[key]), 2))
    prior_reads = sum(s['eth_calls'] for s in prev['steps'])
    signed = load('results/shape8')
    for file, schedule, long, batch, stream in [
        ('shape8','shape',True,False,False), ('balanced8','balanced',True,False,False),
        ('batch','shape',False,True,True), ('batch8','shape',True,True,False),
    ]:
        data = load('results/'+file)
        for key, val in spec.items():
            assert data[key] == val
        assert data['schedule'] == schedule and data.get('stream',False) == stream
        assert data.get('batch',False) == batch and data['workers'] == 10
        assert data['node'] == ref['node'] and data['engine'] == 'anvil'
        assert data['chain'] == 31337 and data['start'] == data['end']
        assert data['accounts'] == spec['tiles'] and data['cap'] == 50_000_000
        assert not data['memo_pages'] and data['norm'] == ref['norm']
        assert data['code'] == data['contracts']['128'] == signed['code']
        for k in ('129','130'):
            assert data['contracts'][k] == ref['contracts'][k]
        assert len(data['checks']) == 3 and all(x['tamper_reverted'] for x in data['checks'])
        if schedule == 'shape':
            assert data['checks'] == signed['checks']
        expected = ref if long else base
        assert len(data['runs']) == len(expected['runs'])
        for i, (r, old) in enumerate(zip(data['runs'],expected['runs'])):
            assert r['tokens'] == old['tokens'] == [s['emitted'] for s in r['steps']]
            assert r['prompt'] == old['prompt'] and r['answer'] == old['answer']
            steps = r['steps']
            assert len(steps) == (8 if long else 2)
            if not long:
                assert r['tokens'] == load(f'../v15/results/bos{i}_cpu')['tokens']
            for j,(s,t) in enumerate(zip(steps,old['steps'])):
                for k in ('hashes','ids','emitted','products','pages','feature_calls'):
                    assert s[k] == t[k], (file,i,j,k)
                assert s['mode'] == 'eth_call' and s['projection_reads'] == s['matrix_calls']
                assert s['eth_calls'] == s['projection_reads'] + s['feature_reads']
                assert 0 < s['max_inside'] < data['cap']
                assert s['gas_inside'] < prev['steps'][j]['gas_inside']
                assert s['eth_calls'] < prev['steps'][j]['eth_calls']
                assert 0 < s['http_posts'] <= s['eth_calls']
                assert (s['http_posts'] < s['eth_calls']) == batch
                if schedule == 'shape' and (long or i == 1):
                    for k in ('raw_bytes','eth_calls','gas_inside','max_inside','hashes'):
                        assert s[k] == signed['runs'][0]['steps'][j][k],k
            assert r['wall_seconds'] >= sum(s['seconds']+s['audit_seconds'] for s in steps)
            follow = (r['wall_seconds']-r['first_wall'])/(len(steps)-1)
            reads = sum(s['eth_calls'] for s in steps)
            print(file,repr(r['answer']), 'setup',round(data['setup'],3),
                  'first',round(r['first_wall'],3),'follow mean',round(follow,3),
                  'wall',round(r['wall_seconds'],3),'calls',reads,
                  'posts',sum(s['http_posts'] for s in steps),
                  'next gas',steps[1]['gas_inside'])
            if long:
                print('call reduction %',round(100*(1-reads/prior_reads),2),
                      'time reduction %',round(100*(1-r['wall_seconds']/prev['wall_seconds']),2))


if __name__ == '__main__':
    verify()
