def frame(hist,mode):
    if len(hist)==1:return hist
    if mode=='context':return ['Context: '+'\n'.join(hist[:-1])+'\nQuestion: '+hist[-1]+'\nGive only the answer.']
    if mode=='dialogue':return ['Read the conversation.\n'+'\n'.join(('User: ' if i%2==0 else 'Assistant: ')+m for i,m in enumerate(hist))+'\nAnswer the user in one short sentence.']
    raise ValueError()
