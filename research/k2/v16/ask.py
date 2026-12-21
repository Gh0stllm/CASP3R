"""One dedicated local fixture for multiple independent raw K2 completions."""
from speed import Grouped,torch,clock,os,Run,Tokenizer,cache,save
import argparse
@torch.inference_mode()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('prompts',nargs='+')
    ap.add_argument('--tokens',type=int,default=3)
    ap.add_argument('--record',action='store_true',help='Write prompts and results to results/custom.json')
    args=ap.parse_args()
    os.environ.setdefault('PAGES','32')
    torch.set_num_threads(1)
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    assert tok.token_to_id('<|begin_of_text|>')==0
    ready=[]
    for prompt in args.prompts:
        ids=tok.encode(prompt,add_special_tokens=False).ids
        if ids[:1]!=[0]:ids.insert(0,0)
        if args.tokens<1 or len(ids)+args.tokens-1>32:
            ap.error('Maximum 32 processed positions including start token and previous outputs')
        ready.append((prompt,ids))
    start=clock()
    node=Grouped(Run(single=True),os.getenv('STOCK')!='1')
    try:
        experiments=node.info
        experiments.update(setup=clock()-start,runs=[])
        for prompt,ids in ready:
            print('Prompt',repr(prompt),flush=True)
            row=dict(prompt=prompt,ids=ids,steps=[],tokens=[])
            experiments['runs'].append(row)
            t=clock()
            for j in range(0,len(ids),6):
                row['steps'].append(node.attempt(ids[j:j+6],j==0,emit=j+6>=len(ids)))
            while True:
                pick=row['steps'][-1]['emitted']
                row['tokens'].append(pick)
                row['answer']=tok.decode(row['tokens'])
                row['wall_seconds']=clock()-t
                print('Completion',repr(row['answer']),flush=True)
                if args.record:save('custom',experiments)
                if pick==1 or len(row['tokens'])==args.tokens:break
                row['steps'].append(node.attempt([pick],False))
    finally:node.rpc.close()
if __name__=='__main__':main()
