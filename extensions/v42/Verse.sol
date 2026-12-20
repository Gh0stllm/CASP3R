// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

// A small writing exercise. Assemble a two-part image from the theme and
// setting. Decline questions that do not give a clear figurative cue.
contract Verse {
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
    function respond(string memory question,string memory) internal pure returns(string memory) {
        Query memory q=parse(bytes(question));
        if(q.n>40||q.nums!=0||h(q,"wallet")||h(q,"seed")||h(q,"private")||h(q,"btc")||h(q,"bitcoin")||h(q,"nft"))return "";
        bool asksColor=h(q,"colour")||h(q,"color")||h(q,"shade")||h(q,"hue");
        bool music=h(q,"sings")||h(q,"sing")||h(q,"song")||h(q,"lullaby");
        bool memoryVerb=h(q,"remembers")||h(q,"remember")||h(q,"forget")||h(q,"forgets");
        bool dreaming=h(q,"dreams")||h(q,"dream")||h(q,"dreaming");
        bool secret=h(q,"secret")||h(q,"secrets")||h(q,"whisper")||h(q,"whispers");
        bool moon=h(q,"moons")||h(q,"moon");
        bool water=h(q,"river")||h(q,"sea")||h(q,"ocean")||h(q,"harbour")||h(q,"harbor")||h(q,"harbors")||h(q,"harbours");
        bool rain=h(q,"rain")||h(q,"raindrops");
        bool poem=h(q,"poem")||h(q,"poetry")||h(q,"poetic");
        string memory a;
        string memory b;
        if(asksColor&&h(q,"silence")){
            a="I'd give it the green of old bottle glass.";
            if(h(q,"lighthouse"))b="For one turn of the lamp it goes gold, then green again.";
            else if(water)b="Under the surface the last word is still rising in a bubble.";
            else b="Hold it up to the light and you can almost see through it.";
        }else if(music){
            a=rain?"Two quick taps, a pause, then a whole street keeping time.":moon?"A slow waltz, one turn every month.":"A tune in a minor key, just loud enough to wake a moth.";
            if(h(q,"copper"))b="The copper holds the last note long after the rain has moved on.";
            else if(h(q,"roof")||h(q,"roofs"))b="The gutters join in half a beat late.";
            else if(water)b="Every boat in the harbour rocks to it.";
            else b="You know the chorus by the time it stops.";
        }else if(dreaming&&(h(q,"keys")||h(q,"key"))&&h(q,"lost")){
            a=h(q,"where")?"In the lining of the coat you gave away.":"They dream of the turn that lets you in.";
            b=h(q,"midnight")?"At midnight every door they ever opened leads home.":"For once, the door has come looking for them.";
        }else if(h(q,"stars")&&h(q,"sleeping")&&h(q,"volcano")){
            a=h(q,"many")?"Just one, if you ask the mountain.":"The mountain keeps a little sun under its tongue.";
            b="When it wakes, the whole hillside fills with sparks.";
        }else if(secret&&h(q,"river")){
            a="A river has to carry a story all the way to the sea.";
            b=h(q,"stone")||h(q,"stones")?"A stone would keep it in one place for a thousand years.":"It tells the reeds a little more each spring.";
        }else if(h(q,"paper")&&moon){
            a=h(q,"why")?"Because someone on the quay is still awake, pulling a string.":"A child lets a paper moon out on a string.";
            b=water?"The water folds a second one along the creases of the first.":"The night is held together by a dot of glue.";
        }else if((poem||secret||memoryVerb||dreaming)&&water){
            a=h(q,"light")||h(q,"dawn")?"The first thing the light remembers is learning to break into a thousand pieces.":moon?"The moon leaves a silver path on the water.":"The sea keeps a pocketful of names.";
            b=memoryVerb?"It still knows the curve of every wave that put it back together.":"By morning the tide has taken every footprint home.";
        }else if((poem||dreaming||secret||memoryVerb)&&(moon||rain||h(q,"stars")||h(q,"wind")||h(q,"snow")||h(q,"sky"))){
            a=moon?"The moon waits outside a window with its hat in its hands.":rain?"Rain writes a small, hurried letter on the pane.":"The stars have left pinholes in the night.";
            b=dreaming?"Somewhere a sleeper turns the page.":"At dawn the ink begins to fade.";
        }else return "";
        return string.concat(a," ",b);
    }
}


/// CASP3R Verse reference. Creation-call only, no code or state is persisted.
contract VerseRead is Verse {
    constructor(string memory question, string memory previous) {
        require(block.chainid == 1 && bytes(question).length <= 1024 && bytes(previous).length <= 1024);
        bytes memory result = abi.encode(respond(question, previous), block.number);
        assembly ("memory-safe") { return(add(result,32),mload(result)) }
    }
}
