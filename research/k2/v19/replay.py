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
        self.info.update(groups_per_read=groups, kernel='uniform' if tiles.uniform else 'tiles')

    def prime(self, unused):
        spec = json.loads(tiles.manifest.read_text())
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
        if tiles.uniform:
            # Specialize the sole PUSH32 commitment, keeping every other byte.
            original = json.loads((here/'results/layout.json').read_text())['root']
            assert sha(bytes.fromhex(programs[128][2:])).hex() == '18a1b6197793708bac412af8fb53d2f31518fbe0e7a2232a21dda154cc158de5'
            assert programs[128].count('7f'+original) == 1
            programs[128] = programs[128].replace('7f'+original, '7f'+spec['root'])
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

class Tuned(Compiled):
    def __init__(self, a, schedule):
        super().__init__(a, 26)
        self.rpc.close()
        self.rpc.pool = ThreadPoolExecutor(max_workers=10)
        self.balanced = schedule == 'balanced'
        self.info.update(schedule=schedule, workers=10)

    def prepare(self, key, v):
        pre = len(v)>2
        if key.endswith('.q_proj'): n=16 if pre else (8 if self.balanced else 6)
        elif key.endswith(('.k_proj', '.v_proj')): n=8 if pre else 4
        elif key.endswith(('.gate_proj', '.up_proj')): n=20 if pre or self.balanced else 16
        elif key.endswith(('.o_proj', '.down_proj')): n=8 if pre else 3
        else: n=26
        self.limit=n
        yield from super().prepare(key,v)

    def rpc_features(self, msgs, d):
        if self.balanced and d not in (1024, 256):
            return super().rpc_features(msgs, d)
        # Parallelize heavy packs, with the same execution order inside each.
        n=min(8,max(1,(len(msgs)+5)//6)) if len(msgs)>1 else 1
        if d==256:
            n=min(n,max(1,64//(max(map(len,msgs))//1536)))
        parts=[b.run.record(m,64+32*d) for m in msgs]
        self.d['calls']+=len(parts)
        packets=[b'\x02'+b''.join(parts[j:j+n]) for j in range(0,len(parts),n)]
        raw=b''.join(self.issue(packets,'feature_reads'))
        assert len(raw)==len(parts)*16*d
        a=np.frombuffer(raw,dtype='>i8').reshape(len(msgs),d,2)
        vals=a[:,:,0]+(a[:,:,1]<0)+np.ldexp(a[:,:,1].astype('float64'),-64)
        return torch.from_numpy(vals.astype('float32'))

@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--case', choices=['math', 'japan', 'both', 'long'], default='both')
    parser.add_argument('--schedule', choices=['compiled', 'shape', 'balanced'], default='compiled')
    parser.add_argument('--groups', type=int, choices=range(1,161), default=12,
                        help='Maximum 64-row groups for the compiled schedule')
    parser.add_argument('--name', required=True)
    args = parser.parse_args()
    output = Path('results', args.name+'.json')
    if not args.name.isidentifier() or output.exists():
        parser.error('Use an unused record name')
    torch.set_num_threads(1)
    tok = Tokenizer.from_file(str(cache/'tokenizer.json'))
    if args.case == 'long':
        refs = json.loads((b.previous/'results/tight8.json').read_text())['runs']
    else:
        refs = json.loads((previous/'results/scheduled.json').read_text())['runs']
        if args.case != 'both':
            refs = [refs[int(args.case == 'japan')]]
    with evm.anvil():
        begin = clock()
        if args.schedule == 'compiled':
            node = Compiled(Run(single=True), args.groups)
        else:
            b.run.CAP = 50_000_000
            node = Tuned(Run(single=True), args.schedule)
        try:
            info = node.info
            block = evm.rpc('eth_blockNumber')
            info.update(setup=clock()-begin, start=block, runs=[])
            print('Setup', info['setup'], info['node'], flush=True)
            info['checks'] = b.controls(node)
            for ref in refs:
                ids = tok.encode(ref['prompt'], add_special_tokens=False).ids
                row = dict(prompt=ref['prompt'], steps=[], tokens=[])
                info['runs'].append(row)
                t0 = clock()
                for j, expected in enumerate(ref['steps']):
                    t = node.attempt(ids if not j else row['tokens'][-1:], j == 0)
                    for k in ('hashes','ids','emitted','products','pages','feature_calls'):
                        assert t[k] == expected[k], k
                    row['steps'].append(t)
                    row['tokens'].append(t['emitted'])
                    row['answer'] = tok.decode(row['tokens'])
                    row['wall_seconds'] = clock()-t0
                    if not j:
                        row['first_wall'] = row['wall_seconds']
                    print(repr(row['answer']), row['wall_seconds'], t['gas_inside'], flush=True)
                    info['end'] = evm.rpc('eth_blockNumber')
                    assert info['end'] == block
                    save(args.name, info)
                assert row['answer'] == ref['answer'] and row['tokens'] == ref['tokens']
        finally:
            node.rpc.close()


if __name__ == '__main__':
    main()
