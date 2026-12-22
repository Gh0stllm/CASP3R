"""Apply the v27 data-only page estimator to each standalone archive."""
from cubes import *
def pages(path):
    count=total=gas=0
    with path.open('rb') as f:
        for b in iter(lambda:f.read(24575),b''):
            count+=1
            size=len(b)+1
            total+=size
            words=(size+31)//32
            zeros=b.count(0)+1+size.to_bytes(2,'big').count(0)
            gas+=53000+16*(size+10)-12*zeros+2*((size+41)//32)+16+6*words+words**2//512+200*size
    return dict(pages=count,page_bytes=total,creation_gas=gas,eth_at_005=gas/20000000000)
if __name__=='__main__':
    out={}
    for key in ['plain','tree','sparse','pruned']:
        path=store/(key+'.k2')
        assert digest(path)==json.loads((here/'results'/(key+'_archive.json')).read_text())['sha256']
        out[key]=pages(path)
    print(out)
    save('cost',out)
