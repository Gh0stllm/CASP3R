// Exact BF16 magnitude prediction with one shared byte-rANS correction table.
#include <stdint.h>
#include <stddef.h>
#define L (1u<<23)
#define EMIT() do { if(!p)return 0; dst[--p]=(uint8_t)x; x>>=8; }while(0)

unsigned encode(const uint16_t *a,unsigned rows,unsigned w,const uint16_t *r,
                const uint16_t *c,const uint32_t *dict,uint8_t *dst,unsigned cap){
    unsigned p=cap,x=L;
    for(unsigned j=rows;j--;){
        unsigned b=r[j];
        for(unsigned i=w;i--;){
            unsigned v=a[j*w+i], d=(v-b-c[i])&32767;
            unsigned sym=dict[d>>4],freq=sym>>16;
            if(!freq)return 0;
            if(x>=(L>>5)*256)EMIT();
            x=(x<<5)|((v>>15)<<4)|(d&15);
            while(x>=(L>>14)*256*freq)EMIT();
            x=((x/freq)<<14)+(x%freq)+(sym&16383);
        }
    }
    for(unsigned i=0;i<4;i++)EMIT();
    return cap-p;
}

#define FILL() do {while(x<L){ if(at==n)return 0;x=(x<<8)|src[at++];}}while(0)
int decode(uint16_t *out,unsigned rows,unsigned w,const uint16_t *r,
           const uint16_t *c,const uint32_t *tab,const uint8_t *src,unsigned n){
    if(n<4)return 0;
    unsigned x=0,at=0;
    while(at<4)x=(x<<8)|src[at++];
    if(x<L || x>=L*256)return 0;
    for(unsigned j=0;j<rows;j++){
        for(unsigned i=0;i<w;i++){
            unsigned d=tab[x&16383];
            x=((d>>10)&2047)*(x>>14)+(d&1023);
            FILL();
            unsigned delta=((d>>21)<<4)|(x&15);
            out[j*w+i]=((delta+r[j]+c[i])&32767)|((x&16)<<11);
            x>>=5;
            FILL();
        }
    }
    return x==L && at==n;
}
