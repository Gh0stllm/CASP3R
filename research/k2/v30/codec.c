// Retain the v29 11-bit base stream. Corrections now use either a
// 9-bit gap + 7-bit adjustment, or a 16-bit position + global offset.
#include <stdint.h>
#include <stddef.h>
static void put(uint8_t *p,unsigned x){p[0]=x>>8;p[1]=x;}
static unsigned get(const uint8_t *p){return (p[0]<<8)|p[1];}
size_t encode(const uint16_t *a,unsigned r,unsigned w,const uint16_t *base,
              const uint16_t *sel,const uint16_t *global,const int64_t *values,
              const int64_t *palette,const int64_t *delta,uint8_t *out,int64_t *decoded) {
    unsigned n=r*w;
    if(!n || n>65536 || w%8)return 0;
    uint8_t *p=out+4;
    for(unsigned k=0;k<w;k+=8) for(unsigned j=0;j<r;j++){
        __uint128_t t=0;
        for(unsigned z=0;z<8;z++) {
            unsigned b=base[a[j*w+k+z]];
            if(b>=2016)return 0;
            t=(t<<11)|(b+32);
        }
        for(int z=10;z>=0;z--){p[z]=(uint8_t)t;t>>=8;}
        p+=11;
    }
    uint8_t *q=p;
    unsigned last=0;
    for(unsigned j=0;j<n;j++){
        unsigned c=sel[a[j]];
        if(!c)continue;
        if(c>127)return 0;
        while(j-last>511){put(q,511<<7);q+=2;last+=511;}
        put(q,((j-last)<<7)|c);
        q+=2;
        last=j;
    }
    // Pad with zero adjustments for a four-record unrolled decoder.
    while((q-p)%8){put(q,0);q+=2;}
    if(q-p>65535)return 0;
    put(out,q-p);
    uint8_t *end=q;
    for(unsigned j=0;j<n;j++){
        unsigned v=a[j];
        if(!v || base[v] || sel[v])continue;
        if(!global[v] || global[v]>=8192)return 0;
        put(end,j);put(end+2,global[v]*8);end+=4;
    }
    if(end-q>65535)return 0;
    put(out+2,end-q);
    for(unsigned i=0;i<n;i++){
        unsigned bit=i*11;
        uint8_t *b=out+4+bit/8;
        unsigned code=(((b[0]<<16)|(b[1]<<8)|b[2])>>(13-bit%8))&2047;
        if(code<32)return 0;
        decoded[(i/8%r)*w+(i/(8*r))*8+i%8]=palette[code-32];
    }
    unsigned pos=0;
    for(;p<q;p+=2){
        unsigned t=get(p);
        pos+=t>>7;
        if(pos>=n)return 0;
        decoded[pos]+=delta[t&127];
    }
    for(;q<end;q+=4){
        unsigned idx=get(q);
        if(idx>=n)return 0;
        decoded[idx]+=values[get(q+2)/8];
    }
    for(unsigned i=0;i<n;i++)if(decoded[i]!=values[global[a[i]]])return 0;
    return (size_t)(end-out);
}
