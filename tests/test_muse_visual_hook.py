import importlib.util
from pathlib import Path
import unittest

@unittest.skipUnless(Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf').is_file(),'requires render font')
class ReelHookLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('politizei_vertical_hook',Path(__file__).resolve().parents[1]/'production/politizei/vertical.py')
        cls.v=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.v)
    def test_full_long_hook_remains_readable(self):
        text='Uma criança vítima de violência sexual chega ao hospital. Quem decide como ela é atendida?'
        lines,z=self.v.fit_hook(text)
        self.assertEqual(' '.join(lines),text)
        self.assertGreaterEqual(z,48)
        self.assertLessEqual(len(lines),4)
        self.assertLessEqual(max(self.v.font(z).getlength(l) for l in lines),838)
        self.assertLessEqual(263+50+len(lines)*(z+12),660)
    def test_short_hook_keeps_existing_size(self):
        self.assertEqual(self.v.fit_hook('Seu filho pode estar desabafando com um robô')[1],66)
    def test_impossible_token_is_not_cut(self):
        with self.assertRaisesRegex(ValueError,'safe readable cover area'):
            self.v.fit_hook('X'*400)
