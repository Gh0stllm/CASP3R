"""Optional local audit. Rebuild the two page commitments without a node or ML libraries."""
from pathlib import Path
import hashlib,json,os,struct

here=Path(__file__).resolve().parent
source=Path(os.environ['K2CACHE'])/'procedural25/stream.bin'
assert __debug__
def read(name):
    return json.loads((here/'results'/(name+'.json')).read_text())

def sha(b):
    return hashlib.sha256(b).digest()

def check(parts,root,stats):
    digest=bytearray()
    size=count=gas=0
    used=0
    for page in parts:
        assert 0<len(page)<=24575 and (not used or used==24575)
        used=len(page)
        digest.extend(sha(page))
        n=used+1
        size+=n
        count+=1
        # Ten init bytes, including PUSH2 length. Runtime starts with a zero byte.
        zeros=page.count(0)+1+n.to_bytes(2,'big').count(0)
        w=(n+31)//32
        gas+=53000+16*(n+10)-12*zeros+2*((n+41)//32)+16+6*w+w*w//512+200*n
    top=b''.join(sha(digest[i:i+16384]) for i in range(0,len(digest),16384))
    assert sha(top).hex()==root
    assert dict(count=count,size=size,gas=gas)==stats
    print(count,'payload pages',size,'bytes',gas,'gas')

def main():
    full=read('trial')
    hybrid=read('hybrid')
    assert source.stat().st_size==read('layout')['bytes']
    with source.open('rb') as f:
        check(iter(lambda:f.read(24575),b''),full['root'],full['pages']['stream'])
        # Re-index the contiguous embedding region, starting from its descriptor.
        f.seek(20)
        h,w,p,o,t=struct.unpack('>5I',f.read(20))
        assert (h,w)==(64256,1536)
        f.seek(t)
        table=f.read(65536)
        f.seek(o)
        ends=struct.unpack('>4017I',f.read(4017*4))
        f.seek(p)
        region=bytearray(f.read(ends[-1]-p))
        start=40+len(table)
        for i,value in enumerate(ends):
            struct.pack_into('>I',region,o-p+i*4,value-p+start)
        header=bytes(20)+struct.pack('>5I',h,w,start,o-p+start,40)
        b=header+table+region
        check((b[i:i+24575] for i in range(0,len(b),24575)),hybrid['root'],hybrid['pages']['0x400'])
if __name__=='__main__':main()
