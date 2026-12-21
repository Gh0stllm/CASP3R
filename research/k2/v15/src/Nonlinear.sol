// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
import "./Features.sol";

contract Nonlinear is Features {
    constructor(bytes32 r) Features(r){}
    function residual(bytes calldata x) external pure returns(int[] memory y){
        require(x.length==36864);
        y=new int[](1536);
        for(uint j;j<1536;j++)y[j]=get(x,j)+get(x,j+1536);
    }
    // Rotary position coefficients generated once for this position.
    function rotate(bytes calldata x) external pure returns(int[] memory y){
        require(x.length==12*(2560+128));
        y=new int[](2560);
        for(uint i;i<2560;i++){
            int v=get(x,i^32);
            if((i&32)==0)v=-v;
            y[i]=(get(x,i)*get(x,2560+(i&63))+v*get(x,2624+(i&63)))>>64;
        }
    }
    // Compute SiLU(gate) * up in Q64. Inputs use the two halves of x.
    function gate(bytes calldata x) external pure returns(int[] memory y){
        require(x.length==24576);
        y=new int[](1024);
        for(uint i;i<1024;i++){
            int g=get(x,i);
            uint denom=decay(uint(g<0?-g:g)<<16);
            int sigmoid=int(((g>=0?Q:denom)<<80)/(Q+denom));
            y[i]=((g*sigmoid)>>80)*get(x,i+1024)>>64;
        }
    }
    function best(bytes calldata x) external pure returns(uint pos){
        uint n=x.length/12;
        require(n>0 && n<=4096 && n*12==x.length);
        int winner=get(x,0);
        for(uint i=1;i<n;i++){
            int s=get(x,i);
            if(s>winner){pos=i;winner=s;}
        }
    }
}
