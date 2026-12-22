"""Expand only the learned file. The original weight file is never opened here."""
from common import *

def unpack(b,bits,book,shape):
    stride=2*bits+1
    scale=readbf(b[:2],(1,)).float()
    packed=np.frombuffer(b,dtype='uint8',offset=2).reshape(-1,stride)
    codes=np.empty((len(packed),16),dtype='int32')
    for j in range(16):
        pos=j*bits
        low=packed[:,1+pos//8].astype('int32')
        high=packed[:,2+pos//8].astype('int32') if bits>8 else 0
        codes[:,j]=((low+(high<<8))>>(pos%8))&((1<<bits)-1)
    i=torch.from_numpy(codes).flatten()
    signed=book.float()[i>>1]*(1-2*(i&1))[:,None]
    amp=torch.from_numpy(packed[:,0].copy()).float()*scale
    return (signed.view(-1,256)*amp[:,None]).view(shape)

@torch.inference_mode()
def expand(label):
    out=scratch/(label+'.safetensors')
    tmp=out.with_suffix('.tmp')
    with path(label).open('rb') as f,tmp.open('wb') as g:
        assert f.read(6)==b'K2GEN1'
        r,bits=f.read(2)
        n=f.read(8)
        meta=f.read(int.from_bytes(n,'little'))
        g.write(n+meta)
        if bits:
            k=1<<(bits-1)
            books=readbf(f.read(9*k*16*2),(9,k,16))
        for name,e in sorted(json.loads(meta).items(),key=lambda x:x[1]['data_offsets'][0]):
            assert g.tell()==len(meta)+8+e['data_offsets'][0]
            shape=e['shape']
            if len(shape)==1:
                g.write(f.read(2*shape[0]))
                continue
            h,w=shape
            x=0
            if r:
                left=readbf(f.read(h*r*2),(h,r))
                right=readbf(f.read(w*r*2),(r,w))
                x=left.float()@right.float()
            if bits:
                book=books[family(name[:-7])]
                n=2+(h*w//256)*(2*bits+1)
                x=x+unpack(f.read(n),bits,book,shape)
            assert torch.isfinite(x).all()
            g.write(raw(x.bfloat16()))
        assert not f.read(1)
    tmp.replace(out)
    info=dict(label=label,rank=r,bits=bits,bytes=path(label).stat().st_size,sha256=hashfile(path(label)),
              expanded=hashfile(out),**pages(path(label)))
    print(info)
    save(label,info)
if __name__=='__main__':expand(sys.argv[1])
