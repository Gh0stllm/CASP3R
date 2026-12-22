"""Encode and round-trip every K2 projection using paired scales."""
from scale import counts,fit,here,np,json,prior
import sys,ctypes as ct,hashlib
sys.path.insert(0,str(here.parent/'v23'))
from layout23 import matrix_groups,cache,Run,sha,u,limit

folder=cache/'factors26'
report=here/'results/layout.json'
def tables(p):
    order,(bits,k,esc,lens)=fit(p,12)
    assert k<len(order)
    enc=np.zeros(4096,dtype='uint32')
    dec=np.zeros(4096,dtype='uint32')
    code=0
    for j in sorted(range(k+1),key=lambda j:(lens[j],j)):
        n=lens[j]
        assert code%(1<<(12-n))==0
        val=(n<<16)|(code>>(12-n))
        if j==k:
            escape=val|32768
            a=b=255
        else:
            enc[order[j]]=val
            a,b=divmod(int(order[j]),64)
        dec[code:code+(1<<(12-n))]=(n<<24)|(a<<16)|(b<<8)
        code+=1<<(12-n)
    assert code==4096 and dec.min()>0
    enc[enc==0]=escape
    signed=[(128+(x&127))*(-1 if x&128 else 1) for x in range(256)]
    return enc,dec,np.asarray(signed,dtype='>i2').tobytes()+dec.astype('>u4').tobytes(),dict(
        pair_codes=k,escapes=esc,scale_bits=bits,observed=len(order))

def build():
    folder.mkdir(exist_ok=True)
    enc,dec,table,info=tables(counts())
    assert len(table)==16896
    fn=ct.CDLL(str(here/'pack.so')).pack
    P,U=ct.c_void_p,ct.c_uint
    fn.argtypes=[P,U,U,P,P,P,ct.c_size_t];fn.restype=ct.c_size_t
    buf=ct.create_string_buffer(65536*3+32)
    a=Run(single=True)
    desc=bytearray()
    sizes=[]
    peak=count=weights=0
    first=0x1000000
    dig=hashlib.sha256()
    with (folder/'stream.part').open('wb') as f:
        for name,(_,i,w,h) in matrix_groups().items():
            x=a.arr(name)
            assert x.flags.c_contiguous and x.shape==(h,w)
            rows=8 if w==5120 else 32
            assert h%rows==0 and len(desc)==i*96
            start=f.tell()
            rolling=bytes(32)
            for y in range(0,h,rows):
                block=x[y:y+rows]
                n=fn(block.ctypes.data,rows,w,enc.ctypes.data,dec.ctypes.data,buf,len(buf))
                assert n>rows*w+4 and n<=3*rows*w+4
                data=buf[:n]
                rolling=sha(rolling+sha(data))
                peak=max(peak,n);count+=1;weights+=block.size
                f.write(data);dig.update(data)
            size=f.tell()-start
            desc.extend(u(first)+u(size)+rolling)
            sizes.append(size)
            first+=(size+limit-1)//limit
            if i%40==0:print(i,peak,weights)
    assert weights==979501056 and len(desc)==197*96
    assert 0<=8*(sum(sizes)-weights-count*4)-info['scale_bits']<=7*count
    info.update(checkpoint=prior['checkpoint'],weights=weights,projection_bytes=sum(sizes),groups=count,max_group=peak,
                table=sha(table).hex(),directory=sha(desc).hex(),projection_sha256=dig.hexdigest(),
                page_count=first-0x1000000,sizes=sizes)
    if report.exists():assert json.loads(report.read_text())==info
    else:report.write_text(json.dumps(info,indent=2)+'\n')
    (folder/'table.bin').write_bytes(table)
    (folder/'directory.bin').write_bytes(desc)
    (folder/'stream.part').replace(folder/'stream.bin')
    print({k:v for k,v in info.items() if k!='sizes'})
if __name__=='__main__':build()
