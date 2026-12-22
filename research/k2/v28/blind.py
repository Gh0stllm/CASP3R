"""Extra stress test. A larger first operand never appears as an arithmetic operand in training."""
from corpus import here,prompts
import random
def extra():
    rng=random.Random(46281)
    operands=sorted(rng.sample([(a,b) for a in range(32,48) for b in range(1,16)],32))
    pairs=[f'{a} {op} {b} =' for a,b in operands for op in ('+','-')]
    ordinary=['The capital of Iceland is','The capital of Uganda is','The capital of Ecuador is',
        'The opposite of difficult is','The opposite of wet is','The opposite of bright blue is',
        'April, May, June, July, August,','Tuesday, Wednesday, Thursday, Friday, Saturday,',
        'The first planet from the sun is','A computer program can','An elephant has',
        'The cube root of 8 is','Ten plus ten equals','In a Python list, the first index is',
        'The boiling point of pure water is','There are sixty minutes in',
        'A smart contract runs on','Software developers use Git to','A gas fee on Ethereum is',
        'The square root of 49 is','The planet with the most visible rings is',
        'The currency of South Africa is','A triangle has how many sides?','The color of grass is']
    rows=ordinary+pairs
    train,test=prompts()
    assert len(set(rows))==88 and not set(rows)&set(test+train),set(rows)&set(test+train)
    return rows
if __name__=='__main__':
    import json
    from teacher import sample,Tokenizer,cache,source,scratch
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    text=extra()
    seq=[tok.encode('<|begin_of_text|>'+p,add_special_tokens=False).ids for p in text]
    assert all(len(s)==6 for s in seq[24:])
    w={k:v.float() for k,v in source()[1].items()}
    result=[None]*len(seq)
    for n in sorted(set(map(len,seq))):
        ix=[i for i,s in enumerate(seq) if len(s)==n]
        rows=sample(w,[seq[i] for i in ix])
        for i,r in zip(ix,rows):result[i]=dict(r,prompt=text[i])
    (scratch/'blind.json').write_text(json.dumps(result))
