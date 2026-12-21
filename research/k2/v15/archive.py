import os,json,hashlib,ctypes,struct,sys
from pathlib import Path
import numpy as np
assert sys.byteorder=='little' and __debug__
revision='d667db32e733f611f7451679bda97bbd1baa710f'
digest='6392cc67c8dcc7aef1575f94ecdf3c7113b7d0e8f4e7058c4c3c74d4d876c365'
url=f'https://huggingface.co/IFM/K2-Horizon-0.9B/resolve/{revision}/model-00000-of-00001.safetensors'
cache=Path(os.getenv('K2CACHE','../k2cache'))
source=cache/'model.safetensors'
packed=cache/'lossless.bin'
out=Path('results');out.mkdir(exist_ok=True)
chunk=2097152
sha=lambda b:hashlib.sha256(b).digest()
def hashfile(f):
    h=hashlib.sha256()
    with open(f,'rb') as z:
        for a in iter(lambda:z.read(4<<20),b''):h.update(a)
    return h.hexdigest()
def save(name,d):
    (out/(name+'.json')).write_text(json.dumps(d,indent=2)+'\n')
