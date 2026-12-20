// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
/// CASP3R v38. A bounded English-to-Solidity compiler executed as a read-only CREATE simulation.
/// The constructor returns ABI data, never a contract to deploy.
contract Composer38 {
    struct State {
        bytes32[] words;
        uint at;
        uint count;
        uint line;
        string issue;
        string title;
        string fields;
        string body;
        string roles;
        string summary;
        string tests;
        string checks;
        bytes32[] keys;
        uint[] types;
        string[] labels;
        bool[] written;
        bool[] needed;
        uint used;
        bytes32[] fns;
        uint rules;
        bool time;
        bool owner;
        bytes32 actor;
    }
    struct Rule {
        string who;
        string auth;
        string args;
        string sample;
        string guards;
        string code;
        string fn;
        string explain;
        string test;
        string first;
        bool target;
        bool amount;
        bool text;
        bool gated;
        bool blocked;
        bool repeat;
        bool debit;
        bool roleAdmin;
        string onceCheck;
        bool hard;
        uint ops;
    }
    constructor(string memory idea) {
        State memory p;
        p.words=new bytes32[](266);
        p.labels=new string[](40);p.written=new bool[](40);p.needed=new bool[](40);
        p.keys=new bytes32[](40);p.types=new uint[](40);p.fns=new bytes32[](10);
        p.title="Project";
        lex(p,bytes(idea));
        while(p.at<p.count && good(p)){
            if(eat(p,"."))continue;
            ++p.line;
            if(p.rules>=8){fail(p,"Split this into at most eight actions.");break;}
            uint start=p.at;
            sentence(p);
            if(p.at==start)fail(p,"Describe who can perform this action.");
            if(good(p)&&p.at<p.count&&!eat(p,"."))fail(p,string.concat("I need a separate rule or a clearer condition near '",str(peek(p)),"'."));
        }
        for(uint i;i<p.used;i++)if(p.needed[i]&&!p.written[i])fail(p,string.concat("Who sets or earns ",p.labels[i],"? Add a matching rule, using the same spelling and scope."));
        if(!good(p)||p.rules==0){
            if(good(p))fail(p,"What can each user do? For example, users can earn 3 credits once per day.");
            output(abi.encode(p.issue,"","","",""));
        }
        string memory name=string.concat("Cas_",p.title);
        string memory src=string.concat("// SPDX-License-Identifier: MIT\npragma solidity 0.8.30;\n\n/// @notice Unreviewed CASP3R draft. Storage and actions are public.\ncontract ",name," {\n",
            p.owner?"    address public owner = msg.sender; // Original deployer\n    error Unauthorized();\n":"",
            p.time?"    uint256 public startedAt = block.timestamp;\n":"",
            "    event Action(address indexed caller, bytes4 indexed selector, address indexed account);\n",
            p.fields,p.roles,p.body,"}\n");
        string memory smoke=string.concat("// SPDX-License-Identifier: MIT\npragma solidity 0.8.30;\nimport {",name," as Draft} from \"./Draft.sol\";\n",
          "contract Stranger { function attempt(address t, bytes memory d) external returns(bool){(bool ok,)=t.call(d);return ok;} }\n",
          "contract Smoke {\n    constructor() {\n        Stranger stranger = new Stranger();\n",p.tests,"    }\n}\n");
        if(bytes(src).length>11800||bytes(smoke).length>6200)output(abi.encode("Shorten the rules or split this into smaller contracts.","","","",""));
        output(abi.encode("",p.summary,src,smoke,p.checks));
    }
    function output(bytes memory out) private pure {assembly("memory-safe"){return(add(out,32),mload(out))}}
    function good(State memory p) private pure returns(bool){return bytes(p.issue).length==0;}
    function fail(State memory p,string memory reason) private pure {
        if(good(p))p.issue=string.concat(p.line==0?"":string.concat("Rule ",dec(p.line),". "),reason);
    }
    function dec(uint v) private pure returns(string memory){
        if(v==0)return "0";uint n;for(uint a=v;a!=0;a/=10)++n;
        bytes memory b=new bytes(n);while(v>0){b[--n]=bytes1(uint8(48+v%10));v/=10;}return string(b);
    }
    function str(bytes32 w) private pure returns(string memory s){
        uint n;while(n<32&&w[n]!=0)++n;
        bytes memory b=abi.encodePacked(w);assembly("memory-safe"){mstore(b,n)}return string(b);
    }
    function lex(State memory p,bytes memory b) private pure {
        if(b.length>1536){fail(p,"Keep this under 1,536 bytes.");return;}
        bytes32 w;uint n;
        for(uint i;i<=b.length;i++){
            uint c=i==b.length?32:uint8(b[i]);
            if(c>=65&&c<=90)c+=32;
            if((c>=97&&c<=122)||(c>=48&&c<=57)||c==95){
                if(n>=28){fail(p,"Use names of up to 28 letters or digits.");return;}
                w|=bytes32(c<<(248-8*n));++n;continue;
            }
            if(n>0){p.words[p.count++]=w;w=0;n=0;}
            if(c==46||c==59||c==10||c==58||c==33)p.words[p.count++]=".";
            else if(c!=32&&c!=9&&c!=13&&c!=44&&c!=63&&c!=34){
                fail(p,"Use English words, whole numbers and periods. Use underscores for a multiword field.");return;
            }
            if(p.count>=254){fail(p,"Use fewer than 254 words.");return;}
        }
        for(uint i;i<p.count;i++){
            w=p.words[i];
            if(w=="fund"||w=="payout"||w=="payouts"||w=="etherium"||w=="payment"||w=="cash"||w=="cashback"||w=="interest"||w=="fees"||w=="royalty"||w=="revenue"||w=="dollars"||w=="refund"||w=="sale"||w=="sell"||w=="buy"||w=="tip"||w=="tips"||w=="eth"||w=="ether"||w=="wei"||w=="payments"||w=="pay"||w=="funds"||w=="money"||w=="deposit"||w=="deposits"||w=="escrow"||w=="vault"||w=="staking"||w=="stake"||w=="withdraw"||w=="withdrawals"||w=="donations"||w=="auction"||w=="crowdfunding"||w=="swap"||w=="bridge"||w=="erc20"||w=="erc721"||w=="nft"||w=="tokens"||w=="token"||w=="mint"||w=="royalties"||w=="transfer"||w=="multisig"||w=="crypto"||w=="usd"||w=="bitcoin"||w=="usdc"||w=="usdt"||w=="sol"||w=="oracle"){
                fail(p,"I cannot safely model asset custody, external protocols or live data here. Describe the nonfinancial rules separately, or open the editor for a custom implementation.");return;
            }
            if(w=="must"||w=="should"||w=="cannot"||w=="maximum"||w=="minimum"||w=="limited"||w=="unlimited"||w=="them"||w=="him"||w=="her"||w=="it"||w=="some"||w=="somebody"||w=="secret"||w=="private"||w=="anonymous"||w=="encrypted"||w=="random"||w=="automatic"||w=="automatically"||w=="except"||w=="unless"||w=="never"||w=="not"||w=="no"||w=="cannot"||w=="without"||w=="or"){
                fail(p,string.concat("I cannot safely interpret '",str(w),"'. State the permitted actions and positive conditions explicitly."));return;
            }
        }
    }
    function peek(State memory p) private pure returns(bytes32){return p.words[p.at];}
    function take(State memory p) private pure returns(bytes32){return p.words[p.at++];}
    function eat(State memory p,bytes32 w) private pure returns(bool){if(peek(p)!=w)return false;++p.at;return true;}
    function end(State memory p) private pure returns(bool){return p.at>=p.count||peek(p)==".";}
    function dummy(State memory p) private pure {eat(p,"the")||eat(p,"a")||eat(p,"an")||eat(p,"their")||eat(p,"my");}
    function digit(bytes32 w) private pure returns(bool){return w[0]>=0x30&&w[0]<=0x39;}
    function number(State memory p) private pure returns(string memory){
        bytes32 w=take(p);if(w=="one")return "1";
        uint n;while(n<32&&w[n]!=0){if(w[n]<0x30||w[n]>0x39)fail(p,"Use a whole number.");++n;}
        if(n==0||n>15||(n>1&&w[0]==0x30))fail(p,"Use 1 to 15 digits without leading zeros.");
        return str(w);
    }
    function nameOf(State memory p) private pure returns(string memory){
        bytes32 w=take(p);
        if(w[0]<0x61||w[0]>0x7a||w=="if"||w=="and"||w=="from"||w=="to"||w=="only"||w=="for"||w=="once"||w=="every"||w=="when"||w=="the"||w=="a"||w=="by"||w=="can"||w=="with"||w=="per"||w=="as"||w=="up"||w=="after"||w=="before")fail(p,"Give each field a clear name such as points or item_count.");
        return str(w);
    }
    function person(bytes32 w) private pure returns(bool){
        return w=="anyone"||w=="anybody"||w=="everyone"||w=="user"||w=="users"||w=="people"||w=="person"||w=="wallet"||w=="wallets"||w=="address"||w=="addresses"||w=="player"||w=="players"||w=="visitor"||w=="visitors"||w=="caller"||w=="callers"||w=="customer"||w=="customers"||w=="participant"||w=="participants"||w=="others"||w=="another";
    }
    function singular(string memory s) private pure returns(string memory){
        bytes memory a=bytes(s);uint n=a.length;
        if(n>2&&a[n-1]=="s"&&a[n-2]!="s")assembly("memory-safe"){mstore(a,sub(n,1))}
        return string(a);
    }
    function field(State memory p,string memory key,uint typ) private pure returns(bool fresh){
        bytes32 h=keccak256(bytes(key));
        for(uint i;i<p.used;i++)if(p.keys[i]==h){
            if(p.types[i]!=typ)fail(p,string.concat("The type or scope of ",key," changes. Use distinct field names."));return false;
        }
        if(p.used>=36){fail(p,"Too many fields.");return false;}
        p.labels[p.used]=key;p.keys[p.used]=h;p.types[p.used++]=typ;
        string memory t=typ%10==1?"uint256":typ%10==2?"bool":typ%10==3?"string":"address";
        if(typ<10)t=string.concat("mapping(address => ",t,")");
        p.fields=string.concat(p.fields,"    ",t," public ",key,";\n");return true;
    }
    function mark(State memory p,string memory key,bool write) private pure {
        bytes32 h=keccak256(bytes(key));
        for(uint i;i<p.used;i++)if(p.keys[i]==h){if(write)p.written[i]=true;else p.needed[i]=true;return;}
    }
    function role(State memory p,string memory label) private pure returns(string memory key){
        key=string.concat("role_",singular(label));p.owner=true;
        if(field(p,key,2)){
            p.roles=string.concat(p.roles,"\n    function set_",key,"(address account, bool allowed) external {\n        if (msg.sender != owner) revert Unauthorized();\n        require(account != address(0));\n        ",key,"[account] = allowed;\n        emit Action(msg.sender, msg.sig, account);\n    }\n");
            p.summary=string.concat(p.summary,"Owner grants or revokes the ",singular(label)," role.\n");
        }
    }
    function sentence(State memory p) private pure {
        Rule memory r;
        if(p.line==1){
            eat(p,"hey")||eat(p,"hi")||eat(p,"hello")||eat(p,"yo");
            eat(p,"cas")||eat(p,"casper")||eat(p,"casp3r");
            if(eat(p,"can")||eat(p,"could")||eat(p,"would")){
                if(!eat(p,"you")&&!eat(p,"u")){fail(p,"Specify who performs this action.");return;}
            }
            eat(p,"please")||eat(p,"pls");
            uint first=p.at;uint cut=first;bool found;
            while(cut<p.count&&p.words[cut]!="."&&p.words[cut]!="where"&&p.words[cut]!="that"){
                if(p.words[cut]=="can"||p.words[cut]=="may"||p.words[cut]=="must"||(cut==first+1&&opOf(p.words[cut])!=0))found=true;
                ++cut;
            }
            if(found&&p.words[first]=="please")++p.at;
            if(!found){
                eat(p,"please");if(eat(p,"i")){eat(p,"want")||eat(p,"need");eat(p,"to");}
                eat(p,"code")||eat(p,"write")||eat(p,"create")||eat(p,"make")||eat(p,"build")||eat(p,"design")||eat(p,"draft")||eat(p,"generate");
                eat(p,"me");dummy(p);eat(p,"solidity");eat(p,"smart");eat(p,"contract")||eat(p,"smartcontract");
                if(eat(p,"called")||eat(p,"named")||eat(p,"for"))dummy(p);
                uint names;string memory title;
                while(p.at<cut){
                    bytes32 w=peek(p);
                    if(w=="called"||w=="named"){title="";names=0;++p.at;continue;}
                    if(w=="contract"||w=="system"||w=="app"||w=="program"||w=="tracker"||w=="smartcontract"){++p.at;continue;}
                    if(w=="with"||w=="and"||w=="can"||w=="must"||w=="should"||w=="only"||w=="allow"||w=="lets"||w=="each"||w=="all"||w=="has"||w=="is"||w=="are"||w=="limit"||w=="max"||w=="up"||w=="at"||w=="owner"||w=="admin"||++names>3){fail(p,"Use a short project name, then put each rule in its own sentence.");return;}
                    title=string.concat(title,bytes(title).length>0?"_":"",nameOf(p));
                }
                if(names>0)p.title=title;
                if(eat(p,"where")||eat(p,"that")){eat(p,"lets")||eat(p,"allows");}else return;
            }
        }
        if(eat(p,"let")||eat(p,"allow")){dummy(p);}
        bool exclusive=eat(p,"only");
        dummy(p);eat(p,"each")||eat(p,"every")||eat(p,"any")||eat(p,"all");
        bytes32 actor=peek(p);
        if(actor=="they"){
            if(p.actor==0){fail(p,"Name the actor in the first rule.");return;}
            actor=p.actor;p.words[p.at]=actor;
        }
        p.actor=actor;
        if(actor=="owner"||actor=="admin"||actor=="administrator"||actor=="deployer"||actor=="creator"){
            ++p.at;r.who="owner";r.auth="if (msg.sender != owner) revert Unauthorized();";r.gated=true;p.owner=true;
        }else if(person(actor)){
            if(exclusive){fail(p,"Specify a named role for restricted access.");return;}
            ++p.at;r.who="any wallet";
        }else{
            string memory a=nameOf(p);
            if(peek(p)!="can"&&peek(p)!="may"&&peek(p)!="must"&&opOf(peek(p))==0){fail(p,"Start with an actor, for example 'Curators can award 5 points to users'.");return;}
            string memory key=role(p,a);
            r.who=string.concat(singular(a)," role");r.gated=true;
            r.auth=string.concat("if (!",key,"[msg.sender]) revert Unauthorized();");
        }
        if(!(eat(p,"can")||eat(p,"may")||eat(p,"to")||opOf(peek(p))!=0)){fail(p,"Use 'can' between the actor and action.");return;}
        if(eat(p,"only")&&peek(p)=="if"){fail(p,"Place the condition after the action.");return;}
        if(eat(p,"once")){fail(p,"Put the frequency after the action, for example earn 5 stars once per day.");return;}
        while(good(p)&&!end(p)){
            uint start=p.at;
            if(r.ops!=0&&peek(p)=="and"){
                uint j=p.at+1;
                if(p.words[j]=="can"||p.words[j]=="may"){p.words[p.at]=".";p.words[j]=actor;break;}
                if(p.words[j]=="only")++j;
                if(p.words[j]=="the")++j;
                if(p.words[j+1]=="can"||p.words[j+1]=="may"){p.words[p.at]=".";break;}
            }
            if(eat(p,"if")||eat(p,"when")||eat(p,"while"))condition(p,r);
            else if(eat(p,"once"))frequency(p,r);
            else if(peek(p)=="each"||peek(p)=="per"||peek(p)=="daily"||peek(p)=="weekly"||peek(p)=="hourly"||peek(p)=="every")frequency(p,r);
            else if(eat(p,"after")||eat(p,"before")||eat(p,"within")){bool later=p.words[p.at-1]=="after";deadline(p,r,later);}
            else if(eat(p,"up")){if(!eat(p,"to"))fail(p,"Use 'up to' followed by a number.");cap(p,r);}
            else if(eat(p,"capped")){eat(p,"at");cap(p,r);}
            else{
                if(r.ops>0&&peek(p)=="and"&&(p.words[p.at+1]=="if"||p.words[p.at+1]=="before"||p.words[p.at+1]=="after")){++p.at;continue;}
                if(r.ops>0&&!(eat(p,"and")||eat(p,"then")||eat(p,"to")||eat(p,"for"))){fail(p,string.concat("What should '",str(peek(p)),"' do? Use one field name per action and separate rules with periods."));return;}
                if(++r.ops>4){fail(p,"Use up to four effects per action.");return;}
                effect(p,r);
            }
            if(p.at==start){fail(p,"Please describe the action in simpler steps.");return;}
        }
        if(good(p))finish(p,r);
    }
    function clause(Rule memory r,string memory line) private pure {r.guards=string.concat(r.guards,"        ",line,"\n");}
    function explain(Rule memory r,string memory line) private pure {r.explain=string.concat(r.explain,bytes(r.explain).length>0?"; ":"",line);}
    function duration(State memory p) private pure returns(string memory){
        if(eat(p,"daily"))return "1 days";
        if(eat(p,"weekly"))return "1 weeks";
        if(eat(p,"hourly"))return "1 hours";
        string memory n=(digit(peek(p))||peek(p)=="one")?number(p):"1";
        if(keccak256(bytes(n))==keccak256("0"))fail(p,"Set a positive time interval.");
        bytes32 u=take(p);
        string memory unit=u=="day"||u=="days"?" days":u=="week"||u=="weeks"?" weeks":u=="hour"||u=="hours"?" hours":u=="minute"||u=="minutes"?" minutes":u=="second"||u=="seconds"?" seconds":"";
        if(bytes(unit).length==0)fail(p,"Use days, weeks, hours, minutes or seconds.");
        return string.concat(n,unit);
    }
    function frequency(State memory p,Rule memory r) private pure {
        if(r.repeat||bytes(r.fn).length==0){fail(p,"Put one frequency limit after the action.");return;}
        r.repeat=true;
        bool per=eat(p,"per")||eat(p,"a")||eat(p,"every")||eat(p,"each");
        bool wallet=per&&person(peek(p));
        if(wallet)++p.at;
        if((per&&!wallet)||peek(p)=="daily"||peek(p)=="weekly"||peek(p)=="hourly"||eat(p,"every")){
            string memory span=duration(p);string memory key=string.concat("next_",r.fn);
            field(p,key,1);clause(r,string.concat("require(block.timestamp >= ",key,"[msg.sender], \"Cooldown\");"));
            r.code=string.concat(r.code,"        ",key,"[msg.sender] = block.timestamp + ",span,";\n");
            explain(r,string.concat("caller cooldown ",span));
        }else{
            string memory key=string.concat("used_",r.fn);field(p,key,2);
            clause(r,string.concat("require(!",key,"[msg.sender], \"Already used\");"));
            r.code=string.concat(r.code,"        ",key,"[msg.sender] = true;\n");
            explain(r,"once per caller");
        }
    }
    function deadline(State memory p,Rule memory r,bool afterStart) private pure {
        string memory span=duration(p);p.time=true;
        if(afterStart)r.blocked=true;
        clause(r,string.concat("require(block.timestamp ",afterStart?">=":"<"," startedAt + ",span,", \"Outside window\");"));
        explain(r,string.concat(afterStart?"opens after ":"closes after ",span," from deployment"));
    }
    function cap(State memory p,Rule memory r) private pure {
        if(bytes(r.first).length==0){fail(p,"Place the cap after a numeric field.");return;}
        string memory limit=number(p);if(keccak256(bytes(limit))==keccak256("0"))r.hard=true;
        r.code=string.concat(r.code,"        require(",r.first," <= ",limit,", \"Cap exceeded\");\n");
        explain(r,string.concat("cap ",r.first," at ",limit));r.hard=true;
    }
    function scope(State memory p) private pure returns(bool){return eat(p,"global")||eat(p,"shared")||eat(p,"total");}
    function condition(State memory p,Rule memory r) private pure {
        eat(p,"they")||eat(p,"user")||eat(p,"caller");eat(p,"have")||eat(p,"has")||eat(p,"their");
        dummy(p);
        bool shared=scope(p);bool leading=peek(p)=="at";
        string memory op;string memory val;string memory label;
        if(!leading){label=nameOf(p);eat(p,"is")||eat(p,"are");}
        if(eat(p,"at")){
            if(eat(p,"least"))op=">=";else if(eat(p,"most"))op="<=";else fail(p,"Use at least or at most.");
        }else if(eat(p,"above")||eat(p,"over")||eat(p,"greater")||eat(p,"more")){eat(p,"than");op=">";}
        else if(eat(p,"below")||eat(p,"under")||eat(p,"less")){eat(p,"than");op="<";}
        else {eat(p,"equals")||eat(p,"exactly");op="==";}
        uint typ=1;
        if(eat(p,"true")||eat(p,"false")){val=str(p.words[p.at-1]);typ=2;if(keccak256(bytes(op))!=keccak256("=="))fail(p,"Use true or false for a switch.");}
        else val=number(p);
        if(leading)label=nameOf(p);
        string memory key=string.concat("v_",label);
        field(p,key,typ+(shared?10:0));mark(p,key,false);string memory refName=string.concat(key,shared?"":"[msg.sender]");
        string memory expression=string.concat(refName," ",op," ",val);
        clause(r,string.concat("require(",expression,", \"Condition failed\");"));explain(r,string.concat("requires ",expression));r.hard=true;
    }
    function opOf(bytes32 w) private pure returns(uint){
        if(w=="add"||w=="increase"||w=="award"||w=="give"||w=="grant"||w=="earn"||w=="increment"||w=="collect"||w=="claim"||w=="gain"||w=="credit"||w=="count"||w=="boost"||w=="receive"||w=="accrue"||w=="raise"||w=="depositpoints")return 1;
        if(w=="spend"||w=="decrease"||w=="redeem"||w=="deduct"||w=="subtract"||w=="decrement"||w=="use"||w=="consume"||w=="burn"||w=="lose"||w=="reduce"||w=="remove")return 2;
        if(w=="set"||w=="update"||w=="reset"||w=="clear"||w=="change"||w=="adjust"||w=="record"||w=="enter"||w=="log")return 3;
        if(w=="enable"||w=="activate"||w=="open"||w=="approve"||w=="mark"||w=="unlock"||w=="verify"||w=="flag"||w=="allow"||w=="confirm"||w=="complete"||w=="publish")return 4;
        if(w=="disable"||w=="close"||w=="deactivate"||w=="revoke"||w=="unmark"||w=="lock"||w=="reject"||w=="block"||w=="unflag"||w=="cancel"||w=="unverify")return 5;
        if(w=="register"||w=="join"||w=="attend"||w=="signup"||w=="enroll"||w=="reserve"||w=="checkin"||w=="book"||w=="sign")return 6;
        if(w=="submit"||w=="post"||w=="save"||w=="write"||w=="store"||w=="upload"||w=="send"||w=="file"||w=="share")return 7;
        if(w=="assign")return 8;
        return 0;}
    function effect(State memory p,Rule memory r) private pure {
        bytes32 verb=take(p);uint op=opOf(verb);
        if(verb=="check"&&eat(p,"in")){verb="checkin";op=6;}
        if(verb=="get"||verb=="gather"||verb=="accumulate")op=1;
        if(op==0&&r.ops==1&&peek(p)=="to"&&opOf(p.words[p.at+1])!=0&&verb[0]>=0x61&&verb[0]<=0x7a){
            r.fn=string.concat("act_",str(verb));++p.at;verb=take(p);op=opOf(verb);
        }
        if(op==0&&r.ops>1&&(verb=="get"||verb=="receive"))op=1;
        if(op==0&&(verb=="a"||verb=="an"||digit(verb))&&r.ops>1){--p.at;verb="earn";op=1;}
        if(op==0&&r.ops>1&&p.words[p.at-2]=="for"&&verb[0]>=0x61&&verb[0]<=0x7a&&r.debit){--p.at;verb="earn";op=1;}
        if(op==0){fail(p,string.concat("What should '",str(verb),"' change? Try add, spend, set, submit, enable, disable or register."));return;}
        dummy(p);
        bool shared=scope(p);
        if(op==6&&peek(p)=="to"&&opOf(p.words[p.at+1])!=6&&eat(p,"to")){
            r.fn=string.concat("act_",str(verb));effect(p,r);return;
        }
        bool perAction=op==6;
        string memory qty;
        if(op<=3&&(digit(peek(p))||peek(p)=="one")){
            qty=number(p);eat(p,"to")||eat(p,"from");if(scope(p))shared=true;
        }
        string memory label;
        if(perAction&&(peek(p)=="per"||peek(p)=="each"||peek(p)=="and"||end(p)||peek(p)=="once"||peek(p)=="if"||peek(p)=="before"||peek(p)=="after"||peek(p)=="daily"||peek(p)=="every"))label=str(verb);
        else label=nameOf(p);
        if(!good(p))return;
        if(op==1&&r.ops>1&&r.debit&&bytes(qty).length==0&&verb=="earn")qty="1";
        if(bytes(r.fn).length==0)r.fn=keccak256(bytes(label))==keccak256(bytes(str(verb)))?string.concat("act_",label):string.concat("act_",str(verb),"_",label);
        if(op<=3&&bytes(qty).length==0){
            if(eat(p,"by"))qty=number(p);
            else if((peek(p)=="to"||peek(p)=="at")&&(digit(p.words[p.at+1])||p.words[p.at+1]=="one")){++p.at;qty=number(p);}
        }
        uint typ=op<=3?1:op==4||op==5||op==6?2:op==7?3:4;
        string memory rhs;
        if(op==7&&eat(p,"as")){if(!eat(p,"text")&&!eat(p,"string"))fail(p,"Use a text field for submissions.");}
        if(op==3&&(peek(p)=="true"||peek(p)=="false")){typ=2;rhs=str(take(p));}
        else if(op==3&&eat(p,"as")){
            if(eat(p,"text")||eat(p,"string")){op=7;typ=3;}
            else if(eat(p,"address")){op=8;typ=4;}
            else if(!eat(p,"number"))fail(p,"Set the type to text, address or number.");
        }
        bool other;
        bytes32 objectWord=p.words[p.at-1];
        bool isRole=objectWord=="members"||objectWord=="moderators"||objectWord=="judges"||objectWord=="curators"||objectWord=="reviewers"||objectWord=="teachers"||objectWord=="staff";
        if(isRole&&bytes(qty).length==0&&(verb=="add"||verb=="remove"||verb=="approve"||verb=="grant"||verb=="revoke")){
            if(keccak256(bytes(r.who))!=keccak256("owner")||shared){fail(p,"Use the owner for assigning roles.");return;}
            op=(verb=="remove"||verb=="revoke")?5:4;typ=2;r.roleAdmin=true;other=true;
        }
        if((peek(p)=="for"||peek(p)=="to"||peek(p)=="from")&&opOf(p.words[p.at+1])==0&&!digit(p.words[p.at+1])&&p.words[p.at+1]!="one"){
            uint saved=p.at++;dummy(p);
            if(person(peek(p))){other=true;++p.at;if(p.words[p.at-1]=="another")eat(p,"user")||eat(p,"wallet")||eat(p,"address")||eat(p,"player");}
            else p.at=saved;
        }
        if((verb=="award"||verb=="give"||verb=="grant"||verb=="deduct"||verb=="revoke"||verb=="approve")&&r.gated&&!shared)other=true;
        if(other&&(!r.gated||shared)){fail(p,"Only the owner or a named role can change someone else's record. Specify that actor.");return;}
        if(other)r.target=true;
        if((verb=="grant"||verb=="award"||verb=="give"||verb=="revoke"||verb=="approve")&&!r.gated){
            fail(p,"Name the role that can grant, approve or award. Use earn or claim for a public action.");return;
        }
        string memory key=r.roleAdmin?string.concat("role_",singular(label)):string.concat("v_",label);
        field(p,key,typ+(shared?10:0));mark(p,key,op!=2);
        string memory index=shared?"":other?"[account]":"[msg.sender]";
        string memory refName=string.concat(key,index);
        string memory operator="=";
        if(typ==1){
            if(op==1)operator="+=";
            if(op==2){operator="-=";r.debit=r.ops==1;r.blocked=true;}
            if(bytes(qty).length==0){
                if(verb=="reset"||verb=="clear")qty="0";
                else if(verb=="get"||verb=="increment"||verb=="decrement"||verb=="count"||verb=="collect"||verb=="claim"||verb=="earn")qty="1";
                else {qty="amount";r.amount=true;}
            }
            if((verb=="reset"||verb=="clear")&&keccak256(bytes(qty))!=keccak256("0"))fail(p,"A reset must set the value to zero.");
            if(op<=2&&keccak256(bytes(qty))==keccak256("0"))fail(p,"Use a positive amount for a change.");
            rhs=qty;r.first=refName;
        }else if(typ==2){
            if(bytes(rhs).length==0)rhs=op==5?"false":"true";
            if(perAction)r.onceCheck=string.concat("require(!",refName,", \"Already registered\");");
        }else if(typ==3){rhs="value";r.text=true;}
        else rhs="msg.sender";
        if(r.roleAdmin&&r.ops>1)fail(p,"Put role grants and removals in separate actions.");
        r.code=string.concat(r.code,"        ",refName," ",operator," ",rhs,";\n");
        explain(r,string.concat(refName," ",operator," ",rhs));
        if(keccak256(bytes(rhs))==keccak256("amount"))explain(r,"amount chosen by caller");
        if(typ==3)explain(r,"replace text, 1-280 bytes");
        if(r.ops==1){
            string memory get=string.concat("t.",key,"(",shared?"":other?"address(1)":"address(this)",")");
            string memory want=keccak256(bytes(rhs))==keccak256("amount")?"1":typ==4?"address(this)":rhs;
            r.test=typ==3?string.concat("require(keccak256(bytes(",get,")) == keccak256(\"sample\"));"):string.concat("require(",get," == ",want,");");
        }else r.test="";
    }
    function param(Rule memory r,string memory decl,string memory sample) private pure {
        string memory sep=bytes(r.args).length==0?"":", ";
        r.args=string.concat(r.args,sep,decl);
        r.sample=string.concat(r.sample,sep,sample);
    }
    function finish(State memory p,Rule memory r) private pure {
        if(r.repeat&&r.target){fail(p,"Specify a separate claim action. Timing for a caller and a selected account is ambiguous.");return;}
        if(r.roleAdmin&&r.ops>1){fail(p,"Use a separate action for roles.");return;}
        if(r.ops==0){fail(p,"State which field this action changes.");return;}
        bytes32 id=keccak256(bytes(r.fn));
        for(uint i;i<p.rules;i++)if(p.fns[i]==id){fail(p,"Two actions have the same name. Give them distinct verbs or fields.");return;}
        p.fns[p.rules++]=id;
        if(!r.repeat&&bytes(r.onceCheck).length!=0)clause(r,r.onceCheck);
        if(r.target){param(r,"address account","address(1)");clause(r,"require(account != address(0), \"Zero address\");");}
        if(r.amount){param(r,"uint256 amount","1");clause(r,"require(amount != 0, \"Zero amount\");");}
        if(r.text){param(r,"string calldata value","\"sample\"");clause(r,"require(bytes(value).length > 0 && bytes(value).length <= 280, \"Use 1-280 bytes\");");}
        p.body=string.concat(p.body,"\n    function ",r.fn,"(",r.args,") external {\n",
            r.gated?string.concat("        ",r.auth,"\n"):"",r.guards,r.code,
            "        emit Action(msg.sender, msg.sig, ",r.target?"account":"msg.sender",");\n    }\n");
        p.summary=string.concat(p.summary,r.who," - ",r.explain,"\n");
        string memory call=string.concat("abi.encodeCall(t.",r.fn,", (",r.sample,"))");
        string memory test;string memory note;
        if(r.gated){
            test=string.concat("require(!stranger.attempt(address(t), ",call,"));");
            note="Unprivileged call rejected";
        }
        if(!r.hard&&(!r.gated||keccak256(bytes(r.who))==keccak256("owner"))){
            if(r.blocked){
                if(r.ops==1)test=string.concat(test,"\n            (bool ok,) = address(t).call(",call,"); require(!ok);");
                if(r.ops==1)note="Initial action rejected";
            }else{
                test=string.concat(test,"\n            t.",r.fn,"(",r.sample,"); ",r.test);
                note=r.gated?"Owner succeeds and stranger is rejected":"Initial action succeeds";
                if(r.repeat){test=string.concat(test,"\n            (bool ok,) = address(t).call(",call,"); require(!ok);");note=string.concat(note,", immediate repeat rejected");}
            }
        }
        if(bytes(test).length==0&&r.debit&&r.ops>1&&!r.hard&&bytes(r.first).length>0){
            test=string.concat("(bool ok,) = address(t).call(",call,"); require(!ok);");note="Unaffordable initial action rejected";
        }
        if(bytes(test).length>0){
            p.tests=string.concat(p.tests,"        {\n            Draft t = new Draft();\n            ",test,"\n        }\n");
            p.checks=string.concat(p.checks,r.fn," - ",note,"\n");
        }
    }
}
