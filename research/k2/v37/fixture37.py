"""Reuse v36 state with one pinned projection program substituted."""
from kernel37 import root as folder,assemble
import sys
sys.path.insert(0,str(folder.parent/'v36'))
import fixture36 as old
from fixture36 import prev,sha,ct,CAP,json,Tokenizer
base=folder
def save(name,obj):
    (base/'results'/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def preload(put):
    program,meta=assemble()
    assert meta['sha256']=='0f583a9ae0cbc66cc7fa7a9499ee3ba8278eac0de12ae2bc57bcffa1bd59bd60'
    def install(addr,b):
        put(addr,program if addr==128 else b)
    info=old.preload(install)
    info['programs'][0]=meta['sha256']
    return info
