from teacher import sample,Tokenizer,cache,source,scratch,json
from spectral import challenge
if __name__=='__main__':
    tok=Tokenizer.from_file(str(cache/'tokenizer.json'))
    text=challenge()
    seq=[tok.encode('<|begin_of_text|>'+p,add_special_tokens=False).ids for p in text]
    assert all(len(s)==6 for s in seq)
    w={k:v.float() for k,v in source()[1].items()}
    result=[dict(r,prompt=p) for r,p in zip(sample(w,seq),text)]
    (scratch/'extra.json').write_text(json.dumps(result))
