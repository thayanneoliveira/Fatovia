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
        low=copy.deepcopy(self.r);low["id"]="other-topic";low.pop("script_lock",None);low["art_profile"]="generic_documentary";low["shot_kinds"]=sorted(ed.GENERIC_SHOTS);low["scores"]["reflection"]=3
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

class SourceRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime.fromisoformat("2026-11-29T17:30:00-03:00")
        self.d=ed.load_docket()
        self.r=self.d["candidates"][0]
    def response(self,status=200,body="",headers=None):
        from unittest.mock import MagicMock
        r=MagicMock()
        r.__enter__.return_value=r
        r.status_code=status
        r.headers=headers if headers is not None else {"Content-Type":"text/html"}
        r.iter_content.return_value=[body.encode()]
        return r
    def test_official_law_mirror_and_original_anchors(self):
        from unittest.mock import Mock
        s=self.r["sources"][2]
        session=Mock()
        session.get.side_effect=[self.response(403),self.response(body="<p>15.506 PNMCE CIMCE</p>")]
        result=ed.verify_source(s,session)
        self.assertTrue(ed.live_valid(result,s))
        self.assertEqual(result["verified_url"],ed.LAW_MIRRORS[0])
        self.assertEqual(result["attempts"][0]["http_status"],403)
    def test_missing_anchor_not_transient(self):
        from unittest.mock import Mock
        session=Mock()
        session.get.return_value=self.response(body="<p>14,9 30,6</p>")
        result=ed.verify_source(self.r["sources"][0],session)
        self.assertEqual(result["reason"],"missing_anchors")
        self.assertFalse(result["transient"])
        self.assertEqual(session.get.call_count,1)
    def test_timeout_then_live(self):
        import requests
        from unittest.mock import Mock
        session=Mock()
        s=self.r["sources"][0]
        session.get.side_effect=[requests.ReadTimeout(),self.response(body="<p>"+" ".join(s["anchors"])+"</p>")]
        result=ed.verify_source(s,session)
        self.assertTrue(ed.live_valid(result,s))
        self.assertEqual(result["attempts"][0]["reason"],"ReadTimeout")
    def test_redirect_to_untrusted_origin_rejected(self):
        from unittest.mock import Mock
        session=Mock()
        session.get.return_value=self.response(302,headers={"Location":"https://example.org/fake"})
        r=ed.verify_source(self.r["sources"][0],session)
        self.assertEqual(r["reason"],"redirect_not_authorized")
        self.assertFalse(r["transient"])
    def test_cache_only_after_transient_and_never_release(self):
        def unavailable(s):return {"url":s["url"],"mode":"failed","reason":"ReadTimeout","transient":True}
        p,a=ed.select({},self.now,docket=self.d,check=unavailable)
        self.assertIsNotNone(p)
        self.assertFalse(p["publish_allowed"])
        self.assertEqual(a[-1]["decision"],"selected_private_render_cache")
        self.assertTrue(all(e["publish_allowed"] is False for e in a[-1]["evidence"]))
        with self.assertRaisesRegex(ValueError,"live source check failed"):ed.reconstruct(p,self.now,check=unavailable)
        p,a=ed.select({},self.now,docket=self.d,check=lambda s:{**unavailable(s),"transient":False})
        self.assertIsNone(p)
        self.assertEqual(a[-1]["evidence"][0]["reason"],"ReadTimeout")
    def test_expired_cache_never_renewed(self):
        p=ed.build(self.r,self.now)
        s=self.r["sources"][0]
        self.assertIsNone(ed.draft_evidence(p,s,{"url":s["url"],"mode":"failed","transient":True},self.now+timedelta(days=3)))
    def test_cache_cannot_replace_unrelated_source_or_changed_anchors(self):
        p=ed.build(self.r,self.now)
        s={**self.r["sources"][0],"anchors":["14,9"]}
        self.assertIsNone(ed.draft_evidence(p,s,{"url":s["url"],"mode":"failed","transient":True},self.now))
        s=self.r["sources"][0]
        self.assertIsNone(ed.draft_evidence({**p,"id":"reel:editorial-other"},s,{"url":s["url"],"mode":"failed","transient":True},self.now))

