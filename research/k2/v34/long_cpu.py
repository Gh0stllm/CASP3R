"""Separate capability probe. Only the checkpoint runs this conversation. No EVM."""
from reference34 import run,ev,digest,base,json
from example import frame
import time
dialogue=[
    'We are taking the train to Kochi on Saturday. The booking is at Lotus Inn. My dog Pixel is coming too. What should I remember to pack?',
    'Bring his usual food, a collapsible water bowl, his lead, waste bags and a familiar blanket. Check the train and hotel pet rules before leaving.',
    'I spoke to the hotel. They have rooms but will only take dogs below five kilos. Pixel is larger than that. I need to change the booking.',
    'Look for a place that confirms the weight limit in writing. How close do you want to be to the waterfront?',
    'I found a pet-friendly room at Harbour House near the old bridge. I have cancelled Lotus Inn and confirmed the room at Harbour House for Saturday night.',
    'Good. With the hotel sorted, what time are you getting into town?',
    'Our train gets in at nine in the morning. We will leave the bags at reception and walk to the waterfront for coffee. My sister is bringing her camera and meeting us at noon by the lighthouse.',
    'That gives you time for a relaxed morning. Would you like to set aside a break before the afternoon activities?',
    'Yes. We had planned a boat ride but my sister thinks the dog will be nervous on the water. We might take a short walk instead. What should we check first?',
    'Check the weather and whether dogs are allowed on the path. Keep the route flexible and take a water break in the shade.',
    'There is a garden with plenty of shade behind the museum, and dogs are allowed. We are going there instead of taking the boat. We will have dinner at the hotel.',
    'That should leave enough time for a walk before dinner. What about the return journey?',
    'We have seats on the afternoon train on Sunday, so I want to keep the morning free. My sister has just called. She will now meet us at two in the afternoon at the lighthouse on Saturday, instead of noon.',
    'Got it. That leaves a little more time for lunch on Saturday.',
    'Can you write a short message to my family with our final plans? Include the name of my dog, the hotel we kept, when and where we meet my sister, what we chose instead of the boat ride and when we head home.'
]
instruction='Use only facts explicitly confirmed in the conversation. Follow the latest change to each plan. Omit cancelled or unconfirmed details. Do not invent anything.'
def probe(weights,messages,name):
    start=time.perf_counter()
    [row]=run([messages],weights,limit=256)
    data=dict(backend='CPU checkpoint only',checkpoint=digest,history_messages=len(messages),
              seconds=time.perf_counter()-start,result=row)
    (base/'results'/(name+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':
    weights={k:v.float() for k,v in ev.read('original').items()}
    probe(weights,dialogue,'long_cpu')
    probe(weights,dialogue[:-1]+[dialogue[-1]+' '+instruction],'confirmed_cpu')
    probe(weights,frame(dialogue[:-1],dialogue[-1]),'recall_cpu')
    probe(weights,frame(dialogue[:-1:2],dialogue[-1]),'user_history_cpu')
