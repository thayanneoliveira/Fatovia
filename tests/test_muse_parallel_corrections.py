import hashlib,json,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
from fatovia import muse_mail as m
from fatovia.muse_prepare import unchanged_origin

class ParallelCorrection(unittest.TestCase):
    def test_merge_different_piece_only_and_reject_stale_same_piece(self):
        day='2026-12-27'
        original=b'Context\n## Reel - A\nold A\n\n## Carrossel - B\nold B\n\n## Carrossel - C\nold C\n'
        current=original.replace(b'old A',b'new A')
        incoming=original.replace(b'old B',b'new B')
        expected=current.replace(b'old B',b'new B')
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            def write(rel,data):
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            intake=Path('intake/politizei',day+'.md')
            write(intake,current)
            issue={'source_sha256':m.sha(current),'pieces':[{'slug':x.lower(),'name':fmt+' - '+x} for x,fmt in [('A','Reel'),('B','Carrossel'),('C','Carrossel')]]}
            write(Path('production/politizei/issues',day+'.json'),json.dumps(issue).encode())
            a={'schema_version':1,'tipo':'correcao','state':'applied','transport':'pull','edicao':day,'slug':'a',
               'idempotency_key':'a-only','origem_sha256':m.sha(original),'result_sha256':m.sha(current),'conteudo_sha256':m.sha(current),'manifesto_reprovado_sha256':'a'*64}
            write(Path('data/muse_feedback',day,'mail-'+m.sha(a['idempotency_key'].encode())+'.json'),json.dumps(a).encode())
            row={'schema_version':1,'tipo':'correcao','edicao':day,'slug':'b','idempotency_key':'b-only','origem_sha256':m.sha(original),'manifesto_reprovado_sha256':'b'*64,'conteudo_sha256':m.sha(incoming)}
            def plan(raw,r=row):return m.plan_payload(r,raw,date.fromisoformat(day),root,{'transport':'pull'})
            with patch.object(m,'validate_edition'),patch.object(m,'permits_correction',return_value=True):
                writes=plan(incoming);self.assertEqual(writes[intake],expected)
                other=next(k for k in writes if k!=intake)
                receipt=json.loads(writes[other]);self.assertEqual(receipt['applied_to_sha256'],m.sha(current))
                self.assertEqual(receipt['origem_sha256'],m.sha(original))
                with self.assertRaises(m.Rejected):plan(incoming.replace(b'old C',b'changed C'))
                with self.assertRaises(m.Rejected):plan(incoming,dict(row,slug='a',idempotency_key='wrong-target'))
                for k,v in writes.items():write(k,v)
                self.assertEqual(plan(incoming),{})
                self.assertTrue(unchanged_origin(root,day,'c',m.sha(original),m.sha(expected)))
                self.assertFalse(unchanged_origin(root,day,'a',m.sha(original),m.sha(expected)))

if __name__=='__main__':unittest.main()
