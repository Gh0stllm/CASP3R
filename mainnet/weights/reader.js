// Static transport. Reads public model pages only. No prompts or wallet access.
(function(root){
'use strict';
const E=root.ethers,config={"expert":{"rows":1141186,"bits":11,"height":21,"root":"0x3c1921e3860abff1d44cd62d36bf729196155a4c3dbe8d082528e53f1f38c067","pages":558,"rawBytes":77600648,"packedBytes":56411253},"wide":{"rows":262144,"bits":10,"height":18,"root":"0x7e969eaab78656a65a60614038ff0d5780d308151f6d9692a8d48201140ad016","pages":256,"rawBytes":16777216,"packedBytes":8355931},"prior":{"rows":1141186,"bits":11,"height":21,"root":"0x2bf7d1abe6e683f486f989c3fac0d42a7212ecf6e2338b5f3ea2ba2f85c57480","pages":558,"rawBytes":289901027,"packedBytes":242768417}},cache=new Map();
function valid(v){if(!v)throw Error('Weight verification failed')}
const hash=x=>E.getBytes(E.keccak256(x));
function join(...parts){
 const out=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));let off=0;
 for(const part of parts){out.set(part,off);off+=part.length}
 return out
}
async function bytes(stream,limit){
 const reader=stream.getReader(),parts=[];let n=0;
 for(;;){const x=await reader.read();if(x.done)break;n+=x.value.length;
 if(n>limit){await reader.cancel();throw Error('Weight page exceeds limit')}parts.push(x.value)}
 return join(...parts)
}
async function load(name,i){
 const t=config[name],span=1<<t.bits,count=Math.min(span,t.rows-i*span),len=(t.height-t.bits)*32;
 const r=await fetch('/weights/v35/'+name+'/'+i+'.pack',{mode:'same-origin',credentials:'omit',redirect:'error',signal:AbortSignal.timeout(18000)});
 valid(r.ok);const p=await bytes(r.body,1200000);valid(p.length>len);
 const raw=await bytes(new Blob([p.subarray(len)]).stream().pipeThrough(new DecompressionStream('gzip')),600000);
 const rows=[],empty=hash(Uint8Array.of(0));let off=0;
 for(let k=0;k<count;k++){
  const width=name==='expert'?68:name==='wide'?64:1+17*raw[off];
  valid(width<=2313&&off+width<=raw.length);rows.push(raw.subarray(off,off+width));off+=width
 }
 valid(off===raw.length);
 const layers=[rows.map(hash)];while(layers[0].length<span)layers[0].push(empty);
 for(let j=0;j<t.bits;j++){
  const prev=layers[j],next=[];
  for(let k=0;k<prev.length;k+=2)next.push(hash(join(prev[k],prev[k+1])));
  layers.push(next)
 }
 const branch=p.slice(0,len);let node=layers[t.bits][0];
 for(let j=0;j<len;j+=32){
  const sib=branch.subarray(j,j+32);
  node=hash((i>>(j/32))&1?join(sib,node):join(node,sib))
 }
 valid(E.hexlify(node)===t.root);
 return k=>join(rows[k],...layers.slice(0,t.bits).map((layer,j)=>layer[(k>>j)^1]),branch)
}
async function proof(name,id){
 valid(Object.hasOwn(config,name)&&Number.isInteger(id)&&id>=0&&id<config[name].rows);
 const bits=config[name].bits,i=id>>bits,key=name+'/'+i;
 if(!cache.has(key)){
  if(cache.size>=20)cache.delete(cache.keys().next().value);
  cache.set(key,load(name,i).catch(e=>{cache.delete(key);throw e}))
 }
 return (await cache.get(key))(id&((1<<bits)-1))
}
root.CasWeights=Object.freeze({proof,root:name=>config[name].root});
})(globalThis);
