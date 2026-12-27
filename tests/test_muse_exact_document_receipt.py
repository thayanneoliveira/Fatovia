import copy,json,unittest
from datetime import datetime,timedelta
from unittest.mock import patch
from fatovia import muse_release as r
from fatovia.engine import TZ

class ExactDocumentReceipt(unittest.TestCase):
    def fixture(self):
        day='2026-12-27'
        row={'day':day,'slug':'test','format':'carousel','source':'https://www.gov.br/example','claims':[['claim','excerpt long enough']], 'additional':[]}
        d={'decision':'approved','reviewer':'independent_media_auditor','model':'gemini-3.5-flash-lite',
           'run_id':10,'audit_run':20,'manifest_sha256':'a'*64,'checked_at':day+'T09:00:00-03:00',
           'criteria':dict.fromkeys(r.review_criteria(row),True),'media_notes':'adequate '*20,
           'citations':[{'claim':'claim','quote':'excerpt long enough','document':0}],
           'documents':[{'url':row['source'],'version':'b'*64,'context_sha256':'c'*64,'context_scope':'full'}]}
        proof={'run_id':10,'manifest_sha256':'a'*64}
        now=datetime(2026,12,27,10,tzinfo=TZ)
        return row,d,proof,now

    def test_exact_receipt_and_fail_closed(self):
        row,d,proof,now=self.fixture()
        with patch.object(r,'checked_record',return_value=proof):
            self.assertTrue(r.exact_document_receipt(row,d,now))
            for field,value in [('manifest_sha256','x'*64),('run_id',11),('decision','rejected'),('reviewer','producer'),('checked_at','2026-12-26T09:00:00-03:00')]:
                changed=copy.deepcopy(d);changed[field]=value
                self.assertFalse(r.exact_document_receipt(row,changed,now),field)
            changed=copy.deepcopy(d);del changed['documents'][0]['context_sha256']
            self.assertFalse(r.exact_document_receipt(row,changed,now))
            changed=copy.deepcopy(d);changed['criteria']['facts']=False
            self.assertFalse(r.exact_document_receipt(row,changed,now))
        with patch.object(r,'checked_record',return_value=None):
            self.assertFalse(r.exact_document_receipt(row,d,now))

    def test_source_check_reuses_only_exact_valid_candidate(self):
        row,d,proof,now=self.fixture()
        item={'muse_slug':'test','caption':'exact'}
        with patch.object(r,'review',return_value=(row,d)),patch.object(r,'candidate',return_value=item),patch.object(r,'checked_record',return_value=proof),patch.object(r,'live',side_effect=AssertionError('redundant external retrieval')):
            self.assertTrue(r.source_ok(item,now))
            with self.assertRaises(ValueError):r.source_ok(dict(item,caption='changed'),now)
        with patch.object(r,'review',return_value=(row,d)),patch.object(r,'candidate',return_value=item),patch.object(r,'checked_record',return_value=None),patch.object(r,'live',return_value=False) as live:
            self.assertFalse(r.source_ok(item,now))
            live.assert_called_once_with(row)

if __name__=='__main__':unittest.main()
