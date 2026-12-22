import unittest
from unittest.mock import patch,Mock
from fatovia.muse_auditor import request_review

class TestMediaReviewerRetry(unittest.TestCase):
    def test_transient_same_input(self):
        with patch('fatovia.muse_auditor.requests.post',side_effect=[Mock(status_code=503),Mock(status_code=503),Mock(status_code=200)]) as post, patch('fatovia.muse_auditor.time.sleep') as sleep:
            self.assertEqual(request_review({'original':1},'key').status_code,200)
            self.assertEqual(post.call_count,3)
            self.assertTrue(all(c.kwargs['json']=={'original':1} for c in post.call_args_list))
            self.assertEqual(sleep.call_count,2)
    def test_quota_and_invalid_not_retried(self):
        for status in (429,400,403):
            with patch('fatovia.muse_auditor.requests.post',return_value=Mock(status_code=status)) as post,patch('fatovia.muse_auditor.time.sleep') as sleep:
                self.assertEqual(request_review({},'key').status_code,status)
                post.assert_called_once();sleep.assert_not_called()
    def test_transient_is_bounded(self):
        with patch('fatovia.muse_auditor.requests.post',return_value=Mock(status_code=503)) as post,patch('fatovia.muse_auditor.time.sleep'):
            self.assertEqual(request_review({},'key').status_code,503)
            self.assertEqual(post.call_count,4)
