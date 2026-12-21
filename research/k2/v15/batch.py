from sequence import *
clock=time.perf_counter
def qpack(x):
    a=x.detach().numpy().astype(np.float64).reshape(-1)
    assert np.isfinite(a).all() and abs(a).max()<2.**31
    hi=np.rint(a).astype(np.int64)
    hi+=(a-hi>=0.5)
    frac=np.ldexp(a-hi,64)
    lo=frac.astype(np.int64)
    assert np.array_equal(frac,lo)
    b=np.empty(len(a),dtype=[('high','>i4'),('low','>i8')])
    b['high']=hi-(lo<0);b['low']=lo
    return b.tobytes()
def vector(raw,n,d):
    x=np.frombuffer(raw,dtype='>i8').reshape(n,8+4*d)
    assert (x[:,3]==32).all() and (x[:,7]==d).all()
    v=x[:,8:].reshape(n,d,4)
    assert (v[:,:,:2]==-(v[:,:,2:3]<0).astype(np.int64)).all()
    z=v[:,:,2]+(v[:,:,3]<0)+np.ldexp(v[:,:,3].astype('float64'),-64)
    return torch.from_numpy(z.astype('float32'))
class Batch(Decode):
    def __init__(self,a):
        super().__init__(a)
        self.width={self.sel[k]:v for k,v in dict(rms=1536,residual=1536,rotate=2560,gate=1024,attention=256).items()}
        self.normdata=[]
        for i,w in enumerate(self.w):
            proof=b''.join(self.levels[j][(i>>j)^1] for j in range(6))
            self.normdata.append(self.sel['rms']+u(i)+proof+u(9*32)+u(10*32+len(w))+dyn(w))
    def simple(self,k,v):return self.sel[k]+u(32)+dyn(qpack(v))
    def request(self,msgs):
        n=len(msgs);sel=msgs[0][:4];size=len(msgs[0])
        assert all(len(m)==size and m[:4]==sel for m in msgs)
        d=self.width[sel];ret=64+32*d
        return self.rpc_features(msgs,d)
    def normalize(self,i,x):return self.request([self.normdata[i]+dyn(qpack(t)) for t in x])
    def project(self,key,x):
        h,c=self.a.arr(key).shape
        z=x.numpy().astype(np.float64);n=len(z)
        assert z.shape==(n,c) and 1<=n<=(7 if self.mode=="triple" else 6)
        s=(61-np.frexp(abs(z).max(axis=1))[1]).astype('int32')
        v=np.ldexp(z,s[:,None])
        assert np.isfinite(v).all() and np.max(abs(v))<2.**61 and (v==np.trunc(v)).all()
        y=self.rpc_mat(key,np.ascontiguousarray(v,dtype='<i8'))
        self.tape.append((key,h,c,s,y))
        lo=y[:,:,0];hi=y[:,:,1]+(lo<0)
        vals=np.ldexp(hi.astype('float64'),64)+lo.astype('float64')
        return torch.from_numpy(np.ldexp(vals,-45-s).T.astype('float32',order='C'))
    def layer(self,i,x):
        def p(name,v):return self.project(f'model.layers.{i}.'+name+'_proj',v)
        def residual(x,y):return self.request([self.simple('residual',torch.cat([a,b])) for a,b in zip(x,y)])
        z=self.normalize(i*2,x)
        q,k,v=[p('self_attn.'+a,z) for a in 'qkv']
        hist=self.kv[i];start=len(hist)
        r=self.request([self.simple('rotate',torch.cat([a,b,self.table[start+j]])) for j,(a,b) in enumerate(zip(q,k))])
        att=[]
        for j,row in enumerate(r):
            query=row[:2048].view(32,64)
            hist.append(torch.stack([row[2048:].view(8,64),v[j].view(8,64)]))
            kv=torch.stack(hist)
            heads=self.request([self.simple('attention',torch.cat([query[g*4:g*4+4],kv[:,0,g],kv[:,1,g]])) for g in range(8)])
            att.append(heads.flatten())
        x=residual(x,p('self_attn.o',torch.stack(att)))
        z=self.normalize(i*2+1,x)
        g=p('mlp.gate',z);up=p('mlp.up',z)
        ff=self.request([self.simple('gate',torch.cat([aa,bb])) for aa,bb in zip(g.reshape(-1,1024),up.reshape(-1,1024))])
        return residual(x,p('mlp.down',ff.reshape(len(x),5120)))
    def audit(self,n):
        meta=[[] for _ in range(n)]
        for key,h,c,s,y in self.tape:
            b=y.view('u1')[:,:,::-1]
            t=np.empty((h,64),dtype='u1')
            for j in range(len(s)):
                t[:,:48]=(b[:,j,:1]>>7)*255;t[:,48:]=b[:,j,:]
                dig=hashlib.sha256(t);dig.update(bytes(64*h))
                meta[j if key!='lm_head' else -1].append(dict(key=key,shape=[h,c],scales=[[int(s[j]),61]],calls=h*{1536:1,2048:3,5120:5}[c],exact_hash=dig.hexdigest()))
        return [sha(json.dumps(m,sort_keys=True).encode()).hex() for m in meta]
    def run(self,ids,mode,reset=True,emit=True):
        self.mode=mode
        if reset:self.kv=[[] for _ in range(28)]
        assert len(self.kv[0])+len(ids)<=32
        self.tape=[];self.gas=0;self.falls=0;self.eligible=0
        calls=self.d['calls']
        start=clock()
        x=torch.from_numpy(self.a.arr('model.embed_tokens')[ids]).view(torch.bfloat16).float()
        for i in range(28):x=self.layer(i,x)
        w=None
        if emit:
            v=self.normalize(56,x[-1:])
            w=self.argmax(self.project('lm_head',v)[0])
        sec=clock()-start
        begin=clock()
        dig=self.audit(len(ids))
        info=dict(mode=mode,ids=ids,emitted=w,seconds=sec,audit_seconds=clock()-begin,hashes=dig,feature_calls=self.d['calls']-calls,
            products=sum(h*c*len(s) for _,h,c,s,_ in self.tape))
        print(mode,ids,w,round(sec,4),dig[0][:10],flush=True)
        return info
