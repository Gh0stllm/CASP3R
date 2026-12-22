"""Regenerate controllers with real page resolution. Keep v30 math unchanged."""
from inputs import root,record
layout=record(32,'layout')
def start(i):return layout['ranges'][hex(i)][1]
def patch(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def put(name,s):
    s=patch(s,'pragma solidity 0.8.30;', 'pragma solidity 0.8.30;\nimport {Pages} from "./Pages.sol";')
    (root/'src'/(name+'.sol')).write_text(s)
def source(v,name):return (root.parent/f'v{v}/src/{name}.sol').read_text()
def build():
    s=source(30,'Span')
    s=patch(s,'on a preloaded local EVM.', 'with nonce-indexed CREATE pages.')
    s=patch(s,'contract Span {','''contract Span {
    address private immutable factory;
    constructor(address creator){factory=creator;}
''')
    a=s.index('        assembly',s.index('function load('))
    b=s.index('    // Reserve',a)
    s=s[:a]+'''        uint cursor=first+at/24575;
        uint pos=at%24575;
        while(size!=0){
            address page=Pages.at(factory,cursor++);
            assembly ("memory-safe") {
                let n:=sub(24575,pos)
                if gt(n,size) {n:=size}
                if lt(extcodesize(page),add(add(n,pos),1)) {revert(0,0)}
                extcodecopy(page,dst,add(pos,1),n)
                size:=sub(size,n)
                dst:=add(dst,n)
                pos:=0
            }
        }
    }
'''+s[b:]
    s=patch(s,'load(0x2000000,',f'load({start(0x200)},')
    s=patch(s,'bytes memory palette =',f'address addr=Pages.at(factory,{start(0x206)}+i);\n        bytes memory palette =')
    s=patch(s,'            let addr := add(0x2060000,i)\n','')
    s=patch(s,'assembly ("memory-safe") {extcodecopy(0x2050000,',f'address directory=Pages.at(factory,{start(0x205)});\n        assembly ("memory-safe") {{extcodecopy(directory,')
    s=patch(s,'            root:=mload(add(p,64))\n        }',f'''            root:=mload(add(p,64))
        }}
        first=first-0x1000000+{start(0x100)};''')
    put('Span',s)
    s=source(25,'Reader')
    s=patch(s,'constructor(bytes32 expected) {root=expected;}','''address private immutable factory;
    constructor(bytes32 expected,address creator) {root=expected;factory=creator;}''')
    s=patch(s,'uint size=address(uint160(a)).code.length;', 'address page=Pages.at(factory,a);\n        uint size=page.code.length;')
    s=patch(s,'extcodecopy(a,','extcodecopy(page,')
    for a,i in [('0x6000000-1',0x5ff),('0x5000000',0x500),('0x4000000',0x400)]:
        s=patch(s,'data('+a,'data('+str(start(i)))
    put('Reader',s)
    s=source(25,'Hybrid').replace('Dense','Span')
    s=patch(s,'Fixed addresses require preloaded state.', 'Data pages are created in order by Factory.')
    s=patch(s,'    Reader immutable reader;', '    address immutable factory;\n    Reader immutable reader;')
    s=patch(s,'Reader r, bytes32 code) {','Reader r, bytes32 code, address creator) {\n        factory=creator;')
    for i in [0x302,0x303,0x304]:
        s=patch(s,hex(i<<16),str(start(i)))
    s=patch(s,'        b=new bytes(size);','        a=uint160(Pages.at(factory,a));\n        b=new bytes(size);')
    s=patch(s,'assembly ("memory-safe") {extcodecopy(add(NORM,i),','address addr=Pages.at(factory,NORM+i);\n        assembly ("memory-safe") {extcodecopy(addr,')
    s=patch(s,'assembly ("memory-safe") {extcodecopy(PLAN,','address planAddr=Pages.at(factory,PLAN);\n        assembly ("memory-safe") {extcodecopy(planAddr,')
    put('Hybrid',s)
if __name__=='__main__':build()
