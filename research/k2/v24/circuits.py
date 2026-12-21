"""Compare reversible index circuits on one predetermined tile per matrix."""
from state import matrices,prior,np,json,here
def layouts():
    q=np.arange(65536,dtype=np.uint32)
    row,col=q>>8,q&255
    interleave=sum((((row>>i)&1)<<(2*i+1))|(((col>>i)&1)<<(2*i)) for i in range(8))
    mix=(row<<8)|(col^row)
    gray=q^(q>>1)
    xor=(row^col)<<8|col
    return dict(identity=q,interleaved=interleave,column_xor=mix,row_xor=xor,
                gray=gray,interleaved_column_xor=interleave[mix],interleaved_gray=interleave[gray],
                crossed=interleave[(row<<8)|(col^(((row<<3)|(row>>5))&255))])
def run():
    perm=layouts()
    q=np.arange(65536)
    for p in perm.values():
        assert np.array_equal(np.sort(p),q)
    top=[]
    ranks=[]
    for name,x in matrices():
        h,w=x.shape
        i,j=256*(h//512),256*(w//512)
        tile=x[i:i+256,j:j+256]
        f=(tile.astype('<u4')<<16).view('<f4').astype('float64').ravel()
        states=np.stack([f[p].reshape(256,256) for p in perm.values()])/np.linalg.norm(f)
        s=np.linalg.svd(states,compute_uv=False)
        ranks.append((s>s[:,0:1]*256*np.finfo('float64').eps).sum(1))
        top.append((s[:,:11]**2).sum(1))
    result=dict(checkpoint=prior['checkpoint'],tiles=len(top),layouts=list(perm),min_ranks=np.min(ranks,axis=0).tolist(),
                mean_upper=np.mean(top,axis=0).tolist(),adaptive_upper=float(np.max(top,axis=1).mean()))
    print(result)
    (here/'results/circuits.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':run()
