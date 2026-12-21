"""Size and local gas model for storing the same bytes via separate creations.
Ordinary creation produces different addresses. This is not a deployment script.
"""
from fixture import here, v, evm, Run, spec, sha, json
from generate import install

def construction(code):
    assert 0<len(code)<=24576
    return b'\x61'+len(code).to_bytes(2,'big')+bytes.fromhex('80600a5f395ff3')+code

def estimate(code):
    init=construction(code)
    n=len(code)
    words=(n+31)//32
    data=16*len(init)-12*init.count(0)
    return 53000+data+2*((len(init)+31)//32)+16+6*words+words**2//512+200*n

def main():
    output=here/'results/footprint.json'
    assert not output.exists()
    info=dict(byte_count=0,pages=0,estimated_creation_gas=0,peak_gas=0,samples=[])
    samples={}
    def measure(i,code):
        gas=estimate(code)
        info['pages']+=1
        info['byte_count']+=len(code)
        info['estimated_creation_gas']+=gas
        if gas>info['peak_gas']:
            info['peak_gas']=gas
            samples['peak']=code
        if i>=0x3000000:
            samples.setdefault('data_'+hex(i>>16),code)
        elif i in (0,1,320639) or i%40000==0:
            samples['tile_'+str(i)]=code
    hashes=bytearray()
    with v.source(True) as stream:
        for i in range(spec['tiles']):
            n=int.from_bytes(stream.read(2),'big')
            code=stream.read(n)
            assert n==len(code)
            measure(i,code)
            hashes.extend(stream.read(32))
        assert not stream.read(1)
    assert sha(hashes).hex()==spec['tile_hashes_sha256'] and info['byte_count']==spec['code_bytes']
    groups,levels=v.tiles.directory_tree(hashes)
    assert levels[-1][0].hex()==spec['root']
    aux=install(Run(single=True),groups,measure)
    assert info['byte_count']==spec['code_bytes']+aux['aux_bytes']
    info.update(catalog=aux['catalog'])
    with evm.anvil():
        for k,code in samples.items():
            receipt=evm.send(dict(data='0x'+construction(code).hex()))
            stored=evm.rpc('eth_getCode',receipt['contractAddress'],'latest')
            assert stored=='0x'+code.hex()
            paid=int(receipt['gasUsed'],16)
            assert paid==estimate(code),(k,paid,estimate(code))
            info['samples'].append(dict(name=k,bytes=len(code),sha256=sha(code).hex(),local_creation_gas=paid))
    print(info['pages'],info['estimated_creation_gas'],len(samples),'local receipts matched')
    output.write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    main()
