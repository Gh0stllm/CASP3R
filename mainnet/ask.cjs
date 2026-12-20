'use strict';
// A fresh v36 thread through the public read-only client. No wallet or broadcast.
const fs = require('node:fs/promises');
const path = require('node:path');
const questions = process.argv.slice(2);
if (!questions.length || questions.includes('--help')) {
  console.log('node mainnet/ask.cjs "question" ["follow-up" …]\nPublicNode receives the prompts. Set CASP3R_WEIGHTS to the extracted v35 folder for local pages.');
  process.exit(0);
}
globalThis.ethers = require('ethers');
for (const mod of ['rpc', 'cas-read', 'mainnet', 'weights/reader', 'weights/auto']) {
  require('./' + mod + '.js');
}

const request = globalThis.fetch;
const local = process.env.CASP3R_WEIGHTS;
globalThis.fetch = async (url, opts) => {
  if (url === CasRPC.endpoint) return request(url, opts);
  const match = /^\/weights\/v35\/((?:expert|prior|wide)\/\d+\.pack)$/.exec(url);
  if (!match) throw Error('Unexpected weight path');
  if (local) return new Response(await fs.readFile(path.resolve(local, match[1])));
  return request(new URL(url, 'https://cas.arq.fyi'), {...opts, mode: 'cors'});
};
CasMain.ask(questions).then(({rows, block, hash, to}) => {
  console.log(JSON.stringify({block: Number(block), hash, to, rows}, null, 2));
}).catch(error => {
  console.error(error.message, error.cause?.message || '');
  process.exitCode = 1;
});
