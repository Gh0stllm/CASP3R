"""Rebuild the precise archive from the two payloads. No torch, model or tokenizer."""
import argparse,ctypes as ct,hashlib,json,sys,time
from pathlib import Path
import numpy as np
assert sys.byteorder=='little' and __debug__
here=Path(__file__).resolve().parent
expected='6392cc67c8dcc7aef1575f94ecdf3c7113b7d0e8f4e7058c4c3c74d4d876c365'
N=262144

def buckets(meta,scales):
    consumed=0
    for key,item in sorted(meta.items(),key=lambda x:x[1]['data_offsets'][0]):
        shape=item['shape']
        assert item['data_offsets'][0]==consumed and item['dtype']=='BF16'
        consumed+=int(np.prod(shape))*2
        if len(shape)==1:
            yield np.zeros(shape[0],dtype='<u2')
            continue
        h,w=shape
        row=np.frombuffer(scales.read(h),dtype=np.int8).astype('int32')
        col=np.frombuffer(scales.read(w),dtype=np.int8).astype('int32')
        assert len(row)==h and len(col)==w
        for i in range(0,h,128):
            ix=np.clip((row[i:i+128,None]+col+2)//4+16,0,31)
            yield ((224+ix)*64).astype('<u2').ravel()
    assert not scales.read(1)

def restore(folder,target):
    assert not target.exists()
    sha=hashlib.sha256()
    predhash=hashlib.sha256()
    dec=ct.CDLL(str(here/'wide.so')).decode
    P,U=ct.c_void_p,ct.c_uint
    dec.argtypes=[P,P,U,P,P,P,U]
    dec.restype=ct.c_int
    start=time.perf_counter()
    with (folder/'precise.repair').open('rb') as f,(folder/'spread.bin').open('rb') as profile,target.open('xb') as out:
        assert f.read(4)==b'K2R2'
        expected_profile=f.read(32)
        h=f.read(8)
        assert int.from_bytes(h,'little')==29312
        h+=f.read(29312)
        meta=json.loads(h[8:])
        assert len(meta)==255
        out.write(h);sha.update(h);predhash.update(h)
        frequencies=np.frombuffer(f.read(32*4096*2),dtype='<u2').reshape(32,4096)
        assert np.all(frequencies.sum(1)==32768)
        d=np.zeros((32,4096),dtype='uint32')
        inv=np.empty((32,32768),dtype='uint16')
        for i,freq in enumerate(frequencies):
            off=0
            for j in np.flatnonzero(freq):
                size=int(freq[j])
                d[i,j]=size*65536+off
                inv[i,off:off+size]=j
                off+=size
        buf=np.empty(N,dtype='<u2')
        values=np.empty(N,dtype='<u2')
        def emit(k):
            n=int.from_bytes(f.read(4),'little')
            assert 4<=n<=4*N+16
            b=f.read(n)
            assert len(b)==n
            assert dec(values.ctypes.data,buf.ctypes.data,k,d.ctypes.data,inv.ctypes.data,b,n)==1
            out.write(values[:k]);sha.update(values[:k]);predhash.update(buf[:k])
        used=0
        for row in buckets(meta,profile):
            while len(row):
                take=min(N-used,len(row))
                buf[used:used+take]=row[:take]
                used+=take
                row=row[take:]
                if used==N:
                    emit(used)
                    used=0
        if used:emit(used)
        assert predhash.digest()==expected_profile and not f.read(1)
        assert sha.hexdigest()==expected
    return dict(checkpoint=sha.hexdigest(),bytes=target.stat().st_size,
                inputs=['spread.bin','precise.repair'],seconds=time.perf_counter()-start)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('folder',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    info=restore(a.folder,a.output)
    print(info)
    (here/'results/restore.json').write_text(json.dumps(info,indent=2)+'\n')
