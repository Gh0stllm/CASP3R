"""Exercise the actual Solidity verifier with one genuine group and a changed tile."""
from replay import tiles, json, evm, here, directory, slot, u, live, artifact


def main():
    spec = json.loads(tiles.manifest.read_text())
    hashes = (directory/'hashes.bin').read_bytes()
    groups, levels = tiles.directory_tree(hashes)
    assert levels[-1][0].hex() == spec['root']
    base, tile, width, _ = next(iter(groups.values()))
    assert base == tile == 0
    proof = b''.join(levels[k][1] for k in range(13))
    art = artifact(here, 'Tiles')
    runtime = art['deployedBytecode']['object']
    original = json.loads((here/'results/layout.json').read_text())['root']
    assert runtime.count('7f'+original) == 1
    runtime = runtime.replace('7f'+original, '7f'+spec['root'])
    selector = bytes.fromhex(next(v for k,v in art['methodIdentifiers'].items() if k.startswith('project(')))
    msg = selector+u(0)+u(width)+u(64)+u(160)+u(192+len(proof))+live.dyn(proof)+live.dyn(bytes(width*16))
    with evm.anvil():
        evm.rpc('anvil_setCode', slot(128), runtime)
        with (directory/'data.bin').open('rb') as f:
            for j in range(width//32):
                code = f.read(int.from_bytes(f.read(2), 'big'))
                evm.rpc('anvil_setCode', slot(0x1000000+j), '0x'+code.hex())
        def call(data):
            raw = evm.rpc('eth_call', dict(to=slot(128), gas=hex(50_000_000), data='0x'+data.hex()), 'latest')
            return bytes.fromhex(raw[2:])
        def reject(data):
            try:
                call(data)
            except RuntimeError as exc:
                assert 'revert' in str(exc).lower()
                return
            raise AssertionError('invalid input accepted')
        valid = call(msg)
        assert valid[96:] == bytes(64*32)
        reject(msg[:-8]+(1<<61).to_bytes(8, 'big'))
        reject(msg[:4]+u(1<<32)+msg[36:])
        # Replace the last tile by code that still returns the correct length
        # and the same zero payload on this input. The proof must still fail.
        target = slot(0x1000000+width//32-1)
        evm.rpc('anvil_setCode', target, '0x6102005ff3')
        reject(msg)
        evm.rpc('anvil_setCode', target, '0x'+code.hex())
        assert call(msg) == valid
        print(spec['root'], 'boundary, index, code substitution and restoration passed')


if __name__ == '__main__':
    main()
