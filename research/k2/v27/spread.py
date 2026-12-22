"""A small generative model of weight distributions for exact conditional coding."""
from common import *

def fit():
    header,arrays=source()
    with (scratch/'spread.bin').open('wb') as out:
        # The full shape directory lives in the correction archive.
        for name,m in arrays.items():
            if m.ndim==1:continue
            x=m.float().square()
            mean=x.mean().clamp_min(1e-30)
            row=x.mean(1).clamp_min(1e-30)
            col=x.mean(0).clamp_min(1e-30)
            for logscale in (0.5*row.log2()+6,0.5*(col/mean).log2()):
                out.write((16*logscale).round().clip(-128,127).to(torch.int8).numpy().tobytes())
    return header

def expand(header):
    with (scratch/'spread.bin').open('rb') as inp,(scratch/'spread.safetensors').open('wb') as out:
        out.write(header)
        for name,e in sorted(json.loads(header[8:]).items(),key=lambda x:x[1]['data_offsets'][0]):
            assert out.tell()==len(header)+e['data_offsets'][0]
            if len(e['shape'])==1:
                out.write(bytes(e['shape'][0]*2))
                continue
            h,w=e['shape']
            row=np.frombuffer(inp.read(h),dtype='int8').astype('int16')
            col=np.frombuffer(inp.read(w),dtype='int8').astype('int16')
            # Synthesise an index for the conditional tables, not a point weight.
            for j in range(0,h,1024):
                k=np.clip((row[j:j+1024,None]+col[None,:]+2)//4+16,0,31)
                out.write(((k+224)<<6).astype('<u2').tobytes())
        assert not inp.read()
    model=scratch/'spread.bin'
    save('spread',dict(label='spread',bytes=model.stat().st_size,sha256=hashfile(model),
                       expanded=hashfile(scratch/'spread.safetensors'),**pages(model)))
if __name__=='__main__':expand(fit())
