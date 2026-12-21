"""Group sibling projections sharing exactly the same activation buffer."""
from bench import *
import itertools
class Grouped(Session):
    def rpc_mat(self,key,v):
        if key.endswith('.q_proj'):keys=[key[:-6]+k+'_proj' for k in 'qkv']
        elif key.endswith('.gate_proj'):keys=[key,key[:-9]+'up_proj']
        else:keys=[key]
        if len(keys)>1:
            # One transport batch, same eth_call requests as independent projections.
            assert not getattr(self,'siblings',{})
            grouped=[[m[-1] for m in self.prepare(k,v)] for k in keys]
            raw=list(itertools.chain.from_iterable(grouped))
            results=self.rpc.call(128,raw)
            self.siblings={};start=0
            for k,msgs in zip(keys,grouped):
                self.siblings[k]=msgs,results[start:start+len(msgs)]
                start+=len(msgs)
            assert start==len(results)
        if key not in getattr(self,'siblings',{}):return super().rpc_mat(key,v)
        original,rows=self.siblings.pop(key)
        class Checked:
            def call(_,addr,msgs,gas):
                assert addr==128 and msgs==original and gas==CAP
                return rows
        self.pool=Checked()
        try:return super().rpc_mat(key,v)
        finally:self.pool=self.rpc

@torch.inference_mode()
def measure():
    torch.set_num_threads(1)
    start=clock()
    os.environ.setdefault('PAGES','32')
    node=Grouped(Run(single=True),os.getenv('STOCK')!='1')
    try:
        tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
        ref=json.loads((old/'results/rpc.json').read_text())
        info=node.info;info.update(setup=clock()-start,runs=[])
        info['checks']=node.compare(os.getenv('FULL')=='1')
        cases=[(c['prompt'],c) for c in ref['runs']]
        if os.getenv('PROMPT'):cases.append(('<|begin_of_text|>'+os.environ['PROMPT'],None))
        for index in map(int,os.getenv('CASES','0 1').split()):
            text,case=cases[index];ids=tok.encode(text,add_special_tokens=False).ids
            steps=int(os.getenv('STEPS','2'))
            assert 0<len(ids)<=6 and 1<=steps<=33-len(ids)
            row=dict(prompt=text,tokens=[],steps=[]);info['runs'].append(row)
            begin=clock()
            for j in range(steps):
                r=node.attempt(ids if not j else row['tokens'][-1:],j==0)
                assert not node.siblings
                if case and j<2:
                    for field in ('ids','emitted','hashes','products','pages'):assert r[field]==case['steps'][j][field],field
                row['tokens'].append(r['emitted']);row['steps'].append(r)
                row['answer']=tok.decode(row['tokens'])
                row['wall_seconds']=clock()-begin
                print(repr(row['answer']),r['eth_calls'],r['http_posts'],r['peak'],flush=True)
                save(os.getenv('NAME','grouped'),info)
                if r['emitted']==1:break
    finally:node.rpc.close()
if __name__=='__main__':measure()
