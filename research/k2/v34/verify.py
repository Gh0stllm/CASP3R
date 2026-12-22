"""Offline consistency checks on saved results. Replaying the model is a separate operation."""
from pathlib import Path
import hashlib,json,math
from example import story,questions,frame
from dialogue import inputs

base=Path(__file__).resolve().parent
def read(name):
    return json.loads((base/'results'/(name+'.json')).read_text())
def other(path):
    return json.loads((base.parent/path).read_text())

def check_turn(turn,cap):
    n=turn['input_tokens']; k=turn['output_tokens']; prior=turn['reused']
    calls=turn['calls']
    assert 0<=prior<n and n+k-1==turn['positions']<=8192
    assert len(calls)==turn['eth_calls']>=1
    assert sum(c['gas'] for c in calls)==turn['gas']
    assert math.isclose(sum(c['seconds'] for c in calls),turn['seconds'])
    assert sum(c['output_tokens'] for c in calls)==k
    prompt_left=n-prior
    for c in calls:
        inp=c['input_tokens']; out=c['output_tokens']
        assert c['prior']==prior and 1<=inp<=32
        assert c['processed']==inp+max(out-1,0)<=32
        assert c['calldata_bytes']==4+32*(7+inp)
        assert c['response_bytes']==32*(7+out)
        assert 0<=out<=c['count']<=32 and inp+max(0,c['count']-1)<=32
        assert c['seconds']>0 and 0<c['last_position_gas']<c['inner_gas']<c['gas']<cap
        if prompt_left:
            assert inp==min(32,prompt_left)
            prompt_left-=inp
        else:assert inp==1
        assert (out==0)==(prompt_left>0)
        head=64256*1536
        expected=((inp+1)//2+max(out-1,0))*(979501056-head)+out*head
        assert c.get('projection_loads',expected)==expected
        assert 0<=c['accelerated']<=expected and expected-c['accelerated']==c.get('unaccelerated',0)
        assert (expected-c['accelerated'])%8192==0
        for item in ('states','logits','root'):
            assert len(bytes.fromhex(c[item]))==32
        prior+=c['processed']
    assert prior==turn['positions'] and prompt_left==0

def check():
    assert __debug__
    old=other('v33/results/chat.json')
    chat=read('chat'); cap=chat['cap']
    assert chat['root']==old['root']
    assert chat['pages']==old['pages']+547-39
    assert chat['page_bytes']==old['page_bytes']+547*23041-128*1536-39+(744-325)*32
    assert cap==9_000_000_000_000
    for i in [0,3]:assert chat['programs'][i]==old['programs'][i]
    total=0
    for name,ref,qs in [('chat','reference',questions),('dialogue','dialogue_cpu',inputs())]:
        evm=read(name); cpu=read(ref)
        assert evm['programs']==chat['programs']
        assert evm['checkpoint']==cpu['checkpoint']==old['checkpoint']
        assert len(cpu['turns'])==len(evm['turns'])==len(qs)
        previous=0
        hist=story.copy()
        for q,t,r in zip(qs,evm['turns'],cpu['turns']):
            check_turn(t,cap)
            assert t['question']==q and t['completed']
            assert 0<=t['reused']<=previous and bool(previous)==bool(t['reused'])
            assert r['prompt']==(frame(hist,q)[0] if name=='chat' else q)
            hist.extend([q,t['answer']])
            for field in ('answer','completed','input_tokens','output_tokens','token_digest'):
                assert t[field]==r[field],(q,field)
            total+=t['output_tokens']
            previous=t['positions']
            print(name,t['input_tokens'],t['output_tokens'],t['reused'],round(t['seconds'],2),t['gas'])
    assert [t['answer'] for t in chat['turns']]==['Pixel','Lotus Inn','Kochi']
    assert all(t['input_tokens']>128 for t in chat['turns'])
    assert sum(t['reused'] for t in chat['turns'][1:])==235
    assert 'Pixel' in read('dialogue')['turns'][1]['answer']
    print(total,'generated tokens matched by sequence digest')
    projection=read('projection')
    assert len(projection)==12 and projection==other('v30/results/accelerated.json')['controls']
    assert all(x['accelerated']==0 and x['status']==0 for x in projection if x['mode']=='fallback')
    for key,n in [('long_cpu',15),('confirmed_cpu',15),('recall_cpu',1),('user_history_cpu',1)]:
        probe=read(key)
        assert probe['checkpoint']==old['checkpoint'] and probe['backend']=='CPU checkpoint only'
        assert probe['history_messages']==n and probe['result']['completed']
        assert probe['result']['input_tokens']>300 and len(bytes.fromhex(probe['result']['token_digest']))==32
    bounds=read('bounds')
    assert [x['positions'] for x in bounds['attention']]==[0,1,32,128,129,512,2048,4096,8192,8193]
    assert all(x['status']==int(x['positions'] in (0,8193)) for x in bounds['attention'])
    assert len(bounds['rejected'])==8 and all(x['status']==1 for x in bounds['rejected'])
    assert bounds['standard_gas']==bounds['fast_gas']
    assert bounds['standard_sha256']==bounds['fast_sha256']
    controls=read('controls')
    assert controls['wrong_digest']==controls['missing_prefix']==1
    for field in ('cold','split','warm','replay'):check_turn(controls[field],cap)
    a,b,c,d=[controls[key] for key in ('cold','split','warm','replay')]
    ref=other('v30/results/accelerated.json')['runs'][1]
    assert a['eth_calls']==1 and b['eth_calls']==4
    assert a['token_digest']==b['token_digest']==hashlib.sha256(b''.join(t.to_bytes(32,'big') for t in ref['tokens'])).hexdigest()
    assert controls['extra_ids']==ref['ids']+ref['tokens']+[13]
    for k in ('states','logits'):
        assert a['calls'][-1][k]==b['calls'][-1][k]==ref[k]
    assert a['calls'][-1]['root']==b['calls'][-1]['root']
    assert c['token_digest']==d['token_digest'] and c['reused']==13 and d['reused']==0
    assert c['gas']<d['gas']
    for k in ('root','logits'):assert c['calls'][-1][k]==d['calls'][-1][k]
    print('Warm vs replay',round(d['seconds']/c['seconds'],2),'x, gas saved',round(100*(1-c['gas']/d['gas']),2),'%')
if __name__=='__main__':check()
