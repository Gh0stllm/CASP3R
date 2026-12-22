"""Bundle all 20,538 measured gasUsed fields so totals can be checked offline."""
from inputs import *
import zlib,base64
def main():
    raw=(cache/'gas.csv').read_bytes()
    deployed=record(32,'deployment')
    assert hashlib.sha256(raw).hexdigest()==deployed['gas_csv_sha256']
    values=[]
    for i,line in enumerate(raw.splitlines()):
        j,value=map(int,line.split(b','))
        assert j==i and 0<value<2**24
        values.append(value)
    assert len(values)==deployed['transactions']
    assert sum(values)==deployed['gas']
    # Byte planes remove the repeated high bytes before compression.
    b=b''.join(v.to_bytes(3,'big') for v in values)
    encoded=base64.b64encode(zlib.compress(b[::3]+b[1::3]+b[2::3],9)).decode()
    save('gas',dict(count=len(values),codec='uint24-be planes, zlib, base64',data=encoded))
    print('receipt series',len(values),sum(values),len(encoded))
if __name__=='__main__':main()
