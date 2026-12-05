from datetime import datetime, timezone, timedelta
from hashlib import sha256
from io import BytesIO
import json
import unittest
from zipfile import ZipFile

from fatovia.reel_review_handoff import ARTIFACT, REPO, STATUS, draft_bytes, pending
from fatovia.reel_editorial_readiness import bindings
from fatovia import reel_adaptive_author as aa, reel_editorial as ed
import test_reel_adaptive_author as fixtures


NOW = datetime(2026,12,5,21,tzinfo=timezone.utc)
ID = "reel:editorial-camara-2660560"


def fixture(i):
    f=fixtures.AdaptiveAuthorTests()
    f.setUp()
    plan=ed.build(aa.dossier(f.raw,f.docs,f.now),f.now)
    plan["version"]=str(i)*14
    readiness={**bindings(plan),"status":STATUS,"render_allowed":False,"publish_allowed":False}
    buf=BytesIO()
    with ZipFile(buf,"w") as zf:
        for name,value in (("plan",plan),("editorial_readiness",readiness)):
            zf.writestr(name+".json",json.dumps(value))
        for name in ("script","caption"):
            zf.writestr(name+".txt",plan[name])
    raw=buf.getvalue()
    run={"id":i,"created_at":(NOW-timedelta(hours=3-i)).isoformat(),"head_branch":"main",
         "event":"schedule","status":"completed","conclusion":"success","path":".github/workflows/reel-factory.yml",
         "head_repository":{"full_name":REPO},"head_sha":"a"*40}
    artifact={"id":100+i,"name":ARTIFACT,"expired":False,"digest":"sha256:"+sha256(raw).hexdigest(),
              "size_in_bytes":len(raw),"workflow_run":{"id":i,"head_sha":run["head_sha"]}}
    return run,artifact,raw


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.first,self.a,self.x=fixture(1)
        self.second,self.b,self.y=fixture(2)
        self.art={1:[self.a],2:[self.b]}
        self.data={101:self.x,102:self.y}
    def get(self, excluded=(), current_id=99, docket=None):
        return pending([self.second,self.first],self.art.__getitem__,self.data.__getitem__,[],
                       docket if docket is not None else {"rejected":[]},excluded,NOW,current_id)
    def test_uses_first_and_never_authorizes_render(self):
        row=self.get()
        self.assertEqual((row["id"],row["version"],row["run_id"],row["artifact_id"]),(ID,"1"*14,1,101))
        self.assertIs(row["publish_allowed"],False)
        self.assertIs(row["render_allowed"],False)
    def test_current_and_published(self):
        self.assertEqual(self.get(current_id=1)["artifact_id"],102)
        self.assertIsNone(self.get(excluded={ID}))
    def test_cannot_reopen_discarded_version_with_duplicate_today(self):
        self.assertIsNone(self.get(docket={"rejected":[{"run_id":1}]}))
    def test_mismatched_archive_hash_rejected(self):
        with self.assertRaisesRegex(ValueError,"unverified"):
            draft_bytes(self.x+b"changed",self.a["digest"])
    def test_mismatched_archive_origin_rejected(self):
        self.a["workflow_run"]["head_sha"]="b"*40
        with self.assertRaisesRegex(ValueError,"originating run"):
            self.get()
    def test_foreign_source_run_never_downloaded(self):
        self.first["head_repository"]["full_name"]="other/Fatovia"
        with self.assertRaisesRegex(ValueError,"untrusted"):
            self.get()
