// Exact conditional rANS on magnitude. Put the sign and four low bits verbatim.
#include <stdint.h>
#define LO (1u<<23)
#define PUT() do{if(!at)return 0;out[--at]=x;x>>=8;}while(0)
void count(const uint16_t *a,const uint8_t *ctx,unsigned n,uint64_t *hist){
    for(unsigned j=0;j<n;j++)hist[2048*ctx[j]+((a[j]>>4)&2047)]++;
}
unsigned encode(const uint16_t *a,const uint8_t *ctx,unsigned n,const uint32_t *tab,
                uint8_t *out,unsigned cap){
    unsigned at=cap,x=LO;
    for(unsigned j=n;j--;){
        unsigned v=a[j], code=tab[2048*ctx[j]+((v>>4)&2047)],f=code>>16;
        if(!f)return 0;
        if(x>=(LO>>5)*256)PUT();
        x=(x<<5)|((v>>11)&16)|(v&15);
        while(x>=(LO>>16)*256*f)PUT();
        x=((x/f)<<16)+(x%f)+(code&65535);
    }
    for(unsigned j=0;j<4;j++)PUT();
    return cap-at;
}
#define FILL() do{while(x<LO){if(at>=len)return 0;x=(x<<8)|src[at++];}}while(0)
int decode(uint16_t *out,const uint8_t *ctx,unsigned n,const uint32_t *tab,
           const uint16_t *symbols,const uint8_t *src,unsigned len){
    if(len<4)return 0;
    unsigned at=0,x=0;
    while(at<4)x=(x<<8)|src[at++];
    if(x<LO||x>=LO*256)return 0;
    for(unsigned j=0;j<n;j++){
        unsigned c=ctx[j],s=symbols[c*65536+(x&65535)];
        unsigned code=tab[c*2048+s];
        x=(code>>16)*(x>>16)+(x&65535)-(code&65535);
        FILL();
        out[j]=((x&16)<<11)|(s<<4)|(x&15);
        x>>=5;
        FILL();
    }
    return at==len&&x==LO;
}
