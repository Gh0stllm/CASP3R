// Conditional byte rANS for exact BF16 recovery from a learned predictor.
// Context is the magnitude bucket, the sign is coded relative to the prediction.
#include <stdint.h>
#define LO (1u<<23)
#ifndef PREC
#define PREC 14
#endif
#define MASK ((1u<<PREC)-1)
static unsigned ctx(unsigned p){
    unsigned x=(p&32767)>>6;
    return x<224?0:x>255?31:x-224;
}
void count(const uint16_t *a,const uint16_t *p,unsigned n,uint64_t *hist){
    for(unsigned j=0;j<n;j++){
        unsigned v=p?p[j]:0;
        hist[4096*ctx(v)+((a[j]^(v&32768))>>4)]++;
    }
}
#define PUT() do{if(!at)return 0;out[--at]=x;x>>=8;}while(0)
unsigned encode(const uint16_t *a,const uint16_t *p,unsigned n,const uint32_t *table,
                uint8_t *out,unsigned cap){
    unsigned at=cap,x=LO;
    for(unsigned j=n;j--;){
        unsigned v=p?p[j]:0,d=a[j]^(v&32768);
        unsigned code=table[4096*ctx(v)+(d>>4)],f=code>>16;
        if(!f)return 0;
        if(x>=(LO>>4)*256)PUT();
        x=(x<<4)|(d&15);
        while(x>=(LO>>PREC)*256*f)PUT();
        x=((x/f)<<PREC)+(x%f)+(code&MASK);
    }
    for(unsigned j=0;j<4;j++)PUT();
    return cap-at;
}
#define FILL() do{while(x<LO){if(at>=len)return 0;x=(x<<8)|src[at++];}}while(0)
int decode(uint16_t *out,const uint16_t *p,unsigned n,const uint32_t *table,
           const uint16_t *symbols,const uint8_t *src,unsigned len){
    if(len<4)return 0;
    unsigned at=0,x=0;
    while(at<4)x=(x<<8)|src[at++];
    if(x<LO||x>=LO*256)return 0;
    for(unsigned j=0;j<n;j++){
        unsigned v=p?p[j]:0,c=ctx(v),s=symbols[c*(1u<<PREC)+(x&MASK)];
        unsigned code=table[c*4096+s];
        x=(code>>16)*(x>>PREC)+(x&MASK)-(code&MASK);
        FILL();
        out[j]=((s<<4)|(x&15))^(v&32768);
        x>>=4;
        FILL();
    }
    return at==len&&x==LO;
}
