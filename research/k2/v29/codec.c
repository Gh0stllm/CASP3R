// Lossless per-matrix codes with 24-bit (gap, global index) corrections.
// Each group remains independently decodable. The separate decoder checks
// every value against the original BF16 bit pattern before returning.
#include <stdint.h>
#include <stddef.h>
static void put24(uint8_t **ptr, uint32_t gap, uint32_t id){
    uint32_t x=gap*8192u+id;
    uint8_t *p=*ptr;
    p[0]=x>>16; p[1]=x>>8; p[2]=x; *ptr=p+3;
}
static uint32_t get24(const uint8_t *p){
    return ((uint32_t)p[0]<<16)|((uint32_t)p[1]<<8)|p[2];
}
size_t encode(const uint16_t *a,unsigned r,unsigned w,const uint16_t *local,
              const uint16_t *lookup,const uint16_t *ids,const uint16_t *global,
              uint8_t *base, uint16_t *decoded) {
    unsigned n=r*w;
    if(!n || n>65536 || w%8) return 0;
    uint8_t *p=base+4, *extra=p+n*11/8;
    uint32_t last=0;
    for(unsigned j=0;j<n;j++) if(local[a[j]]==32 && a[j]){
        if(!global[a[j]] || global[a[j]]>=8192) return 0;
        while(j-last>2047){put24(&extra,2047,0);last+=2047;}
        put24(&extra,j-last,global[a[j]]);
        last=j;
    }
    for(unsigned k=0;k<w;k+=8) for(unsigned j=0;j<r;j++){
        __uint128_t t=0;
        for(unsigned z=0;z<8;z++) t=(t<<11)|local[a[j*w+k+z]];
        for(int z=10;z>=0;z--){p[z]=(uint8_t)t; t>>=8;}
        p+=11;
    }
    uint32_t b=(uint32_t)(extra-p);
    for(int i=0;i<4;i++)base[i]=b>>(24-8*i);
    for(unsigned i=0;i<n;i++){
        unsigned bit=i*11;
        uint32_t code=(get24(base+4+bit/8)>>(13-bit%8))&2047;
        if(code<32)return 0;
        decoded[(i/8%r)*w+(i/(8*r))*8+i%8]=ids[lookup[code-32]];
    }
    unsigned pos=0;
    while(p<extra){
        uint32_t t=get24(p);
        p+=3;
        pos+=t>>13;
        if(pos>=n)return 0;
        if(t&8191){
            if(decoded[pos])return 0;
            decoded[pos]=ids[t&8191];
        }
    }
    for(unsigned i=0;i<n;i++)if(decoded[i]!=a[i])return 0;
    return (size_t)(extra-base);
}
