// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Experimental stateless dispatcher. A route never authorizes an on-chain action.
contract Router {
    enum Path { Chat, Learn, Guided, Compose }
    uint constant DESIGN=1;
    uint constant MAKE=2;
    uint constant CODE=4;
    uint constant HOW=8;
    uint constant TASK=16;
    uint constant TECH=32;
    uint constant OFFER=64;
    uint constant PRICING=128;
    uint constant CONTRACT=256;
    uint constant DETAILS=512;
    uint constant TEACH=1024;
    uint constant RULE=2048;
    uint constant DONT=4096;
    uint constant ACTOR=16384;
    uint constant BLOCK=8192;
    function route(string calldata message, bool codingContext) external pure returns(Path) {
        bytes calldata b=bytes(message);
        require(b.length>0&&b.length<=1536);
        bytes32 prev;
        uint flags;
        uint word;
        uint n;
        for(uint i;i<=b.length;++i){
            uint c=i<b.length?uint8(b[i]):0;
            if(c>=65 && c<=90)c+=32;
            if(c>=97&&c<=122||c>=48&&c<=57||c==39){
                if(n<32)word|=c<<(248-8*n);
                n++;
            }else if(n!=0){
                bytes32 w=bytes32(word);
                flags |= tag(w,prev);
                prev=w;
                word=0;n=0;
            }
        }
        if(flags&BLOCK!=0 || (flags&DONT!=0 && flags&MAKE!=0))return Path.Chat;
        if(flags&PRICING!=0 && flags&CONTRACT==0)return Path.Chat;
        if(flags&HOW==0){
            if(flags&DESIGN!=0 && flags&RULE==0 && (flags&(MAKE|DETAILS)!=0||codingContext))return Path.Guided;
            if(flags&ACTOR!=0 || flags&RULE!=0 && flags&(MAKE|CONTRACT)!=0)return Path.Compose;
            if(flags&DESIGN!=0 && (flags&(MAKE|DETAILS)!=0||codingContext))return Path.Guided;
            if(flags&CONTRACT!=0 && flags&MAKE!=0 && flags&OFFER==0)return Path.Compose;
        }
        if(flags&(TECH|TEACH)!=0 || (flags&OFFER!=0 && (flags&CODE!=0 || flags&CONTRACT!=0 && flags&MAKE!=0))) return Path.Learn;
        if((codingContext||flags&CONTRACT!=0) && flags&TASK!=0)return Path.Learn;
        return Path.Chat;
    }
    function tag(bytes32 w,bytes32 p) private pure returns(uint f){
        if(w=="code"&&(p=="zip"||p=="postal"||p=="verification"||p=="dress"||p=="access"||p=="pin"||p=="otp"||p=="secret"||p=="qr"||p=="promo"||p=="country"||p=="discount"||p=="coupon"||p=="area")) return BLOCK;
        if(w=="dont"||w=="don't"||w=="not"||w=="never"||w=="cannot"||w=="can't") f|=DONT;
        if(w=="how"||w=="explain"||w=="what"||w=="why"||w=="tutorial"||w=="example"||w=="teach") f|=HOW;
        if(w=="can"||w=="could"||w=="do"||w=="will"||w=="would"||w=="able"||w=="help"||w=="know") f|=OFFER;
        if(w=="erc"||w=="erc20"||w=="tokens"||w=="token"||w=="coin"||w=="poll"||w=="vote"||w=="voting"||w=="ballot"||w=="registry"||w=="counter"||w=="guestbook"||w=="allowlist"||w=="whitelist"||w=="nft"||w=="vault"||w=="staking"||w=="escrow"||w=="auction")f|=DESIGN;
        if(w=="build"||w=="make"||w=="code"||w=="deploy"||w=="write"||w=="create"||w=="let"||w=="draft"||w=="generate"||w=="implement"||w=="design"||w=="need"||w=="want"||w=="publish"||w=="develop"||w=="turn")f|=MAKE;
        if(w=="contract"||w=="contracts"||w=="smartcontract"||w=="smartcontracts"||w=="dapp") f|=CONTRACT;
        if(w=="coding"||w=="programmer"||w=="programming"||w=="coder"||w=="code"&&(p=="to"||p=="write"||p=="generate"))f|=TEACH;
        if(w=="code"||w=="program"||w=="programs") f|=CODE;
        if(w=="solidity"||w=="javascript"||w=="python"||w=="calldata"||w=="reentrancy"||w=="delegatecall"||w=="erc"||w=="erc20"||w=="factorial"||w=="fibonacci"||w=="search"&&p=="binary"||w=="sender"&&p=="msg")f|=TECH;
        if(w=="deploy"||w=="publish"||w=="deployment"||w=="modifier"||w=="constructor"||w=="mapping"||w=="mappings"||w=="payable"||w=="languages"||w=="foundry"||w=="types")f|=TASK;
        if(w=="buy"||w=="sell"||w=="price"||w=="worth"||w=="invest"||w=="market"||w=="holdings"||w=="trade")f|=PRICING;
        if(w=="called"||w=="named"||w=="symbol"||w=="supply"||w=="choices"||w=="burnable")f|=DETAILS;
        if(w=="daily"||w=="weekly"||w=="every"||w=="redeem"||w=="award"||w=="cooldown"||w=="earn"||w=="points"||w=="roles"||w=="global"||w=="shared")f|=RULE;
        if((w=="can"||w=="may")&&(p=="users"||p=="customers"||p=="visitors"||p=="owner"||p=="players"||p=="admins"||p=="members"||p=="anyone"||p=="curators"||p=="leaders"||p=="judges"||p=="gardeners"||p=="artists")) f|=ACTOR;
        if(w=="where"||w=="allows"||w=="lets") f|=DETAILS;
    }
}
