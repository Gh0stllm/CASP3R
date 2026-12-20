/* CASP3R v35. Browser classic script or CommonJS via globalThis.CasRead.
   Read-only EIP-1193 transport. No wallet permissions or transaction methods. */
(function (root) {
  'use strict';
  const ZERO = '0x0000000000000000000000000000000000000000';
  const hexByte = Array.from({length:256}, (_,x)=>x.toString(16).padStart(2,'0'));
  const address = v => typeof v==='string' && /^0x[0-9a-fA-F]{40}$/.test(v);
  function tokenize(q) {
    if(typeof q!=='string' || q.length>1024 || /[^\x20-\x7e\n\r\t]/.test(q))
      throw Error('Use English text up to 1,024 characters.');
    const a=q.match(/[A-Za-z]+|[0-9]+|[+*%/\-]|[.?!;]/g)||[];
    if(!a.length || a.length>128 || a.some(x=>x.length>15))
      throw Error('Use 1 to 128 tokens, each up to 15 characters.');
    return a;
  }
  function frame(questions,thread=1) {
    const qs=typeof questions==='string'?[questions]:questions;
    if(!Array.isArray(qs)||!qs.length||qs.length>32)
      throw Error('Replay 1 to 32 turns. Start a new thread for more.');
    if(!Number.isInteger(thread)||thread<0||thread>0xffffffff)throw Error('Invalid thread.');
    const tid=thread.toString(16).padStart(8,'0');
    let data='0x'+hexByte[qs.length];
    for(const q of qs) {
      let body='';
      for(const w of tokenize(q)){
        body+=hexByte[w.length];
        for(let i=0;i<w.length;i++)body+=hexByte[w.charCodeAt(i)];
      }
      data+=tid+(body.length/2).toString(16).padStart(4,'0')+body+'0000';
    }
    return data;
  }
  function decode(raw,count=1) {
    if(!Number.isInteger(count)||count<1||count>32 || typeof raw!=='string' ||
      raw.length>2+count*2*(3+65535) || raw.length%2 || !/^0x[0-9a-fA-F]+$/.test(raw))
      throw Error('Empty or invalid CASP3R response.');
    const decoder=new TextDecoder('utf-8',{fatal:true});
    const rows=[];
    let pos=2;
    for(let j=0;j<count;j++){
      if(pos+6>raw.length)throw Error('Missing reply header.');
      const route=parseInt(raw.slice(pos,pos+2),16),len=parseInt(raw.slice(pos+2,pos+6),16);
      pos+=6;
      if(route>64||(route>21&&route<33)||!len||pos+2*len>raw.length)throw Error('Invalid reply frame.');
      const b=new Uint8Array(len);
      for(let i=0;i<len;i++,pos+=2)b[i]=parseInt(raw.slice(pos,pos+2),16);
      rows.push({route,answer:decoder.decode(b)});
    }
    if(pos!==raw.length)throw Error('Unexpected trailing reply bytes.');
    return rows;
  }
  async function call(provider,{to,questions,thread=1,block='latest',from=ZERO,runtime}) {
    if(!address(to)||to.toLowerCase()===ZERO||!address(from))throw Error('Invalid CASP3R endpoint.');
    if(typeof block!=='string'||!/^((latest|finalized|safe)|0x(0|[1-9a-fA-F][0-9a-fA-F]*))$/.test(block))
      throw Error('Invalid Ethereum block.');
    const data=frame(questions,thread),count=parseInt(data.slice(2,4),16);
    const rpc=(method,params=[])=>provider.request({method,params});
    if(await rpc('eth_chainId')!=='0x1')throw Error('Ethereum mainnet is required.');
    // When a deployment supplies pinned code, compare at the same block as inference.
    if(runtime!==undefined){
      if(typeof runtime!=='string'||!/^0x[0-9a-fA-F]+$/.test(runtime)||runtime.length%2)
        throw Error('Invalid expected runtime.');
      if(block==='latest')block=await rpc('eth_blockNumber');
      if(!/^(finalized|safe|0x(0|[1-9a-fA-F][0-9a-fA-F]*))$/.test(block))throw Error('Invalid block number.');
      const code=await rpc('eth_getCode',[to,block]);
      if(typeof code!=='string'||code.toLowerCase()!==runtime.toLowerCase())throw Error('CASP3R deployment mismatch.');
    }
    return decode(await rpc('eth_call',[{to,from,data},block]),count);
  }
  root.CasRead=Object.freeze({tokenize,frame,decode,call});
})(globalThis);
