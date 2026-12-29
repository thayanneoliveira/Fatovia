import json
import unittest
from pathlib import Path

from PIL import ImageChops
from production.politizei.hybrid2d import make_scene
from production.politizei.scene_monocular_15597 import official_sign

PLAN = Path('production/politizei/scenes/2026-12-29/simbolo-visao-monocular.json')


class MonocularSceneTest(unittest.TestCase):
    def test_official_image_present_unchanged_and_clear_of_caption(self):
        scene = make_scene(json.loads(PLAN.read_bytes()))
        frame = scene(9, 'placa', 4.78)
        sign = official_sign(420)
        crop = frame.crop((554, 620, 554 + sign.width, 620 + sign.height))
        self.assertIsNone(ImageChops.difference(crop, sign).getbbox())
        self.assertLess(620 + sign.height, 970)
        self.assertEqual(frame.size, (1080, 1920))

    def test_adult_moves_and_mid_story_cuts_change_layout(self):
        plan = json.loads(PLAN.read_bytes())
        self.assertEqual([s[0] for s in plan['scenes']], [0, 12, 44, 60, 92])
        scene = make_scene(plan)
        self.assertIsNotNone(ImageChops.difference(scene(.5, 'fila', .5), scene(2, 'fila', 2)).getbbox())
        self.assertIsNotNone(ImageChops.difference(scene(15, 'placa', 10.78), scene(16, 'contexto', .24)).getbbox())

    def test_episode_hash_cannot_be_reused(self):
        plan = json.loads(PLAN.read_bytes())
        plan['script_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'reviewed episode'):
            make_scene(plan)