class LockedScriptTests(unittest.TestCase):
    def setUp(self):
        self.row=copy.deepcopy(ed.load_docket()["candidates"][0])
        self.now=datetime.fromisoformat("2026-11-29T10:00:00-03:00")
    def test_exact_locked_script(self):
        p=ed.build(self.row,self.now)
        self.assertEqual(p["script"],ed.script_lock(self.row["id"])["script"])
        self.assertEqual([s["kind"] for s in p["shots"]],ed.STORY_SHOTS)
        self.assertEqual(p["art_profile"],"minerals_story_v2")
    def test_reject_rewrite_alternative_and_scene_swap(self):
        for key,value in [("beats",["Alteração indevida de texto."]+self.row["beats"][1:]),("shot_kinds",list(reversed(self.row["shot_kinds"]))),("alternatives",[{"approach":"discovery","beats":self.row["beats"]}])]:
            row=copy.deepcopy(self.row);row[key]=value
            with self.assertRaisesRegex(ValueError,"locked script"):ed.build(row,self.now)
    def test_reject_old_revision_not_new_topic(self):
        p=ed.build(self.row,self.now)
        self.assertTrue(ed.rejected(p["id"],version="7ca5b71659427b"))
        self.assertFalse(ed.rejected(p["id"],version=p["version"]))
        with self.assertRaisesRegex(ValueError,"owner rejected"):validate_review({"run_id":46310353990},self.now)
    def test_script_gate_in_publisher(self):
        from fatovia.multiformat import owner_authorized
        from fatovia.engine import load
        p=ed.build(self.row,self.now)
        item={k:p[k] for k in ("id","version","voice","visual_revision","script_sha256")}
        item["format"]="reel";policy=load("data/multiformat_experiment.json")
        self.assertFalse(owner_authorized({**item,"version":"7ca5b71659427b"},policy))
        self.assertFalse(owner_authorized({**item,"script_sha256":"0"*64},policy))

class PriorSourceApprovalTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime.fromisoformat("2026-11-29T20:00:00-03:00")
        self.p=ed.build(ed.load_docket()["candidates"][0],self.now)
        self.run=46313412606
        self.video="8f809b3c7055f6c0da0056085558537f66121db61a6199f215fd8e7c1105f504"
    def test_exact_approved_revision_reuses_prior_validation(self):
        from unittest.mock import Mock
        check=Mock(side_effect=AssertionError("unnecessary network call"))
        self.assertEqual(ed.reconstruct(self.p,self.now,check=check,run_id=self.run,video_sha256=self.video),self.p)
        check.assert_not_called()
    def test_wrong_run_or_video_rejected(self):
        for run,video in ((self.run+1,self.video),(self.run,"0"*64)):
            with self.assertRaisesRegex(ValueError,"source approval identity"):
                ed.reconstruct(self.p,self.now,check=lambda s:False,run_id=run,video_sha256=video)
    def test_changed_sources_claims_caption_or_script_rejected(self):
        for k,v in (("sources",[]),("claim_sources",[]),("caption","changed"),("script","changed")):
            with self.assertRaises(ValueError):ed.reconstruct({**self.p,k:v},self.now,check=lambda s:False,run_id=self.run,video_sha256=self.video)
    def test_expired_approval_returns_to_live_gate(self):
        with self.assertRaisesRegex(ValueError,"live source check failed"):
            ed.reconstruct(self.p,self.now+timedelta(hours=5),check=lambda s:False,run_id=self.run,video_sha256=self.video)
    def test_no_provenance_uses_live_gate(self):
        with self.assertRaisesRegex(ValueError,"live source check failed"):
            ed.reconstruct(self.p,self.now,check=lambda s:False)
