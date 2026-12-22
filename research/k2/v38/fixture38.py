"""Rebuild the pinned v36 pages, replacing only projections and their program."""
from kernel38 import root as folder,assemble
import sys,os
from pathlib import Path
sys.path.insert(0,str(folder.parent/'v36'))
import fixture36 as old
from fixture36 import prev,sha,ct,CAP,json,Tokenizer
base=folder
def save(name,obj):
    (base/'results'/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def preload(put):
    program,meta=assemble()
    assert meta['sha256']=='a3785bb5e9105a0e7932ef64e6ee639d9ce584ee20bfc3681bc1da95d7d44229'
    def install(addr,b):
        if 0x1000000<=addr<0x2000000 or 0x2050000<=addr<0x2070000:return
        put(addr,program if addr==128 else b)
    info=old.preload(install)
    store=Path(os.environ['K2CACHE'])/'v38'
    layout=json.loads((base/'results/layout.json').read_text())
    assert layout['checkpoint']==info['checkpoint']
    desc=(store/'descriptor.bin').read_bytes()
    hot=(store/'palettes.bin').read_bytes()
    assert sha(desc).hex()==layout['directory_sha256']
    assert sha(hot).hex()==layout['palettes_sha256']
    put(0x2050000,b'\0'+desc)
    addr=0x1000000
    with (store/'projection.bin').open('rb') as f:
        for i,n in enumerate(layout['sizes']):
            assert desc[96*i:96*i+64]==addr.to_bytes(32,'big')+n.to_bytes(32,'big')
            put(0x2060000+i,b'\0'+hot[i*5056:(i+1)*5056])
            block=f.read(n)
            assert len(block)==n
            for j in range(0,n,24575):
                put(addr,b'\0'+block[j:j+24575])
                addr+=1
        assert not f.read(1) and addr==0x1000000+layout['projection_pages']
    info['programs'][0]=meta['sha256']
    return info
