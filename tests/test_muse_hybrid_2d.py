import hashlib,unittest,json,tempfile
from datetime import date
from pathlib import Path
from fatovia.muse_visual_plan import validate
from fatovia.muse_prepare import issue_for,clean_punctuation
from test_muse_prepare import D,edition,piece,meta
from copy import deepcopy

def plan_for(script):
    return {'renderer':'hybrid-2d','script_sha256':hashlib.sha256(script.encode()).hexdigest(),'scenes':[[0,'explain',''],[2,'action','']], 'visuals':{'explain':{'layout':'flow','purpose':'Explain the mechanism','labels':['FONTE','DESTINO']},'action':{'layout':'illustration','purpose':'Show the human decision','setting':'office','action':'consider','cast':'adult'}}}
class HybridTests(unittest.TestCase):
    def test_bound_to_exact_script(self):
        s='Uma história clara hoje.'
        p=plan_for(s);validate(p,s)
        with self.assertRaises(ValueError):validate(p,s+'!')
    def test_reject_invalid_visuals(self):
        s='Uma história clara hoje.'
        for key,value in [('labels',['L'*49,'OK']),('layout','code'),('purpose','')]:
            p=plan_for(s);p['visuals']['explain'][key]=value
            with self.assertRaises(ValueError):validate(p,s)
    def test_no_required_ratio_or_human_template(self):
        s='Uma história clara hoje.'
        p=plan_for(s);p['visuals']['action']=dict(layout='compare',purpose='Clarify before and after',labels=['ANTES','DEPOIS'])
        validate(p,s)
    def test_prepare_accepts_hybrid_only_for_matching_bytes(self):
        raw=edition(piece(1,meta('a'),reel=True))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,'production/politizei/scenes',str(D)+'.json');p.parent.mkdir(parents=True)
            script=issue_for(raw,D,d)['pieces'][0]['script']
            p.write_text(json.dumps(plan_for(script)))
            self.assertNotIn('plano_visual_pendente_produtor',issue_for(raw,D,d)['pieces'][0]['problems'])
            p.write_text(json.dumps(plan_for(script+'x')))
            self.assertIn('plano_visual_pendente_produtor',issue_for(raw,D,d)['pieces'][0]['problems'])
    def test_real_render_two_universes(self):
        try:from production.politizei.hybrid2d import make_scene
        except ImportError:self.skipTest('Pillow not available')
        s='Uma história clara hoje.';p=plan_for(s)
        for setting,action in [('office','consider'),('bus','tap'),('park','walk')]:
            p['visuals']['action'].update(setting=setting,action=action)
            f=make_scene(validate(p,s))
            for k in ('action','explain'):
                a=f(0,k,0);b=f(2,k,2)
                self.assertEqual(a.size,(1080,1920));self.assertEqual(a.mode,'RGB')
                if k=='action' and action in ('tap','walk'):self.assertNotEqual(a.tobytes(),b.tobytes())
