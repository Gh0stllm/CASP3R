"""Matched hot-loop comparison. Reinstall the matching data before each model."""
from replay30 import *
def main():
    refs=[json.loads((v29/'results/twin.json').read_text()),record('span')]
    with chain():
        pairs=[]
        for producer,name,ref in zip([prev.setup,setup],['Twin','Span'],refs):
            info,kernel,model=producer(name)
            assert info['chain']==31337 and info['pages']==ref['pages']
            result=prev.predict(model,ref['prediction'])
            assert result['inner_gas']==ref['prediction']['inner_gas']
            pairs.append(dict(name=name,version=info['node'],result=result))
        save('paired',pairs)
if __name__=='__main__':main()
