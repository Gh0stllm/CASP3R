"""Eight-token control on both private runtimes, in separate processes on one Mac."""
from pathlib import Path
import sys,os,json,subprocess,time,ctypes as ct
root=Path(__file__).resolve().parent
def run(v):
    folder=root.parent/f'v{v}'
    sys.path.insert(0,str(folder))
    engine=__import__('accelerated'+str(v))
    provider=engine.provider
    prior=json.loads((folder/'results/accelerated.json').read_text())
    outcome=engine.setup()
    assert outcome['programs']==prior['programs']
    ref=prior['runs'][-1]
    sel=engine.artifact(engine.previous,'Hybrid')['methodIdentifiers']['generate(uint256[],uint256)']
    data=bytes.fromhex(engine.encode(sel,ref['ids'],len(ref['tokens'])))
    provider.lib.elapsed.argtypes=[ct.c_size_t]
    provider.lib.elapsed.restype=ct.c_double
    provider.lib.take_small.restype=ct.c_uint64
    provider.lib.take_small()
    start=time.perf_counter()
    status,gas,work,b=provider.invoke(130,data,engine.CAP,True)
    elapsed=time.perf_counter()-start
    assert not status and len(b)==32*(6+len(ref['tokens']))
    words=[int.from_bytes(b[i:i+32],'big') for i in range(0,len(b),32)]
    row=dict(version=v,ids=ref['ids'],tokens=words[6:],states=b[32:64].hex(),logits=b[64:96].hex(),
             inner_gas=words[3],accelerated=work,range_checked=provider.lib.take_small())
    for k in row:
        if k!='version':assert row[k]==ref[k],k
    steps=(len(row['ids'])+1)//2+len(row['tokens'])-1
    stamps=[provider.lib.elapsed(i+1) for i in range(steps)]
    assert stamps==sorted(stamps) and 0<stamps[0] and stamps[-1]<elapsed and provider.lib.elapsed(steps+1)<0
    row.update(seconds=elapsed,completed_seconds=stamps,first=stamps[-8],mean_followup=(stamps[-1]-stamps[-8])/7)
    print(json.dumps(row))
if __name__=='__main__':
    if len(sys.argv)>1:
        run(int(sys.argv[1]))
    else:
        results=[]
        for v in [29,30]:
            env=dict(os.environ,CARGO_TARGET_DIR=str(Path(os.environ['K2CACHE'])/f'target{v}'))
            raw=subprocess.check_output([sys.executable,'-B',__file__,str(v)],env=env)
            row=json.loads(raw.decode().splitlines()[-1])
            print(v,row['first'],row['mean_followup'],flush=True)
            results.append(row)
        (root/'results/paired_fast.json').write_text(json.dumps(results,indent=2)+'\n')
