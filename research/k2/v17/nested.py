"""Differential tests of nested calls against standard revm in the same fixture."""
import run
from run import Packed,Run,evm,np,record,sha,torch,CAP,json
from pathlib import Path

@torch.inference_mode()
def main():
    assert __debug__
    torch.set_num_threads(1)
    outcomes=[]
    with evm.anvil():
        node=Packed(Run(single=True),'fast','tight')
        try:
            rng=np.random.default_rng(17)
            def compare(label,packet,limit=CAP,ok=True):
                a=run.provider.invoke(130,packet,limit,True)
                b=run.provider.invoke(130,packet,limit,False)
                assert a[:2]==b[:2] and a[3]==b[3] and (a[0]==0)==ok, (label,a[:3],b[:3])
                if ok:assert a[2]>0 and b[2]==0
                outcomes.append(dict(test=label,packet=sha(packet).hex(),gas=a[1],status=a[0],
                                     result=sha(a[3]).hex(),products=a[2]))
                return a[3]
            cases=['model.layers.0.mlp.gate_proj','model.layers.17.self_attn.o_proj',
                   'model.layers.27.mlp.down_proj']
            for key in cases:
                width=node.indices[key][-1]
                v=rng.integers(1-2**61,2**61,(4,width),dtype='<i8')
                v[0,:3]=[1-2**61,0,2**61-1]
                def first(x):
                    _,_,rows,_,msg=next(node.prepare(key,x))
                    return record(msg,96+32*rows)
                left,right=first(v[:2]),first(v[2:])
                packet=b'\0'+left+right
                buf=compare(key+' distinct inputs',packet)
                assert buf[96:len(buf)//2]!=buf[len(buf)//2+96:]
                single=first(v[:1])
                narrow=compare(key+' single',b'\x01'+single)
                direct=run.provider.invoke(128,single[8:],CAP,False)
                assert direct[0]==0 and direct[3]==narrow[:96]+run.expand(narrow[96:])
                bad=bytearray(packet)
                bad[1+len(left)+8+196]^=1
                compare(key+' corrupted second proof',bytes(bad),ok=False)
                compare(key+' low gas',packet,15000000,False)
                compare(key+' bad upper lane',b'\x01'+left,ok=False)
            print('Compared',len(outcomes),'nested calls',flush=True)
            out=Path('results/nested.json')
            if out.exists():assert outcomes==json.loads(out.read_text())
            else:out.write_text(json.dumps(outcomes,indent=2)+'\n')
        finally:node.rpc.close()
if __name__=='__main__':main()
