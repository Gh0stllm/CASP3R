"""Two additional prompts. Compare against v15 float32 and v25's fixed-point reference."""
import sys,os,json,time,subprocess
from pathlib import Path
from tokenizers import Tokenizer
here=Path(__file__).resolve().parent
cache=Path(os.environ['K2CACHE'])
samples=[('code','def square(number):\n    return',5),
         ('sequence','3, 6, 12, 24,',4)]
def main(mode):
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    out=[]
    if mode=='previous':
        sys.path.insert(0,str(here.parent/'v25'))
        import accelerated as engine
    elif mode=='current':
        import accelerated29 as engine
    else: assert mode=='cpu'
    if mode!='cpu':
        engine.setup()
        select=engine.artifact(here.parent/'v25','Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    for name,prompt,n in samples:
        text='<|begin_of_text|>'+prompt
        ids=tok.encode(text,add_special_tokens=False).ids
        row=dict(name=name,prompt=prompt,ids=ids)
        if mode=='cpu':
            folder=cache/'v29'
            env=dict(os.environ,NAME=name,STEPS=str(n),PROMPT=text)
            subprocess.run([sys.executable,'-B',str(here.parent/'v15/reference.py')],env=env,cwd=folder,check=True)
            ref=json.loads((folder/'results'/(name+'_cpu.json')).read_text())
            row.update(tokens=ref['tokens'],steps=ref['steps'])
        else:
            expected=json.loads((here/'results/cpu.json').read_text())[len(out)]
            assert ids==expected['ids']
            n=len(expected['tokens'])
            start=time.perf_counter()
            data=bytes.fromhex(engine.encode(select,ids,n))
            status,gas,work,b=engine.provider.invoke(130,data,engine.CAP,True)
            elapsed=time.perf_counter()-start
            assert status==0 and len(b)==(6+n)*32,(status,gas)
            words=[int.from_bytes(b[i:i+32],'big') for i in range(0,len(b),32)]
            row.update(tokens=words[6:],states=b[32:64].hex(),logits=b[64:96].hex(),
                       inner_gas=words[3],accelerated=work,seconds=elapsed,cpu_agreement=words[6:]==expected['tokens'])
            if mode=='current':
                control=json.loads((here/'results/previous.json').read_text())[len(out)]
                for k in ('ids','states','logits','tokens','accelerated'):assert row[k]==control[k],k
        row['text']=tok.decode(row['tokens'])
        print(mode,row['name'],row['tokens'],repr(row['text']),row.get('seconds'),flush=True)
        out.append(row)
    (here/'results'/(mode+'.json')).write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main(sys.argv[1])
