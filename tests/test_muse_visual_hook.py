import importlib.util
from pathlib import Path
import unittest

@unittest.skipUnless(Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf').is_file(),'requires render font')
class ReelHookLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec=importlib.util.spec_from_file_location('politizei_vertical_hook',Path(__file__).resolve().parents[1]/'production/politizei/vertical.py')
        cls.v=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.v)
    def test_structured_direction_without_redundant_prose(self):
        from test_muse_hybrid_2d import plan_for
        row={'opening':'Uma história?', 'script':'Uma história clara hoje?'}
        plan=plan_for(row['script'])
        self.v.validate_render_input(row,plan)
        self.v.validate_render_input(dict(row,direction='Descrição visual'),plan)
        with self.assertRaisesRegex(ValueError,'script mismatch'):
            self.v.validate_render_input(dict(row,script=row['script']+' Outra?'),plan)
        plan['visuals']['action']['purpose']=''
        with self.assertRaisesRegex(ValueError,'purpose'):
            self.v.validate_render_input(row,plan)
        with self.assertRaisesRegex(ValueError,'legacy visual direction'):
            self.v.validate_render_input(row,{'renderer':'edition-3d'})
        self.v.validate_render_input(dict(row,direction='Direção'),{'renderer':'edition-3d'})
        for script in ('Uma pergunta? Procure a lista.', 'Introdução. Você já viu?', 'Uma história sem pergunta.'):
            self.v.validate_render_input(dict(row,script=script),plan_for(script))
        for change in ({'opening':''},{'script':'  '}):
            with self.assertRaisesRegex(ValueError,'missing opening or script'):
                self.v.validate_render_input(dict(row,**change),plan)
        with self.assertRaisesRegex(ValueError,'closing question'):
            self.v.validate_render_input(dict(row,script='Uma pergunta? Procure a lista.',direction='Direção'),{'renderer':'edition-3d'})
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
    def test_hybrid_caption_fixed_baselines_and_only_spoken_words(self):
        words=[{'text':s,'start':i*.3} for i,s in enumerate('Quem paga a passagem de sábado e domingo'.split())]
        f1,v1=self.v.stable_caption_layout(words,0)
        f2,v2=self.v.stable_caption_layout(words,1.0)
        f3,v3=self.v.stable_caption_layout(words,100)
        self.assertEqual(f1,f2);self.assertEqual(f2,f3)
        self.assertEqual(' '.join(v1).strip(),'Quem')
        self.assertEqual(' '.join(v2).strip(),'Quem paga a passagem')
        self.assertEqual(v3,f3)
    def test_hybrid_caption_layer_replaces_clean_frame(self):
        from PIL import Image
        words=[{'text':s,'start':i*.4} for i,s in enumerate('Na noite de Natal'.split())]
        frames=[]
        for t in (0,.4,.8,1.2):
            img=Image.new('RGB',(1080,1920),'#e0e8d8')
            self.v.draw_stable_caption(img,words,t);frames.append(img)
        # Opaque panel geometry identical; only visible letters change.
        self.assertNotEqual(frames[0].tobytes(),frames[-1].tobytes())
