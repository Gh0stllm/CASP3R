"""Compare all position rows to v35 in the stock EVM."""
from fixture36 import *
from stock36 import chain
from fixture35 import positions as reference
from wire import word

def check():
    rows=reference()
    assert rows==positions()
    slabs=slabs_for(rows)
    runtime=bind(base,'Rows',bytes(32))
    selector=artifact(base,'Rows')['methodIdentifiers']['check(bytes)']
    with chain() as (rpc,_):
        addr=prev.slot(132)
        rpc.rpc('anvil_setCode',addr,'0x'+runtime.hex())
        for i,slab in enumerate(slabs):
            data='0x'+selector+(word(32)+word(len(slab))+slab).hex()
            result=rpc.rpc('eth_call',dict(to=addr,data=data),'latest')
            expected=b''.join(rows[95*i:95*i+95]).ljust(95*1536,bytes(1))
            assert result=='0x'+sha(expected).hex(),i
    info=dict(rows=len(rows),slabs=len(slabs),original=sha(b''.join(rows)).hex(),
              packed=sha(b''.join(slabs)).hex(),matched=True)
    print(info)
    save('rows',info)
if __name__=='__main__':check()
