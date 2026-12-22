from bootstrap import *
def check(kernel):
    selector=artifact(here,'Adjusted')['methodIdentifiers']['project(uint256,uint256,bytes,bytes)']
    a=Run(single=True)
    def probe(width,paired,kind):
        key,(unused,i,w,h)=min(((k,d) for k,d in matrix_groups().items() if d[2]==width),key=lambda t:t[1][3])
        def vec(j):
            vals=[int((k*37+j)%255-127)<<61 for k in range(w)]
            if kind=='fallback':vals[7]=1
            return vals
        def packed(vs):return live.dyn(b''.join(n.to_bytes(12,'big',signed=True) for n in vs))
        x=vec(0)
        y=vec(213) if paired else []
        data=selector+(u(i)+u(h)+u(128)+u(128+32+12*w)+packed(x)+packed(y)).hex()
        out,_=read(evm.port,kernel,data,CAP)
        scaled=np.ldexp((a.arr(key).astype('<u4')<<16).view('<f4').astype('float64'),45).astype('int64')
        for j,z in enumerate((x,y)):
            offset=int.from_bytes(out[32*j:32*j+32],'big')
            assert int.from_bytes(out[offset:offset+32],'big')==(h if z else 0)
            if z:
                base=np.array([(k*37+213*j)%255-127 for k in range(w)],dtype='int64')
                if kind=='fallback': base[7]=0
                vals=scaled@base
                expected=[(int(value)<<61)+(int(scaled[q,7]) if kind=='fallback' else 0) for q,value in enumerate(vals)]
                assert b''.join(n.to_bytes(32,'big',signed=True) for n in expected)==out[offset+32:offset+32+32*h],(width,kind,j)
        return data
    for w in (1536,2048,5120):
        probe(w,False,'single')
        probe(w,True,'pair')
        data=probe(w,True,'fallback')
        print('projection checks',w)
    offset=96*int(data[8:72],16)
    first=int.from_bytes((store/'descriptor.bin').read_bytes()[offset:offset+32],'big')
    palette=0x2060000+offset//96
    for addr,byte in [(0x2000000,34),(0x2050000,34),(palette,34),(palette,4041),(first,34)]:
        original=evm.rpc('eth_getCode',slot(addr),'latest')
        ix=2+2*byte
        changed=original[:ix]+format(int(original[ix:ix+2],16)^1,'02x')+original[ix+2:]
        evm.rpc('anvil_setCode',slot(addr),changed)
        try:read(evm.port,kernel,data,CAP)
        except ValueError as e:assert 'revert' in str(e)
        else:raise AssertionError('accepted damage')
        finally:evm.rpc('anvil_setCode',slot(addr),original)
    print('rejects substitutions')
    return dict(widths=[1536,2048,5120],modes=['single','pair','fallback'],rejected=['table','directory','palette','adjustments','stream'])

