"""Represent short follow-ups as one reading task. No label extraction or answer text."""
from recall import examples,ref,ev,base,json
plain=ref.chat
from format33 import frame
def bench(data,mode,weights):
    ref.chat=plain
    return ref.run([frame(h,mode) for h in data],weights)
if __name__=='__main__':
    weights={k:v.float() for k,v in ev.read('original').items()}
    d={}
    for mode in ('context','dialogue'):
        d[mode]=bench(examples,mode,weights)
        (base/'results/context.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
