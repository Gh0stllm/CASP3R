"""Generate the long-context fixture from the checked v25 and v17 contracts."""
from pathlib import Path
path=Path(__file__).resolve().parent
def build():
    vector=(path.parent/'v17/src/Vector.sol').read_text()
    assert vector.count("x.length<=1536*34")==1
    vector=vector.replace("x.length<=1536*34","x.length<=1536*130").replace("At most 32 terms per sum.","At most 128 terms per sum. Weighted values fit in 184 signed bits.")
    (path/'src/Vector.sol').write_text(vector)
    s=(path.parent/'v25/src/Hybrid.sol').read_text()
    s=s.replace('import {Dense} from "./Dense.sol";', '''interface Dense {
    function project(uint i,uint rows,bytes calldata x,bytes calldata y)
        external view returns(int[] memory lo,int[] memory hi);
}''').replace('import {Reader} from "./Reader.sol";','interface Reader { function embedding(uint id) external view returns(bytes memory); }')
    s=s.replace('Reader immutable reader;', 'Reader constant reader=Reader(address(131));').replace('Vector immutable vector;', 'Vector constant vector=Vector(address(129));').replace('Dense immutable dense;', 'Dense constant dense=Dense(address(128));')
    s=s[:s.index('    constructor(')]+'''    // For local preloaded state only. The host verifies all four program digests.
    constructor(bytes32 expected) {catalog=expected;}

'''+s[s.index('    function page('):]
    s=s.replace('bytes memory coeff=page(ROPE+past.length/12288,0,1536);','''uint pos=past.length/12288;
        // Keep the original 32 pages. Pack 15 extra positions into each new page.
        bytes memory coeff=pos<32 ? page(ROPE+pos,0,1536)
            : page(ROPE+32+(pos-32)/15,((pos-32)%15)*1536,1536);''')
    s=s.replace('ids.length+count<=33','ids.length+count<=129').replace('229*32','325*32')
    s=s.replace('tokens[t-ids.length]=next;', '''tokens[t-ids.length]=next;
                if(next==64019 || next==1){
                    uint length=t-ids.length+1;
                    assembly ("memory-safe") {mstore(tokens,length)}
                    last=tick-gasleft();
                    break;
                }''')
    assert '129,"length"' in s and '325*32' in s and '64019' in s
    (path/'src/Hybrid.sol').write_text(s)
if __name__=='__main__':build()
