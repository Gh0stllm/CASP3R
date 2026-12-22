"""Check the stored measurements without a node or model weights."""
from pathlib import Path
import json,hashlib
base=Path(__file__).resolve().parent
def read(key):
    return json.loads((base/'results'/(key+'.json')).read_text())
def check():
    assert __debug__
    prev=json.loads((base.parent/'v30/results/span.json').read_text())
    a=read('chat');r=read('reference');b=read('bounds')
    assert a['checkpoint']==r['checkpoint']==prev['checkpoint']
    assert a['root']==prev['root'] and a['pages']==61621
    assert a['page_bytes']-prev['page_bytes']==96*(1536+32)+7
    assert a['control']['gas']==b['standard_gas']==b['fast_gas']
    assert b['standard_sha256']==b['fast_sha256']
    assert all(a['control'][k]==prev['prediction'][k] for k in ('states','logits'))
    assert [z['positions'] for z in b['attention']]==[0,1,32,33,64,127,128,129]
    assert [z['status'] for z in b['attention']]==[1,0,0,0,0,0,0,1]
    assert len(b['rejected'])==4 and all(z['status']==1 for z in b['rejected'])
    assert len(a['turns'])==len(r['turns'])==4
    retry=read('retry')
    old=a['turns'][1]
    assert retry['answer']=='Pixel' and retry['inner_gas']<old['inner_gas']
    total=0
    for t,c in zip(a['turns']+[retry],r['turns']+[read('context')['context'][0]]):
        n,k=t['input_tokens'],t['output_tokens']
        assert t['eth_calls']==1 and t['completed'] and t['seconds']>0
        assert n+t['count']<=129 and n+k>33 and 0<k<=t['count']
        assert 0<t['inner_gas']<t['gas']<a['cap']
        head=64256*1536
        assert t['accelerated']==((n+1)//2+k-1)*(979501056-head)+k*head
        for field in ('answer','prompt','completed','token_digest','input_tokens','output_tokens'):
            assert t[field]==c[field],(t['prompt'],field)
        total+=k
        print(n,k,round(t['seconds'],2),t['inner_gas'])
    print('Matched generated token sequences:',total,'tokens in five calls')
    print('Gas reduction in retry %',round(100*(1-retry['inner_gas']/old['inner_gas']),3))
    test=read('heldout')
    assert len(test['context'])==len(test['baseline'])==12
    expected=['mango','jo','garage','6 pm','blue','goa','pippin','17','juice','b3','ria','jazz']
    def norm(s):return s.casefold().strip(' .!')
    for label in ('baseline','context','dialogue'):
        rows=test[label]
        exact=sum(t['completed'] and norm(t['answer'])==q for q,t in zip(expected,rows))
        print(label,exact,'exact matches of 12,',sum(x['output_tokens'] for x in rows),'output tokens')
if __name__=='__main__':check()
