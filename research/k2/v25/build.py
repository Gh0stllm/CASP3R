"""All checkpoint tensors, including reconstruction and per-matrix ablations."""
from survey import matrices,base,prior,checkpoint,here,np,json,os
from pathlib import Path
import ctypes as ct,hashlib,struct,time
data=Path(os.environ['K2CACHE'])/'procedural25'
file=data/'stream.bin'
record=here/'results/layout.json'
sha=lambda b:hashlib.sha256(b).digest()
u32=lambda i:struct.pack('>I',i)
ROWS=16
P=ct.c_void_p
U=ct.c_uint
def tables(h):
    # Round relative frequencies, reserving at least one slot per observed symbol.
    freq=np.zeros(2048,dtype='int64')
    pos=np.where(h>0)[0]
    freq[pos]=1
    # Optimum allocation for the observed histogram, by diminishing marginal gains.
    import heapq, math
    gains=[(-int(h[i])*math.log(2),i) for i in pos]
    heapq.heapify(gains)
    for _ in range(16384-len(pos)):
        _,i=heapq.heappop(gains)
        freq[i]+=1
        heapq.heappush(gains,(-int(h[i])*math.log1p(1/int(freq[i])),i))
    assert freq.max()<=1024 and freq.sum()==16384
    start=freq.cumsum()-freq
    enc=((freq<<16)|start).astype('uint32')
    dec=np.array([(i<<21)|(int(f)<<10)|j for i,f in enumerate(freq) for j in range(f)],dtype='uint32')
    return enc,dec

