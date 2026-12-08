"""FatoVia | contrato experimental de Reel. Sem rede, segredos ou publicação."""
from __future__ import annotations
import hashlib,json
from copy import deepcopy

REVISION='reel-narrative-lab-v1'
SOURCE_STATUS={'anuncio_oficial':'anuncio','projeto_legislativo':'proposta','simulacao':'proposta_simulada'}
VISUALS={'app','linha_do_tempo','fluxo','cena_cotidiana','comparacao','relogios'}
KINDS={'fato','proposta','anuncio','hipotese','simulacao','transicao','pergunta'}
ACTIONS={'fatos':'voltar_evidencia','abertura':'reparar_abertura','ritmo':'reparar_narrativa','visual':'reparar_visual','legenda':'reparar_legenda'}

AUTHOR_BRIEF="""Escreva um Reel em português brasileiro usando apenas a evidência entregue.
Até a segunda frase, alguém de fora deve entender o assunto e o que está em jogo.
Escolha livremente a ordem. Não há molde de abertura, analogia, contraponto ou fecho.
Use detalhes e situações nascidas do tema. Se houver uma virada natural, torne o contraste claro.
Fatos, propostas e anúncios precisam de referências válidas; hipótese e ficção precisam ser explícitas.
Planeje cenas com função explicativa e uma operação suportada. Não declare aprovação."""
REVIEW_BRIEF="""Julgue o efeito, não o molde. Diga o que a abertura esclarece, onde a história perde força,
o que a cena-chave torna visível e se a legenda acrescenta algo. Não puna semelhança natural.
Se usar o histórico para reprovar repetição, cite o trecho, o prejuízo e uma saída mais natural.
Cheque o status das afirmações, a atribuição, as condições e a distinção entre ficção e fato.
No caso dos relógios, identifique qual mostra a saída, qual mostra a janela e como aparece o desencontro."""
REPAIR_BRIEF="""Corrija somente o trecho indicado. A abertura pode ser ajustada como sequência.
Não mude nem suavize fonte, condições, status factual ou autorização por meio de um reparo editorial.
Se o problema envolve uma premissa factual, devolva para evidência antes de reescrever."""

def digest(x):
 return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def require(ok,msg):
 if not ok:raise ValueError(msg)

def packet(source):
 require(source.get('type') in SOURCE_STATUS,'unsupported_source_type')
 require(source.get('status')==SOURCE_STATUS[source['type']],'source_status_mismatch')
 require(isinstance(source.get('id'),str) and source['id'],'missing_source_id')
 e=source.get('evidence')
 require(isinstance(e,dict) and e and all(isinstance(k,str) and k and isinstance(v,str) and v.strip() for k,v in e.items()),'invalid_evidence')
 if source['type']=='simulacao':
  require(source.get('fictional') is True,'simulation_not_declared')
 elif source['type']=='anuncio_oficial':
  require(source.get('url','').startswith('https://www.gov.br/fazenda/'),'unrecognized_announcement_origin')
 else:
  require(source.get('url','').startswith('https://www.camara.leg.br/'),'unrecognized_legislative_origin')
 return {'revision':REVISION,'source_sha256':digest(source),'source':deepcopy(source),'publish_allowed':False}

def validate(draft,p):
 require(p.get('revision')==REVISION and p.get('publish_allowed') is False and p.get('source_sha256')==digest(p.get('source')),'invalid_source_envelope')
 require(draft.get('revision')==REVISION and draft.get('source_sha256')==p['source_sha256'],'draft_source_mismatch')
 require(draft.get('publish_allowed') is False,'publication_forbidden')
 source=p['source'];sim=source['type']=='simulacao'
 require((draft.get('fictional') is True)==sim,'fiction_boundary')
 require(draft.get('status')==source['status'],'draft_status_mismatch')
 if sim:require(draft.get('disclosure')=={'spoken':True,'on_screen':True},'missing_simulation_disclosure')
 beats=draft.get('beats')
 require(isinstance(beats,list) and len(beats)>=2,'missing_narration')
 require(len({b.get('id') for b in beats})==len(beats) and all(b.get('id') for b in beats),'beat_id_not_unique')
 require(isinstance(draft.get('caption'),str) and draft['caption'].strip(),'missing_caption')
 require(bool(draft.get('caption_refs')) and set(draft['caption_refs'])<=source['evidence'].keys(),'invalid_caption_refs')
 for b in beats:
  k=b.get('kind')
  require(k in KINDS and isinstance(b.get('text'),str) and b['text'].strip(),'invalid_beat')
  refs=b.get('refs',[])
  require(isinstance(refs,list) and set(refs)<=source['evidence'].keys(),'unknown_evidence_reference')
  require(k not in {'fato','proposta','anuncio'} or bool(refs),'fact_lacks_evidence')
  require(not(sim and k in {'fato','proposta','anuncio'}),'fiction_mislabeled_as_fact')
  v=b.get('visual',{})
  require(v.get('op') in VISUALS and isinstance(v.get('explains'),str) and v['explains'].strip(),'unsupported_or_unspecified_visual')
  if v['op']=='relogios':
   require(all(isinstance(v.get(x),int) and 0<=v[x]<1440 for x in ('trip','start','end')),'clock_values_invalid')
   if 'clock_case' in source:
    require({k:v[k] for k in ('trip','start','end')}==source['clock_case'],'clock_values_drift_from_scenario')
   require(v['start']<v['end'] and not v['start']<=v['trip']<v['end'] and v.get('relation')=='fora_da_janela','clock_mismatch_not_encoded')
 return digest(draft)

def run(source,author):
 p=packet(source)
 draft=author(deepcopy(p),AUTHOR_BRIEF)
 return p,draft,validate(draft,p)

def route(d,p,review):
 h=validate(d,p)
 require(review.get('draft_sha256')==h,'review_from_other_version')
 require(review.get('reviewer') and review['reviewer']!=d.get('author'),'self_review_forbidden')
 decision=review.get('decision')
 if decision=='approved':
  require(review.get('factual_ok') is True and review.get('opening_message') and review.get('visual_effect'),'incomplete_review')
  return 'render_privado'
 if decision=='approved_with_style_similarity':
  raise ValueError('similarity_is_observation_not_decision')
 if decision=='rejected':
  reason=review.get('reason')
  require(reason in ACTIONS and isinstance(review.get('observation'),str) and review['observation'].strip(),'unactionable_review')
  if review.get('repetition_only') is True:
   require(bool(review.get('harm')) and bool(review.get('more_natural_option')),'similarity_alone_is_not_rejection')
  require(reason=='fatos' or review.get('factual_ok') is True,'factual_review_must_route_to_evidence')
  return ACTIONS[reason]
 raise ValueError('invalid_decision')

def repair_opening(d,p,review,rewrite):
 require(route(d,p,review)=='reparar_abertura','opening_repair_not_authorized')
 targets=review.get('opening_targets',[])
 require(isinstance(targets,list) and targets and targets==[b['id'] for b in d['beats'][:len(targets)]],'repair_scope_invalid')
 require(set(rewrite)==set(targets),'repair_scope_invalid')
 out=deepcopy(d)
 for b in out['beats']:
  if b['id'] in rewrite:
   require(b['kind'] in ('transicao','pergunta','simulacao','hipotese'),'factual_rewording_requires_evidence_review')
   b['text']=rewrite[b['id']]
 require(validate(out,p)!=digest(d),'repair_did_not_change_draft')
 return out

