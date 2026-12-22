"""Standard library consistency checks for the experiment records."""
import json,math
from pathlib import Path
assert __debug__
here=Path(__file__).resolve().parent

def get(name):
    return json.loads((here/'results'/(name+'.json')).read_text())

def check_pages(p,size):
    assert p['pages']==(size+24574)//24575
    assert p['page_bytes']==size+p['pages']
    assert math.isclose(p['eth_at_005'],p['creation_gas']/2e10)

old=json.loads((here.parent/'v25/results/layout.json').read_text())
digest=old['checkpoint']
answers=get('answers')
assert len(answers['prompts'])==16 and answers['checkpoint']==digest
base=answers['original']['tokens']
assert len(base)==16 and all(len(seq)==4 for seq in base)
values=1078285824-87552
dims=sum(m['width']+m['height'] for m in old['matrices'])
assert dims==get('spread')['bytes']==1006080
for mode in ('rank','vectors','combined'):
    info=get(mode)
    r=info['rank']
    k=info['bits']
    size=8+old['header']+2*87552+2*r*dims
    if k:size+=9*(1<<(k-1))*16*2+2*198+values//256*(2*k+1)
    assert size==info['bytes'] and info['expanded']!=digest
    check_pages(info,size)
    row=answers['models'][mode]
    assert len(row['tokens'])==len(base)
    assert row['first_matches']==sum(x[0]==y[0] for x,y in zip(base,row['tokens']))
    assert row['sequence_matches']==sum(x==y for x,y in zip(base,row['tokens']))==0
    assert row['mean_first_kl']>0 and row['first_matches']<=row['top5_hits']<=16
    print(mode,info['bytes'],row['first_matches'],row['sequence_matches'])

check_pages(get('spread'),dims)
for mode in ('none','rank','vectors','combined','spread','precise_control','precise'):
    rec=get(mode+'_repair')
    label=rec['label']
    gen=get(label) if label!='none' else dict(bytes=0,creation_gas=0)
    assert rec['checkpoint']==digest
    assert rec['correction_bytes']+gen['bytes']==rec['total_bytes']
    p=rec['page_stats']
    check_pages(p,rec['correction_bytes'])
    assert math.isclose(rec['total_eth_at_005'],(gen['creation_gas']+p['creation_gas'])/2e10)
    print(mode,rec['total_bytes'],rec['total_eth_at_005'])
assert get('restore')['checkpoint']==get('recovered')['checkpoint']==digest
assert get('restore')['bytes']==old['parameters']*2+old['header']
assert get('recovered')['answers']==answers['original']
assert get('recovered')['matches']==16 and get('recovered')['tokens']==64
assert get('precise_repair')['total_bytes']<get('precise_control_repair')['total_bytes']
print('Records agree. Run restore.py to check the archive itself.')
