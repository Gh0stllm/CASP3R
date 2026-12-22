"""Chunked private eth_call with one ephemeral KV session. Prompt construction and rendering are local."""
from fixture34 import *
from http.server import BaseHTTPRequestHandler, HTTPServer
from client import read
import threading,time
selector=artifact(base,'Hybrid')['methodIdentifiers']['generate(uint256,bytes32,bytes32,bytes32,uint256[],uint256)']
to=prev.slot(130)
tok=Tokenizer.from_file(str(prev.cache/'tokenizer.json'))
def prompt(history):
    # Low effort K2 chat format, with previous visible replies and empty thought fields.
    s='<|begin_of_text|>'
    for i,m in enumerate(history):
        assert '<|' not in m and '<ifm|' not in m
        s+='<|ifm|im_start|>'+('user\n' if i%2==0 else 'assistant<ifm|think_faster>\n</ifm|think_faster>\n')+m+'<|ifm|im_end|>'
    s+='<|ifm|im_start|>assistant\n<ifm|think_faster>\n'
    return tok.encode(s,add_special_tokens=False).ids
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not (1<=n<=12000 and self.path=='/'):raise ValueError()
            obj=json.loads(self.rfile.read(n))
            tx,tag=obj['params']
            if obj['method']!='eth_call' or tag!='latest' or tx['to']!=to or int(tx['gas'],16)!=CAP or not tx['data'].startswith('0x'+selector):raise ValueError()
            data=bytes.fromhex(tx['data'][2:])
            if sha(data)!=self.server.allowed:raise ValueError()
            self.server.allowed=None
            status,gas,work,b=provider.invoke(130,data,CAP,True)
            self.server.metrics=dict(gas=gas,accelerated=work)
            if status:raise ValueError((status,gas,b[:120].hex()))
            result={'result':'0x'+b.hex()}
        except Exception as e:result={'error':str(e)}
        body=json.dumps(dict(jsonrpc='2.0',id=1,**result)).encode()
        self.send_response(200);self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)

WINDOW=8192
CHUNK=32
END=(64019,1)
ZERO='00'*32
provider.lib.kv_trim.argtypes=[ct.c_size_t,ct.c_void_p]
provider.lib.kv_trim.restype=ct.c_bool

def trim(n):
    buf=ct.create_string_buffer(32)
    if not provider.lib.kv_trim(n,buf):raise ValueError('prefix unavailable')
    return buf.raw.hex()

def encode(n,root,states,logits,ids,count):
    words=[n,int(root,16),int(states,16),int(logits,16),192,count,len(ids),*ids]
    return selector+''.join(format(x,'064x') for x in words)

def request(s,n,root,states,logits,ids,count):
    data=encode(n,root,states,logits,ids,count)
    s.allowed=sha(bytes.fromhex(data))
    b,t=read(s.server_port,to,data,CAP)
    w=[int.from_bytes(b[i:i+32],'big') for i in range(0,len(b),32)]
    assert w[0]==192 and int(count>0)<=w[6]<=count and len(b)==32*(7+w[6])
    out=w[7:]
    assert all(i<64256 for i in out)
    assert len(out)==count or out[-1] in END
    processed=len(ids)+max(len(out)-1,0)
    digest=b[160:192].hex()
    assert trim(n+processed)==digest
    passes=(len(ids)+1)//2+max(len(out)-1,0)
    # Span falls back to normal opcodes on inputs outside the fast path's range.
    # Count loaded projection coefficients, including both paths. A paired pass
    # loads each coefficient once for two independent accumulations.
    expected=passes*(979501056-64256*1536)+len(out)*64256*1536
    fallback=expected-s.metrics['accelerated']
    if fallback:print('Projection work outside accelerator',fallback,'of',expected,flush=True)
    assert 0<=fallback<=expected and fallback%8192==0,(s.metrics,expected)
    row=dict(s.metrics,projection_loads=expected,unaccelerated=fallback,seconds=t,inner_gas=w[3],last_position_gas=w[4],prior=n,processed=processed,
        input_tokens=len(ids),output_tokens=len(out),count=count,calldata_bytes=len(data)//2,
        response_bytes=len(b),states=b[32:64].hex(),logits=b[64:96].hex(),root=digest)
    return row,out

class Session:
    def __init__(self,server):
        self.s=server
        self.clear()
    def clear(self):
        self.tokens=[]
        self.roots={0:trim(0)}
    def turn(self,ids,limit=70,block=16,report=None):
        if not ids or not 1<=limit<=WINDOW or len(ids)+limit-1>WINDOW:
            raise ValueError('Input and requested generation exceed the context window')
        if not 1<=block<=CHUNK:raise ValueError('Bad generation chunk size')
        prefix=0
        for a,b in zip(self.tokens,ids[:-1]):
            if a!=b:break
            prefix+=1
        root=trim(prefix)
        if prefix in self.roots:assert root==self.roots[prefix]
        self.tokens=self.tokens[:prefix]
        self.roots={k:v for k,v in self.roots.items() if k<=prefix}
        pending=ids[prefix:]
        out=[]; calls=[]; states=logits=ZERO
        while True:
            part=pending[:CHUNK]
            count=0 if len(pending)>CHUNK else min(block,limit-len(out),CHUNK+1-len(part))
            try:
                row,new=request(self.s,len(self.tokens),root,states,logits,part,count)
            except Exception:
                self.clear()
                raise
            self.tokens.extend(part+new[:-1])
            out.extend(new)
            calls.append(row)
            root=row['root']; states=row['states']; logits=row['logits']
            self.roots[len(self.tokens)]=root
            if report:report(row,new)
            if out and (out[-1] in END or len(out)>=limit):break
            pending=pending[len(part):] if not count else [out[-1]]
        msg=tok.decode(out[out.index(64053)+1:]).strip() if 64053 in out else ''
        return dict(answer=msg,completed=out[-1] in END,input_tokens=len(ids),output_tokens=len(out),
            reused=prefix,positions=len(self.tokens),eth_calls=len(calls),
            seconds=sum(a['seconds'] for a in calls),gas=sum(a['gas'] for a in calls),
            token_digest=sha(b''.join(i.to_bytes(32,'big') for i in out)).hex(),calls=calls)
def server():
    s=HTTPServer(('127.0.0.1',0),Handler)
    s.allowed=None
    threading.Thread(target=s.serve_forever,daemon=True).start()
    return s

def progress(row,new):
    print(row['prior'], '+',row['processed'], 'positions in',round(row['seconds'],2),'s',flush=True)

if __name__=='__main__':
    from example import story,questions,frame
    start=time.perf_counter()
    info=setup()
    info.update(setup_seconds=time.perf_counter()-start,backend='private accelerated revm over loopback HTTP',cap=CAP,turns=[])
    history=story.copy()
    with server() as s:
        session=Session(s)
        for q in questions:
            ids=prompt(frame(history,q))
            print('Starting',q,len(ids),flush=True)
            row=session.turn(ids,limit=32,report=progress)
            print('Answer',row['answer'],row['seconds'],flush=True)
            row['question']=q
            info['turns'].append(row)
            save('chat',info)
            if not row['completed'] or not row['answer']:break
            history.extend([q,row['answer']])
        s.shutdown()
