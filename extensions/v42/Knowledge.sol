// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

// Educational answers and bounded integer calculations. Unknown subjects
// return an empty result, which leaves the existing chat and coding paths intact.
interface FirstLightView {
    function labels(uint id) external view returns(string memory,string memory,string memory);
    function totalSupply() external view returns(uint);
}
contract Knowledge {
    address constant LIGHT=0xcd0aEdFb1EB46e8b29b465fA780915dc9e14b308;
    bytes32 constant PIN=0x7e4a3e8cb46deaabb742bc65fe4225ab2599767959cf6317256f2a419e007424;
    struct Query { bytes32[] w; uint n; uint num; uint nums; }
    function parse(bytes memory a) private pure returns(Query memory q) {
        q.w=new bytes32[](a.length/2+2);
        uint t; uint len; uint v; bool numeric=true;
        for(uint i;i<=a.length;i++){
            uint c=i<a.length?uint8(a[i]):0;
            if(c>=65&&c<=90)c+=32;
            bool digit=c>=48&&c<=57;
            if((c>=97&&c<=122)||digit){
                if(len<32)t=t*256+c;
                if(digit&&len<12)v=v*10+c-48;
                else numeric=false;
                ++len;
            }else if(len>0){
                if(len<=32)q.w[q.n++]=bytes32(t<<((32-len)*8));
                if(numeric){if(q.nums==0)q.num=v;++q.nums;}
                t=0;len=0;numeric=true;v=0;
            }
        }
    }
    function h(Query memory q,bytes32 a) private pure returns(bool){
        for(uint i;i<q.n;i++)if(q.w[i]==a)return true;
        return false;
    }
    function num(uint a) private pure returns(string memory){
        if(a==0)return "0";
        uint d;uint n=a;
        while(n>0){n/=10;d++;}
        bytes memory buf=new bytes(d);
        while(d>0){buf[--d]=bytes1(uint8(48+a%10));a/=10;}
        return string(buf);
    }
    function light(Query memory q) private view returns(string memory){
        if(h(q,"ledger")||h(q,"wrote"))return "First Light is a collection of 1,000 Ethereum portraits. Its public records pair questions with signed transactions. The ghosts do not write numbered lines in a ledger.";
        if(q.nums>0&&q.num<=1000&&q.num!=0){
            if(LIGHT.codehash!=PIN)return "";
            (string memory role,string memory world,string memory sky)=FirstLightView(LIGHT).labels(q.num);
            string memory seen=q.num<=FirstLightView(LIGHT).totalSupply()?"This edition has been minted.":"This is a preview of an unminted design.";
            return string.concat("First Light #",num(q.num)," depicts the ",role," in ",world," under ",sky,". ",seen," Its artwork does not contain a scripted message.");
        }
        if(q.nums!=0)return string.concat("First Light has editions #1 through #1,000. There is no ghost #",num(q.num),". Each portrait has a named sky, not a numbered message. Try asking about First Light #2.");
        if(h(q,"many")&&h(q,"minted")&&LIGHT.codehash==PIN)return string.concat("The First Light contract reports ",num(FirstLightView(LIGHT).totalSupply())," of 1,000 portraits minted at this Ethereum block.");
        if(h(q,"transfer")||h(q,"wallet")||h(q,"limit"))return "A wallet can earn at most three First Light portraits. Transferring one away does not reset the count. Repeating a question that already earned a portrait cannot mint another.";
        return "First Light is CASP3R's collection of 1,000 on-chain Ethereum portraits. Eligible unique paid questions can earn one, up to three per wallet. Check the free preview before signing. Eligibility can change before inclusion.";
    }
    function shape(Query memory q) private pure returns(uint){
        if(h(q,"triangle"))return 3;
        if(h(q,"square")||h(q,"quadrilateral")||h(q,"rectangle"))return 4;
        if(h(q,"pentagon"))return 5;
        if(h(q,"hexagon"))return 6;
        if(h(q,"heptagon")||h(q,"septagon"))return 7;
        if(h(q,"octagon"))return 8;
        if(h(q,"nonagon"))return 9;
        if(h(q,"decagon"))return 10;
        if(h(q,"hendecagon"))return 11;
        if(h(q,"dodecagon"))return 12;
        if(h(q,"polygon")&&q.nums==1&&q.num>=3&&q.num<=100000)return q.num;
        return 0;
    }
    function math(Query memory q) private pure returns(string memory){
        if(h(q,"prime")||h(q,"primes")){
            if(h(q,"smallest")||h(q,"least")||h(q,"lowest")||(h(q,"first")&&q.nums==0)||h(q,"even"))return "2 is the smallest prime number and the only even prime. Its only positive divisors are 1 and 2. The number 1 has only one positive divisor.";
            if(h(q,"largest")||h(q,"biggest"))return "There is no largest prime. Multiply all the primes on any finite list and add one. None of the listed primes divides the result, so another prime must exist.";
            if(q.nums==1&&q.num<=100000000&&h(q,"is")&&!h(q,"first")&&!h(q,"after")&&!h(q,"before")){
                uint n=q.num;
                if(n<2)return "A prime number must be greater than 1. Neither 0 nor 1 is prime.";
                for(uint i=2;i*i<=n;i=i==2?3:i+2)if(n%i==0)return string.concat("No. ",num(n)," = ",num(i)," x ",num(n/i),", so it is composite.");
                return string.concat("Yes. ",num(n)," is prime. Its only positive divisors are 1 and itself.");
            }
            if(q.nums==0)return "A prime is a whole number greater than one with exactly two positive divisors, 1 and itself. The first five primes are 2, 3, 5, 7 and 11.";
            return "";
        }
        uint k=shape(q);
        if(k>0&&h(q,"sides"))return string.concat("It has ",num(k)," sides and ",num(k)," vertices. The interior angles add up to ",num((k-2)*180)," degrees.");
        if(k>0&&(h(q,"angles")||h(q,"interior"))){
            string memory sum=string.concat("Its interior angles add up to ",num((k-2)*180)," degrees. The formula is (number of sides - 2) x 180.");
            if(360%k==0)return string.concat(sum," For a regular polygon of this size, each interior angle is ",num(180-360/k)," degrees.");
            return sum;
        }
        if(h(q,"angle")||h(q,"degrees")){
            if(h(q,"right"))return "A right angle measures 90 degrees. That is one quarter of a full turn, or pi/2 radians.";
            if(h(q,"straight"))return "A straight angle measures 180 degrees, or half a turn.";
            if(h(q,"acute"))return "An acute angle measures more than 0 degrees and less than 90 degrees.";
            if(h(q,"obtuse"))return "An obtuse angle measures more than 90 degrees and less than 180 degrees.";
            if(h(q,"circle")||h(q,"turn")||h(q,"rotation"))return "One full turn measures 360 degrees, or 2 pi radians.";
        }
        if(h(q,"pi")&&q.n<=9&&!h(q,"coin")&&!h(q,"network"))return "Pi is the ratio of a circle's circumference to its diameter. It starts 3.14159265 and its digits never settle into a repeating pattern.";
        return "";
    }
    function respond(string memory question,string memory) internal view returns(string memory){
        Query memory q=parse(bytes(question));
        if(h(q,"solidity") && q.n<=10 && (q.n==1 || h(q,"explain") || h(q,"what") || h(q,"whats") || h(q,"define") || h(q,"meaning")) &&
            !h(q,"code") && !h(q,"write") && !h(q,"build") && !h(q,"draft") && !h(q,"deploy"))
            return "Solidity is a programming language for smart contracts. A compiler turns Solidity source into bytecode that the Ethereum Virtual Machine runs. For example, a voting contract can check who is eligible and count each address's vote once.";
        if(q.n>46||h(q,"solidity")||h(q,"deploy")||h(q,"python")||h(q,"code")||h(q,"draft")||h(q,"build"))return "";
        if((h(q,"first")&&h(q,"light"))||h(q,"firstlight"))return light(q);
        if(h(q,"english")&&h(q,"you")&&q.n<=9&&(h(q,"understand")||h(q,"speak")||h(q,"know")||h(q,"read"))){
            return "Yes, I can chat in English. Short, specific questions work best for me. What would you like to know?";
        }
        if(h(q,"puyuh")&&q.n<9)return "In Indonesian, puyuh means quail, a small ground-dwelling bird. Did you mean the bird or a name?";
        if(h(q,"jp")&&q.n<=7&&h(q,"when"))return "What does JP mean here? If you mean Japan, tell me whether you're asking about the time there or planning a trip.";
        if(h(q,"gas")&&(h(q,"transfer")||h(q,"transfers")||h(q,"sending")||h(q,"send"))&&!h(q,"bitcoin")&&!h(q,"btc")){
            if(h(q,"token")||h(q,"erc20")||h(q,"erc")||h(q,"nft"))return "A token transfer runs contract code, so it does not have the fixed gas cost of a plain ETH transfer. Use the wallet's gas estimate for that specific transfer.";
            return "A plain ETH transfer to an existing account with no code and no data uses 21,000 gas. Multiply that by the effective gas price to get the fee. Token transfers and contract calls can cost more.";
        }
        if((h(q,"ada")&&h(q,"lovelace"))||h(q,"programmer")&&h(q,"first")||h(q,"first")&&(h(q,"program")||h(q,"algorithm"))&&(h(q,"computer")||h(q,"computers")))
            return "Ada Lovelace is often credited with the first published computer program. In 1843 she described how Charles Babbage's proposed Analytical Engine could calculate Bernoulli numbers.";
        if(h(q,"babbage")||h(q,"analytical")&&h(q,"engine"))return "Charles Babbage designed the Analytical Engine, a proposed general-purpose mechanical computer. Ada Lovelace described how it could work with symbols as well as numbers.";
        if(h(q,"mona")&&h(q,"lisa")||h(q,"gioconda"))return "Leonardo da Vinci painted the Mona Lisa, also known as La Gioconda. The portrait is in the Louvre in Paris.";
        if(h(q,"starry")&&h(q,"night"))return "Vincent van Gogh painted The Starry Night in 1889 while living in Saint-Remy in southern France.";
        if(h(q,"hamlet")||(h(q,"romeo")&&h(q,"juliet"))||h(q,"macbeth"))return "William Shakespeare wrote that play. Hamlet, Macbeth and Romeo and Juliet are among his tragedies.";
        if(h(q,"guernica"))return "Pablo Picasso painted Guernica in 1937 in response to the bombing of the Basque town during the Spanish Civil War.";
        if(h(q,"relativity")&&h(q,"who"))return "Albert Einstein developed special relativity in 1905 and presented general relativity in 1915.";
        if(h(q,"world")&&h(q,"web")&&h(q,"wide"))return "Tim Berners-Lee invented the World Wide Web at CERN in 1989. The web is a system of linked resources that runs over the internet.";
        if(h(q,"history")&&h(q,"internet"))return "The internet grew from work on packet switching and networks such as ARPANET. Vint Cerf and Bob Kahn developed the foundations of TCP/IP. The World Wide Web came later.";
        return math(q);
    }
}


/// CASP3R Knowledge reference. Creation-call only, no code or state is persisted.
contract KnowledgeRead is Knowledge {
    constructor(string memory question, string memory previous) {
        require(block.chainid == 1 && bytes(question).length <= 1024 && bytes(previous).length <= 1024);
        bytes memory result = abi.encode(respond(question, previous), block.number);
        assembly ("memory-safe") { return(add(result,32),mload(result)) }
    }
}
