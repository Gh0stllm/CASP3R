// Sign and low seven significand bits are one byte. Exponents share a prefix.
#include <stdint.h>
#include <stddef.h>
static unsigned digit(unsigned u){return ((u>>8)&128)|(u&127);}
static unsigned scale(unsigned u){return ((u>>7)&255)-89;}
static unsigned raw(unsigned b,unsigned e){return ((b&128)<<8)|((e+89)<<7)|(b&127);}

size_t pack(const uint16_t *a,unsigned r,unsigned w,const uint32_t *enc,
            const uint32_t *dec,uint8_t *out,size_t cap) {
    unsigned n=r*w;
    if(!n||w%8||n>65536||cap<32+3*n)return 0;
    uint8_t *p=out+4+n;
    unsigned b=0,nb=0,i=4;
    for(unsigned k=0;k<w;k+=8)for(unsigned y=0;y<r;y++)for(unsigned j=0;j<8;j+=2){
        unsigned at=y*w+k+j;
        unsigned x=a[at],z=a[at+1],l=scale(x),h=scale(z);
        if(l>38||h>38)return 0;
        out[i++]=digit(x);
        out[i++]=digit(z);
        uint32_t t=enc[64*l+h];
        unsigned len=t>>16;
        if(!len||len>12)return 0;
        b=(b<<len)|(t&4095); nb+=len;
        while(nb>=8){nb-=8;*p++=b>>nb;}
        if(t&32768){
            b=(b<<16)|(l<<8)|h;
            *p++=b>>(nb+8);*p++=b>>nb;
        }
    }
    if(nb)*p++=b<<(8-nb);
    unsigned size=p-out-4-n;
    for(unsigned j=0;j<4;j++)out[j]=size>>(24-8*j);
    for(unsigned j=0;j<4;j++)p[j]=0;
    // Verify with a forward bit cursor and the exported direct lookup table.
    unsigned bit=0;
    for(unsigned off=0;off<n;off+=2){
        const uint8_t *q=out+4+n+(bit>>3);
        uint32_t v=((uint32_t)q[0]<<24)|(q[1]<<16)|(q[2]<<8)|q[3];
        unsigned t=dec[(v<<(bit&7))>>20];
        bit+=t>>24;
        unsigned left=(t>>16)&255,right=(t>>8)&255;
        if(left==255){
            q=out+4+n+(bit>>3);
            unsigned z=((q[0]<<16)|(q[1]<<8)|q[2])>>(8-(bit&7));
            left=(z>>8)&255;right=z&255;
            bit+=16;
        }
        if(bit>size*8)return 0;
        unsigned pos=(off/8%r)*w+off/(8*r)*8+off%8;
        if(raw(out[4+off],left)!=a[pos]||raw(out[5+off],right)!=a[pos+1])return 0;
    }
    return (bit+7)/8==size?p-out:0;
}
