"""Simulate exact Hadamard numerators and verify inverse on all 2-D weights."""
import ctypes as c
from state import matrices,blocks,prior,here,np,json
def run():
    fn=c.CDLL(str(here/'hadamard.so')).simulate
    fn.argtypes=[c.c_void_p,c.c_uint,c.c_void_p,c.c_void_p]
    fn.restype=c.c_int
    scratch=np.empty(65536*2,dtype=np.int64)
    assert scratch.ctypes.data%16==0
    def test(a):
        nz=np.zeros(17,dtype=np.uint64)
        assert a.flags.c_contiguous and a.shape[1:]==(256,256) and a.dtype==np.dtype('<u2')
        assert fn(a.ctypes.data,len(a),nz.ctypes.data,scratch.ctypes.data)==1
        return nz
    uniform=np.full((1,256,256),0x3f80,dtype='<u2')
    assert test(uniform).tolist()==[65536>>i for i in range(17)]
    uniform[:]=0
    uniform[0,0,0]=0x3f80
    assert test(uniform).tolist()==[1<<i for i in range(17)]
    nz=np.zeros(17,dtype=np.uint64)
    total=0
    for i,(name,x) in enumerate(matrices()):
        for a in blocks(x):
            nz+=test(a)
            total+=a.size
        if i%25==0:print(i,total,flush=True)
    assert total==prior['parameters']-57*1536
    d=dict(checkpoint=prior['checkpoint'],amplitudes=total,tiles=total//65536,
           nonzero_by_gate=nz.tolist(),inverse_checked=total,controls=['uniform','basis'])
    print(d)
    (here/'results/gates.json').write_text(json.dumps(d,indent=2)+'\n')
if __name__=='__main__':run()
