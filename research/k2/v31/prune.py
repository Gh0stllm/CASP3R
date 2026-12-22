"""Choose scale corrections in a 3D octree by the actual byte coder's frequency costs."""
from octree import *
import io,struct
def table():
    with (store/'plain.k2').open('rb') as f:
        assert f.read(4)==b'K231'
        for _ in range(4):part=f.read(struct.unpack('<I',f.read(4))[0])
    counts=np.frombuffer(zlib.decompress(part),dtype='<u2').reshape(64,2048)
    # An unseen pair requires a frequency refit, so penalize that option here.
    return np.where(counts>0,16-np.log2(np.maximum(counts.astype(float),1)),48)
def evaluate(keys,m,params,cost):
    h,w=m[keys[0]].shape
    layers=[]
    for key in keys:
        row,col=params[key]
        x=(m[key].astype('<u4')<<16).view('<f4')
        x*=x
        x*=np.exp2(12-row.astype('float32')[:,None]/8)
        x*=np.exp2(-col.astype('float32')[None,:]/8)
        layers.append(x.reshape(h//8,8,w//8,8).sum(axis=(1,3)))
    energy=np.stack(layers).astype('float64')
    tags=[]
    # Reject splits unless their net gain pays for the tree.
    for i in range(3):
        d=2**i
        s=8*d
        guess,estimate=level(energy,64*d**3)
        tag=np.zeros_like(guess)
        price=np.zeros_like(energy)
        # Try local scale changes where the Gaussian approximation predicts savings.
        for ix in range(4//d):
            r,c=np.nonzero(estimate[ix]<2)
            if not len(r):continue
            for first in range(0,len(r),1024):
                rr,cc=r[first:first+1024],c[first:first+1024]
                rows=rr[:,None,None]*s+np.arange(s)[None,:,None]
                cols=cc[:,None,None]*s+np.arange(s)[None,None,:]
                shift=guess[ix,rr,cc].astype('int16')
                trials=np.stack([shift,shift-1,shift+1]).clip(-32,32)
                change=np.full(trials.shape,13.0)
                for key in keys[ix*d:(ix+1)*d]:
                    row,col=params[key]
                    ctx=(row[rows]+col[cols]+1)//2+32
                    sym=(m[key][rows,cols]>>4)&2047
                    before=cost[ctx.clip(0,63),sym].sum((1,2))
                    for j,delta in enumerate(trials):
                        after=cost[(ctx+delta[:,None,None]).clip(0,63),sym].sum((1,2))
                        change[j]+=after-before
                best=change.argmin(0)
                g=change[best,np.arange(len(rr))]
                tag[ix,rr,cc]=np.where(g<0,trials[best,np.arange(len(rr))],0)
                price[ix,rr,cc]=np.minimum(g,0)
        if i:
            split=join(prev).sum(axis=-1)+10
            tag[split<price]=127
            price=np.minimum(price,split)
        tags.append(tag)
        prev=price
        if i<2:energy=join(energy).sum(axis=-1)
    bits=[]
    active=np.ones_like(tags[-1],dtype=bool)
    for t in reversed(tags):
        bits.append(t[active].tobytes())
        if t.shape[0]<4:active=children(active & (t==127))
    return b''.join(bits)
def main():
    start=time.perf_counter()
    header,m=source()
    params=dict(scales(json.loads(header[8:]),(cache/'v27/spread.bin').read_bytes()))
    cost=table()
    tree=bytearray()
    changed=cells=0
    for idx,keys in enumerate(groups(m)):
        h,w=m[keys[0]].shape
        data=evaluate(keys,m,params,cost)
        f=io.BytesIO(data)
        x=unpack(f,h,w)
        assert not f.read(1)
        changed+=int(np.count_nonzero(x))*64
        cells+=4*h*w
        tree.extend(data)
        if idx%7==6:print(idx,len(tree),changed,flush=True)
    b=zlib.compress(tree,9)
    path=store/'pruned.bin'
    path.write_bytes(b)
    out=dict(total=cells,changed=changed,raw_bytes=len(tree),compressed_bytes=len(b),
             splits=tree.count(127),seconds=time.perf_counter()-start,sha256=digest(path))
    print(out)
    save('pruned',out)
if __name__=='__main__':main()
