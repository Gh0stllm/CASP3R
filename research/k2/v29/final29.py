"""Sequential comparison on one stock node with identical inputs and authenticated data."""
from replay29 import *
from checks29 import check
from layout23 import directory as prior23

def replace_projection():
    """Reuse the embedding, controller ABI and vector contract binaries for the v25 control."""
    jobs=[]
    def flush():
        if jobs:
            ans=live.send(jobs)
            assert sorted(x['id'] for x in ans if 'result' in x)==sorted(d['id'] for d in jobs)
            jobs.clear()
    def load(first,raw):
        for q in range(0,len(raw),limit):
            i=first+q//limit
            jobs.append(dict(id=i,jsonrpc='2.0',method='anvil_setCode',
                             params=[slot(i),'0x00'+raw[q:q+limit].hex()]))
            if len(jobs)==32:flush()
    ref=json.loads((v25/'results/hybrid.json').read_text())
    meta=json.loads((here.parent/'v23/results/layout.json').read_text())
    load(0x2000000,(prior23/'table.bin').read_bytes())
    load(0x2050000,(prior23/'descriptor.bin').read_bytes())
    first=0x1000000
    with (prior23/'projection.bin').open('rb') as f:
        for n in meta['sizes']:
            load(first,f.read(n))
            first+=(n+limit-1)//limit
        assert not f.read(1)
    flush()
    vec,_=deploy(v.b.previous,'Vector',control['norm'])
    dense,d=deploy(here.parent/'v23','Dense','')
    reader,r=deploy(v25,'Reader',ref['root'])
    args=u(int(vec,16)).hex()+ref['catalog']+u(int(dense,16)).hex()+d['runtime_sha256']
    args+=u(int(reader,16)).hex()+r['runtime_sha256']
    model,_=deploy(v25,'Hybrid',args)
    return model

def main():
    with chain():
        t=clock()
        info,dense,model=setup('Twin')
        info['setup_seconds']=clock()-t
        info['checks']=check(dense)
        ref=json.loads((v25/'results/hybrid.json').read_text())['prediction']
        info['prediction']=predict(model,ref)
        save('twin',info)
        # Reuse the same node and measure outputs sequentially.
        cases=json.loads((here.parent/'v23/results/full.json').read_text())['runs']
        info['continued']=[]
        for r in cases:
            info['continued'].append(predict(model,r))
            save('twin',info)
        baseline=replace_projection()
        control_run=predict(baseline,ref)
        assert control_run['inner_gas']==ref['inner_gas']
        save('baseline',control_run)
if __name__=='__main__':main()
