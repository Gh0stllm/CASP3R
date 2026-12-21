"""A separate test of the sign bit cost. One binary outer product per matrix."""
from survey import matrices,prior,here,json,np
import zlib

def measure():
    streams={key:zlib.compressobj(1) for key in ('signs','residual','coefficients')}
    sizes=dict.fromkeys(streams,0)
    def append(key,a):
        packed=np.packbits(a)
        sizes[key]+=len(streams[key].compress(packed))
        return packed
    err=n=bits=0
    for name,x in matrices():
        y=(x>>15).astype('int8')
        h,w=y.shape
        n+=h*w
        bits+=h+w
        r=np.zeros(h,dtype='int8')
        for _ in range(4):
            c=((y^r[:,None]).sum(0,dtype='int32')>h//2).astype('int8')
            r=((y^c).sum(1,dtype='int32')>w//2).astype('int8')
        residual=y^r[:,None]^c
        err+=int(residual.sum())
        append('signs',y)
        code=np.unpackbits(append('coefficients',np.concatenate((r,c))))
        back=np.unpackbits(append('residual',residual)).reshape(h,w)
        assert np.array_equal(back^code[:h,None]^code[h:],y)
    for key,stream in streams.items():sizes[key]+=len(stream.flush())
    assert n==prior['parameters']-87552
    return dict(checkpoint=prior['checkpoint'],signs=n,raw_bytes=n//8,coeff_bits=bits,
                wrong=err,deflate_bytes=sizes,zlib=zlib.ZLIB_RUNTIME_VERSION)
if __name__=='__main__':
    report=measure()
    print(report)
    (here/'results/signs.json').write_text(json.dumps(report,indent=2)+'\n')
