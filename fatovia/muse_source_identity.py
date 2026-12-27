"""Shared admission of official documentary source identities.

Admission is not proof: auditors must retrieve and validate exact assertions.
State portals are admitted only for verified routes, not arbitrary subdomains.
"""
from urllib.parse import urlparse

HOSTS = {"www.camara.leg.br", "www12.senado.leg.br", "www25.senado.leg.br",
         "www.gov.br", "noticias.stf.jus.br", "www.planalto.gov.br",
         "www.agenciabrasilia.df.gov.br", "www.congressonacional.leg.br"}
STATE_ROUTES = frozenset({
    "https://portal.rr.gov.br/detran-rr-orienta-condutores-sobre-prazo-para-renovacao-simplificada-da-cnh/",
    "https://vigilanciasanitaria.saude.sc.gov.br/index.php/regimento-interno.html?view=category&download=782:resolucao-rdc-no-502-de-27-de-maio-de-2021&id=50:ilpi",
})

def official(url):
    if not isinstance(url,str) or not 0 < len(url) <= 2000 or any(ord(c)<32 for c in url):
        return False
    try:
        u=urlparse(url)
        host=u.hostname or ""
        if u.scheme!="https" or u.netloc!=host or not u.path.startswith("/") or u.fragment:
            return False
        return (url in STATE_ROUTES or host in HOSTS or
            (host=="agenciadenoticias.ibge.gov.br" and u.path.startswith("/agencia-noticias/")) or
            (host=="agenciagov.ebc.com.br" and u.path.startswith("/noticias/")) or
            (host=="www.ipea.gov.br" and u.path=="/portal/publicacao-item"))
    except ValueError:
        return False
