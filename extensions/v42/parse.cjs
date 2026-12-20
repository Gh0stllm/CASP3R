'use strict';
// Build typed operands, leaving arithmetic, graph traversal and decisions to the EVM.
const job=(kind,a=[],s=[],extra={})=>({kind,a,s,...extra});
const clarify=message=>({message});
function quantities(q){
 const e=q.toLowerCase().replace(/^(?:what(?:'s| is)|calculate|evaluate|compute|solve|find|how much is)\s*:?[ ]*/,'').replace(/[?.!]$/,'').trim();
 const p=e.match(/^(\d{1,12})\s*(?:\^|\*\*|(?:raised )?to (?:the )?(?:power(?: of)?)?)\s*(\d{1,3})$/);
 if(p){
  const n=+p[2];
  if(n>40||(p[1].length>1&&p[1].length*n>54)||(!n&&+p[1]===0))return clarify('Choose a nonzero base and a smaller nonnegative exponent.');
  const a=[0,1];for(let i=0;i<n;i++)a.push(0,+p[1],3);
  return job(1,a,[],{explain:p[1]+'^'+n});
 }
 const f=e.match(/^(\d{1,6})\s*(?:%|percent) of (\d{1,12})$/);
 if(f)return job(1,[0,+f[1],0,+f[2],3,0,100,4],[],{explain:f[1]+'% of '+f[2]});
 const t=e.match(/^(?:a |an |the )?(\d{1,9})[ -]?(litres?|liters?|gallons?|ml|l|litre|liter) (?:tank|container|barrel|bottle|bucket|pool|jug) is (?:currently )?(?:a |one )?(half|third|quarter|fourth|fifth|\d{1,2}%|\d{1,2}\/\d{1,2}) full[., ]+how (?:many|much) (.+)$/);
 if(!t)return;
 const [,capacity,unit,ratio,ask]=t;
 if(/\d|\b(?:convert|leak|drain|pour|additionally)\b/.test(ask))return;
 if(!ask.startsWith(unit.replace(/s$/,''))&&!ask.startsWith('water'))return;
 const fill=/\b(?:needed|required|to fill|more|empty|space|until full)\b/.test(ask);
 if(!fill&&!/\b(?:inside|contain|contains|already|in it|in the|holding)\b/.test(ask))return;
 const [num,den]=ratio.includes('/')?ratio.split('/').map(Number):ratio.endsWith('%')?[parseInt(ratio),100]:[1,({half:2,third:3,quarter:4,fourth:4,fifth:5})[ratio]];
 if(!den||num>den)return clarify('Give the current fill level between zero and 100%.');
 const part=[0,+capacity,0,num,3,0,den,4];
 return job(1,fill?[0,+capacity,...part,2]:part,[],{explain:capacity+(fill?' − '+capacity:'')+' × '+num+' / '+den,unit});
}

function expression(q){
 const expr=q.toLowerCase().replace(/^(?:what(?:'s| is)|calculate|evaluate|compute|solve|find|how much is)\s*:?\s*/,'').replace(/[?.!]$/,'')
 .replace(/\bplus\b/g,'+').replace(/\bminus\b/g,'-').replace(/\b(?:times|multiplied by|x)\b|×/g,'*').replace(/\b(?:divided by|over)\b|÷/g,'/').replace(/\bmod(?:ulo)?\b/g,'%').trim();
 if(!/^[\d\s()+*%/-]+$/.test(expr)||!/[+*%/-]/.test(expr))return;
 const tokens=expr.match(/\d+|[^\s]/g)||[];
 if(tokens.length>60)return;
 const ops={'+':1,'-':2,'*':3,'/':4,'%':5},out=[];
 let i=0;
 function read(level){
  let t=tokens[i++];
  if(t==='-'){read(3);out.push(6)}
  else if(t==='('){read(0);if(tokens[i++]!==')')throw Error()}
  else if(/^\d{1,12}$/.test(t))out.push(0,+t);
  else throw Error();
  while(ops[tokens[i]]){
   const op=ops[tokens[i]],priority=op<3?1:2;
   if(priority<=level)break;
   i++;read(priority);out.push(op)
  }
 }
 try{read(0);if(i===tokens.length)return job(1,out)}catch{}
}
function inventory(q){
 if(!/\b(how many|how much|total|remaining|left|remain)\b/i.test(q)||/\d[.,]\d|[$%]|-\d/.test(q))return;
 // Normalize a per-recipient quantity into a product before parsing the ledger.
 q=q.replace(/\b(give|gave|give away|donate|donated|sell|sold|hand out)\s+(\d{1,8})(?:\s+(?!to\b|each\b)([a-z]+))?\s+(?:to each of|each to|apiece to)\s+(\d{1,8})\s+(?:[a-z]+)\b/ig,
  (_,verb,x,noun,n)=>'give '+n+' groups of '+x+(noun?' '+noun:''));
 const amount=/\b(has|have|had|start(?:s|ed)? with|contain(?:s|ed)?|get|gets|got|receiv(?:e|es|ed)|buy|buys|bought|find|found|add|adds|added|earn|earned|gain|gains|gained|pick up|picked up|spend|spent|lose|loses|lost|use|uses|used|sell|sold|give|gives|gave|remove|removed|donate|donated|eat|ate|drop|dropped)(?: away| another| more)?\s+(\d{1,8})(?:\s+(?:packs?|boxes|bags?|groups?|sets?|lots?|bundles?|cartons?)\s+of\s+(\d{1,8}))?(?:\s+([a-z]+))?/ig;
 const terms=[...q.matchAll(amount)];
 if(terms.length<2||terms.length>14||terms.reduce((n,t)=>n+(t[3]?2:1),0)!==q.match(/\d+/g)?.length)return;
 const units=new Set(),a=[],words=[];
 for(const [,verb,x,y,noun] of terms){
  if(noun&&!/^(and|then|each|more|of|to|away|from|back|in|on)$/i.test(noun))units.add(noun.toLowerCase().replace(/s$/,''));
  const minus=/^(?:spen|los|us|s[eo]l|giv|gav|remove|donate|eat|ate|drop)/i.test(verb);
  const term=y?x+' × '+y:x;
  a.push(0,+x);if(y)a.push(0,+y,3);
  if(words.length)a.push(minus?2:1);else if(minus)return;
  words.push((words.length?(minus?' − ':' + '):'')+term);
 }
 if(units.size>1)return clarify('Those quantities use different units. Which item should I count?');
 return job(1,a,[],{explain:words.join('')});
}
const pairs=[['shorter','taller','shortest','tallest'],['younger','older','youngest','oldest'],['slower','faster','slowest','fastest'],['lighter','heavier','lightest','heaviest'],['smaller','larger','smallest','largest'],['lower','higher','lowest','highest'],['cheaper','pricier','cheapest','priciest'],['earlier','later','earliest','latest']];
function comparisons(q){
 q=q.replace(/\bthan ([a-z][\w-]*),?\s+(?:who|which)\s+(?=(?:is|was)\b)/ig,'than $1. $1 ');
 for(const [lo,hi,min,max] of pairs){
  const high=new RegExp('\\b'+max+'\\b','i').test(q);
  if(!high&&!new RegExp('\\b'+min+'\\b','i').test(q))continue;
  const edges=[...q.matchAll(new RegExp('\\b([a-z][\\w-]*) (?:is |was )?('+lo+'|'+hi+') than ([a-z][\\w-]*)','ig'))];
  if(!edges.length||edges.length>25)continue;
  const names=[],a=[+high];
  function index(n){let i=names.findIndex(v=>v.toLowerCase()===n.toLowerCase());return i<0?names.push(n)-1:i}
  for(const [,x,rel,y] of edges){const l=index(x),r=index(y);a.push(...(rel.toLowerCase()===lo?[l,r]:[r,l]))}
  if(names.length>=2&&names.length<=20)return job(2,a,[...names,high?max:min]);
 }
}
function schedule(q){
 const matches=[...q.matchAll(/\b([\w-]+)\s+(?:takes?|needs?|lasts?|requires?)\s+(\d{1,6})\s*(hours?|hrs?|minutes?|mins?|days?)\b/gi)];
 if(matches.length<2||matches.length>16)return;
 const labels=matches.map(m=>m[1]),units=matches.map(m=>/^h/i.test(m[3])?'hours':/^d/i.test(m[3])?'days':'minutes');
 const same=units.every(u=>u===units[0]),a=[];
 if(new Set(labels.map(n=>n.toLowerCase())).size!==labels.length)return clarify('Give each task a unique short name.');
 for(const [i,m] of matches.entries()){
  const tail=q.slice(m.index+m[0].length,matches[i+1]?.index).split(/[.;?]/)[0];
  let mask=0;
  const dep=tail.split(/\b(?:after|following|depends on|once|when)\b/i)[1];
  if(dep!==undefined){
   if(/\b(either|or)\b/i.test(dep))return clarify('I can schedule tasks with required dependencies. Which tasks must finish first?');
   if(/\b(?:both|all|everything)\b/i.test(dep))mask=(1<<i)-1;
   else labels.forEach((name,j)=>{if(new RegExp('\\b'+name+'\\b','i').test(dep))mask|=1<<j});
   if(!mask)return clarify('Name each dependency after its task duration.');
  }else if(i&&/\b(?:sequential|in sequence|one after another)\b/i.test(q))mask=1<<(i-1);
  a.push(+m[2]*(same?1:({days:1440,hours:60,minutes:1})[units[i]]),mask);
 }
 return job(3,a,[...labels,same?units[0]:'minutes']);
}
function fields(q,force){
 if(!force&&!/\bjson\b/i.test(q))return;
 const parts=[],keys=new Set();
 const rx=/(?:^|[\s,{])(?:set\s+)?(?:the\s+)?(?:field\s+)?["']?([\w-]{1,60})["']?\s*(?:=|:|\bto\b|\bis\b)\s*(?:(?:the\s+)?(number|boolean|string|integer)\s+)?("(?:[^"\\]|\\.)*"|'[^']*'|-?\d+(?:\.\d+)?|[a-z][\w-]*)/gi;
 for(const [,key,type,lit] of q.matchAll(rx)){
  if(/^(?:return|json|fields?|object|with|output|result|format|as|response|only|it|this)$/i.test(key)&&/^(?:set|the|with|a|an|json|field)$/i.test(lit))continue;
  let v;
  try{
   if(lit[0]==='"')v=JSON.parse(lit);
   else if(lit[0]==="'")v=lit.slice(1,-1);
   else if(type?.toLowerCase()==='string')v=lit;
   else if(/^(?:true|false|null|-?\d+(?:\.\d+)?)$/i.test(lit))v=JSON.parse(lit.toLowerCase());
   else v=lit;
  }catch{return}
  if(keys.has(key)||['__proto__','prototype','constructor'].includes(key)||typeof v==='number'&&Math.abs(v)>Number.MAX_SAFE_INTEGER||type&&typeof v!==(type.toLowerCase()==='integer'?'number':type.toLowerCase()))return;
  keys.add(key);parts.push(JSON.stringify(key),JSON.stringify(v));
 }
 if(keys.size&&keys.size<=24)return job(4,[],parts);
}
function python(q){
 if(!/\bpython\b/i.test(q)||!/\b(list|numbers|array|values|elements|integers)\b/i.test(q))return;
 const distinct=+(/\b(distinct|unique|deduplicate|without duplicates)\b/i.test(q)),desc=+(/\b(largest|greatest|highest|maximum|descending|biggest|top)\b/i.test(q));
 const rank=q.match(/\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|\d{1,3}(?:st|nd|rd|th))\s+(?:distinct |unique )?(largest|highest|greatest|biggest|lowest|smallest)/i);
 const top=q.match(/\b(?:top|bottom)\s+(\d{1,3})\b/i);
 const n=rank?parseInt(rank[1])||'first second third fourth fifth sixth seventh eighth ninth tenth'.split(' ').indexOf(rank[1].toLowerCase())+1:top?+top[1]:1;
 const op=rank?0:top?1:/\bmedian\b/i.test(q)?5:/\b(?:average|mean)\b/i.test(q)?6:/\b(sum|total)\b/i.test(q)?3:/\b(count|length)\b/i.test(q)?4:/\bsort(?:ed)?\b/i.test(q)?2:/\b(minimum|maximum|largest|smallest)\b/i.test(q)?0:-1;
 if(op<0||!n||/\b(?:odd|even|negative|positive|prime|except|ignore|filter|moving|rolling|weighted)\b/i.test(q))return;
 const name=['rank_value','take_values','sort_values','sum_values','count_values','median_value','mean_value'][op];
 return job(5,[op,distinct,desc,n],[name]);
}
function branch(q){
 if(!/\b(?:block|height)\b/i.test(q)||!/\bif\b/i.test(q))return;
 const m=q.match(/\b(even|odd|above \d+|below \d+|greater than \d+|less than \d+)\s*[,;:]?\s*(?:then )?(?:say|return|output|print|reply(?: with)?)\s+["']?([\w-]+)["']?/i);
 if(!m)return;
 const alt=q.slice(m.index+m[0].length).match(/(?:else|otherwise|(?:is |it's )?(?:odd|even))\s*[,;:]?\s*(?:(?:say|return|output|print|reply(?: with)?)\s+)?["']?([\w-]+)["']?/i);
 if(!alt)return clarify('What should I return when the condition is false?');
 return job(6,[/^even/i.test(m[1])?0:/^odd/i.test(m[1])?1:/^(above|greater)/i.test(m[1])?2:3,Number(m[1].match(/\d+/)?.[0]||0),+!(/\bonly\b/i.test(q))],[m[2],alt[1]]);
}
function parse(q,force=false){
 const t=q.replace(/\s+/g,' ').trim();
 if(force)return fields(t,true);
 if(/\b(?:contract|solidity|sign|broadcast|transfer|trade|wallet|send)\b/i.test(t)&&!/\bjson\b/i.test(t))return;
 if(/\bjson\b/i.test(t))return fields(t,false);
 if(/\bpython\b/i.test(t)){
  const value=python(t);
  if(value)return value;
  if(/\b(?:write|implement|make|create|code|generate)\b/i.test(t)&&/\b(?:list|array|integers|numbers)\b/i.test(t))return clarify('For Python lists I can calculate ranks, sort, sum, count, average or find a median. Which operation should I use, and should duplicates count?');
  return;
 }
 return branch(t)||schedule(t)||comparisons(t)||quantities(t)||expression(t)||inventory(t);
}
module.exports={parse};
// Independent optional verbs create separate callable actions. Do not split
// automatic effects or clauses that explicitly require the actions together.
function normalize(q){
 q=q.replace(/\b(?:samrt|smrat|smat|smartr) ?contracts?\b/ig,'smart contract').replace(/\bsmartcontracts?\b/ig,'smart contract');
 const who=q.match(/\b(players|users|members|visitors|students|customers|wallets)\s+(?:can|may)\s+/i)?.[1];
 if(!who||/\b(?:automatically|together|must|simultaneously|immediately|when|whenever|in the same)\b/i.test(q))return q;
 return q.replace(/\s+and\s+(?:can\s+|optionally\s+)?(?=(?:spend|redeem|collect|earn|claim|gain)\s+\d+\s+\w+)/ig,'. '+who+' can ');
}
function detect(q,history=[],web=false,force=false){
 const t=normalize(q).trim();
 if(force)return parse(t,true);
 if(/\b(?:sign|broadcast|transfer|trade)\b/i.test(t))return;
 if(/\b(?:lending|lend|borrowing|borrow|loans?|ltv)\b/i.test(t)&&/\b(?:build|create|write|contract|app|application|draft|make|design|ltv)\b/i.test(t)||history.length&&/\b(?:lending|loan|borrow|ltv)\b/i.test(history.at(-1))&&/\d+\s*%/.test(t)){
  const match=t.match(/\b(?:ltv|loan[- ]to[- ]value(?: ratio)?)\s*(?:of|is|=|:|at|to)?\s*(\d{1,2}(?:\.\d{1,2})?)\s*%/i)||t.match(/\b(\d{1,2}(?:\.\d{1,2})?)\s*%\s*(?:max(?:imum)? )?(?:ltv|loan[- ]to[- ]value)/i)||(/^\d{1,2}%[.!]?$/.test(t)&&t.match(/^(\d+)/));
  if(match&&Number(match[1])>0)return job(9,[Math.round(Number(match[1])*100)]);
  if(!/^what (?:is|are)\b/i.test(t))return job(8);
 }
 if(/\b(?:are (?:you|u) (?:any )?(?:good|skilled|familiar|experienced)|(?:can|could|do) (?:you|u) (?:help|handle|code|write|build|create|know|make|work))\b/i.test(t)&&/\b(?:smart contract|solidity|coding|code)\b/i.test(t)&&!/(?:\b(?:for|where|that|to|which|with) (?!smart contract|solidity|coding|code)|\d)/i.test(t)&&t.length<100)return job(7);
 if(/^(?:(?:hey )?(?:cas|casper|casp3r)[, ]+)?(?:how (?:do (?:you|u) work|does? (?:your|ur|casp3r(?:'s)?) (?:inference|model|processing|reasoning) work)|explain (?:your|ur) (?:inference|processing|architecture))(?: in detail)?[?!. ]*$/i.test(t))return job(10,[+!web]);
 if(/\bwhat can (?:you|u) do\b|\b(?:your|ur) capabilities\b/i.test(t))return job(11);
 return parse(t);
}
function spec(q){
 const m=normalize(q).toLowerCase().match(/\b(collect|earn|claim|gain) (\d{1,9}) ([a-z]+) (daily|hourly|weekly|every day|every hour|every week|once a day|once per day)\b/);
 if(!m||!+m[2])return;
 const [,action,amount,asset,period]=m;
 const secs=/hour/.test(period)?3600:/week/.test(period)?604800:86400;
 const pay=q.toLowerCase().match(/\b(spend|redeem) (\d{1,9}) ([a-z]+) (?:to (?:get|receive|gain|earn|buy|craft)|for) (\d{1,9}) ([a-z]+)\b/);
 if(pay&&(pay[3]!==asset||+pay[2]===0||+pay[4]===0||pay[5]===asset))return;
 const fun='act_'+action+'_'+asset;
 return {selectors:[fun+'()','v_'+asset+'(address)','next_'+fun+'(address)',pay?'act_'+pay[1]+'_'+asset+'()':'',pay?'v_'+pay[5]+'(address)':''],nums:[+amount,secs,pay?+pay[2]:0,pay?+pay[4]:0]};
}
module.exports={detect,normalize,spec};
