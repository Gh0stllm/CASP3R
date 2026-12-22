"""New language probes kept apart from both fitting and the first student benchmark."""
def probes():
    near=[
        'Which city is the capital of Japan?', 'Germany has its capital city in',
        'In Sweden, people pay with', 'What is the capital city of Canada?',
        'What is the opposite of empty?', 'The antonym of high is',
        'An opposite of weak is', 'Small is the opposite of',
        'The formula for water is', 'The boiling point of water at sea level is',
        'The first human to step on the Moon was', 'The metal with the symbol Au is',
        'The sum of two numbers in Python is written as', 'A function in Solidity is',
        'def subtract(u, v):\n    return', 'def product(m, n):\n    return',
        'May, June, July, August, September,', 'Saturday, Sunday, Monday, Tuesday, Wednesday,',
        'January, February, March, April, May,', 'Sunday comes immediately before',
        'The number of minutes in an hour is', 'An Ethereum transaction requires',
        'In Ethereum, the native asset is called', 'Bitcoin was created by']
    far=[
        'The capital of Morocco is','The capital of Uruguay is','The capital of Croatia is',
        'The currency of Vietnam is called','The opposite of generous is','The opposite of asleep is',
        'The opposite of north is','The opposite of arrive is','The largest mammal is',
        'The planet closest to the Sun is','The chemical symbol for oxygen is',
        'The author of Pride and Prejudice is','One kilogram is equal to','A hexagon has',
        'In Python, an anonymous function is created using','In SQL, rows are filtered using',
        'In HTML, a hyperlink is created using','An example of a renewable resource is',
        'When liquid water evaporates, it becomes','The purpose of a compiler is to',
        'The next number after 99 is','Two plus four equals','A dozen means','The Earth orbits']
    return near+far

if __name__=='__main__':
    from teacher import sample,Tokenizer,cache,source,scratch,json
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    text=probes()
    other=[r for name in ('train','test','blind','extra') for r in json.loads((scratch/(name+'.json')).read_text())]
    seq=[tok.encode('<|begin_of_text|>'+p,add_special_tokens=False).ids for p in text]
    assert len(set(map(tuple,seq)))==48
    assert not set(map(tuple,seq))&{tuple(r['ids']) for r in other}
    assert not {p.strip() for p in text}&{r['prompt'].strip() for r in other}
    w={k:v.float() for k,v in source()[1].items()}
    result=[None]*len(seq)
    for n in sorted(set(map(len,seq))):
        ix=[i for i,s in enumerate(seq) if len(s)==n]
        for i,r in zip(ix,sample(w,[seq[i] for i in ix])):result[i]=dict(r,prompt=text[i])
    (scratch/'transfer_test.json').write_text(json.dumps(result))
