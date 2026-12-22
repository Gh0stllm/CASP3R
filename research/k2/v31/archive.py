"""A standalone archive. Decode reads the file alone with no original model or trained side data."""
from octree import *
import ctypes as ct,sys,struct,io
N=1<<18
lib=ct.CDLL(str(store/'coder.so'))
P,U=ct.c_void_p,ct.c_uint
lib.count.argtypes=[P,P,U,P]
lib.count.restype=None
lib.encode.argtypes=[P,P,U,P,P,U]
lib.encode.restype=U
lib.decode.argtypes=[P,P,U,P,P,P,U]
lib.decode.restype=ct.c_int
def fit(hist):
    result=np.zeros(hist.shape,dtype='<u2')
    for row,out in zip(hist,result):
        nz=np.flatnonzero(row)
        if len(nz)<2:
            j=int(nz[0]) if len(nz) else 0
            out[j]=65535
            out[j^1]=1
            continue
        a=row[nz].astype('float64')
        # Assign intervals by decreasing reductions in code length.
        lo,hi=1.e-14,a.max()
        for _ in range(62):
            q=(lo+hi)/2
            f=np.ceil(1/np.expm1(np.minimum(q/a,100)))
            if f.sum()>65536:lo=q
            else:hi=q
        f=np.ceil(1/np.expm1(np.minimum(hi/a,100))).astype('int64')
        assert 0<=65536-f.sum()<=len(f)
        gains=a*np.log1p(1/f)
        f[np.argsort(-gains,kind='stable')[:65536-f.sum()]]+=1
        out[nz]=f
    assert np.all(result.sum(1)==65536)
    return result
def index(f):
    assert f.shape==(64,2048) and np.all(f.sum(1)==65536)
    enc=((f.astype('uint32')<<16)|(np.cumsum(f,1)-f)).astype('uint32')
    dec=np.stack([np.repeat(np.arange(2048,dtype='uint16'),row) for row in f])
    return enc,dec
def context(header,profile,tree):
    meta=json.loads(header[8:])
    assert len(meta)==255
    shapes={k:np.broadcast_to(np.uint8(0),v['shape']) for k,v in meta.items()}
    corrections={}
    if tree:
        buf=io.BytesIO(zlib.decompress(tree))
        for keys in groups(shapes):
            h,w=shapes[keys[0]].shape
            for k,val in zip(keys,unpack(buf,h,w)):corrections[k]=val
        assert not buf.read(1)
    params=dict(scales(meta,profile))
    ctx=np.zeros(1078285824,dtype='uint8')
    end=0
    for k,v in sorted(meta.items(),key=lambda kv:kv[1]['data_offsets'][0]):
        start,stop=v['data_offsets']
        assert start==end and v['dtype']=='BF16'
        end=stop
        if len(v['shape'])==1:continue
        row,col=params[k]
        h,w=v['shape']
        out=ctx[start//2:stop//2].reshape(h,w)
        for i in range(0,h,512):
            ix=(row[i:i+512,None]+col+1)//2+32
            if k in corrections:
                ix.reshape(-1,8,w//8,8)[:]+=corrections[k][i//8:i//8+64,None,:,None]
            out[i:i+512]=np.clip(ix,0,63)
    assert end==len(ctx)*2
    return ctx
def path(mode):return store/(mode+'.k2')
def write(mode):
    start=time.perf_counter()
    h,m=source()
    data=np.memmap(src,mode='r',dtype='<u2',offset=len(h))
    profile=(cache/'v27/spread.bin').read_bytes()
    tree=(store/(mode+'.bin')).read_bytes() if mode!='plain' else b''
    ctx=context(h,profile,tree)
    assert data.size==len(ctx) and ctx.max()<64
    hist=np.zeros((64,2048),dtype='uint64')
    lib.count(data.ctypes.data,ctx.ctypes.data,data.size,hist.ctypes.data)
    assert int(hist.sum())==data.size
    f=fit(hist)
    enc,_=index(f)
    buf=ct.create_string_buffer(4*N+16)
    stats={}
    with path(mode).open('wb') as out:
        out.write(b'K231')
        for key,part in [('header',h),('scales',profile),('octree',tree),('frequencies',f.tobytes())]:
            b=zlib.compress(part,9) if key!='octree' else part
            stats[key]=len(b)
            out.write(struct.pack('<I',len(b))+b)
        stats['metadata_bytes']=out.tell()
        for j in range(0,data.size,N):
            n=lib.encode(data.ctypes.data+2*j,ctx.ctypes.data+j,min(N,data.size-j),enc.ctypes.data,buf,len(buf))
            assert n>=4
            out.write(struct.pack('<I',n))
            out.write(ct.string_at(ct.addressof(buf)+len(buf)-n,n))
    stats.update(archive_bytes=path(mode).stat().st_size,sha256=digest(path(mode)),
                 encode_seconds=time.perf_counter()-start)
    print(mode,stats,flush=True)
    save(mode+'_archive',stats)
def restore(mode,output=None):
    # Rebuild using the archived metadata in a separate process. Discard decoded bytes after hashing.
    t=time.perf_counter()
    with path(mode).open('rb') as f:
        assert f.read(4)==b'K231'
        def part():
            n=struct.unpack('<I',f.read(4))[0]
            assert n<2**22
            a=f.read(n)
            assert len(a)==n
            return a
        h=zlib.decompress(part())
        ctx=context(h,zlib.decompress(part()),part())
        assert np.max(ctx)<64
        enc,dec=index(np.frombuffer(zlib.decompress(part()),dtype='<u2').reshape(64,2048))
        out=np.empty(N,dtype='<u2')
        chk=hashlib.sha256(h)
        if output is not None:output.write(h)
        for j in range(0,len(ctx),N):
            k=min(N,len(ctx)-j)
            b=part()
            assert lib.decode(out.ctypes.data,ctx.ctypes.data+j,k,enc.ctypes.data,dec.ctypes.data,b,len(b))==1
            chk.update(out[:k].tobytes())
            if output is not None:output.write(out[:k].tobytes())
        assert not f.read(1) and chk.hexdigest()==expected
    stats=dict(checkpoint=chk.hexdigest(),restored_bytes=2*len(ctx)+len(h),parameters=len(ctx),
               decode_seconds=time.perf_counter()-t,archive_sha256=digest(path(mode)))
    print(mode,stats,flush=True)
    if output is None:save(mode+'_restore',stats)
if __name__=='__main__':
    assert __debug__ and sys.byteorder=='little'
    op,mode=sys.argv[1:]
    assert mode in ['tree','plain','sparse','pruned']
    {'encode':write,'verify':restore}[op](mode)
