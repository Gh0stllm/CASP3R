"""Empirical stress test. Give prediction of each sign free access to magnitudes."""
from inputs import *
import math,numpy as np,zlib
def bill(b):
    gas=0
    for j in range(0,len(b),24575):
        page=b'\0'+b[j:j+24575]
        n=len(page)
        init=b'\x61'+n.to_bytes(2,'big')+bytes.fromhex('80600a5f395ff3')+page
        w=(n+31)//32
        gas+=53000+16*len(init)-12*init.count(0)+2*((len(init)+31)//32)+16+6*w+w*w//512+200*n
    return gas
def entropy(c):
    # Bernoulli MLE. Even give the decoder its fitted counts for free.
    total=c.sum(-1,keepdims=True)
    return float((c*(np.log2(np.maximum(1,total))-np.log2(np.maximum(1,c)))).sum())
def main():
    src=cache.parent/'restored.safetensors'
    chk=hashlib.sha256()
    with src.open('rb') as f:
        h=f.read(8)
        h+=f.read(int.from_bytes(h,'little'))
        chk.update(h)
    packed=bytearray()
    overall=np.zeros(2,dtype='int64')
    cross=np.zeros((2,32768,2),dtype='int64')
    nmat=0
    bits={k:0. for k in ['per_tensor','per_tensor_and_magnitude','per_row','per_column','per_tensor_and_causal_neighbors','per_tensor_magnitude_and_neighbors']}
    data=np.memmap(src,mode='r',dtype='<u2',offset=len(h))
    for k,meta in sorted(json.loads(h[8:]).items(),key=lambda kv:kv[1]['data_offsets'][0]):
        a,b=meta['data_offsets']
        assert a==len(packed)*16 and meta['dtype']=='BF16'
        words=data[a//2:b//2].reshape(-1,meta['shape'][-1])
        assert words.size%8==0
        chk.update(words)
        sign=(words>>15).astype(np.uint8)
        enc=np.packbits(sign)
        assert np.array_equal(np.unpackbits(enc).reshape(sign.shape),sign)
        packed.extend(enc.tobytes())
        cnt=np.bincount(sign.ravel(),minlength=2)
        overall+=cnt
        bits['per_tensor']+=entropy(cnt)
        for name,axis in [('per_column',0),('per_row',1)]:
            neg=sign.sum(axis=axis,dtype='int64')
            bits[name]+=entropy(np.stack([words.shape[axis]-neg,neg],axis=-1))
        hist=np.zeros((32768,2),dtype='int64')
        for j in range(0,len(words),512):
            w=words[j:j+512]
            ix=(w<<1)|(w>>15)
            sample=np.bincount(ix.ravel(),minlength=65536).reshape(32768,2)
            hist+=sample
            cross[(j//512)%2]+=sample
        bits['per_tensor_and_magnitude']+=entropy(hist)
        adj=np.zeros((8,2),dtype='int64')
        joint=np.zeros((8*32768,2),dtype='int64')
        for j in range(0,len(words),512):
            # Previous column, previous row and upper left. No future sign is used.
            s=sign[j:j+512]
            x=np.zeros_like(s)
            x[:,1:]=s[:,:-1]
            x[1:,:]|=s[:-1,:]<<1
            x[1:,1:]|=s[:-1,:-1]<<2
            if j:
                x[0,:]|=sign[j-1,:]<<1
                x[0,1:]|=sign[j-1,:-1]<<2
            adj+=np.bincount(((x<<1)|s).ravel(),minlength=16).reshape(8,2)
            w=words[j:j+512]
            val=(x.astype('uint32')<<16)|((w<<1)|(w>>15))
            joint+=np.bincount(val.ravel(),minlength=8*65536).reshape(8*32768,2)
        bits['per_tensor_and_causal_neighbors']+=entropy(adj)
        bits['per_tensor_magnitude_and_neighbors']+=entropy(joint)
        nmat+=1
        if nmat%50==0:print('tensor',nmat,flush=True)
    n=int(overall.sum())
    assert n==1078285824 and nmat==255 and chk.hexdigest()==ref['checkpoint']
    # Held-out evaluation across alternating 512-row stripes, conditioning on magnitude only.
    xbits=0.
    for i in range(2):
        train=cross[i]+0.5
        xbits-=float((cross[1-i]*np.log2(train/train.sum(1,keepdims=True))).sum())
    z=zlib.compress(packed,1)
    assert zlib.decompress(z)==packed
    stats=dict(checkpoint=chk.hexdigest(),parameters=n,negative=int(overall[1]),tensors=nmat,
        bytes=len(packed),sha256=hashlib.sha256(packed).hexdigest(),zlib_bytes=len(z),raw_creation_gas=bill(packed),
        zlib_creation_gas=bill(z),conditioned_bits_per_sign={k:v/n for k,v in bits.items()},
        cross_validated_magnitude_bits_per_sign=xbits/n,
        budget_bits_per_weight_at_005=8*20_000_000_000/200/n)
    print(stats,flush=True)
    save('signs',stats)
if __name__=='__main__':main()
