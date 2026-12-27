import unittest
from unittest.mock import patch
from production.politizei import hybrid2d as h
from fatovia.muse_source_identity import official,DOCUMENTARY_ROUTES

class TestMediaAndDocumentRoutes(unittest.TestCase):
    def test_four_document_routes_only(self):
        for url in DOCUMENTARY_ROUTES:
            self.assertTrue(official(url))
            self.assertFalse(official(url+'?unverified=yes'))
        self.assertFalse(official('https://agenciabrasil.ebc.com.br/geral/noticia/example'))

    def test_age_pair_is_not_rendered_as_child(self):
        p={'visuals':{'visita':{'layout':'illustration','setting':'home','action':'wait','purpose':'visita em casa de repouso','cast':'filha_e_mae'},
                      'fim':{'layout':'illustration','setting':'home','action':'consider','purpose':'família','cast':'filha_e_mae'}}}
        scene=h.make_scene(p)
        with patch.object(h,'person',wraps=h.person) as person:
            img=scene(0,'fim',1)
            self.assertEqual(img.size,(1080,1920))
            self.assertEqual(len(person.call_args_list),2)
            self.assertTrue(person.call_args_list[1].kwargs['elder'])
            self.assertGreater(person.call_args_list[1].args[3],1)
        p['visuals']['visita']['purpose']='espera em casa'
        scene=h.make_scene(p)
        with patch.object(h,'person',wraps=h.person) as person:
            scene(0,'fim',1)
            self.assertTrue(person.call_args_list[1].kwargs['child'])

    def test_five_step_diagram_keeps_caption_zone_free(self):
        spec={'layout':'steps','labels':['primeiro','segundo','terceiro','quarto','quinto'],'purpose':'uma sequência'}
        with patch.object(h,'box',wraps=h.box) as boxes:
            h.make_scene({'visuals':{'flow':spec}})(0,'flow',1)
            self.assertLess(max(c.args[1][3] for c in boxes.call_args_list),1245)

if __name__=='__main__':unittest.main()
