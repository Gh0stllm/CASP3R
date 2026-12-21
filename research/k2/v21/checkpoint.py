"""Losslessly encode the pinned K2 BF16 checkpoint. Never replace an existing archive."""
import os,json,hashlib,ctypes,struct,sys,tempfile
from contextlib import nullcontext
from pathlib import Path
import numpy as np
assert sys.byteorder=='little' and __debug__
revision='d667db32e733f611f7451679bda97bbd1baa710f'
digest='6392cc67c8dcc7aef1575f94ecdf3c7113b7d0e8f4e7058c4c3c74d4d876c365'
url=f'https://huggingface.co/IFM/K2-Horizon-0.9B/resolve/{revision}/model-00000-of-00001.safetensors'
cache=Path(os.getenv('K2CACHE','../k2cache'))
source=cache/'model.safetensors'
packed=cache/'lossless.bin'
out=Path('results');out.mkdir(exist_ok=True)
chunk=2097152
sha=lambda b:hashlib.sha256(b).digest()
def hashfile(f):
    h=hashlib.sha256()
    with open(f,'rb') as z:
        for a in iter(lambda:z.read(4<<20),b''):h.update(a)
    return h.hexdigest()
lib=ctypes.CDLL('./codec.so')
P=ctypes.c_void_p; S=ctypes.c_size_t
lib.pack.argtypes=lib.unpack.argtypes=[P,S,P,S]
lib.pack.restype=S;lib.unpack.restype=ctypes.c_int
def encode(data):
    buf=ctypes.create_string_buffer(len(data)*2+20000)
    size=lib.pack(data,len(data)//2,buf,len(buf))
    assert size
    return buf[:size]
def decode(code,n):
    raw=ctypes.create_string_buffer(n)
    if not lib.unpack(code,len(code),raw,n//2):raise ValueError('corrupt stream')
    return raw.raw
def blocks(f):
    with (open(f,'rb') if not hasattr(f,'read') else nullcontext(f)) as z:
        assert z.read(4)==b'K210'
        header=z.read(int.from_bytes(z.read(4),'big'))
        yield header
        while True:
            q=z.read(8)
            if not q:break
            n,m=struct.unpack('>II',q)
            assert 0<n<=chunk and 0<m<=chunk*2+20000
            code=z.read(m);assert len(code)==m
            yield decode(code,n)
def test():
    for a in [bytes(1000),np.arange(65536,dtype='<u2').tobytes(),os.urandom(2097152)]:
        c=encode(a);assert decode(c,len(a))==a
        try: decode(c[:-1],len(a))
        except ValueError:continue
        raise AssertionError
def main():
    test()
    expected=json.loads((out/'archive.json').read_text())
    assert hashfile(source)==digest==expected['source_sha256']
    if packed.exists():
        assert hashfile(packed)==expected['archive_sha256']
        print('Archive already matches the pinned digest')
        return
    with source.open('rb') as z, tempfile.NamedTemporaryFile(dir=cache) as p:
        prefix=z.read(8)
        header=prefix+z.read(int.from_bytes(prefix,'little'))
        assert len(header)==expected['header_bytes']
        p.write(b'K210'+struct.pack('>I',len(header))+header)
        for a in iter(lambda:z.read(chunk),b''):
            c=encode(a)
            p.write(struct.pack('>II',len(a),len(c))+c)
        p.flush()
        assert hashfile(p.name)==expected['archive_sha256']
        z.seek(0)
        for b in blocks(p.name):
            assert z.read(len(b))==b
        assert not z.read(1)
        os.link(p.name,packed)
    print('Archive round-trip passed')

if __name__=='__main__':
    main()
