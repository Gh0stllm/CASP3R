'use strict';
// Guide recognition extracted from the v42 release. Topic records are stored separately.
const explicit=/\b(?:btc|xbt|bitcoins?|bitcoiners?|bitcon|bitcion|bitocoin|bitcin|bitoin|bitc0in|bit[ -]coin|satoshis?|sathoshi|satosi|satsohi|satshi|satoshinakamoto|nakamoto|nakomoto|sats|utxos?|seg[ -]?wit|taproot|ordinals|lightning(?: network)?|bitcoin[ -]core|halvings?)\b/i;
const related=/\b(?:it|its|he|she|him|his|they|their|them|tell|who|what|why|when|where|which|how|more|again|explain|blocks?|fees?|miners?|mining|supply|wallets?|transactions?|genesis|white ?paper|confirmations?|payments?|work|cap|creator|history|units?|identity|rewards?|subsidy|inscriptions?|mempool)\b/i;
const skip=/\b(?:gh0st|lazy inscription|solidity|erc[ -]?(20|721|1155)|smart ?contracts?|openclaw|hermes|python|javascript|write (?:a |me )?(?:contract|code)|json|tools?|deploy|draft|testnet faucet)\b/i;
const science=/\b(?:chemical|chemistry|symbols?|elements?|atomic|periodic|protons?|formula|h2o|water|ice|boil(?:s|ing)?|freez(?:e|es|ing)|solar system|planets?|mercury|venus|mars|jupiter|saturn|uranus|neptune|pluto|sun|moons?|lunar|apollo|armstrong|aldrin|speed of light|photosynthesis|plants?|phobos|deimos|hardest|rainbows?|fastest|hearts?|bones?|skeleton|cheetah|diamond|carbon dioxide)\b/i;
const world=/\b(?:capitals?|capitol|continents?|oceans?|countries|country|islands?|mountains?|peak|deserts?|lakes?|mariana|everest)\b/i;
const knowledge=/\b(?:first ?light|english|puyuh|jp|transfer|transfers|lovelace|programmer|computer program|computer algorithm|babbage|analytical engine|mona ?lisa|gioconda|starry night|hamlet|macbeth|romeo|guernica|relativity|world wide web|internet|primes?|sides|angles?|degrees|triangle|hexagon|pi)\b/i;
// Allow a short definition through the coding exclusion. All code requests
// continue to use the existing draft and code reference capabilities.
const definition=q=>/^\s*(?:(?:hey |hi )?(?:cas(?:per|p3r)?[, ]+)?(?:what(?:['’]?s| is)?|define|explain|meaning of|tell me about|what do you mean by)\s+)?(?:the )?(?:solidity)(?: (?:language|programming language|in (?:ethereum|simple terms)|used for))?[?.! ]*$/i.test(q||'');
const verse=q=>/\b(?:silence|quiet|sleeping|lost|lighthouse|harbou?rs?|paper|roof|roofs|river|rain|sky|ocean|sea|wind|moon|moons|stars|sun|stones?|volcano|snow|dawn|midnight|shadows?)\b/i.test(q)&&/\b(?:whispers?|poems?|poetry|poetic|dreams?|secrets?|sings?|song|remembers?|forgets?|lullaby|silence|sleeping|paper moons?)\b/i.test(q);
// Discovery only. Never run a supplied fragment or infer eligibility from a keyword.
const ethereum=(()=>{
  const topics=require('./ethereum-topics.json');
  const names=new Map(),labels=new Map();
  const clean=text=>text.toLowerCase().replace(/['’]/g,'').replace(/[.\-_‐‑–]+/g,' ')
    .replace(/\bether(?:ium|um|eum|eium)\b/g,'ethereum').replace(/\s+/g,' ').trim();
  topics.forEach(({name,aliases},i)=>{
    names.set(name.toLowerCase(),i+1);
    for(const item of [name,...aliases]){
      const k=clean(item);
      labels.set(k,labels.has(k)&&labels.get(k)!==i+1?0:i+1);
    }
  });
  function question(id,b=0){
    if(!Number.isInteger(id)||!Number.isInteger(b)||!topics[id-1]||b<0||(b&&!topics[b-1]))throw RangeError('Unknown Ethereum topic');
    const A=topics[id-1].name;
    return b>0?'How do '+A+' and '+topics[b-1].name+' compare on Ethereum?':'Can you explain '+A+'?';
  }
  const one=name=>{const n=names.get(name.toLowerCase());return n?[n,0]:null};
  const pair=(a,b)=>a&&b&&a!==b?[a,b]:null;
  // Ambiguous words need explicit Ethereum context outside the exact catalog grammar.
  const generic=/^(?:account|accounts|address|addresses|account state|access lists?|activation queue|entry queue|archive|blocks?|bridges?|checkpoints?|clients?|collateral|committees?|consensus|constructors?|epochs?|events?|exit queue|finality|fork choice|frontier|gas|gossip|governance|homestead|layer two|layer 2|liquidations?|logs?|mappings?|memory|merge|nodes?|oracles?|payable|peer discovery|price impact|quorum|receipts?|rentals?|reverts?|slashing|slippage|slots?|storage|timelocks?|transactions?|validators?|wallets?|wei|withdrawal address|withdrawal delay|withdrawal credentials?)$/;
  function resolve(s,context){
    let k=s.trim().replace(/^(?:the|a|an) /,'');
    if(!context&&generic.test(k)&&!/^the merge$/.test(s))return 0;
    if(labels.has(k))return labels.get(k);
    if(labels.has('the '+k))return labels.get('the '+k);
    k=k.replace(/^(?:ethereum|eth|evm|solidity) /,'').replace(/ (?:on|in|of|for) (?:the )?(?:ethereum(?: network| blockchain)?|eth|evm|solidity)$/,'');
    return labels.get(k)||labels.get('the '+k)||0;
  }
  function match(text){
    if(typeof text!=='string'||text.length>320)return null;
    const raw=text.trim().toLowerCase();
    let m=/^can you explain ([^?]+)\?$/.exec(raw);
    if(m&&names.has(m[1]))return [names.get(m[1]),0];
    m=/^how do (.+?) and (.+?) compare on ethereum\?$/.exec(raw);
    if(m&&names.has(m[1])&&names.has(m[2]))return pair(names.get(m[1]),names.get(m[2]));
    if(!raw||/[!?].*\w|[\r\n{}<>;:=\/\\]|\.\s+\w/.test(raw.replace(/\bvs\./g,'vs')))return null;
    let q=clean(raw.replace(/[?!.]+$/,'').replace(/\b(?:ethereum|etherium|eth)['’]s\b/g,'ethereum').replace(/,/g,' '));
    if(/\b(?:btc|bitcoin|satoshi|solana|polygon|casp3r|casper|first light|day one|lazy inscription|ghost|gh0st|openclaw|hermes|generate|write|draft|build|deploy|create|compile|debug|implement|tools?|code|syntax|python|javascript|json object|run|execute|send|transfer|buy|sell|today|current|live|latest|my|your|usd|price prediction)\b/.test(q))return null;
    q=q.replace(/^(?:hi |hello |hey |yo )?(?:cas )?/,'').replace(/^(?:please |pls |plz )/,'').replace(/^(?:can|could|would) (?:you|u) (?:please )?/,'')
       .replace(/ (?:please|pls|plz)$/,'').replace(/ (?:in simple (?:terms|words|english)|to me|for beginners|in detail|briefly|like im (?:5|five))$/,'');
    if(/^(?:who (?:founded|created|invented|started|proposed|made|co founded) (?:ethereum|eth)|who (?:is|was|are) (?:the )?(?:founders?|creator|co founders?) of (?:ethereum|eth)|who (?:is|was) vitalik(?: buterin)?|who (?:is|was) (?:the )?ethereum (?:founder|creator)|who (?:is|was) (?:the )?founder of eth)$/.test(q))return one('Vitalik Buterin');
    if(/^(?:when (?:was (?:ethereum|eth) (?:launched|released|created|founded)|did (?:ethereum|eth) (?:start|launch|go live))|what year did ethereum launch)$/.test(q))return one('Frontier');
    if(/^who (?:owns|controls|governs|runs) ethereum$/.test(q))return one('Ethereum governance');
    if(/^(?:why (?:do validators|does a validator) (?:need to )?stake (?:eth|ether)|how much (?:eth|ether) (?:is needed|do i need) (?:to become a validator|to stake)|why stake (?:eth|ether))$/.test(q))return one('staking');
    if(/^(?:what (?:does|do) (?:an? )?(?:ethereum )?validators? do|what (?:is|are) (?:an? )?(?:ethereum )?validators? (?:on|in) ethereum)$/.test(q))return one('validators');
    if(/^(?:what (?:is|are) (?:the )?(?:transaction |ethereum )?fees? (?:on|in) ethereum|what (?:is|are) ethereum (?:transaction )?fees?|why (?:do i|do we|must i|must we) pay (?:ethereum )?gas(?: fees?)?)$/.test(q))return one('Ethereum gas');
    if(/^(?:how long (?:is|does it take to produce) (?:an? )?ethereum block|what is (?:the )?(?:ethereum )?block time(?: on ethereum)?)$/.test(q))return one('slots');
    if(/^how many (?:wei|gwei) (?:are )?(?:there )?in (?:one |1 |an? )?(?:eth|ether)$/.test(q))return one(q.includes('gwei')?'Gwei':'Wei');
    if(/^(?:is (?:eth|ether|ethereum) supply (?:fixed|capped|limited)|does (?:eth|ethereum|ether) have a (?:fixed |maximum )?supply(?: cap)?)$/.test(q))return one('ETH supply');
    if(/^when (?:did (?:the )?(?:ethereum )?merge (?:happen|occur)|did ethereum (?:move|switch) to (?:proof of stake|pos))$/.test(q))return one('the Merge');
    if(/^who wrote (?:the )?ethereum (?:whitepaper|white paper|yellow paper)$/.test(q))return one(q.includes('yellow')?'the Ethereum Yellow Paper':'the Ethereum whitepaper');
    const context=/\b(?:ethereum|eth|evm|solidity|erc|eip|gwei|ether|blockchain|staking|gas fees|smart contracts?)\b/.test(q);
    const body=q.replace(/^(?:on|in) ethereum /,'');
    m=/^(?:what(?:s| is| are) (?:the )?differences? between |difference between |compare |comparisons? (?:of|between) )(.+?) (?:and|with|to|vs|versus) (.+)$/.exec(body)
      ||/^how (?:do|does) (.+?) (?:and (.+?) (?:compare|differ)|differ from (.+?))(?: on ethereum)?$/.exec(body)
      ||/^(.+?) (?:vs|versus) (.+)$/.exec(body);
    if(m){
      const a=resolve(m[1],true),b=resolve(m[2]||m[3],true);
      if(!context&&generic.test(m[1].replace(/^(?:the|a|an) /,''))&&generic.test((m[2]||m[3]).replace(/^(?:the|a|an) /,'')))return null;
      return pair(a,b);
    }
    let subject=body.replace(/^(?:what(?:s| is| are| was| were)|whats|who(?:s| is| was)|explain(?: to me)?|define|describe|tell me about|help me understand|what do you mean by|what is meant by|how about|what about|meaning of|what is the purpose of|what is the meaning of|what is the role of) /,'');
    subject=subject.replace(/^(?:the )?(?:purpose|meaning|role) of /,'').replace(/ (?:used for|in ethereum terms)$/,'');
    m=/^(?:how|what|why) (?:do|does|did|is|are) (.+?) (?:work|mean|do|matter|exist|important|needed|used|calculated|useful|stand for)(?: (?:on|in|for) ethereum)?$/.exec(body);
    if(m)subject=m[1];
    if(!context&&/^(?:proof of work|pow)$/.test(subject))return null;
    const id=resolve(subject,context);
    return id?[id,0]:null;
  }
  return Object.freeze({topics,match,question});
})();

function topic(q){
 if(ethereum.match(q))return 'Ethereum';
 if(definition(q))return 'Knowledge';
 if(!q||skip.test(q))return '';
 if(verse(q)&&!/(?:\b(?:nft|mint|edition|token|wallet|address|ethereum|gas|ledger|physics|science|human|we|people|you|i)\b|[0-9])/i.test(q))return 'Verse';
 if(/\b(?:rusts?|rusting|corrode|tides?|seasons|earthquakes?|thunder|sunsets?|gravity|rain|rainbows?|clouds?|speed of sound)\b/i.test(q)||/\bsky\b.*\b(?:blue|red)\b/i.test(q))return 'Science';
 if(explicit.test(q)||/\b(?:ordinals? inscriptions?|inscriptions? on btc|proof[ -]of[ -]work)\b/i.test(q))return 'Bitcoin';
 if(/\bfirst ?light\b/i.test(q))return 'Knowledge';
 if(/\b(?:onions?|magnets?|magnetism|magnetic|chlorophyll|leaves|leaf|moonlight|seawater|salinity|photons?|dreams?|dreaming)\b/i.test(q)
   || (/\b(?:ice|metals?|steel|iron|copper|seas?|oceans?|moon)\b/i.test(q)&&/\b(?:slip(?:pery)?|slick|slid(?:e|ing)|cold(?:er)?|cool(?:er)?|warm|heat|salt(?:s|y|iness)?|saline|shines?|glows?|bright|reflects?|light)\b/i.test(q))
   || (/\bdeserts?\b/i.test(q)&&/\b(?:hot|cold|warm|heat|temperatures?)\b/i.test(q)&&!/\b(?:largest|biggest|driest|smallest)\b/i.test(q))
   || /\b(?:what(?:['’]?s| is) (?:visible )?light|explain (?:visible )?light|define (?:visible )?light)\b/i.test(q))return 'Nature';
 if(world.test(q))return 'World';
 if(science.test(q))return 'Science';
 if(knowledge.test(q)||(/\bgas\b/i.test(q)&&/\bsend(?:ing)?\b/i.test(q)))return 'Knowledge';
 return '';
}
const mention=q=>!!topic(q);
function follow(q,prev){
 if(!prev||q.length>120||/\b(?:my|your|you|casper|casp3r|eth|ethereum|vitalik|solana|robinhood|name is|clear memory|forget|hello|hi|weather)\b/i.test(q))return '';
 const last=topic(prev);
 if(last==='World'&&/^(?:what|and|how|which|where|is |the )/i.test(q))return last;
 if(last==='Science'&&/^(?:what about|and |how about|which|what is its)/i.test(q))return last;
 if(last==='Bitcoin'&&related.test(q))return last;
 return '';
}
function accepts(q,prev=''){
 return !!(typeof q==='string'&&q.trim()&&q.length<=1024&&(topic(q)||(!skip.test(q)&&follow(q,prev))));
}

module.exports={topic,follow,accepts,ethereum};
