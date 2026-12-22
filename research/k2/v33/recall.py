"""Compare generic instruction and history formatting on short synthetic follow-ups."""
import reference33 as ref
from reference33 import ev,base,json,tok,tpl,c
instruction='You are CASP3R. Answer briefly using the conversation.'
examples=[
 ['my dog is named Pixel. say hi to him',"Hello, Pixel! How's your day going? 🐾",'What was my dog called?'],
 ['My name is Ada.','Hi Ada!','What is my name?'],
 ['My cat is named Pebble.','How old is your cat?','What is her name?'],
 ['I live in Kochi.','Nice to meet you!','Where do I live?'],
 ['My favorite color is green.','I like that choice.','What color did I pick?'],
 ['I ordered tea.','Enjoy your drink!','What did I order?'],
 ['My bike is red.','Sounds great!','What color is it?'],
 ['I called my project Iris.','What does it do?','What did I call the project?']]
def system_chat(history):
    s=tpl.render(messages=[dict(role='system',content=instruction)]+[dict(role='user' if i%2==0 else 'assistant',content=m,**({'think_faster':''} if i%2 else {})) for i,m in enumerate(history)],add_generation_prompt=True,reasoning_effort='low',**c['tokenizer_config'])
    return tok.encode(s,add_special_tokens=False).ids
if __name__=='__main__':
    source=ev.read('original')
    weights={k:v.float() for k,v in source.items()}
    d={'instruction':instruction,'examples':examples}
    for key,fn in [('baseline',ref.chat),('system',system_chat)]:
        ref.chat=fn
        print(key)
        d[key]=ref.run(examples,weights)
    (base/'results/recall.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
