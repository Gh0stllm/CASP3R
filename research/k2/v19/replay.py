"""Standard eth_call against a preloaded, disposable local development chain."""
from pathlib import Path
import argparse, os, sys, json
from concurrent.futures import ThreadPoolExecutor
import tiles
from tiles import directory, here
previous = here.parent/'v18'
try:
    os.chdir(previous)
    import benchmark as b
finally:
    os.chdir(here)
from benchmark import (torch, Tokenizer, cache, Run, evm, clock, sha, u, live, save,
                       np, CAP, artifact, slot)


def provision(spec):
    # Bounded parallelism. Only code setup uses Anvil extensions.
    def insert(batch):
        pending = [dict(jsonrpc='2.0', id=a, method='anvil_setCode',
                        params=[slot(a), '0x'+code.hex()]) for a, code in batch]
        result = live.send(pending)
        assert sorted(x['id'] for x in result if 'result' in x) == [x[0] for x in batch]

    start = clock()
    pending = []
    size = 0
    with (directory/'data.bin').open('rb') as f, ThreadPoolExecutor(max_workers=4) as pool:
        for i in range(0, spec['tiles'], 48):
            batch = []
            for j in range(i, min(i+48, spec['tiles'])):
                n = int.from_bytes(f.read(2), 'big')
                c = f.read(n)
                assert 0 < n <= spec['max_tile_bytes'] and len(c) == n
                size += n
                batch.append((0x1000000+j, c))
            pending.append(pool.submit(insert, batch))
            if len(pending) >= 8:
                pending.pop(0).result()
            if i % 48000 == 0:
                print('load', i, round(clock()-start, 2), flush=True)
        for item in pending:
            item.result()
        assert not f.read(1) and size == spec['code_bytes']


class Compiled(b.Standard):
    def __init__(self, a, groups):
        self.limit = groups
        try:
            super().__init__(a, 1, 'tiles')
        finally:
            os.chdir(here)
        for k in ('dictionary','pages_per_call','pages_per_child','balance'):
            self.info.pop(k)
        self.info.update(groups_per_read=groups, kernel='tiles')

    def prime(self, unused):
        spec = json.loads((here/'results/layout.json').read_text())
        assert spec['checkpoint'] == self.info['checkpoint'] and spec['original_root'] == self.info['root']
        hashes = (directory/'hashes.bin').read_bytes()
        assert sha(hashes).hex() == spec['tile_hashes_sha256']
        self.groups, levels = tiles.directory_tree(hashes)
        assert levels[-1][0].hex() == spec['root']
        self.paths = [b''.join(levels[k][(i>>k)^1] for k in range(13)) for i in range(spec['groups'])]
        vector = artifact(b.previous, 'Vector')
        addr = evm.send(dict(data=vector['bytecode']['object']+self.info['norm']))['contractAddress']
        art = artifact(here, 'Tiles')
        assert self.selmat.hex() in art['methodIdentifiers'].values()
        programs = {128: art['deployedBytecode']['object'], 129: evm.rpc('eth_getCode', addr, 'latest'),
                    130: artifact(b.previous, 'Pack')['deployedBytecode']['object']}
        assert spec['root'] in programs[128]
        codes = {}
        for n, code in programs.items():
            assert len(code) <= 2+24576*2
            evm.rpc('anvil_setCode', slot(n), code)
            assert evm.rpc('eth_getCode', slot(n), 'latest') == code
            codes[str(n)] = sha(bytes.fromhex(code[2:])).hex()
        ref = json.loads((previous/'results/scheduled.json').read_text())
        for n in ['129','130']:
            assert codes[n] == ref['contracts'][n]
        self.info.update(spec, contracts=codes, code=codes['128'])
        self.page_bound = self.chunk = 1
        start = clock()
        provision(spec)
        self.info.update(accounts=spec['tiles'], load_seconds=clock()-start)

    def prepare(self, key, v):
        base, tile, c, h = self.groups[key]
        _, per, height, width = self.indices[key]
        assert (height, width) == (h, c)
        limit = min(self.limit, 16_000_000//(64*c))
        for lane in range(0, len(v), 2):
            a = np.zeros((c, 2), dtype='>i8')
            a[:, :min(2,len(v)-lane)] = v[lane:lane+2].T
            packed = live.dyn(a.tobytes())
            for j in range(0, h//64, limit):
                n = min(h//64-j, limit)
                first = ((tile+j*(c//32)) << 32) | (base+j)
                proof = b''.join(self.paths[base+j:base+j+n])
                msg = self.selmat+u(first)+u(c)+u(n*64)+u(160)+u(192+len(proof))+live.dyn(proof)+packed
                # Count logical v15 page starts covered by this read.
                pages = ((j+n)*64+per-1)//per-(j*64+per-1)//per
                yield lane, j*64, n*64, pages, msg

    def issue(self, records, category, target=130):
        t = clock()
        result = super().issue(records, category, target)
        key = category+'_seconds'
        self.stats[key] = self.stats.get(key, 0.)+clock()-t
        if target == 128:
            peak = max(int.from_bytes(r[32:64], 'big') for r in result)
            self.stats['max_inside'] = max(self.stats.get('max_inside', 0), peak)
        return result

@torch.inference_mode()
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--case',choices=['math','japan','both'],default='math')
    p.add_argument('--groups',type=int,choices=range(1,161),default=12)
    p.add_argument('--name',required=True)
    args=p.parse_args()
    if not args.name.isidentifier() or Path('results',args.name+'.json').exists():p.error('Use an unused record name')

    torch.set_num_threads(1)
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    refs=json.loads((previous/'results/scheduled.json').read_text())['runs']
    with evm.anvil():
        begin=clock()
        node=Compiled(Run(single=True),args.groups)
        try:
            info=node.info
            block=evm.rpc('eth_blockNumber')
            info.update(setup=clock()-begin,start=block,runs=[])
            print('Setup',info['setup'],info['node'],flush=True)
            info['checks']=b.controls(node)
            for ix in {'math':[0],'japan':[1],'both':[0,1]}[args.case]:
                ref=refs[ix]
                ids=tok.encode(ref['prompt'],add_special_tokens=False).ids
                row=dict(prompt=ref['prompt'],steps=[],tokens=[])
                info['runs'].append(row)
                t0=clock()
                for j in range(2):
                    t=node.attempt(ids if not j else row['tokens'][-1:],j==0)
                    for k in ('hashes','ids','emitted','products','pages','feature_calls'):
                        assert t[k]==ref['steps'][j][k],k
                    row['steps'].append(t);row['tokens'].append(t['emitted'])
                    row['answer']=tok.decode(row['tokens'])
                    row['wall_seconds']=clock()-t0
                    if not j:row['first_wall']=row['wall_seconds']
                    print(repr(row['answer']),row['wall_seconds'],t['gas_inside'],flush=True)
                    info['end']=evm.rpc('eth_blockNumber')
                    assert info['end']==block
                    save(args.name,info)
        finally:node.rpc.close()
if __name__=='__main__':main()
