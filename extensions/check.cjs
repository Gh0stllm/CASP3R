'use strict';
// Offline. Rebuild the v36 page and v42 lookup table with Node.js.
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path'),crypto=require('node:crypto');
const release=require('./release.json'),{rows,table}=require('./v36/topics.json');
const keccak=crypto.getHashes().includes('keccak-256')?b=>crypto.hash('keccak-256',b,'buffer'):
 (fn=>b=>Buffer.from(fn(b)))(require('@noble/hashes/sha3.js').keccak_256);
const hash=b=>'0x'+keccak(b).toString('hex');
const read=f=>fs.readFileSync(path.join(__dirname,f));
assert.equal(rows.length,56);assert.equal(Object.keys(table).length,381);
const words=Buffer.alloc(503*32);
for(const [word,[flags,weights]] of Object.entries(table)){
 const key=Buffer.alloc(32);key.fill(32,16);key[16]=word.length;key.write(word,17);
 let bucket=Number(BigInt(hash(key))%503n);
 while(words[32*bucket+1])bucket=(bucket+1)%503;
 let offset=32*bucket;key.copy(words,offset,16);words[offset+16]=flags;
 assert(weights.length<=7);
 for(const [weight,id] of weights){words[offset+17]=id;words[offset+18]=weight;offset+=2}
}
const header=Buffer.alloc(rows.length*6);
let offset=1+header.length+words.length;
const chunks=rows.flatMap(([,subject,verb,detail],i)=>{
 const a=Buffer.from(subject+' '+verb),b=Buffer.from(detail);
 header.writeUInt16BE(offset,i*6);header.writeUInt16BE(a.length,i*6+2);header.writeUInt16BE(b.length,i*6+4);
 offset+=a.length+b.length;return [a,b]
});
const page=Buffer.concat([header,words,...chunks]);
assert(read('v36/page.bin').equals(page));
assert.equal(hash(Buffer.concat([Buffer.of(0),page])),release.v36.pageHash);
console.log('v36 verified',rows.length,'topics,',Object.keys(table).length,'terms,',page.length,'bytes');
const {topic,ethereum}=require('./v42/topic.cjs');
const records=ethereum.topics;
assert.equal(records.length,150);
const pointers=Buffer.alloc((records.length+1)*2);
let at=pointers.length;
const parts=records.map(({name,fact,example},i)=>{
 const body=Buffer.concat([Buffer.of(Buffer.byteLength(name),Buffer.byteLength(fact)),Buffer.from(name+fact+example)]);
 pointers.writeUInt16BE(at,i*2);at+=body.length;return body;
});
pointers.writeUInt16BE(at,2*records.length);
const book=Buffer.concat([pointers,...parts]);
assert.equal(hash(book),release.ethereumTableHash);
assert.equal(topic('Who is Satoshi?'),'Bitcoin');
assert.equal(require('./v42/parse.cjs').detect('2 + 2').kind,1);
for(let a=1;a<=150;a++) for(let b=0;b<=150;b++){
 if(a!==b)assert.deepEqual(ethereum.match(ethereum.question(a,b)),[a,b]);
}
console.log('v42 verified',book.length,'bytes and 22,500 single and ordered-pair question mappings');
