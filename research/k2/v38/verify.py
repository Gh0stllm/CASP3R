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
    old=record(37,'dialogue')
    stock=record(38,'stock')
    fast=record(38,'dialogue')
    for k in ['root','catalog','checkpoint']:
        assert stock[k]==old[k]==fast[k]
    assert stock['programs']==fast['programs']
    assert all(stock['programs'][j]==old['programs'][j] for j in [1,2,3])
    assert stock['page_bytes']==1505114452 and stock['pages']==61516
    assert stock['catalog']==fast['catalog']
    rows=record(36,'rows')
    assert rows['matched'] and rows['rows']==8192 and rows['slabs']==87
    tests=record(38,'compare')
    assert tests['sha256']==stock['programs'][0]
    assert len(tests['tests'])==15 and all(t['baseline']==t['candidate'] for t in tests['tests'])
    before=record(37,'compare')
    assert tests['rejected']==['partial octet','changed low slot']
    assert tests['tests']==before['tests']
    assert tests['rates']==dict(strip8=2177,setup8=692,strip32=8200,setup32=775,octet=964)
    audit=record(38,'audit')
    assert all(audit[k]==record(37,'audit')[k] for k in ('checkpoint','verified','groups','matrices','projection_sha256'))
    layout=record(38,'layout')
    assert all(layout[k]==audit[k] for k in ('checkpoint','verified','groups','adjustments','literals'))
    assert layout['projection_bytes']==(layout['verified']*11//8+4*layout['groups']+
           (layout['adjustments']+layout['padding_and_extensions'])*14//8+4*layout['literals'])
    assert min(record(38,'survey'),key=lambda x:x['bytes'])['selector']==6
    assert record(38,'audit')['checkpoint']==stock['checkpoint']
    controls=record(38,'continuations')
    assert controls['programs']==stock['programs']
    references=[record(30,'span')['continued'][1]]+record(30,'current')
    assert len(controls['cases'])==len(references)
    for a,b in zip(controls['cases'],references):
        check(a)
        assert all(a[k]==b[k] for k in ('ids','tokens','states','logits'))
    baseline=record(37,'stock')
    assert all(stock[k]==baseline[k] for k in ('ids','tokens','checkpoint','catalog','root'))
    replay=record(38,'fast')
    assert replay['programs']==stock['programs']
    assert len(replay['calls'])==2
    for ref,c,r in zip(baseline['calls'],stock['calls'],replay['calls']):
        assert all(c[k]==ref[k]==r[k] for k in ('digest','states','logits','processed'))
        print(ref['inner_gas'],c['inner_gas'],r['inner_gas'])
        assert c['inner_gas']==r['inner_gas']<ref['inner_gas']
        assert c['last_position_gas']==r['last_position_gas']
        if c['processed']==1:assert r['accelerated']==record(38,'audit')['verified']
    footprint=record(38,'footprint')
    ref=record(32,'layout')
    assert footprint['reference']['sha256']==ref['sha256']
    assert footprint['measured_v32_pages']==record(32,'deployment')['gas']
    for key,rec in [('v37',baseline),('v38',stock)]:
        x=footprint[key]
        assert all(x[k]==rec[k] for k in ('pages','page_bytes'))
        assert x['transactions']==(x['pages']+2)//3
        assert x['deposit']==200*x['page_bytes']
        assert x['fixed']==32000*x['pages']+21000*x['transactions']
        assert x['calldata']==16*x['input_bytes']-12*x['zero_bytes']
        overhead=round(footprint['residual_v32']*x['page_bytes']/ref['page_bytes'])
        assert x['estimated_page_gas']==x['deposit']+x['calldata']+x['fixed']+overhead
    assert footprint['v37']['estimated_page_gas']>footprint['v38']['estimated_page_gas']
    print('Page gas estimate',footprint['v38']['estimated_page_gas'])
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
