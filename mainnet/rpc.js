// A fixed public RPC. No key material, user wallets, send methods or cookies.
(function(root) {
  'use strict';
  const endpoint='https://ethereum-rpc.publicnode.com';
  let sequence=0;
  function provider({preflight=false,publicQuestions=false}={}) {
    const allowed=new Set(['eth_chainId','eth_blockNumber','eth_getBlockByNumber','eth_getCode','eth_call']);
    if(publicQuestions)for(const method of ['eth_getLogs','eth_getTransactionByHash','eth_getTransactionReceipt'])allowed.add(method);
    if(preflight)for(const m of ['eth_getTransactionCount','eth_getBalance','eth_getBlockByNumber','eth_gasPrice','eth_getTransactionReceipt','eth_getTransactionByHash','eth_getStorageAt']) allowed.add(m);
    async function request({method,params=[]}){
      if(!allowed.has(method))throw Error('Read-only RPC');
      const id=++sequence;
      const res=await fetch(endpoint,{method:'POST',mode:'cors',redirect:'error',cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',
        headers:{'Content-Type':'application/json'},signal:AbortSignal.timeout(19000),body:JSON.stringify({id,jsonrpc:'2.0',method,params})});
      if(!res.ok)throw Error('RPC HTTP '+res.status);
      const v=await res.json();
      if(v.jsonrpc!=='2.0'||v.id!==id||v.error||v.result==null)throw Error('No valid response to '+method);
      return v.result;
    }
    return Object.freeze({request});
  }
  root.CasRPC=Object.freeze({endpoint,provider});
})(globalThis);
