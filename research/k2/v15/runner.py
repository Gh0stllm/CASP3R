from reference import norm,rope,prompts,torch,F
from archive import *
import evm,time,math
def u(k):return int(k).to_bytes(32,"big")
class Run:
    def __init__(self,single=False):
        path=cache/'restored.safetensors';assert hashfile(path)==digest and (single or hashfile(source)==digest)
        with path.open('rb') as z:
            ns=int.from_bytes(z.read(8),'little');self.meta=json.loads(z.read(ns))
        self.m=np.memmap(path,mode='c',dtype='<u2',offset=ns+8)
        self.orig=self.m if single else np.memmap(source,mode='r',dtype='<u2',offset=ns+8)
        self.d=dict(gas=0,calls=0,matrices=[],products=0,interpreter_seconds=0.,checked=0)
        self.check=False
    def arr(self,k,source=False):
        v=self.meta[k+'.weight'];a,b=v['data_offsets']
        return (self.orig if source else self.m)[a//2:b//2].reshape(v['shape'])
    def tensor(self,k):return torch.from_numpy(self.arr(k)).view(torch.bfloat16).float()
