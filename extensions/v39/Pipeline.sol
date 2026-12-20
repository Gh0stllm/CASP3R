// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
interface IRouting {function route(string calldata,bool) external pure returns(uint8);}
interface ICompilation {function compile(string calldata) external pure returns(bytes memory,bytes memory);}

/// CASP3R v39. Use eth_call for drafts. A nested simulation returns the existing v38 constructor's
/// response as code. Always revert that inner call to discard the temporary CREATE.
/// No wallet or published user contract is involved.
contract Pipeline {
    IRouting private immutable router;
    ICompilation private immutable compiler;
    address private immutable partA;
    address private immutable partB;
    bytes32 private constant COMPOSER=0xad7dcc29848cf46129eecf4550a07ff55b9fe9143cf8dcc7ada6f3ddb87d288a;
    constructor(address r,address c,address a,address b){
        require(r.code.length>0 && c.code.length>0);
        router=IRouting(r);compiler=ICompilation(c);partA=a;partB=b;
        require(keccak256(program())==COMPOSER);
    }
    function program() private view returns(bytes memory b){
        address x=partA;address y=partB;
        uint n=x.code.length-1;uint m=y.code.length-1;
        b=new bytes(n+m);
        assembly("memory-safe"){
            extcodecopy(x,add(b,32),1,n)
            extcodecopy(y,add(add(b,32),n),1,m)
        }
    }
    function components() external view returns(address,address,address,address){
        return (address(router), address(compiler), partA, partB);
    }
    function composeOnly(string calldata prompt) external {
        require(msg.sender==address(this));
        bytes memory init=bytes.concat(program(),abi.encode(prompt));
        address tmp;
        assembly("memory-safe"){tmp:=create(0,add(init,32),mload(init))}
        require(tmp!=address(0)&&tmp.code.length>0);
        bytes memory envelope=abi.encodePacked(bytes4(0xcafe3838),tmp.code);
        assembly("memory-safe"){revert(add(envelope,32),mload(envelope))}
    }
    function process(string calldata prompt,bool follow) external returns(
        uint8 path,string memory issue,string memory source,bytes memory init,bytes memory runtime
    ){
        path=router.route(prompt,follow);
        if(path!=3)return (path,"","",init,runtime);
        (bool ok,bytes memory res)=address(this).call(abi.encodeCall(this.composeOnly,(prompt)));
        require(!ok && bytes4(res)==0xcafe3838);
        assembly ("memory-safe"){
            let n:=sub(mload(res),4)
            mcopy(add(res,32),add(res,36),n)
            mstore(res,n)
        }
        (issue,,source,,)=abi.decode(res,(string,string,string,string,string));
        if(bytes(issue).length==0){
            try compiler.compile(source) returns(bytes memory i,bytes memory r){
                init=i;runtime=r;
            } catch {
                return (path,"Unsupported draft. Simplify the rules or use the standard Solidity editor.","",init,runtime);
            }
        }
    }
}
