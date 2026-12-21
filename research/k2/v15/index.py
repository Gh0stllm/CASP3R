"""Reconstruct the v12 page index from the pinned public model, without external code."""
from runner import *
def create():
    model=Run(single=True)
    data=bytearray()
    for k,v in sorted(model.meta.items(),key=lambda item:item[1]['data_offsets'][0]):
        if len(v['shape'])!=2 or k=='model.embed_tokens.weight':continue
        h,c=v['shape'];per=122880//c;w=model.arr(k[:-7])
        for start in range(0,h,per):
            rows=min(per,h-start);offset=29320+v['data_offsets'][0]+2*c*start
            leaf=sha(u(c)+u(rows)+sha(w[start:start+rows]))
            data.extend(struct.pack('>QHH32s',offset,c,rows,leaf))
    assert sha(data).hex()=='7054175d5c42e65abe8e365e2b9424162d95365e3c3a0a42ad902f5be418debc'
    (out/'index.bin').write_bytes(data)
    print('Verified 8,028 projection page digests')
if __name__=='__main__':create()
