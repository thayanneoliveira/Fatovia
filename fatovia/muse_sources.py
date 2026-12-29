"""Check approved claim excerpts against official text again at delivery."""
from html import unescape
from urllib.parse import urlparse
import re,sys
import requests
from .muse_package import issue
from .muse_document_text import normalize_layout

def normalize(text):
    return normalize_layout(text).casefold()

from .muse_source_identity import official

# Exact official alternatives independently checked in the 24/12 runner probe.
# A documentary copy preserves the source identity; an operational explanation
# covers only the specified purpose, never an unrelated act or a private mirror.
# Do not expand the accepted input-origin list merely for these exact routes.
OFFICIAL_ROUTES = {
    # Câmara original; preserve rural scope and the budget condition, not a generic MEI rule.
    "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp238.htm": (
        "https://www2.camara.leg.br/legin/fed/leicom/2026/leicomplementar-238-21-outubro-2026-800071-publicacaooriginal-181678-pl.html",
        ("LEI COMPLEMENTAR Nº 238, DE 21 DE OUTUBRO DE 2026",
         "será de R$ 110.000,00 (cento e dez mil reais)",
         "R$ 9.166,67",
         "no âmbito rural que possua até 2 (dois) empregados que recebam exclusivamente 1 (um) salário mínimo ou o piso salarial da categoria profissional",
         "a ampliação dos limites de receita bruta anual prevista nesta Lei Complementar fica condicionada à consideração da respectiva renúncia de receita",
         "1º de janeiro de 2028")),
    # DOU promulgated text, not a press paraphrase or a legislative draft.
    "https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15596.htm": (
        "https://www.in.gov.br/web/dou/-/lei-n-15.596-de-23-de-dezembro-de-2026-752400073",
        ("LEI Nº 15.596, DE 23 DE DEZEMBRO DE 2026",
         "para incluir os eventos esportivos entre as áreas culturais financiadas pelo vale-cultura",
         "VII - eventos esportivos.",
         "Art. 3º Esta Lei entra em vigor na data de sua publicação")),
    # Consolidated statute for the unchanged amount, eligibility and participation rules.
    "https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12761.htm": (
        "https://www2.camara.leg.br/legin/fed/lei/2012/lei-12761-27-dezembro-2012-774874-normaatualizada-pl.html",
        ("LEI Nº 12.761, DE 27 DE DEZEMBRO DE 2012",
         "pessoal e intransferível",
         "até 5 (cinco) salários mínimos mensais",
         "atendimento à totalidade dos empregados",
         "será de R$ 50,00",
         "percentual máximo de 10%",
         "reversão do valor do vale-cultura em pecúnia",
         "poderá optar pelo não recebimento")),
    # Official Senate version of MP 1394/2026, arts. 1 and 4.
    # Exact documentary identity; not a substitute for the current Congress stage.
    'https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/mpv/mpv1394.htm': (
        'https://legis.senado.gov.br/norma/44059160/publicacao/44061634',
        ('MEDIDA PROVISÓRIA Nº 1.394, DE 25 DE SETEMBRO DE 2026',
         'Ficam proibidas, no território nacional, a exploração, a oferta, a intermediação e a publicidade de loterias de aposta de quota fixa',
         'serão extintas ao término do prazo de trinta dias')),

    # Updated official statute, same federal law. Never evidence of an incident or announcement.
    # Same updated statute in the Federal Senate's legislation repository.
    # Preserve the requested URL and require document and relevant article identity.
    'https://www.planalto.gov.br/ccivil_03/leis/2003/l10.741.htm': (
        'https://legis.senado.gov.br/norma/552617/publicacao/34620865',
        ('10.741', 'Art. 48.', 'Art. 52.', 'serão fiscalizadas pelos Conselhos da Pessoa Idosa', 'Ministério Público', 'outros previstos em lei')),
    'https://www2.camara.leg.br/legin/fed/lei/2003/lei-10741-1-outubro-2003-497511-normaatualizada-pl.html': (
        'https://legis.senado.gov.br/norma/552617/publicacao/34620865',
        ('10.741', 'Art. 48.', 'Art. 52.', 'serão fiscalizadas pelos Conselhos da Pessoa Idosa', 'Ministério Público', 'outros previstos em lei')),

    # Agência Gov, with information from Planalto, reproduces the 23/12
    # announced cabinet names. This does not establish an enacted ministry,
    # the fire, or any declaration made on a different date.
    'https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/noticias/2026/12/nota-a-imprensa-4': (
        'https://agenciagov.ebc.com.br/noticias/202612/lula-confirma-rui-costa-como-ministro-de-minas-e-energia',
        ('23/12', 'Ministério dos Direitos e Proteção à Pessoa Idosa', 'Benedita da Silva',
         'Camilo Santana', 'Rui Costa', 'Reginaldo Lopes', 'Jack Rocha')),

    # Complete presidential address reproduced by Agência Gov, not a summary.
    'https://www.gov.br/planalto/pt-br/acompanhe-o-planalto/noticias/2026/12/pronunciamento-do-presidente-lula-por-ocasiao-do-natal': (
        'https://agenciagov.ebc.com.br/noticias/202612/pronunciamento-presidente-lula-natal-2026',
        ('24/12/2026', 'Leia a íntegra do pronunciamento do presidente Lula',
         'Sei que o custo de vida ainda está alto', 'com a criação do Ministério da Segurança Pública')),
    # Exact alternatives for Conanda. The Câmara DVT is a documented
    # opposing position, not the MDHC statement; the RIC contains the
    # authenticated copy of Resolution 258. Health Ministry guidance
    # corroborates the ADPF 54 legal outcome, not the judgment itself.
    'https://www.gov.br/mdh/pt-br/assuntos/noticias/2025/novembro/nota-sobre-projeto-legislativo-que-suspende-diretrizes-do-conanda': (
        'https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=3042019&filename=Tramitacao-DVT+4+%3D%3E+PDL+3%2F2025',
        ('retrocesso na proteção','dificulta o acesso ao atendimento previsto na legislação vigente')),
    'https://www.gov.br/participamaisbrasil/blob/baixar/62190': (
        'https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=3106337&filename=Tramitacao-RIC+7623%2F2025',
        ('sem a imposição de barreiras sem previsão legal','escuta especializada','sigilo')),
    'https://noticias.stf.jus.br/postsnoticias/gestantes-de-anencefalos-tem-direito-de-interromper-gravidez/': (
        'https://www.gov.br/saude/pt-br/assuntos/saude-de-a-a-z/s/saude-da-mulher/saude-sexual-e-reprodutiva/interrupcao-gestacional-prevista-em-lei',
        ('ADPF 54','anencefalia fetal','Código Penal')),
    'https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15371.htm': (
        'https://legis.senado.gov.br/norma/42975603/publicacao/42998279',
        ('10 (dez) dias, a partir de 1º de janeiro de 2027',
         '15 (quinze) dias, a partir de 1º de janeiro de 2028',
         'só será efetivada caso a meta apurada',
         'Cabe à empresa pagar o salário-paternidade',
         'inclusive o empregado doméstico',
         'antecedência mínima de 30 (trinta) dias',
         'No caso de parto antecipado, o afastamento será imediato')),
    # Same decree, original-publication transcription by the Câmara.
    # Validated in the runner against all relevant text anchors before promotion.
    'https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/decreto/d13213.htm': (
        'https://www2.camara.leg.br/legin/fed/decret/2026/decreto-13213-23-dezembro-2026-800576-publicacaooriginal-182655-pe.html',
        ("13.213, de 23 de dezembro de 2026",
         "Art. 103-A.",
         "Art. 103-B.",
         "Art. 103-F.",
         "Art. 103-H.",
         "Art. 103-I.",
         "Art. 103-J.",
         "Art. 103-K.",
         "Art. 103-M.",
         "1º de janeiro de 2027",
         "duração prevista no inciso III",
         "empregado do MEI e ao empregado doméstico",
         "empregado intermitente será pago diretamente",
         "empregado com jornada parcial",
         "a percepção do salário-paternidade está condicionada ao afastamento",
         "salário-paternidade do segurado trabalhador avulso, pago diretamente",
         "salário-paternidade para o segurado empregado consistirá em renda mensal",
         "pagamento do salário-paternidade é condicionado à apresentação",
         "salário-paternidade, observado o disposto nos art. 35")),
    'https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm': (
        'https://www2.camara.leg.br/legin/fed/consti/1988/constituicao-1988-5-outubro-1988-322142-normaatualizada-pl.html',
        ('A convocação extraordinária do Congresso Nacional far-se-á',
         'Havendo medidas provisórias em vigor na data de convocação extraordinária',
         'suspendendo-se durante os períodos de recesso do Congresso Nacional')),
    'https://www.gov.br/secom/pt-br/acompanhe-a-secom/noticias/2026/01/perguntas-e-respostas-sobre-o-programa-gas-do-povo?faixa=12': (
        'https://www.gov.br/mds/pt-br/noticias-e-conteudos/Noticias/2026/gas-do-povo-familias-podem-consultar-a-situacao-do-vale-a-partir-desta-quinta-feira-10-09',
        ('Meu Social', 'vale', 'revendas credenciadas')),
}

