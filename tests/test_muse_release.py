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
