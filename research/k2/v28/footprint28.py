"""Illustrative data-only creation estimates. Reuse v22's creation prefix, check against v28."""
from student import *
def cost(raw):
    n=len(raw)+1
    init=b'\x61'+n.to_bytes(2,'big')+bytes.fromhex('80600a5f395ff300')+raw
    words=(n+31)//32
    data=16*len(init)-12*init.count(0)
    return 53000+data+2*((len(init)+31)//32)+16+6*words+words**2//512+200*n

def fees(blob):
    return [cost(blob[j:j+24575]) for j in range(0,len(blob),24575)]

def main():
    def record(name):return json.loads((here/'results'/(name+'.json')).read_text())
    assert fees((scratch/'student.bin').read_bytes())==record('packed')['deploy']['page_gas']
    result={}
    for name in ('transfer','transfer256_cross','transfer512','transfer512_cross'):
        info=record(name)['fit']
        file="transfer-%d-%d.npz"%(info['rank'],info['interact'])
        with np.load(scratch/file) as w:
            parts=[w[k].tobytes() for k in ('emb','out','bridge')]
            assert list(map(hsh,parts))==[info['hashes'][k] for k in ('emb','out','bridge')]
        blob=b''.join(parts)
        gas=fees(blob)
        assert info['bytes']==len(blob)
        result[name]=dict(bytes=len(blob),pages=len(gas),data_gas=sum(gas),data_eth_at_005_gwei=sum(gas)*5/10**11)
    print(result)
    save('footprint',result)
if __name__=='__main__':main()
