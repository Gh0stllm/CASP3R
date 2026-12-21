"""All transactions use a temporary Anvil account on loopback, chain 31337."""
import hashlib, json, os, tempfile, time
from pathlib import Path
import local as evm
from checkpoint import cache, packed, digest, sha, hashfile, blocks

size = 120000
spec = json.loads(Path('results/archive.json').read_text())
assert __debug__ and cache.is_absolute()
def word(n):
    return n.to_bytes(32,'big')

def directory():
    assert hashfile(packed)==spec['archive_sha256']
    with packed.open('rb') as f:
        leaves=[sha(word(i)+sha(b)) for i,b in enumerate(iter(lambda:f.read(size),b''))]
    assert len(leaves)==11825
    levels=[leaves+[bytes(32)]*(16384-len(leaves))]
    while len(levels[-1])>1:
        a=levels[-1]
        levels.append([sha(x+y) for x,y in zip(a[::2],a[1::2])])
    return levels

def message(sel,levels,i,raw):
    path=b''.join(levels[k][(i>>k)^1] for k in range(14))
    return sel+word(i)+path+word(512)+word(len(raw))+raw+bytes(-len(raw)%32)

def reject(to,data):
    try:
        evm.rpc('eth_call',dict(to=to,data='0x'+data.hex(),gas=hex(8_000_000)),'latest')
    except RuntimeError as e:
        assert 'revert' in str(e).lower()
        return
    raise AssertionError('accepted invalid input')

def main():
    levels=directory()
    root=levels[-1][0]
    a=json.load(open('out/Inscription.sol/Inscription.json'))
    sel=bytes.fromhex(next(v for k,v in a['methodIdentifiers'].items() if k.startswith('publish(')))
    result=Path('results/publication.json')
    if result.exists():
        raise FileExistsError('Use a fresh working copy for publication measurements')
    records=[]
    with evm.anvil(), packed.open('rb') as f, tempfile.TemporaryFile(dir=cache) as recovered:
        assert int(evm.rpc('eth_chainId'),16)==31337
        receipt=evm.send(dict(data=a['bytecode']['object']+root.hex()))
        target=receipt['contractAddress']
        deploy=int(receipt['gasUsed'],16)
        start=time.monotonic()
        for i,raw in enumerate(iter(lambda:f.read(size),b'')):
            data=message(sel,levels,i,raw)
            if i==0:
                reject(target,data[:-1]+bytes([data[-1]^1]))
                reject(target,data[:36]+bytes([data[36]^1])+data[37:])
            rec=evm.send(dict(to=target,data='0x'+data.hex()))
            if i==0:
                reject(target,data)
            log,=rec['logs']
            assert log['address'].lower()==target.lower()
            assert int(log['topics'][1],16)==i and log['topics'][2]=='0x'+sha(raw).hex()
            gas=int(rec['gasUsed'],16)
            floor=21000+40*len(data)-30*data.count(0)
            assert floor<=gas<=16_777_216
            records.append((rec['transactionHash'],gas,floor,len(data)))
            if i%1000==0:
                print('published',i+1,gas,round(time.monotonic()-start,2),flush=True)
        assert len(records)==11825
        assert int(evm.rpc('eth_call',dict(to=target,data='0x'+a['methodIdentifiers']['published()']),'latest'),16)==len(records)
        # Read the mined transaction inputs from the node, never the outgoing buffers.
        for i,(tx,_,_,_) in enumerate(records):
            row=evm.rpc('eth_getTransactionByHash',tx)
            assert row['to'].lower()==target.lower() and row['blockNumber']
            data=bytes.fromhex(row['input'][2:])
            n=int.from_bytes(data[516:548],'big')
            raw=data[548:548+n]
            assert data==message(sel,levels,i,raw) and sha(word(i)+sha(raw))==levels[0][i]
            recovered.write(raw)
            if i%2000==0:
                print('recovered',i+1,round(time.monotonic()-start,2),flush=True)
        recovered.seek(0)
        archive_hash=hashlib.sha256()
        for buf in iter(lambda:recovered.read(1<<22),b''):
            archive_hash.update(buf)
        assert archive_hash.hexdigest()==spec['archive_sha256']
        recovered.seek(0)
        dst=cache/'replay21'
        dst.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dst) as scratch:
            for buf in blocks(recovered):
                scratch.write(buf)
            scratch.flush()
            assert hashfile(scratch.name)==digest
            out=dst/'restored.safetensors'
            if not out.exists():
                os.link(scratch.name,out)
            assert hashfile(out)==digest
        gas=sum(x[1] for x in records)
        body=dict(client=evm.rpc('web3_clientVersion'),chain=31337,root=root.hex(),
                  archive=archive_hash.hexdigest(),checkpoint=digest,archive_bytes=spec['archive_bytes'],
                  payload_per_tx=size,transactions=len(records),receipt_gas=gas,contract_gas=deploy,
                  total_gas=gas+deploy,largest_gas=max(x[1] for x in records),
                  floor=sum(x[2] for x in records),input_bytes=sum(x[3] for x in records),
                  recovered_transactions=len(records),rejected=['payload','proof','duplicate'],
                  seconds=time.monotonic()-start)
        print(body)
        assert not result.exists()
        result.write_text(json.dumps(body,indent=2)+'\n')

if __name__=='__main__':
    main()
