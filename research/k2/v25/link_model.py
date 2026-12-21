"""Reuse the v23 pair/attention implementation, changing only its model data source."""
from pathlib import Path
here=Path(__file__).resolve().parent
src=here.parent/'v23/src'
s=(src/'Dense.sol').read_text()
s=s[:s.index('///')]+'''import {Generator} from "./Generator.sol";

contract Dense is Generator {
    constructor(bytes32 commitment) Generator(commitment) {}
    function evaluate(uint i,uint rows,int[] memory input) private view returns(int[] memory out) {
        require(rows%16==0 && rows>0 && rows<=64256);
        out=new int[](rows);
        for(uint r;r<rows;r+=16) {
            uint mark;
            assembly ("memory-safe") {mark:=mload(64)}
            int[16] memory values=this.dot(i,r/16,input);
            assembly ("memory-safe") {
                mcopy(add(add(out,32),shl(5,r)),values,512)
                mstore(64,mark)
            }
        }
    }
'''+s[s.index('    function shift'):s.index('    function dot')]+s[s.index('    function single'):]
s=s.replace('        dictionary();\n','')
(here/'src/Dense.sol').write_text(s)
s=(src/'Model.sol').read_text()
s=s[:s.index('    uint constant EMB')]+s[s.index('    uint constant NORM'):]
s=s[:s.index('    function embedding')]+'''    function embedding(uint id) private view returns(bytes memory x) {
        bytes memory data=dense.embedding(id);
        require(data.length==3072);
'''+s[s.index('        x=new bytes(18432'):]
s=s.replace('add(add(data,32),mul(mod(id,7),3072))','add(data,32)').replace('301*32','229*32')
s=s.replace('embedding(id,entry(plan,229+id/896))','embedding(id)').replace('embedding(ids[t+1],entry(plan,229+ids[t+1]/896))','embedding(ids[t+1])')
assert '229+' not in s
(here/'src/Model.sol').write_text(s)
