import json,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from fatovia.muse_package import manifest
from fatovia.muse_proof_index import remember,checked_record,select_carousels,retry_plan,file_hash
from fatovia.muse_audit_backoff import classify,remember as retry,load as load_retry,deferred

def piece(slug,fmt="carousel"):
    return dict(slug=slug,format=fmt,day="2088-01-02",publish_allowed=False,problems=[],claims=[["fact","exact official excerpt"]],
                caption="Legenda de teste deliberadamente longa para validar o manifesto exato.",origin="a"*64,name=slug)
def proof(root,row,media_seed):
    folder=Path(root);folder.mkdir(parents=True,exist_ok=True)
    for i in range(7 if row["format"]=="carousel" else 1):
        (folder/(f"{i+1:02}.jpg" if row["format"]=="carousel" else "reel.mp4")).write_bytes((media_seed+str(i)).encode())
    files=[folder/"reel.mp4"] if row["format"]=="reel" else sorted(folder.glob("*.jpg"))
    m=manifest(row,files)
    (folder/"manifest.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
    return folder

class ProofIndexTest(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.a=piece("A");self.b=piece("B");self.reel=piece("R","reel")
        self.packet={"date":self.a["day"],"pieces":[self.a,self.b,self.reel]}
    def register(self,row,run,seed):
        f=proof(self.root/f"proof-{run}-{row['slug']}",row,seed)
        return remember(self.root,row,f,run),f
    def test_private_proofs_preserve_unreviewed_carousels(self):
        self.assertEqual([x["slug"] for x in select_carousels(self.packet,self.root)["pieces"]],["A","B"])
        self.register(self.a,20,"a"); self.register(self.b,20,"b")
        self.assertEqual(select_carousels(self.packet,self.root)["pieces"],[])
        plan=retry_plan(self.packet,"exact-carousels",self.root)
        self.assertEqual([p["slug"] for p in plan["runs"][0]["pieces"]],["A","B"])
        self.assertEqual(plan["runs"][0]["run"],20)
        self.assertEqual(list((self.root/"data/muse_ready").glob("**/*")),[])
        self.assertFalse(checked_record(self.root,self.a)["publish_allowed"])
        new=dict(self.b,caption=self.b["caption"]+" Correção.")
        packet=dict(self.packet,pieces=[self.a,new,self.reel])
        self.assertEqual([x["slug"] for x in select_carousels(packet,self.root)["pieces"]],["B"])
    def test_reviewed_and_rejected_not_retried(self):
        for row,decision in [(self.a,"approved"),(self.b,"rejected")]:
            self.register(row,21,row["slug"])
            p=self.root/"data/muse_reviews"/row["day"]/(row["slug"]+".json");p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(json.dumps({"manifest_sha256":checked_record(self.root,row)["manifest_sha256"],
                      "decision":decision,"reviewer":"independent_media_auditor"}))
        self.assertEqual(retry_plan(self.packet,"exact-carousels",self.root)["runs"],[])
    def test_newest_exact_manifest_and_corruption(self):
        (old,_)=self.register(self.a,30,"old")
        (new,_)=self.register(self.a,31,"new")
        self.assertTrue(new[2]); self.assertNotEqual(old[1],new[1])
        (late,_)=self.register(self.a,30,"old")
        self.assertFalse(late[2])
        self.assertEqual(checked_record(self.root,self.a)["run_id"],31)
        f=proof(self.root/"corrupted",self.a,"third")
        (f/"01.jpg").write_bytes(b"tampered")
        with self.assertRaises(ValueError):remember(self.root,self.a,f,32)
        self.assertEqual(checked_record(self.root,self.a)["run_id"],31)
    def test_same_bytes_do_not_replace_run_link(self):
        self.register(self.a,40,"same");self.register(self.a,41,"same")
        self.assertEqual(checked_record(self.root,self.a)["run_id"],40)
    def test_provider_backoff_exact_manifest(self):
        self.register(self.a,50,"a")
        h=checked_record(self.root,self.a)["manifest_sha256"]
        n=datetime(2088,1,2,10,tzinfo=timezone.utc)
        r=SimpleNamespace(status_code=429,headers={},json=lambda:{"error":{"details":[{"@type":"type.googleapis.com/google.rpc.QuotaFailure","violations":[{"quotaId":"GenerateRequestsPerMinutePerModel-FreeTier"}]},{"@type":"type.googleapis.com/google.rpc.RetryInfo","retryDelay":"12.5s"}]}})
        self.assertEqual(classify(r)["limit"],"rate");self.assertEqual(classify(r)["retry_after_seconds"],13)
        retry(self.root,self.a,h,r,n)
        self.assertTrue(deferred(self.root,self.a,h,n))
        self.assertFalse(deferred(self.root,self.a,"f"*64,n))
        self.assertEqual(retry_plan(self.packet,"exact-carousels",self.root,n)["deferred"],["A"])
        self.assertFalse(deferred(self.root,self.a,h,n+timedelta(hours=2)))
        self.assertEqual(load_retry(self.root,self.a,h)["quota_ids"],["GenerateRequestsPerMinutePerModel-FreeTier"])
        daily=SimpleNamespace(status_code=429,headers={},json=lambda:{"error":{"details":[{"@type":"type.googleapis.com/google.rpc.QuotaFailure","violations":[{"quotaId":"GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}})
        self.assertEqual(classify(daily)["limit"],"daily")
        retry(self.root,self.a,h,daily,n)
        self.assertTrue(deferred(self.root,self.a,h,n+timedelta(hours=12)))
        unknown=SimpleNamespace(status_code=429,headers={},json=lambda:{"error":{"message":"sensitive raw error token"}})
        self.assertEqual(classify(unknown)["limit"],"unknown")
        self.assertNotIn("sensitive",json.dumps(classify(unknown)))

    def test_missing_index_locator_can_rebind_only_identical_mp4_or_cards(self):
        self.register(self.a,60,"same")
        f=proof(self.root/"alternate",self.a,"same")
        h=checked_record(self.root,self.a)["manifest_sha256"]
        remember(self.root,self.a,f,58,rebind=True)
        self.assertEqual(checked_record(self.root,self.a)["run_id"],58)
        self.assertEqual(checked_record(self.root,self.a)["manifest_sha256"],h)
        bad=proof(self.root/"different",self.a,"other")
        with self.assertRaises(ValueError):remember(self.root,self.a,bad,61,rebind=True)
        self.assertEqual(checked_record(self.root,self.a)["run_id"],58)
        (f/"01.jpg").write_bytes(b"corrupt")
        with self.assertRaises(ValueError):remember(self.root,self.a,f,62,rebind=True)
        self.assertEqual(checked_record(self.root,self.a)["run_id"],58)
