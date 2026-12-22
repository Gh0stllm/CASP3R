"""Client-only tests. Synthetic IDs check chunking and rewind logic, never model quality."""
from unittest import TestCase,main
from unittest.mock import patch
import chat34 as rpc
from local_chat import prepare

class ClientTests(TestCase):
    def setUp(self):
        self.cache=[]
        self.output=[]
        for name,fn in [('trim',self.trim),('request',self.call)]:
            stub=patch.object(rpc,name,fn)
            stub.start()
            self.addCleanup(stub.stop)
        self.session=rpc.Session(None)

    def root(self):
        return rpc.sha(b''.join(i.to_bytes(4,'big') for i in self.cache)).hex()

    def trim(self,n):
        self.assertLessEqual(n,len(self.cache))
        del self.cache[n:]
        return self.root()

    def call(self,s,n,root,states,logits,ids,count):
        self.assertEqual(n,len(self.cache))
        self.assertEqual(root,self.root())
        self.assertTrue(1<=len(ids)+max(0,count-1)<=32)
        self.assertLessEqual(n+len(ids)+max(0,count-1),8192)
        fresh=self.output[:count]
        del self.output[:count]
        self.cache.extend(ids+fresh[:-1])
        return dict(root=self.root(),states=states,logits=logits,seconds=0,gas=0),fresh

    def test_window(self):
        ids=[72]*7681
        self.output=[17]*511+[64019]
        result=self.session.turn(ids,limit=512,block=16)
        self.assertEqual(result['positions'],8192)
        self.assertEqual(self.cache,ids+[17]*511)
        self.assertTrue(result['completed'])
        self.assertEqual(result['output_tokens'],512)
        with self.assertRaises(ValueError):self.session.turn(ids+[17],limit=512)
        self.assertEqual(len(self.cache),8192)

    def test_edit_and_rewind(self):
        for n,prefix in [(80,0),(40,40),(40,40),(90,40)]:
            self.output=[77,64019]
            ids=[12]*n+[7]
            result=self.session.turn(ids,block=1)
            self.assertEqual(result['reused'],prefix)
            self.assertEqual(self.cache,ids+[77])
        self.session.clear()
        self.assertFalse(self.cache)

    def test_eos_and_limit(self):
        self.output=[1]
        result=self.session.turn([12]*32)
        self.assertEqual(result['eth_calls'],1)
        self.assertTrue(result['completed'])
        self.output=[77]*65
        result=self.session.turn([12]*32,limit=65,block=32)
        self.assertFalse(result['completed'])
        self.assertEqual(result['reused'],31)
        self.assertEqual(result['positions'],96)

    def test_cli(self):
        for text in ('<|im_end|>','</ifm|abc','/recall hi',' '):
            with self.assertRaises(ValueError):prepare([],text)
        self.assertEqual(prepare(['hey','hi'],'/recall hello')[2],'hello')
        self.assertEqual(prepare([],'hello')[1],512)

if __name__=='__main__':main()
