from datetime import date
import unittest
from unittest.mock import patch,Mock
from fatovia.muse_edition import load_day
from fatovia.muse_package import issue,sha
from fatovia import publisher as pub
from pathlib import Path
import json

class DirectionTest(unittest.TestCase):
    def test_timing_note_is_not_spoken(self):
        reel=load_day(date(2026,12,21))['pieces'][0]
        self.assertNotIn('duração estimada',reel['script'])
        self.assertIn('calendário',reel['direction'])
        self.assertEqual(reel['opening'],'O imposto novo ia começar dia 1º. E agora?')

    def test_delivery_direction(self):
        reel=issue('2026-12-21')['pieces'][0]
        plan=json.loads(Path('production/politizei/scenes/2026-12-21.json').read_bytes())
        self.assertEqual(plan['script_sha256'],sha(reel['script'].encode()))
        self.assertTrue(reel['script'].endswith('?'))
        self.assertEqual(plan['scenes'][0][1],'opening')
        idx=next(i for i,kind,_ in plan['scenes'] if kind=='flip')
        self.assertIn('propôs um acordo',' '.join(reel['script'].split()[:idx]))
        self.assertNotIn('—',reel['caption'])

    def test_reel_uses_hook_as_thumbnail(self):
        from fatovia.engine import TZ
        from datetime import datetime
        item=dict(muse_slug='Test',format='reel',video_path='docs/media/reels/test.mp4',
                  caption='fixture',id='reel:test',version='1234567890abcd')
        tx=dict(status='checkpointed',protocol=2,id=item['id'],version=item['version'])
        state=dict(muse_pending=[item],publishing=tx)
        client=Mock()
        client.existing.return_value=None
        client.create.return_value='sandbox-container'
        with patch.object(pub,'save'),patch.object(pub.mf,'allowed',return_value=True),patch.object(
            pub.mf,'reel_qualified',return_value=True),patch.object(pub.mf,'verify_reel_hosted',return_value=True),patch.object(
            pub.muse,'source_ok',return_value=True):
            result=pub.stage_delivery(state,datetime(2026,12,21,14,12,tzinfo=TZ),
                                      dict(enabled=True,token='local',ig_id='1'),client)
            self.assertEqual(result['action'],'staged')
            self.assertEqual(client.create.call_args.args[0]['thumb_offset'],0)
            client.publish.assert_not_called()

class SceneTest(unittest.TestCase):
    def test_scene_is_bound_to_edition(self):
        from production.politizei import vertical
        with patch.object(vertical,'import_module') as load:
            vertical.scene_provider('2026-12-21',dict(renderer='market-3d'))
            load.assert_called_once_with('market')
            load.reset_mock()
            vertical.scene_provider('2026-12-22',dict(renderer='edition-3d'))
            load.assert_called_once_with('scene_2026_12_22')
            with self.assertRaises(ValueError):
                vertical.scene_provider('2026-12-22',{})
            with self.assertRaises(ValueError):
                vertical.scene_provider('2026-12-22',dict(renderer='../market'))

    def test_do_not_show_future_words(self):
        from production.politizei.vertical import spoken_at
        words=[dict(text='E',start=4.2),dict(text='agora?',start=4.8)]
        self.assertEqual(spoken_at(words,4.19),'')
        self.assertEqual(spoken_at(words,4.79),'E')
        self.assertEqual(spoken_at(words,4.8),'E agora?')
