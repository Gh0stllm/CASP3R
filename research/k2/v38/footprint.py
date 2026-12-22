"""Estimate factory cost from the actual byte mix and the v32 local receipts."""
from fixture38 import old,prev,preload,base,sha,json,save
import hashlib
def measure(provision):
    ranges={}
    def add(address,b):
        if address<0x1000000:return
        assert b[0]==0 and 2<=len(b)<=24576
        ranges.setdefault(address>>16,[]).append((address,b))
    provision(add)
    digest=hashlib.sha256()
    pages=size=tx=wire=zeros=0
    data=bytearray()
    # Mirror the v32 batch order even though test state uses synthetic addresses.
    def flush():
        nonlocal tx,wire,zeros
        digest.update(data)
        tx+=1
        wire+=len(data)
        zeros+=data.count(0)
        data.clear()
    for prefix in (0x200,0x205,0x100,0x302,0x303,0x304,0x400,0x500,0x5ff,0x206):
        group=sorted(ranges.pop(prefix))
        for i,(a,b) in enumerate(group):
            assert a==group[0][0]+i
            pages+=1
            size+=len(b)
            if not data:data.extend(pages.to_bytes(2,'big'))
            data.extend(len(b).to_bytes(2,'big')+b)
            if pages%3==0:flush()
    if data:flush()
    assert not ranges
    return dict(pages=pages,page_bytes=size,transactions=tx,input_bytes=wire,zero_bytes=zeros,
                sha256=digest.hexdigest(),deposit=200*size,calldata=16*wire-12*zeros,
                fixed=32000*pages+21000*tx)

def main():
    def saved(v,n):
        return json.loads((base.parent/f'v{v}/results/{n}.json').read_text())
    ref=saved(32,'layout')
    receipts=saved(32,'deployment')
    origin=measure(prev.provision)
    assert all(origin[k]==ref[k] for k in ['input_bytes','sha256','transactions','page_bytes'])
    measured=receipts['gas']
    def subtotal(x):return x['deposit']+x['calldata']+x['fixed']
    residual=measured-subtotal(origin)
    assert residual>0
    result={'reference':origin,'measured_v32_pages':measured,'residual_v32':residual}
    for version,loader in [(37,old.preload),(38,preload)]:
        row=measure(loader)
        row['estimated_page_gas']=subtotal(row)+round(residual*row['page_bytes']/origin['page_bytes'])
        result['v'+str(version)]=row
        print(version,row,flush=True)
    save('footprint',result)
if __name__=='__main__':main()
