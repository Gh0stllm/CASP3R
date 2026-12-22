"""Separate test set for recall, changes of mind, names and who said what."""
from context import ev,base,json,plain,ref,bench
examples=[
 ['I named my parrot Mango.','Hi, Mango!','whats my birds name?'],
 ['Call me Jo.','Good to meet you.','what should u call me?'],
 ['I keep my bicycle in the garage.','Okay.','Where is the bicycle?'],
 ['My train leaves at 6 pm.','Have a good trip.','What time does my train leave?'],
 ['I chose the blue mug.','Nice.','Which color did I choose?'],
 ['I grew up in Pune and now live in Goa.','Thanks for telling me.','Where do I live now?'],
 ['Mira has a dog named Leo. I have a cat named Pippin.','Hi to them both!','What is my cat called?'],
 ['My lucky number is 17.','Great!','What is my lucky number?'],
 ['I will have coffee.','Okay.','Actually make that juice.','Sure.','What drink do I want now?'],
 ['My seat is A4.','Got it.','Sorry, I misread it. I am in B3.','Okay.','Which seat am I in?'],
 ['My name is Ria.','Hello Ria.','My brother is called Dev.','Hi Dev!','What is my name?'],
 ['I like jazz.','I prefer rock.','What music do I like?']]
if __name__=='__main__':
    w={k:v.float() for k,v in ev.read('original').items()}
    d={'examples':examples,'baseline':ref.run(examples,w),'context':bench(examples,'context',w),'dialogue':bench(examples,'dialogue',w)}
    (base/'results/heldout.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
