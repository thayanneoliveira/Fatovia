import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import os

from fatovia import muse_auditor as a
from fatovia.muse_package import manifest, sha

class ExactVisualLineageTests(TestCase):
    def test_unpublished_visual_replacement_preserves_prior_approval(self):
        with TemporaryDirectory() as td:
            cwd=Path.cwd()
            try:
                os.chdir(td)
                day='2026-12-25'; slug='test'
                row=dict(day=day,slug=slug,format='reel',caption='A sufficiently long explanatory caption, with facts and context.',script='Original script',claims=[['fact','original evidence']],publish_allowed=False,problems=[],source='https://example.com')
                origin=Path('original',slug);origin.mkdir(parents=True)
                old=origin/'reel.mp4';old.write_bytes(b'old video')
                new=Path('new.mp4');new.write_bytes(b'new video')
                raw=(json.dumps(manifest(row,[old]),ensure_ascii=False,indent=2)+'\n').encode()
                (origin/'manifest.json').write_bytes(raw)
                old_hash=sha(raw)
                marker=Path('production/politizei/rework',day+'.json');marker.parent.mkdir(parents=True)
                marker.write_text(json.dumps(dict(slug=slug,day=day,proof=123,original_manifest_sha256=old_hash,video_sha256=sha(old.read_bytes()))))
                current=Path('data/muse_reviews',day,slug+'.json');current.parent.mkdir(parents=True)
                current.write_text(json.dumps(dict(reviewer='independent_media_auditor',decision='approved',run_id=123,audit_run=456,manifest_sha256=old_hash,criteria={k:True for k in a.FACT_FIELDS})))
                def retrieve(args,**kwargs):
                    self.assertEqual(args[:6],['gh','run','download','123','-n','exact-reel'])
                    shutil.copytree(origin,Path(args[-1],slug))
                with patch.object(a,'independent',return_value=True),patch.object(a,'audio_digest',return_value='same'),patch.object(a.subprocess,'run',side_effect=retrieve):
                    prior,link=a.unchanged_visual_lineage(row,new,day)
                    self.assertEqual(link['original_audit_run'],456)
                    archived=Path('data/muse_review_history',day,slug,old_hash+'.json')
                    self.assertEqual(archived.read_bytes(),current.read_bytes())
                    for edited in (dict(row,script='New claim'),dict(row,caption=row['caption']+' extra')):
                        with self.assertRaises(ValueError):a.unchanged_visual_lineage(edited,new,day)
                    with patch.object(a,'audio_digest',side_effect=lambda f:'different' if f==new else 'same'):
                        with self.assertRaises(ValueError):a.unchanged_visual_lineage(row,new,day)
                    (origin/'manifest.json').write_bytes(raw+b' ')
                    with self.assertRaises(ValueError):a.unchanged_visual_lineage(row,new,day)
            finally:
                os.chdir(cwd)
