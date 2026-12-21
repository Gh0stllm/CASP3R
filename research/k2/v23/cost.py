"""Price the actual immutable code pages. Low addresses are fixture-only."""
from replay23 import provision
from layout23 import here,prev,sha,evm,construction,estimate,json

def main():
    path=here/'results/cost.json'
    assert not path.exists()
    parts={}
    sample={}
    def put(i,code):
        key=hex(i>>16)
        item=parts.setdefault(key,dict(pages=0,gas=0,size=0))
        item['pages']+=1
        item['size']+=len(code)
        item['gas']+=estimate(code)
        sample.setdefault(key,code)
        if i%5500==0: sample[str(i)]=code
        if 'max' not in sample or estimate(code)>estimate(sample['max']):sample['max']=code
    info=provision(put)
    gas=sum(row['gas'] for row in parts.values())
    size=sum(row['size'] for row in parts.values())
    before=json.loads((prev/'results/footprint.json').read_text())
    results=dict(est_page_gas=gas,size=size,catalog=info['catalog'],parts=parts,
                 reduction=1-size/before['byte_count'],gas_reduction=1-gas/before['estimated_creation_gas'],
                 sample_receipts=[],one_eth_gwei=1e9/gas,scenario_eth=gas*0.05/1e9)
    with evm.anvil():
        for k,code in sample.items():
            rec=evm.send(dict(data='0x'+construction(code).hex()))
            assert evm.rpc('eth_getCode',rec['contractAddress'],'latest')=='0x'+code.hex()
            assert int(rec['gasUsed'],16)==estimate(code)
            results['sample_receipts'].append(dict(label=k,size=len(code),gas=estimate(code),sha256=sha(code).hex()))
    print(size,gas,results['scenario_eth'],results['reduction'],len(sample))
    path.write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