def run():
    assert __debug__
    data.mkdir(exist_ok=True)
    t=time.perf_counter()
    lib=ct.CDLL(str(here/'codec.so'))
    lib.encode.argtypes=lib.decode.argtypes=[P,U,U,P,P,P,P,U]
    lib.encode.restype=U
    lib.decode.restype=ct.c_int
    mats=list(matrices())
    mats.sort(key=lambda a:a[1].offset)
    assert len(mats)==198
    preds=[]
    hist=np.zeros((2,2048),dtype='int64')
    for key,x in mats:
        r,c=base(x)
        preds.append((r.astype('<u2'),c.astype('<u2')))
        for j in range(0,len(x),512):
            z=x[j:j+512].astype('int32')
            hist[0]+=np.bincount(((z&32767)>>4).ravel(),minlength=2048)
            hist[1]+=np.bincount((((z-r[j:j+len(z),None]-c[None,:])&32767)>>4).ravel(),minlength=2048)
    codes=[tables(h) for h in hist]
    assert hist[0].sum()==hist[1].sum()==prior['parameters']-57*1536
    print('histograms ready',time.perf_counter()-t)
    with checkpoint.open('rb') as f:
        h=f.read(8)
        h+=f.read(int.from_bytes(h,'little'))
        meta=json.loads(h[8:])
    # A contiguous reconstruction appendix holds the original header and 1-D vectors.
    normdata=b''.join(np.memmap(checkpoint,dtype='<u2',mode='r',offset=len(h)+entry['data_offsets'][0],
                              shape=tuple(entry['shape'])).tobytes()
                      for _,entry in sorted(meta.items(),key=lambda z:z[1]['data_offsets'][0]) if len(entry['shape'])==1)
    assert len(normdata)==57*1536*2
    cap=ROWS*5120*4+32
    buffer=ct.create_string_buffer(cap)
    zero=np.zeros(5120,dtype='uint16')
    stats=[]
    with (data/'stream.part').open('wb') as out:
        out.write(bytes(198*20))
        for enc,dec in codes: out.write(dec.astype('>u4').tobytes())
        desc=bytearray()
        for idx,((key,x),(row,col)) in enumerate(zip(mats,preds)):
            height,width=x.shape
            assert height%ROWS==0 and width<=5120
            variants=[[],[]]
            for j in range(0,height,ROWS):
                block=x[j:j+ROWS]
                for mode,(r,c) in enumerate([(zero,zero),(row[j:j+ROWS],col)]):
                    enc=codes[mode][0]
                    n=lib.encode(block.ctypes.data,ROWS,width,r.ctypes.data,c.ctypes.data,enc.ctypes.data,buffer,cap)
                    assert 4<=n<=cap
                    variants[mode].append(ct.string_at(ct.addressof(buffer)+cap-n,n))
            lengths=[sum(map(len,a)) for a in variants]
            pbytes=2*(height+width)
            mode=int(lengths[1]+pbytes<lengths[0])
            addr=out.tell() if mode else 0
            if mode:
                out.write(row.astype('>u2').tobytes())
                out.write(col.astype('>u2').tobytes())
            ptr=out.tell()
            parts=variants[mode]
            cur=ptr+4*(len(parts)+1)
            desc.extend(struct.pack('>IIIII',height,width,addr,ptr,198*20+65536*mode))
            for part in parts: out.write(u32(cur));cur+=len(part)
            out.write(u32(cur))
            for part in parts:out.write(part)
            assert out.tell()==cur
            stats.append(dict(name=key,height=height,width=width,raw=lengths[0],residual=lengths[1],
                              generator=pbytes,chosen=mode,max_chunk=max(map(len,parts))))
            if not idx%40:print(idx,time.perf_counter()-t,flush=True)
        appendix=out.tell()
        out.write(h+normdata)
        out.seek(0);out.write(desc)
    tmp=data/'stream.part'
    # Independently parse the emitted stream. Never use the fitted predictors here.
    with tmp.open('rb') as f:
        descriptors=f.read(198*20)
        decoder=[np.frombuffer(f.read(65536),dtype='>u4').astype('uint32') for _ in range(2)]
        f.seek(appendix)
        header=f.read(len(h)); norms=f.read()
        assert header==h and normdata==norms
        dig=hashlib.sha256(header)
        cursor=0
        idx=0
        for key,entry in sorted(meta.items(),key=lambda z:z[1]['data_offsets'][0]):
            if len(entry['shape'])==1:
                dig.update(norms[cursor:cursor+3072]);cursor+=3072
                continue
            rows,w,addr,ptr,tab=struct.unpack_from('>IIIII',descriptors,20*idx)
            assert key==mats[idx][0] and (rows,w)==mats[idx][1].shape
            mode=int(addr!=0)
            assert tab==198*20+mode*65536
            if addr:
                f.seek(addr)
                r=np.frombuffer(f.read(2*rows),dtype='>u2').astype('uint16')
                c=np.frombuffer(f.read(2*w),dtype='>u2').astype('uint16')
            else:c=zero
            f.seek(ptr)
            starts=np.frombuffer(f.read((rows//ROWS+1)*4),dtype='>u4')
            dest=np.empty((ROWS,w),dtype='<u2')
            for j,(lo,hi) in enumerate(zip(starts,starts[1:])):
                assert f.tell()==lo and hi>lo
                b=f.read(int(hi)-int(lo))
                rr=r[j*ROWS:] if addr else zero
                assert lib.decode(dest.ctypes.data,ROWS,w,rr.ctypes.data,c.ctypes.data,decoder[mode].ctypes.data,b,len(b))==1
                assert np.array_equal(dest,mats[idx][1][j*ROWS:j*ROWS+ROWS])
                dig.update(dest.tobytes())
            idx+=1
    assert dig.hexdigest()==prior['checkpoint'] and cursor==len(norms) and idx==198
    total=tmp.stat().st_size
    summ=dict(checkpoint=dig.hexdigest(),parameters=prior['parameters'],rows_per_group=ROWS,appendix=appendix,
              header=len(h),norm_bytes=len(normdata),bytes=total,descriptors=198*20,tables=131072,
              offsets=sum((d['height']//ROWS+1)*4 for d in stats),
              predictors=sum(d['generator']*d['chosen'] for d in stats),
              generated=sum(d['chosen'] for d in stats),raw_all=sum(d['raw'] for d in stats),
              predictive_all=sum(d['residual']+d['generator'] for d in stats),
              payload=sum(d['residual'] if d['chosen'] else d['raw'] for d in stats))
    assert sum(summ[k] for k in ('header','norm_bytes','descriptors','tables','offsets','predictors','payload'))==total
    print(summ,time.perf_counter()-t)
    summ['matrices']=stats
    if record.exists():assert json.loads(record.read_text())==summ
    else:record.write_text(json.dumps(summ,indent=2)+'\n')
    tmp.replace(file)
if __name__=='__main__':run()
