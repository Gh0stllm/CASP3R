// Rebuild the core contract creation bytecode offline with Solidity 0.8.30.
// From the published project root, install the compiler and wrapper dependency once:
//   npm install --no-save --ignore-scripts solc@0.8.30 @openzeppelin/contracts@5.4.0
//   node tools/verify-contracts.cjs
// Use --model-only to omit FirstLight and its OpenZeppelin dependency.
// This checks compiler output before ABI arguments. Only Chat36 also checks the
// complete creation input, including the immutable v36 data page. This does not
// submit transactions, call a node, or check runtime state or later extensions.
'use strict';
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const root = path.join(__dirname, '..');
const solc = require('solc/soljson.js');
const version = solc.cwrap('solidity_version', 'string', [])();
assert.match(version, /^0\.8\.30\+commit\.73712a01\b/);
const compile = solc.cwrap('solidity_compile', 'string', ['string', 'number', 'number']);
const sha = bytes => createHash('sha256').update(bytes).digest('hex');

// Contract, optimizer runs, creation byte length and SHA-256 of the release binary.
// The first six use the Ethereum v35 deployment artifacts. Chat36 and FirstLight
// use their respective release binaries. Source basenames affect Solidity metadata.
const records = [
  ['Fast17', 150, 6060, 'd811d4be142b1f17655fc0449c26cc47cdaa3868c87d0ea3bdc7eee0110ca4cc'],
  ['Ultra22', 150, 18533, 'bfade9aa1b8b9031bb9cd9c12f51cb2a74025b4246c5acf7fb5075db181bab95'],
  ['Ultra25', 150, 8162, '0ceed5502bea77ba36e18a129ac74f098d879ab840e2beb04172e3fa674f2167'],
  ['UltraSeries', 150, 7515, 'aed99ccba40ee3258c3a8aec41ba27aefc3ebc4cf0a2c8707f4509a01695ab1e'],
  ['Reason32', 200, 2518, 'db72badd70661d7b2f42395f39aeec1fcc69e67141adf88bddd5d934a9793c1f'],
  ['Chat35', 200, 11816, '3e0da52eceb66b505f8ea1e7ebcbbf5a93e0c4d2a3cb4bd637638c4b17638929'],
  ['Chat36', 200, 16466, '72b8b05b6cad4af753e27cd43cbe6d2d421592967ce5bd756ccd3e030cf78244'],
  ['FirstLight', 1, 11002, '7fd2e41bf955e0ed455327700f1b326a206e5cbbf6cbcfbab73bd5742d7bd7a7'],
];

function sourcesFor(name, filename) {
  const sources = Object.create(null);
  const content = fs.readFileSync(path.join(root, 'contracts', name + '.sol'), 'utf8');
  sources[filename] = { content };
  if (name !== 'FirstLight') return sources;
  assert.equal(require('@openzeppelin/contracts/package.json').version, '5.4.0');
  // Resolve the wrapper's transitive imports locally. No remote source fetching.
  function dependencies(unit) {
    for (const m of sources[unit].content.matchAll(/^\s*import\s+[^;]*?["']([^"']+)["']\s*;/gm)) {
      const key = path.posix.normalize(path.posix.join(m[1].startsWith('.') ? path.posix.dirname(unit) : '', m[1]));
      assert(key.startsWith('@openzeppelin/contracts/') && key.endsWith('.sol'));
      if (sources[key]) continue;
      sources[key] = { content: fs.readFileSync(require.resolve(key), 'utf8') };
      dependencies(key);
    }
  }
  dependencies(filename);
  return sources;
}
function word(n) {
  const b = Buffer.alloc(32);
  b.writeUInt32BE(n, 28);
  return b;
}
function verify([name, runs, size, digest]) {
  const wrapper = name === 'FirstLight';
  const filename = (wrapper ? 'contracts/' : '') + name + '.sol';
  const settings = {
    viaIR: true, optimizer: { enabled: true, runs }, evmVersion: 'cancun',
    outputSelection: { '*': { '*': ['evm.bytecode.object'] } }
  };
  if (wrapper) settings.metadata = { bytecodeHash: 'none' };
  const input = { language: 'Solidity', sources: sourcesFor(name, filename), settings };
  const output = JSON.parse(compile(JSON.stringify(input), 0, 0));
  const errors = (output.errors || []).filter(e => e.severity === 'error');
  if (errors.length) throw Error(errors.map(e => e.formattedMessage).join('\n'));
  const code = Buffer.from(output.contracts[filename][name].evm.bytecode.object, 'hex');
  assert.equal(code.length, size, name + ' creation length mismatch');
  assert.equal(sha(code), digest, name + ' creation digest mismatch');
  console.log(name, code.length, digest);
  if (name === 'Chat36') {
    const page = fs.readFileSync(path.join(root, 'extensions/v36/page.bin'));
    const init = Buffer.concat([code, word(32), word(page.length), page, Buffer.alloc((-page.length) & 31)]);
    assert.equal(init.length, 40050);
    assert.equal(sha(init), '8823a16133d677c2531eaab9f09bdab6dafa547a81f6eaf283cb18c7f293a3a3');
    console.log('Chat36 including constructor input', init.length, sha(init));
  }
}
const args = process.argv.slice(2);
assert(!args.length || (args.length === 1 && args[0] === '--model-only'), 'Expected no arguments or --model-only');
const targets = args.length ? records.slice(0, -1) : records;
console.log('Solidity', version);
for (const record of targets) verify(record);
console.log('Matched', targets.length, 'creation binaries and the Chat36 initialization payload.');
