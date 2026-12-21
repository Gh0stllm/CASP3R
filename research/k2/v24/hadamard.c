// Exact numerators for H applied to every bit of a real, 16-qubit state.
// Denominators (input norm and sqrt(2) per gate) factor out globally.
#include <stdint.h>
#define N 65536
typedef __int128 wide;
static wide scaled(uint16_t v) {
    unsigned e=(v>>7)&255;
    if(!e)return 0;
    wide a=(wide)(128+(v&127))<<(e-63);
    return v>>15?-a:a;
}
static void sweep(wide *a,uint64_t *nz){
    for(unsigned k=0;k<16;k++){
        const unsigned stride=1u<<k;
        unsigned live=0;
        for(unsigned j=0;j<N;j+=stride*2){
            for(unsigned i=j;i<j+stride;i++){
                wide x=a[i], y=a[i+stride];
                a[i]=x+y; a[i+stride]=x-y;
                if(nz)live+=(x!=-y)+(x!=y);
            }
        }
        if(nz)nz[k+1]+=live;
    }
}
int simulate(const uint16_t *words, unsigned count, uint64_t *nz, wide *a) {
    for(unsigned j=0;j<count;j++,words+=N) {
        for(unsigned i=0;i<N;i++){
            unsigned e=(words[i]>>7)&255;
            // With e <= 140, 8 mantissa bits + 77 shift bits + 32 butterfly
            // stages stay strictly below the 127 magnitude bits available.
            if((words[i]&32767) && (e<63||e>140))return 0;
            a[i]=scaled(words[i]); nz[0]+=(a[i]!=0);
        }
        sweep(a,nz);
        sweep(a,0);
        for(unsigned i=0;i<N;i++)if(a[i]!=scaled(words[i])*N)return 0;
    }
    return 1;
}
