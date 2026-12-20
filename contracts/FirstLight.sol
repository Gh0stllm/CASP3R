// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {ERC721} from "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import {ReentrancyGuardTransient} from "@openzeppelin/contracts/utils/ReentrancyGuardTransient.sol";
import {Base64} from "@openzeppelin/contracts/utils/Base64.sol";
import {Strings} from "@openzeppelin/contracts/utils/Strings.sol";

interface ILayer {
    function draw(uint256 a, uint256 b) external pure returns (string memory);
}

/// @notice The first 1,000 distinct, single-turn questions successfully answered
/// here each mint one ERC-721. No reserved slots, allowlists, fees, or owner.
contract FirstLight is ERC721, ReentrancyGuardTransient {
    using Strings for uint256;
    uint256 public constant LIMIT = 1000;
    address public constant MODEL = 0xBDF7d8888990DDfA0e23fb9448920c40a4C93341;
    bytes32 public constant MODEL_HASH = 0xfe811c3b55c1aa4907a4ebda3da0e6190b702a83f5b170b13b5cfe80bfab7a4c;
    ILayer public immutable landscape;
    ILayer public immutable spirit;
    uint8 public constant WALLET_LIMIT=3;
    mapping(address => uint8) public awards;
    uint32 private sequence = 1;
    uint16 public totalSupply;
    mapping(bytes32 => uint256) public editionOf;
    mapping(uint256 => bytes32) public questionOf;
    event Commemorated(address indexed asker, uint256 indexed tokenId, bytes32 indexed questionHash);
    error BadPacket();
    error WrongModel();
    error InvalidReply();
    error InvalidArt();

    constructor(address backdrop, address character) ERC721("CASP3R: First Light", "CASLIGHT") {
        if (MODEL.codehash != MODEL_HASH) revert WrongModel();
        if (backdrop.code.length==0 || character.code.length==0 || backdrop==character) revert InvalidArt();
        landscape=ILayer(backdrop);
        spirit=ILayer(character);
    }

    /// @dev Validate the exact v36 frame and preserve token boundaries. Exclude
    /// thread ID, proof bytes and trailing sentence punctuation from the key.
    function questionKey(bytes calldata packet) public pure returns (bytes32) {
        if (packet.length < 11 || packet.length>=24576 || packet[0]!=0x01) revert BadPacket();
        uint256 n=uint16(bytes2(packet[5:7]));
        if (n<2 || n>1152 || n+9>packet.length || n+9+uint16(bytes2(packet[7+n:9+n]))!=packet.length) revert BadPacket();
        bytes memory body=packet[7:7+n];
        uint256 count;
        uint256 keep;
        bool substantive;
        for (uint256 i; i<n;) {
            uint256 size=uint8(body[i++]);
            uint256 end=i+size;
            if (++count>128 || size==0 || size>15 || end>n) revert BadPacket();
            uint8 c=uint8(body[i]);
            if (size==1 && (c==46 || c==63 || c==33 || c==59)) {i=end;continue;}
            keep=end;
            if (size==1 && (c==43 || c==45 || c==42 || c==37 || c==47)) {i=end;continue;}
            bool numeric=c>=48 && c<=57;
            for (;i<end;++i) {
                c=uint8(body[i]);
                if (numeric) {
                    if (c<48 || c>57) revert BadPacket();
                } else {
                    c|=32;
                    if (c<97 || c>122) revert BadPacket();
                    body[i]=bytes1(c);
                }
            }
            substantive=true;
        }
        if (!substantive || n-count>1024) revert BadPacket();
        assembly ("memory-safe") {mstore(body,keep)}
        return keccak256(body);
    }

    /// @return reply Exactly the model's original answer frame, also emitted by v36.
    /// @return tokenId Zero if a duplicate, wallet at lifetime cap or collection complete.
    function ask(bytes calldata packet) external nonReentrant returns (bytes memory reply,uint256 tokenId) {
        if (MODEL.codehash!=MODEL_HASH) revert WrongModel();
        bytes32 key=questionKey(packet);
        // The model sees a common caller. Isolate each conversation even after sellout.
        bytes memory fresh=abi.encodePacked(bytes1(0x01),++sequence,packet[5:]);
        bool ok;
        (ok,reply)=MODEL.call(fresh);
        if (!ok || reply.length<4) revert InvalidReply();
        uint8 route=uint8(reply[0]);
        if ((route>21 && route<33) || route>64 || reply.length!=3+uint256(uint8(reply[1]))*256+uint8(reply[2])) revert InvalidReply();
        if (totalSupply<LIMIT && awards[msg.sender]<WALLET_LIMIT && editionOf[key]==0) {
            tokenId=++totalSupply;
            ++awards[msg.sender];
            editionOf[key]=tokenId;
            questionOf[tokenId]=key;
            emit Commemorated(msg.sender,tokenId,key);
            _safeMint(msg.sender,tokenId);
        }
    }

    /// @notice Bijective shuffle of 10 x 10 x 10 compositions. All works are
    /// publicly previewable. The next serial is predictable, not random.
    function traits(uint256 id) public pure returns (uint256 role,uint256 world,uint256 sky) {
        if (id==0 || id>LIMIT) revert InvalidArt();
        uint256 k=((id-1)*367+100)%1000;
        role=k%10;
        world=(k/10)%10;
        sky=(k/100+role*role+world*3)%10;
    }
    /// @dev The ten jewels along the top border spell the edition in binary.
    function signature(uint256 id) private pure returns (string memory) {
        bytes memory gems=bytes('<g fill="#ffedaa">');
        for(uint256 i; i<10; ++i) {
            string memory x=(i<5 ? 24+i*7 : 108+(i-5)*7).toString();
            gems=abi.encodePacked(gems,'<path d="M',x,' 7',
                (id & (512>>i))!=0 ? 'l2 2-2 2-2-2Z"/>' : 'v1h1v1h-1v1h-1V8h1Z" opacity=".34"/>');
        }
        return string.concat(string(gems),'</g>');
    }
    function artwork(uint256 id) public view returns (string memory) {
        (uint256 r,uint256 w,uint256 s)=traits(id);
        return string.concat(landscape.draw(w,s),spirit.draw(r,w),signature(id),'</svg>');
    }
    function labels(uint256 id) public pure returns (string memory, string memory, string memory) {
        (uint256 r,uint256 w,uint256 s)=traits(id);
        string[10] memory roles=["Seraph","Ronin","Beatmaker","Voyager","Sovereign","Moonwitch","Alchemist","Wayfinder","Cipher","Florist"];
        string[10] memory worlds=["Mirror Vale","Jade Pagoda","Amber Dunes","Frost Spires","Rose Garden","Neon Harbor","Ember Caldera","Tidal Ruins","Copper Grove","Starfall Keep"];
        string[10] memory skies=["Blood Moon","Eclipse","Ringed Giant","Binary Stars","Crescent","Crystal Gate","Meteor Shower","Star Compass","Moon Phases","Solar Crown"];
        return (roles[r],worlds[w],skies[s]);
    }
    function tokenURI(uint256 id) public view override returns (string memory) {
        _requireOwned(id);
        (string memory role,string memory world,string memory sky)=labels(id);
        string memory json=string.concat(
            '{"name":"CASP3R: First Light #',id.toString(),' - ',role,
            '","description":"One of the first 1,000 distinct eligible paid questions answered through First Light on Ethereum. Artwork and metadata are rendered entirely by immutable contracts.",',
            '"attributes":[{"trait_type":"Spirit","value":"',role,'"},{"trait_type":"World","value":"',world,
            '"},{"trait_type":"Sky","value":"',sky,'"}],"question_hash":"',uint256(questionOf[id]).toHexString(32),
            '","image":"data:image/svg+xml;base64,',Base64.encode(bytes(artwork(id))),'"}');
        return string.concat('data:application/json;base64,',Base64.encode(bytes(json)));
    }
}
