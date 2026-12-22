"""Static gas audit of the pinned Twin loops. No dynamic memory expansion within these loops."""
import hashlib,json,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
def load():
    obj=json.loads((here/'out/Twin.sol/Twin.json').read_text())['deployedBytecode']['object']
    pin=hashlib.sha256(bytes.fromhex(obj[2:])).hexdigest()
    assert pin=='1e46a91c823be34a31e02f0518357c7736042413ab651efcdc0b6ed25dcedc7d',pin
    asm=subprocess.check_output(['cast','disassemble',obj]).decode()
    code={}
    for line in asm.strip().splitlines():
        addr,op,*args=line.split()
        code[int(addr[:-1],16)]=op
    return code
def cost(code,a,b):
    price={'JUMPDEST':1,'JUMPI':10,'JUMP':8,'MUL':5,'DIV':5,'MOD':5,'PUSH0':2,'POP':2}
    total=0
    for pc,op in code.items():
        if not a<=pc<b:continue
        if op in price:total+=price[op]
        else:
            assert op in ('ADD','MLOAD','MSTORE','SHL','SHR','SAR','LT','GT','ISZERO','EQ','AND','OR') or op.startswith(('PUSH','DUP','SWAP')),op
            total+=3
    return total
if __name__=='__main__':
    code=load()
    small=cost(code,0x825,0x835)+cost(code,0x8dc,0xd05)
    big=small+cost(code,0xd05,0x1662)
    correction=cost(code,0x840,0x848)+cost(code,0x87e,0x8dc)
    print('8 rows, 32 rows, one correction',small,big,correction)
