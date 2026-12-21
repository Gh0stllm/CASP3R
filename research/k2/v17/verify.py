"""Offline K2 v17 benchmark checks. Runs without the checkpoint or network."""
import json
from pathlib import Path
from statistics import mean

def load(name):
    return json.loads(Path(name+'.json').read_text())

def total(row,k):return sum(s[k] for s in row['steps'])

def report(label,row):
    t=row['steps']
    gen=[s for s in t if s['emitted'] is not None]
    assert [s['emitted'] for s in gen]==row['tokens']
    assert 0<row['first_wall']<=row['wall_seconds']
    assert all(s['ids']==[prev['emitted']] for prev,s in zip(gen,gen[1:]))
    assert all(s['projection_reads']+s['feature_reads']==s['eth_calls'] for s in t)
    assert row['wall_seconds']>=sum(s['seconds']+s['audit_seconds'] for s in t)
    print(label,repr(row['answer']),dict(calls=total(row,'eth_calls'),posts=total(row,'http_posts'),
          first_wall=round(row['first_wall'],4),later_compute=round(mean(s['seconds'] for s in gen[1:]),4),
          wall_per_token=round(row['wall_seconds']/len(gen),4)))

def check():
    if not __debug__:raise RuntimeError('Python assertions required')
    baseline=load('../v16/results/memo1')
    extended=load('../v16/results/memo8')
    cpu=load('../v16/results/extended_cpu')
    tight=load('results/tight')
    data={}
    for name in ['trial','anvil','wide','tight','tight8','standard','bag']:
        d=data[name]=load('results/'+name)
        stock=name in ('anvil','standard')
        assert d['engine']==('anvil' if stock else 'fast')
        assert d.get('profile','pilot')==('pilot' if name in ('trial','anvil') else 'wide' if name=='wide' else 'tight')
        for k in ['chain','root','checkpoint','norm','dictionary','code','cap']:assert d[k]==baseline[k]
        assert d['contracts']['128']==baseline['code']
        assert d['contracts']['130']==tight['contracts']['130']
        assert d['contracts']['129']==(baseline if name in ('trial','anvil') else tight)['contracts']['129']
        assert len(d['runs'])==(2 if name in ('trial','wide','tight') else 1)
        for idx,row in enumerate(d['runs']):
            report(name,row)
            for t in row['steps']:
                if stock:
                    assert t['eth_calls']==t['http_posts']
                else:
                    assert t['http_posts']==t['transport_groups']
                    assert 0<t['peak']<d['cap']
                    assert t['fused_products']>0
            if name=='bag':
                reference=load('results/bag_cpu')
                assert reference['prompt']=='<|begin_of_text|>'+row['prompt']
                assert reference['tokens']==row['tokens']
                assert len(row['steps'])==11 and len(row['tokens'])==8
                assert [len(t['ids']) for t in row['steps'][:4]]==[6,6,6,2]
                assert all(t['emitted'] is None for t in row['steps'][:3])
                continue
            old=(extended if name=='tight8' else baseline)['runs'][idx]
            for k in ['prompt','tokens','answer']:assert row[k]==old[k]
            assert len(row['steps'])==len(old['steps'])
            for t,s in zip(row['steps'],old['steps']):
                for k in ['ids','emitted','products','feature_calls','pages','hashes']:assert t[k]==s[k]
            if stock:
                control=data['trial' if name=='anvil' else 'tight']['runs'][0]
                for t,s in zip(row['steps'],control['steps']):
                    for k in ['eth_calls','projection_reads','feature_reads','raw_bytes','matrix_calls','gas_inside']:
                        assert t[k]==s[k],k
            if name=='tight8':
                assert row['tokens']==cpu['tokens'] and cpu['prompt']==row['prompt']
                assert [t['eth_calls'] for t in row['steps']]==[690]+[410]*7
    for d,base in [(tight,baseline),(data['tight8'],extended)]:
        for x,y in zip(d['runs'],base['runs']):
            print('Reduction %', {k:round(100*(1-total(x,k)/total(y,k)),3)
                  for k in ['eth_calls','http_posts','evm_gas','io_bytes']})
    nested=load('results/nested')
    assert len(nested)==15 and [t['status'] for t in nested]==[0,0,1,1,1]*3
    print('Saved records agree.')
if __name__=='__main__':check()
