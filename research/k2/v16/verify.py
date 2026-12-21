"""Reconcile saved v16 evidence with v15. Offline record checks, no execution."""
import json,statistics
from pathlib import Path
def read(name):return json.loads(Path('results',name+'.json').read_text())
def check():
    assert __debug__
    ref=json.loads(Path('../v15/results/rpc.json').read_text())
    a=read('system')
    assert len(a['checks'])==19 and {r['status'] for r in a['checks']}=={0,1,2}
    fields=['hashes','ids','emitted','feature_calls','products','pages']
    extra=['matrix_calls','eth_calls','gas_inside','max_inside','evm_gas','peak']
    def compare(l,r,more=False):
        for k in fields+(extra if more else []):assert l[k]==r[k],k
    def report(d):
        seq=d['steps'];num=len(seq);total=sum(t['eth_calls'] for t in seq)
        print(d['answer'],dict(tokens=num,calls=total,posts=sum(t['http_posts'] for t in seq),
            first=round(seq[0]['seconds'],4),decode_mean=round(statistics.mean(s['seconds'] for s in seq[1:]),4),
            wall_average=round(d['wall_seconds']/num,4)))
    for name in ['test32','grouped','system','parallel','control','extended']:
        d=read(name);print(name)
        assert d['root']==ref['root'] and d['code']==ref['code'] and d['checkpoint']==ref['checkpoint']
        assert d['contracts']==a['contracts'] and d['fast']==(name!='control')
        if name not in ('extended','control'):assert a['checks']==d['checks']
        assert len(d['runs'])==(1 if name in ('control','extended') else 2)
        for j,row in enumerate(d['runs']):
            idx=1 if name=='extended' else j
            old=ref['runs'][idx]
            assert row['prompt']==old['prompt']
            assert row['tokens'][:2]==old['tokens']
            assert row['tokens']==[s['emitted'] for s in row['steps']]
            assert len(row['tokens'])==(8 if name=='extended' else 2)
            for k,t in enumerate(row['steps']):
                if k<2:
                    compare(t,old['steps'][k])
                    compare(t,a['runs'][idx]['steps'][k],True)
                if k:assert t['ids']==[row['tokens'][k-1]]
                assert t['fused_products']==((2741108736 if k==0 else 979501056) if d['fast'] else 0)
                assert t['eth_calls']==(1304 if k==0 else 520)
            if name=='extended':
                cpu=read('extended_cpu')
                assert row['tokens']==cpu['tokens'] and cpu['prompt']==row['prompt']
                assert cpu['full_text'].endswith(row['answer'])
            if name!='test32':report(row)
    first=[]; later=[]; audited=[]; wall=[]
    for name in ('memo','memo1','memo2','memo3','memo8'):
        d=read(name)
        baseline=read('extended') if name=='memo8' else a
        assert d['fast'] and (name=='memo' or d['memo_pages'])
        for k in ('chain','cap','pages_per_call','contracts','root','checkpoint','dictionary','norm','checks'):
            assert d[k]==baseline[k],(name,k)
        assert len(d['runs'])==len(baseline['runs'])
        print(name,'setup',round(d['setup'],3))
        for row,orig in zip(d['runs'],baseline['runs']):
            for k in ('prompt','tokens','answer'):assert row[k]==orig[k]
            assert len(row['steps'])==len(orig['steps'])
            for t,old in zip(row['steps'],orig['steps']):
                compare(t,old,True)
                for k in ('http_posts','io_bytes','fused_products'):assert t[k]==old[k]
            report(row)
            if name in ('memo1','memo2','memo3'):
                x,y=row['steps']
                first.append(x['seconds'])
                audited.append(x['seconds']+x['audit_seconds'])
                later.append(y['seconds'])
                wall.append(row['wall_seconds']/2)
    for k,v in [('first',first),('first plus audit',audited),('second',later),('wall/token',wall)]:
        print(k,'min, median, max',*[round(z,4) for z in (min(v),statistics.median(v),max(v))])
    split=read('v14_split')
    custom=read('custom')
    for k in ('root','code','checkpoint','contracts','dictionary','norm'):
        assert custom[k]==a[k]
    row,=custom['runs']
    for k in ('tokens','ids','prompt'):assert row[k]==split[k]
    assert row['answer']==split['text']
    assert len(row['steps'])==len(split['steps'])==4
    for s,t in zip(row['steps'],split['steps']):
        for k in ('ids','emitted','hashes','feature_calls','products'):assert s[k]==t[k],k
    assert row['tokens']==[s['emitted'] for s in row['steps'][1:]]
    print('Split prompt matched',row['tokens'],round(row['wall_seconds']/len(row['tokens']),4))
    baseline=sum(t['matrix_calls']+t['feature_calls'] for t in ref['runs'][0]['steps'])
    print('Call reduction %',round(100*(1-1824/baseline),2))
if __name__=='__main__':check()
