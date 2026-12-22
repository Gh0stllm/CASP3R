"""Interactive private K2. No public RPC, wallet, or chat transcription."""
from chat34 import Session,server,setup,prompt,tok,WINDOW
from example import frame

def reserved(text):
    return any(marker in text for marker in ('<|','<ifm|','</ifm|'))

def prepare(history,text):
    if not text.strip() or reserved(text):
        raise ValueError('Enter a message without reserved control tokens.')
    recall=text.startswith('/recall ')
    if recall:
        if not history:raise ValueError('No previous turn to recall.')
        text=text[len('/recall '):].strip()
        if not text:raise ValueError('Enter a question after /recall.')
    ids=prompt(frame(history,text) if recall else history+[text])
    count=min(512,WINDOW+1-len(ids))
    if count<4:raise ValueError('Context full. Use /new to start over.')
    return ids,count,text

class Display:
    def __init__(self):
        self.generated=[]
        self.visible=''
    def update(self,row,new):
        self.generated.extend(new)
        if 64053 not in self.generated:
            print('Processed',row['prior']+row['processed'],'positions',flush=True)
            return
        msg=tok.decode(self.generated[self.generated.index(64053)+1:]).strip()
        # Never display an incomplete UTF-8 sequence or hidden control tokens.
        msg=msg.rstrip('\ufffd')
        if msg and msg.startswith(self.visible) and not reserved(msg):
            if not self.visible:print('K2 > ',end='')
            print(msg[len(self.visible):],end='',flush=True)
            self.visible=msg

def main():
    print('Private K2 research. Turns can take minutes. Use /recall QUESTION, /new or /quit.')
    setup()
    history=[]
    with server() as s:
        session=Session(s)
        try:
            while True:
                try:line=input('You > ').strip()
                except EOFError:break
                if line=='/quit':break
                if line=='/new':
                    session.clear()
                    history.clear()
                    continue
                try:ids,n,q=prepare(history,line)
                except ValueError as e:
                    print(e)
                    continue
                print('Prompt tokens',len(ids),'· Output limit',n)
                display=Display()
                row=session.turn(ids,limit=n,block=4,report=display.update)
                print()
                reply=row['answer']
                if not row['completed'] or not reply or reserved(reply):
                    print('Incomplete or unusable reply. Visible history unchanged.')
                    continue
                if display.visible!=reply:print('K2 >',reply)
                history.extend([q,reply])
                print(round(row['seconds'],2),'seconds ·',row['reused'],'positions reused ·',row['eth_calls'],'calls')
        finally:s.shutdown()
if __name__=='__main__':main()
