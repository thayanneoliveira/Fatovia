import json,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
from requests import ConnectionError, Timeout, HTTPError, Response
from fatovia.muse_audit_backoff import remember_source,load,deferred
from fatovia.muse_proof_index import digest
from fatovia.muse_retry_target import exact_recovery_packet
DAY="2026-12-24";HASH="a"*64;NOW=datetime(2026,12,24,11,0,tzinfo=ZoneInfo("America/Sao_Paulo"))
ROW=dict(slug="One",day=DAY,format="carousel",problems=[],publish_allowed=False)
class ExactRetryTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=self.tmp.name
  self.packet={"pieces":[ROW,dict(ROW,slug="Other")]}
  self.proof=dict(schema=1,day=DAY,slug="One",format="carousel",artifact="exact-carousels",row_sha256=digest(ROW),manifest_sha256=HASH,version="c"*14,media_sha256=["d"*64]*7,run_id=1,publish_allowed=False)
  self.write("muse_proofs",self.proof)
  self.record=remember_source(self.root,ROW,HASH,Timeout("private source details"),NOW-timedelta(hours=1))
 def tearDown(self):self.tmp.cleanup()
 def write(self,folder,data):
  p=Path(self.root,"data",folder,DAY,"One.json");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data))
 def exact(self,hash=HASH,day=DAY,artifact="exact-carousels",now=NOW):
  return exact_recovery_packet(self.packet,artifact,day,"One",hash,self.root,now)
 def test_scope(self):self.assertEqual(self.exact()["pieces"],[ROW])
 def test_stale(self):self.assertIsNone(self.exact("e"*64))
 def test_other_format(self):self.assertIsNone(self.exact(artifact="exact-reel"))
 def test_future(self):self.assertIsNone(self.exact(now=NOW-timedelta(minutes=59)))
 def test_approved(self):
  self.write("muse_reviews",dict(manifest_sha256=HASH,decision="approved",reviewer="independent_media_auditor"))
  self.assertIsNone(self.exact())
 def test_changed_row(self):
  self.packet["pieces"][0]=dict(ROW,caption="different")
  self.assertIsNone(self.exact())
 def test_source_cooldown_increments(self):
  self.assertTrue(remember_source(self.root,ROW,HASH,ConnectionError("secret"),NOW))
  r=load(self.root,ROW,HASH);self.assertEqual(r["attempt"],2)
  self.assertTrue(deferred(self.root,ROW,HASH,NOW+timedelta(minutes=3)))
  self.assertFalse(deferred(self.root,ROW,HASH,NOW+timedelta(minutes=4)))
  self.assertNotIn("secret",json.dumps(r))
 def test_404_not_transient(self):
  res=Response();res.status_code=404
  self.assertFalse(remember_source(self.root,ROW,HASH,HTTPError(response=res),NOW))
  self.assertEqual(load(self.root,ROW,HASH)["attempt"],1)
 def test_503_transient(self):
  res=Response();res.status_code=503
  self.assertTrue(remember_source(self.root,ROW,HASH,HTTPError(response=res),NOW))
  self.assertEqual(load(self.root,ROW,HASH)["http_status"],503)
if __name__=="__main__":unittest.main()
