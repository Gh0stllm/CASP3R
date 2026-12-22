"""Static gas audit of the pinned Span loops. No dynamic memory expansion within these loops."""
import hashlib,json,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
def load():
    obj=json.loads((here/'out/Span.sol/Span.json').read_text())['deployedBytecode']['object']
    pin=hashlib.sha256(bytes.fromhex(obj[2:])).hexdigest()
    assert pin=='eb43493115595fab9369541f075440ec2ed278ac5fb6f7505b854bbcd82c495d',pin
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
    small=cost(code,0x869,0x879)+cost(code,0xa5f,0xe60)
    big=small+cost(code,0xe60,0x17ec)
    adjustments=cost(code,0x88e,0x897)+cost(code,0x936,0xa5f)
    literal=cost(code,0x89a,0x8a2)+cost(code,0x8db,0x936)
    done=cost(code,0x869,0x89a)
    print('8 rows, 32 rows, 4 adjustments, literal, exit',small,big,adjustments,literal,done)
