"""Optional single-host accelerated test. All conversation state travels in RPC bytes."""
from fixture38 import *
from wire import Session,invoke,encode,ADDR
import threading
from http.server import BaseHTTPRequestHandler,HTTPServer
from fast import provider
provider.lib.init.argtypes=[ct.c_void_p,ct.c_void_p,ct.c_size_t]
tok=Tokenizer.from_file(str(prev.cache/'tokenizer.json'))
def setup():
    entries=[];keep=[]
    def put(a,b):
        if a>=0x1000000:
            assert b[0]==0
            b=b[1:]
        keep.append(b)
        entries.append(provider.Entry(a,ct.cast(b,ct.c_void_p).value,len(b)))
    info=preload(put)
    addr=b''.join(i.to_bytes(20,'big') for i in (128,129,130))
    assert provider.lib.init(addr,(provider.Entry*len(entries))(*entries),len(entries))
    return info

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<64_002_000 or self.path!='/':raise ValueError()
            obj=json.loads(self.rfile.read(n))
            tx,tag=obj['params']
            if obj['method']!='eth_call' or tag!='latest' or tx['to']!=ADDR or int(tx['gas'],16)!=CAP:raise ValueError()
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

def local_reader(s):
    def run(port,cap,*args):
        data=encode(*args)
        if len(data)>32_000_000:raise ValueError('Local transport limit reached')
        s.allowed=sha(data)
        row,out,delta=invoke(port,cap,*args)
        row.update(s.metrics)
        print('Prior',row['prior'],'processed',row['processed'],'elapsed',round(row['seconds'],2),flush=True)
        return row,out,delta
    return run
def prompt(history):
    # Low effort K2 chat format, with previous visible replies and empty thought fields.
    s='<|begin_of_text|>'
    for i,m in enumerate(history):
        assert '<|' not in m and '<ifm|' not in m
        s+='<|ifm|im_start|>'+('user\n' if i%2==0 else 'assistant<ifm|think_faster>\n</ifm|think_faster>\n')+m+'<|ifm|im_end|>'
    s+='<|ifm|im_start|>assistant\n<ifm|think_faster>\n'
    return tok.encode(s,add_special_tokens=False).ids

def main():
    ref=json.loads((base.parent/'v37/results/dialogue.json').read_text())
    info=dict(setup(),backend='optional accelerated revm loopback',turns=[])
    history=[]
    with HTTPServer(('127.0.0.1',0),Handler) as s:
        s.allowed=None
        threading.Thread(target=s.serve_forever,daemon=True).start()
        from wire import ZERO
        reader=local_reader(s)
        ids=json.loads((base.parent/'v37/results/stock.json').read_text())['ids']
        cache=b''
        root=state=logits=ZERO
        rows=[]
        for _ in range(2):
            row,ids,delta=reader(s.server_port,CAP,cache,root,state,logits,ids,1)
            root,state,logits=[bytes.fromhex(row[k]) for k in ('digest','states','logits')]
            cache+=delta
            rows.append(row)
        save('fast',dict(info,calls=rows))
        session=Session(s.server_port,CAP,local_reader(s))
        for old in ref['turns']:
            history.append(old['question'])
            row,out=session.turn(prompt(history))
            row['question']=old['question']
            row['answer']=tok.decode(out[out.index(64053)+1:]).strip() if 64053 in out else ''
            assert row['completed'] and all(row[k]==old[k] for k in ('answer','token_digest','reused'))
            assert len(row['calls'])==len(old['calls'])
            for a,b in zip(row['calls'],old['calls']):
                assert all(a[k]==b[k] for k in ('states','logits','prior','processed'))
            history.append(row['answer'])
            info['turns'].append(row)
            save('dialogue',info)
            print('Reply',row['answer'],flush=True)
        s.shutdown()
if __name__=='__main__':main()
