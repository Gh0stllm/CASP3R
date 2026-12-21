"""Position table and two-round Solidity argmax."""
from features import *
from tokenizers import Tokenizer
def coefficients():
    # 32-position table for K2 YaRN RoPE. No prompt data involved.
    corr=lambda n:32*math.log(8192/(n*2*math.pi))/math.log(1e6)
    lo,hi=math.floor(corr(128)),math.ceil(corr(4))
    ramp=((torch.arange(32).float()-lo)/(hi-lo)).clamp(0,1)
    f=1./(1e6**(torch.arange(32).float()/32))
    ang=torch.outer(torch.arange(32).float(),f*(1-ramp)+f/16*ramp).repeat(1,2)
    return torch.cat([ang.cos(),ang.sin()],1)*1.2772588722239782
class Decode(Features):
    def __init__(self,a):
        super().__init__(a,'Nonlinear')
        self.kv=[[] for _ in range(28)]
        self.table=coefficients()
        self.a=a
    def simple(self,k,v):return self.sel[k]+u(32)+dyn(q64(v))
    def argmax(self,logits):
        def best(parts):
            msgs=[]
            for x in parts:
                b=q64(x)
                msgs.append(self.sel['best']+u(32)+u(len(b))+b+bytes(-len(b)%32))
            self.d['calls']+=len(msgs);self.d['calldata']+=sum(map(len,msgs))
            req=[dict(jsonrpc='2.0',id=i,method='eth_call',params=[dict(to=self.addr,data='0x'+m.hex(),gas=hex(49000000)),'latest']) for i,m in enumerate(msgs)]
            ans=sorted(evm.request(req),key=lambda r:r['id'])
            assert [v['id'] for v in ans]==list(range(len(req)))
            return [int(r['result'],16) for r in ans]
        ids=[j*4096+k for j,k in enumerate(best(logits.split(4096)))]
        final=ids[best([logits[ids]])[0]]
        assert final==int(logits.argmax())
        return final
