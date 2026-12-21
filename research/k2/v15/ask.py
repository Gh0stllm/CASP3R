"""Custom completions via an isolated eth_call-only inference phase."""
import argparse
from live import *
@torch.inference_mode()
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('prompt',nargs='+',help='One or more quoted prompts. No conversation state is shared.')
    ap.add_argument('--tokens',type=int,default=2)
    ap.add_argument('--record',action='store_true',help='Write prompts and results to results/custom.json')
    args=ap.parse_args()
    torch.set_num_threads(1)
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    assert tok.token_to_id('<|begin_of_text|>')==0
    requests=[]
    for text in args.prompt:
        ids=tok.encode(text,add_special_tokens=False).ids
        if ids[:1]!=[0]:ids.insert(0,0)
        if args.tokens<1 or len(ids)+args.tokens-1>32:ap.error('Maximum 32 total processed positions, with at least one output')
        requests.append((text,ids))
    with evm.anvil(),ThreadPoolExecutor(max_workers=8) as pool:
        node=Node(Run(single=True),pool);node.checks()
        block=evm.rpc('eth_blockNumber')
        log=dict(setup=node.info,block=block,runs=[])
        for text,ids in requests:
            print('Prompt',repr(text),flush=True)
            run=dict(prompt=text,steps=[],tokens=[])
            log['runs'].append(run)
            for i in range(0,len(ids),6):
                run['steps'].append(node.step(ids[i:i+6],i==0,emit=i+6>=len(ids)))
            while True:
                chosen=run['steps'][-1]['emitted'];run['tokens'].append(chosen)
                run['completion']=tok.decode(run['tokens'])
                print('Completion',repr(run['completion']),flush=True)
                assert block==evm.rpc('eth_blockNumber')
                if args.record:save('custom',log)
                if chosen==1 or len(run['tokens'])>=args.tokens:break
                run['steps'].append(node.step([chosen],False))
if __name__=='__main__':main()
