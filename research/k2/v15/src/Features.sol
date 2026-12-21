// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;
contract Features {
    uint constant Q=1<<80;
    uint constant LN2=837963523372001241319907;
    bytes32 public immutable norms;
    constructor(bytes32 commitment){norms=commitment;}
    // Integer square root by monotone Newton iteration.
    function sqrt(uint n) private pure returns(uint x) {
        x=1<<92;
        for(;;){
            uint t=(x+n/x)>>1;
            if(t>=x)return x;
            x=t;
        }
    }
    // Values and normalizer weights are signed Q64, packed into 12 bytes.
    function get(bytes calldata src,uint j) internal pure returns(int v) {
        assembly ("memory-safe") {v:=sar(160,calldataload(add(src.offset,mul(j,12))))}
    }
    function rms(uint i,bytes32[6] calldata proof,bytes calldata w,bytes calldata x)
        external view returns(int[] memory y){
        require(i<57 && x.length==18432 && w.length==18432);
        bytes32 h=sha256(w);
        for(uint j=0;j<6;j++){
            h=(i&1)==0?sha256(abi.encodePacked(h,proof[j])):sha256(abi.encodePacked(proof[j],h));
            i>>=1;
        }
        require(h==norms);
        uint sum;
        for(uint j=0;j<1536;j++){
            int a=get(x,j);
            require(a>-(1<<80) && a<(1<<80));
            sum+=uint(a*a);
        }
        int divisor=int(sqrt(sum/1536+340282366920938463463374607431768));
        y=new int[](1536);
        for(uint j=0;j<1536;j++)y[j]=get(x,j)*get(w,j)/divisor;
    }
    // e^(-d), Q80. Reduce to [0,ln2), sum positive Taylor terms then invert.
    function decay(uint d) internal pure returns(uint){
        uint k=d/LN2;
        if(k>80)return 0;
        uint r=d%LN2;
        uint term=Q;
        uint acc=Q;
        for(uint j=1;j<=24;j++){
            term=term*r/(Q*j);
            acc+=term;
            if(term==0)break;
        }
        return ((Q*Q)/acc)>>k;
    }
    // One KV head, four query heads, all positions up to and including the current one.
    function attention(bytes calldata x) external pure returns(int[] memory y) {
        require(x.length%1536==0 && x.length>=4608 && x.length<=1536*34);
        uint n=x.length/1536-2;
        y=new int[](256);
        int[] memory a=new int[](n);
        for(uint h=0;h<4;h++){
            int peak=type(int256).min;
            for(uint j=0;j<n;j++){
                int score;
                for(uint d=0;d<64;d++){
                    score+=get(x,h*64+d)*get(x,256+j*64+d);
                }
                // Q128 / sqrt(64) converted to Q80
                a[j]=score>>51;
                if(a[j]>peak)peak=a[j];
            }
            int total;
            for(uint j=0;j<n;j++){
                a[j]=int(decay(uint(peak-a[j])));
                total+=a[j];
            }
            for(uint d=0;d<64;d++){
                int sum;
                for(uint j=0;j<n;j++)sum+=a[j]*get(x,256+(n+j)*64+d);
                y[64*h+d]=sum/total;
            }
        }
    }
}
