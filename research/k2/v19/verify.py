"""Check the recorded measurements and their independent references offline."""
from pathlib import Path
import json
from statistics import median

def read(name):
    return json.loads(Path(name+'.json').read_text())


def verify():
    if not __debug__:
        raise RuntimeError('Enable Python assertions')
    base = read('../v18/results/scheduled')
    long = read('../v17/results/tight8')
    original = read('../v15/results/rpc')
    manifest = read('results/layout')
    assert manifest['weights'] == 979501056
    assert manifest['original_root'] == original['root']
    assert manifest['checkpoint'] == original['checkpoint']
    for i, r in enumerate(base['runs']):
        assert r['tokens'] == read(f'../v15/results/bos{i}_cpu')['tokens']
    for name, schedule, uniform, length in [
        ('compiled', 'compiled', False, 2), ('tuned', 'shape', False, 2),
        ('balanced8', 'balanced', False, 8), ('uniform8', 'shape', True, 8),
        ('uniformBalanced8', 'balanced', True, 8),
    ]:
        d = read('results/'+name)
        spec = read('results/uniform') if uniform else manifest
        for k, v in spec.items():
            assert d[k] == v, k
        for k in ['original_root', 'checkpoint', 'weights', 'groups', 'tiles']:
            assert d[k] == manifest[k], k
        assert d['tiles'] == d['accounts'] == 478272 and d['max_tile_bytes'] <= 24576
        assert d['code'] == d['contracts']['128']
        assert d['kernel'] == ('uniform' if uniform else 'tiles')
        assert d.get('schedule','compiled') == schedule
        assert d['cap'] == (500_000_000 if schedule=='compiled' else 50_000_000)
        assert d['node'] == base['node'] and d['engine'] == 'anvil'
        assert d['chain'] == 31337 and d['start'] == d['end'] and not d['memo_pages']
        assert d['norm'] == base['norm']
        for k in ['129','130']:
            assert d['contracts'][k] == base['contracts'][k]
        assert len(d['checks']) == 3 and all(t['tamper_reverted'] and 0<t['gas']<d['cap'] for t in d['checks'])
        refs = (base if length==2 else long)['runs']
        assert len(d['runs']) == len(refs)
        for i, (r, ref) in enumerate(zip(d['runs'],refs)):
            assert r['tokens'] == ref['tokens'] == [s['emitted'] for s in r['steps']]
            assert r['prompt'] == ref['prompt'] and r['answer'] == ref['answer']
            assert len(r['steps']) == len(ref['steps']) == length
            old = base['runs'][i if length==2 else 1]
            for j,(s,t) in enumerate(zip(r['steps'],ref['steps'])):
                for k in ('hashes','ids','emitted','products','pages','feature_calls'):
                    assert s[k] == t[k], k
                    if j < 2:
                        assert s[k] == old['steps'][j][k]
                assert s['eth_calls'] == s['http_posts'] == s['projection_reads']+s['feature_reads']
                assert s['projection_reads'] == s['matrix_calls']
                assert 0 < s['max_inside'] < d['cap']
                assert 0 < s['gas_inside'] < old['steps'][int(j>0)]['gas_inside']
            steps = r['steps']
            assert r['wall_seconds'] >= sum(s['seconds']+s['audit_seconds'] for s in steps)
            follow = steps[1:]
            avg = (r['wall_seconds']-r['first_wall'])/len(follow)
            print(name, repr(r['answer']), 'setup', round(d['setup'],3),
                  'first wall', round(r['first_wall'],3), 'follow wall avg', round(avg,3),
                  'follow compute median', round(median(s['seconds'] for s in follow),3),
                  'total wall', round(r['wall_seconds'],3), 'reads', sum(s['eth_calls'] for s in steps),
                  'follow reads', follow[0]['eth_calls'], 'follow gas', follow[0]['gas_inside'],
                  'gas reduction %', round(100*(1-follow[0]['gas_inside']/old['steps'][1]['gas_inside']),2))


if __name__ == '__main__':
    verify()
