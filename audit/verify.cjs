// Read-only. Node 24 with OpenSSL Keccak support. See README.md.
'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),p=require('node:path');
const C=require('node:crypto'),z=require('node:zlib');
const bytes=s=>{A(/^0x(?:[0-9a-f]{2})*$/i.test(s));return Buffer.from(s.slice(2),'hex')};
const hex=b=>'0x'+b.toString('hex'),sha=b=>C.createHash('sha256').update(b).digest('hex');
const data=f=>fs.readFileSync(p.join(__dirname,'data',f));
const k=C.getHashes().includes('keccak-256')?b=>C.hash('keccak-256',b,'buffer'):
 (fn=>b=>Buffer.from(fn(b)))(require('@noble/hashes/sha3.js').keccak_256);
A.equal(hex(k(Buffer.alloc(0))),'0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470');
const pair=(l,r)=>k(Buffer.concat([l,r]));
const base='https://cas.arq.fyi/weights/v35/';
const snapshot=data('manifest.json');
A.equal(sha(snapshot),'eaec6d5ef80f4f1b93df748c6d7712df1c4196f4b50969176b8c3346fdd1a6ac');
const {trees,files}=JSON.parse(snapshot),{tx,receipt}=JSON.parse(data('rainbow.json')),pirate=JSON.parse(data('pirate.json'));
const dictionary=data('dictionary.bin'),winner=data('winner.bin');
const prefix=b=>Buffer.concat([Buffer.of(0),b]);
A.equal(hex(k(prefix(dictionary))),'0x212ecf1520374caab04d204eebd5947cb489411d7807f4e5428c19bb5a9815df');
A.equal(hex(k(prefix(winner))),'0x786341d2a551989f229a574e9a43c1413c353dd50d47713129a8da3e580ac053');
A.equal(tx.hash,'0xb124538500b8c4d3811bbcac036753eb633ef2acb9abbfc64d5ec9d930328c9d');
const expertIds=[1092285,1127947];
const wideIds=[89047,220681,191363,165868,136529,226282,105252,128040];
const priorId=222873;
// These are the observed row indices. Check membership of every supplied witness.
// This check alone makes no claim about the gate that picked the row.
function packet(b,expertID,legacy){
 A.equal(b[0],1);const end=7+b.readUInt16BE(5),words=[];
 let i=7;while(i<end){let n=b[i++];A(n>0&&n<=15);words.push(b.subarray(i,i+n).toString('ascii'));i+=n}
 A.equal(i,end);A.equal(end+2+b.readUInt16BE(end),b.length);
 i=end+2;A.equal(b[i],1);A.equal(b.readUInt16BE(i+1),b.length-i-743);i+=3;
 function check(name,id,len){
  const t=trees[name];A(id>=0&&id<t.rows);
  let node=k(b.subarray(i,i+len));i+=len;
  for(let level=0;level<t.height;level++){
   const sib=b.subarray(i,i+32);i+=32;A.equal(sib.length,32);
   node=(id&1)?pair(sib,node):pair(node,sib);id>>=1;
  }
  A.equal(hex(node),t.root);
 }
 check('expert',expertID,68);
 if(legacy){
  for(const id of wideIds)check('wide',id,64);
  check('prior',priorId,1+17*b[i]);
 }
 A.equal(i,b.length);console.log('Packet',words.join(' '),'| verified paths',legacy?10:1);
}
const input=bytes(tx.input);
A.equal(hex(input.subarray(0,4)),'0x888e1194');A.equal(input.readUInt32BE(32),32);
A.equal(input.length,6916);A.equal(+receipt.gasUsed,1102320);A.equal(+receipt.status,1);
packet(input.subarray(68,68+input.readUInt32BE(64)),expertIds[0],true);
packet(bytes(pirate.data),expertIds[1],false);
const {keys,tokens,text}=require('./decoder.cjs')(winner,dictionary,input,k);
A.deepEqual(keys,['rainbows','#']);A.equal(tokens.length,30);
console.log('Recomputed the same token IDs with all 128 hint values and with no hint contribution.');
const chunks=tokens.map(i=>dictionary.subarray(dictionary.readUInt16BE(i*2),dictionary.readUInt16BE(i*2+2)));
A(Buffer.concat(chunks).equals(text));
A.equal(text.length,491);A.equal(receipt.logs.length,4);
for(const [i,l] of receipt.logs.entries()){
 const v=bytes(l.data).subarray(i===3?1:0);
 A.equal(v.readUInt16BE(0),text.length);A(v.subarray(2).equals(text));
}
console.log('30 fragments match all 491 answer bytes in four logs.');
console.log('Pirate simulation at',+pirate.block,JSON.stringify(pirate.rows[0].answer));
if(process.argv.includes('--fragments'))console.table(chunks.map((b,i)=>({id:tokens[i],text:b.toString()})));
async function web(name){
 A(/^(?:manifest\.json|(?:expert|wide|prior)\/[0-9]+\.pack|(?:model\/)?[A-Za-z0-9-]+\.bin)$/.test(name));
 for(let i=0;;i++){
  try{
   const r=await fetch(base+name,{redirect:'error',signal:AbortSignal.timeout(30000)});
   if(!r.ok)throw Error(name+' HTTP '+r.status);return Buffer.from(await r.arrayBuffer())
  }catch(e){if(i>=2)throw e;await new Promise(r=>setTimeout(r,1000*2**i))}
 }
}
function checked(name,body){
 const f=files[name];A.equal(body.length,f.bytes,name);A.equal(sha(body),f.sha256,name);
 if(f.runtimeKeccak256)A.equal(hex(k(prefix(body))),f.runtimeKeccak256,name);
 return body
}
async function all(folder){
 const read=folder?async name=>fs.readFileSync(p.join(folder,name)):web;
 A((await read('manifest.json')).equals(snapshot),'manifest version mismatch');
 const pad=[k(Buffer.of(0))];for(let i=0;i<21;i++)pad.push(pair(pad[i],pad[i]));
 const up=v=>Array.from({length:v.length/2},(_,i)=>pair(v[2*i],v[2*i+1]));
 let bytesRead=0,checkedFiles=0;
 async function visit(name){const d=checked(name,await read(name));bytesRead+=d.length;checkedFiles++;return d}
 async function loop(n,fn){
  for(let i=0;i<n;i+=4)await Promise.all(Array.from({length:Math.min(n-i,4)},(_,j)=>fn(i+j)));
 }
 for(const [name,t] of Object.entries(trees)){
  const span=2**t.bits,skip=32*(t.height-t.bits),tops=[],headers=[];let rawSize=0;
  A.equal(Math.ceil(t.rows/span),t.pages);
  await loop(t.pages,async i=>{
   const pack=await visit(name+'/'+i+'.pack');
   headers[i]=Buffer.from(pack.subarray(0,skip));
   const b=z.gunzipSync(pack.subarray(skip),{maxOutputLength:600000});rawSize+=b.length;
   const n=Math.min(span,t.rows-i*span);
   let a=[],at=0;
   for(let j=0;j<n;j++){
    const width=name==='expert'?68:name==='wide'?64:1+17*b[at];
    A(width<=2313&&at+width<=b.length);a.push(k(b.subarray(at,at+width)));at+=width;
   }
   A.equal(at,b.length);while(a.length<span)a.push(pad[0]);
   while(a.length>1)a=up(a);tops[i]=a[0];
  });
  A.equal(rawSize,t.rawBytes);
  while(tops.length<2**(t.height-t.bits))tops.push(pad[t.bits]);
  // Build from all the row hashes before looking at any supplied proof.
  const levels=[tops];while(levels.at(-1).length>1)levels.push(up(levels.at(-1)));
  const root=hex(levels.at(-1)[0]);A.equal(root,t.root);
  for(let i=0;i<headers.length;i++){
   const expected=Buffer.concat(levels.slice(0,-1).map((l,j)=>l[(i>>j)^1]));
   A(headers[i].equals(expected),'bad sibling header '+name+'/'+i);
  }
  console.log(name,t.rows,'rows',t.pages,'pages',root);
 }
 const other=Object.keys(files).filter(n=>n.endsWith('.bin'));
 await loop(other.length,i=>visit(other[i]));
 A.equal(checkedFiles,Object.keys(files).length);console.log('All checks passed',checkedFiles,'files',bytesRead,'bytes');
}
async function chain(){
 let id=0;
 async function rpc(method,...params){
  const n=++id;
  const r=await fetch(process.env.ETH_RPC||'https://ethereum-rpc.publicnode.com',{method:'POST',redirect:'error',
   headers:{'Content-Type':'application/json'},body:JSON.stringify({jsonrpc:'2.0',id:n,method,params}),signal:AbortSignal.timeout(35000)});
  A(r.ok);const v=await r.json();A.equal(v.id,n);if(v.error)throw Error(method+' '+v.error.message);
  A(v.result!=null,method);return v.result
 }
 A.equal(await rpc('eth_chainId'),'0x1');
 const t=await rpc('eth_getTransactionByHash',tx.hash),r=await rpc('eth_getTransactionReceipt',tx.hash);
 for(const [key,v] of Object.entries(tx))A.equal(t[key].toLowerCase(),v.toLowerCase(),key);
 A.equal(r.transactionHash,tx.hash);A.equal(r.blockHash,t.blockHash);
 A.equal((await rpc('eth_getBlockByNumber',t.blockNumber,false)).hash,t.blockHash);
 A.equal(+r.gasUsed,+receipt.gasUsed);A.equal(+r.status,1);
 A.deepEqual(r.logs.map(l=>({address:l.address.toLowerCase(),data:l.data})),receipt.logs);
 const code=async addr=>bytes(await rpc('eth_getCode',addr,'latest'));
 A((await code('0x43494e93ae34aa055a94d5796d01a6b95601fccb')).equals(prefix(dictionary)));
 A((await code('0x2b5fdd3f810b72a4e5dd84c7ba02543b08815578')).equals(prefix(winner)));
 const v25=await code('0x6249379928be0dfc6f8be66de8918889c633b835');
 A.equal(hex(k(v25)),'0x206710639ce8190267e2802d1697eff617394ac5a83d12f8f576ecd3532dccd6');
 A(v25.includes(bytes(trees.expert.root)));
 for(const [key,selector] of [['wide','0x1303a484'],['prior','0x0c0eb383']]){
  A.equal(await rpc('eth_call',{to:'0xee088488d1e8f5ea5a6386ab0104a880b6ce40c1',data:selector},'latest'),trees[key].root)
 }
 console.log('Ethereum transaction, receipt, dictionary, decoder and three root commitments matched.');
 A.equal(hex(k(await code(pirate.to))),pirate.implementationCodeHash);
 const block=process.argv.includes('--historical')?pirate.block:await rpc('eth_blockNumber');
 const before=await rpc('eth_getBlockByNumber',block,false);
 if(block===pirate.block)A.equal(before.hash,pirate.hash);
 const b=bytes(await rpc('eth_call',{from:pirate.from,to:pirate.to,data:pirate.data},block));
 A.equal((await rpc('eth_getBlockByNumber',block,false)).hash,before.hash);
 A.equal(b.readUInt16BE(1),b.length-3);
 console.log('Live read-only replay at',+block,'route',b[0],b.subarray(3).toString());
 A.equal(b[0],pirate.rows[0].route);A.equal(b.subarray(3).toString(),pirate.rows[0].answer);
}
(async()=>{
 const i=process.argv.indexOf('--all');
 if(i>=0){const dir=process.argv[i+1];await all(dir&&!dir.startsWith('--')?dir:null)}
 if(process.argv.includes('--chain'))await chain();
})().catch(e=>{console.error(e.message);process.exitCode=1});
