"""Replay the same follow-up using the visible dialogue as a reading question."""
from chat33 import *
from format33 import frame
def compare():
    rows=json.loads((base/'results/chat.json').read_text())['turns']
    data=json.loads((base/'results/context.json').read_text())['context'][0]
    hist=[rows[0]['prompt'],rows[0]['answer'],rows[1]['prompt']]
    packed=frame(hist,'context')
    assert packed[0]==data['prompt']
    ids=prompt(packed)
    setup()
    with HTTPServer(('127.0.0.1',0),Handler) as s:
        threading.Thread(target=s.serve_forever,daemon=True).start()
        row,o=request(s,ids,min(70,129-len(ids)))
        row.update(prompt=packed[0],answer=tok.decode(o[o.index(64053)+1:]).strip() if 64053 in o else '',completed=o[-1] in (1,64019))
        print(row)
        save('retry',row)
        s.shutdown()
if __name__=='__main__':compare()
