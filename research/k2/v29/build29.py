"""Pack the 197 K2 projections without changing a coefficient."""
from survey29 import *
import ctypes as ct
def main():
    t=clock()
    groups=matrix_groups()
    a=Run(single=True)
    hist=np.load(store/'hist.npy')
    assert hist.shape==(197,65536)
    total=hist.sum(0)
    ids=np.r_[0,np.flatnonzero(total)[np.flatnonzero(total)!=0]].astype('uint16')
    assert len(ids)<8192 and total.sum()==spec['weights']
    reverse=np.zeros(65536,dtype='uint16')
    reverse[ids]=np.arange(len(ids))
    coeff=np.ldexp((ids.astype('<u4')<<16).view('<f4').astype('float64'),45)
    assert (np.trunc(coeff)==coeff).all() and abs(coeff).max()<2**48
    table=coeff.astype('>i8').tobytes()
    assert len(table)==54264
    fn=ct.CDLL(str(store/'codec.so')).encode
    fn.argtypes=[ct.c_void_p,ct.c_uint,ct.c_uint]+[ct.c_void_p]*6
    fn.restype=ct.c_size_t
    buf=ct.create_string_buffer(6*65536)
    decoded=np.empty(65536,dtype='uint16')
    desc=bytearray()
    palettes=bytearray()
    first=0x1000000
    sizes=[]
    peak=count=tail=exceptions=verified=0
    with (store/'projection.part').open('wb') as f:
        for k,(_,i,w,h) in groups.items():
            assert len(desc)==i*96
            x=a.arr(k)
            assert x.flags.c_contiguous and x.shape==(h,w)
            order=np.argsort(-hist[i],kind='stable')
            hot=order[(order!=0)&(hist[i,order]!=0)][:2015]
            exceptions+=int(hist[i].sum()-hist[i,0]-hist[i,hot].sum())
            local=np.full(65536,32,dtype='uint16')
            local[hot]=33+np.arange(len(hot))
            lookup=np.zeros(2016,dtype='uint16')
            lookup[1:len(hot)+1]=reverse[hot]
            palette=(lookup*8).astype('>u2').tobytes()
            palettes.extend(palette)
            rolling=sha(palette)
            rows=8 if w==5120 else 32
            start=f.tell()
            for j in range(0,h,rows):
                b=x[j:j+rows]
                size=fn(b.ctypes.data,len(b),w,local.ctypes.data,lookup.ctypes.data,
                        ids.ctypes.data,reverse.ctypes.data,buf,decoded.ctypes.data)
                assert 4+rows*w*11//8<=size<=6*65536,(k,j,size)
                data=buf[:size]
                extra=int.from_bytes(data[:4],'big')
                assert size==4+rows*w*11//8+extra and extra%3==0
                rolling=sha(rolling+sha(data))
                f.write(data)
                tail+=extra//3
                peak=max(peak,size)
                count+=1
                verified+=len(b)*w
            n=f.tell()-start
            sizes.append(n)
            desc.extend(u(first)+u(n)+rolling)
            first+=(n+limit-1)//limit
    assert exceptions==13676800 and verified==spec['weights'] and count==20376
    info=dict(checkpoint=spec['checkpoint'],verified=verified,groups=count,max_group=peak,
        exceptions=exceptions,gap_extensions=tail-exceptions,projection_bytes=sum(sizes),
        palette_bytes=len(palettes),table_bytes=len(table),descriptor_bytes=len(desc),
        projection_pages=first-0x1000000,table_sha256=sha(table).hex(),
        directory_sha256=sha(desc).hex(),palettes_sha256=sha(palettes).hex(),sizes=sizes)
    (store/'projection.part').replace(store/'projection.bin')
    for name,data in [('descriptor',desc),('table',table),('palettes',palettes)]:
        (store/(name+'.bin')).write_bytes(data)
    save('layout',info)
    print('roundtrip seconds',clock()-t,{k:v for k,v in info.items() if k!='sizes'})
if __name__=='__main__':main()
