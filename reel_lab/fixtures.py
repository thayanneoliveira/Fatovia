from reel_lab import REVISION
CASES={
 'lci':(
 {'id':'lci-lca-anuncio','type':'anuncio_oficial','status':'anuncio','url':'https://www.gov.br/fazenda/pt-br/assuntos/noticias/2026/dezembro/nova-etapa-de-plano-fiscal-equilibra-contas-e-amplia-investimentos-sem-cortar-direitos','evidence':{'A1':'A Fazenda anunciou a intenção de editar decreto de IOF para novas operações de LCI e LCA.'}},
 [('ab','hipotese','Sua LCI venceu e o banco oferece reaplicar.','app',[]),('mec','anuncio','A Fazenda quer cobrar IOF nessa nova aplicação, por decreto.','fluxo',['A1']),('fim','pergunta','Quanto do incentivo chega a quem precisa de crédito?','comparacao',[])], 'O anúncio mira novas operações.'),
 'merenda':(
 {'id':'pl-6082-2026','type':'projeto_legislativo','status':'proposta','url':'https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=3209336','evidence':{'D1':'O PL prevê continuidade da alimentação escolar quando aulas são suspensas no contexto de estado de emergência por episódio crítico de poluição.'}},
 [('ab','hipotese','Chega um aviso: a fumaça suspendeu as aulas.','cena_cotidiana',[]),('mec','proposta','O projeto quer que a merenda continue mesmo nesse dia.','fluxo',['D1']),('fim','transicao','A proposta não é lei.','cena_cotidiana',[])], 'O PL trata de emergência por poluição do ar.'),
 'tarifa':(
 {'id':'tarifa-ana-lab','type':'simulacao','status':'proposta_simulada','fictional':True,'clock_case':{'trip':420,'start':600,'end':960},'evidence':{'S1':'Cenário fictício: Ana viaja às 07h; a proposta simulada estabelece desconto das 10h às 16h.'}},
 [('ab','simulacao','Nesta simulação, Ana pega o ônibus às sete para trabalhar. A proposta fictícia só daria desconto a partir das dez.','cena_cotidiana',['S1']),('mec','simulacao','Na proposta simulada, sete da manhã fica fora da janela de dez às dezesseis.','relogios',['S1']),('fim','pergunta','Quem conseguiu viajar no horário do desconto? E quem ficou de fora?','comparacao',[])], 'Simulação: o horário em que Ana viaja fica fora da janela proposta.')}
def author(case):
 def replay(packet,brief):
  source,rows,caption=CASES[case]
  assert packet['source']==source and 'segunda frase' in brief
  beats=[{'id':i,'kind':k,'text':t,'refs':r,'visual':{'op':v,'explains':t}} for i,k,t,v,r in rows]
  for b in beats:
   if b['visual']['op']=='relogios':
    b['visual'].update(trip=420,start=600,end=960,relation='fora_da_janela',explains='A marca de 07h fica fora da faixa 10h–16h.')
  return {'revision':REVISION,'source_sha256':packet['source_sha256'],'author':'fixture_replay','status':source['status'],'fictional':source['type']=='simulacao','disclosure':{'spoken':True,'on_screen':True} if source['type']=='simulacao' else {},'beats':beats,'caption':caption,'caption_refs':list(source['evidence']),'publish_allowed':False}
 return replay
