import tempfile,unittest
from datetime import datetime
from zoneinfo import ZoneInfo
from requests.exceptions import RetryError,HTTPError
from fatovia.muse_audit_backoff import remember_source,load
class TestRetryError(unittest.TestCase):
    def test_exhausted_http_adapter_is_source_retry_not_verdict(self):
        with tempfile.TemporaryDirectory() as t:
            row={'day':'2026-12-27','slug':'theme','source':'https://www.gov.br/example'}
            h='a'*64;now=datetime.now(ZoneInfo('America/Sao_Paulo'))
            self.assertTrue(remember_source(t,row,h,RetryError('retry exhausted'),now,row['source']))
            r=load(t,row,h)
            self.assertEqual(r['source_url'],row['source'])
            self.assertEqual(r['failure_kind'],'source')
            self.assertIs(r['publish_allowed'],False)
            self.assertIsNone(load(t,row,'b'*64))
            self.assertFalse(remember_source(t,row,h,HTTPError('unknown'),now,row['source']))
if __name__=='__main__':unittest.main()
