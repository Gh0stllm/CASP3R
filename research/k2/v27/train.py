"""Learn one signed dictionary per matrix family and per-matrix bilinear factors."""
from common import *

def lowrank(x,r):
    # Two subspace iterations and a projected SVD, on the shorter dimension.
    transpose=x.shape[0]<x.shape[1]
    a=x.T if transpose else x
    def qr(b):return torch.linalg.qr(b,mode='reduced').Q
    q=qr(a@torch.randn(a.shape[1],r+12))
    for _ in range(2):q=qr(a@qr(a.T@q))
    u,s,v=torch.linalg.svd(q.T@a,full_matrices=False)
    d=s[:r].sqrt()
    l=((q@u[:,:r])*d).bfloat16()
    b=(d[:,None]*v[:r]).bfloat16()
    return (b.T.contiguous(),l.T.contiguous()) if transpose else (l,b)

def nearest(x,centers):
    out=[]
    bias=-0.5*centers.square().sum(1)
    for a in x.split(32768):
        z=a@centers.T
        i=z.abs().add_(bias).argmax(1)
        sign=(z.gather(1,i[:,None]).flatten()<0).long()
        out.append(i*2+sign)
    return torch.cat(out)

def train(arrays,width):
    # Sample weight blocks uniformly across layers of the same family.
    books=[]
    for k in range(9):
        mats=[x for key,x in arrays.items() if x.ndim==2 and family(key)==k]
        samples=[]
        for x in mats:
            y=x.view(-1,256)
            y=y[torch.randint(len(y),(8192//len(mats),))].float()
            samples.append(y/(y.square().mean(1,keepdim=True).sqrt()+1e-20))
        x=torch.cat(samples).view(-1,16)
        centers=x[torch.randperm(len(x))[:width]]
        for _ in range(12):
            idx=nearest(x,centers)
            vals=x*(1-2*(idx%2))[:,None]
            count=torch.bincount(idx//2,minlength=width)
            total=torch.zeros_like(centers).index_add_(0,idx//2,vals)
            centers=torch.where(count[:,None]>0,total/count.clamp_min(1)[:,None],centers)
        books.append(centers.bfloat16())
        print('trained',kinds[k],width,flush=True)
    return torch.stack(books)

def encode(x,book,bits):
    c=book.float()
    a=x.reshape(-1,256)
    rms=a.square().mean(1,keepdim=True).sqrt().clamp_min(1e-20)
    idx=nearest((a/rms).view(-1,16),c)
    b=(c[idx//2]*(1-2*(idx%2))[:,None]).view(-1,256)
    # Least-squares amplitude per 256 weights. The stored BF16 multiplier
    # maps to an unsigned byte, and a per-matrix unit fixes the range.
    scale=(a*b).sum(1)/b.square().sum(1).clamp_min(1e-20)
    unit=(torch.quantile(scale,0.9999).clamp_min(1e-20)/255).bfloat16()
    quant=(scale/unit.float()).round().clamp(0,255).byte()
    packed=np.zeros((len(a),bits*2+1),dtype='uint8')
    packed[:,0]=quant.numpy()
    ii=idx.numpy().reshape(-1,16)
    for j in range(16):
        off=j*bits
        v=ii[:,j]<<(off%8)
        packed[:,1+off//8]|=v.astype('uint8')
        if bits>8:packed[:,2+off//8]|=(v>>8).astype('uint8')
    return raw(unit[None])+packed.tobytes()

@torch.inference_mode()
def run(label):
    header,arrays=source()
    rank,bits={'rank':(44,0),'vectors':(0,10),'combined':(8,8)}[label]
    torch.manual_seed(2701)
    books=train(arrays,1<<(bits-1)) if bits else None
    tmp=path(label).with_suffix('.part')
    t=time.perf_counter()
    with tmp.open('wb') as f:
        f.write(b'K2GEN1'+bytes([rank,bits])+header)
        if bits:f.write(raw(books))
        for i,(key,x) in enumerate(arrays.items()):
            if x.ndim==1:
                f.write(raw(x))
                continue
            a=x.float()
            if rank:
                l,b=lowrank(a,rank)
                f.write(raw(l)+raw(b))
                if bits:a-=l.float()@b.float()
            if bits:
                f.write(encode(a,books[family(key)],bits))
            if i%25==0:print(label,i,round(time.perf_counter()-t,2),flush=True)
    tmp.replace(path(label))
    print(label,path(label).stat().st_size,pages(path(label)))
if __name__=='__main__':run(sys.argv[1])
