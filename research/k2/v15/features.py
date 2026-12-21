from runner import *
def q64(y):
    v=np.ldexp(y.detach().numpy().astype(np.float64).flatten(),64)
    assert np.all(np.isfinite(v)) and np.all(v==np.trunc(v)) and np.max(abs(v))<2**95
    return b''.join(int(k).to_bytes(12,'big',signed=True) for k in v)
def dyn(b):
    assert len(b)%32==0
    return u(len(b))+b
def decode(data):
    assert int.from_bytes(data[:32],'big')==32 and int.from_bytes(data[32:64],'big')*32==len(data)-64
    return torch.tensor([math.ldexp(int.from_bytes(data[j:j+32],'big',signed=True),-64) for j in range(64,len(data),32)],dtype=torch.float32)
class Features:
    def __init__(self,a,contract="Features"):
        self.keys=[f'model.layers.{i}.{k}' for i in range(28) for k in ('input_layernorm','post_attention_layernorm')]+['model.norm']
        self.w=[q64(a.tensor(k)) for k in self.keys]
        self.levels=[[sha(w) for w in self.w]+[bytes(32)]*7]
        while len(self.levels[-1])>1:
            d=self.levels[-1];self.levels.append([sha(d[i]+d[i+1]) for i in range(0,len(d),2)])
        root=self.levels[-1][0]
        art=json.load(open(f'out/{contract}.sol/{contract}.json'))
        self.sel={k.split('(')[0]:bytes.fromhex(v) for k,v in art['methodIdentifiers'].items()}
        rec=evm.send(dict(data=art['bytecode']['object']+root.hex()));self.addr=rec['contractAddress']
        self.d=dict(root=root.hex(),gas=int(rec['gasUsed'],16),tx=rec['transactionHash'],calldata=0,calls=0,
                    rms=dict(count=0,values=0,different=0,max_abs=0.),attention=dict(count=0,values=0,different=0,max_abs=0.))
        self.tamper=False
