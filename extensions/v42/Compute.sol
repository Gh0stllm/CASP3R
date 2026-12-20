// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

// Read-only constructor programs. Results are returned directly to eth_call.
contract Compute {
    address constant PIPE=0xbF7c1e48a0fC1a3B35d6381D513713Cec29aB98F;
    bytes32 constant PIN=0x92932ddcafda59061434edf892eb3fca275149254def02f92ec25009b35dec7a;
    function calc(int[] memory a) private pure returns(string memory) {
        int[] memory stack=new int[](a.length);
        uint n;
        for(uint i=0;i<a.length;i++){
            int op=a[i];
            if(op==0){stack[n++]=a[++i];continue;}
            if(op==6){stack[n-1]=-stack[n-1];continue;}
            int b=stack[--n];int x=stack[n-1];
            if(op==1)x+=b;
            else if(op==2)x-=b;
            else if(op==3)x*=b;
            else if(op==4||op==5){
                if(b==0)return "Division by zero is undefined.";
                if(op==4&&x%b!=0)return "This expression requires fractional arithmetic. I can evaluate exact integer operations here.";
                x=op==4?x/b:x%b;
            }else revert();
            require(x>=-1e54 && x<=1e54);
            stack[n-1]=x;
        }
        require(n==1);
        return stack[0]<0?string.concat("-",dec(uint(-stack[0]))):dec(uint(stack[0]));
    }
    function dec(uint n) private pure returns(string memory){
        uint len=1;
        for(uint x=n;x>=10;x/=10)len++;
        bytes memory b=new bytes(len);
        do{b[--len]=bytes1(uint8(n%10+48));n/=10;}while(n!=0);
        return string(b);
    }
    // Directed comparisons, small to large. Infer all reachable comparisons.
    function order(int[] memory a,string[] memory s) private pure returns(string memory){
        uint n=s.length-1;require(n>1&&n<=20);
        uint[] memory reach=new uint[](n);
        for(uint i=1;i<a.length;i+=2)reach[uint(a[i])]|=1<<uint(a[i+1]);
        for(uint k=0;k<n;k++)for(uint i=0;i<n;i++)if((reach[i]&(1<<k))!=0)reach[i]|=reach[k];
        uint mask=(1<<n)-1;
        uint chosen;
        for(uint i=0;i<n;i++){
            if(reach[i]&(1<<i)!=0)return "Those comparisons contradict each other.";
            uint others=mask^(1<<i);
            if(a[0]==0&&reach[i]==others)chosen=i+1;
            if(a[0]==1){
                uint incoming;
                for(uint j=0;j<n;j++)if(reach[j]&(1<<i)!=0)incoming|=1<<j;
                if(incoming==others)chosen=i+1;
            }
        }
        if(chosen==0)return "The comparisons leave more than one possible answer.";
        string memory out=string.concat(s[chosen-1]," is ",s[n],". ");
        for(uint i=1;i<a.length;i+=2)out=string.concat(out,i==1?"":" and ",s[uint(a[i])]," ranks below ",s[uint(a[i+1])]);
        return string.concat(out,".");
    }
    // Longest path with precedence constraints. Independent tasks can overlap.
    function schedule(int[] memory a,string[] memory s) private pure returns(string memory){
        uint n=s.length-1;
        require(n>0&&n<=16&&a.length==n*2);
        uint[] memory done=new uint[](n);
        uint mask;uint end;string memory lines;
        for(uint round=0;round<n;round++){
            uint prev=mask;
            for(uint i=0;i<n;i++){
                uint deps=uint(a[2*i+1]);
                if((mask&(1<<i))!=0||(mask&deps)!=deps)continue;
                uint start;
                for(uint j=0;j<n;j++)if(deps&(1<<j)!=0&&start<done[j])start=done[j];
                done[i]=start+uint(a[2*i]);
                if(done[i]>end)end=done[i];
                mask|=1<<i;
                lines=string.concat(lines,"\n",s[i],"  ",dec(start)," to ",dec(done[i]));
            }
            if(mask==(1<<n)-1)break;
            if(mask==prev)return "The dependencies contain a cycle. No valid finish time exists.";
        }
        return string.concat(dec(end)," ",s[n],". Independent tasks can run in parallel. Each dependent task starts when its last prerequisite finishes.",lines);
    }
    function fields(string[] memory s) private pure returns(string memory out){
        require(s.length>0&&s.length<=48&&s.length%2==0);
        out="{";
        for(uint i=0;i<s.length;i+=2){
            for(uint j=0;j<i;j+=2)require(keccak256(bytes(s[i]))!=keccak256(bytes(s[j])));
            out=string.concat(out,i>0?",":"",s[i],":",s[i+1]);
        }
        return string.concat(out,"}");
    }
    function python(int[] memory a,string[] memory s) private pure returns(string memory){
        string memory arg=a[1]==1?"set(values)":"values";
        string memory seq=string.concat("sorted(",arg,a[2]==1?", reverse=True)":")");
        string memory body;
        if(a[0]==0)body=string.concat("items = ",seq,"\n    return items[",dec(uint(a[3])-1),"] if len(items) >= ",dec(uint(a[3]))," else None");
        else if(a[0]==1)body=string.concat("return ",seq,"[:",dec(uint(a[3])),"]");
        else if(a[0]==2)body=string.concat("return ",seq);
        else if(a[0]==5)body=string.concat("items = sorted(",arg,")\n    n = len(items)\n    if not n:\n        return None\n    mid = n // 2\n    return items[mid] if n % 2 else (items[mid - 1] + items[mid]) / 2");
        else if(a[0]==6)body=string.concat("items = list(",arg,")\n    return sum(items) / len(items) if items else None");
        else body=string.concat("return ",a[0]==3?"sum(":"len(",arg,")");
        return string.concat("def ",s[0],"(values):\n    ",body,"\n");
    }
    constructor(uint kind,int[] memory a,string[] memory s){
        require(PIPE.codehash==PIN&&a.length<=128&&s.length<=48);
        string memory out;
        if(kind==1)out=calc(a);
        else if(kind==2)out=order(a,s);
        else if(kind==3)out=schedule(a,s);
        else if(kind==4)out=fields(s);
        else if(kind==5)out=python(a,s);
        else if(kind==6){
            bool yes=a[0]==0?block.number%2==0:a[0]==1?block.number%2==1:a[0]==2?block.number>uint(a[1]):block.number<uint(a[1]);
            out=string.concat(yes?s[0]:s[1],a[2]==1?string.concat(" (Ethereum block ",dec(block.number),")"):"");
        }
        else if(kind==7){
            out="Yes. I can turn rules into Solidity and test supported actions on Ethereum without spending ETH. Tell me who can do what, what changes and when. I can draft and test a design, but I cannot audit it or sign a deployment for you.";
        }
        else if(kind==8){
            out="For a lending app, I'd start with the borrowing limit. What can borrowers pledge, what do they borrow, and what maximum loan-to-value ratio do you want? For example, WETH collateral, USDC loans and 60% LTV. I can draft a read-only borrowing limit once you choose the ratio. Before handling funds we also need interest, a price source, repayment and liquidation rules.";
        }
        else if(kind==9){
            require(a[0]>0&&a[0]<10000);
            string memory bps=dec(uint(a[0]));
            out=string.concat("Here is the borrowing-limit part of the lending design. It assumes both amounts use the same valuation unit. The limit is ",bps," basis points of the collateral value, rounded down.\n\n",
                "// SPDX-License-Identifier: MIT\npragma solidity ^0.8.24;\ncontract BorrowLimit {\n    uint256 public constant LTV_BPS = ",bps,";\n    function available(uint256 collateralValue, uint256 debt) external pure returns (uint256) {\n        uint256 limit = (collateralValue / 10000) * LTV_BPS\n            + (collateralValue % 10000) * LTV_BPS / 10000;\n        return limit > debt ? limit - debt : 0;\n    }\n}\n\n",
                "This unaudited example holds no funds. It does not price assets, collect repayments or enforce liquidation. How should interest accrue?");
        }
        else if(kind==10){
            out=string.concat("I'm CASP3R v42. ",a[0]==1?"Netlify receives the agent request, checks the API key, prepares the input and passes calls to PublicNode. ":"Your browser prepares the input and sends read-only calls to PublicNode. ",
            "An Ethereum node runs the EVM against a mainnet block. The chat path uses the v39 router with the v35/v36 model. Sparse weight pages come from Netlify with proofs checked during execution. For supported reasoning tasks a temporary Solidity program evaluates the operations with eth_call. The host formats the result. Free calls spend no ETH and create no permanent record. PublicNode sees the inputs.");
        }
        else if(kind==11){
            out="I can draft and test supported Solidity rules and solve limited arithmetic, comparisons and task schedules. My host prepares inputs and the EVM evaluates supported steps. I cannot sign, trade, read your files or call arbitrary tools.";
        }
        else revert();
        bytes memory r=abi.encode(out,block.number);
        assembly ("memory-safe"){return(add(r,32),mload(r))}
    }
}
