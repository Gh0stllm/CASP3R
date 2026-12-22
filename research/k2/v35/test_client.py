"""Client tests on synthetic KV words. No model execution."""
from unittest import TestCase,main
from wire import Session,STRIDE,extend,ZERO,encode
class ClientTest(TestCase):
    def setUp(self):
        self.session=Session(0,0,self.fake)
    def fake(self,port,cap,cache,root,states,logits,ids,count):
        self.assertEqual(extend(ZERO,cache),root)
        out=[1] if count else []
        delta=b''.join(bytes([x])*STRIDE for x in ids)
        return dict(digest=extend(root,delta).hex(),states=ZERO.hex(),logits=ZERO.hex(),seconds=0),out,delta
    def test_edit(self):
        s=self.session
        s.turn([3]*38+[5])
        r,_=s.turn([3]*38+[6])
        self.assertEqual(r['reused'],38)
        self.assertEqual(s.cache[-1],6)
        s.clear()
        self.assertEqual(s.cache,b'')
    def test_damage(self):
        s=self.session
        s.turn([1,2,3])
        s.cache=bytes([4])+s.cache[1:]
        with self.assertRaises(ValueError):s.turn([1,2,5])
    def test_bad_inputs(self):
        for ids,count in [([],0),([64256],1),([7]*32,2),([0],33)]:
            with self.assertRaises(ValueError):encode(b'',ZERO,ZERO,ZERO,ids,count)
if __name__=='__main__':main()
