"""Optional full checkpoint verification. Pure CPU preflight, separate from inference."""
from live import *
def check():
    a=Run(single=True)
    d=json.loads((out/'rpc.json').read_text())
    b=wordtable()
    assert sha(b).hex()==d['dictionary']
    table=np.frombuffer(b,dtype='>i8')
    index=list(struct.iter_unpack('>QHH32s',(out/'index.bin').read_bytes()))
    seen=np.zeros(65536,dtype='bool')
    for off,width,rows,leaf in index:
        start=(off-29320)//2
        w=a.m[start:start+width*rows]
        assert sha(u(width)+u(rows)+sha(w))==leaf
        seen[w]=True
    for raw in np.flatnonzero(seen):
        raw=int(raw)
        value=struct.unpack('>f',struct.pack('>HH',raw,0))[0]*2**45
        assert value==int(table[int.from_bytes(raw.to_bytes(2,'little'),'big')])
    assert sum(width*rows for _,width,rows,_ in index)==979501056
    rec=dict(values=int(seen.sum()),weights=979501056,dictionary=d['dictionary'],pages=len(index))
    print(rec);save('values',rec)
if __name__=='__main__':check()
