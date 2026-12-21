"""Private chain setup and control run. No public endpoint or external signer."""
from contextlib import contextmanager
from pathlib import Path
import json, os, subprocess, sys, time
here = Path(__file__).resolve().parent
old = here.parent/'v20'
sys.path.insert(0, str(old))
try:
    os.chdir(old)
    import replay as v
finally:
    os.chdir(here)
from replay import Run, evm, u, slot, sha, live, torch, clock, cache, np, artifact
torch.set_num_threads(1)
CAP = 900_000_000_000
spec = json.loads(v.tiles.manifest.read_text())
control = json.loads((old/'results/batch.json').read_text())
assert __debug__ and spec['checkpoint'] == control['checkpoint']

@contextmanager
def chain():
    cmd = ['anvil','--host','127.0.0.1','--port',str(evm.port),'--chain-id','31337',
           '--gas-limit',str(CAP),'--hardfork','osaka','--silent','--prune-history']
    proc = subprocess.Popen(cmd,stdout=subprocess.DEVNULL)
    try:
        for _ in range(2000):
            if proc.poll() is not None:
                raise RuntimeError('Anvil stopped')
            try:
                assert evm.rpc('eth_chainId') == '0x7a69'
                break
            except OSError:
                time.sleep(.005)
        else:
            raise TimeoutError
        evm.acct = evm.rpc('eth_accounts')[0]
        yield
    finally:
        proc.terminate()
        proc.wait(timeout=15)

class Trace(v.Tuned):
    def layer(self,i,x):
        offset=len(self.kv[i])
        y=super().layer(i,x)
        for j,row in enumerate(y):
            self.trace[offset+j].append(sha(live.q64(row)+live.q64(self.kv[i][offset+j])).hex())
        return y
    def argmax(self,logits):
        self.logits.append(sha(live.q64(logits)).hex())
        return super().argmax(logits)

@torch.inference_mode()
def oracle():
    v.b.run.CAP=50_000_000
    records=[]
    with chain():
        reader=Trace(Run(single=True),'shape')
        try:
            for row in reversed(control['runs']):
                reader.trace=[[] for i in range(7)]
                reader.logits=[]
                for i,ref in enumerate(row['steps']):
                    got=reader.attempt(ref['ids'],i==0)
                    for k in ('ids','emitted','hashes','products'):
                        assert got[k]==ref[k],k
                assert all(len(t)==28 for t in reader.trace) and len(reader.logits)==2
                records.append(dict(ids=row['steps'][0]['ids'],tokens=row['tokens'],answer=row['answer'],
                                    states=reader.trace,logits=reader.logits))
                (here/'results/reference.json').write_text(json.dumps(records,indent=2)+'\n')
        finally:
            reader.rpc.close()

if __name__=='__main__':
    oracle()
