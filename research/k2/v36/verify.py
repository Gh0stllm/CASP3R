"""Validate saved control results without weights, a node or a wallet."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent
def record(version,name):
    return json.loads((here.parent/f'v{version}/results/{name}.json').read_text())
def check(c):
    assert c['calldata_bytes']==4+32*(8+c['input_tokens'])+114688*c['prior']
    assert c['delta_bytes']==114688*c['processed']
    assert c['result_bytes']==32*(9+c['output_tokens'])+c['delta_bytes']
    assert c['http_request_body']>c['calldata_bytes']*2 and c['http_response_body']>c['result_bytes']*2
    assert c['seconds']>0 and 0<c['last_position_gas']<c['inner_gas']
    for k in ('digest','states','logits'):assert len(bytes.fromhex(c[k]))==32
def main():
    assert __debug__
    old=record(35,'dialogue')
    stock=record(36,'stock')
    fast=record(36,'dialogue')
    for k in ['root','checkpoint']:
        assert stock[k]==old[k]==fast[k]
    assert stock['programs']==fast['programs']
    assert all(stock['programs'][j]==old['programs'][j] for j in [1,3])
    assert stock['page_bytes']==1508837691 and stock['pages']==61669
    assert stock['catalog']==fast['catalog']
    rows=record(36,'rows')
    assert rows['matched'] and rows['rows']==8192 and rows['slabs']==87
    tests=record(36,'compare')
    assert tests['sha256']==stock['programs'][0]
    assert len(tests['tests'])==15 and all(t['baseline']==t['candidate'] for t in tests['tests'])
    baseline=record(35,'stock')
    replay=record(36,'fast')
    assert replay['programs']==stock['programs']
    assert len(replay['calls'])==2
    for ref,c,r in zip(baseline['calls'],stock['calls'],replay['calls']):
        assert all(c[k]==ref[k]==r[k] for k in ('digest','states','logits','processed'))
        print(ref['inner_gas'],c['inner_gas'],r['inner_gas'])
        assert c['inner_gas']==r['inner_gas']<ref['inner_gas']
    assert stock['chain']==31337 and stock['corruption_rejected']
    ref=record(30,'span')['continued'][0]
    assert stock['ids']==ref['ids'] and stock['tokens']==ref['tokens']
    a,b=stock['calls']
    for c in (a,b):
        check(c)
        assert c['head_unchanged'] and c['block_number']==0 and c['inner_gas']<stock['cap']
    assert a['prior']==0 and a['processed']==b['prior']==6 and b['processed']==1
    assert all(b[k]==ref[k] for k in ('states','logits'))
    print('Stock Anvil handoff matched',stock['tokens'],[round(c['seconds'],2) for c in (a,b)])
    assert len(fast['turns'])==len(old['turns'])==2
    for t,r,cpu in zip(fast['turns'],old['turns'],record(34,'dialogue_cpu')['turns']):
        assert t['completed'] and t['token_digest']==cpu['token_digest']==r['token_digest']
        assert t['answer']==cpu['answer']==r['answer']
        assert t['input_tokens']==r['input_tokens'] and t['reused']==r['reused']
        assert len(t['calls'])==len(r['calls'])
        cursor=t['reused']
        for a,b in zip(t['calls'],r['calls']):
            check(a)
            assert a['prior']==cursor
            assert all(a[k]==b[k] for k in ('digest','states','logits','prior','processed','output_tokens'))
            assert a['inner_gas']<b['inner_gas']
            cursor+=a['processed']
        assert cursor==t['input_tokens']+t['output_tokens']-1
        print(t['answer'],round(t['seconds'],2),'s',len(t['calls']),'calls',sum(c['gas'] for c in t['calls']),'gas')
if __name__=='__main__':main()
