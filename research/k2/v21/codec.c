// Byte rANS with a per-chunk histogram of the exponent and high mantissa.
// Sign and low mantissa bits use a uniform model. All 65536 BF16 bit patterns survive.
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define L (1u<<23)
#define B 15
#define S (1u<<B)
#define N 4096
#define PUT(v) do { if(p==dst)return 0; *--p=(uint8_t)(v); } while(0)
#define EMIT16(v) do { PUT((v)&255);PUT((v)>>8); } while(0)
static inline unsigned sym(uint16_t x){return (x>>3)&4095;}
size_t pack(const uint16_t* in,size_t n,uint8_t* dst,size_t cap){
 if(!n || n>4000000)return 0;
 uint32_t count[N]={0},freq[N],base[N],k=0;
 for(size_t i=0;i<n;i++)if(!count[sym(in[i])]++)k++;
 // Round proportional cumulative counts, reserving a slot for every observed symbol.
 uint64_t sum=0; unsigned top=0;
 for(int i=0;i<N;i++){
   base[i]=top;
   sum+=count[i]*(uint64_t)(S-k);
   unsigned nxt=(sum+n/2)/n;
   unsigned prev=(sum-count[i]*(uint64_t)(S-k)+n/2)/n;
   freq[i]=nxt-prev+(count[i]>0); top+=freq[i];
 }
 if(top!=S)return 0;
 uint8_t *p=dst+cap; uint32_t x=L;
 for(size_t i=n;i--;){
   uint16_t w=in[i]; unsigned a=sym(w),f=freq[a];
   if(x>=(L>>4)*256){PUT(x);x>>=8;}
   x=(x<<4)|((w>>15)<<3)|(w&7);
   while(x>=((L>>B)*256)*f){PUT(x);x>>=8;}
   x=((x/f)<<B)+x%f+base[a];
 }
 EMIT16(x); EMIT16(x>>16);
 for(int i=N-1;i>=0;i--)if(freq[i]){EMIT16(freq[i]);EMIT16(i);}
 EMIT16(k);
 size_t len=(size_t)(dst+cap-p); memmove(dst,p,len);return len;
}
#define REFILL() while(x<L){if(p>=end)return 0;x=(x<<8)|*p++;}
static inline uint32_t be16(const uint8_t* p){return (p[0]<<8)|p[1];}
int unpack(const uint8_t* p,size_t size,uint16_t* out,size_t n){
 if(size<6)return 0;
 const uint8_t* end=p+size;
 uint32_t freq[N],base[N],top=0,k=be16(p);p+=2;
 uint16_t tab[S];
 if(k>N || size<6+4*k)return 0;
 int last=-1;
 for(unsigned j=0;j<k;j++,p+=4){
   int a=be16(p);unsigned f=be16(p+2);
   if(a<=last||a>=N||!f||top+f>S)return 0;
   last=a;base[a]=top;freq[a]=f;
   for(unsigned t=0;t<f;t++)tab[top++]=a;
 }
 if(top!=S)return 0;
 uint32_t x=(be16(p)<<16)|be16(p+2);p+=4;
 if(x<L||x>=(L<<8))return 0;
 for(size_t i=0;i<n;i++){
   uint32_t slot=x&(S-1),a=tab[slot];
   x=freq[a]*(x>>B)+slot-base[a];REFILL();
   out[i]=(uint16_t)((a<<3)|((x&8)<<12)|(x&7));x>>=4;REFILL();
 }
 return p==end&&x==L;
}
