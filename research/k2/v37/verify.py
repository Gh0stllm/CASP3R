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
    old=record(36,'dialogue')
    stock=record(37,'stock')
    fast=record(37,'dialogue')
    for k in ['root','catalog','checkpoint']:
        assert stock[k]==old[k]==fast[k]
    assert stock['programs']==fast['programs']
    assert all(stock['programs'][j]==old['programs'][j] for j in [1,2,3])
    assert stock['page_bytes']==1508837691 and stock['pages']==61669
    assert stock['catalog']==fast['catalog']
    rows=record(36,'rows')
    assert rows['matched'] and rows['rows']==8192 and rows['slabs']==87
    tests=record(37,'compare')
    assert tests['sha256']==stock['programs'][0]
    assert len(tests['tests'])==15 and all(t['baseline']==t['candidate'] for t in tests['tests'])
    before=record(36,'compare')
    assert tests['tests']==before['tests']
    assert tests['rates']==dict(strip8=2177,setup8=347,strip32=8200,setup32=430,quartet=544)
    assert record(37,'audit')==record(30,'audit')
    assert record(37,'audit')['checkpoint']==stock['checkpoint']
    controls=record(37,'continuations')
    assert controls['programs']==stock['programs']
    references=[record(30,'span')['continued'][1]]+record(30,'current')
    assert len(controls['cases'])==len(references)
    for a,b in zip(controls['cases'],references):
        check(a)
        assert all(a[k]==b[k] for k in ('ids','tokens','states','logits'))
    baseline=record(36,'stock')
    assert all(stock[k]==baseline[k] for k in ('pages','page_bytes','ids','tokens','checkpoint','catalog','root'))
    replay=record(37,'fast')
    assert replay['programs']==stock['programs']
    assert len(replay['calls'])==2
    for ref,c,r in zip(baseline['calls'],stock['calls'],replay['calls']):
        assert all(c[k]==ref[k]==r[k] for k in ('digest','states','logits','processed'))
        print(ref['inner_gas'],c['inner_gas'],r['inner_gas'])
        assert c['inner_gas']==r['inner_gas']<ref['inner_gas']
        assert c['last_position_gas']==r['last_position_gas']
        if c['processed']==1:assert r['accelerated']==record(37,'audit')['verified']
    # Independent count for one full decode. The 28 down projections
    # have 1536 rows and 5120 columns, all remaining groups are wide.
    layout=record(30,'layout')
    narrow=28*1536//8
    wide=layout['groups']-narrow
    n8=narrow*5120//8
    n32=(layout['verified']-n8*64)//256
    groups=(layout['adjustments']+layout['padding_and_extensions'])//4
    v=tests['rates']
    strips=n8*(before['narrow']-v['strip8'])+n32*(before['wide']-v['strip32'])
    corrections=groups*(712-v['quartet'])
    overhead=narrow*(v['setup8']-125)+wide*(v['setup32']-125)
    saving=baseline['calls'][1]['inner_gas']-stock['calls'][1]['inner_gas']
    assert saving==strips+corrections-overhead
    print('Single-position gas saving',strips,corrections,-overhead,'=',saving)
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
        print(t['answer'],round(t['seconds'],2),'s',len(t['calls']),'calls',sum(c['inner_gas'] for c in t['calls']),'gas')
if __name__=='__main__':main()
