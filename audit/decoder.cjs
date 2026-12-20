// Independent integer reference for Ultra22.parse, hidden, head and decode.
// Only the paid prompt's text path. No routing, opcode execution or arithmetic.
// The 128 hint values are hypothetical interventions on bank.predict's output.
'use strict';
const assert=require('node:assert/strict');
module.exports=function ablate(winner,dictionary,input,k){
 const packet=input.subarray(68,68+input.readUInt32BE(64));
 const words=[];
 for(let j=7,end=7+packet.readUInt16BE(5);j<end;){
  const len=packet[j++];words.push(packet.subarray(j,j+len).toString('ascii'));j+=len;
 }
 const words64=off=>winner.readBigUInt64BE(off);
 const words128=off=>(words64(off)<<64n)|words64(off+8);
 const bits=n=>n.toString(2).split('1').length-1;
 const bit=(n,i)=>Number((n>>BigInt(i))&1n);
 const vector=test=>{let x=0n;for(let i=0;i<64;i++)if(test(i))x|=1n<<BigInt(i);return x};
 const paired=x=>(x<<64n)|(x^0xffffffffffffffffn);
 const lexicon=new Map();
 for(let i=0;i<177;i++)lexicon.set(words64(16*i),words64(16*i+8));
 const keys=[],rows=[];
 for(const word of words){
  const key=/^\d+$/.test(word)?'#':word.toLowerCase();
  if(!/^[a-z]+$|^[#%*+\/-]$/.test(key))continue;
  const hash=k(Buffer.from(key)).readBigUInt64BE(0);
  if(lexicon.has(hash)){keys.push(key);rows.push(lexicon.get(hash))}
 }
 assert(rows.length>0&&rows.length<=32);
 const query=words64(177*16),H=177*16+8,R=H+1024,P=R+1024,S=P+320*8,O=S+160*8;
 assert.equal(winner.length,O+330*16);
 const weights=rows.map(x=>bits(x^query)<=32?3:1);
 const tally=(i,n)=>rows.slice(0,n).reduce((sum,x,j)=>sum+weights[j]*(2*bit(x,i)-1),0);
 const first=paired(vector(i=>tally(i,Math.ceil(rows.length/2))>=0));
 function run(hint){
  const context=vector(i=>4*tally(i,rows.length)+64-bits(first^words128(R+16*i))+
    (hint===null?0:4*bit(words64(H+8*hint),i)-2)>=0);
  let previous=0;const tokens=[];
  for(let step=0;step<160;step++){
   const a=words64(P+8*previous),b=words64(S+8*step);
   const h=paired((a&b)|((a|b)&context));
   function closest(offset,n){
    let best=129,id=0;
    for(let j=0;j<n;j++){
     const distance=bits(h^words128(offset+16*j));
     if(distance<best){id=j;best=distance}
    }
    return id;
   }
   const coarse=closest(O,10);
   previous=32*coarse+closest(O+16*(10+32*coarse),32);
   if(!previous)return tokens;
   assert(previous>23);tokens.push(previous);
  }
  throw Error('No EOS in 160 steps');
 }
 const tokens=run(null);
 for(let hint=0;hint<128;hint++)assert.deepEqual(run(hint),tokens);
 const text=Buffer.concat(tokens.map(id=>dictionary.subarray(dictionary.readUInt16BE(id*2),dictionary.readUInt16BE(id*2+2))));
 return {keys,tokens,text};
};
