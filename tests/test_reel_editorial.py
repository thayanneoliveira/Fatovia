import copy,unittest
from datetime import datetime,timedelta
from unittest.mock import patch
from fatovia import reel_editorial as ed
from fatovia.reel_review_request import validate as validate_review
class EditorialDocketTests(unittest.TestCase):
    def setUp(self):
        self.d=ed.load_docket();self.r=copy.deepcopy(self.d["candidates"][0])
        self.now=datetime.fromisoformat("2026-11-29T10:00:00-03:00")
    def live(self,s):return {"url":s["url"],"mode":"live","sha256":"a"*64}
    def test_independent_of_carousels(self):
        p,a=ed.select({"pending":[{"id":"camara:2658959","editorial_score":100}]},self.now,docket=self.d,check=self.live)
        self.assertEqual(p["id"],"reel:editorial-rare-earths-value-chain")
        self.assertEqual(p["scope"],"editorial_draft");self.assertFalse(p["publish_allowed"])
        self.assertEqual(a[-1]["decision"],"selected")
        self.assertEqual(p["script"],"\n".join(self.r["beats"])+"\n")
    def test_no_legacy_fallback(self):
        self.assertIsNone(ed.select({"pending":[{"id":"camara:2658959"}]},self.now,docket={**self.d,"candidates":[]},check=self.live)[0])
    def test_no_cache_or_weak_or_stale(self):
        self.assertIsNone(ed.select({},self.now,docket=self.d,check=lambda s:{"mode":"cache","url":s["url"],"sha256":"a"*64})[0])
        self.assertIsNone(ed.select({},self.now+timedelta(days=4),docket=self.d,check=self.live)[0])
        weak={**self.r,"scores":{k:1 for k in ed.WEIGHTS}}
        self.assertIsNone(ed.select({},self.now,docket={**self.d,"candidates":[weak]},check=self.live)[0])
    def test_rank_over_old_queue(self):
        low=copy.deepcopy(self.r);low["id"]="other-topic";low["art_profile"]="generic_documentary";low["shot_kinds"]=sorted(ed.GENERIC_SHOTS);low["scores"]["reflection"]=3
        p,a=ed.select({},self.now,docket={**self.d,"candidates":[low,self.r]},check=self.live)
        self.assertEqual(p["id"],"reel:editorial-rare-earths-value-chain")
    def test_reject_exact_run_and_preserve_carousel(self):
        self.assertTrue(ed.rejected("reel:camara-2658959"));self.assertFalse(ed.rejected("camara:2658959"))
        with self.assertRaisesRegex(ValueError,"owner rejected"):validate_review({"run_id":46261729303},self.now)
    def test_reconstruct_and_no_preview_or_tamper(self):
        p=ed.build(self.r,self.now)
        self.assertEqual(ed.reconstruct(p,self.now,check=self.live),p)
        with self.assertRaises(ValueError):ed.reconstruct({**p,"scope":"private_preview_only"},self.now,check=self.live)
        with self.assertRaises(ValueError):ed.reconstruct({**p,"script":"changed"},self.now,check=self.live)
        with self.assertRaises(ValueError):ed.reconstruct(p,self.now,check=lambda s:False)
    def test_no_forced_question(self):
        row={**self.r,"questions":[]}
        self.assertNotIn("Conte nos comentários",ed.build(row,self.now)["caption"])
