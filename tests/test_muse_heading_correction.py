"""A documentary correction can change only its own truthful title."""
from datetime import date
from pathlib import Path
import copy,json,tempfile,unittest
from fatovia.muse_mail import plan_payload,sha,Rejected
from fatovia.muse_prepare import prepare
from fatovia.muse_package import manifest
from test_muse_prepare import piece,edition,meta,D

class HeadingCorrection(unittest.TestCase):
    def test_pilot_title_correction_preserves_exact_siblings_and_identity(self):
        a=piece(1,meta('a'),reel=True).replace('Uma história clara.', 'Uma história clara?')
        b=piece(2,meta('b'),reel=True).replace('Uma história clara.', 'Outra história clara?')
        c=piece(3,meta('c'));d=piece(4,meta('d'))
        raw=edition(a,b,c,d)
        revised=c.replace('Carrossel — pauta 3','Carrossel — mudança prevista').replace('Título 1','Mudança condicionada')
        candidate=edition(a,b,revised,d)
        day=str(D);rejected='a'*64
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            def write(rel,data):
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return p
            write('data/muse_learning_pilot.json',json.dumps(dict(status='active',owner_authorized=True,max_spend_brl=0,daily_caps={'reel':2,'carousel':2},start=day,end='2026-12-25')).encode())
            intake=Path('intake/politizei',day+'.md');write(intake,raw)
            prepare(root,D)
            issue=Path('production/politizei/issues',day+'.json')
            old=json.loads((root/issue).read_bytes())
            mark=Path('data/muse_reviews',day,'c.json')
            write(mark,json.dumps(dict(decision='rejected',manifest_sha256=rejected)).encode())
            def plan(payload,**change):
                row=dict(schema_version=1,tipo='correcao',edicao=day,slug='c',idempotency_key='correct-c',origem_sha256=sha(raw),manifesto_reprovado_sha256=rejected,conteudo_sha256=sha(payload))
                row.update(change)
                return plan_payload(row,payload,D,root,{'transport':'pull'})
            # Title is editable, immutable slug, format, and sibling blocks are not.
            for invalid in (edition(a,b,revised.replace('"slug": "c"','"slug": "new"'),d),
                            edition(a,b,revised.replace('Carrossel —','Reel —',1),d),
                            edition(a,b,d,revised), edition(a,b,revised,d+'unrelated'),
                            edition(a,b,revised), edition(a,b,revised,d, piece(5,meta('e')))):
                with self.assertRaises(Rejected):plan(invalid)
            with self.assertRaises(Rejected):plan(candidate,manifesto_reprovado_sha256='b'*64)
            with self.assertRaises(Rejected):plan(candidate,origem_sha256='b'*64)
            single=plan(revised.encode());self.assertEqual(single[intake],candidate)
            writes=plan(candidate);self.assertEqual(writes[intake],candidate)
            for p,data in writes.items():write(p,data)
            result=prepare(root,D);self.assertEqual(result['only_slug'],'c')
            self.assertEqual(result['ready'],['c'])
            new=json.loads((root/issue).read_bytes())
            self.assertEqual(new['pieces'][2]['name'],'Carrossel — mudança prevista')
            self.assertEqual(new['pieces'][2]['origin'],sha(candidate))
            for i in (0,1,3):self.assertEqual(old['pieces'][i],new['pieces'][i])
            files=[write(f'private/{n}.jpg',bytes([n])) for n in range(7)]
            m1=manifest(old['pieces'][2],files);m2=manifest(new['pieces'][2],files)
            self.assertEqual(m1['id'],m2['id']);self.assertNotEqual(m1['version'],m2['version'])
            self.assertEqual(plan(candidate),{})
