"""Build the full lossless projection stream and the authenticated matrix directory."""
from pathlib import Path
import ctypes as ct, sys, json, os
here=Path(__file__).resolve().parent
prev=here.parent/'v22'
sys.path.insert(0,str(prev))
from fixture import v, sha, u, cache, evm, live, slot, np, spec, Run, clock, control
from generate import install, deploy, fold
from footprint import estimate, construction
directory=cache/'dense23'
file=directory/'projection.bin'
limit=24575
index=here/'results/layout.json'

def matrix_groups():
    return {k:(0,i,w,h) for i,(k,off,w,h) in enumerate(v.tiles.matrices())}

def build():
    t=clock()
    directory.mkdir(exist_ok=True)
    a=Run(single=True)
    groups=matrix_groups()
    counts=np.zeros(65536,dtype='int64')
    for k in groups:
        x=a.arr(k).reshape(-1)
        for j in range(0,len(x),1<<21):
            counts+=np.bincount(x[j:j+(1<<21)],minlength=65536)
    assert int(counts.sum())==spec['weights']
    freq=np.argsort(-counts,kind='stable')[:np.count_nonzero(counts)]
    vals=np.r_[np.uint16(0),freq[freq!=0]].astype('uint16')
    assert len(vals)<8192-128
    inverse=np.zeros(8192,dtype='uint16')
    inverse[128:128+len(vals)]=vals
    codes=np.zeros(65536,dtype='uint16')
    codes[vals]=128+np.arange(len(vals))
    coeff=np.ldexp((vals.astype('<u4')<<16).view('<f4').astype('float64'),45)
    assert (np.trunc(coeff)==coeff).all() and abs(coeff).max()<2**48
    table=coeff.astype('>i8').tobytes()
    assert len(table)<=3*limit
    fn=ct.CDLL(str(here/'codec.so')).encode
    fn.argtypes=[ct.c_void_p,ct.c_uint,ct.c_uint,ct.c_void_p,ct.c_void_p,ct.c_void_p]
    fn.restype=ct.c_size_t
    buf=ct.create_string_buffer(6*65536)
    desc=bytearray()
    first=0x1000000
    sizes=[]
    peak=0
    count=0
    tail=0
    with (directory/'projection.part').open('wb') as f:
        for k,(_,i,w,h) in groups.items():
            assert len(desc)==i*96
            x=a.arr(k)
            assert x.flags.c_contiguous and x.shape==(h,w)
            rows=8 if w==5120 else 32
            start=f.tell()
            rolling=bytes(32)
            for j in range(0,h,rows):
                b=x[j:j+rows]
                size=fn(b.ctypes.data,len(b),w,codes.ctypes.data,inverse.ctypes.data,buf)
                assert 4+rows*w*11//8<=size<=6*65536
                data=buf[:size]
                rolling=sha(rolling+sha(data))
                f.write(data)
                tail+=int.from_bytes(data[:4],'big')//4
                peak=max(peak,size)
                count+=1
            n=f.tell()-start
            sizes.append(n)
            desc.extend(u(first)+u(n)+rolling)
            first+=(n+limit-1)//limit
    assert tail==int(counts[vals[1920:]].sum())
    hist=counts[counts>0]/counts.sum()
    info=dict(checkpoint=spec['checkpoint'],weights=spec['weights'],distinct=len(hist),
              empirical_bits_per_projection=float(-np.sum(hist*np.log2(hist))),
              codes=1919,exceptions=tail,groups=count,group_max=peak,projection_bytes=sum(sizes),
              projection_pages=first-0x1000000,directory_sha256=sha(desc).hex(),table_sha256=sha(table).hex(),
              table_bytes=len(table),sizes=sizes)
    assert len(desc)==197*96
    if index.exists(): assert info==json.loads(index.read_text())
    else: index.write_text(json.dumps(info,indent=2)+'\n')
    (directory/'table.bin').write_bytes(table)
    (directory/'descriptor.bin').write_bytes(desc)
    (directory/'projection.part').replace(file)
    print('encoded all projections',clock()-t,{k:v for k,v in info.items() if k!='sizes'})

if __name__=='__main__': build()
