"""Compare split decoding with a single call, and replay a fixed suffix with and without reuse."""
from chat34 import *

def test():
    setup()
    ref=json.loads((prev.here/'results/accelerated.json').read_text())['runs'][1]
    ids=ref['ids']
    with server() as s:
        session=Session(s)
        cold=session.turn(ids,8,8,progress)
        last=cold['calls'][-1]
        assert all(last[k]==ref[k] for k in ('states','logits'))
        assert cold['token_digest']==sha(b''.join(t.to_bytes(32,'big') for t in ref['tokens'])).hex()
        session.clear()
        split=session.turn(ids,8,2,progress)
        assert split['token_digest']==cold['token_digest']
        end=split['calls'][-1]
        assert all(end[k]==last[k] for k in ('root','states','logits'))
        # Append two tokens, retaining all 13 computed positions.
        longer=ids+ref['tokens']+[13]
        warm=session.turn(longer,2,2,progress)
        assert warm['reused']==13
        session.clear()
        replay=session.turn(longer,2,2,progress)
        assert replay['reused']==0
        assert replay['token_digest']==warm['token_digest']
        assert all(replay['calls'][-1][k]==warm['calls'][-1][k] for k in ('root','logits'))
        # Changing the last branch must drop the divergent suffix.
        assert trim(13)==last['root']
        data=bytes.fromhex(encode(13,'01'*32,ZERO,ZERO,[12],1))
        status,gas,work,_=provider.invoke(130,data,CAP,True)
        assert status==1 and work==0 and trim(13)==last['root']
        try:trim(14)
        except ValueError:pass
        else:raise AssertionError('discarded suffix accessible')
        assert trim(0)==ZERO
        status2,_,work2,_=provider.invoke(130,bytes.fromhex(encode(13,last['root'],ZERO,ZERO,[12],1)),CAP,True)
        assert status2==1 and work2==0
        save('controls',dict(cold=cold,split=split,extra_ids=longer,warm=warm,replay=replay,
                             wrong_digest=status,wrong_digest_gas=gas,missing_prefix=status2))
        print('Repeated request',replay['seconds'],'with reuse',warm['seconds'])
        s.shutdown()
if __name__=='__main__':test()
