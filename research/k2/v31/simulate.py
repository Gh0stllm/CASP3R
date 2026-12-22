"""Exact unnormalized Hadamard gates on 8 address qubits. Test full-value 3D tiles."""
from cubes import *
import heapq
def costs(symbols):
    # Optimal prefix tree on the sample, with an optimistic free dictionary.
    _,counts=np.unique(symbols,return_counts=True)
    queue=counts.tolist()
    heapq.heapify(queue)
    bits=0
    while len(queue)>1:
        n=heapq.heappop(queue)+heapq.heappop(queue)
        bits+=n
        heapq.heappush(queue,n)
    return dict(symbols=len(counts),tree_bits=bits,bits_per_weight=bits/symbols.size,
                zeros=int((symbols==0).sum()))
def transform(x,mask):
    y=x.copy()
    for bit in range(8):
        if not mask>>bit&1:continue
        z=y.reshape(len(x),-1,2,1<<bit)
        u,v=z[:,:,0].copy(),z[:,:,1].copy()
        z[:,:,0]=u+v
        z[:,:,1]=u-v
    return y
def main():
    _,m=source()
    rng=np.random.default_rng(30031)
    blocks=[]
    for keys in groups(m):
        h,w=m[keys[0]].shape
        loc=rng.choice((h//8)*(w//8),size=64,replace=False)
        r=(loc//(w//8))[:,None,None]*8+np.arange(8)[None,:,None]
        c=(loc%(w//8))[:,None,None]*8+np.arange(8)[None,None,:]
        blocks.append(np.stack([m[k][r,c] for k in keys],axis=1))
    assert len(blocks)==49
    a=np.concatenate(blocks).reshape(-1,256)
    values=np.ldexp((a.astype('<u4')<<16).view('<f4').astype('float64'),45)
    x=values.astype(np.int64)
    assert np.array_equal(x,values) and abs(x).max()<2**48
    # Batch normalized states for the central 4|4 qubit Schmidt cut.
    # These floating point diagnostics are never used to encode the model.
    mag=x.astype('float64')
    norm=np.linalg.norm(mag,axis=1)
    assert np.all(norm>0)
    states=(mag/norm[:,None]).reshape(-1,16,16)
    s=np.linalg.svd(states,compute_uv=False)
    assert np.allclose((s*s).sum(1),1)
    report=dict(checkpoint=expected,cubes=len(a),shape=[4,8,8],seed=30031,
                sampled=int(x.size),qubits=8,full_numerical_rank_at_1e_10=int((s[:,-1]>1e-10).sum()),
                smallest_singular=float(s.min()),methods={})
    for mask in (0,7,56,192,63,199,248,255):
        # Only the common 2^(-popcount/2) normalization factor is omitted.
        y=transform(x,mask)
        assert np.array_equal(transform(y,mask),x*(1<<bin(mask).count('1')))
        out=costs(y)
        report['methods'][str(mask)]=out
        print(mask,out,flush=True)
    save('simulation',report)
if __name__=='__main__':main()
