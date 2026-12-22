"""Standard-library consistency checks. Run without -O. Execution requires a separate replay."""
import json,math,statistics,hashlib,struct
from corpus import here,prompts
from blind import extra
from transfer_test import probes
if not __debug__:raise RuntimeError('Assertions must be enabled')

def read(name):return json.loads((here/'results'/(name+'.json')).read_text())
def digest(b):return hashlib.sha256(b).hexdigest()
def metric(g,key):
    return dict(first=sum(r['k2'][0]==r[key][0] for r in g),four=sum(r['k2']==r[key] for r in g))
def stats(seq):
    x=sorted(seq)
    return dict(min=x[0],median=statistics.median(x),p95=x[math.ceil(.95*len(x))-1],max=x[-1])

train,test=prompts()
pilot=read('pilot')
control=read('assessment')
s=read('spectral')
cases=control['rows']+s['extra']
assert read('teacher')['prompt_sha256']==digest(json.dumps(train+test).encode())
assert [r['prompt'] for r in control['rows']]==test+extra()
assert [r['prompt'] for r in pilot['rows']]==test
assert len(train)==2255 and len(cases)==len(s['rows'])==264
assert len(set(train+[r['prompt'] for r in cases]+probes()))==2255+264+48
assert len(set(tuple(r['ids']) for r in cases))==264
assert [r['outputs']['k2'] for r in cases[:16]]==json.loads((here.parent/'v27/results/answers.json').read_text())['original']['tokens']
layout=read('layout')
assert layout['bytes']==sum(layout['parts'].values())==119814
assert layout['max_lane']==layout['max_hidden']*255*8<2**32
nums=layout['number_ids']
assert digest(struct.pack('<64q',*nums))==read('fit')['array_hashes']['number_ids']
def pair(p):
    x=p.split()
    if len(x)==4 and x[0].isdigit() and x[1] in '+-' and x[2].isdigit() and x[3]=='=':
        return tuple(sorted((int(x[0]),int(x[2]))))
training_pairs={pair(p) for p in train}
training_pairs.discard(None)
lang=[]
for i,(r,p) in enumerate(zip(cases,s['rows'])):
    target=r['tokens'] if 'tokens' in r else r['outputs']['k2']
    assert p['exact']==(target==p['output'])
    assert len(p['output'])==len(target)==4
    if pair(r['prompt']) is not None:
        assert pair(r['prompt']) not in training_pairs
        a,op,b,_=r['prompt'].split()
        value=int(a)+int(b) if op=='+' else int(a)-int(b)
        assert 0<=value<=63
        value_ids=[s['format'][3],nums[value]]
        assert p['value'] and p['output'][:2]==value_ids
        assert p['k2_value']==(target[:2]==value_ids)
    else:
        assert r['outputs']['off']==p['output']
        lang.append((r['prompt'],r['ids'],target,p['output']))
assert len(lang)==71
for name,lo,hi in [('v27',0,16),('fresh',16,48),('small',48,112),('blind',112,136),('larger',136,200),('extra',200,264)]:
    g=s['rows'][lo:hi]
    m=s['metrics'][name]
    assert m['n']==hi-lo and m['four']==sum(x['exact'] for x in g)
    if len(g)==64:
        assert sum(x['value'] for x in g)==m['student']==64
        assert sum(x['k2_value'] for x in g)==m['k2']
for record in (pilot,control):
    for name,lo,hi in [('pairs64',48,112),('larger64',136,200)]:
        if hi>len(record['rows']):continue
        for k,v in record['metrics'][name].items():
            assert v['correct']==sum(r['correct'][k] for r in record['rows'][lo:hi])
assert pilot['metrics']['pairs64']['teacher']['correct']==59
assert control['metrics']['larger64']['checked']['correct']==38
for version in ['evm','packed']:
    run=read(version)
    d=run['deploy']
    assert d['bad_root_rejected'] and d['chain_id']==31337
    assert run['invalid_reverted']==5 and run['bad_grammar_unrouted']==7
    assert d['sha256']==layout['sha256'] and len(d['page_gas'])==5
    assert d['total_gas']==sum(d['page_gas'])+d['contract_gas']
    assert d['total_code_bytes']==layout['bytes']+5+d['evaluator_code_bytes']
    assert d['example_eth']==d['total_gas']*5/10**11
    assert len(run['rows'])==len(cases)
    for g,r,p in zip(run['rows'],cases,s['rows']):
        assert g['output']==p['output'] and g['routes']==(3 if pair(r['prompt']) else 0)
        assert g['calldata_bytes']==100+32*len(r['ids'])
    for name,flag in [('neural',0),('joint',3)]:
        g=[x for x in run['rows'] if x['routes']==flag]
        assert run['metrics'][name]==dict(n=len(g),inner_gas=stats([r['gas'] for r in g]),local_ms=stats([r['ms'] for r in g]))
    for edge in run['edges']:
        a,b=edge['a'],edge['b']
        v=a+b if edge['op'] else a-b
        assert edge['routed']==(0<=v<64)
        if edge['routed']:assert edge['output']==[s['format'][3],nums[v]]
assert all(x['gas']<y['gas'] for x,y in zip(read('packed')['rows'],read('evm')['rows']))
ex=read('exhaustive')
assert ex['sha256']==layout['sha256']
for g in ex['ops']:
    assert g['valid']==g['two_tokens']['n']==2080 and g['unrouted']==2016
    assert g['in_train']==sum(pair(p)!=None and p.split()[1]==g['op'] for p in train)
t=read('transfer')['rows']
assert [(r['prompt'],r['ids'],r['k2'],r['compact']) for r in t[:71]]==lang
assert [r['prompt'] for r in t[71:]]==probes()
for k,fee in read('footprint').items():
    v=read(k)
    f=v['fit']
    assert len(v['rows'])==len(t)==119
    assert fee['bytes']==f['bytes']==2*f['vocabulary']*f['rank']+f['context']*f['rank']**2*(1+f['interact'])
    assert fee['pages']==math.ceil(fee['bytes']/24575)
    assert fee['data_eth_at_005_gwei']==fee['data_gas']*5/10**11
    rows=[dict(r,full=x['full']) for r,x in zip(t,v['rows'])]
    for name,g in [('previous',rows[:71]),('new',rows[71:]),('near',rows[71:95]),('far',rows[95:])]:
        for key in ['compact','full']:
            assert v['metrics'][name][key]==metric(g,key)
    print(k,metric(rows,'full'))
print('compact',metric(t,'compact'))
print('Checked 264 paired replays, deployment arithmetic, domain totals and 119 language probes.')
