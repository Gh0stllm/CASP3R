"""Measure two shorter loops and a shared correction function on the same page layout."""
from link30 import generate,here
def versions():
    s=generate()
    yield 'Adjusted',s
    begin=s.index('            // Four packed')
    end=s.index('            // Rare literals')
    for n in (1,2):
        body=s[begin:end].replace('Four packed','Packed').replace('p:=add(p,8)',f'p:=add(p,{2*n})')
        body=body.split('                {\n')[0]+'                {\n'+'                {\n'.join(body.split('                {\n')[1:n+1])+'            }\n'
        yield f'Loop{n}',(s[:begin]+body+s[end:]).replace('contract Adjusted',f'contract Loop{n}')
    head='''            function adjust(dst,src,width,n,idx,correction) {
                if iszero(lt(idx,n)) {revert(0,0)}
                let z:=add(dst,shl(5,div(idx,width)))
                let a:=mload(add(src,shl(5,mod(idx,width))))
                mstore(z,add(mload(z),mul(a,mload(add(131072,correction)))))
            }
            for {} lt(p,finish) {p:=add(p,8)} {
                let word:=mload(p)
'''
    for j in range(4):
        head+=f'''                pos:=add(pos,and(shr({247-16*j},word),511))
                adjust(start,x0,w,bound,pos,and(shr({235-16*j},word),4064))
'''
    yield 'Shared',(s[:begin]+head+'            }\n'+s[end:]).replace('contract Adjusted','contract Shared')
    head='''            for {} lt(p,finish) {p:=add(p,8)} {
                let word:=mload(p)
                // Gaps are non-negative. Checking their sum bounds every update in the quartet.
                let span:=and(shr(247,mul(and(word,shl(192,0xff80ff80ff80ff80)),0x1000100010001)),2047)
                if iszero(lt(add(pos,span),bound)) {revert(0,0)}
'''
    # shift the 64-bit quartet to the low word before summing its four gaps
    head=head.replace('and(shr(247,mul(and(word,shl(192,0xff80ff80ff80ff80)),0x1000100010001)),2047)','and(shr(48,mul(and(shr(199,word),0x01ff01ff01ff01ff),0x1000100010001)),2047)')
    for j in range(4):
        head+=f'''                {{
                    pos:=add(pos,and(shr({247-16*j},word),511))
                    let z:=add(start,shl(5,div(pos,w)))
                    let a:=mload(add(x0,shl(5,mod(pos,w))))
                    let c:=mload(add(131072,and(shr({235-16*j},word),4064)))
                    mstore(z,add(mload(z),mul(a,c)))
                }}
'''
    yield 'Span',(s[:begin]+head+'            }\n'+s[end:]).replace('contract Adjusted','contract Span')
if __name__=='__main__':
    for name,s in versions():(here/f'src/{name}.sol').write_text(s)
