// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

// Sources: CIAAW standard atomic weights (element names and symbols), NASA
// Science planet, moon and Apollo 11 pages, NIST SI temperature and c,
// USGS Mohs hardness, NHLBI heart anatomy and Smithsonian cheetah facts.
// Pure read-only guide. Unsupported or ambiguous questions fall through.
contract Science {
    function words(string memory q) private pure returns(bytes32[] memory t) {
        bytes memory b=bytes(q);
        if(b.length>280) return new bytes32[](0);
        t=new bytes32[](40);
        uint n; uint size; uint x;
        unchecked {
            for(uint i;i<=b.length;i++){
                uint c=i==b.length?0:uint8(b[i]);
                if(c>=65&&c<=90)c+=32;
                if((c>=97&&c<=122)||(c>=48&&c<=57)){
                    ++size; x=(x<<8)|c;
                }else if(size!=0){
                    if(n>=40||size>31)return new bytes32[](0);
                    t[n++]=bytes32(x<<((32-size)*8)); size=0;x=0;
                }
            }
        }
        assembly ("memory-safe") {mstore(t,n)}
    }
    function has(bytes32[] memory t,bytes32 x) private pure returns(bool found) {
        assembly ("memory-safe"){
            let end:=add(t,shl(5,mload(t)))
            for {let p:=t} lt(p,end) {} {
                p:=add(p,32)
                if eq(mload(p),x) {found:=1 break}
            }
        }
    }
    function str(bytes32 x,uint n) private pure returns(string memory){
        bytes memory b=new bytes(n);
        assembly ("memory-safe") {mstore(add(b,32),x)}
        return string(b);
    }
    function decimal(uint n) private pure returns(string memory) {
        bytes memory s=new bytes(n>99?3:n>9?2:1);
        for (uint j=s.length;j>0;){s[--j]=bytes1(uint8(n%10+48));n/=10;}
        return string(s);
    }
    // Atomic number = one-based row. Per row: 13 name characters, 2
    // symbol characters (right-padded), a..m for name lengths 1..13.
    function chemistry(bytes32[] memory t) private pure returns(string memory){
        bytes memory table=
            "hydrogen     H hhelium       Heflithium      Ligberyllium    Bei"
            "boron        B ecarbon       C fnitrogen     N hoxygen       O f"
            "fluorine     F hneon         Nedsodium       Nafmagnesium    Mgi"
            "aluminium    Alisilicon      Sigphosphorus   P jsulfur       S f"
            "chlorine     Clhargon        Arepotassium    K icalcium      Cag"
            "scandium     Schtitanium     Tihvanadium     V hchromium     Crh"
            "manganese    Mniiron         Fedcobalt       Cofnickel       Nif"
            "copper       Cufzinc         Zndgallium      Gaggermanium    Gei"
            "arsenic      Asgselenium     Sehbromine      Brgkrypton      Krg"
            "rubidium     Rbhstrontium    Sriyttrium      Y gzirconium    Zri"
            "niobium      Nbgmolybdenum   Mojtechnetium   Tcjruthenium    Rui"
            "rhodium      Rhgpalladium    Pdisilver       Agfcadmium      Cdg"
            "indium       Inftin          Sncantimony     Sbhtellurium    Tei"
            "iodine       I fxenon        Xeecaesium      Csgbarium       Baf"
            "lanthanum    Laicerium       Cefpraseodymium Prlneodymium    Ndi"
            "promethium   Pmjsamarium     Smheuropium     Euhgadolinium   Gdj"
            "terbium      Tbgdysprosium   Dyjholmium      Hogerbium       Erf"
            "thulium      Tmgytterbium    Ybilutetium     Luhhafnium      Hfg"
            "tantalum     Tahtungsten     W hrhenium      Regosmium       Osf"
            "iridium      Irgplatinum     Pthgold         Audmercury      Hgg"
            "thallium     Tlhlead         Pbdbismuth      Bigpolonium     Poh"
            "astatine     Athradon        Rnefrancium     Frhradium       Raf"
            "actinium     Achthorium      Thgprotactinium Paluranium      U g"
            "neptunium    Npiplutonium    Puiamericium    Amicurium       Cmf"
            "berkelium    Bkicalifornium  Cfkeinsteinium  Eskfermium      Fmg"
            "mendelevium  Mdknobelium     Nohlawrencium   LrjrutherfordiumRfm"
            "dubnium      Dbgseaborgium   Sgjbohrium      Bhghassium      Hsg"
            "meitnerium   Mtjdarmstadtium Dslroentgenium  Rgkcopernicium  Cnk"
            "nihonium     Nhhflerovium    Flimoscovium    Mcilivermorium  Lvk"
            "tennessine   Tsjoganesson    Ogi";
        if(has(t,'many')&&has(t,'elements')&&has(t,'periodic'))return "The periodic table has 118 recognized elements, from hydrogen (1) through oganesson (118).";
        if(has(t,'mass')||has(t,'weight')||has(t,'neutrons')||has(t,'valence')||has(t,'electron')||has(t,'electrons')||has(t,'molecule')||has(t,'oxide')||has(t,'dioxide')||has(t,'chloride'))return "";
        uint number;
        bool bySymbol=has(t,'element')||has(t,'represents')||has(t,'stands')||has(t,'stand');
        for(uint i;i<t.length;i++){
            bytes32 k=t[i];
            if(k=='aluminum')t[i]='aluminium';
            if(k=='sulphur')t[i]='sulfur';
            if(k=='cesium')t[i]='caesium';
            if(k[0]>=0x30&&k[0]<=0x39){
                if(k[3]!=0||number!=0)return "";
                for(uint j;j<3&&k[j]!=0;j++){
                    if(k[j]<0x30||k[j]>0x39)return "";
                    number=number*10+uint8(k[j])-48;
                }
                if(number==0||number>118)return "";
            }
        }
        // Names take priority over case-insensitive short symbols.
        for(uint pass;pass<(bySymbol?2:1);pass++){
            uint answer;string memory name;string memory symbol;
            for(uint i=1;i<=118;i++){
                uint row;
                assembly ("memory-safe") { row:=shr(128,mload(add(add(table,16),shl(4,i)))) }
                uint len=(row&255)-96;
                uint sym=(row>>8)&65535;
                uint slen=(sym&255)==32?1:2;
                if(slen==1)sym &= 65280;
                bytes32 raw=bytes32((row>>((16-len)*8))<<((32-len)*8));
                bytes32 key=pass==0?raw:bytes32((sym|8192)<<240);
                if(pass==1&&(key=='in'||key=='as'||key=='at'||key=='he'||key=='be'||key=='no'||key=='i'||key=='am'||key=='is'||key=='s')&&t.length>3)continue;
                if(i!=number&&!has(t,key))continue;
                if(answer!=0)return "";
                answer=i; name=str(raw^bytes32(uint(32)<<248),len);
                symbol=str(bytes32(sym<<240),slen);
            }
            if(answer!=0)return string.concat(name," has the chemical symbol ",symbol," and atomic number ",decimal(answer) ,". Its nucleus contains ",decimal(answer),answer==1?" proton.":" protons.");
        }
        return "";
    }
    function orbit(bytes32[] memory t) private pure returns(string memory){
        bool sun=has(t,'sun');
        bool solar=has(t,'solar')&&has(t,'system');
        bool planet=has(t,'planet')||has(t,'planets');
        if(has(t,'pluto')&&(!has(t,'moon')&&!has(t,'moons'))&&(planet||has(t,'why')||t.length<=3))return "Pluto is a dwarf planet. It orbits the Sun and is nearly round, but it shares its orbital region with other objects. The IAU adopted this classification in 2006.";
        if(!planet&&!solar&&!(has(t,'venus')&&has(t,'hot'))&&!(has(t,'mars')&&has(t,'red')))return "";
        if(has(t,'moons')||has(t,'dwarf')||has(t,'star')||has(t,'galaxy')||has(t,'universe')||has(t,'exoplanet')||has(t,'beyond')||has(t,'outside')||has(t,'ever'))return "";
        if(has(t,'largest')||has(t,'biggest')||has(t,'massive')||has(t,'heaviest')){
            if(has(t,'rocky')||has(t,'terrestrial'))return "Earth is the largest of our solar system's four rocky planets.";
            if(has(t,'second')||has(t,'2nd'))return "Saturn is the second-largest planet in our solar system, after Jupiter.";
            if(has(t,'third')||has(t,'3rd')||has(t,'fourth')||has(t,'4th'))return "";
            return "Jupiter is the largest planet in our solar system. It is a gas giant and the fifth planet from the Sun.";
        }
        if(has(t,'hottest')||(has(t,'venus')&&has(t,'hot')))return "Venus is the hottest planet in our solar system. Its thick atmosphere traps heat, so even Mercury, which is closer to the Sun, has a cooler average surface.";
        if(has(t,'red'))return "Mars is the Red Planet. Iron minerals in the dust have oxidized, giving the landscape a rusty color.";
        if(has(t,'smallest')||(sun&&(has(t,'closest')||has(t,'nearest')||has(t,'first')||has(t,'1st'))))return "Mercury is the closest planet to the Sun and the smallest of the eight planets in our solar system.";
        if(sun&&(has(t,'furthest')||has(t,'farthest')||has(t,'last')||has(t,'distant')||has(t,'eighth')||has(t,'8th')))return "Neptune is the eighth planet from the Sun and the most distant of the eight planets.";
        if(has(t,'order')||has(t,'list')||has(t,'name')||(has(t,'many')&&has(t,'planets'))||has(t,'eight')||has(t,'8')||(sun&&(has(t,'second')||has(t,'third')||has(t,'fourth')||has(t,'fifth')||has(t,'sixth')||has(t,'seventh'))))return "The 8 planets in order from the Sun are Mercury, Venus, Earth, Mars, Jupiter, Saturn, Uranus and Neptune.";
        if(has(t,'rings'))return "All four giant planets have rings. Saturn's are the most prominent. Jupiter, Uranus and Neptune have fainter rings.";
        return "";
    }
    function respond(string memory question,string memory previous) internal pure returns(string memory){
        bytes32[] memory t=words(question);
        if(t.length==0||has(t,'ghost')||has(t,'token')||has(t,'mint')||has(t,'eth')||has(t,'ethereum')||has(t,'bitcoin')||has(t,'nft')||has(t,'contract')||has(t,'code')||has(t,'math')||has(t,'price')||has(t,'ledger')||has(t,'poem')||has(t,'song')||has(t,'story')||has(t,'draw')||has(t,'translate'))return "";
        if((has(t,'rust')||has(t,'rusts')||has(t,'rusting')||has(t,'corrode'))&&(has(t,'iron')||has(t,'steel')||has(t,'metal'))){
            return "Iron rusts when it reacts with oxygen in the presence of water. Tiny electrical currents move through the wet surface and iron becomes hydrated iron oxides. Salt speeds this up by making the water more conductive.";
        }
        if(has(t,'tides')||has(t,'tide')||has(t,'tidal')&&has(t,'ocean')){
            return "The Moon pulls more strongly on the near side of Earth than on the far side. That difference, together with the Sun's gravity, drives ocean tides. As Earth rotates, many coasts experience two high tides and two low tides each lunar day.";
        }
        if(has(t,'sky')&&(has(t,'blue')||has(t,'red'))||has(t,'sunsets')&&has(t,'red')){
            return "Air molecules scatter short wavelengths of visible light more strongly. That sends blue light across the daytime sky. At sunset, light travels through more air, so more blue scatters away and the direct sunlight looks redder.";
        }
        if(has(t,'rainbow')&&!(has(t,'color')||has(t,'colors')||has(t,'colours')||has(t,'colour'))){
            return "Sunlight bends as it enters a raindrop, reflects inside it, and bends again on the way out. Different wavelengths bend by different amounts, so the light spreads into a rainbow.";
        }
        if((has(t,'seasons')||has(t,'summer')&&has(t,'winter'))&&(has(t,'earth')||has(t,'why')||has(t,'cause')||has(t,'causes'))){
            return "Earth's axis is tilted by about 23.4 degrees. As Earth orbits the Sun, each hemisphere takes a turn getting longer days and more direct sunlight. That is why the two hemispheres have opposite seasons.";
        }
        if(has(t,'gravity')&&has(t,'orbit')||has(t,'moon')&&has(t,'orbit')&&has(t,'why')){
            return "An orbit is a continuous fall. Gravity pulls the orbiting body inward while its sideways motion carries it forward. The Moon keeps falling toward Earth and keeps missing it.";
        }
        if(has(t,'phases')&&has(t,'moon')){
            return "The Sun lights half the Moon. As the Moon moves around Earth, we see different amounts of that lit half. One cycle of lunar phases takes about 29.5 days.";
        }
        if(has(t,'ice')&&has(t,'water')&&(has(t,'float')||has(t,'floats'))){
            return "When water freezes, hydrogen bonds hold molecules in a more open structure. The same mass takes up more space, so ice is less dense than liquid water and floats.";
        }
        if(has(t,'thunder')&&has(t,'lightning')){
            return "Lightning heats air so quickly that it expands and produces a pressure wave we hear as thunder. Light reaches us much faster than sound, so we see the flash first.";
        }
        if(has(t,'sound')&&(has(t,'speed')||has(t,'fast'))&&has(t,'air')){
            return "At 20 degrees Celsius, sound travels through dry air at about 343 meters per second. Its speed changes with temperature and with the material carrying the wave.";
        }
        if(has(t,'rain')&&(has(t,'clouds')||has(t,'forms')||has(t,'fall')||has(t,'why'))){
            return "Water vapor cools and condenses into tiny droplets in clouds. As droplets collide and combine, some grow heavy enough to fall as rain.";
        }
        if(has(t,'earthquake')||has(t,'earthquakes')){
            if(has(t,'why')||has(t,'cause')||has(t,'causes')||has(t,'occur')||has(t,'happen'))
                return "Most earthquakes happen when stress builds up along a fault and rock suddenly slips. The released energy travels through Earth as seismic waves that shake the ground.";
        }
        if(has(t,'earth')&&has(t,'sun')&&has(t,'distance')&&!has(t,'moon')){
            return "The average distance from Earth to the Sun is about 149.6 million kilometers, one astronomical unit. Sunlight takes about 8 minutes and 20 seconds to travel that distance.";
        }
        if(has(t,'photosynthesis')||((has(t,'plants')||has(t,'plant')||has(t,'trees'))&&(has(t,'gas')||has(t,'absorb')||has(t,'inhale')||has(t,'food')||has(t,'gases')||has(t,'co2')))){
            if(has(t,'respiration')||has(t,'night'))return "Plants use oxygen and release carbon dioxide during respiration, day and night. In light, photosynthesis also takes in carbon dioxide and releases oxygen.";
            return "Plants absorb carbon dioxide (CO2) from the air for photosynthesis. They use light energy to make sugars from carbon dioxide and water, releasing oxygen.";
        }
        if(has(t,'hardest')&&(has(t,'substance')||has(t,'material')||has(t,'mineral')||has(t,'stone')||has(t,'gem')))return "Diamond is the hardest natural mineral on the Mohs scale, scoring 10. Hardness measures resistance to scratching. A diamond can still chip.";
        if(has(t,'rainbow')&&(has(t,'color')||has(t,'colors')||has(t,'colours')||has(t,'colour')))return "A rainbow is often described using seven colors: red, orange, yellow, green, blue, indigo and violet. In reality the colors blend into one continuous spectrum.";
        if(has(t,'fastest')&&(has(t,'land')||has(t,'running'))&&(has(t,'animal')||has(t,'mammal')||has(t,'creature')))return "The cheetah is the fastest land animal. It reaches its top speed in short sprints.";
        if(has(t,'heart')&&has(t,'chambers')&&(has(t,'human')||has(t,'our')||has(t,'person')))return "A human heart has four chambers. The two atria receive blood and the two ventricles pump it out.";
        if(has(t,'bones')&&has(t,'many')&&(has(t,'human')||has(t,'adult')||has(t,'our'))&&!has(t,'hand')&&!has(t,'arm')&&!has(t,'foot')&&!has(t,'leg')&&!has(t,'skull')&&!has(t,'child')&&!has(t,'baby'))return "An adult human skeleton typically has 206 bones. The exact count varies, and some bones fuse as we grow.";
        if(has(t,'light')&&(has(t,'speed')||has(t,'fast'))&&!has(t,'sound')&&!has(t,'water')&&!has(t,'glass')&&!has(t,'air'))return "Light travels at exactly 299,792,458 meters per second in a vacuum, about 300,000 kilometers per second.";
        if(has(t,'water')||has(t,'h2o')||has(t,'ice')){
            if(has(t,'salt')||has(t,'heavy')||has(t,'sugar')||has(t,'dry')||has(t,'ethanol')||has(t,'alcohol'))return "";
            if(has(t,'boiling')||has(t,'boil')||has(t,'boils')||has(t,'steam')||has(t,'vaporize'))return "At standard atmospheric pressure pure water boils at about 100 degrees Celsius (212 degrees Fahrenheit, 373.15 K). At higher altitudes, lower pressure makes it boil at a lower temperature.";
            if(has(t,'freeze')||has(t,'freezing')||has(t,'freezes')||has(t,'melting')||has(t,'melt')||has(t,'melts'))return "At standard atmospheric pressure, pure water freezes and ice melts at about 0 degrees Celsius (32 degrees Fahrenheit, 273.15 K).";
            if(has(t,'formula')||has(t,'symbol')||has(t,'h2o')||has(t,'atoms'))return "Water has the chemical formula H2O. A molecule contains two hydrogen atoms and one oxygen atom.";
            return "";
        }
        if(has(t,'chemical')||has(t,'element')||has(t,'atomic')||has(t,'symbol')||has(t,'protons')||has(t,'periodic'))return chemistry(t);
        if(has(t,'apollo')||has(t,'moon')||has(t,'lunar')){
            bool first=has(t,'first')||has(t,'1st');
            bool land=has(t,'landing')||has(t,'land')||has(t,'landed')||has(t,'walk')||has(t,'walked')||has(t,'step')||has(t,'set')||has(t,'stepped');
            if((first&&land)||(has(t,'apollo')&&has(t,'11')&&t.length<12)||(land&&(has(t,'humans')||has(t,'man')||has(t,'people'))&&has(t,'when'))){
                if(has(t,'soft')||has(t,'probe')||has(t,'uncrewed')||has(t,'unmanned')||has(t,'robotic'))return "Luna 9 made the first successful robotic soft landing on the Moon on February 3, 1966. Apollo 11 made the first crewed landing in 1969.";
                return "Apollo 11 made the first crewed Moon landing on July 20, 1969. Neil Armstrong was the first person to walk on the Moon, followed by Buzz Aldrin. Michael Collins stayed in lunar orbit.";
            }
        }
        if(has(t,'moons')||has(t,'satellites')||has(t,'phobos')||has(t,'deimos')){
            if(has(t,'mars')||has(t,'martian')||has(t,'phobos')||has(t,'deimos')||(has(t,'it')&&has(words(previous),'mars')))return "Mars has two moons, Phobos and Deimos. Phobos is the larger of the two.";
            if(has(t,'mercury')||has(t,'venus'))return "Mercury and Venus have no natural moons.";
            if(has(t,'earth')&&!has(t,'artificial'))return "Earth has one permanent natural satellite, the Moon.";
            return "";
        }
        return orbit(t);
    }
}



/// CASP3R Science reference. Creation-call only, no code or state is persisted.
contract ScienceRead is Science {
    constructor(string memory question, string memory previous) {
        require(block.chainid == 1 && bytes(question).length <= 1024 && bytes(previous).length <= 1024);
        bytes memory result = abi.encode(respond(question, previous), block.number);
        assembly ("memory-safe") { return(add(result,32),mload(result)) }
    }
}
