"""Rehearsal on a fresh local Anvil only. Never accepts remote URLs or signer secrets."""
from inputs import *
import contextlib,http.client,subprocess,socket,time,statistics
GAS=16777216
PRICE=50_000_000
READ_CAP=900_000_000_000
assert __debug__
def art(name,version=32):
    return json.loads((root.parent/f'v{version}/out/{name}.sol/{name}.json').read_text())
class Local:
    def __init__(self,port,process):
        self.port=port
        self.proc=process
        self.http=http.client.HTTPConnection('127.0.0.1',port,timeout=1800)
    def rpc(self,name,*args):
        assert self.proc.poll() is None
        self.http.request('POST','/',json.dumps(dict(jsonrpc='2.0',id=1,method=name,params=args),separators=(',',':')),{'Content-Type':'application/json'})
        r=self.http.getresponse()
        ans=json.loads(r.read())
        if 'error' in ans:raise RuntimeError(name,str(ans['error'])[:320])
        return ans['result']
    def send(self,**kwargs):
        assert self.started
        tx=self.rpc('eth_sendTransaction',{'from':self.owner,'gasPrice':hex(PRICE),'gas':hex(GAS),**kwargs})
        while True:
            receipt=self.rpc('eth_getTransactionReceipt',tx)
            if receipt:break
            time.sleep(.003)
        gas=int(receipt['gasUsed'],16)
        assert receipt['status']=='0x1' and gas<=GAS and int(receipt['effectiveGasPrice'],16)==PRICE,(tx,gas)
        return receipt['contractAddress'],gas
    def deploy(self,name,args='',version=32):
        address,cost=self.send(data=art(name,version)['bytecode']['object']+args)
        runtime=bytes.fromhex(self.rpc('eth_getCode',address,'latest')[2:])
        assert 0<len(runtime)<=24576
        return dict(address=address,gas=cost,bytes=len(runtime),sha256=hashlib.sha256(runtime).hexdigest())
@contextlib.contextmanager
def chain():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    cmd=['anvil','--host','127.0.0.1','--port',str(port),'--chain-id','31337','--silent',
        '--gas-limit',str(READ_CAP),'--hardfork','osaka','--prune-history','1',
        '--transaction-block-keeper','8','--block-base-fee-per-gas','0','--gas-price','0']
    proc=subprocess.Popen(cmd,stdout=subprocess.DEVNULL)
    rpc=Local(port,proc)
    try:
        for _ in range(300):
            try: cid=rpc.rpc('eth_chainId');break
            except OSError:rpc.http.close();time.sleep(.01)
        else:raise TimeoutError()
        assert cid=='0x7a69' and rpc.rpc('eth_blockNumber')=='0x0'
        assert rpc.rpc('web3_clientVersion').startswith('anvil/')
        rpc.owner=rpc.rpc('eth_accounts')[0]
        rpc.started=True
        yield rpc
    finally:
        rpc.http.close()
        if proc.poll() is None:proc.terminate()
        proc.wait(timeout=15)
def upload(node):
    layout=record(32,'layout')
    t=time.perf_counter()
    factory=node.deploy('Factory')
    addr=factory['address']
    digest=hashlib.sha256()
    costs=[]
    sample={}
    for j,b in enumerate(batches()):
        assert int.from_bytes(b[:2],'big')==1+j*3
        digest.update(b)
        _,g=node.send(to=addr,data='0x'+b.hex())
        costs.append(g)
        if j in [0,1,41,42,84,85,86,2047,16383,20537]:sample[str(j)]=g
        if j in [0,100,500] or j%2000==1999:
            print('batches',j+1,'seconds',round(time.perf_counter()-t,3),'last gas',g,flush=True)
    assert len(costs)==layout['transactions'] and digest.hexdigest()==layout['sha256']
    assert int(node.rpc('eth_getTransactionCount',addr,'latest'),16)==61615
    with (cache/'gas.csv').open('w') as f:
        for j,g in enumerate(costs):f.write(f'{j},{g}\n')
    d=dict(version=node.rpc('web3_clientVersion'),chain_id=31337,hardfork='osaka',factory=factory,
           gas_limit_per_tx=GAS,local_price_wei=PRICE,block_gas_limit=READ_CAP,
           transactions=len(costs),pages=len(costs)*3,gas=sum(costs),peak=max(costs),low=min(costs),
           median=statistics.median(costs),samples=sample,seconds=time.perf_counter()-t,
           gas_csv_sha256=hashlib.sha256((cache/'gas.csv').read_bytes()).hexdigest(),batch_sha256=digest.hexdigest())
    save('deployment',d)
    print('deployed',d,flush=True)
    return d
def main():
    from run import replay
    from upgrade import upgrade
    from continuation import check
    from receipts import main as bundle_receipts
    with chain() as node:
        report=upload(node)
        bundle_receipts()
        replay(node,report)
        upgrade(node)
        check(node)
if __name__=='__main__':main()
