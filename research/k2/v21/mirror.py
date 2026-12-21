"""Optional local v20 execution of the checkpoint recovered from v21 inputs.

The fast path explicitly provisions a private development state. Its output
is checked against the distinct v21 proof-carrying route.
"""
from pathlib import Path
import hashlib, json, os, subprocess, sys, tempfile

here=Path(__file__).resolve().parent
assert __debug__ and Path.cwd()==here

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for buf in iter(lambda:f.read(1<<22),b''):
            h.update(buf)
    return h.hexdigest()


def main():
    cache=Path(os.environ['K2CACHE'])
    assert cache.is_absolute()
    recovered=cache/'replay21'
    token=cache/'tokenizer.json'
    assert digest(token)=='7a42bd219df0b747f000ca3e39f8eca9b93e965707e8be0b6603cac56aaad738'
    direct=json.loads(Path('results/full.json').read_text())
    assert digest(recovered/'restored.safetensors')==direct['checkpoint']
    assert len(direct['runs'])==2 and all(len(r['tokens'])==2 for r in direct['runs'])
    output=here/'results/mirror.json'
    assert not output.exists()
    prior=here.parent/'v20'
    # Avoid editing any v20 sources or published measurements.
    with tempfile.TemporaryDirectory(dir=cache) as t:
        data=Path(t)
        os.link(recovered/'restored.safetensors',data/'restored.safetensors')
        os.link(token,data/'tokenizer.json')
        name='v21_'+data.name.replace('-','_')
        path=prior/'results'/(name+'.json')
        assert name.isidentifier() and not path.exists()
        env=dict(os.environ,K2CACHE=str(data),K2_BATCH='0')
        subprocess.run([sys.executable,'-Bu','replay.py','--case','both','--schedule','shape',
                        '--stream','--name',name],cwd=prior,env=env,check=True)
        d=json.loads(path.read_text())
        assert d['stream'] and d['checkpoint']==direct['checkpoint'] and len(d['runs'])==2
        for a,b in zip(d['runs'],direct['runs']):
            assert a['prompt']==b['prompt'] and a['tokens']==b['tokens'] and a['answer']==b['answer']
            for x,y in zip(a['steps'],b['steps']):
                for k in ['hashes','products','emitted','ids','pages','feature_calls']:
                    assert x[k]==y[k],k
        os.link(path,output)
        path.unlink()

if __name__=='__main__':
    main()
