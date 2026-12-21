"""Check the included local records without external services or the model."""
import struct,hashlib,json,math
from pathlib import Path
base=Path('results')
def get(name):return json.loads((base/(name+'.json')).read_text())
def summary(row):
    return dict(completion=row.get('answer',row.get('completion')),first=row['steps'][0]['seconds'],
        seconds=sum(t['seconds'] for t in row['steps']),
        calls=sum(t['matrix_calls']+t['feature_calls'] for t in row['steps']),
        projection_inner_gas=sum(t['gas_inside'] for t in row['steps']),
        above_50m=sum(t['over_50m'] for t in row['steps']))
def main():
    assert __debug__
    d=get('rpc')
    assert d['chain']==31337 and d['start']==d['end']
    if (base/'index.bin').exists():
        ix=list(struct.iter_unpack('>QHH32s',(base/'index.bin').read_bytes()))
        assert len(ix)==8028 and sum(c*r*2 for _,c,r,_ in ix)==d['weight_bytes']==1959002112
        leaves=[p[3] for p in ix]+[bytes(32)]*164
        while len(leaves)>1:
            leaves=[hashlib.sha256(leaves[i]+leaves[i+1]).digest() for i in range(0,len(leaves),2)]
        assert leaves[0].hex()==d['root']=='6c2230f53bb8d389974e6622f6b61531647e17affdb430d51073e2a3ed8e3f34'
    else:print('Index check skipped. Run index.py after obtaining the checkpoint.')
    assert 'OutOfGas' in d['standard'] and 'execution reverted: proof' in d['proof']
    assert d['cap']>d['sample_gas']>50_000_000
    ref=get('bos_probes')
    assert len(d['runs'])==len(ref)==2
    for i,(row,old) in enumerate(zip(d['runs'],ref)):
        assert row['tokens']==old['tokens']==get(f'bos{i}_cpu')['tokens']
        assert row['answer']==old['completion'] and row['prompt']==old['prompt']
        assert len(row['steps'])==2
        for j,(t,p) in enumerate(zip(row['steps'],old['steps'])):
            for field in ('ids','emitted','hashes','feature_calls','products'):
                assert t[field]==p[field]
            assert t['emitted']==row['tokens'][j]
            assert t['matrix_calls']>0 and t['over_50m']>0
            assert t['max_inside']<d['cap']
            assert t['pages']==(7224*3+804 if j==0 else 8028)
            assert t['mode']=='eth_call'
        print(row['prompt'],summary(row))
    values=get('values')
    assert values['dictionary']==d['dictionary'] and values['weights']==979501056
    small=get('custom')
    a=small['setup']
    for field in ('code','checkpoint','root','dictionary','norm','weight_bytes'):
        assert a[field]==d[field]
    assert a['standard']=='accepted' and a['cap']==50_000_000 and a['pages_per_call']==5
    run=small['runs'][0]
    assert run['tokens']==ref[0]['tokens'] and run['completion']==ref[0]['completion']
    assert len(run['steps'])==2
    for step,original in zip(run['steps'],d['runs'][0]['steps']):
        for field in ('hashes','emitted','ids','pages','products','feature_calls'):
            assert step[field]==original[field]
        assert step['over_50m']==0 and step['max_inside']<a['cap'] and step['matrix_calls']>original['matrix_calls']
    print('Smaller batches',summary(run))
if __name__=='__main__':main()
