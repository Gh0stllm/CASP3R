"""Fresh two-token predictions. Compare the private accelerated call with CPU."""
from accelerated26 import setup,provider,here,previous,artifact,encode,v,CAP,time,json

def main():
    out=here/'results/comparison.json'
    assert __debug__ and not out.exists()
    info=setup()
    tok=v.Tokenizer.from_file(str(v.cache/'tokenizer.json'))
    selector=artifact(previous,'Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    info['runs']=[]
    for name in ['geography','arithmetic']:
        ref=json.loads((here/'results'/(name+'_cpu.json')).read_text())
        ids=tok.encode(ref['prompt'],add_special_tokens=False).ids
        data=bytes.fromhex(encode(selector,ids,2))
        start=time.perf_counter()
        status,gas,work,b=provider.invoke(130,data,CAP,True)
        elapsed=time.perf_counter()-start
        assert not status and len(b)==256
        words=[int.from_bytes(b[i:i+32],'big') for i in range(0,len(b),32)]
        row=dict(name=name,ids=ids,tokens=words[6:],states=b[32:64].hex(),logits=b[64:96].hex(),
                 inner_gas=words[3],accelerated=work,seconds=elapsed,cap=CAP,
                 text=tok.decode(ids+words[6:]))
        print(row)
        info['runs'].append(row)
    out.write_text(json.dumps(info,indent=2)+'\n')
if __name__=='__main__':main()
