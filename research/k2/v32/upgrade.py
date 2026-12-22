"""Test a replacement projection kernel without uploading any weights again."""
from run import *
def build():
    src=(root/'src/Span.sol').read_text()
    src=src.replace('contract Span {','contract Lean {')
    # Compute the identical ordered SHA-256 chain in a fixed scratch area.
    src=src.replace('            acc=sha256(abi.encode(acc,sha256(group)));','''            // Only the two digests occupy scratch space, regardless of matrix height.
            assembly ("memory-safe") {
                mstore(0,acc)
                if iszero(staticcall(gas(),2,dst,mload(group),32,32)) {revert(0,0)}
                if iszero(staticcall(gas(),2,0,64,0,32)) {revert(0,0)}
                acc:=mload(0)
            }''')
    assert 'staticcall(gas(),2,dst' in src
    (root/'src/Lean.sol').write_text(src)
def upgrade(node):
    orig=record(32,'model')
    creator=orig['factory']
    before=int(node.rpc('eth_blockNumber'),16)
    assert int(node.rpc('eth_getTransactionCount',creator,'latest'),16)==61615
    new=orig['contracts'].copy()
    new['kernel']=node.deploy('Lean',word(creator))
    costs=new['kernel']['gas']
    args=word(new['vector']['address'])+ref['catalog']
    for key in ['kernel','reader']:args+=word(new[key]['address'])+new[key]['sha256']
    new['model']=node.deploy('Hybrid',args+word(creator))
    costs+=new['model']['gas']
    assert int(node.rpc('eth_getTransactionCount',creator,'latest'),16)==61615
    assert int(node.rpc('eth_blockNumber'),16)==before+2
    for key,old in orig['contracts'].items():
        raw=bytes.fromhex(node.rpc('eth_getCode',old['address'],'latest')[2:])
        assert hashlib.sha256(raw).hexdigest()==old['sha256']
    result=dict(factory=creator,contracts=new,additional_pages=0,transactions=2,gas=costs,
                eth_at_005=costs*PRICE/1e18,probes=probes(node,new['kernel']['address']))
    result['prediction']=predict(node,new['model']['address'],ref['prediction'])
    save('upgrade',result)
if __name__=='__main__':build()
