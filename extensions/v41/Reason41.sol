// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Bounded dependency planner for read-only Ethereum tasks. A creation eth_call
/// returns an ABI tuple. This is not deployable runtime code.
contract Reason41 {
    address constant PIPE = 0xbF7c1e48a0fC1a3B35d6381D513713Cec29aB98F;
    bytes32 constant PIN = 0x92932ddcafda59061434edf892eb3fca275149254def02f92ec25009b35dec7a;
    uint constant HEAD=1; uint constant DRAFT=2; uint constant VERIFY=4;
    uint constant GUIDE=8; uint constant ASK=16;
    uint constant FRESH=32; uint constant BLOCK=64; uint constant WRITE=128;
    uint constant CONTRACT=256; uint constant RULE=512; uint constant ACCOUNT=1024;
    uint constant SELF=2048; uint constant MECH=4096; uint constant NO=8192;
    uint constant SEND=16384; uint constant MY=32768; uint constant ABOUT=65536;
    uint constant QUERY=131072; uint constant AGENT=262144; uint constant EXPLICIT=524288;
    uint constant MAINNET=1048576; uint constant CAPABILITY=2097152;
    uint constant SPLIT=4194304; uint constant CHECK=8388608;
    function tags(bytes32 w) private pure returns(uint) {
        if(w=="latest"||w=="current"||w=="now"||w=="live"||w=="today"||w=="recent")return FRESH;
        if(w=="block"||w=="height"||w=="head"||w=="basefee"||w=="casp3r_block")return BLOCK;
        if(w=="draft"||w=="build"||w=="write"||w=="make"||w=="compose"||w=="create"||w=="generate"||w=="casp3r_draft")return WRITE;
        if(w=="contract"||w=="contracts"||w=="solidity"||w=="smartcontract"||w=="counter"||w=="poll"||w=="registry"||w=="allowlist"||w=="token"||w=="guestbook")return CONTRACT;
        if(w=="players"||w=="members"||w=="users"||w=="wallets"||w=="visitors"||w=="students"||w=="customers")return ACCOUNT;
        if(w=="collect"||w=="spend"||w=="earn"||w=="claim"||w=="gain"||w=="redeem"||w=="unlock"||w=="receive"||w=="register"||w=="mint")return RULE;
        if(w=="verify"||w=="recheck"||w=="validate"||w=="replay"||w=="reproduce"||w=="casp3r_verify")return VERIFY;
        if(w=="check"||w=="inspect"||w=="test")return CHECK;
        if(w=="runtime"||w=="bytecode"||w=="hash")return EXPLICIT;
        if(w=="you"||w=="your"||w=="u"||w=="ur"||w=="cas"||w=="casper"||w=="casp3r"||w=="yourself")return SELF;
        if(w=="architecture"||w=="weights"||w=="processing"||w=="work"||w=="works"||w=="routing"||w=="memory"||w=="compiler"||w=="trained"||w=="inference"||w=="casp3r_explain")return MECH;
        if(w=="lazy"||w=="inscription"||w=="publicnode"||w=="10b"||w=="gateway")return MECH|SELF;
        if(w=="no"||w=="not"||w=="never"||w=="dont"||w=="without"||w=="don't")return NO;
        if(w=="sign"||w=="broadcast"||w=="deploy"||w=="publish"||w=="transfer"||w=="send"||w=="delete"||w=="execute"||w=="shell"||w=="terminal"||w=="trade")return SEND;
        if(w=="my"||w=="me")return MY;
        if(w=="about"||w=="explain"||w=="describe"||w=="how"||w=="why")return ABOUT;
        if(w=="can"||w=="could"||w=="able")return CAPABILITY;
        if(w=="who"||w=="what"||w=="where"||w=="when"||w=="why")return QUERY;
        if(w=="openclaw"||w=="hermes"||w=="v41"||w=="agent"||w=="tools")return AGENT;
        if(w=="ethereum"||w=="eth"||w=="mainnet")return MAINNET;
        if(w=="then"||w=="afterwards"||w=="and"||w=="also")return SPLIT;
        return 0;
    }
    function has(uint f,uint mask) private pure returns(bool){return (f&mask)!=0;}
    function scan(bytes memory q) private pure returns(uint f, uint begin, uint end) {
        end=q.length;
        uint n;uint tok;uint sep;uint sentence;uint first;
        for(uint i;i<=q.length;++i){
            uint c=i==q.length?0:uint8(q[i]);
            if(c>=65&&c<=90)c+=32;
            if(c>=97&&c<=122||c>=48&&c<=57||c==95||c==39){
                if(n<32)tok|=c<<(248-8*n);
                n++;continue;
            }
            if(n!=0){
                uint bits=tags(bytes32(tok));
                if(bits==SPLIT&&sep==0)sep=i-n;
                if(bits==WRITE||bits==ACCOUNT){
                    if(first==0&&has(f,BLOCK)&&!has(f,ACCOUNT|WRITE)&&sep>0)begin=i-n;
                    if(first==0)first=i-n+1;
                    sep=0;
                }
                if(bits==VERIFY||bits==CHECK||bits==BLOCK||bits==SEND){
                    if(first!=0&&end==q.length&&(sep>0||sentence>=first)){
                        end=sep>0?sep:sentence;
                    }
                    if(bits==VERIFY&&has(f,NO))bits=0;
                }
                f|=bits;n=0;tok=0;
            }
            if(c==46||c==59||c==10){sentence=i+1;sep=0;}
        }
        if(end<=begin){begin=0;end=q.length;}
    }
    function goals(uint f) private pure returns(uint g){
        bool rules=has(f,ACCOUNT)&&has(f,RULE);
        bool requested=rules||has(f,CONTRACT)&&has(f,WRITE);
        if(has(f,SEND)&&!has(f,NO|ABOUT|QUERY)&&!requested)return 0;
        if(has(f,BLOCK)&&has(f,FRESH|MAINNET|CHECK)&&(!has(f,ABOUT)||has(f,FRESH)))g|=HEAD;
        if(requested&&(!has(f,ABOUT)||rules)&&!(has(f,SELF)&&has(f,CAPABILITY)&&!rules&&!has(f,MY))){
            g|=DRAFT;
            if(has(f,VERIFY)||has(f,CHECK)&&has(f,EXPLICIT))g|=VERIFY;
        }
        if(g==0&&has(f,SELF)&&has(f,MECH)&&!has(f,MY))g=GUIDE;
        if(g==0)g=ASK;
    }
    constructor(string memory question,uint8 available,uint8 done,uint8 failed,bytes32 draftHash,bytes32 checkedHash){
        require(PIPE.codehash==PIN&&bytes(question).length>0&&bytes(question).length<=1536);
        (uint f,uint begin,uint end)=scan(bytes(question));
        uint g=goals(f);
        uint action; string memory status;
        if(g==0)status="I can inspect Ethereum and draft supported contracts. I cannot sign, publish, trade or run shell commands.";
        else if(has(f,AGENT)&&!has(f,WRITE|RULE|BLOCK)&&has(f,ABOUT|SELF|QUERY)){
            g=0;status="I'm CASP3R v41. My rule-based planner runs in a temporary Ethereum call, chooses from five read-only tools and checks progress after each result. I can retrieve a block, draft supported Solidity and request a runtime check. My host manages the API and tools. I don't have general-purpose reasoning or wallet access.";
        }else if(has(failed,g))status="A required step failed. I stopped without assuming success.";
        else if(has(done,VERIFY)&&(!has(done,DRAFT)||draftHash==0||checkedHash!=draftHash))status="Runtime mismatch. I could not verify this draft.";
        else if(has(g,VERIFY)&&has(done,DRAFT)&&draftHash==0)status="The draft has no compiled runtime to verify. Review the draft or clarify the rules.";
        else if((done&g)==g){
            if(has(g,VERIFY))status="The second simulation matched the draft runtime. This checks reproducibility only. The code is unaudited.";
        }else{
            uint need=g&~uint(done);
            action=need&(~need+1);
            if(!has(available,action)){action=0;status="The required read-only tool is unavailable in this session.";}
        }
        bytes memory arg=bytes(question);
        if(action==DRAFT||action==VERIFY){
            bytes memory part=new bytes(end-begin);
            for(uint i=begin;i<end;++i)part[i-begin]=arg[i];
            arg=part;
        }
        bytes memory out=abi.encode(action,g,string(arg),status);
        assembly ("memory-safe"){return(add(out,32),mload(out))}
    }
}
