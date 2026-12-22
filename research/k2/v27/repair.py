"""Encode actual corrections and verify an independent reread of the whole file."""
from common import *
import ctypes as ct
P,U=ct.c_void_p,ct.c_uint
lib=ct.CDLL(str(here/'narrow.so'))
lib.count.argtypes=[P,P,U,P]
lib.count.restype=None
lib.encode.argtypes=[P,P,U,P,P,U]
lib.encode.restype=U
lib.decode.argtypes=[P,P,U,P,P,P,U]
lib.decode.restype=ct.c_int
N=1<<18
def make_table(h):
    # Reserve one interval per observed symbol, then largest remainder.
    a=np.zeros_like(h,dtype='<u2')
    for i,row in enumerate(h):
        total=int(row.sum())
        if not total:
            a[i,0]=16384
            continue
        left=16384-np.count_nonzero(row)
        val=row*int(left)
        base=(row>0).astype('uint64')+val//total
        add=16384-int(base.sum())
        base[np.argsort(-(val%total).astype('int64'),kind='stable')[:add]]+=1
        a[i]=base
    return a
def lookup(freq):
    assert np.all(freq.sum(1)==16384)
    f=freq.astype('uint32')
    table=((f<<16)|(np.cumsum(f,1)-f)).astype('uint32')
    symbols=np.stack([np.repeat(np.arange(4096,dtype='uint16'),row) for row in f])
    return table,symbols

def run(label,lib=lib,make_table=make_table,lookup=lookup,mode=None):
    mode=mode or label
    original=np.memmap(src,dtype='<u2',mode='r')
    assert hashfile(src)==digest
    size=int.from_bytes(original[:4].tobytes(),'little')+8
    header=original[:size//2].tobytes()
    full=original[size//2:]
    n=full.size
    assert n==1078285824
    if label=='none':
        info=dict(bytes=0,creation_gas=0,expanded='0'*64)
        p=None
    else:
        info=json.loads((here/'results'/(label+'.json')).read_text())
        fn=scratch/(label+'.safetensors')
        assert hashfile(fn)==info['expanded']
        p=np.memmap(fn,dtype='<u2',mode='r',offset=size)
        assert p.size==n
    def ptr(j):return None if p is None else p.ctypes.data+2*j
    freq=np.zeros((32 if p is not None else 1,4096),dtype='uint64')
    lib.count(full.ctypes.data,ptr(0),n,freq.ctypes.data)
    assert freq.sum()==n
    f=make_table(freq)
    table,_=lookup(f)
    buf=ct.create_string_buffer(4*N+16)
    out=scratch/(mode+'.repair')
    with out.open('wb') as z:
        z.write((b'K2R2' if mode.startswith('precise') else b'K2R1')+bytes.fromhex(info['expanded'])+header+f.tobytes())
        for j in range(0,n,N):
            length=lib.encode(full.ctypes.data+2*j,ptr(j),min(N,n-j),table.ctypes.data,buf,len(buf))
            assert length>=4
            z.write(struct.pack('<I',length))
            z.write(ct.string_at(ct.addressof(buf)+len(buf)-length,length))
    result=np.empty(N,dtype='uint16')
    matches=0
    with out.open('rb') as z:
        assert z.read(4)==(b'K2R2' if mode.startswith('precise') else b'K2R1') and z.read(32).hex()==info['expanded']
        decoded=z.read(size)
        assert decoded==header
        dig=hashlib.sha256(decoded)
        t=np.frombuffer(z.read(f.nbytes),dtype='<u2').reshape(f.shape)
        enc,dec=lookup(t)
        for j in range(0,n,N):
            length=struct.unpack('<I',z.read(4))[0]
            b=z.read(length)
            k=min(n-j,N)
            assert len(b)==length and lib.decode(result.ctypes.data,ptr(j),k,enc.ctypes.data,dec.ctypes.data,b,length)==1
            assert np.array_equal(result[:k],full[j:j+k])
            dig.update(result[:k].tobytes())
            if p is not None:matches+=int(np.count_nonzero(result[:k]==p[j:j+k]))
        assert not z.read(1)
    assert dig.hexdigest()==digest
    detail=pages(out)
    return dict(label=label,checkpoint=digest,generated_matches=matches if label not in ('none','spread') else None,
                correction_bytes=out.stat().st_size,total_bytes=info['bytes']+out.stat().st_size,
                sha256=hashfile(out),page_stats=detail,total_eth_at_005=(info['creation_gas']+detail['creation_gas'])/2e10)
if __name__=='__main__':
    for label in sys.argv[1:]:
        stats=run(label)
        save(label+'_repair',stats)
        print(stats,flush=True)