def official_retrieval_url(url):
    return OFFICIAL_ROUTES.get(url, (url, ()))[0]

def route_evidence_valid(url, text):
    return all(normalize(marker) in normalize(text)
               for marker in OFFICIAL_ROUTES.get(url, (url, ()))[1])

def live(row):
    url=row['source']
    if not official(url):
        return False
    session=requests.Session()
    from urllib3.util.retry import Retry
    session.mount('https://',requests.adapters.HTTPAdapter(max_retries=Retry(
        total=2,connect=2,read=1,backoff_factor=1,status_forcelist=(502,503,504))))
    source=official_retrieval_url(url)
    response=session.get(source,timeout=(8,20))
    response.raise_for_status()
    if urlparse(response.url).netloc!=urlparse(source).netloc or not response.url.startswith('https://'):
        return False
    body=response.content.decode('utf-8',errors='replace')
    text=normalize(unescape(re.sub('<[^>]*>', ' ' if source!=url else '',body)))
    if source!=url:
        print(row['slug'],'retrieved_from',source, file=sys.stderr)
    if not route_evidence_valid(url,text):
        return False
    misses=[i for i,(_,excerpt) in enumerate(row['claims']) if not excerpt.strip() or normalize(excerpt) not in text]
    print(row['slug'],'missing excerpts',misses,file=sys.stderr)
    return bool(row['claims']) and not misses

if __name__=='__main__':
    failed=[]
    for row in issue(sys.argv[1])['pieces']:
        try:
            if not live(row):failed.append(row['slug'])
        except requests.RequestException as exc:
            print(row['slug'],type(exc).__name__,getattr(exc.response,'status_code',None))
            failed.append(row['slug'])
    if failed:sys.exit('Unavailable: '+str(failed))
