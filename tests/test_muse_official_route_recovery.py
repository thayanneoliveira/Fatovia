import unittest,tempfile
from datetime import datetime
from zoneinfo import ZoneInfo
from unittest.mock import patch
from requests.exceptions import RetryError
from fatovia.muse_audit_backoff import remember_source,deferred

class TestOfficialRouteRecovery(unittest.TestCase):
    def test_only_a_new_route_reopens_failed_source(self):
        row={'day':'2026-12-27','slug':'topic','source':'https://www.gov.br/document'}
        now=datetime.now(ZoneInfo('America/Sao_Paulo'));h='b'*64
        with tempfile.TemporaryDirectory() as folder:
            with patch('fatovia.muse_sources.official_retrieval_url',return_value=row['source']):
                self.assertTrue(remember_source(folder,row,h,RetryError('timeout'),now,row['source']))
                self.assertTrue(deferred(folder,row,h,now))
            with patch('fatovia.muse_sources.official_retrieval_url',return_value='https://legis.senado.gov.br/norma/1'):
                self.assertFalse(deferred(folder,row,h,now))
                self.assertTrue(remember_source(folder,row,h,RetryError('second route timeout'),now,row['source']))
                self.assertTrue(deferred(folder,row,h,now))

if __name__=='__main__':unittest.main()
