"""Second, multi-token probe on the original controller after the replacement exists."""
from run import *
def check(node):
    m=record(32,'model')
    upgraded=record(32,'upgrade')
    assert m['factory']==upgraded['factory']
    assert int(node.rpc('eth_getTransactionCount',m['factory'],'latest'),16)==61615
    answer=predict(node,m['contracts']['model']['address'],ref['continued'][0])
    from tokenizers import Tokenizer
    tokenizer=Tokenizer.from_file(str(cache.parent/'tokenizer.json'))
    prompt=tokenizer.decode(answer['ids'][1:])
    text=tokenizer.decode(answer['tokens'])
    result=dict(prompt=prompt,completion=text,prediction=answer,controller=m['contracts']['model']['address'])
    print(prompt,repr(text),flush=True)
    save('continuation',result)
