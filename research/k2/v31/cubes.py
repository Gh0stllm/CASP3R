"""Group same-shaped K2 projections across four consecutive layers. Read only."""
from pathlib import Path
import os,json,hashlib,numpy as np
here=Path(__file__).resolve().parent
cache=Path(os.environ['K2CACHE'])
store=cache/'v31'
store.mkdir(exist_ok=True)
src=cache/'restored.safetensors'
expected='6392cc67c8dcc7aef1575f94ecdf3c7113b7d0e8f4e7058c4c3c74d4d876c365'
def digest(file):
    h=hashlib.sha256()
    with file.open('rb') as f:
        for chunk in iter(lambda:f.read(4<<20),b''):h.update(chunk)
    return h.hexdigest()
def save(key,r):(here/'results'/(key+'.json')).write_text(json.dumps(r,indent=2)+'\n')
def source():
    assert __debug__ and digest(src)==expected
    with src.open('rb') as f:
        prefix=f.read(8)
        header=prefix+f.read(int.from_bytes(prefix,'little'))
    meta=json.loads(header[8:])
    data=np.memmap(src,dtype='<u2',mode='r',offset=len(header))
    matrices={}
    for k,v in sorted(meta.items(),key=lambda p:p[1]['data_offsets'][0]):
        a,b=v['data_offsets']
        assert v['dtype']=='BF16'
        matrices[k]=data[a//2:b//2].reshape(v['shape'])
    return header,matrices
def groups(matrices):
    for key,x in matrices.items():
        if x.ndim!=2 or not key.startswith('model.layers.0.'):continue
        for j in range(0,28,4):
            keys=[key.replace('layers.0.',f'layers.{j+i}.') for i in range(4)]
            assert all(matrices[k].shape==x.shape for k in keys)
            yield keys
