"""Fetch only the pinned public data file, with no repository code execution."""
from archive import *
import tempfile,subprocess
cache.mkdir(exist_ok=True,parents=True)
if not source.exists():
    with tempfile.NamedTemporaryFile(dir=cache) as tmp:
        subprocess.run(['curl','-fSL','--retry','3',url,'-o',tmp.name],check=True)
        assert hashfile(tmp.name)==digest
        os.link(tmp.name,source)
assert hashfile(source)==digest
print('K2 checkpoint verified.')
tok=cache/'tokenizer.json'
token_digest='7a42bd219df0b747f000ca3e39f8eca9b93e965707e8be0b6603cac56aaad738'
if not tok.exists():
    with tempfile.NamedTemporaryFile(dir=cache) as tmp:
        subprocess.run(['curl','-fSL','--retry','3',url.rsplit('/',1)[0]+'/tokenizer.json','-o',tmp.name],check=True)
        assert hashfile(tmp.name)==token_digest
        os.link(tmp.name,tok)
assert hashfile(tok)==token_digest
