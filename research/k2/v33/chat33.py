"""One private eth_call per conversation turn. Prompt construction and rendering are local."""
from fixture33 import *
from http.server import BaseHTTPRequestHandler, HTTPServer
from client import encode,read
import threading,time
selector=artifact(base,'Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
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
def request(s,ids,count):
    data=encode(selector,ids,count)
    s.allowed=sha(bytes.fromhex(data))
    b,t=read(s.server_port,to,data,CAP)
    w=[int.from_bytes(b[i:i+32],'big') for i in range(0,len(b),32)]
    assert w[0]==160 and 1<=w[5]<=count and len(b)==32*(6+w[5])
    out=w[6:]
    assert all(i<64256 for i in out)
    return dict(s.metrics,seconds=t,inner_gas=w[3],last_position_gas=w[4],input_tokens=len(ids),output_tokens=len(out),count=count,eth_calls=1,states=b[32:64].hex(),logits=b[64:96].hex(),token_digest=sha(b[192:]).hex()),out
def run():
    start=time.perf_counter()
    info=setup()
    print('loaded',info)
    info.update(setup_seconds=time.perf_counter()-start,backend='private accelerated revm over loopback HTTP',cap=CAP,turns=[])
    with HTTPServer(('127.0.0.1',0),Handler) as s:
        threading.Thread(target=s.serve_forever,daemon=True).start()
        ref=json.loads((prev.here/'results/span.json').read_text())['prediction']
        row,o=request(s,ref['ids'],1)
        assert o==ref['tokens'] and all(row[k]==ref[k] for k in ('states','logits'))
        info['control']=row
        print('control passed',row['seconds'])
        for question,follow in [('my dog is named Pixel. say hi to him','What was my dog called?'),('hey cas, how are you?',None),('had a rough day. just listen, no advice please',None)]:
            history=[]
            for q in (question,follow):
                if not q:break
                history.append(q)
                ids=prompt(history)
                count=min(70,129-len(ids))
                print('starting',q,len(ids),count,flush=True)
                row,o=request(s,ids,count)
                finished=o[-1] in (1,64019)
                msg=tok.decode(o[o.index(64053)+1:]).strip() if 64053 in o else ''
                row.update(prompt=q,completed=finished,answer=msg,follow_up=len(history)>1)
                info['turns'].append(row)
                save('chat',info)
                print(row,flush=True)
                if not finished or not msg:break
                history.append(msg)
        s.shutdown()
if __name__=='__main__':run()
