import unittest,json
from fatovia.muse_critique_event import request,SCHEMA,REPO,ACTOR
from test_muse_event import producer,proof,HEAD,DAY,SHA
class CritiqueEvents(unittest.TestCase):
    def setup(self,run=None,items=None,pr=None):
        run=run or producer("muse-reel.yml",status="in_progress",conclusion=None)
        items=[proof("exact-reel",id=456)] if items is None else items
        pr=pr or {"state":"open","draft":True,"merged":False,"base":{"ref":"main"},"head":{"ref":"internal/muse-review-events","repo":{"full_name":REPO}}}
        def fetch(repo,path):
            if path=="pulls/60":return pr
            if path.endswith("/artifacts"):return {"artifacts":items}
            return run
        return fetch
    def test_publish_locator_only(self):
        sent=[]
        def send(repo,body):
            sent.append(json.loads(body));return {"user":{"login":ACTOR},"body":body,"id":16}
        r=request(REPO,"99",HEAD,DAY,fetch=self.setup(),read=lambda _:[],send=send)
        self.assertEqual(r,{"status":"sent","id":16})
        self.assertEqual(sent,[dict(schema=SCHEMA,day=DAY,run_id=99,head_sha=HEAD,artifact_id=456,artifact_sha256=SHA,mode="signal_only")])
    def test_duplicate_bot_only(self):
        event=dict(schema=SCHEMA,day=DAY,run_id=99,head_sha=HEAD,artifact_id=456,artifact_sha256=SHA,mode="signal_only")
        payload=json.dumps(event,sort_keys=True,separators=(",",":"))
        r=request(REPO,"99",HEAD,DAY,fetch=self.setup(),read=lambda _:[{"user":{"login":ACTOR},"body":payload,"id":1}],send=lambda *_:self.fail("duplicate"))
        self.assertEqual(r,{"status":"already_sent","id":1})
        r=request(REPO,"99",HEAD,DAY,fetch=self.setup(),read=lambda _:[{"user":{"login":"someone"},"body":payload,"id":1}],send=lambda _,body:{"user":{"login":ACTOR},"body":body,"id":2})
        self.assertEqual(r["status"],"sent")
    def test_wrong_origin_and_sha(self):
        for fetch in [self.setup(run=producer("muse-production.yml")),self.setup(items=[proof("exact-reel",id=456,expired=True)]),self.setup(items=[proof("exact-reel",id="456")]),self.setup(pr={"state":"closed"})]:
            with self.assertRaises(ValueError):request(REPO,"99",HEAD,DAY,fetch=fetch,read=lambda _:[],send=lambda *_:self.fail("invalid"))
    def test_wrong_response(self):
        with self.assertRaises(ValueError):request(REPO,"99",HEAD,DAY,fetch=self.setup(),read=lambda _:[],send=lambda _,body:{"user":{"login":"someone"},"body":body,"id":2})
if __name__=="__main__":unittest.main()
