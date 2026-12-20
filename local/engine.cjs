'use strict';
// CPU reference for the v35 JavaScript export. The CLI does not access an RPC.
const specialists = require('./checkpoint/specialists.json');
const {model, w, stopWords, weights, vocab} = specialists;
const stop = new Set(stopWords);
const old = {};
const M = require('./checkpoint/dialogue.json');
const {voice34, index34, words, catalog} = require('./checkpoint/routing.json');
const N35 = {words, catalog, net: require('./checkpoint/graph.json')};

const lower=x=>x.toLowerCase(), cap=x=>/^[A-Z]/.test(x);
function parse(q){
 if(/[^a-zA-Z\s.,!?;:'\-]/.test(q))throw Error("Use English words and punctuation.")
 let a=[],b=[],n=0;
 for(let t of [...(q.match(/[a-zA-Z]+|[.?!;]/g)||[]),'.']){
 if('.?!;'.includes(t)){if(b.length){a.push([t==='?',b]);b=[]}}
 else{if(t.length>15)throw Error('A word is longer than 15 letters.');b.push(t[0]+lower(t.slice(1)));n++}}
 if(n>128||a.length<2||a.length>16||a.filter(x=>x[0]).length!==1||a.some(x=>x[1].length>32))throw Error('Use one question and 1–15 facts, with up to 32 words per sentence and 128 overall.')
 return a
}
function reading(a){
 let data=a.map(([t,b])=>{let u=b.filter(x=>!stop.has(lower(x)));return [t,u.filter(cap),u.filter(x=>!cap(x))]});
 if(data.some(([q,n])=>n.length!==(q?1:2)))return [];
 let [,seed,v]=data.find(r=>r[0]), used=new Set(),p=seed.slice();
 for(let step=0;step<15;step++){
 let best=0,next=null,slot=-1;
 data.forEach(([flag,pair,f],j)=>{
 if(flag)return;
 for(let i=0;i<2;i++){
 let s=p[p.length-1],x=pair[i],y=pair[1-i];
 let score=w[0]+w[1]*(s===x)+w[2]*f.some(x=>v.includes(x))+w[3]*used.has(j)+w[4]*(s===y);
 if(score===best)next=null;
 if(score>best){next=y;best=score;slot=j}
 }});
 if(!next)break;used.add(slot);p.push(next)
 }
 return p
}
function compare(a){
 let data=a.map(([q,b])=>{
 let v=Array(26).fill(0),n=[];
 for(let s of b){
 let t=lower(s);if(model.block.includes(t))return [q,-1,[]];
 let row=Object.prototype.hasOwnProperty.call(model.table,t)?model.table[t]:null;
 if(!row){if(cap(s))n.push(s);continue}
 for(let i=0;i<26;i++)v[i]+=row[0][i]+row[1][i]
 }
 let m=Math.max(...v);return [q,m>0&&v.indexOf(m)===v.lastIndexOf(m)?v.indexOf(m):-1,n]
 });
 if(data.some(([q,k,n])=>k<0||!(n.length===2||q&&!n.length)))return [];
 let [,key,query]=data.find(v=>v[0]),adj=new Map();
 for(let [flag,k,p] of data){
 if(flag||(key^k)>1)continue;
 let [x,y]=(key^k)?p:[p[1],p[0]];
 if(!adj.has(x))adj.set(x,new Set());if(!adj.has(y))adj.set(y,new Set());adj.get(x).add(y)
 }
 const n=[...adj.keys()],r=x=>adj.get(x)||new Set();
 for(let k of n)for(let x of n)if(r(x).has(k))for(let y of r(k))r(x).add(y);
 if(!n.length||n.some(x=>r(x).has(x)))return [];
 if(query.length){
 let [y,x]=query;
 if(key<2)return [];
 if(r(x).has(y))return ['yes'];if(key<22&&r(y).has(x))return ['no'];return []
 }
 if(n.filter(x=>!r(x).size).length!==1)return [];
 n.sort((x,y)=>r(y).size-r(x).size);
 return n.every((x,i)=>i===0||r(n[i-1]).has(x))?n:n.slice(-1)
}


function generate(text){
 const clauses=text.trim().replace(/\.$/,'').split('.').map(x=>x.trim().split(/\s+/))
 if(clauses.length>32||clauses.some(c=>c.length!==5||c.some(w=>!/^[a-zA-Z]{1,8}$/.test(w))))throw Error('Check the five-word format and word length. Use a period between sentences.')
 const lex=x=>vocab.indexOf(x)+1, ask=clauses[0], state=[], scores=[]
 for(let t=0;t<17;t++){
  let best=0,next='',runner=0
  for(const c of clauses)for(const side of [0,1]){
    const xx=[side,2+lex(c[1]),15+lex(c[3]),28+lex(ask[3]),41+Number(c[2]===ask[2]),43+Number(c.every((w,i)=>w===ask[i])),45+Number(c[4-4*side]===state[t-1]),47+Number(t===0)]
    let v=0
    for(let i=0;i<32;i++){let h=0;for(const f of xx)h+=weights[32*f+i];v+=Math.sign(h)}
    if(v>best){runner=best;best=v;next=c[side*4]}else runner=Math.max(v,runner)
  }
  scores.push([t+1,next||'Stop',best,runner])
  if(!next)break
  state.push(next)
 }
 return {state,scores}
}

const dict=new Map(M.keys.map((w,i)=>[w,i+1]));
for(const [name, net] of Object.entries(specialists.old)){
 const {keys, rows, b}=net;
 const ix=new Map(keys.map((w,i)=>[w,i+1]));
 old[name]={keys,rows,ix,v:Int8Array.from(atob(b),x=>x.charCodeAt(0))};
}
const toks=q=>q.match(/[A-Za-z]+|[0-9]+|[+*%/\-]|[.?!;]/g)||[];
function classify(a){
 let t=a.slice(0,48),f=t.filter(w=>!['?','!',';'].includes(w)).map(w=>/^\d/.test(w)?'#':w.toLowerCase());
 f=f.concat(t.slice(1).filter(w=>/^[A-Z]./.test(w)).slice(0,8).map(()=>'@'));
 let z=Array(22).fill(0);
 for(let w of f)for(let row of M.router[dict.get(w)||0])for(let i=0;i<22;i++)z[i]+=row[i];
 let hi=Math.max(...z);return hi>0?z.indexOf(hi):0
}
function words33(y,n,val){
 let b=0,p=0,arr=[];
 for(let step=0;step<18;step++){
   let intro=!!n&&![6,7,21,22].includes(y)&&!b;
   let v=M.vocab.map(()=>0);
   for(let j of [intro?1:y,intro?33:32,34+p,162+b])for(let row of M.decoder[j])for(let i=0;i<v.length;i++)v[i]+=row[i];
   b=p;p=v.indexOf(Math.max(...v));if(!p)break;
   let token=M.vocab[p];arr.push(token==='@'?n:token==='$'?val:token)
 }
 return arr.join(' ').replace(/ ([,.?])/g,'$1')
}
function op(k,ns){
 let [a,b,c]=ns;if(ns.some(n=>n>1e6)||([4,5,15,16].includes(k)&&!b)||(k===23&&ns[3]!==1))return '';
 let v=[a+b,a-b,b-a,a*b,Math.floor(a/b),a%b,a*b-c,a+b-c,a-b+c,(a+b)*c,a*b+c,(a-b)*c,a+b,a-b,a*b,Math.floor(a/b),a%b,a+b+c,Math.max(...ns),Math.min(...ns),Math.abs(a-b),a*b+c,(a+b)*c,b,Math.max(...ns),Math.min(...ns),[...ns].sort((x,y)=>x-y)[1],Math.max(...ns)-Math.min(...ns),a*b,60*a+b,1000*a+b,2*(a+b),a+b+c][k];
 return Number.isFinite(v)?String(v):''
}
function legacy33(t){
 let a=t.map(x=>x.toLowerCase()).filter(w=>!['.','?','!',';'].includes(w)),ns=a.filter(x=>/^\d/.test(x)).map(Number);
 let kind=ns.length>=2&&ns.length<=4?'num':a.slice(0,24).some(x=>/^(square|cube)(s|d)?$/.test(x))&&a.slice(0,24).some(x=>/^(python|code|function|comprehension)$/.test(x))?'code':ns.length===0?'open':'';
 if(!kind||kind==="open"||t.join(' ').length>250)return '';
 let {ix,v,keys,rows}=old[kind],h=new Int32Array(32),n=0;
 for(let w of a.slice(0,24)){
   if(/^\d/.test(w)){w='#';n++}else if(kind==='num'&&!['print','python'].includes(w))w=String(n)+w;
   let j=ix.get(w)||0;for(let i=0;i<32;i++)h[i]+=v[j*32+i]
 }
 let logits=Array.from({length:rows},(_,j)=>{let s=0;for(let i=0;i<32;i++)s+=(h[i]>=0?1:-1)*v[(keys.length+1+j)*32+i];return s});
 if(kind==='num'){
  let sizes=[2,2,2,2,2,2,3,3,3,3,3,3,2,2,2,2,2,3,3,3,3,3,3,4,3,3,3,3,2,2,2,2,3];
  logits=logits.map((s,i)=>sizes[i]===ns.length?s:-200)
 }
 let top=Math.max(...logits),y=logits.indexOf(top),gap=top-logits.slice().sort((a,b)=>b-a)[1];
 if(kind==='num')return top>=4?op(y,ns):'';
 if(kind==='code')return y<10&&top>=4?'def transform(xs):\n    return [x**'+(2+y%2)+' for x in xs'+['',' if x % 2 == 0',' if x % 2 != 0',' if x > 0',' if x < 0'][y>>1]+']':'';
 return ''
}
function respond(q,mem){
 const a=toks(q);let y=classify(a),label=y,answer='',path=[];
 let [nick,last,topic]=mem;
 if(y===1){
   answer=legacy33(a);
   if(!answer)label=31;else if(answer.length<=15)last=answer
 }else if(y>=2&&y<=4){
    try{
      path=y===2?compare(parse(q)):y===3?reading(parse(q)):generate(q).state;
      if(path.length>(y===2?0:1))answer=path[path.length-1]
    }catch{}
    if(!answer)label=31;else last=answer
 }else if(y===6)nick=a.slice().reverse().find(w=>/^[A-Za-z]/.test(w))||'';
 else if(y===7&&!nick)label=22;
 else if(y===10){answer=last;if(!last)label=23}
 else if(y===12&&topic)label=topic+11;
 else if(y>=13&&y<=19)topic=y;
 else if(y===21){last=nick='';topic=0}
 return {route:y,answer:label===1?answer:words33(label,nick,answer),memory:[nick,last,topic],path}
}

function topic34(q){
 const a=toks(q);
 if(a.length>24||a.some((w,i)=>'.;!?'.includes(w)&&i+1<a.length&&!'.;!?'.includes(a[i+1])))return 0;
 if(a.some(w=>['+','*','%','/'].includes(w))||(a.includes('-')&&a.filter(w=>/^\d+$/.test(w)).length>1))return 0;
 let h=0n,anchor=0,ex=0,ids=[];
 for(let w of a){
  if('.;?!-'.includes(w))continue;
  let u=index34.words[w.toLowerCase()]||0,id=u&1023;
  if(id===1023)continue;
  ids.push(id);h=(h*1024n+BigInt(id))&((1n<<128n)-1n);ex=(u>>>10)&63;
  anchor=Math.max(anchor,(u>>>16)&2047);
  for(let j=2;j<=4;j++)if(ids.length>=j&&((u>>>(25+j))&1))anchor=Math.max(anchor,(index34.phrases[h%(1024n**BigInt(j))]||0)>>>6)
 }
 if(anchor===1024)return 512;if(!ids.length)return 0;
 if(ids.length>1)ex=ids.length<=12?(index34.phrases[h]||0)&63:0;
 if(ex)return ex-1;
 if(anchor)return anchor%32;
 const scores=Array(32).fill(0);
 for(let i of ids)for(let row of (voice34[i]||voice34[0]))for(let j=0;j<32;j++)scores[j]+=row[j];
 let top=Math.max(...scores);return top>=2&&scores.lastIndexOf(top)===scores.indexOf(top)?256+scores.indexOf(top):0
}
function wider35(a){
 const z=new Array(256).fill(0);
 for(const x of a.slice(0,24))for(const [i,v]of (Object.prototype.hasOwnProperty.call(N35.words,x.toLowerCase())?N35.words[x.toLowerCase()]:[]))z[i]+=v
 const best=Math.max(...z);return best>=14?z.indexOf(best):0;
}
function sentence35(m,s,ph){
 const net=N35.net[m],style=N35.catalog[m-1][3][ph][s];
 if(style===4)return '';
 let v=1+ph,p=0,a=[];
 for(let i=0;i<22;i++){
   const [,next,scores]=net[v];
   if(!next.length)break;
   let k=0;
   if(next.length>1){
     const logits=next.map((_,j)=>scores[4*style+j]+scores[16+4*(p%8)+j]);
     k=logits.indexOf(Math.max(...logits))
   }
   p=v;v=next[k];if(!v)break;
   let tok=net[v][0];a.push(tok);if(['!','?','.'].includes(tok))break;
 }
 return a.join(' ').replace(/ ([,.?!])/g,'$1')
}
function reply35(q,mem){
 const a=toks(q);
 let [name,last,topic,prev=0]=mem,prior=topic%64,style=topic>>6;
 let m=topic34(q),y=0;
 const task=a.some(w=>/^(?:[0-9]+|squares?|squared|cubes?|cubed)$/i.test(w));
 if(m===512){
    m=0;y=classify(a);
    if(y===1&&!task)m=wider35(a)||31;
    else if(!y)m=31;else if(y===11)m=1;
 }else if(!m||m>=256||m===23||m===31){
   const structural=a.length>24||a.some((w,i)=>'.;!?'.includes(w)&&i+1<a.length&&!'.;!?'.includes(a[i+1]))||a.some(w=>['+','*','%','/'].includes(w));
   const k=(task||structural)?0:wider35(a);
   m=k||((m>=256&&[28,26,3,23].includes(m%256))?31:m%256);
   if(!m){
     y=classify(a);
     const evidence={6: 'name call remember called', 7: 'name call remember called', 10: 'result answer repeat last previous', 14: 'blockchain blockchains chain block', 21: 'reset clear forget over'};
     if(evidence[y]&&!a.some(t=>evidence[y].split(' ').includes(t.toLowerCase())))m=31;
     if(y===12&&prev)m=23;
     if(!m)m=({5:12,8:21,9:31,11:1,20:22,0:31})[y]||0;
     if(!m&&y===1&&!task)m=31
   }
 }
 if(m===23&&!prev&&prior){m=0;y=12}
 if(!m){
   const r=(y===12&&prior)?{route:12,answer:words33(prior+11,name,''),memory:[name,last,prior]}:respond(q,[name,last,prior]);
   r.memory.push([1,2,3,4,13,14,15,16,17,18,19,21].includes(r.route)?0:prev);
   if(r.memory[3])r.memory[2]+=64*style;
   return r
 }
 if(m===23&&prev)m=prev;
 const s=prev===m?(style+1)%4:(m>=32?a.reduce((n,w)=>n+w.length+1,0)%4:0);
 let a1=sentence35(m,s,0),a2=sentence35(m,s,1);
 if(a1===a2)a2='';if(!a1){a1=a2;a2=''}
 if(name&&[12,13,18,19,21,22,24,30].includes(m))a1=name+', '+(a1[0]==='I'?a1:a1[0].toLowerCase()+a1.slice(1));
 return {route:m<=31?32+m:64,answer:(a1+' '+a2).trim(),memory:[name,last,prior+64*s,m]}
}

function createChat() {
  let memory = ['', '', 0, 0];
  return function ask(question) {
    if(typeof question !== 'string' || !question.trim())throw Error('Enter a question.');
    if(question.length > 1024 || /[^\x20-\x7e\r\n\t]/.test(question))throw Error('Use up to 1,024 ASCII characters.');
    const tokens = toks(question);
    if(!tokens.length || tokens.length > 128 || tokens.some(x=>x.length>15))throw Error('Use 1 to 128 tokens of up to 15 characters each.');
    const result = reply35(question, memory);
    memory = result.memory.slice();
    return result;
  };
}
module.exports = {createChat, sentence35};
