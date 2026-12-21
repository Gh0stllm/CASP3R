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

class Parallel(Grouped):
    def layer(self,i,x):
        def p(name,v):return self.project(f'model.layers.{i}.'+name+'_proj',v)
        def residual(x,y):return self.request([self.simple('residual',torch.cat([a,b])) for a,b in zip(x,y)])
        z=self.normalize(i*2,x)
        q,k,v=[p('self_attn.'+a,z) for a in 'qkv']
        hist=self.kv[i];start=len(hist)
        r=self.request([self.simple('rotate',torch.cat([a,b,self.table[start+j]])) for j,(a,b) in enumerate(zip(q,k))])
        att=[]
        for j,row in enumerate(r):
            query=row[:2048].view(32,64)
            hist.append(torch.stack([row[2048:].view(8,64),v[j].view(8,64)]))
            kv=torch.stack(hist)
            heads=[self.simple('attention',torch.cat([query[g*4:g*4+4],kv[:,0,g],kv[:,1,g]])) for g in range(8)]
            att.append(u(len(heads[0]))+u(64+32*256)+b''.join(heads))
        # Prefix-limited K/V snapshots are already formed. Independent
        # attention groups can now be submitted in a single HTTP batch.
        self.d['calls']+=8*len(att)
        att=vector(b''.join(self.rpc.call(130,att)),8*len(att),256).reshape(len(att),2048)
        x=residual(x,p('self_attn.o',att))
        z=self.normalize(i*2+1,x)
        g=p('mlp.gate',z);up=p('mlp.up',z)
        ff=self.request([self.simple('gate',torch.cat([aa,bb])) for aa,bb in zip(g.reshape(-1,1024),up.reshape(-1,1024))])
        return residual(x,p('mlp.down',ff.reshape(len(x),5120)))

@torch.inference_mode()
def measure():
    torch.set_num_threads(1)
    start=clock()
    os.environ.setdefault('PAGES','32')
    engine=Parallel if os.getenv('PARALLEL')=='1' else Grouped
    node=engine(Run(single=True),os.getenv('STOCK')!='1')
    try:
        tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
        ref=json.loads((old/'results/rpc.json').read_text())
        info=node.info;info.update(setup=clock()-start,runs=[],parallel=engine is Parallel)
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
