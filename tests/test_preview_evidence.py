import copy,json,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
import requests
from fatovia.preview_evidence import cached_source,seal
from fatovia.reel_preview import verify_source
ROOT=Path(__file__).resolve().parent.parent
class Response:
    def __init__(self,status=200,body=b"changed"):
        self.status_code=status;self.body=body
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def iter_content(self,*args):yield self.body
class Session:
    def __init__(self,result):self.result=result
    def get(self,*args,**kwargs):
        if isinstance(self.result,Exception):raise self.result
        return self.result
class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/"data/evidence_cache/rare-earths-20261128.json").read_text())
        self.sources=json.loads((ROOT/"data/reel_rare_earth_preview.json").read_text())["sources"]
        self.day=date(2026,11,28)
    def test_real_records_hash_and_anchors(self):
        for s in self.sources:
            self.assertIsNotNone(cached_source(s,"rare-earths-20261128",self.day,self.data),s["name"])
        for r in self.data["records"]:self.assertEqual(seal(r),r["sha256"])
    def test_expired_future_tampered_and_wrong_source(self):
        s=self.sources[0]
        for day in (date(2026,11,27),date(2026,12,1)):
            self.assertIsNone(cached_source(s,"rare-earths-20261128",day,self.data))
        copydata=copy.deepcopy(self.data);copydata["records"][0]["notes"]="tampered"
        self.assertIsNone(cached_source(s,"rare-earths-20261128",self.day,copydata))
        self.assertIsNone(cached_source({**s,"url":s["url"]+"other"},"rare-earths-20261128",self.day,self.data))
        self.assertIsNone(cached_source(s,"other-episode",self.day,self.data))
    def test_only_transient_failures_fallback(self):
        s=self.sources[0]
        with patch("fatovia.reel_preview.cached_source",return_value={"mode":"editorial_cache","sha256":"test","publish_allowed":False}) as cache:
            for result in (Response(403),Response(503),requests.Timeout(),requests.ConnectionError()):
                self.assertEqual(verify_source(s,Session(result))["mode"],"editorial_cache")
            self.assertEqual(cache.call_count,4)
            for result in (Response(404),Response(410),Response(200),requests.exceptions.SSLError()):
                self.assertFalse(verify_source(s,Session(result)))
            self.assertEqual(cache.call_count,4)
    def test_live_preferred(self):
        s=self.sources[0]
        with patch("fatovia.reel_preview.cached_source") as cache:
            self.assertEqual(verify_source(s,Session(Response(200," ".join(s["anchors"]).encode())))["mode"],"live")
            cache.assert_not_called()
