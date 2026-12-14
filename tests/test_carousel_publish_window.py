"""End-to-end publisher control tests, using a fake Meta and sealed local media."""
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

import requests
from fatovia import carousel_publish_window as cw, publisher as pub

NOW = datetime.fromisoformat("2026-12-14T08:12:00-03:00")
CFG = {"enabled": True, "token": "fake", "ig_id": "123"}


class Fake:
    def __init__(self):
        self.posts = 0
        self.found = None
        self.lose_response = False

    def account(self): pass
    def existing(self, item): return self.found
    def ready(self, ident): pass
    def create(self, body): return "container"
    def permalink(self, mid): return "https://www.instagram.com/p/cnj/"
    def publish(self, parent):
        self.posts += 1
        if self.lose_response:
            raise requests.Timeout()
        return "123456"


class TestCarouselWindow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        original = Path.cwd()
        os.chdir(tmp.name)
        self.addCleanup(os.chdir, original)
        def write(path):
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(str(path).encode())
            return str(path)
        cards = [write(f"docs/media/cnj/v1/{n}.jpg") for n in range(7)]
        logo = write("assets/logo.svg")
        self.item = {"id":"cnj:681","version":"v1","topic_id":"cnj-transparencia",
                     "format":"carousel","publication_mode":"carousel_pilot",
                     "author":"roteirista","cards":cards,"caption":"Legenda revisada",
                     "pilot_evidence":{"dossier_path":write("data/carousel-pilot/dossier.json"),
                                       "claims_path":write("data/carousel-pilot/claims.json"),"brand_path":logo}}
        m = cw.manifest(self.item)
        h = cw.digest(m)
        self.window = {"window_id":"cnj-01","id":self.item["id"],"topic_id":self.item["topic_id"],
                       "version":"v1","manifest_sha256":h,"status":"open",
                       "not_before":(NOW-timedelta(minutes=2)).isoformat(),
                       "expires_at":(NOW+timedelta(minutes=8)).isoformat(),
                       "independent_review":{"decision":"approved","reviewer":"independente",
                                             "checked_at":NOW.isoformat(),"blind_lot_passed":True,
                                             "manifest_sha256":h,"claims_sha256":m["claims_sha256"],
                                             "dossier_sha256":m["dossier_sha256"]}}
        self.other = {"id":"outro","version":"v9","editorial_score":1000}
        self.state = {"pending":[self.other,self.item],"publishing":None,cw.STATE:self.window}
        self.client = Fake()
        patches = [patch.dict(os.environ,{cw.ENV:"cnj-01","GITHUB_RUN_ID":"11","GITHUB_RUN_ATTEMPT":"1"},clear=True),
                   patch.object(pub.mf,"mode",return_value=True),patch.object(pub.mf,"allowed",return_value=True),
                   patch.object(pub.mf,"quota",return_value=True),patch.object(pub.mf,"blocked_item",return_value=False),
                   patch.object(pub.mf,"load_policy",return_value={"approved_logo":{"sha256":m["brand_sha256"]}}),
                   patch.object(pub,"approved",return_value=True),patch.object(pub,"qualified",return_value=True),
                   patch.object(pub,"verify_media"),patch.object(pub,"verify_hosted",return_value=True)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def prepare(self, now=NOW):
        return pub.prepare(self.state,now,CFG)

    def stage(self):
        self.assertEqual(self.prepare()["id"],self.item["id"])
        self.assertEqual(pub.stage_delivery(self.state,NOW,CFG,self.client,source_check=lambda _:True)["action"],"staged")

    def test_selects_exact_and_consumes(self):
        self.stage()
        r = pub.publish_staged(self.state,NOW,CFG,self.client,clock=lambda:NOW)
        self.assertEqual(r["action"],"published")
        self.assertEqual(self.state[cw.STATE]["status"],"consumed")
        self.assertEqual(self.state["pending"],[self.other])
        self.assertEqual(self.prepare()["action"],"idle")
        self.assertEqual(self.client.posts,1)

    def test_absent_or_ineligible_never_falls_back(self):
        self.state["pending"].pop()
        self.assertEqual(self.prepare()["reason"],"pilot_exact_carousel_missing_or_ambiguous")
        self.state["pending"].append(self.item)
        with patch.object(pub,"qualified",return_value=False):
            self.assertEqual(self.prepare()["reason"],"pilot_exact_carousel_ineligible")
        self.assertIsNone(self.state["publishing"])

    def test_mutations_fail_closed(self):
        paths = [self.item["cards"][0],*self.item["pilot_evidence"].values()]
        for path in paths:
            with self.subTest(path=path):
                old=Path(path).read_bytes()
                Path(path).write_bytes(b"alterado")
                self.assertEqual(self.prepare()["reason"],"pilot_manifest_or_review_mismatch")
                Path(path).write_bytes(old)
        self.item["caption"]+="!"
        self.assertEqual(self.prepare()["reason"],"pilot_manifest_or_review_mismatch")

    def test_expired_or_bad_receipt(self):
        self.assertEqual(self.prepare(NOW+timedelta(minutes=8))["reason"],"pilot_window_missing_closed_or_expired")
        self.window["independent_review"]["reviewer"]=self.item["author"]
        self.assertEqual(self.prepare()["reason"],"pilot_manifest_or_review_mismatch")

    def test_checks_manifest_again_after_meta_ready(self):
        self.stage()
        def change(_): self.item["caption"] += "!"
        self.client.ready=change
        result=pub.publish_staged(self.state,NOW,CFG,self.client,clock=lambda:NOW)
        self.assertEqual(result["phase"],"carousel_window_final_gate")
        self.assertEqual(self.client.posts,0)

    def test_expiry_during_media_preflight(self):
        self.stage()
        with patch.object(pub,"verify_hosted",return_value=True):
            result=pub.publish_staged(self.state,NOW,CFG,self.client,clock=lambda:NOW+timedelta(minutes=8))
        self.assertEqual(result["phase"],"carousel_window_final_gate")
        self.assertEqual(self.client.posts,0)

    def test_restart_after_definitive_checkpoint_never_resends(self):
        self.stage()
        self.state=json.loads(Path(pub.STATE_PATH).read_text())
        os.environ["GITHUB_RUN_ATTEMPT"]="2"
        self.assertEqual(self.prepare()["action"],"reconcile")
        with self.assertRaises(pub.PublicationError):
            pub.publish_staged(self.state,NOW,CFG,self.client)
        self.assertEqual(self.client.posts,0)

    def test_lost_response_late_reconciliation(self):
        self.stage()
        self.client.lose_response=True
        with self.assertRaises(requests.Timeout):
            pub.publish_staged(self.state,NOW,CFG,self.client,clock=lambda:NOW)
        self.state=json.loads(Path(pub.STATE_PATH).read_text())
        self.assertEqual(self.prepare()["action"],"reconcile")
        self.assertEqual(pub.reconcile(self.state,NOW,CFG,self.client)["kind"],"uncertain")
        self.state=json.loads(Path(pub.STATE_PATH).read_text())
        with patch.object(pub,"MetaClient",return_value=self.client):
            self.assertEqual(self.prepare()["reason"],"pilot_send_uncertain")
            self.client.found={"id":"123456","permalink":self.client.permalink("123456")}
            self.assertEqual(self.prepare(NOW+timedelta(minutes=9))["action"],"recovered_held")
        self.assertEqual(self.client.posts,1)
        self.assertEqual(self.state[cw.STATE]["status"],"consumed")
        self.assertEqual(self.state["published"][0]["permalink"],self.client.permalink("123456"))

    def test_unscoped_dispatch_preserves_normal_queue_outside_window(self):
        os.environ.pop(cw.ENV)
        self.assertEqual(self.prepare()["reason"],"carousel_pilot_window_reserved")
        self.window["status"]="expired"
        with patch.object(pub,"isolate_rejected",return_value=[]):
            self.assertEqual(self.prepare()["id"],self.other["id"])
