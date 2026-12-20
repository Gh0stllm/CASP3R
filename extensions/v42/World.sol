// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

// Static educational reference, not a live gazetteer. Sources include the UN
// Group of Experts on Geographical Names, UK PCGN country factfiles, NOAA
// Ocean Service, National Geographic's continent convention and USGS.
contract World {
    // Each row is a normalized lookup key, country/region and seat. The table
    // intentionally skips complex or unsettled designations. Keep keys <=32
    // ASCII characters. Matching is by the entire key, never a substring.
    function places() private pure returns(bytes memory){
        return bytes(
            "japan|Japan|Tokyo|india|India|New Delhi|unitedstates|the United States|Washington, D.C.|usa|the United States|Washington, D.C.|us|the United States|Washington, D.C.|america|the United States|Washington, D.C.|unitedstatesamerica|the United States|Washington, D.C.|"
            "uk|the United Kingdom|London|unitedkingdom|the United Kingdom|London|britain|the United Kingdom|London|france|France|Paris|canada|Canada|Ottawa|australia|Australia|Canberra|china|China|Beijing|germany|Germany|Berlin|italy|Italy|Rome|"
            "spain|Spain|Madrid|brazil|Brazil|Brasilia|russia|Russia|Moscow|mexico|Mexico|Mexico City|argentina|Argentina|Buenos Aires|newzealand|New Zealand|Wellington|switzerland|Switzerland|Bern|southkorea|South Korea|Seoul|northkorea|North Korea|Pyongyang|"
            "pakistan|Pakistan|Islamabad|nepal|Nepal|Kathmandu|bangladesh|Bangladesh|Dhaka|bhutan|Bhutan|Thimphu|maldives|the Maldives|Male|afghanistan|Afghanistan|Kabul|thailand|Thailand|Bangkok|vietnam|Vietnam|Hanoi|philippines|the Philippines|Manila|"
            "uae|the United Arab Emirates|Abu Dhabi|unitedarabemirates|the United Arab Emirates|Abu Dhabi|saudiarabia|Saudi Arabia|Riyadh|qatar|Qatar|Doha|oman|Oman|Muscat|kuwait|Kuwait|Kuwait City|bahrain|Bahrain|Manama|"
            "egypt|Egypt|Cairo|iraq|Iraq|Baghdad|iran|Iran|Tehran|jordan|Jordan|Amman|lebanon|Lebanon|Beirut|turkey|Turkey|Ankara|turkiye|Turkiye|Ankara|syria|Syria|Damascus|"
            "mongolia|Mongolia|Ulaanbaatar|singapore|Singapore|Singapore|brunei|Brunei|Bandar Seri Begawan|laos|Laos|Vientiane|cambodia|Cambodia|Phnom Penh|myanmar|Myanmar|Naypyidaw|kazakhstan|Kazakhstan|Astana|kyrgyzstan|Kyrgyzstan|Bishkek|"
            "uzbekistan|Uzbekistan|Tashkent|tajikistan|Tajikistan|Dushanbe|turkmenistan|Turkmenistan|Ashgabat|georgia|Georgia|Tbilisi|armenia|Armenia|Yerevan|azerbaijan|Azerbaijan|Baku|cyprus|Cyprus|Nicosia|"
            "kenya|Kenya|Nairobi|nigeria|Nigeria|Abuja|ethiopia|Ethiopia|Addis Ababa|ghana|Ghana|Accra|morocco|Morocco|Rabat|algeria|Algeria|Algiers|tunisia|Tunisia|Tunis|libya|Libya|Tripoli|uganda|Uganda|Kampala|tanzania|Tanzania|Dodoma|"
            "rwanda|Rwanda|Kigali|senegal|Senegal|Dakar|burundi|Burundi|Gitega|botswana|Botswana|Gaborone|angola|Angola|Luanda|cameroon|Cameroon|Yaounde|chad|Chad|N'Djamena|eritrea|Eritrea|Asmara|gabon|Gabon|Libreville|"
            "madagascar|Madagascar|Antananarivo|mauritius|Mauritius|Port Louis|seychelles|Seychelles|Victoria|zambia|Zambia|Lusaka|zimbabwe|Zimbabwe|Harare|malawi|Malawi|Lilongwe|mozambique|Mozambique|Maputo|mali|Mali|Bamako|"
            "niger|Niger|Niamey|namibia|Namibia|Windhoek|liberia|Liberia|Monrovia|somalia|Somalia|Mogadishu|sudan|Sudan|Khartoum|southsudan|South Sudan|Juba|sierraleone|Sierra Leone|Freetown|drc|the Democratic Republic of the Congo|Kinshasa|"
            "democraticrepubliccongo|the Democratic Republic of the Congo|Kinshasa|republiccongo|the Republic of the Congo|Brazzaville|togo|Togo|Lome|centralafricanrepublic|the Central African Republic|Bangui|guinea|Guinea|Conakry|burkinafaso|Burkina Faso|Ouagadougou|"
            "england|England|London|scotland|Scotland|Edinburgh|wales|Wales|Cardiff|northernireland|Northern Ireland|Belfast|ireland|Ireland|Dublin|norway|Norway|Oslo|sweden|Sweden|Stockholm|denmark|Denmark|Copenhagen|iceland|Iceland|Reykjavik|"
            "finland|Finland|Helsinki|netherlands|the Netherlands|Amsterdam|belgium|Belgium|Brussels|austria|Austria|Vienna|poland|Poland|Warsaw|czechia|Czechia|Prague|czechrepublic|the Czech Republic|Prague|greece|Greece|Athens|portugal|Portugal|Lisbon|"
            "albania|Albania|Tirana|slovakia|Slovakia|Bratislava|slovenia|Slovenia|Ljubljana|belarus|Belarus|Minsk|estonia|Estonia|Tallinn|latvia|Latvia|Riga|lithuania|Lithuania|Vilnius|hungary|Hungary|Budapest|ukraine|Ukraine|Kyiv|"
            "serbia|Serbia|Belgrade|croatia|Croatia|Zagreb|romania|Romania|Bucharest|bulgaria|Bulgaria|Sofia|malta|Malta|Valletta|montenegro|Montenegro|Podgorica|northmacedonia|North Macedonia|Skopje|luxembourg|Luxembourg|Luxembourg City|"
            "andorra|Andorra|Andorra la Vella|liechtenstein|Liechtenstein|Vaduz|bosniaherzegovina|Bosnia and Herzegovina|Sarajevo|sanmarino|San Marino|San Marino|"
            "chile|Chile|Santiago|colombia|Colombia|Bogota|peru|Peru|Lima|uruguay|Uruguay|Montevideo|paraguay|Paraguay|Asuncion|venezuela|Venezuela|Caracas|ecuador|Ecuador|Quito|guyana|Guyana|Georgetown|suriname|Suriname|Paramaribo|"
            "guatemala|Guatemala|Guatemala City|honduras|Honduras|Tegucigalpa|elsalvador|El Salvador|San Salvador|nicaragua|Nicaragua|Managua|costarica|Costa Rica|San Jose|panama|Panama|Panama City|belize|Belize|Belmopan|"
            "cuba|Cuba|Havana|jamaica|Jamaica|Kingston|bahamas|the Bahamas|Nassau|barbados|Barbados|Bridgetown|haiti|Haiti|Port-au-Prince|dominicanrepublic|the Dominican Republic|Santo Domingo|trinidadtobago|Trinidad and Tobago|Port of Spain|"
            "fiji|Fiji|Suva|samoa|Samoa|Apia|papuanewguinea|Papua New Guinea|Port Moresby|solomonislands|the Solomon Islands|Honiara|vanuatu|Vanuatu|Port Vila|"
            "kerala|Kerala|Thiruvananthapuram|tamilnadu|Tamil Nadu|Chennai|karnataka|Karnataka|Bengaluru|maharashtra|Maharashtra|Mumbai|goa|Goa|Panaji|rajasthan|Rajasthan|Jaipur|gujarat|Gujarat|Gandhinagar|westbengal|West Bengal|Kolkata|"
        );
    }

    // Read to the next delimiter in the fixed ASCII table.
    function next(bytes memory data,uint i) private pure returns(uint j){
        assembly ("memory-safe") {
            let start := add(data,32)
            j := i
            for {} lt(j,mload(data)) {j:=add(j,1)} {
                if eq(byte(0,mload(add(start,j))),124) {break}
            }
        }
    }
    function part(bytes memory data,uint from,uint to) private pure returns(string memory){
        bytes memory s=new bytes(to-from);
        for(uint j=from;j<to;j++) s[j-from]=data[j];
        return string(s);
    }
    function lookup(bytes memory key) private pure returns(string memory){
        if(key.length==0||key.length>32)return "";
        bytes memory data=places();
        bytes32 target=keccak256(key);
        for(uint i=0;i<data.length;){
            uint a=next(data,i);
            uint b=next(data,a+1);
            uint c=next(data,b+1);
            bytes32 candidate;
            assembly ("memory-safe"){candidate:=keccak256(add(add(data,32),i),sub(a,i))}
            if(candidate==target){
                if(target==keccak256("switzerland"))return "Bern is Switzerland's federal city and serves as its capital in practice.";
                if(target==keccak256("netherlands"))return "Amsterdam is the capital of the Netherlands. The Dutch government sits in The Hague.";
                return string.concat(part(data,b+1,c)," is the capital of ",part(data,a+1,b),".");
            }
            i=c+1;
        }
        return "";
    }
    uint constant CAPITAL=1; uint constant OCEAN=2; uint constant CONTINENT=4; uint constant COUNTRY=8;
    uint constant LARGE=16; uint constant SMALL=32; uint constant DEEP=64; uint constant HIGH=128;
    uint constant COUNT=256; uint constant LIST=512; uint constant PEAK=1024; uint constant LAKE=2048;
    uint constant ISLAND=4096; uint constant DESERT=8192; uint constant HOT=16384; uint constant SECOND=32768;
    uint constant FRESH=65536; uint constant VOLUME=131072; uint constant AREA=262144;
    uint constant FOLLOW=524288; uint constant WHICH=1048576; uint constant AFTER=2097152;
    uint constant DEPTH=4194304; uint constant SEAT=8388608;
    uint constant OTHER=1<<31;
    function word(bytes32 t) private pure returns(uint){
        if(t=="capital"||t=="capitol"||t=="capitals")return CAPITAL;
        if(t=="ocean"||t=="oceans")return OCEAN;
        if(t=="continent"||t=="continents")return CONTINENT;
        if(t=="country"||t=="countries"||t=="nation")return COUNTRY;
        if(t=="largest"||t=="biggest"||t=="big"||t=="greatest")return LARGE;
        if(t=="smallest"||t=="tiniest")return SMALL;
        if(t=="deepest")return DEEP;
        if(t=="deep"||t=="depth")return DEPTH;
        if(t=="highest"||t=="tallest")return HIGH;
        if(t=="many"||t=="number"||t=="count")return COUNT;
        if(t=="list"||t=="name"||t=="names"||t=="all")return LIST;
        if(t=="peak"||t=="mountain"||t=="mountains"||t=="summit")return PEAK;
        if(t=="lake"||t=="lakes")return LAKE;
        if(t=="island")return ISLAND;
        if(t=="desert"||t=="deserts")return DESERT;
        if(t=="hot")return HOT;
        if(t=="second"||t=="2nd")return SECOND;
        if(t=="freshwater"||t=="fresh")return FRESH;
        if(t=="volume")return VOLUME;
        if(t=="area"||t=="land"||t=="surface")return AREA;
        if(t=="which"||t=="what"||t=="whats")return WHICH;
        if(t=="about"||t=="and"||t=="also"||t=="then")return FOLLOW;
        if(t=="it"||t=="one"||t=="its")return AFTER;
        if(t=="city")return SEAT;
        if(t=="the"||t=="of"||t=="is"||t=="in"||t=="s"||t=="on"||t=="a"||t=="an"||t=="are"
           ||t=="me"||t=="please"||t=="tell"||t=="earth"||t=="world"||t=="there"||t=="how"
           ||t=="by"||t=="our"||t=="planet"||t=="around"||t=="for"||t=="basin"||t=="do"||t=="we"
           ||t=="have"||t=="can"||t=="you"||t=="give"||t=="called"||t=="today"||t=="water"
           ||t=="all"||t=="cas"||t=="hey"||t=="hi"||t=="currently"||t=="where"||t=="located"
           ||t=="above"||t=="sea"||t=="level"||t=="as"||t=="known"||t=="total"||t=="size")return 0;
        return OTHER;
    }
    function parse(string memory text) private pure returns(uint f,bytes memory place){
        bytes memory q=bytes(text);
        if(q.length>168)return (OTHER,new bytes(0));
        place=new bytes(q.length);
        uint n;uint w;uint len;
        for(uint i;i<=q.length;i++){
            uint c=i<q.length?uint8(q[i]):0;
            if(c>=65&&c<=90)c+=32;
            if(c>=97&&c<=122||c>=48&&c<=57){
                if(len==32)return (OTHER,place);
                place[n++]=bytes1(uint8(c)); w=w<<8|c; len++;
            }else if(len!=0){
                uint tag=word(bytes32(w<<((32-len)*8)));
                if(tag!=OTHER)n-=len;
                else if(c>=128)return (OTHER,place);
                f|=tag;len=0;w=0;
            }
        }
        assembly ("memory-safe"){mstore(place,n)}
    }
    function yes(uint x,uint mask) private pure returns(bool){return x&mask!=0;}
    function respond(string memory question,string memory previous) internal pure returns(string memory){
        (uint f,bytes memory place)=parse(question);
        uint kinds=CAPITAL|OCEAN|CONTINENT|COUNTRY|PEAK|ISLAND|DESERT|LAKE;
        if(!yes(f,kinds)&&bytes(previous).length>0&&bytes(question).length<=72){
            (uint prev,)=parse(previous);
            if(yes(prev,CAPITAL)&&yes(f,FOLLOW))f|=CAPITAL;
            else if(!yes(f,OTHER)&&yes(f,LARGE|SMALL|DEEP|COUNT|LIST))f|=prev&(OCEAN|CONTINENT);
        }
        if(yes(f,CAPITAL)){
            if(yes(f,LARGE|SMALL|SECOND|HIGH|DEEP|AREA|CONTINENT|OCEAN|COUNT))return "";
            return lookup(place);
        }
        uint kind=f&kinds;
        if(kind==0||kind&(kind-1)!=0||yes(f,OTHER|SEAT)||yes(f,LARGE)&&yes(f,SMALL))return "";
        if(yes(f,SECOND)&&(!yes(f,LARGE)||kind!=OCEAN&&kind!=CONTINENT))return "";
        if(kind==OCEAN){
            if(yes(f,SECOND))return "The Atlantic is the second-largest ocean by surface area, after the Pacific.";
            if(yes(f,SMALL))return "The Arctic Ocean is the smallest of Earth's five named oceans.";
            if(yes(f,LARGE))return "The Pacific Ocean is Earth's largest ocean. It is so wide that its surface area exceeds all the continents combined.";
            if(yes(f,DEEP))return "The Pacific is Earth's deepest ocean. Its lowest known point is Challenger Deep in the Mariana Trench, about 10.9 km below sea level.";
            if(yes(f,DEPTH))return "The ocean averages about 3.7 km in depth. Its deepest known point, Challenger Deep in the Pacific, lies about 10.9 km below sea level.";
            if(yes(f,COUNT|LIST)||f==OCEAN)return "Earth has one connected ocean with five named regions. From largest to smallest they are the Pacific, Atlantic, Indian, Southern and Arctic.";
        }
        if(kind==CONTINENT){
            if(yes(f,SECOND))return "Africa is the second-largest continent by area, after Asia.";
            if(yes(f,LARGE))return "Asia is Earth's largest continent by area. Africa is the second largest.";
            if(yes(f,SMALL))return "Australia is the smallest continent in the seven-continent model. Oceania is the wider region that includes nearby Pacific islands.";
            if(yes(f,COUNT|LIST)||f==CONTINENT)return "The common seven-continent model counts 7 continents. In order of area they are Asia, Africa, North America, South America, Antarctica, Europe and Australia. Some systems group Europe and Asia as Eurasia.";
        }
        if(kind==COUNTRY){
            if(yes(f,LARGE))return "Russia is the world's largest country by area. It spans parts of Europe and Asia.";
            if(yes(f,SMALL))return "Vatican City is the smallest independent country by area. It lies within Rome, Italy.";
        }
        if(kind==PEAK&&yes(f,HIGH))return "Mount Everest has the highest summit above sea level, about 8,849 metres. It stands on the border between Nepal and China.";
        if(kind==ISLAND&&yes(f,LARGE))return "Greenland is the world's largest island. Australia is larger, but geographers classify it as a continent.";
        if(kind==DESERT&&yes(f,LARGE)){
            if(yes(f,HOT))return "The Sahara in North Africa is the world's largest hot desert.";
            return "Antarctica is the largest desert because it receives very little precipitation. The Sahara is the largest hot desert.";
        }
        if(kind==LAKE){
            if(yes(f,DEEP)||yes(f,LARGE)&&yes(f,VOLUME)&&yes(f,FRESH))return "Lake Baikal in Siberia is the deepest lake on Earth. It also holds more liquid fresh water than any other lake.";
            if(yes(f,LARGE)&&!yes(f,FRESH|VOLUME))return "The Caspian Sea is the largest lake by surface area. Despite its name, it is a landlocked body of water.";
        }
        return "";
    }
}


/// CASP3R World reference. Creation-call only, no code or state is persisted.
contract WorldRead is World {
    constructor(string memory question, string memory previous) {
        require(block.chainid == 1 && bytes(question).length <= 1024 && bytes(previous).length <= 1024);
        bytes memory result = abi.encode(respond(question, previous), block.number);
        assembly ("memory-safe") { return(add(result,32),mload(result)) }
    }
}
