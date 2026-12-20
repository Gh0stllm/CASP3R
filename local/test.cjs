'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {spawnSync} = require('node:child_process');
const {createChat, sentence35} = require('./engine.cjs');

const ask = createChat();
const first = ask('My name is Demo');
assert.equal(first.route, 6);
first.memory[0] = 'Changed';
assert.equal(ask('What is my name?').answer, 'Your name is Demo.');
assert.equal(createChat()('What is my name?').answer, 'I do not know your name yet.');
assert.equal(ask('What is 12 + 7?').answer, '19');
assert.equal(ask('Repeat that').answer, 'Demo, The last answer was 19.');
assert.deepEqual(ask('Forget my name').memory, ['', '', 0, 0]);
assert.equal(ask('What is gas?').answer, 'Gas measures the work a transaction needs.');
assert.equal(ask('What is Ethereum?').answer,
  'Ethereum is a network that runs smart contracts. A transaction pays gas for the work it asks the network to perform.');
assert.throws(()=>ask('a '.repeat(129)), /128 tokens/);
assert.throws(()=>ask('word'.repeat(4)), /15 characters/);

const cli = spawnSync(process.execPath, ['chat.cjs', '--json'], {
  cwd: __dirname, encoding: 'utf8', input: 'My name is Demo\nWhat is my name?\n'
});
assert.equal(cli.status, 0, cli.stderr);
const lines = cli.stdout.trim().split('\n').map(line => JSON.parse(line));
assert.deepEqual(lines.map(x=>x.route), [6, 7]);
assert.equal(lines[1].answer, 'Your name is Demo.');

const all = [], distinct = new Set();
for(let topic=1; topic<=255; topic++){
  for(let style=0; style<4; style++){
    const first = sentence35(topic, style, 0);
    const second = sentence35(topic, style, 1);
    all.push([first, second]);
    const result = (first+' '+(first===second?'':second)).trim();
    assert(result.length>0);
    distinct.add(result);
  }
}
// Fingerprint the ordered pairs of decoder outputs from the original v35 export.
assert.equal(createHash('sha256').update(JSON.stringify(all)).digest('hex'),
  '9c84c759d2876d60672066c1bcd44187237dee53ac3d912cd1aaa10285bffcd0');
assert.equal(distinct.size, 960);
console.log('v35 CPU tests passed. Checked CLI, memory, arithmetic, 1,020 topic/style pairs and 960 distinct base replies.');
