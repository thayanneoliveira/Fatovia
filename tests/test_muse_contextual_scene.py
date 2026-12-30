import unittest
from unittest.mock import patch
from PIL import Image,ImageDraw
from production.politizei.hybrid2d import illustration
from PIL import ImageChops
from fatovia.muse_visual_plan import compile_author_plan
from production.politizei.scene_contexts import shot

class ContextualPlanTest(unittest.TestCase):
    def draft(self,setting,purpose):
        return {'shots':[{'anchor':'A obra','visual':'a'},{'anchor':'Confira a lista','visual':'b'}],
                'visuals':{'a':{'layout':'illustration','purpose':purpose,'setting':setting,'action':'walk','cast':'moradora'},
                           'b':{'layout':'illustration','purpose':'consulta à lista','setting':'public_record','action':'consider','cast':'moradora'}}}

    def test_alternative_plan_permitted_but_street_never_invents_bus(self):
        spec=self.draft('street','obra no bairro')['visuals']['a']
        compile_author_plan(self.draft('street','obra no bairro'),'A obra precisa sair. Confira a lista.')
        with patch('production.politizei.hybrid2d.bus') as render_bus:
            illustration(ImageDraw.Draw(Image.new('RGB',(1080,1920))),spec,2)
            render_bus.assert_not_called()

    def test_distinct_real_contexts_not_same_bus(self):
        specs=[{'setting':x} for x in ('worksite','clinic','public_record')]
        ims=[shot(x,1.2) for x in specs]
        self.assertTrue(all(x.size==(1080,1920) for x in ims))
        for a,b in zip(ims,ims[1:]):
            self.assertIsNotNone(ImageChops.difference(a,b).getbbox())

    def test_unverified_official_symbol_rejected(self):
        with self.assertRaisesRegex(ValueError,'official sign required'):
            shot({'setting':'sign_detail'},1)
        with self.assertRaisesRegex(ValueError,'illustration fields'):
            compile_author_plan(self.draft('sign_detail','símbolo da lei'),'A obra precisa sair. Confira a lista.')

    def test_ordinary_office_tap_has_no_ticket_validator_or_unrequested_child(self):
        from production.politizei.hybrid2d import box
        spec={'layout':'illustration','purpose':'consulta ao orçamento','setting':'office','action':'tap','cast':'moradora'}
        with patch('production.politizei.hybrid2d.person') as draw_person, patch('production.politizei.hybrid2d.box',wraps=box) as draw_box:
            illustration(ImageDraw.Draw(Image.new('RGB',(1080,1920))),spec,2)
            self.assertEqual(draw_person.call_count,1)
            self.assertFalse(any(c.args[1]==(558,720,713,1068) for c in draw_box.call_args_list))


    def test_principal_cast_keeps_palette_across_contexts(self):
        from production.politizei import scene_contexts
        with patch.object(scene_contexts,'actor_detail') as actor:
            shot({'setting':'service_queue','cast':'moradora'},1)
            queue_palettes=[c.args[4] for c in actor.call_args_list]
            self.assertEqual(len(set(queue_palettes)),4)
            # Primary is third actor: clerk, first customer, protagonist, last customer.
            main=queue_palettes[2]
            actor.reset_mock()
            shot({'setting':'clinic','cast':'moradora'},1)
            self.assertEqual(actor.call_args.args[4],main)
