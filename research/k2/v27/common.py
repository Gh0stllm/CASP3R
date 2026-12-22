"""K2-Horizon-0.9B. All fitting data comes from the pinned checkpoint."""
import sys,json,os,struct,hashlib,time
from pathlib import Path
import numpy as np
import torch

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'v15'))
from reference import norm,rope,Tokenizer,F,digest,hashfile,cache
assert __debug__ and cache.is_absolute()
torch.set_num_threads(5)
src=cache/'restored.safetensors'
scratch=cache/'v27'
scratch.mkdir(exist_ok=True)
kinds=['model.embed_tokens','lm_head','q_proj','k_proj','v_proj','o_proj','up_proj','gate_proj','down_proj']
def family(key):
    return kinds.index(key if key in kinds[:2] else key.split('.')[-1])
def save(name,obj):
    (here/'results'/(name+'.json')).write_text(json.dumps(obj,indent=2)+'\n')

def source():
    assert hashfile(src)==digest
    with src.open('rb') as f:
        header=f.read(8)
        header+=f.read(int.from_bytes(header,'little'))
    meta=json.loads(header[8:])
    data=np.memmap(src,dtype='<u2',mode='c',offset=len(header))
    arrays={}
    for key,e in sorted(meta.items(),key=lambda kv:kv[1]['data_offsets'][0]):
        assert key.endswith('.weight') and e['dtype']=='BF16'
        a,b=e['data_offsets']
        arrays[key[:-7]]=torch.from_numpy(data[a//2:b//2]).view(torch.bfloat16).view(e['shape'])
    assert len(arrays)==255 and sum(x.numel() for x in arrays.values())==1078285824
    return header,arrays

def raw(x):
    return x.contiguous().view(torch.int16).numpy().tobytes()

def path(label):
    assert label in ('rank','vectors','combined')
    return scratch/(label+'.bin')

def readbf(b,shape):
    return torch.from_numpy(np.frombuffer(bytearray(b),dtype='<i2')).view(torch.bfloat16).reshape(shape)

def pages(file):
    n=total=gas=0
    with file.open('rb') as f:
        for b in iter(lambda:f.read(24575),b''):
            n+=1
            size=len(b)+1
            total+=size
            words=(size+31)//32
            zeros=b.count(0)+1+size.to_bytes(2,'big').count(0)
            gas+=53000+16*(size+10)-12*zeros+2*((size+41)//32)+16+6*words+words**2//512+200*size
    return dict(pages=n,page_bytes=total,creation_gas=gas,eth_at_005=gas/20000000000)
