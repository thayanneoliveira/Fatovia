import unittest
from datetime import datetime
from unittest.mock import patch
from fatovia import muse_release as release,publisher
from fatovia.engine import TZ

class TestMuseDelivery(unittest.TestCase):
    def test_relevance(self):
        self.assertFalse(publisher.sensitive_caption('Criar canal de denúncia acessível ao trabalhador.'))
        self.assertTrue(publisher.sensitive_caption('Uma denúncia. Criar canal de denúncia acessível ao trabalhador.'))
        self.assertTrue(publisher.sensitive_caption('Denúncia contra o secretário.'))

    def test_invalid_receipt(self):
        self.assertFalse(release.valid({'muse_slug':'../../Other'},datetime.now(TZ)))

    def test_tampering(self):
        with patch.object(release,'candidate',return_value={'muse_slug':'Test','caption':'Original'}):
            self.assertFalse(release.valid({'muse_slug':'Test','caption':'Changed'},datetime.now(TZ)))

    def test_marker_cross_version(self):
        client=publisher.MetaClient({'base':'https://graph.instagram.com/v25.0'})
        with patch.object(client,'recent',return_value=[{'id':'1','caption':'ID editorial: abc/old'}]):
            with self.assertRaises(publisher.PublicationError):
                client.existing(dict(muse_slug='Example',id='abc',version='new'))

    def test_no_self_approval(self):
        row=dict(slug='Example',format='reel',day='2026-12-20',origin='source')
        decision=dict(run_id=10,decision='approved',reviewer='producer',
                      checked_at='2026-12-20T09:00:00-03:00',evidence='a'*45,
                      criteria=dict.fromkeys('facts stage caption media neutrality brand audio sync'.split(),True))
        import json
        with patch.object(release,'issue',return_value=dict(pieces=[row],source_sha256='source')),patch.object(
            release.Path,'read_bytes',side_effect=lambda:json.dumps(decision).encode()):
            def check():release.review(row['day'],row['slug'],datetime(2026,12,20,14,tzinfo=TZ))
            with self.assertRaises(ValueError):check()
            decision['reviewer']='fatovia_supervisor'
            check()
            decision['criteria']['sync']=False
            with self.assertRaises(ValueError):check()
            decision['criteria']['sync']=True
            decision['checked_at']='2026-12-19T09:00:00-03:00'
            with self.assertRaises(ValueError):check()

    def test_only_exact_pinned_reel_can_rebuild_manifest(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from fatovia.muse_package import manifest,sha
        row=dict(slug='Topic',format='reel',day='2026-12-21',
                 publish_allowed=False,problems=[],claims=['example'],
                 caption='Example editorial caption, long enough to pass the input check.')
        with TemporaryDirectory() as folder:
            f=Path(folder,'reel.mp4')
            f.write_bytes(b'old video')
            old_manifest=manifest(row,[f])
            with patch.object(Path,'exists',return_value=True),patch.object(
                    Path,'read_bytes',lambda p:json.dumps({'Topic':sha(b'new video')}).encode()
                    if p.suffix=='.json' else p.open('rb').read()):
                with self.assertRaisesRegex(ValueError,'version not authorized'):
                    manifest(row,[f])
                f.write_bytes(b'new video')
                new_manifest=manifest(row,[f])
                self.assertNotEqual(old_manifest['version'],new_manifest['version'])

    def test_new_reel_must_pass_expressive_visual_review_without_reopening_history(self):
        import json
        day='2026-12-23'
        row=dict(slug='Example',format='reel',day=day,origin='source')
        decision=dict(run_id=10,decision='approved',reviewer='fatovia_supervisor',
                      checked_at=day+'T09:00:00-03:00',evidence='a'*45,
                      criteria=dict.fromkeys('facts stage caption media neutrality brand audio sync'.split(),True))
        with patch.object(release,'issue',return_value=dict(pieces=[row],source_sha256='source')),patch.object(
            release.Path,'read_bytes',side_effect=lambda:json.dumps(decision).encode()):
            def check():return release.review(day,row['slug'],datetime(2026,12,23,14,tzinfo=TZ))
            with self.assertRaisesRegex(ValueError,'independent review'):check()
            decision['criteria'].update(visual_story=True,visual_variety=True,edge_quality=True)
            self.assertEqual(check()[0],row)
            for criterion in ('visual_story','visual_variety','edge_quality'):
                decision['criteria'][criterion]=False
                with self.assertRaisesRegex(ValueError,'independent review'):check()
                decision['criteria'][criterion]=True
        self.assertNotIn('edge_quality',release.review_criteria(dict(row,day='2026-12-21')))
        with patch.object(release.Path,'is_file',return_value=True):
            self.assertIn('edge_quality',release.review_criteria(dict(row,day='2026-12-22')))
        self.assertNotIn('edge_quality',release.review_criteria(dict(row,format='carousel')))

