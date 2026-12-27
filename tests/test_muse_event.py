import unittest
from copy import deepcopy
from pathlib import Path
from fatovia.muse_event import verify,notify
REPO="thayanneoliveira/Fatovia"
DAY="2026-12-27"
HEAD="a"*40
SHA="b"*64
SOURCE="c"*64
def producer(flow="muse-production.yml",**attrs):
    return dict(head_repository={"full_name":REPO},head_branch="main",path=".github/workflows/"+flow,
                event="workflow_dispatch",head_sha=HEAD,created_at="2026-12-27T17:00:00Z",
                status="completed",conclusion="success",**{})|attrs
def proof(name="exact-carousels",**attrs):
    return dict(name=name,expired=False,digest="sha256:"+SHA)|attrs
def services(run,items,events=None):
    def fetch(repo,path):
        assert repo==REPO
        if path.endswith("/artifacts"):return {"artifacts":deepcopy(items)}
        if events is not None and events:return events.pop(0)
        return deepcopy(run)
    return fetch
class EventTests(unittest.TestCase):
    def check(self,run=None,items=None,day=DAY,head=HEAD,digest=SHA,name="exact-carousels"):
        return verify(REPO,"99",name,day,head,digest,fetch=services(run or producer(),items if items is not None else [proof()]),sleep=lambda _:None)
    def test_valid(self):self.assertEqual(self.check(),SHA)
    def test_waits_for_complete(self):
        self.assertEqual(verify(REPO,"99","exact-carousels",DAY,HEAD,SHA,fetch=services(producer(),[proof()],[producer(status="in_progress")]),sleep=lambda _:None),SHA)
    def test_partial_sibling_failure_preserves_proof(self):self.assertEqual(self.check(producer(conclusion="failure")),SHA)
    def test_reject_wrong_origin(self):
        for bad in [producer(head_repository={"full_name":"other/repo"}),producer(head_branch="lab"),producer(path=".github/workflows/fatovia-event-lab.yml"),producer(event="pull_request"),producer(head_sha="f"*40),producer(created_at="2026-12-26T22:00:00Z"),producer(conclusion="cancelled")]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):self.check(bad)
    def test_reject_wrong_digest_or_unavailable(self):
        for items in [[],[proof(expired=True)],[proof(digest="sha256:"+"d"*64)],[proof(),proof()],[proof(name="private-timing")]]:
            with self.subTest(items=items),self.assertRaises(ValueError):self.check(items=items)
    def test_actual_reel_distinguished_from_carousel(self):
        self.assertEqual(self.check(producer("muse-reel.yml"),[proof("exact-reel")],name="exact-reel"),SHA)
        with self.assertRaises(ValueError):self.check(producer("muse-reel.yml"))
    def test_notify_audit_exact(self):
        sends=[]
        notify(REPO,"99",HEAD,DAY,"exact-carousels",fetch=services(producer(),[proof()]),send=lambda *a,**k:sends.append((a,k)))
        self.assertEqual(sends,[((REPO,"muse-audit.yml"),dict(day=DAY,proof_run="99",proof_type="exact-carousels",proof_head=HEAD,proof_digest=SHA))])
    def test_notify_reel_only_with_both_artifacts(self):
        sends=[]
        with self.assertRaises(ValueError):
            notify(REPO,"99",HEAD,DAY,"voice",SOURCE,fetch=services(producer(),[proof("private-audio")]),send=lambda *a,**k:sends.append((a,k)))
        self.assertEqual(sends,[])
        notify(REPO,"99",HEAD,DAY,"voice",SOURCE,fetch=services(producer(),[proof("private-audio"),proof("private-timing")]),send=lambda *a,**k:sends.append((a,k)))
        self.assertEqual(sends[0][0],(REPO,"muse-reel.yml"))
        self.assertEqual(sends[0][1],dict(proof="99",proof_head=HEAD,audio_digest=SHA,timing_digest=SHA,issue_day=DAY,source_sha256=SOURCE,recovery_key="event-99"))
    def test_no_provider_or_publication_authority(self):
        s=Path("fatovia/muse_event.py").read_text()
        self.assertNotIn("GEMINI_API_KEY",s); self.assertNotIn("META_ACCESS_TOKEN",s)
        self.assertNotIn("data/state.json",s)
if __name__=="__main__":unittest.main()
