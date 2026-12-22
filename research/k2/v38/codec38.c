// Exact Q45 projection pages. Code 32 is the zero anchor. The low 32
// codes refer to extra values copied over scratch memory for one dot product.
#include <stdint.h>
#include <stddef.h>
static void put(uint8_t *p,unsigned x){p[0]=x>>8;p[1]=x;}
static unsigned get(const uint8_t *p){return (p[0]<<8)|p[1];}
size_t encode(const uint16_t *a,unsigned r,unsigned w,const uint16_t *base,
              const uint16_t *sel,const uint16_t *global,const int64_t *values,
              const int64_t *palette,const int64_t *delta,uint8_t *out,int64_t *decoded){
    unsigned n=r*w;
    if(!n || n>65536 || w%8)return 0;
    uint8_t *p=out+4;
    for(unsigned k=0;k<w;k+=8)for(unsigned j=0;j<r;j++){
        __uint128_t t=0;
        for(unsigned z=0;z<8;z++){
            unsigned b=base[a[j*w+k+z]];
            if(b>=2048)return 0;
            t=(t<<11)|((b+32)&2047);
        }
        for(int z=10;z>=0;z--){p[z]=(uint8_t)t;t>>=8;}
        p+=11;
    }
    uint16_t codes[66000];
    unsigned last=0,num=0;
    for(unsigned j=0;j<n;j++){
        unsigned c=sel[a[j]];
        if(!c)continue;
        if(c>63)return 0;
        while(j-last>255){codes[num++]=255<<6;last+=255;}
        codes[num++]=((j-last)<<6)|c;
        last=j;
    }
    while(num%8)codes[num++]=0;
    if(num*14/8>65535)return 0;
    uint8_t *q=p;
    for(unsigned j=0;j<num;j+=8){
        __uint128_t t=0;
        for(int k=0;k<8;k++)t=(t<<14)|codes[j+k];
        for(int k=13;k>=0;k--){q[k]=t;t>>=8;}
        q+=14;
    }
    put(out,q-p);
    uint8_t *end=q;
    for(unsigned j=0;j<n;j++){
        unsigned v=a[j];
        if(!v || base[v] || sel[v])continue;
        if(!global[v] || global[v]>=8192 || end-q>=65532)return 0;
        put(end,j);put(end+2,global[v]*8);end+=4;
    }
    put(out+2,end-q);
    for(unsigned i=0;i<n;i++){
        unsigned bit=i*11;
        uint8_t *b=out+4+bit/8;
        unsigned code=(((b[0]<<16)|(b[1]<<8)|b[2])>>(13-bit%8))&2047;
        decoded[(i/8%r)*w+(i/(8*r))*8+i%8]=palette[(code+2016)&2047];
    }
    unsigned pos=0;
    for(;p<q;p+=14){
        __uint128_t t=0;
        for(int k=0;k<14;k++)t=(t<<8)|p[k];
        for(int k=7;k>=0;k--){
            unsigned code=(t>>(k*14))&16383;
            pos+=code>>6;
            if(pos>=n)return 0;
            decoded[pos]+=delta[code&63];
        }
    }
    for(;q<end;q+=4){
        unsigned idx=get(q);
        if(idx>=n)return 0;
        decoded[idx]+=values[get(q+2)/8];
    }
    for(unsigned i=0;i<n;i++)if(decoded[i]!=values[global[a[i]]])return 0;
    return (size_t)(end-out);
}
