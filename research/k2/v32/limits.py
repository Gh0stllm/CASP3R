"""Negative and boundary controls on a separate, short-lived local node."""
from deploy import *
def main():
    with chain() as node:
        addr=node.deploy('Factory')['address']
        bad=[]
        def deny(key,data,sender=None):
            try:node.rpc('eth_call',{'from':sender or node.owner,'to':addr,'gas':hex(GAS),'data':'0x'+data.hex()},'latest')
            except RuntimeError as e:
                assert 'revert' in str(e)
                bad.append(key)
            else:raise AssertionError(key)
        page=b'\x00\x04\x00abc'
        valid=b'\x00\x01'+page
        deny('wrong owner',valid,node.rpc('eth_accounts')[1])
        deny('executable payload',b'\x00\x01\x00\x02\x01\x01')
        deny('bad nonce',b'\x00\x02'+page)
        deny('truncation',valid[:-1])
        deny('four children',b'\x00\x01'+page*4)
        deny('too large',b'\x00\x01\x60\x01'+bytes(24577))
        assert int(node.rpc('eth_getTransactionCount',addr,'latest'),16)==1
        _,gas=node.send(to=addr,data='0x'+valid.hex())
        deny('replay',valid)
        assert int(node.rpc('eth_getTransactionCount',addr,'latest'),16)==2
        result=dict(denied=bad,success_gas=gas)
        print(result)
        save('negative',result)
if __name__=='__main__':main()
