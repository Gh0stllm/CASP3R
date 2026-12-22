"""Fit a joint table of dyadic scales on adjacent projection columns."""
from planes import here, matrices, np, prior, json
import heapq
def counts():
    pair=np.zeros(4096,dtype='int64')
    for key,x in matrices():
        if key=='model.embed_tokens.weight':continue
        for j in range(0,len(x),512):
            a=x[j:j+512]
            e=((a>>7)&255)-89
            assert e.max()<39
            pair+=np.bincount(((e[:,::2]<<6)|e[:,1::2]).ravel(),minlength=4096)
    return pair

def fit(freq,width):
    # Canonical prefix over a frequency-ranked subset plus one escape.
    order=np.argsort(-freq,kind='stable')[:np.count_nonzero(freq)]
    # Sweep all subset sizes whose Huffman tree fits a direct table.
    f=freq[order]
    total=int(f.sum())
    best=None
    for take in range(1,len(f)+1):
        q=[(int(v),i,[i]) for i,v in enumerate(f[:take])]
        if take<len(f):q.append((total-int(f[:take].sum()),take,[take]))
        lengths=[0]*len(q)
        heapq.heapify(q)
        while len(q)>1:
            a,i,x=heapq.heappop(q);b,j,y=heapq.heappop(q)
            for z in x+y:lengths[z]+=1
            heapq.heappush(q,(a+b,min(i,j),x+y))
        if max(lengths)>width: continue
        bits=sum(n*int(v) for n,v in zip(lengths,f[:take]))
        miss=total-int(f[:take].sum())
        if miss: bits+=miss*(lengths[-1]+16)
        if best is None or bits<best[0]:best=bits,take,miss,lengths
    return order,best
if __name__=='__main__':
    p=counts()
    print(p.sum(),np.count_nonzero(p))
    for w in [10,11,12,13,14,15,16]:
        order,(bits,take,miss,l)=fit(p,w)
        print(w, take, miss, bits/(p.sum()*2)+8, max(l))
