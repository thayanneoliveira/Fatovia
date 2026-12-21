import unittest, tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from fatovia import multiformat as mf
from fatovia import publisher as pub

NOW=datetime.fromisoformat("2026-11-18T14:12:00-03:00")
CFG={"enabled":True,"token":"fake","ig_id":"123","base":"https://graph.instagram.com/v25.0"}
REEL={"format":"reel","id":"reel:creche-v5","version":"1234567890abcd","status":"ready","caption":"Exemplo ficticio de cidadania. Consulte as fontes na legenda.\nID editorial: reel:creche-v5/1234567890abcd","voice":"Santa-R-1.0","visual_revision":"V5","video_path":"docs/media/reels/creche.mp4"}
class FakeMeta:
    def __init__(self,existing=None):
        self.calls=[];self.found=existing
    def account(self):return {"username":"fato.via"}
    def existing(self,item):return self.found
    def create(self,data):self.calls.append(("create",data));return "container"
    def ready(self,c):self.calls.append(("ready",c))
    def publish(self,c):self.calls.append(("publish",c));return "media"
    def permalink(self,m):return "https://www.instagram.com/reel/mock/"
class MixedTests(unittest.TestCase):
    def test_migration(self):
        self.assertTrue(mf.mode(NOW));self.assertFalse(mf.mode(NOW.replace(day=17)))
    def test_transition_requires_review(self):
        report={"evaluation_ready":True,"issues":[],"pilot_id":"p","publications":[{"media_id":"123"}]}
        approval={"authorized":True,"pilot_id":"p","reviewed_media_ids":["123"],"review_reference":"review-1"}
        with patch("fatovia.pilot_report.build",return_value=report),patch.object(Path,"read_text",return_value="{}"):
            self.assertFalse(mf.transition_authorized({},NOW,{}))
            self.assertTrue(mf.transition_authorized({},NOW,{"pilot_transition":approval}))
            self.assertFalse(mf.transition_authorized({},NOW,{"pilot_transition":{**approval,"reviewed_media_ids":[]}}))
            report["issues"]=["pilot_total_exceeded"]
            self.assertFalse(mf.transition_authorized({},NOW,{"pilot_transition":approval}))
            report["issues"]=[]
            report["evaluation_ready"]=False
            self.assertFalse(mf.transition_authorized({},NOW,{"pilot_transition":approval}))
    def test_incident_closure_never_auto_approves(self):
        import json
        report={"evaluation_ready":False,"issues":["pilot_total_exceeded"],
                "pilot_id":"p","published":1,"publications":[{"media_id":"123"}]}
        approval={"authorized":True,"pilot_id":"p","reviewed_media_ids":["123"],"review_reference":"review-1"}
        closure={"pilot_id":"p","closure_type":"closed_with_incident","incident_preserved":True,
                 "legacy_history_must_remain":True,"observed_pilot_count":1,
                 "issues":["pilot_total_exceeded"],"production_transition_authorized":False,
                 "reconciliation":{"status":"pending_live_meta_verification","account_id_verified":False,"media_ids_verified":[]}}
        def read(path,**kwargs):
            return json.dumps(closure) if "closure" in str(path) else "{}"
        with patch("fatovia.pilot_report.build",return_value=report),patch.object(Path,"read_text",autospec=True,side_effect=read):
            self.assertFalse(mf.transition_authorized({},NOW,{"pilot_transition":approval}))
            closure["production_transition_authorized"]=True
            self.assertFalse(mf.transition_authorized({},NOW,{"pilot_transition":approval}))
            closure["reconciliation"]={"status":"verified_against_live_meta","account_id_verified":True,"media_ids_verified":["123"]}
            self.assertTrue(mf.transition_authorized({},NOW,{"pilot_transition":approval}))
            closure["issues"]=[]
            self.assertFalse(mf.transition_authorized({},NOW,{"pilot_transition":approval}))
    def test_transition_missing_policy_fails_closed(self):
        with patch.object(Path,"read_text",side_effect=OSError):
            self.assertFalse(mf.transition_authorized({},NOW,{}))
    def test_unauthorized_transition_blocks_both_formats(self):
        with patch.object(mf,"transition_authorized",return_value=False), patch.object(mf,"quota",side_effect=AssertionError("quota must not be reached")):
            self.assertFalse(mf.allowed({"published":[]},REEL,NOW,{}))
            self.assertFalse(mf.allowed({"published":[]},{"format":"carousel"},NOW,{}))
    def test_slots(self):
        self.assertEqual([mf.slot(NOW.replace(hour=h)) for h in range(8,21,3)],["carousel","carousel","reel","carousel","carousel"])
        self.assertIsNone(mf.slot(NOW.replace(minute=46)))
    def test_daily_limits(self):
        s={"published":[{"published_at":NOW.replace(hour=h).isoformat()} for h in (8,11,17,20)]}
        self.assertFalse(mf.quota(s,NOW.replace(hour=20),"carousel"))
        s={"published":[{"published_at":NOW.replace(hour=8).isoformat(),"format":"reel"}]}
        self.assertFalse(mf.quota(s,NOW,"reel"))
    def test_min_gap(self):
        self.assertFalse(mf.quota({"published":[{"published_at":NOW.replace(hour=11,minute=35).isoformat()}]},NOW,"reel"))
    def test_blackout(self):
        self.assertFalse(mf.quota({"published":[],"blackout_dates":["2026-11-18"]},NOW,"reel"))
    def test_owner_scope_is_required_and_exclusions_win(self):
        policy={"owner_per_content_authorization":{
            "decision":"authorized_by_owner_pending_operational_validation",
            "max_spend_brl":0,"daily_caps":mf.CAPS,
            "carousel_ids":["camara:2653947"],"reel_ids":["reel:inflacao-precos-20261118"],
            "excluded_ids":["camara:2654163"]}}
        self.assertTrue(mf.owner_authorized({"id":"camara:2653947"},policy))
        self.assertTrue(mf.owner_authorized({"id":"reel:inflacao-precos-20261118","format":"reel"},policy))
        self.assertFalse(mf.owner_authorized({"id":"camara:2654163"},policy))
        excluded={**policy,"owner_per_content_authorization":{**policy["owner_per_content_authorization"],"carousel_ids":["camara:2654163"]}}
        self.assertFalse(mf.owner_authorized({"id":"camara:2654163"},excluded))
        self.assertFalse(mf.owner_authorized({"id":"camara:other"},policy))
        self.assertFalse(mf.owner_authorized({"id":"camara:2653947"},{**policy,"owner_per_content_authorization":{}}))
        with patch.object(mf,"transition_authorized",side_effect=AssertionError("must fail before transition")):
            self.assertFalse(mf.allowed({},{"id":"camara:other"},NOW,policy))
    def test_criteria_authorization_is_opt_in_and_reels_require_homologation(self):
        p={"owner_per_content_authorization":{"decision":"authorized_by_owner_pending_operational_validation",
            "max_spend_brl":0,"daily_caps":mf.CAPS,"excluded_ids":["camara:1","reel:creche-v5"]},
            "criteria_authorization":{"status":"staged","max_spend_brl":0,"daily_caps":mf.CAPS,
            "carousel":True,"reel":True,"v5_pipeline_homologated":False}}
        item={"id":"camara:2"}
        self.assertFalse(mf.owner_authorized(item,p))
        p["criteria_authorization"]["status"]="enabled_after_ci"
        self.assertTrue(mf.owner_authorized(item,p))
        self.assertFalse(mf.owner_authorized({"id":"camara:1"},p))
        self.assertFalse(mf.owner_authorized({"id":"camara:invalid"},p))
        reel={"id":"reel:new","format":"reel"}
        self.assertFalse(mf.owner_authorized(reel,p))
        p["criteria_authorization"]["v5_pipeline_homologated"]=True
        self.assertTrue(mf.owner_authorized(reel,p))
        self.assertFalse(mf.owner_authorized(REEL,p))
        with patch.object(mf,"transition_authorized",return_value=False):
            self.assertFalse(mf.allowed({},item,NOW,p))

    def test_missing_logo_fails(self):
        p={"status":"prepared_guarded","daily_caps":mf.CAPS,"max_spend_brl":0,"start_date":"2026-11-18","approved_logo":{"path":"assets/fatovia-approved.png","sha256":None},"approved_items":[]}
        self.assertFalse(mf.allowed({"published":[]},REEL,NOW,p))
    def test_approved_status_still_requires_transition(self):
        p={"status":"approved","daily_caps":mf.CAPS,"max_spend_brl":0,
           "start_date":"2026-11-18","approved_logo":{"path":"assets/fatovia-approved.png","sha256":None},
           "approved_items":[]}
        with patch.object(mf,"transition_authorized",return_value=False):
            self.assertFalse(mf.allowed({"published":[]},REEL,NOW,p))
    def test_approved_status_still_requires_logo(self):
        p={"status":"approved","daily_caps":mf.CAPS,"max_spend_brl":0,
           "start_date":"2026-11-18","approved_logo":{"path":"assets/fatovia-approved.png","sha256":None},
           "approved_items":[]}
        with patch.object(mf,"transition_authorized",return_value=True):
            self.assertFalse(mf.allowed({"published":[]},REEL,NOW,p))
    def test_malformed_policy_fails(self):
        self.assertFalse(mf.allowed({"published":[]},REEL,NOW,{}))
    def test_video_path_traversal(self):
        with self.assertRaises(ValueError):mf.reel_url({**REEL,"video_path":"docs/media/reels/../x.mp4"})
    def test_reel_qualified(self):
        self.assertTrue(mf.reel_qualified(REEL));self.assertFalse(mf.reel_qualified({**REEL,"voice":"other"}))
    def test_prepare_deliver_reel_mock(self):
        state={"pending":[],"reel_pending":[dict(REEL)],"published":[]}
        client=FakeMeta()
        with tempfile.TemporaryDirectory() as t,patch.object(pub,"STATE_PATH",Path(t)/"state.json"),patch.object(mf,"allowed",return_value=True),patch.object(mf,"verify_reel_hosted",return_value=True):
            self.assertEqual(pub.prepare(state,NOW,CFG)["action"],"prepared")
            self.assertEqual(pub.deliver(state,NOW,CFG,client=client)["action"],"published")
        self.assertEqual(client.calls[0][1]["media_type"],"REELS")
        self.assertEqual(state["published"][0]["format"],"reel");self.assertEqual(state["reel_pending"],[])
        self.assertEqual([x[0] for x in client.calls],["create","ready","ready","publish"])
    def test_reel_hosting_blocks_posts(self):
        state={"pending":[],"reel_pending":[dict(REEL)],"published":[]}
        client=FakeMeta()
        with tempfile.TemporaryDirectory() as t,patch.object(pub,"STATE_PATH",Path(t)/"state.json"),patch.object(mf,"allowed",return_value=True),patch.object(mf,"verify_reel_hosted",return_value=False):
            pub.prepare(state,NOW,CFG)
            with self.assertRaises(pub.PublicationError):pub.deliver(state,NOW,CFG,client=client)
        self.assertFalse(client.calls)
    def test_reconcile_does_not_post(self):
        state={"pending":[],"reel_pending":[dict(REEL)],"published":[]}
        client=FakeMeta({"id":"media","permalink":"https://www.instagram.com/reel/mock/"})
        with tempfile.TemporaryDirectory() as t,patch.object(pub,"STATE_PATH",Path(t)/"state.json"),patch.object(mf,"allowed",return_value=True):
            pub.prepare(state,NOW,CFG);self.assertEqual(pub.reconcile(state,NOW,CFG,client=client)["action"],"recovered")
        self.assertFalse(client.calls)

