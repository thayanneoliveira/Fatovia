import copy,json,unittest
from pathlib import Path
from story_contract import validate
class ContractTests(unittest.TestCase):
 def setUp(self):self.p=json.loads(Path('story_beats.json').read_text())
 def test_valid(self):self.assertEqual(validate(self.p)['variants'],3)
 def test_private(self):self.p['publish_allowed']=True;self.assertRaises(ValueError,validate,self.p)
 def test_audio_partition(self):self.p['variants']['B']['script']='S2';self.assertRaises(ValueError,validate,self.p)
 def test_fact_loss(self):self.p['variants']['C']['beats'][4]['facts']=['new_ten'];self.assertRaises(AssertionError,validate,self.p)
 def test_script_drift(self):self.p['variants']['A']['beats'][2]['line_text']='outro trecho';self.assertRaises(AssertionError,validate,self.p)
 def test_action_missing(self):self.p['variants']['B']['beats'][1]['action']='';self.assertRaises(AssertionError,validate,self.p)
if __name__=='__main__':unittest.main()
