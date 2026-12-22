"""Compare two more prompts to v29 and its saved float32 reference."""
import accelerated30 as engine
import json,time
from tokenizers import Tokenizer
from bootstrap import here,cache,v29,save
def main():
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    out=[]
    engine.setup()
    select=engine.artifact(here.parent/'v25','Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    cpu=json.loads((v29/'results/cpu.json').read_text())
    prev=json.loads((v29/'results/current.json').read_text())
    assert len(cpu)==len(prev)==2
    for reference,control in zip(cpu,prev):
        ids=tok.encode('<|begin_of_text|>'+control['prompt'],add_special_tokens=False).ids
        assert ids==control['ids']==reference['ids']
        n=len(reference['tokens'])
        row=dict(name=control['name'],prompt=control['prompt'],ids=ids)
        start=time.perf_counter()
        data=bytes.fromhex(engine.encode(select,ids,n))
        status,gas,work,b=engine.provider.invoke(130,data,engine.CAP,True)
        elapsed=time.perf_counter()-start
        assert status==0 and len(b)==(6+n)*32,(status,gas)
        words=[int.from_bytes(b[i:i+32],'big') for i in range(0,len(b),32)]
        row.update(tokens=words[6:],states=b[32:64].hex(),logits=b[64:96].hex(),
                   inner_gas=words[3],accelerated=work,seconds=elapsed,cpu_agreement=words[6:]==reference['tokens'])
        for k in ('ids','states','logits','tokens','accelerated'):assert row[k]==control[k],k
        row['text']=tok.decode(row['tokens'])
        print(row['name'],row['tokens'],repr(row['text']),elapsed,flush=True)
        out.append(row)
    save('current',out)
if __name__=='__main__':main()
