"""A 3D tree of local scale corrections. Every split costs a byte, every leaf costs a byte."""
from cubes import *
import zlib,time
def scales(meta,b):
    off=0
    for k,v in sorted(meta.items(),key=lambda kv:kv[1]['data_offsets'][0]):
        if len(v['shape'])==1:continue
        h,w=v['shape']
        row=np.frombuffer(b,np.int8,h,off).astype('int16')
        col=np.frombuffer(b,np.int8,w,off+h).astype('int16')
        off+=h+w
        yield k,(row,col)
    assert off==len(b)
def join(arr):
    d,h,w=arr.shape
    return arr.reshape(d//2,2,h//2,2,w//2,2).transpose(0,2,4,1,3,5).reshape(d//2,h//2,w//2,8)
def level(energy,n):
    # Change in ideal Gaussian code length for a zero mean and rescaled RMS.
    adjust=np.clip(np.rint(4*np.log2(np.maximum(energy/n,1e-12))),-32,32)
    cost=n*adjust/8+energy*(np.exp2(-adjust/4)-1)/(2*np.log(2))
    return adjust.astype('int8'),cost+8
def pack(x,sparse=False):
    tags=[]
    energy=x.astype('float64')
    costs=None
    for i in range(3):
        tag,price=level(energy,64*8**i)
        if sparse:
            # Suppress corrections that cannot repay their estimated signaling cost.
            # Sparse zero runs have a smaller price than an explicit scale.
            price=np.where(price< -6,price+6,0.25)
            tag[price>=0]=0
        if costs is not None:
            sub=join(costs).sum(axis=-1)+8
            split=sub<price
            tag[split]=127
            price=np.minimum(price,sub)
        tags.append(tag)
        costs=price
        if i<2:energy=join(energy).sum(axis=-1)
    # Breadth first. Split parents have eight implicit children.
    seg=[]
    active=np.ones(tags[-1].shape,dtype=bool)
    for tag in reversed(tags):
        seg.append(tag[active].tobytes())
        if tag.shape[0]<4:
            active=children(active & (tag==127))
    return b''.join(seg)
def children(s):
    return s.repeat(2,0).repeat(2,1).repeat(2,2)
def unpack(stream,h,w):
    active=np.ones((1,h//32,w//32),dtype=bool)
    scale=np.zeros_like(active,dtype='int8')
    for i in range(3):
        v=np.frombuffer(stream.read(int(active.sum())),dtype='int8')
        assert len(v)==active.sum() and (((v>=-32)&(v<=32))|(v==127)).all()
        scale[active]=v
        if i<2:
            active=children(scale==127)
            scale=children(scale)
    assert not np.any(scale==127)
    return scale
def develop(mode):
    start=time.perf_counter()
    header,m=source()
    profile=(cache/'v27/spread.bin').read_bytes()
    assert hashlib.sha256(profile).hexdigest()=='dd628372c2a4cd53bccc043842ec01d1207562ca5914a2871aef2018b4b81982'
    params=dict(scales(json.loads(header[8:]),profile))
    tree=bytearray()
    import io
    changed=cells=0
    for idx,keys in enumerate(groups(m)):
        h,w=m[keys[0]].shape
        energy=[]
        for k in keys:
            row,col=params[k]
            x=(m[k].astype('<u4')<<16).view('<f4')
            x*=x
            x*=np.exp2(12-row.astype('float32')[:,None]/8)
            x*=np.exp2(-col.astype('float32')[None,:]/8)
            energy.append(x.reshape(h//8,8,w//8,8).sum(axis=(1,3)))
        b=pack(np.stack(energy),mode=='sparse')
        f=io.BytesIO(b)
        s=unpack(f,h,w)
        assert not f.read(1)
        changed+=int(np.count_nonzero(s))*64
        cells+=h*w*4
        tree.extend(b)
        if idx%7==6:print(idx,len(tree),changed,flush=True)
    compressed=zlib.compress(tree,9)
    assert zlib.decompress(compressed)==tree
    path=store/(mode+'.bin')
    path.write_bytes(compressed)
    out=dict(total=cells,changed=changed,raw_bytes=len(tree),compressed_bytes=len(compressed),
             splits=tree.count(127),seconds=time.perf_counter()-start,sha256=digest(path))
    print(out)
    save(mode,out)
if __name__=='__main__':
    import sys
    mode=sys.argv[1]
    assert mode in ('tree','sparse')
    develop(mode)
