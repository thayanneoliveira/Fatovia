import json,unittest,tempfile
from pathlib import Path
from fatovia.muse_visual_plan import compile_author_plan
from fatovia.muse_prepare import prepare,issue_for
from test_muse_prepare import D,edition,piece,meta
from test_muse_hybrid_2d import plan_for

class HybridIntake(unittest.TestCase):
    def test_compile_anchor_and_write_without_manual_day_module(self):
        script='Uma história clara. Outra ideia concreta.'
        plan=plan_for(script)
        draft={'shots':[{'anchor':'Uma história','visual':'explain'},{'anchor':'Outra ideia','visual':'action'}],'visuals':plan['visuals']}
        p=compile_author_plan(draft,script);self.assertEqual(p['scenes'],[[0,'explain',''],[3,'action','']])
        with tempfile.TemporaryDirectory() as d:
            raw=edition(piece(1,dict(meta('a'),visual_plan=draft),reel=True)).replace(b'Uma hist\xc3\xb3ria clara.',script.encode())
            root=Path(d);file=root/'intake/politizei'/f'{D}.md';file.parent.mkdir(parents=True);file.write_bytes(raw)
            self.assertEqual(prepare(root,D)['ready'],['a'])
            scene=root/'production/politizei/scenes'/f'{D}.json'
            self.assertEqual(json.loads(scene.read_text()),p)
            self.assertEqual(prepare(root,D)['status'],'preserved_existing_issue')
    def test_bad_anchor_blocks_only_reel(self):
        plan=plan_for('Uma história clara.');draft={'shots':[{'anchor':'não existe','visual':'explain'},{'anchor':'história clara.','visual':'action'}],'visuals':plan['visuals']}
        result=issue_for(edition(piece(1,dict(meta('a'),visual_plan=draft),reel=True),piece(2,meta('b'))),D,'.')['pieces']
        self.assertIn('plano_visual_pendente_produtor',result[0]['problems'])
        self.assertFalse(result[1]['problems'])