class GuidedOnlyPublicationTests(unittest.TestCase):
    now = datetime.fromisoformat("2026-12-03T08:27:00-03:00")
    legacy = {"id":"camara:123","version":"legacy","status":"ready",
              "format":"carousel","template_revision":"premium-editorial-v1"}

    def test_legacy_only_queue_does_not_start_a_publication(self):
        state={"pending":[dict(self.legacy)],"reel_pending":[],"published":[]}
        with patch.object(mf,"approved",side_effect=AssertionError("legacy must not reach review")):
            result=pub.prepare(state,self.now,CFG)
        self.assertEqual(result["action"],"idle")
        self.assertEqual(state["pending"],[self.legacy])
        self.assertNotIn("publishing",state)

    def test_already_staged_legacy_container_cannot_post(self):
        state={"pending":[dict(self.legacy)],"reel_pending":[],"published":[],
               "publishing":{"id":self.legacy["id"],"version":self.legacy["version"],
                             "format":"carousel","status":"publish_pending","protocol":2,
                             "container_id":"old-container","started_at":self.now.isoformat()}}
        client=FakeMeta()
        with tempfile.TemporaryDirectory() as t,patch.object(pub,"STATE_PATH",Path(t)/"state.json"):
            result=pub.publish_staged(state,self.now,CFG,client=client)
        self.assertEqual(result["action"],"isolated")
        self.assertEqual(result["phase"],"final_gate")
        self.assertEqual(client.calls,[])
        self.assertEqual(state["published"],[])

    def test_guided_still_requires_audit_and_binds_final_media(self):
        from fatovia.carousel_guided import REVISION
        item={**self.legacy,"template_revision":REVISION}
        policy=mf.load_policy()
        state={"published":[]}
        audit='{"reviews":[{"id":"camara:123","version":"legacy","logo_sha256":"'+policy["approved_logo"]["sha256"]+'","closing_media_sha256":"closing"}]}'
        with patch.object(mf,"owner_authorized",return_value=True),patch.object(mf,"transition_authorized",return_value=True),patch.object(mf,"quota",return_value=True),patch.object(mf,"approved_logo",return_value=object()),patch.object(mf,"approved",return_value=False) as review,patch.object(mf,"inspect_files",return_value=["closing"]),patch.object(Path,"read_text",return_value=audit):
            self.assertFalse(mf.allowed(state,item,self.now,policy))
            review.assert_called_once_with(item,self.now)
            review.return_value=True
            self.assertTrue(mf.allowed(state,item,self.now,policy))
            review.reset_mock()
            self.assertFalse(mf.allowed(state,item,self.now,{**policy,"autonomy_contract":{}}))
            review.assert_not_called()

