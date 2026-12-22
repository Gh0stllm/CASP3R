"""Fresh stock Anvil per step. Never sends a transaction."""
import socket,subprocess,time,http.client,json,contextlib
from fixture35 import base,preload,save,prev
from wire import invoke,ZERO,read,encode
CAP=900_000_000_000

class Loopback:
    def __init__(self,port,proc):
        self.proc=proc
        self.conn=http.client.HTTPConnection('127.0.0.1',port,timeout=180)
    def send(self,payload):
        assert self.proc.poll() is None
        data=json.dumps(payload,separators=(',',':')).encode()
        self.conn.request('POST','/',data,{'Content-Type':'application/json'})
        response=self.conn.getresponse()
        body=response.read()
        if response.status!=200:raise ValueError(response.status)
        return json.loads(body)
    def rpc(self,method,*params):
        return self.send(dict(jsonrpc='2.0',id=1,method=method,params=params))['result']

@contextlib.contextmanager
def chain():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    proc=subprocess.Popen(['anvil','--host','127.0.0.1','--port',str(port),'--chain-id','31337',
         '--hardfork','osaka','--gas-limit',str(CAP),'--silent','--prune-history'],stdout=subprocess.DEVNULL)
    try:
        for _ in range(500):
            rpc=Loopback(port,proc)
            try:
                assert int(rpc.rpc('eth_chainId'),16)==31337
                break
            except OSError:
                rpc.conn.close()
                time.sleep(.01)
        else:raise TimeoutError('Local Anvil did not start')
        yield rpc,port
    finally:
        rpc.conn.close()
        proc.terminate()
        proc.wait(timeout=15)

def install(rpc):
    jobs=[]
    size=pages=0
    def flush():
        if jobs:
            answers=rpc.send(jobs)
            assert sorted(j['id'] for j in jobs)==sorted(a['id'] for a in answers if 'result' in a)
            jobs.clear()
    def put(a,b):
        nonlocal size,pages
        assert 0<len(b)<=24576
        if a>=0x1000000:
            size+=len(b);pages+=1
        jobs.append(dict(id=a,jsonrpc='2.0',method='anvil_setCode',params=[prev.slot(a),'0x'+b.hex()]))
        if len(jobs)==32:flush()
    info=preload(put)
    flush()
    assert pages==62129 and size==1519339911
    return dict(info,pages=pages,page_bytes=size)

def run():
    ref=json.loads((base.parent/'v30/results/span.json').read_text())['continued'][0]
    cache=b'';root=state=logits=ZERO
    tokens=[];calls=[]
    for step in range(2):
        with chain() as (rpc,port):
            print('Fresh Anvil',step+1,flush=True)
            start=time.perf_counter()
            info=install(rpc)
            info.update(node=rpc.rpc('web3_clientVersion'),chain=31337,cap=CAP)
            if step==0:meta=info
            else:assert meta==info
            setup=time.perf_counter()-start
            print('Setup seconds',setup,flush=True)
            head=rpc.rpc('eth_getBlockByNumber','latest',False)
            assert int(head['number'],16)==0
            ids=ref['ids'] if not step else [tokens[-1]]
            if step:
                assert rpc.rpc('eth_getCode',prev.slot(0x7000000),'latest')=='0x'
                damaged=bytearray(cache);damaged[-1]^=1
                try:read(port,encode(damaged,root,state,logits,ids,1),CAP)
                except ValueError as e:assert 'prefix' in str(e),str(e)
                else:raise AssertionError('Altered prefix accepted')
            row,out,delta=invoke(port,CAP,cache,root,state,logits,ids,1)
            assert out==[ref['tokens'][step]],out
            assert head==rpc.rpc('eth_getBlockByNumber','latest',False)
            row.update(setup_seconds=setup,block_number=0,head_unchanged=True)
            root,state,logits=[bytes.fromhex(row[k]) for k in ('digest','states','logits')]
            cache+=delta
            print('Prediction',out,'in',row['seconds'],'s, gas',row['inner_gas'],flush=True)
            calls.append(row);tokens+=out
    assert all(calls[-1][k]==ref[k] for k in ('states','logits'))
    save('stock',dict(meta,ids=ref['ids'],tokens=tokens,calls=calls,corruption_rejected=True))
if __name__=='__main__':run()
