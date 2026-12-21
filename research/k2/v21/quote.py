"""Local receipt totals at a user-selected effective gas price. No RPC access."""
import argparse, json
from decimal import Decimal
from pathlib import Path


def capacity(price, setup, largest, count):
    """Conservative chunk count at the largest gas usage in the rehearsal."""
    if price==0:
        return count
    n,d=price.as_integer_ratio()
    units=(10**9*d-1)//n
    return max(0,min(count,(units-setup)//largest))


def quote(price):
    if not price.is_finite() or price<0:
        raise ValueError('Use a nonnegative finite effective gas price in gwei')
    p=json.loads(Path('results/publication.json').read_text())
    d=json.loads(Path('results/full.json').read_text())
    assert p['checkpoint']==d['checkpoint'] and p['root']==d['publication_root']
    assert p['transactions']==p['recovered_transactions']==11825
    assert p['receipt_gas']==p['floor'] and p['total_gas']==p['receipt_gas']+p['contract_gas']
    assert d['setup_gas']==sum(x['gas'] for x in d['setup_contracts'])
    gas=d['setup_gas']+p['contract_gas']
    total=gas+p['receipt_gas']
    billion=Decimal(10)**9
    cost=price*total/billion
    print('Effective gas price (gwei)',price)
    print('Six inference contracts plus archive index only (ETH)',price*gas/billion)
    print('All archive payloads (ETH)',price*p['receipt_gas']/billion)
    print('Total gas',total)
    print('Combined (ETH)',cost)
    print('Strictly below 1 ETH',cost<1)
    print('Break-even gas-weighted average (gwei)',billion/total)
    at_peak=capacity(price,gas,p['largest_gas'],p['transactions'])
    if cost<1:
        print('All chunks fit at measured gas (no buffer).')
    else:
        print('Chunks below 1 ETH using the largest observed payload gas for every chunk',at_peak)
        print('Corresponding archive bytes',min(p['archive_bytes'],at_peak*p['payload_per_tx']))
    print('Excludes optional cache, provider costs, failed transactions and retries.')
    return total


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('gwei',type=Decimal,help='Scenario price, including priority fee')
    quote(parser.parse_args().gwei)
