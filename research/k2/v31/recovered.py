"""Replay the original 16 prompts from an archive-only reconstruction."""
from cubes import store,here,expected,cache,json,save,digest
from importlib.util import spec_from_file_location, module_from_spec
# The v15 CPU reference imports its own module named archive.
spec=spec_from_file_location('k2_archive31',here/'archive.py')
codec=module_from_spec(spec)
spec.loader.exec_module(codec)
restore,path=codec.restore,codec.path
import tempfile,sys
from pathlib import Path
sys.path.insert(0,str(here.parent/'v27'))
import evaluate as ev

def main(mode):
    report=json.loads((here.parent/'v27/results/answers.json').read_text())
    assert report['prompts']==ev.prompts
    with tempfile.TemporaryDirectory(dir=store) as d:
        ev.src=Path(d)/'recovered.safetensors'
        with ev.src.open('xb') as file:restore(mode,file)
        assert digest(ev.src)==expected
        tok=ev.Tokenizer.from_file(str(cache/'tokenizer.json'))
        answers,logits=ev.evaluate('original',tok)
        assert answers==report['original']
        print('Matched',len(answers['tokens']),'continuations')
        save('recovered',dict(mode=mode,archive_sha256=digest(path(mode)),checkpoint=expected,
                matches=len(answers['tokens']),tokens=sum(map(len,answers['tokens'])),answers=answers))
if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('tree','sparse','plain','pruned')
    main(mode)
