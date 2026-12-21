"""Standalone inference client. Standard library only. No model files."""
import http.client, json, sys, time

def encode(selector, ids, count):
    return selector+''.join(format(n,'064x') for n in [64,count,len(ids),*ids])

def read(port, address, data, cap):
    conn=http.client.HTTPConnection('127.0.0.1',int(port),timeout=1800)
    payload=dict(jsonrpc='2.0',id=1,method='eth_call',
                 params=[dict(to=address,data='0x'+data,gas=hex(cap)),'latest'])
    start=time.perf_counter()
    try:
        conn.request('POST','/',json.dumps(payload),{'Content-Type':'application/json'})
        res=conn.getresponse()
        answer=json.loads(res.read())
        elapsed=time.perf_counter()-start
        if res.status!=200 or 'result' not in answer:
            raise ValueError(str(answer.get('error',res.status))[:300])
        return bytes.fromhex(answer['result'][2:]),elapsed
    finally:
        conn.close()

if __name__=='__main__':
    port,addr,selector,cap,count,*ids=sys.argv[1:]
    data=encode(selector,list(map(int,ids)),int(count))
    raw,seconds=read(port,addr,data,int(cap))
    words=[int.from_bytes(raw[i:i+32],'big') for i in range(0,len(raw),32)]
    if words[0]!=160 or words[5]!=int(count) or len(raw)!=32*(6+int(count)):
        raise ValueError('Malformed result')
    print(json.dumps(dict(tokens=words[6:],states=raw[32:64].hex(),logits=raw[64:96].hex(),
                          inner_gas=words[3],last_position_gas=words[4],seconds=seconds,
                          calldata_bytes=len(data)//2,result_bytes=len(raw),eth_calls=1)))
