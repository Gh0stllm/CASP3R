"""Combine the unchanged v23 projection ABI with a v25 embedding reader."""
from pathlib import Path
src=Path(__file__).resolve().parent/'src'
g=(src/'Generator.sol').read_text()
g=g[g.index('contract Generator'):g.index('    function dot')]+ '}\n'
g=g.replace('contract Generator','contract Reader').replace('i<198','i==1')
g=g.replace('0x1000000','0x4000000').replace('0x2000000','0x5000000').replace('0x3000000','0x6000000')
m=(src/'Model.sol').read_text()
m=m.replace('contract Model {','contract Hybrid {\n    Reader immutable reader;')
m=m.replace('Dense d, bytes32 runtime) {','''Dense d, bytes32 runtime, Reader r, bytes32 code) {
        require(sha256(address(r).code)==code && address(r).code.length>0);
        reader=r;''')
m=m.replace('dense.embedding(id)','reader.embedding(id)')
assert 'reader.embedding(id)' in m and 'reader=r;' in m
(src/'Reader.sol').write_text('// SPDX-License-Identifier: MIT\npragma solidity 0.8.30;\n'+g)
(src/'Hybrid.sol').write_text(m.replace('interface Vector {','import {Reader} from "./Reader.sol";\n\ninterface Vector {'))
