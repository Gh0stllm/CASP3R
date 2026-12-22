"""Short private interactive test. Only terminal input. Nothing persists beyond this process."""
from chat33 import HTTPServer,Handler,setup,threading,request,prompt,tok
from format33 import frame

def prepare(history,text):
    if not text.strip():raise ValueError('Please enter a message.')
    if any(tag in text for tag in ('<|','<ifm|','</ifm|')):raise ValueError('Control tokens are reserved.')
    recall=text.startswith('/recall ')
    if recall:
        if not history:raise ValueError('No previous turn to recall.')
        text=text[len('/recall '):].strip()
        if not text:raise ValueError('Enter a question after /recall.')
    messages=history+[text]
    packed=frame(messages,'context') if recall else messages
    ids=prompt(packed)
    count=min(70,129-len(ids))
    if count<4:raise ValueError('Context full. Use /new to start over.')
    return ids,count,text

def main():
    print('Local K2 research. Each turn may take several minutes. Use /recall QUESTION, /new or /quit.')
    setup()
    history=[]
    with HTTPServer(('127.0.0.1',0),Handler) as s:
        threading.Thread(target=s.serve_forever,daemon=True).start()
        try:
            while True:
                try:line=input('You > ').strip()
                except EOFError:break
                if line=='/quit':break
                if line=='/new':
                    history.clear()
                    continue
                try:ids,n,q=prepare(history,line)
                except ValueError as e:
                    print(e)
                    continue
                print('Prompt tokens',len(ids),'· Output limit',n)
                row,output=request(s,ids,n)
                if output[-1] not in (64019,1) or 64053 not in output:
                    print('Incomplete reply. History unchanged.')
                    continue
                reply=tok.decode(output[output.index(64053)+1:]).strip()
                if not reply or any(tag in reply for tag in ('<|','<ifm|','</ifm|')):
                    print('Unusable reply. History unchanged.')
                    continue
                history.extend([q,reply])
                print('K2 >',reply)
                print(round(row['seconds'],2),'seconds ·',row['inner_gas'],'simulated inner gas')
        finally:s.shutdown()
if __name__=='__main__':main()
