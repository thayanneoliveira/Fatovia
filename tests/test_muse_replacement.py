import unittest
from datetime import datetime
from copy import deepcopy
from fatovia.engine import TZ
from fatovia.muse_replacement import pending

class TestExactMuseReplacement(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,22,18,tzinfo=TZ);self.id='reel:politizei-2026-12-22-escala'
        self.old=dict(id=self.id,version='a'*14,media_id='123',evidence_sha256='c'*64)
        self.state={'published':[self.old,dict(id='another',version='b'*14)]}
        self.item=dict(id=self.id,version='b'*14,format='reel',muse_slug='Escala',evidence={'content_sha256':'d'*64})
        self.request=dict(schema=1,day='2026-12-22',slug='Escala',id=self.id,old_version='a'*14,new_version='b'*14,
            old_media_id='123',old_manifest_sha256='c'*64,new_manifest_sha256='d'*64,
            decision='owner_requested_visual_replacement',expires_at='2026-12-22T23:59:59-03:00')
    def call(self,history,eligible=lambda s,i,t: True):
        return pending(self.state,self.now,candidate=lambda s,t:self.item,eligible=eligible,
                       account_history=lambda:history,request=self.request)
    def test_original_still_live_preserves_all(self):
        prior=deepcopy(self.state)
        self.assertIsNone(self.call([{'id':'123'}]))
        self.assertEqual(self.state,prior)
        self.assertIsNone(self.call([{'id':'other','caption':'ID editorial: '+self.id+'/aaaaaaaaaaaaaa'}]))
        self.assertEqual(self.state,prior)
    def test_exact_replacement_and_idempotent_ledger(self):
        self.assertEqual(self.call([]),self.item)
        self.assertEqual([p['id'] for p in self.state['published']],['another'])
        self.assertEqual(self.state['withdrawn_publications'][0]['replacement_manifest_sha256'],'d'*64)
        self.assertEqual(self.call([]),self.item)
        self.assertEqual(len(self.state['withdrawn_publications']),1)
        self.state['published'].append(self.item)
        self.assertIsNone(self.call([]))
    def test_not_eligible_or_manifest_diff_preserves_original(self):
        prior=deepcopy(self.state)
        self.assertIsNone(self.call([],lambda s,i,t:False));self.assertEqual(self.state,prior)
        self.request['new_manifest_sha256']='e'*64
        self.assertIsNone(self.call([]));self.assertEqual(self.state,prior)
    def test_expired_and_invalid_history_preserve_original(self):
        prior=deepcopy(self.state)
        self.assertIsNone(self.call(None));self.assertEqual(self.state,prior)
        self.request['expires_at']='2026-12-22T17:00:00-03:00'
        self.assertIsNone(self.call([]));self.assertEqual(self.state,prior)
