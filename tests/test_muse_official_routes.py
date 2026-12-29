import json
from unittest.mock import patch, MagicMock
from fatovia.muse_sources import (OFFICIAL_ROUTES, official, official_retrieval_url,
                                  route_evidence_valid, live)

def test_exact_alternatives_not_broad_allowlist():
    for origin, (target, markers) in OFFICIAL_ROUTES.items():
        assert official(origin)
        assert official_retrieval_url(origin) == target
        assert not route_evidence_valid(origin, "A page without its document")
        assert route_evidence_valid(origin, " ".join(markers))
        assert official_retrieval_url(origin + "#changed") == origin + "#changed"
    assert not official("https://legis.senado.gov.br/norma/arbitrary")
    assert not official("https://www2.camara.leg.br/arbitrary")
    assert official_retrieval_url("https://example.com") == "https://example.com"

def test_live_uses_equivalent_document_and_preserves_claim_gate():
    origin="https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15371.htm"
    target, markers=OFFICIAL_ROUTES[origin]
    row={"slug":"Peca2","source":origin,"claims":[["prazo",markers[0]]]}
    resp=MagicMock()
    resp.url=target
    resp.content=("<p>"+"</p><p>".join(markers)+"</p>").encode()
    session=MagicMock()
    session.get.return_value=resp
    with patch("fatovia.muse_sources.requests.Session",return_value=session):
        assert live(row)
        session.get.assert_called_with(target,timeout=(8,20))
        row["claims"]=[["invented","não consta"]]
        assert not live(row)
        row["claims"]=[["prazo",markers[0]]]
        resp.url="https://example.com/redirect"
        assert not live(row)
        resp.url=target
        resp.content=("<p>"+markers[0]+"</p>").encode()
        assert not live(row)

def test_new_official_source_paths_match_intake():
    from fatovia.muse_prepare import official_url
    allowed=[
        "https://agenciagov.ebc.com.br/noticias/202612/pronunciamento-presidente-lula-natal-2026",
        "https://www.ipea.gov.br/portal/publicacao-item?id=01ec7db0-465d-4f77-a8ae-18e1f85ec2ea",
    ]
    denied=["https://agenciagov.ebc.com.br@evil.example/noticias/202612/a","https://www.ipea.gov.br/redirect?id=a","https://agenciagov.ebc.com.br/admin","http://www.ipea.gov.br/portal/publicacao-item"]
    for x in allowed:assert official(x) and official_url(x)
    for x in denied:assert not official(x) and not official_url(x)


def test_source_excerpt_recovers_inline_markup_comma_without_changing_numbers():
    from fatovia.muse_sources import normalize
    rendered = 'Cadastre-se: envie um SMS para o número 40199 , informando o CEP de sua residência.'
    excerpt = 'envie um SMS para o número 40199, informando o CEP de sua residência'
    assert normalize(excerpt) in normalize(rendered)
    assert normalize(excerpt.replace('40199', '40198')) not in normalize(rendered)
    assert normalize('0 ,67%') != normalize('0,67%')
    assert normalize('O acesso não é gratuito') != normalize('O acesso é gratuito')


def test_mp_bets_route_requires_exact_identity_and_both_articles():
    origin="https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/mpv/mpv1394.htm"
    target, markers=OFFICIAL_ROUTES[origin]
    assert target=="https://legis.senado.gov.br/norma/44059160/publicacao/44061634"
    for i in range(len(markers)):
        assert not route_evidence_valid(origin, " ".join(m for j,m in enumerate(markers) if i!=j))
    assert route_evidence_valid(origin, " ".join(markers))


def test_exact_mei_route_requires_rural_scope_and_budget_condition():
    origin="https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp238.htm"
    target, markers=OFFICIAL_ROUTES[origin]
    assert "181678-pl.html" in target
    copied=" ".join(markers)
    assert route_evidence_valid(origin,copied)
    assert not route_evidence_valid(origin,copied.replace("no âmbito rural ",""))
    assert not route_evidence_valid(origin,copied.replace("fica condicionada","independe"))
    assert not official(target)  # Retrieval registration is not broad source admission.


def test_vale_cultura_publication_and_baseline_are_distinct_statutes():
    origin="https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2026/lei/l15596.htm"
    baseline="https://www.planalto.gov.br/ccivil_03/_ato2011-2014/2012/lei/l12761.htm"
    target, original=OFFICIAL_ROUTES[origin]
    baseline_target, terms=OFFICIAL_ROUTES[baseline]
    assert "752400073" in target and "774874-normaatualizada-pl.html" in baseline_target
    assert not route_evidence_valid(origin," ".join(terms))
    assert not route_evidence_valid(baseline," ".join(original))
    for marker in ("VII - eventos esportivos.", "Art. 3º Esta Lei entra em vigor na data de sua publicação"):
        assert not route_evidence_valid(origin," ".join(original).replace(marker,""))
