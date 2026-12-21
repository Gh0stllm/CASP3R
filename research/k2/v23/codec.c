// Lossless, byte-aligned groups of eight 11-bit indices, plus exact exceptions.
#include <stdint.h>
#include <stddef.h>

static void word(uint8_t *p,uint32_t n){
    p[0]=n>>24; p[1]=n>>16; p[2]=n>>8; p[3]=n;
}
static uint32_t get(const uint8_t *p) {
    return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];
}

size_t encode(const uint16_t *a,unsigned r,unsigned w,const uint16_t *code,
              const uint16_t *original,uint8_t *base) {
    unsigned n=r*w;
    if (!n || n>65536 || w%8) return 0;
    uint8_t *p=base+4, *extra=p+n*11/8;
    for(unsigned k=0;k<w;k+=8) for(unsigned j=0;j<r;j++) {
        __uint128_t t=0;
        for(unsigned z=0;z<8;z++) {
            unsigned off=j*w+k+z;
            unsigned c=code[a[off]];
            if(c>=2048) {
                word(extra,(off<<16)|(c<<3)); extra+=4;
                c=128;
            }
            t=(t<<11)|c;
        }
        for(int q=10;q>=0;q--){p[q]=t; t>>=8;}
        p+=11;
    }
    word(base,extra-p);
    // Independent byte-slice unpack and compare with input, including all exceptions.
    const uint8_t *tail=p;
    for(unsigned k=0;k<w;k+=8) for(unsigned j=0;j<r;j++) for(unsigned z=0;z<8;z++) {
        unsigned off=j*w+k+z;
        unsigned bit=((k/8*r+j)*8+z)*11;
        const uint8_t *b=base+4+bit/8;
        unsigned c=(((b[0]<<16)|(b[1]<<8)|b[2])>>(13-bit%8))&2047;
        if(c==128 && tail<extra && get(tail)>>16==off) {
            c=(get(tail)&65535)>>3;
            tail+=4;
        }
        if(c<128 || original[c]!=a[off])return 0;
    }
    return tail==extra?(size_t)(extra-base):0;
}
