"""Independent saved v30 math, code and sequence controls on the v37 accelerated path."""
from accelerated38 import setup,local_reader,Handler,HTTPServer,threading,tok
from fixture38 import base,json,CAP,save
from wire import ZERO

def cases():
    prior=base.parent/'v30/results'
    add=json.loads((prior/'span.json').read_text())['continued'][1]
    return [dict(add,name='addition')]+json.loads((prior/'current.json').read_text())

def main():
    info=setup()
    info.update(backend='optional accelerated revm loopback',cases=[])
    with HTTPServer(('127.0.0.1',0),Handler) as server:
        server.allowed=None
        threading.Thread(target=server.serve_forever,daemon=True).start()
        reader=local_reader(server)
        for ref in cases():
            ids=ref['ids']
            row,out,_=reader(server.server_port,CAP,b'',ZERO,ZERO,ZERO,ids,len(ref['tokens']))
            assert out==ref['tokens']
            assert all(row[k]==ref[k] for k in ('states','logits'))
            row.update(ids=ids,tokens=out,name=ref['name'],prompt=tok.decode(ids),text=tok.decode(out))
            info['cases'].append(row)
            print(row['name'],repr(row['text']),flush=True)
            save('continuations',info)
        server.shutdown()
if __name__=='__main__':main()
