// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

// Everyday science. Bounded word matching in the EVM, no state or network reads.
// References: NOAA Ocean Service (ocean salt), NASA Science (moonlight and
// visible light), Library of Congress Everyday Mysteries (onions), US Forest
// Service (autumn leaves), NINDS Brain Basics (dreaming), University of Sydney
// School of Physics (thermal conductivity) and doi:10.1007/s40544-022-0715-5.
contract Nature {
    function words(string memory q) private pure returns(bytes32[] memory t) {
        bytes memory b=bytes(q);
        if (b.length>240) return new bytes32[](0);
        t=new bytes32[](32);
        uint n; uint size; uint x;
        unchecked {
            for (uint i; i<=b.length; i++) {
                uint c=i==b.length ? 0 : uint8(b[i]);
                if (c>=65 && c<=90) c+=32;
                if ((c>=97 && c<=122)||(c>=48 && c<=57)) {
                    ++size;
                    x=(x<<8)|c;
                } else if(size!=0) {
                    if(n>=32 || size>31) return new bytes32[](0);
                    t[n++]=bytes32(x<<((32-size)*8));
                    size=0; x=0;
                }
            }
        }
        assembly ("memory-safe") {mstore(t,n)}
    }

    function has(bytes32[] memory t,bytes32 x) private pure returns(bool found) {
        assembly ("memory-safe") {
            let end:=add(t,shl(5,mload(t)))
            for {let p:=t} lt(p,end) {} {
                p:=add(p,32)
                if eq(mload(p),x) {found:=1 break}
            }
        }
    }

    function respond(string memory question,string memory) internal pure returns(string memory) {
        bytes32[] memory t=words(question);
        if(t.length==0 || has(t,'ghost') || has(t,'nft') || has(t,'casp3r') || has(t,'bitcoin') ||
           has(t,'contract') || has(t,'blockchain') || has(t,'ethereum') || has(t,'code') ||
           has(t,'movie') || has(t,'poem') || has(t,'song') || has(t,'story') || has(t,'translate') ||
           has(t,'keys') || has(t,'paper') || has(t,'lighthouse') || has(t,'ledger') ||
           has(t,'first') && has(t,'light')) return "";

        if ((has(t,'onions') || has(t,'onion')) &&
            (has(t,'tears') || has(t,'cry') || has(t,'crying') || has(t,'eyes') || has(t,'tear'))) {
            return "Cutting an onion breaks its cells. Enzymes then help form a sulfur compound that drifts into the air. When it reaches your eyes, they produce tears to wash the irritant away.";
        }
        if ((has(t,'sea') || has(t,'seas') || has(t,'ocean') || has(t,'oceans') || has(t,'seawater')) &&
            (has(t,'salty') || has(t,'salt') || has(t,'salts') || has(t,'saline') || has(t,'salinity') || has(t,'saltiness'))) {
            if(has(t,'dead') || has(t,'less') || has(t,'most') || has(t,'saltiest') || has(t,'many') || has(t,'much')) return "";
            return "Rain slowly weathers rocks, and rivers carry dissolved minerals into the sea. Seafloor vents add some minerals too. When seawater evaporates, the water leaves as vapor but the salts stay behind.";
        }
        if (has(t,'ice') && (has(t,'slippery') || has(t,'slick') || has(t,'slip') || has(t,'sliding') || has(t,'slide'))) {
            if(has(t,'dry') || has(t,'cream'))return "";
            return "Water molecules at the surface of ice move more freely than those locked inside it. Near freezing, that surface can act like a thin lubricant. Sliding can also generate heat and melt a little more ice, reducing friction.";
        }
        if (has(t,'moonlight') || (has(t,'moon') && (has(t,'shine') || has(t,'shines') || has(t,'glows') ||
            has(t,'glow') || has(t,'bright') || has(t,'light') || has(t,'reflect') || has(t,'reflects')))) {
            if (has(t,'phases') || has(t,'distance') || has(t,'speed') || has(t,'time') || has(t,'long'))return "";
            return "Moonlight is sunlight reflected by the Moon's rocky surface. The Moon looks bright against the dark sky even though it reflects only a small part of the light that reaches it.";
        }
        if ((has(t,'iron') || has(t,'steel')) && (has(t,'magnet') || has(t,'magnets') || has(t,'magnetic') || has(t,'magnetism'))) {
            if(has(t,'rust') || has(t,'stainless') || has(t,'copper') || has(t,'aluminium'))return "";
            return "Iron contains tiny regions called magnetic domains. Near a magnet, more of them line up with its field. That makes the iron magnetic too, and it gets pulled toward the stronger field near the magnet.";
        }
        if ((has(t,'leaves') || has(t,'leaf')) &&
            (has(t,'color') || has(t,'colour') || has(t,'colors') || has(t,'colours') || has(t,'green') ||
             has(t,'red') || has(t,'orange') || has(t,'yellow') || has(t,'autumn'))) {
            if (has(t,'green') && !has(t,'change') && !has(t,'turn') && !has(t,'autumn'))
                return "Chlorophyll in leaves absorbs much of the red and blue light for photosynthesis. More green light is reflected or transmitted, so the leaves look green.";
            return "As days shorten in autumn, many trees stop replacing green chlorophyll. As it breaks down, yellow and orange pigments that were already in the leaves become visible. Some leaves also make new red pigments.";
        }
        if ((has(t,'desert') || has(t,'deserts')) &&
            (has(t,'heat') || has(t,'warm') || has(t,'hot') || has(t,'cold') || has(t,'temperature') || has(t,'temperatures'))) {
            if(has(t,'hottest') || has(t,'coldest') || has(t,'largest') || has(t,'biggest'))return "";
            return "In hot deserts, clear skies let intense sunlight reach the ground. With little water to evaporate, more of that energy heats the surface. Clear skies also let heat escape at night. A desert is defined by dryness, so some deserts are cold.";
        }
        if (has(t,'dream') || has(t,'dreams') || has(t,'dreaming')) {
            if(has(t,'meaning') || has(t,'mean') || has(t,'lost') || has(t,'interpret') || has(t,'you') || has(t,'your') ||
               !(has(t,'why') || has(t,'purpose') || has(t,'causes') || has(t,'sleep')))return "";
            return "Your brain stays active during sleep. Dreams can occur at several stages, but vivid ones are especially common during REM sleep. Dreams may help us process emotions or memories. Scientists have yet to establish one definitive purpose.";
        }
        if ((has(t,'metal') || has(t,'metals') || has(t,'steel') || has(t,'iron') || has(t,'copper')) &&
            (has(t,'cold') || has(t,'colder') || has(t,'cooler') || has(t,'cool')) &&
            (has(t,'touch') || has(t,'feel') || has(t,'feels') || has(t,'wood'))) {
            return "Touch a metal spoon and a wooden spoon in the same room. Both can be at the same temperature, but the metal draws heat away from your warmer hand faster. Your skin cools more quickly, so the metal feels colder.";
        }
        if (has(t,'light') && t.length<=7 && (has(t,'what') || has(t,'whats') || has(t,'define') || has(t,'explain'))) {
            for(uint i;i<t.length;i++){
                bytes32 w=t[i];
                if(w!='what' && w!='is' && w!='s' && w!='whats' && w!='please' && w!='explain' && w!='exactly' &&
                   w!='define' && w!='visible' && w!='light' && w!='in' && w!='physics' && w!='simple' && w!='terms')return "";
            }
            return "Light is electromagnetic radiation. It travels as a wave and exchanges energy in tiny packets called photons. The colors we see are the narrow range of wavelengths our eyes can detect.";
        }
        return "";
    }
}


/// CASP3R Nature reference. Creation-call only, no code or state is persisted.
contract NatureRead is Nature {
    constructor(string memory question, string memory previous) {
        require(block.chainid == 1 && bytes(question).length <= 1024 && bytes(previous).length <= 1024);
        bytes memory result = abi.encode(respond(question, previous), block.number);
        assembly ("memory-safe") { return(add(result,32),mload(result)) }
    }
}
