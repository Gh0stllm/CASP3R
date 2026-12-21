"""Only an ephemeral, read-only loopback test fixture. No general-purpose node API."""
from http.server import BaseHTTPRequestHandler,HTTPServer
from concurrent.futures import ThreadPoolExecutor
import http.client, threading, ctypes as c,json,os,sys,hashlib,struct,socket
from pathlib import Path
from binascii import hexlify,unhexlify
P=c.c_void_p
S=c.c_size_t
U=c.c_uint64
lib=c.CDLL(str(Path(os.environ.get('CARGO_TARGET_DIR','target')).absolute()/'release'/('libk2v16.'+('dylib' if sys.platform=='darwin' else 'so'))))
lib.init.argtypes=[P,S];lib.init.restype=c.c_bool
lib.run.argtypes=[U,P,S,U,c.c_bool,P,S,P];lib.run.restype=c.c_int64
class Entry(c.Structure):
    _fields_=[('address',U),('data',P),('length',S)]
def install(contracts,table,source,ix):
    entries=[]
    def add(a,ptr,n):
        for j in range(0,n,24575):
            entries.append(Entry(a+j//24575,ptr+j,min(24575,n-j)))
    for a,b in contracts.items():
        assert len(b)<=24576
        entries.append(Entry(a,c.cast(b,P).value,len(b)))
    add(0x2000000,c.cast(table,P).value,len(table))
    for i,(off,width,rows,digest) in enumerate(ix):
        add(0x1000000+i*16,source.ctypes.data+off-29320,width*rows*2)
    assert lib.init((Entry*len(entries))(*entries),len(entries))
    return len(entries)
store=threading.local()
def invoke(to,data,limit,fast):
    if not hasattr(store,'buf'):store.buf=c.create_string_buffer(4000000)
    b=store.buf;stats=(U*3)()
    n=lib.run(to,data,len(data),limit,fast,b,len(b),stats)
    assert n>=0,(n,to,len(data))
    return stats[2],stats[0],stats[1],b[:n]
class Handler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*args):pass
    def setup(self):
        self.request.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1)
        super().setup()
    def do_POST(self):
        try:
            size=int(self.headers['Content-Length'])
            assert self.path=='/' and 0<size<=24000000 and self.headers.get('X-Fixture')==self.server.cookie
            # Parse the canonical JSON-RPC wire format emitted by RPC.call.
            # Split the hex data before converting the small header to JSON.
            body=self.rfile.read(size)
            assert body.startswith(b'[{') and body.endswith(b'}]')
            many=True;items=[];calls=[]
            for k,part in enumerate(body[2:-2].split(b'},{')):
                left,rest=part.split(b',"data":"0x',1)
                payload,tail=rest.split(b'"',1)
                m=json.loads(b'{'+left+tail+b'}')
                tx,block=m['params']
                assert k<256 and m['jsonrpc']=='2.0' and m['method']=='eth_call' and block=='latest' and m['id']==k
                assert set(tx)=={'to','gas'}
                a=int(tx['to'],16);data=unhexlify(payload);gas=int(tx['gas'],16)
                assert 128<=a<=130 and 0<gas<=500000000 and len(data)<=2000000
                items.append(m);calls.append((a,data,gas))
            def handle(job):return invoke(*job,self.server.fast)
            rows=[]
            for m,answer in zip(items,self.server.pool.map(handle,calls)):
                status,gas,work,raw=answer
                self.server.gas+=gas;self.server.work+=work
                self.server.calls+=1;self.server.peak=max(self.server.peak,gas)
                if status:raise ValueError(('EVM failure',status,gas,raw[:90]))
                rows.append(b'{"jsonrpc":"2.0","id":%d,"result":"0x'%m['id']+hexlify(raw)+b'"}')
            body=b'['+b','.join(rows)+b']' if many else rows[0]
            self.server.batches+=1
            self.server.bytes_io+=size+len(body)
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body)))
            self.end_headers();self.wfile.write(body)
        except Exception as e:
            self.send_error(400,str(e)[:220])
class RPC:
    def __init__(self,fast=True):
        self.s=s=HTTPServer(('127.0.0.1',0),Handler)
        self.reset()
        s.fast=fast;s.cookie=os.urandom(24).hex()
        s.pool=ThreadPoolExecutor(max_workers=9)
        self.conn=http.client.HTTPConnection(*s.server_address,timeout=180)
        self.thread=threading.Thread(target=s.serve_forever,daemon=True)
        self.thread.start()
    def reset(self):
        self.s.gas=self.s.work=self.s.calls=self.s.peak=self.s.batches=self.s.bytes_io=0
    def call(self,to,msgs,gas=500000000):
        head=b'{"jsonrpc":"2.0","method":"eth_call","params":[{"to":"0x%040x","gas":"0x%x","data":"0x'%(to,gas)
        body=b'['+b','.join(head+hexlify(b)+b'"},"latest"],"id":%d}'%i for i,b in enumerate(msgs))+b']'
        self.conn.request('POST','/',body,{'Content-Type':'application/json','X-Fixture':self.s.cookie})
        reply=self.conn.getresponse();data=reply.read()
        assert reply.status==200,data[:550]
        assert data[:2]==b'[{' and data[-2:]==b'}]'
        parts=data[2:-2].split(b'},{')
        assert len(parts)==len(msgs)
        output=[]
        for i,p in enumerate(parts):
            prefix=b'"jsonrpc":"2.0","id":%d,"result":"0x'%i
            assert p.startswith(prefix) and p.endswith(b'"')
            output.append(unhexlify(p[len(prefix):-1]))
        return output
    def close(self):
        self.conn.close()
        self.s.shutdown();self.thread.join();self.s.server_close();self.s.pool.shutdown()
