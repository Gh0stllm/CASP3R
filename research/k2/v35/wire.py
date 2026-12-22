"""Portable v35 client. Standard library only. Read-only loopback requests."""
import hashlib,http.client,json,time
SELECTOR=bytes.fromhex('f2a70786')
ADDR='0x'+format(130,'040x')
ZERO=bytes(32)
STRIDE=114688
END=(1,64019)
def sha(b):return hashlib.sha256(b).digest()
def word(x):return x.to_bytes(32,'big')
def extend(root,blob):
    if len(root)!=32 or len(blob)%STRIDE:raise ValueError('Bad continuation')
    for i in range(0,len(blob),STRIDE):
        root=sha(root+sha(blob[i:i+STRIDE]))
    return root

def encode(cache,root,states,logits,ids,count):
    n,r=len(ids),len(cache)
    if not 1<=n<=32 or not 0<=count<=32 or n+max(0,count-1)>32:raise ValueError('Bad chunk')
    if any(i<0 or i>=64256 for i in ids):raise ValueError('Invalid token')
    if any(len(h)!=32 for h in [root,states,logits]):raise ValueError('Bad digest')
    if r%STRIDE or r//STRIDE+n+max(0,count-1)>8192:raise ValueError('Bad history')
    return (SELECTOR+word(192)+root+states+logits+word(224+r)+word(count)+
            word(r)+cache+word(n)+b''.join(map(word,ids)))

def read(port,data,cap):
    msg={'jsonrpc':'2.0','id':1,'method':'eth_call','params':[{'to':ADDR,'data':'0x'+data.hex(),'gas':hex(cap)},'latest']}
    body=json.dumps(msg,separators=(',',':')).encode()
    conn=http.client.HTTPConnection('127.0.0.1',int(port),timeout=1800)
    start=time.perf_counter()
    try:
        conn.request('POST','/',body,{'Content-Type':'application/json'})
        response=conn.getresponse()
        raw=response.read()
        if response.status!=200:raise RuntimeError('RPC HTTP status %d'%response.status)
        ans=json.loads(raw)
        if 'result' not in ans:raise ValueError(str(ans.get('error','Bad RPC reply'))[:300])
        result=bytes.fromhex(ans['result'][2:])
        return result,dict(seconds=time.perf_counter()-start,http_request_body=len(body),http_response_body=len(raw))
    finally:conn.close()

def invoke(port,cap,cache,root,states,logits,ids,count):
    data=encode(cache,root,states,logits,ids,count)
    b,row=read(port,data,cap)
    w=lambda j:int.from_bytes(b[32*j:32*(j+1)],'big')
    n=w(7)
    if not (w(0)==224 and int(count>0)<=n<=count and w(6)==(8+n)*32):
        raise ValueError('Bad token array')
    tokens=[w(8+j) for j in range(n)]
    if any(t>=64256 for t in tokens) or (n<count and tokens[-1] not in END) or set(tokens[:-1]).intersection(END):
        raise ValueError('Invalid decoding')
    processed=len(ids)+max(0,n-1)
    delta=b[(n+9)*32:]
    updated=b[160:192]
    if len(delta)!=processed*STRIDE or w(n+8)!=len(delta) or extend(root,delta)!=updated:
        raise ValueError('Bad returned continuation')
    if not 0<w(4)<w(3)<cap:raise ValueError('Bad gas accounting')
    row.update(prior=len(cache)//STRIDE,input_tokens=len(ids),processed=processed,output_tokens=n,
               count=count,calldata_bytes=len(data),result_bytes=len(b),delta_bytes=len(delta),
               digest=updated.hex(),states=b[32:64].hex(),logits=b[64:96].hex(),
               inner_gas=w(3),last_position_gas=w(4))
    return row,tokens,delta

class Session:
    """One client owns its prefix. Change port between requests to switch nodes."""
    def __init__(self,port,cap,reader=invoke):
        self.port=port
        self.cap=cap
        self.reader=reader
        self.clear()

    def clear(self):
        self.cache=b''
        self.tokens=[]
        self.root=ZERO

    def turn(self,ids,limit=70,chunk=8,progress=None):
        if not ids or not 1<=limit<=8192 or len(ids)+limit-1>8192 or not 1<=chunk<=32:
            raise ValueError('Invalid request length')
        prefix=0
        for a,b in zip(self.tokens,ids[:-1]):
            if a!=b:break
            prefix+=1
        if len(self.cache)!=len(self.tokens)*STRIDE or extend(ZERO,self.cache)!=self.root:
            raise ValueError('Damaged local cache')
        cache=self.cache[:prefix*STRIDE]
        root=self.root if prefix==len(self.tokens) else extend(ZERO,cache)
        pending=ids[prefix:]
        out=[];calls=[]
        states=logits=ZERO
        while True:
            part=pending[:32]
            count=0 if len(pending)>32 else min(chunk,limit-len(out),33-len(part))
            row,new,delta=self.reader(self.port,self.cap,cache,root,states,logits,part,count)
            root,states,logits=[bytes.fromhex(row[k]) for k in ('digest','states','logits')]
            cache+=delta;out.extend(new);calls.append(row)
            if progress:progress(row,new)
            if out and (out[-1] in END or len(out)==limit):break
            pending=pending[len(part):] if not count else [out[-1]]
        if len(cache)!=STRIDE*(len(ids)+len(out)-1):raise ValueError('Bad final length')
        self.tokens=ids+out[:-1];self.cache=cache;self.root=root
        return dict(input_tokens=len(ids),output_tokens=len(out),reused=prefix,
            completed=out[-1] in END,token_digest=sha(b''.join(map(word,out))).hex(),
            seconds=sum(c['seconds'] for c in calls),calls=calls),out
