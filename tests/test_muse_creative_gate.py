import json
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from fatovia import muse_release as release
from fatovia.engine import TZ

class MuseCreativeGate(unittest.TestCase):
    def setUp(self):
        self.row=dict(format='reel',day='2026-12-24',slug='Example')
        self.d=dict(manifest_sha256='a'*64)
        self.m=dict(media=['b'*64])
        self.now=datetime(2026,12,24,9,tzinfo=TZ)
        self.r=dict(schema=1,reviewer='Muse',scope='complete_mp4',decision='ready',
                    manifest_sha256='a'*64,video_sha256='b'*64,
                    observations='Full video visual arc was evaluated with specific useful feedback.',
                    material_blockers=[],checked_at='2026-12-24T08:30:00-03:00')
    def test_wait_missing(self):
        with patch.object(Path,'read_bytes',side_effect=FileNotFoundError):
            with self.assertRaisesRegex(ValueError,'awaiting Muse'):release.creative_review(self.row,self.d,self.m,self.now)
    def test_exact_complete_critique(self):
        with patch.object(Path,'read_bytes',return_value=json.dumps(self.r).encode()):
            release.creative_review(self.row,self.d,self.m,self.now)
    def test_reject_wrong_version_scope_or_material_block(self):
        for field,value in [('scope','script'),('manifest_sha256','c'*64),('video_sha256','d'*64),
                            ('material_blockers',['visual flaw']),('decision','revise'),('reviewer','producer'),
                            ('checked_at','2026-12-24T10:00:00-03:00')]:
            with self.subTest(field=field),patch.object(Path,'read_bytes',return_value=json.dumps(dict(self.r,**{field:value})).encode()):
                with self.assertRaises(ValueError):release.creative_review(self.row,self.d,self.m,self.now)
    def test_carousel_and_historical_approval_unchanged(self):
        with patch.object(Path,'read_bytes',side_effect=AssertionError('do not reopen')):
            release.creative_review(dict(self.row,format='carousel'),self.d,self.m,self.now)
            release.creative_review(dict(self.row,day='2026-12-23'),self.d,self.m,self.now)
