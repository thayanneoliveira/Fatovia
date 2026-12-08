import unittest
from copy import deepcopy
import reel_lab as lab
from fixtures import CASES,author
class Lab(unittest.TestCase):
 def setUp(self):
  self.p,self.d,h=lab.run(CASES['tarifa'][0],author('tarifa'))
  self.rev=dict(reviewer='fixture_review',draft_sha256=h,decision='approved',factual_ok=True,opening_message='Horário em que Ana precisa sair precede o desconto fictício.',visual_effect='07h aparece fora da faixa 10h–16h.')
 def rejected(self,reason,**extra): return dict(self.rev,decision='rejected',reason=reason,observation='Trecho específico a reparar.',**extra)
 def test_01_lci_admitted_as_announcement(self):
  p,d,h=lab.run(CASES['lci'][0],author('lci'))
  self.assertEqual(d['status'],'anuncio')
 def test_02_excerpt_does_not_require_question(self):
  p,d,h=lab.run(CASES['merenda'][0],author('merenda'))
  self.assertFalse(d['beats'][-1]['text'].endswith('?'))
 def test_03_simulation_admitted(self):
  self.assertEqual(lab.validate(self.d,self.p),self.rev['draft_sha256'])
 def test_04_announcement_is_not_enacted(self):
  p,d,h=lab.run(CASES['lci'][0],author('lci'));d['status']='vigente'
  with self.assertRaisesRegex(ValueError,'draft_status_mismatch'):lab.validate(d,p)
 def test_05_fiction_requires_screen_and_voice(self):
  self.d['disclosure']['on_screen']=False
  with self.assertRaisesRegex(ValueError,'missing_simulation_disclosure'):lab.validate(self.d,self.p)
 def test_06_fiction_is_not_fact(self):
  self.d['beats'][0]['kind']='fato'
  with self.assertRaisesRegex(ValueError,'fiction_mislabeled_as_fact'):lab.validate(self.d,self.p)
 def test_07_decorative_clocks_not_accepted(self):
  self.d['beats'][1]['visual'].pop('relation')
  with self.assertRaisesRegex(ValueError,'clock_mismatch_not_encoded'):lab.validate(self.d,self.p)
 def test_08_wrong_interval_not_accepted(self):
  self.d['beats'][1]['visual']['trip']=360
  with self.assertRaisesRegex(ValueError,'clock_values_drift_from_scenario'):lab.validate(self.d,self.p)
 def test_09_approval_routes_only_to_private_render(self):
  self.assertEqual(lab.route(self.d,self.p,self.rev),'render_privado')
 def test_10_reject_factual_routes_to_evidence(self):
  r=self.rejected('fatos');r['factual_ok']=False
  self.assertEqual(lab.route(self.d,self.p,r),'voltar_evidencia')
 def test_11_reject_visual_does_not_research(self):
  self.assertEqual(lab.route(self.d,self.p,self.rejected('visual')),'reparar_visual')
 def test_12_similarity_alone_is_not_rejection(self):
  with self.assertRaisesRegex(ValueError,'similarity_alone_is_not_rejection'):
   lab.route(self.d,self.p,self.rejected('abertura',repetition_only=True))
 def test_13_valid_style_rejection_explains_harm(self):
  r=self.rejected('abertura',repetition_only=True,harm='Não diz qual taxa muda.',more_natural_option='Abrir com os horários.')
  self.assertEqual(lab.route(self.d,self.p,r),'reparar_abertura')
 def test_14_repair_only_opening_invalidates_old_review(self):
  r=self.rejected('abertura',opening_targets=['ab'])
  edited=lab.repair_opening(self.d,self.p,r,{'ab':'No exemplo fictício, o ônibus de Ana passa três horas antes do desconto proposto.'})
  self.assertEqual(edited['beats'][1:],self.d['beats'][1:])
  self.assertEqual(edited['source_sha256'],self.d['source_sha256'])
  with self.assertRaisesRegex(ValueError,'review_from_other_version'):lab.route(edited,self.p,self.rev)
 def test_15_opening_repair_cannot_change_later_beat(self):
  r=self.rejected('abertura',opening_targets=['ab'])
  with self.assertRaisesRegex(ValueError,'repair_scope_invalid'):lab.repair_opening(self.d,self.p,r,{'ab':'novo','mec':'alterado'})
 def test_16_repair_cannot_reword_factual_claim_without_review(self):
  p,d,h=lab.run(CASES['lci'][0],author('lci'));d['beats'][0]['kind']='fato';d['beats'][0]['refs']=['A1']
  r=dict(self.rejected('abertura',opening_targets=['ab']),draft_sha256=lab.digest(d))
  with self.assertRaisesRegex(ValueError,'factual_rewording_requires_evidence_review'):lab.repair_opening(d,p,r,{'ab':'Agora o imposto está valendo.'})
 def test_17_no_self_review(self):
  self.rev['reviewer']=self.d['author']
  with self.assertRaisesRegex(ValueError,'self_review_forbidden'):lab.route(self.d,self.p,self.rev)
 def test_18_publication_forbidden(self):
  self.d['publish_allowed']=True
  with self.assertRaisesRegex(ValueError,'publication_forbidden'):lab.validate(self.d,self.p)
 def test_19_source_cannot_be_changed_after_sealing(self):
  self.p['source']['evidence']['S1']='Outro horário.'
  with self.assertRaisesRegex(ValueError,'invalid_source_envelope'):lab.validate(self.d,self.p)
 def test_20_scope_and_status_preserved(self):
  p=deepcopy(self.p);p['publish_allowed']=True
  with self.assertRaisesRegex(ValueError,'invalid_source_envelope'):lab.validate(self.d,p)
if __name__=='__main__':unittest.main()
