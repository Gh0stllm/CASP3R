"""Ephemeral, local-only Anvil. All addresses contain test data."""
import json,socket,subprocess,time,urllib.request
from pathlib import Path
from contextlib import contextmanager
import numpy as np
with socket.socket() as s:
    s.bind(('127.0.0.1',0))
    port=s.getsockname()[1]
base='http://127.0.0.1:'+str(port)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def request(obj):
    req=urllib.request.Request(base,data=json.dumps(obj,separators=(',',':')).encode(),headers={'Content-Type':'application/json'})
    return json.load(opener.open(req,timeout=180))
def rpc(name,*args):
    r=request(dict(jsonrpc='2.0',id=1,method=name,params=args))
    if 'error' in r: raise RuntimeError(r['error'])
    return r['result']
def send(body):
    tx=rpc('eth_sendTransaction',dict(body,gas='0xfffff0',**{'from':acct}))
    for _ in range(1500):
        r=rpc('eth_getTransactionReceipt',tx)
        if r:
            if int(r['status'],16)!=1:raise ValueError('Failed tx, gas '+str(int(r['gasUsed'],16)))
            return r
        time.sleep(.002)
    raise TimeoutError
@contextmanager
def anvil():
    global acct
    proc=subprocess.Popen(['anvil','--host','127.0.0.1','--port',str(port),'--chain-id','31337','--gas-limit','1000000000','--hardfork','osaka','--silent','--prune-history'],stdout=subprocess.DEVNULL)
    try:
        for t in range(2000):
            if proc.poll()!=None:raise RuntimeError('Local Anvil startup failed')
            try:chain=rpc('eth_chainId');break
            except OSError:time.sleep(.002)
        assert int(chain,16)==31337
        acct=rpc('eth_accounts')[0]
        yield
    finally:
        proc.terminate();proc.wait(timeout=10)