if __name__=="__main__":unittest.main()


class V6ProfileTests(unittest.TestCase):
    def setUp(self):
        self.item={**REEL,"id":"reel:new-v6","caption":"Narrativa revisada sobre o tema e suas fontes verificáveis.\nID editorial: reel:new-v6/1234567890abcd","voice":"Algenib","visual_revision":"V6"}
        self.policy={"owner_per_content_authorization":{"decision":"authorized_by_owner_pending_operational_validation","max_spend_brl":0,"daily_caps":mf.CAPS,"excluded_ids":["reel:creche-v5"],"carousel_ids":["camara:123"],"reel_ids":["reel:inflacao-precos-20261118"]},"v6_authorization":{"status":"enabled_after_ci","owner_profile_approved":True,"max_spend_brl":0,"daily_caps":mf.CAPS}}
    def test_profiles_are_exact_pairs(self):
        self.assertTrue(mf.reel_qualified(self.item))
        self.assertTrue(mf.reel_qualified(REEL))
        for voice,rev in [("Algenib","V5"),("Santa-R-1.0","V6"),("unknown","V6")]:
            self.assertFalse(mf.reel_qualified({**self.item,"voice":voice,"visual_revision":rev}))
    def test_v6_scope_and_carousel_independence(self):
        self.assertTrue(mf.owner_authorized(self.item,self.policy))
        self.policy["v6_authorization"]["status"]="staged"
        self.assertFalse(mf.owner_authorized(self.item,self.policy))
        self.assertTrue(mf.owner_authorized({"id":"camara:123"},self.policy))
        self.assertTrue(mf.owner_authorized({"id":"reel:inflacao-precos-20261118","format":"reel"},self.policy))
    def test_v6_exclusions_and_review_still_required(self):
        self.policy["owner_per_content_authorization"]["excluded_ids"].append(self.item["id"])
        self.assertFalse(mf.owner_authorized(self.item,self.policy))
        self.policy["owner_per_content_authorization"]["excluded_ids"].remove(self.item["id"])
        self.policy.update(status="approved",daily_caps=mf.CAPS,max_spend_brl=0,start_date="2026-11-18",approved_logo={"path":"assets/fatovia-approved.png","sha256":"a"*64},approved_items=[])
        with patch.object(mf,"transition_authorized",return_value=True),patch.object(mf,"quota",return_value=True),patch.object(mf,"safe_file",return_value=True),patch.object(mf,"sha_file",return_value="a"*64),patch.object(mf,"approved_logo",return_value=object()):
            self.assertFalse(mf.allowed({"published":[]},self.item,NOW,self.policy))


class ExtraordinaryV6Tests(unittest.TestCase):
    def test_retired_exceptions_require_a_current_permit(self):
        now=datetime.fromisoformat("2026-11-27T16:43:00-03:00")
        item={"id":"reel:escala-5x2-20261127","version":"88cf094dc5a501","video_sha256":"88cf094dc5a501c54510b7127347a194292a087bde6155dcca5a63af30e1da9d"}
        self.assertFalse(mf.quota({"published":[]},now,"reel",item))
        self.assertTrue(mf.quota({"published":[]},now.replace(hour=14,minute=25),"reel",item))
        old={"id":"reel:inflacao-precos-20261118","version":"2bd9004ce9f4cc","video_sha256":"f6148c6aef61b768dd28f2f4d35551cf6752e62cc9290a9b15d8d5e786916220"}
        self.assertFalse(mf.quota({"published":[]},now.replace(day=24),"reel",old))
        self.assertFalse(mf.quota({"published":[]},now.replace(day=28),"reel",item))
        self.assertFalse(mf.quota({"published":[]},now,"reel",{**item,"video_sha256":"0"*64}))
        self.assertFalse(mf.quota({"published":[{"published_at":now.replace(hour=14).isoformat(),"format":"reel"}]},now,"reel",item))
