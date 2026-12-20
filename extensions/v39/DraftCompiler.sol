// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Feasibility experiment only. Exact, narrow subset of Composer38 output.
/// No calls, deployment, money handling or external dependencies. Returns raw init and runtime.
/// Storage is one slot per field. Failed checks revert without a Solidity reason string.
contract DraftCompiler {
    error Unsupported(uint offset);
    struct Parser {
        bytes src; uint pos; bytes code; bytes init;
        bytes32[40] names; uint[40] kinds; uint count;
        bytes4[64] signatures; uint num;
        bool textChecked; bool hasText; bool target; bool amount; bool allowed;
    }
    function eat(Parser memory p,string memory expect) private pure returns(bool) {
        bytes memory src=p.src;
        uint i=p.pos;uint len=bytes(expect).length;
        if(i+len>src.length)return false;
        bool ok;
        assembly ("memory-safe") {
            ok:=eq(keccak256(add(add(src,32),i),len),keccak256(add(expect,32),len))
        }
        if(ok)p.pos+=len;
        return ok;
    }
    function need(Parser memory p,string memory s) private pure {
        if(!eat(p,s)) revert Unsupported(p.pos);
    }
    function ident(Parser memory p) private pure returns(bytes memory v){
        uint start=p.pos;
        while(p.pos<p.src.length){
            uint c=uint8(p.src[p.pos]);
            if(!(c>=97&&c<=122||c>=65&&c<=90||c==95||p.pos!=start&&c>=48&&c<=57))break;
            p.pos++;
        }
        uint n=p.pos-start;
        if(n==0||n>96)revert Unsupported(start);
        bytes memory src=p.src;
        v=new bytes(n);
        assembly ("memory-safe"){mcopy(add(v,32),add(add(src,start),32),n)}
    }
    function num(Parser memory p) private pure returns(uint v){
        uint start=p.pos;
        while(p.pos<p.src.length){
            uint c=uint8(p.src[p.pos]);
            if(c<48||c>57)break;
            v=10*v+c-48;p.pos++;
        }
        if(start==p.pos||p.pos>start+1&&p.src[start]==0x30)revert Unsupported(start);
    }
    function push(uint v) private pure returns(bytes memory){
        if(v<=255)return abi.encodePacked(hex"60",uint8(v));
        if(v<=type(uint32).max)return abi.encodePacked(hex"63",uint32(v));
        return abi.encodePacked(hex"7f",v);
    }
    function duration(Parser memory p) private pure returns(bytes memory) {
        uint t=num(p);
        uint u=eat(p," days")?86400:eat(p," hours")?3600:eat(p," weeks")?604800:eat(p," minutes")?60:eat(p," seconds")?1:0;
        if(u==0)revert Unsupported(p.pos);
        return push(t*u);
    }
    // Slot 0 is unused. For mappings hash the left-padded address and the field slot.
    function key(uint field,bytes memory addr) private pure returns(bytes memory){
        if(addr.length==0)return push(field);
        return bytes.concat(addr,hex"5f52",push(field),hex"60205260405f20");
    }
    function resolve(Parser memory p,bytes memory name) private pure returns(uint){
        bytes32 h=keccak256(name);
        for(uint i=1;i<=p.count;++i)if(p.names[i]==h)return i;
        revert Unsupported(p.pos);
    }
    function ref(Parser memory p) private pure returns(bytes memory loc,uint typ){
        uint i=resolve(p,ident(p));
        typ=p.kinds[i];
        if(typ<10)return (push(i),typ);
        if(eat(p,"[msg.sender]"))return (key(i,hex"33"),typ-10);
        if(!p.target)revert Unsupported(p.pos);
        need(p,"[account]");return (key(i,hex"600435"),typ-10);
    }
    function addFunction(Parser memory p,bytes memory sig,bytes memory body,uint args) private pure {
        bytes4 id=bytes4(keccak256(sig));
        for(uint i;i<p.num;i++)if(p.signatures[i]==id)revert Unsupported(p.pos);
        p.signatures[p.num++]=id;
        if(args>0)body=bytes.concat(push(4+32*args),hex"361061000457",body);
        // DUP1, push selector, EQ, ISZERO, PUSH2 next, JUMPI, POP, function body.
        uint next=p.code.length+13+body.length;
        require(next<24576);
        p.code=abi.encodePacked(p.code,hex"8063",id,hex"141561",uint16(next),hex"5750",body,hex"5b");
    }
    function declare(Parser memory p,bytes memory name,uint kind) private pure {
        uint i=++p.count;
        p.names[i]=keccak256(name);
        if(resolve(p,name)!=i)revert Unsupported(p.pos);
        p.kinds[i]=kind;
        bytes memory get;
        if(kind>=10){
            // Reject addresses with nonzero high bits.
            get=bytes.concat(hex"60043560a01c61000457",key(i,hex"600435"));
        }else get=push(i);
        if(kind%10==4)get=readText(get);
        else get=bytes.concat(get,hex"545f5260205ff3");
        if(kind>=10)addFunction(p,bytes.concat(name,"(address)"),get,1);
        else addFunction(p,bytes.concat(name,"()"),get,0);
    }
    // Text is length plus up to nine data slots at keccak256(slot).
    // External ABI matches a Solidity string getter. Storage is deliberately independent.
    function readText(bytes memory loc) private pure returns(bytes memory r){
        r=bytes.concat(loc,hex"80546020525f5260205f2060205f52");
        for(uint i=0;i<9;i++)r=bytes.concat(r,hex"80",push(i),hex"0154",push(64+32*i),hex"52");
        return bytes.concat(r,hex"50602051601f0160051c60051b6040015ff3");
    }
    function storeText(bytes memory loc) private pure returns(bytes memory r){
        r=bytes.concat(loc,hex"8060243590555f5260205f206024356044604037");
        for(uint i=0;i<9;i++)r=bytes.concat(r,hex"80",push(i),hex"01",push(64+32*i),hex"519055");
        return bytes.concat(r,hex"50");
    }
    function compile(string calldata source) external pure returns(bytes memory init,bytes memory runtime) {
        require(bytes(source).length<=11800);
        Parser memory p;p.src=bytes(source);
        // Fixed revert destination at pc=4. Check nonpayable and at least four selector bytes.
        p.code=hex"610008565b5f5ffd5b346100045760043610610004575f3560e01c";
        need(p,"// SPDX-License-Identifier: MIT\npragma solidity 0.8.30;\n\n/// @notice Unreviewed CASP3R draft. Storage and actions are public.\ncontract Cas_");
        ident(p);need(p," {\n");
        if(eat(p,"    address public owner = msg.sender; // Original deployer\n    error Unauthorized();\n")){
            declare(p,"owner",3);p.init=hex"33600155";
        }
        if(eat(p,"    uint256 public startedAt = block.timestamp;\n")){
            declare(p,"startedAt",1);p.init=bytes.concat(p.init,hex"42",push(p.count),hex"55");
        }
        need(p,"    event Action(address indexed caller, bytes4 indexed selector, address indexed account);\n");
        while(eat(p,"    ")){
            bool map=eat(p,"mapping(address => ");
            uint typ=eat(p,"uint256")?1:eat(p,"bool")?2:eat(p,"address")?3:eat(p,"string")?4:0;
            if(typ==0)revert Unsupported(p.pos);
            if(map)need(p,")");
            need(p," public ");
            bytes memory name=ident(p);
            if(bytes2(name)!="v_"&&bytes5(name)!="role_"&&bytes5(name)!="next_"&&bytes5(name)!="used_")revert Unsupported(p.pos);
            declare(p,name,typ+(map?10:0));need(p,";\n");
        }
        while(eat(p,"\n    function "))action(p);
        need(p,"}\n");
        if(p.pos!=p.src.length||p.num<=p.count)revert Unsupported(p.pos);
        runtime=bytes.concat(p.code,hex"5f5ffd");
        require(runtime.length<=24576);
        init=abi.encodePacked(p.init,hex"61",uint16(runtime.length),hex"61",uint16(p.init.length+13),hex"5f3961",uint16(runtime.length),hex"5ff3",runtime);
    }
    function literal(Parser memory p,uint typ) private pure returns(bytes memory){
        if(typ==1){
            if(p.amount&&eat(p,"amount"))return pushArg(p.target?36:4);
            if(eat(p,"block.timestamp + "))return bytes.concat(hex"42",duration(p),hex"810180911161000457");
            return push(num(p));
        }
        if(typ==2){
            if(eat(p,"true"))return hex"6001";
            if(eat(p,"false"))return hex"5f";
            if(p.allowed&&eat(p,"allowed"))return hex"602435";
        }
        if(typ==3){
            if(eat(p,"msg.sender"))return hex"33";
            if(p.target&&eat(p,"account"))return hex"600435";
        }
        revert Unsupported(p.pos);
    }
    function pushArg(uint offset) private pure returns(bytes memory){return bytes.concat(push(offset),hex"35");}
    function check(Parser memory p) private pure returns(bytes memory code){
        if(eat(p,"if (msg.sender != owner) revert Unauthorized();")){
            return bytes.concat(push(resolve(p,"owner")),hex"5433141561000457");
        }
        if(eat(p,"if (!")){
            (bytes memory loc,uint typ)=ref(p);require(typ==2);
            need(p,") revert Unauthorized();");
            return bytes.concat(loc,hex"541561000457");
        }
        need(p,"require(");
        if(p.hasText&&eat(p,'bytes(value).length > 0 && bytes(value).length <= 280, "Use 1-280 bytes");')){
            p.textChecked=true;
            // Canonical offset, nonempty, bounded length, and complete data.
            return hex"600435602014156100045760243515610004576101186024351161000457602435604401361061000457";
        }
        if(p.target&&eat(p,"account != address(0)"))code=hex"600435";
        else if(p.amount&&eat(p,"amount != 0"))code=pushArg(p.target?36:4);
        else if(eat(p,"!")){
            (bytes memory loc,uint typ)=ref(p);require(typ==2);
            code=bytes.concat(loc,hex"5415");
        }else{
            uint typ;
            if(eat(p,"block.timestamp")){code=hex"42";typ=1;}
            else{(code,typ)=ref(p);code=bytes.concat(code,hex"54");}
            // Comparisons consume rhs at the top of the stack.
            bytes memory op;
            if(eat(p," == "))op=hex"14";
            else if(eat(p," != "))op=hex"1415";
            else if(typ==1&&eat(p," >= "))op=hex"1115";
            else if(typ==1&&eat(p," <= "))op=hex"1015";
            else if(typ==1&&eat(p," > "))op=hex"10";
            else if(typ==1&&eat(p," < "))op=hex"11";
            else revert Unsupported(p.pos);
            bytes memory rhs;
            if(typ==1&&eat(p,"startedAt + "))rhs=bytes.concat(push(resolve(p,"startedAt")),hex"54",duration(p),hex"810180911161000457");
            else if(typ==1&&p.src[p.pos]>0x61){
                uint t;(rhs,t)=ref(p);require(t==typ);rhs=bytes.concat(rhs,hex"54");
            }else rhs=literal(p,typ);
            code=bytes.concat(code,rhs,op);
        }
        if(eat(p,", \"")){
            while(p.pos<p.src.length&&p.src[p.pos]!=0x22){
                uint c=uint8(p.src[p.pos++]);require(c>=32&&c<=126&&c!=92);
            }
            need(p,"\"");
        }
        need(p,");");
        return bytes.concat(code,hex"1561000457");
    }
    function writeField(Parser memory p) private pure returns(bytes memory out){
        if(p.src[p.pos]==0x6f||p.src[p.pos]==0x73)revert Unsupported(p.pos);
        (bytes memory loc,uint typ)=ref(p);
        if(typ==4){
            if(!p.hasText||!p.textChecked)revert Unsupported(p.pos);
            need(p," = value;");return storeText(loc);
        }
        if(eat(p," = "))out=bytes.concat(loc,literal(p,typ));
        else {
            require(typ==1);
            bool plus=eat(p," += ");if(!plus)need(p," -= ");
            out=bytes.concat(loc,hex"8054",literal(p,typ));
            // Addition checks sum < prior. Subtraction checks rhs > prior before SUB.
            if(plus)out=bytes.concat(out,hex"810180911161000457");
            else out=bytes.concat(out,hex"818111610004579003");
        }
        need(p,";");return bytes.concat(out,hex"9055");
    }
    function action(Parser memory p) private pure {
        bytes memory name=ident(p);
        if(bytes4(name)!="act_"&&bytes9(name)!="set_role_")revert Unsupported(p.pos);
        need(p,"(");
        p.hasText=false;p.textChecked=false;p.target=eat(p,"address account");
        p.amount=false;p.allowed=false;
        bytes memory args;bytes memory body;
        if(p.target){
            args="address";body=hex"60043560a01c61000457";
            if(eat(p,", bool allowed")){
                p.allowed=true;args="address,bool";body=bytes.concat(body,hex"60016024351161000457");
            }else if(eat(p,", uint256 amount")){
                p.amount=true;args="address,uint256";
            }
        }else if(eat(p,"uint256 amount")){p.amount=true;args="uint256";}
        else if(eat(p,"string calldata value")){p.hasText=true;args="string";}
        need(p,") external {\n");
        while(true){
            need(p,"        ");
            if(eat(p,"emit Action(msg.sender, msg.sig, "))break;
            if(p.src[p.pos]==0x69||p.src[p.pos]==0x72&&p.src[p.pos+1]==0x65)body=bytes.concat(body,check(p));
            else body=bytes.concat(body,writeField(p));
            need(p,"\n");
        }
        need(p,p.target?"account);\n    }\n":"msg.sender);\n    }\n");
        bytes memory sig=bytes.concat(name,"(",args,")");
        bytes memory account=hex"33";if(p.target)account=hex"600435";
        body=abi.encodePacked(body,account,hex"7f",bytes32(bytes4(keccak256(sig))),hex"337f",keccak256("Action(address,bytes4,address)"),hex"5f5fa400");
        addFunction(p,sig,body,(p.target?1:0)+(p.allowed||p.amount||p.hasText?1:0));
    }
}
