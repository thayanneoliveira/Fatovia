import copy,unittest
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from fatovia import muse_publish_continuation as c

class Continuation(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,29,17,tzinfo=timezone.utc)
        self.a=dict(id='reel:politizei-2026-12-29-a',version='a',format='reel',muse_slug='a')
        self.b=dict(id='politizei-2026-12-29-b',version='b',format='carousel',muse_slug='b')
        self.s={'publishing':None,'published':[dict(self.a,media_id='123',published_at=self.now.isoformat())]}
        self.result={'action':'published','media_id':'123'}
        for target,kwargs in (
                ('pilot_edition',{'return_value':True}),('mf.mode',{'return_value':True}),
                ('muse.ready',{'side_effect':lambda now:[self.a,self.b]}),
                ('mf.allowed',{'return_value':True}),('pub.qualified',{'return_value':True}),
                ('mf.reel_qualified',{'return_value':True}),('accepts',{'return_value':True})):
            self.addCleanup(patch.stopall)
            patch('fatovia.muse_publish_continuation.'+target,**kwargs).start()
    def test_eligible_after_exact_publication_or_reconciliation(self):
        for outcome in (self.result,{'action':'recovered','media_id':'123'},{'action':'recovered_held','media_ids':['123']}):
            old=copy.deepcopy(self.s)
            self.assertEqual(c.next_reviewed(self.s,self.now,outcome),[self.b['id']])
            self.assertEqual(self.s,old)
    def test_no_repeat_no_pending_no_open_or_failed(self):
        for result in ({'action':'blocked','media_id':'123'},{'action':'staged','media_id':'123'},
                       {'action':'idle'},{'action':'published','media_id':'unknown'}, {'action':'reconcile'}):
            self.assertEqual(c.next_reviewed(self.s,self.now,result),[])
        self.assertEqual(c.next_reviewed(dict(self.s,publishing={'id':'open'}),self.now,self.result),[])
        self.assertEqual(c.next_reviewed(dict(self.s,published=self.s['published']+[dict(self.b,media_id='456',published_at=self.now.isoformat())]),self.now,self.result),[])
    def test_exact_receipt_and_eligibility_required(self):
        for record in (dict(self.s['published'][0],version='stale'),dict(self.s['published'][0],published_at=(self.now-timedelta(days=1)).isoformat())):
            self.assertEqual(c.next_reviewed(dict(self.s,published=[record]),self.now,self.result),[])
        for target in ('pilot_edition','mf.mode','mf.allowed','pub.qualified','accepts'):
            with patch('fatovia.muse_publish_continuation.'+target,return_value=False):
                self.assertEqual(c.next_reviewed(self.s,self.now,self.result),[])
        with patch.object(c.muse,'ready',return_value=[self.a,self.b,self.b]):
            self.assertEqual(c.next_reviewed(self.s,self.now,self.result),[])
