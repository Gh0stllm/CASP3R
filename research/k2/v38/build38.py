"""Build contract pages using the fitted offsets. Check the exact integer results."""
from fit38 import here,cache,store,save,read,np,ct
import sys
sys.path.insert(0,str(here.parent/'v29'))
from survey29 import Run,matrix_groups,sha,clock,spec,limit,u
def main():
    t=clock()
    groups=matrix_groups()
    a=Run(single=True)
    hist=np.load(cache/'v29/hist.npy')
    assert hist.shape==(197,65536)
    total=hist.sum(0)
    ids=np.r_[0,np.flatnonzero(total)[np.flatnonzero(total)!=0]].astype('uint16')
    reverse=np.zeros(65536,dtype='uint16')
    reverse[ids]=np.arange(len(ids))
    coeff=np.ldexp((ids.astype('<u4')<<16).view('<f4').astype('float64'),45)
    assert (np.trunc(coeff)==coeff).all() and abs(coeff).max()<2**48
    values=coeff.astype('int64')
    table=coeff.astype('>i8').tobytes()
    assert len(table)==54264 and table==(cache/'v29/table.bin').read_bytes()
    fn=ct.CDLL(str(store/'codec.so')).encode
    fn.argtypes=[ct.c_void_p,ct.c_uint,ct.c_uint]+[ct.c_void_p]*8
    fn.restype=ct.c_size_t
    buf=ct.create_string_buffer(8*65536)
    decoded=np.empty(65536,dtype='int64')
    desc=bytearray()
    palettes=bytearray()
    first=0x1000000
    sizes=[]
    peak=count=records=rare=verified=0
    with np.load(store/'fit.npz') as a0:
        base,sel,shifts=[a0[k] for k in ['base','selectors','shifts']]
    over=sel>63
    base[over]=0
    sel[over]=0
    assert np.abs(shifts).max()<2**49 and not shifts[:,0].any()

    with (store/'projection.part').open('wb') as f:
        for k,(_,i,w,h) in groups.items():
            x=a.arr(k)
            assert x.flags.c_contiguous and x.shape==(h,w)
            order=np.argsort(-hist[i],kind='stable')
            ids=np.r_[0,order[(hist[i,order]!=0)&(order!=0)][:2047]].astype('uint16')
            assert len(ids)==2048 and np.array_equal(base[i,ids],np.arange(2048))
            hot=(8*reverse[ids[:2016]]).astype('>u2').tobytes()
            lut=values[reverse[ids]]
            assert lut.flags.c_contiguous and not lut[0]
            delta=np.r_[shifts[i,:64],lut[2016:],np.zeros(32,dtype='int64')]
            palette=hot+delta.astype('>i8').tobytes()
            assert len(palette)==5056
            palettes.extend(palette)
            rolling=sha(palette)
            rows=8 if w==5120 else 32
            start=f.tell()
            for j in range(0,h,rows):
                b=x[j:j+rows]
                size=fn(b.ctypes.data,len(b),w,base[i].ctypes.data,sel[i].ctypes.data,reverse.ctypes.data,
                        values.ctypes.data,lut.ctypes.data,delta.ctypes.data,buf,decoded.ctypes.data)
                assert 4+rows*w*11//8<=size<=100000,(k,j,size)
                data=buf[:size]
                short=int.from_bytes(data[:2],'big')
                long=int.from_bytes(data[2:4],'big')
                assert size==4+rows*w*11//8+short+long and short%14==long%4==0
                rolling=sha(rolling+sha(data))
                f.write(data)
                records+=short//14*8
                rare+=long//4
                peak=max(peak,size)
                count+=1
                verified+=len(b)*w
            n=f.tell()-start
            sizes.append(n)
            desc.extend(u(first)+u(n)+rolling)
            first+=(n+limit-1)//limit
    fit=read('fit')[2]
    assert fit['entries']==63 and rare==fit['absolute'] and verified==spec['weights'] and count==20376
    info=dict(checkpoint=spec['checkpoint'],verified=verified,groups=count,max_group=peak,
        adjustments=fit['adjusted'],padding_and_extensions=records-fit['adjusted'],literals=rare,projection_bytes=sum(sizes),
        palette_bytes=len(palettes),table_bytes=len(table),descriptor_bytes=len(desc),
        projection_pages=first-0x1000000,table_sha256=sha(table).hex(),
        directory_sha256=sha(desc).hex(),palettes_sha256=sha(palettes).hex(),sizes=sizes)
    (store/'projection.part').replace(store/'projection.bin')
    for name,data in [('descriptor',desc),('table',table),('palettes',palettes)]:
        (store/(name+'.bin')).write_bytes(data)
    save('layout',info)
    print('roundtrip seconds',clock()-t,{k:v for k,v in info.items() if k!='sizes'})
if __name__=='__main__':main()
