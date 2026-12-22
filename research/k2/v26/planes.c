// Factor each bit plane over GF(2), rebuilding each row as a subset of the basis.
#include <stdint.h>
#include <stddef.h>
int scan(const uint16_t *m,size_t h,size_t w,uint64_t *bins){
    if (h%64 || w%64) return 0;
    for(size_t y=0;y<h;y+=64)for(size_t x=0;x<w;x+=64){
        uint64_t plane[16][64]={0};
        for(unsigned i=0;i<64;i++)for(unsigned j=0;j<64;j++){
            unsigned v=m[(y+i)*w+x+j];
            for(unsigned k=0;k<16;k++)plane[k][i]|=(uint64_t)((v>>k)&1)<<j;
        }
        for(unsigned k=0;k<16;k++){
            uint64_t basis[64]={0},rows[64]={0};
            unsigned rank=0;
            for(unsigned i=0;i<64;i++){
                uint64_t v=plane[k][i];
                while(v){
                    unsigned b=__builtin_ctzll(v);
                    if(!basis[b]){basis[b]=v;rank++;}
                    rows[i]|=UINT64_C(1)<<b;
                    v^=basis[b];
                }
            }
            // A dense two-factor encoding only needs the occupied basis columns.
            for(unsigned i=0;i<64;i++){
                uint64_t v=0;
                for(uint64_t t=rows[i];t;t&=t-1)v^=basis[__builtin_ctzll(t)];
                if(v!=plane[k][i]) return 0;
            }
            bins[65*k+rank]++;
        }
    }
    return 1;
}
