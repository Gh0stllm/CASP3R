"""Charge the actual v31 archive against alternative data paths using integer gas arithmetic."""
from inputs import *
import math
def main():
    path=cache.parent/'v31/pruned.k2'
    stats=record(31,'pruned_archive')
    check=hashlib.sha256()
    total=zero=tx=calldata=0
    with path.open('rb') as f:
        for b in iter(lambda:f.read(100_000),b''):
            check.update(b)
            total+=len(b)
            n=b.count(0)
            zero+=n
            tx+=1
            calldata+=21000+10*(n+(len(b)-n)*4)
    assert total==stats['archive_bytes'] and check.hexdigest()==stats['sha256']
    out=dict(price_wei=50_000_000,budget_gas=20_000_000_000,archive_bytes=total,
             zero_bytes=zero,archive_sha256=check.hexdigest(),
             calldata_chunks=tx,calldata_floor_gas=calldata,calldata_chunk_bytes=100000,
             hypothetical_code_deposit_only=total*200,archive_estimate=record(31,'cost')['pruned']['creation_gas'],
             max_bytes_deposit_only=20_000_000_000//200,
             deposit_only_ratio=total*200/20_000_000_000)
    print(out)
    save('alternatives',out)
if __name__=='__main__':main()
