import json,os,unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from fatovia.muse_package import manifest,sha
from fatovia.muse_auditor import unchanged_visual_lineage,MODEL

class TestVisualLineage(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.prev=os.getcwd();os.chdir(self.tmp.name)
        self.day='2026-12-22';self.row=dict(day=self.day,slug='Escala',format='reel',publish_allowed=False,problems=[],
            claims=[['part','literal source evidence']],caption='An exact caption with enough factual context for the test.',
            script='O texto original?',source='https://example.gov.br/source')
        self.old=Path('docs/media/reels/politizei-2026-12-22-Escala-old.mp4')
        self.old.parent.mkdir(parents=True);self.old.write_bytes(b'old-video')
        self.new=Path('new.mp4');self.new.write_bytes(b'new-video')
        m=manifest(self.row,[self.old]);self.oldhash=sha((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode())
        p=Path('production/politizei/rework',self.day+'.json');p.parent.mkdir(parents=True)
        p.write_text(json.dumps(dict(day=self.day,slug='Escala',original_manifest_sha256=self.oldhash)))
        self.receipt=Path('data/muse_review_history',self.day,'Escala',self.oldhash+'.json');self.receipt.parent.mkdir(parents=True)
        self.receipt.write_text(json.dumps(dict(decision='approved',manifest_sha256=self.oldhash,reviewer='independent_media_auditor',model=MODEL,audit_run=1,
            documents=[dict(url=self.row['source'],version='a'*64)],media_notes='x'*100,citations=[dict(claim='claim',quote='literal source evidence',document=0)],
            criteria=dict(facts=True,stage=True,caption=True,neutrality=True))))
    def tearDown(self):
        os.chdir(self.prev);self.tmp.cleanup()
    def test_exact_row_audio_bound(self):
        with patch('fatovia.muse_auditor.audio_digest',return_value='a'*64):
            _,link=unchanged_visual_lineage(self.row,self.new,self.day)
            self.assertEqual(link['original_manifest_sha256'],self.oldhash)
            self.assertEqual(link['audio_sha256'],'a'*64)
            for key in ('script','caption','source'):
                with self.assertRaises(ValueError):
                    unchanged_visual_lineage(dict(self.row,**{key:self.row[key]+' changed'}),self.new,self.day)
    def test_changed_audio_or_negative_receipt_refused(self):
        with patch('fatovia.muse_auditor.audio_digest',side_effect=['a'*64,'b'*64]):
            with self.assertRaisesRegex(ValueError,'audio changed'):
                unchanged_visual_lineage(self.row,self.new,self.day)
        r=json.loads(self.receipt.read_text());r['criteria']['facts']=False;self.receipt.write_text(json.dumps(r))
        with self.assertRaisesRegex(ValueError,'unqualified prior facts'):
            unchanged_visual_lineage(self.row,self.new,self.day)
