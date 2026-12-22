"""Only prompt strings are specified. K2 provides teacher labels. The corrected run verifies numeric prefixes."""
import json,random
from pathlib import Path
here=Path(__file__).resolve().parent
old=json.loads((here.parent/'v27/results/answers.json').read_text())['prompts']
countries='Japan Italy Spain Germany India Norway Egypt Canada China France Greece Ireland Austria Poland Brazil Sweden Portugal Mexico Australia Finland Turkey Thailand Argentina Kenya Vietnam Cuba Chile Peru Nepal Denmark Belgium Hungary Pakistan Bangladesh Nigeria Russia Switzerland Indonesia Colombia Malaysia'.split()
months='January February March April May June July August September October November December'.split()
days='Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()
adjectives='hot old big slow light hard high long dark clean open strong rich wide cold young small fast heavy soft low short bright dirty closed weak poor narrow true early near empty'.split()
science=['The largest planet in our solar system','The chemical formula for water','The freezing point of water in Celsius','The star closest to Earth','The tallest mountain on Earth','The speed of light in vacuum','The largest ocean on Earth','The square root of 81','The author of Hamlet','The first person to walk on the moon','The smallest prime number','The capital of the United States','The native currency of Ethereum','The creator of Bitcoin','The symbol for gold','The main gas in the atmosphere','The first month of the year','The largest land animal','The center of the solar system','The boiling point of water in Celsius','The currency of Japan','The number of sides of a triangle','The cube root of 27','The inventor of the telephone','The most abundant element in the universe','The default port for HTTPS','The primary language of Brazil','The nearest planet to the Sun','The largest continent','The square root of 144','The smallest unit of Bitcoin']
fresh=['The capital of Spain is','The capital of Canada is','The capital of Brazil is','The capital of Norway is',
       'The opposite of old is','The opposite of long is','The opposite of clean is','The opposite of fast is',
       'The symbol for gold is','The freezing point of water in Celsius is','The smallest prime number is','The largest ocean on Earth is',
       'Friday, Saturday, Sunday,','March, April, May,','July, August, September,','Wednesday, Thursday, Friday,',
       '0, 2, 4, 6,','4, 7, 10, 13,','5, 10, 15, 20,','10, 11, 12, 13,',
       'In Ethereum, a smart contract is','The first letter of the alphabet is','A dog has four','A week contains seven',
       'def multiply(a, b):\n    return','The sky is blue because','The square of 9 is','The next prime after 11 is',
       'A byte consists of eight','The currency used in the United Kingdom is','The function of a compiler is','Water turns to ice when']
def prompts():
    rng=random.Random(2801)
    test=old+fresh
    # Whole operand pairs stay together across all templates and both operations.
    pairs=[(a,b) for a in range(32) for b in range(1,32) if {a,b}!={2,3} and a!=b]
    held=sorted(rng.sample([(a,b) for a,b in pairs if a>b],32))
    prompts=[]
    for a,b in held:
        test.extend([f'{a} + {b} =',f'{a} - {b} ='])
    for a,b in pairs:
        if (max(a,b),min(a,b)) in held:continue
        prompts.append(f'{a} + {b} =')
        if a>b:prompts.append(f'{a} - {b} =')
    rng.shuffle(prompts)
    general=[]
    for name in countries:
        general.extend(t.format(name) for t in ['The capital of {} is','The capital city of {} is','In {}, the capital is','{} has its capital in','The currency of {} is','The largest city in {} is'])
    for w in adjectives:
        general.extend(t.format(w) for t in ['The opposite of {} is','An antonym of {} is','An antonym for {} is','The opposite of the word "{}" is','The word {} means'])
    for phrase in science:
        general.extend([phrase+' is',phrase.lower()+' is','Question: What is '+phrase.lower()+'?\nAnswer:',phrase+' is known as'])
    for names in [days,months]:
        for i in range(len(names)):
            for n in [1,2,3,4]:
                general.append(', '.join((names*2)[i:i+n])+',')
            general.extend(['The day after '+names[i]+' is' if names==days else 'The month after '+names[i]+' is'])
    for i in range(16):
        for step in [1,2,3,4,5]:
            general.append(', '.join(str(i+step*j) for j in range(4))+',')
    for word in 'Python Rust Java JavaScript Solidity C Go HTML SQL Ethereum Bitcoin Linux Git'.split():
        general.extend([f'In {word}, '+q for q in ['a variable is','a function is','the keyword','a loop is used to','the simplest way to']])
    for fn in 'sum add multiply subtract divide product average maximum minimum pow'.split():
        for a,b in [('x','y'),('a','b'),('left','right')]:
            general.append(f'def {fn}({a}, {b}):\n    return')
    for subject in ['A computer','The Moon','A year','A minute','An hour','A day','A week','A triangle','A square','A circle','One minute','One hour','An atom','The human heart','An Ethereum transaction','An Ethereum block','A smart contract','An Ethereum validator','Bitcoin','The Ethereum network','Gas','A wallet','A blockchain','The Sun','A rainbow','A machine learning model','A database','A byte','Water','An electron']:
        for ending in [' is',' has',' contains',' can',' consists of']:
            general.append(subject+ending)
    general.extend(['Good morning','Hi there','Hello there','How are you','Thank you','My name is','Once upon a time','This is an example of','Today I am going to','I want to learn','Hello world','To be or not to be','The quick brown fox','In the beginning','The best way to learn'])
    general=sorted(set(general)-set(test))
    train=prompts+general
    assert len(train)==len(set(train)) and not set(train)&set(test)
    assert len(test)==len(set(test))==112
    return train,test
if __name__=='__main__':print([len(v) for v in prompts()])
