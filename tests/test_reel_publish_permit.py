import json
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from fatovia import multiformat as mf, publisher
from fatovia.reel_publish_permit import ENV, from_push, matches, permit, same_publication_inputs

NOW = datetime.fromisoformat("2026-12-08T12:10:00-03:00")
ROW = {"id":"reel:editorial-exact","version":"a"*14,"video_sha256":"b"*64,
       "not_before":(NOW-timedelta(minutes=5)).isoformat(),
       "expires_at":(NOW+timedelta(minutes=15)).isoformat()}
ITEM = {**ROW, "format":"reel"}
RAW = json.dumps(ROW)
BEFORE, AFTER = "a"*40, "b"*40
PATH = "data/reel_publish_permits/2026-12-08.json"
EVENT = {"ref":"refs/heads/main","before":BEFORE,"after":AFTER,
         "forced":False,"created":False,"deleted":False}
GITHUB = {"GITHUB_REPOSITORY":"thayanneoliveira/Fatovia","GITHUB_ACTOR":"thayanneoliveira",
          "GITHUB_RUN_ATTEMPT":"1","GITHUB_REF":EVENT["ref"],"GITHUB_SHA":AFTER,"GITHUB_EVENT_NAME":"push"}

class PermitTests(unittest.TestCase):
    def test_permit_is_timeboxed_and_exact(self):
        with patch.dict("os.environ", {ENV: RAW}):
            self.assertTrue(matches(ITEM,NOW))
            self.assertFalse(matches({**ITEM,"video_sha256":"c"*64},NOW))
            self.assertFalse(matches(ITEM,NOW+timedelta(minutes=15)))
        for changes in [{"expires_at":(NOW+timedelta(hours=1)).isoformat()},
                        {"not_before":"2026-12-08T12:00:00"},
                        {"version":"xyz"},{"other":1}]:
            self.assertIsNone(permit(json.dumps({**ROW,**changes}),NOW))
        self.assertIsNone(permit("[]",NOW))
        self.assertIsNone(permit("[{}]",NOW))

    def test_only_exact_owner_first_attempt_single_new_file(self):
        git=[f"{AFTER} {BEFORE}",f"A\t{PATH}","","100644 blob irrelevant",RAW]
        with patch("fatovia.reel_publish_permit.git",side_effect=git):
            self.assertEqual(from_push(EVENT,NOW,GITHUB),ROW)
        for key,value in (("GITHUB_ACTOR","bot"),("GITHUB_RUN_ATTEMPT","2"),
                          ("GITHUB_REF","refs/heads/test"),("GITHUB_EVENT_NAME","schedule")):
            self.assertIsNone(from_push(EVENT,NOW,{**GITHUB,key:value}))
        for i,bad in [(0,f"{AFTER} {BEFORE} {'c'*40}"),(1,f"A\t{PATH}\nM\tdata/state.json"),
                      (2,BEFORE),(3,"120000 blob irrelevant")]:
            bad_git=git.copy(); bad_git[i]=bad
            with patch("fatovia.reel_publish_permit.git",side_effect=bad_git):
                self.assertIsNone(from_push(EVENT,NOW,GITHUB))

    def test_window_bypass_only_preserves_existing_quota_constraints(self):
        self.assertFalse(mf.quota({},NOW,"reel",ITEM))
        with patch.dict("os.environ",{ENV: RAW}):
            self.assertTrue(mf.quota({},NOW,"reel",ITEM))
            self.assertFalse(mf.quota({},NOW,"reel",{**ITEM,"version":"b"*14}))
            self.assertFalse(mf.quota({"blackout_dates":["2026-12-08"]},NOW,"reel",ITEM))
            for time, fmt in [("08:00","reel"),("10:10","carousel")]:
                self.assertFalse(mf.quota({"published":[{"published_at":f"2026-12-08T{time}:00-03:00","format":fmt}]},NOW,"reel",ITEM))

    def test_targeted_prepare_never_picks_other_content_or_open_transaction(self):
        state={"pending":[{"id":"carousel-other","version":"c"*14}],"reel_pending":[{**ITEM,"version":"c"*14}]}
        cfg={"enabled":True,"token":"fixture","ig_id":"1"}
        with (patch.dict("os.environ",{ENV:RAW}),patch.object(publisher,"save") as save,
              patch.object(publisher,"reconcile_holds",return_value=[]),
              patch.object(publisher,"isolate_rejected",return_value=[]),
              patch.object(mf,"allowed",return_value=True),
              patch.object(mf,"reel_qualified",return_value=True),
              patch.object(publisher,"qualified",return_value=True),
              patch.object(publisher,"approved",return_value=True)):
            self.assertEqual(publisher.prepare(state,NOW,cfg)["action"],"idle")
            self.assertEqual(publisher.prepare({**state,"publishing":{"id":"reel:existing"}},NOW,cfg)["action"],"idle")
            save.assert_not_called()
            state["reel_pending"].append(ITEM)
            self.assertEqual(publisher.prepare(state,NOW,cfg)["version"],ITEM["version"])

    def test_expired_or_wrong_target_cannot_stage_or_publish(self):
        cfg={"enabled":True,"token":"fixture","ig_id":"1"}
        state={"pending":[],"reel_pending":[ITEM],"publishing":ITEM.copy()}
        with patch.dict("os.environ",{ENV:RAW}),patch.object(publisher,"MetaClient") as client:
            for operation in (publisher.stage_delivery,publisher.publish_staged):
                with self.assertRaises(publisher.PublicationError):
                    operation(state,NOW+timedelta(hours=1),cfg)
            client.assert_not_called()

    def test_owner_retry_points_to_one_existing_unexpired_permit(self):
        retry=PATH.removesuffix(".json")+"-retry.json"
        original="d"*40
        data=[f"{AFTER} {BEFORE}",f"A\t{retry}","",original,f"{original} {BEFORE}",f"A\t{PATH}","",
              "100644 blob retry",original,"100644 blob permit",RAW]
        with patch("fatovia.reel_publish_permit.git",side_effect=data):
            self.assertEqual(from_push(EVENT,NOW,GITHUB),ROW)
        for i,bad in [(2,original),(3,""),(5,f"M\t{PATH}"),(8,"e"*40)]:
            copy=data.copy(); copy[i]=bad
            with patch("fatovia.reel_publish_permit.git",side_effect=copy):
                self.assertIsNone(from_push(EVENT,NOW,GITHUB))
        with patch("fatovia.reel_publish_permit.git",side_effect=data):
            self.assertIsNone(from_push(EVENT,NOW+timedelta(minutes=15),GITHUB))

    def test_unrelated_commit_does_not_override_exact_media_or_state(self):
        with patch("fatovia.reel_publish_permit.subprocess.run") as proc:
            proc.return_value.returncode=0
            with patch("fatovia.reel_publish_permit.git",return_value=""):
                self.assertTrue(same_publication_inputs(AFTER))
            with patch("fatovia.reel_publish_permit.git",return_value="data/state.json"):
                self.assertFalse(same_publication_inputs(AFTER))
            proc.return_value.returncode=1
            self.assertFalse(same_publication_inputs(AFTER))

    def test_muse_ready_can_supply_only_the_exact_owner_permitted_item(self):
        state={"pending":[],"reel_pending":[]}
        cfg={"enabled":True,"token":"fixture","ig_id":"1"}
        target={**ITEM,"muse_slug":"Example"}
        with (patch.dict("os.environ",{ENV:RAW}),
              patch.object(publisher,"save") as save,
              patch.object(publisher.muse,"ready",return_value=[{**target,"version":"f"*14},target]),
              patch.object(mf,"allowed",return_value=True),
              patch.object(mf,"reel_qualified",return_value=True)):
            result=publisher.prepare(state,NOW,cfg,editorial=lambda _p,_n:True)
            self.assertEqual(result["version"],ITEM["version"])
            self.assertEqual(state["muse_pending"],[target])
            save.assert_called_once()
