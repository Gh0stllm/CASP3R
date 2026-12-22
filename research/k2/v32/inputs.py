"""Stream the exact v30 pages into sequential CREATE batches."""
from pathlib import Path
import os,sys,hashlib,json,struct
root=Path(__file__).resolve().parent
cache=Path(os.environ['K2CACHE'])/'v32'
cache.mkdir(exist_ok=True)
def record(version,key):return json.loads((root.parent/f'v{version}/results/{key}.json').read_text())
def save(name,d):(root/'results'/f'{name}.json').write_text(json.dumps(d,indent=2)+'\n')
ref=record(30,'span')
def batches():
    with (cache/'pages.bin').open('rb') as f:
        while h:=f.read(4):
            n=struct.unpack('>I',h)[0]
            b=f.read(n)
            assert len(b)==n
            yield b
def build():
    sys.path.insert(0,str(root.parent/'v30'))
    import replay30
    ranges={}
    counts={}
    page=1
    current=bytearray()
    fold=hashlib.sha256()
    nbytes=npacked=ntx=0
    with (cache/'pages.bin').open('wb') as out:
        def flush():
            nonlocal ntx,npacked
            if not current:return
            fold.update(current)
            out.write(struct.pack('>I',len(current))+current)
            ntx+=1
            npacked+=len(current)
            current.clear()
        def put(slot,code):
            nonlocal page,nbytes
            assert code[0]==0 and 1<len(code)<=24576
            prefix=hex(slot>>16)
            if prefix not in ranges:
                ranges[prefix]=[slot,page]
                counts[prefix]=0
            origin,start=ranges[prefix]
            assert slot-origin==page-start==counts[prefix]
            counts[prefix]+=1
            if not current:current.extend(page.to_bytes(2,'big'))
            current.extend(len(code).to_bytes(2,'big')+code)
            nbytes+=len(code)
            if page%3==0:flush()
            page+=1
        # v30 emits each palette before its matrix. Keep them in their own contiguous run.
        palettes=[]
        def accept(slot,code):
            if slot>>16==0x206:palettes.append((slot,code))
            else:put(slot,code)
        roots=replay30.provision(accept)
        for slot,code in palettes:put(slot,code)
        flush()
    assert all(ref[k]==v for k,v in roots.items())
    assert counts=={k:v['count'] for k,v in ref['pages'].items()}
    assert nbytes==ref['page_bytes'] and page-1==61614 and ntx==20538
    report=dict(counts=counts,ranges=ranges,page_bytes=nbytes,input_bytes=npacked,transactions=ntx,sha256=fold.hexdigest(),**roots)
    print(report)
    save('layout',report)
if __name__=='__main__':build()
