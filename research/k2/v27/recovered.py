"""Compare free-running predictions after reconstruction with the pinned baseline."""
import evaluate as ev
from common import *

def main():
    report=json.loads((here/'results/answers.json').read_text())
    assert report['prompts']==ev.prompts
    ev.src=scratch/'recovered.safetensors'
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    answers,logits=ev.evaluate('original',tok)
    assert answers==report['original']
    print('All recovered continuations match')
    save('recovered',dict(checkpoint=digest,matches=len(answers['tokens']),
                          tokens=sum(map(len,answers['tokens'])),answers=answers))
if __name__=='__main__':main()
