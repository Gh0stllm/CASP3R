"""Pin every weight page and compile it into stateless EVM dot products."""
import json, os, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/'v18'))
import layout
from layout import cache, sha, word, digest, tree

directory = cache/'tiles20'
manifest = here/'results/layout.json'
assert __debug__ and cache.is_absolute() and Path.cwd() == here


def matrices():
    path = cache/'restored.safetensors'
    with path.open('rb') as f:
        meta = json.loads(f.read(int.from_bytes(f.read(8), 'little')))
        start = f.tell()
    for key, v in sorted(meta.items(), key=lambda x: x[1]['data_offsets'][0]):
        if len(v['shape']) == 2 and 'embed_tokens' not in key:
            rows, width = v['shape']
            assert rows % 64 == width % 128 == 0 and v['dtype'] == 'BF16'
            yield key[:-7], start+v['data_offsets'][0], width, rows


def directory_tree(hashes):
    groups, leaves = {}, []
    pos = 0
    for key, _, w, h in matrices():
        groups[key] = (len(leaves), pos, w, h)
        for _ in range(h//64):
            nxt = pos+4*((w+191)//192)
            leaves.append(sha(word((pos << 32) | len(leaves))+word(w)+hashes[32*pos:32*nxt]))
            pos = nxt
    assert len(groups) == 197 and len(leaves) == 8172 and pos == 320640 and len(hashes) == 32*pos
    return groups, tree(leaves)


def checked_plan():
    source = cache/'restored.safetensors'
    assert layout.hashfile(source) == digest
    ix = layout.index()
    orig = tree([d for _, _, _, d in ix])[-1][0].hex()
    assert orig == '6c2230f53bb8d389974e6622f6b61531647e17affdb430d51073e2a3ed8e3f34'
    plan = []
    it = iter(ix)
    with source.open('rb') as f:
        for _, offset, w, h in matrices():
            plan.append(f'{offset} {w} {h}\n')
            f.seek(offset)
            per = 122880//w
            for j in range(0, h, per):
                r = min(h-j, per)
                assert next(it) == (f.tell(), w, r, sha(word(w)+word(r)+sha(f.read(2*w*r))))
    assert next(it, None) is None and len(plan) == 197
    return ''.join(plan), orig


def compiler():
    return (here/os.getenv('CARGO_TARGET_DIR', 'target')).resolve()/'release/k2-tiles'


def build():
    directory.mkdir(exist_ok=True)
    plan, orig = checked_plan()
    (directory/'plan').write_text(plan)
    exe = compiler()
    n, size, peak = map(int, subprocess.check_output([exe]).split())
    hashes = (directory/'hashes.part').read_bytes()
    _, levels = directory_tree(hashes)
    assert (directory/'data.part').stat().st_size == size+2*n
    info = dict(checkpoint=digest, original_root=orig, root=levels[-1][0].hex(),
                weights=sum(w*h for _,_,w,h in matrices()), tile_columns=192, tiles=n, code_bytes=size, max_tile_bytes=peak,
                tile_hashes_sha256=sha(hashes).hex(), groups=8172)
    assert n == 320640 and info["weights"] == 979501056
    path = manifest
    if path.exists():
        assert info == json.loads(path.read_text())
    else:
        path.write_text(json.dumps(info, indent=2)+'\n')
    for name in ('data', 'hashes'):
        (directory/(name+'.part')).replace(directory/(name+'.bin'))
    print(info)


if __name__ == '__main__':
    build()
