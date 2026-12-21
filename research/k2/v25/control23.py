"""Local comparison against v23. Requires its optional revm runner."""
import json,os,sys,time
from pathlib import Path
here=Path(__file__).resolve().parent
prev=here.parent/'v23'
sys.path.insert(0,str(prev))
os.chdir(prev)
from fast import preload,provider,artifact,CAP,encode,v
dest=here/'results/control23.json'
assert __debug__ and not dest.exists()
info=preload()
tok=v.Tokenizer.from_file(str(v.cache/'tokenizer.json'))
ids=tok.encode('<|begin_of_text|>Hello',add_special_tokens=False).ids
selector=artifact(prev,'Model')['methodIdentifiers']['generate(uint256[],uint256)']
data=bytes.fromhex(encode(selector,ids,1))
start=time.perf_counter()
status,gas,work,buf=provider.invoke(130,data,CAP,True)
elapsed=time.perf_counter()-start
assert status==0 and len(buf)==224 and int.from_bytes(buf[160:192],'big')==1
info.update(backend='v23 custom revm',ids=ids,tokens=[int.from_bytes(buf[192:],'big')],
            states=buf[32:64].hex(),logits=buf[64:96].hex(),inner_gas=int.from_bytes(buf[96:128],'big'),
            seconds=elapsed,accelerated=work)
assert info['tokens']==json.loads((here/'results/hello_cpu.json').read_text())['tokens']
print(info)
dest.write_text(json.dumps(info,indent=2)+'\n')
