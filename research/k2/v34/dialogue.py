"""Two ordinary chat turns, including a creative follow-up. No recall wrapper."""
from pathlib import Path
import json,sys
base=Path(__file__).resolve().parent
def inputs():
    prior=json.loads((base.parent/'v33/results/reference.json').read_text())['turns'][0]
    return [prior['prompt'],'What would he say if dogs could talk? One short line.']

def reference():
    import reference34 as ref
    weights={k:v.float() for k,v in ref.ev.read('original').items()}
    hist=[]; turns=[]
    for question in inputs():
        hist.append(question)
        [row]=ref.run([hist],weights)
        assert row['completed'] and row['answer']
        turns.append(row)
        hist.append(row['answer'])
    (base/'results/dialogue_cpu.json').write_text(json.dumps(dict(checkpoint=ref.digest,turns=turns),indent=2,ensure_ascii=False)+'\n')

def simulate():
    import chat34 as engine
    info=engine.setup()
    info.update(turns=[],cap=engine.CAP)
    hist=[]
    with engine.server() as s:
        session=engine.Session(s)
        for question in inputs():
            hist.append(question)
            row=session.turn(engine.prompt(hist),limit=70,block=8,report=engine.progress)
            row['question']=question
            print('K2',row['answer'],row['seconds'])
            info['turns'].append(row)
            engine.save('dialogue',info)
            if not row['completed'] or not row['answer']:break
            hist.append(row['answer'])
        s.shutdown()
if __name__=='__main__':
    if sys.argv[1:]==['--cpu']:reference()
    elif not sys.argv[1:]:simulate()
    else:raise SystemExit('Use --cpu for the reference or no arguments for private revm')
