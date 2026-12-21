"""Standard eth_call against a preloaded, disposable local development chain."""
from pathlib import Path
import argparse, os, json, subprocess
from contextlib import contextmanager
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


@contextmanager
def source(stream):
    if not stream:
        with (directory/'data.bin').open('rb') as f:
            yield f
        return
    plan, original = tiles.checked_plan()
    assert original == json.loads(tiles.manifest.read_text())['original_root']
    with subprocess.Popen([tiles.compiler(), '--stream'], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, bufsize=1<<20) as child:
        try:
            child.stdin.write(plan.encode())
            child.stdin.close()
            yield child.stdout
            assert child.wait(timeout=60) == 0
        finally:
            if child.poll() is None:
                child.kill()


def provision(spec, stream):
    # Bounded parallelism. Only code setup uses Anvil extensions.
    def insert(batch):
        pending = [dict(jsonrpc='2.0', id=a, method='anvil_setCode',
                        params=[slot(a), '0x'+code.hex()]) for a, code in batch]
        result = live.send(pending)
        assert sorted(x['id'] for x in result if 'result' in x) == [x[0] for x in batch],str(result)[:150]

    start = clock()
    pending = []
    size = 0
    hashes = bytearray()
    with source(stream) as f, ThreadPoolExecutor(max_workers=4) as pool:
        for i in range(0, spec['tiles'], 32):
            batch = []
            for j in range(i, min(i+32, spec['tiles'])):
                n = int.from_bytes(f.read(2), 'big')
                c = f.read(n)
                assert 0 < n <= spec['max_tile_bytes'] and len(c) == n
                if stream:
                    hashes.extend(f.read(32))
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
    return bytes(hashes) if stream else (directory/'hashes.bin').read_bytes()


class Compiled(b.Standard):
    def __init__(self, a, groups):
        self.limit = groups
        try:
            super().__init__(a, 1, 'tiles')
        finally:
            os.chdir(here)
        for k in ('dictionary','pages_per_call','pages_per_child','balance'):
            self.info.pop(k)
        self.info.update(groups_per_read=groups, kernel='residue')

    def prime(self, unused):
        spec = json.loads(tiles.manifest.read_text())
        assert spec['checkpoint'] == self.info['checkpoint'] and spec['original_root'] == self.info['root']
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
        stream = os.getenv('K2_STREAM') == '1' or not all(
            (directory/name).is_file() for name in ('data.bin','hashes.bin'))
        hashes = provision(spec, stream)
        self.info.update(accounts=spec['tiles'], load_seconds=clock()-start, stream=stream)
        assert sha(hashes).hex() == spec['tile_hashes_sha256']
        self.groups, levels = tiles.directory_tree(hashes)
        assert levels[-1][0].hex() == spec['root']
        self.paths = [b''.join(levels[k][(i>>k)^1] for k in range(13)) for i in range(spec['groups'])]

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
                first = ((tile+j*4*((c+191)//192)) << 32) | (base+j)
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

class Batched(b.run.Network):
    """Pack concurrent JSON-RPC reads below the localhost HTTP body limit."""
    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=10)
        self.posts = 0

    def call(self, to, msgs, gas=CAP):
        def send(items):
            req = [dict(jsonrpc="2.0", id=i, method="eth_call",
                        params=[dict(to=slot(to), data="0x"+m.hex(), gas=hex(gas)), "latest"])
                   for i, m in items]
            replies = live.send(req)
            assert isinstance(replies, list) and len(replies) == len(items)
            replies.sort(key=lambda x:x['id'])
            assert [x['id'] for x in replies] == [i for i, _ in items]
            assert all('result' in x for x in replies), str([x.get('error') for x in replies])[:200]
            return [bytes.fromhex(x['result'][2:]) for x in replies]
        batches = []
        for i, m in enumerate(msgs):
            if not i or size+len(m)>940000:
                batches.append([])
                size=0
            batches[-1].append((i,m))
            size+=len(m)
        self.posts+=len(batches)
        return [r for results in self.pool.map(send,batches) for r in results]


class Tuned(Compiled):
    def __init__(self, a, schedule):
        super().__init__(a, 26)
        self.rpc.close()
        if os.getenv("K2_BATCH") == "1":
            self.rpc = Batched()
        else:
            self.rpc.pool = ThreadPoolExecutor(max_workers=10)
        self.balanced = schedule == 'balanced'
        self.info.update(schedule=schedule, workers=10)

    def attempt(self, *args, **kwargs):
        start = getattr(self.rpc, "posts", 0)
        result = super().attempt(*args, **kwargs)
        if isinstance(self.rpc, Batched):
            result['http_posts'] = self.rpc.posts-start
        return result

    def prepare(self, key, v):
        pre = len(v)>2
        if key.endswith('.q_proj'): n=16 if pre else 8
        elif key.endswith(('.k_proj', '.v_proj')): n=8
        elif key.endswith(('.gate_proj', '.up_proj')): n=20 if pre or self.balanced else 16
        elif key.endswith(('.o_proj', '.down_proj')): n=8 if pre else (4 if self.balanced else 3)
        else: n=26
        self.limit=n
        yield from super().prepare(key,v)

    def rpc_features(self, msgs, d):
        if d not in (1024, 256) or (self.balanced and len(msgs) <= 8):
            return super().rpc_features(msgs, d)
        # Parallelize heavy packs, with the same execution order inside each.
        n=min(8, max(1,(len(msgs)+4)//5)) if d==1024 else min(8,max(1,len(msgs)//2))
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
    parser.add_argument('--schedule', choices=['compiled', 'shape', 'balanced'], default='balanced')
    parser.add_argument('--groups', type=int, metavar='1-160', choices=range(1,161), default=12,
                        help='Maximum 64-row groups for the compiled schedule')
    parser.add_argument('--name', required=True)
    parser.add_argument('--batch', action='store_true', help='Batch HTTP transport for shape and balanced')
    parser.add_argument('--stream', action='store_true', help='Compile directly from the checkpoint without a tile cache')
    args = parser.parse_args()
    if args.batch:
        if args.schedule == 'compiled':
            parser.error('Batching requires the shape or balanced schedule')
        os.environ["K2_BATCH"] = "1"
    if args.stream:
        os.environ["K2_STREAM"] = "1"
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
            info.update(setup=clock()-begin, start=block, runs=[], batch=isinstance(node.rpc, Batched))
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
