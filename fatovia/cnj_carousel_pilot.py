"""Document adapter for the one approved-scope CNJ experiment; no publish grants."""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ID = "cnj:res-681-2026"
TOPIC = "supersalarios-transparencia-tribunais-2026-12"
TITLE = "Resolução CNJ 681/2026"
STAGE = "Publicada no DJe/CNJ"
DATE = "2026-05-28"
SUMMARY = "Institui a obrigatoriedade da emissão de contracheque único no âmbito dos órgãos do Poder Judiciário."
NORM = "https://atos.cnj.jus.br/atos/detalhar/1349"
CONSOLIDATED = "https://atos.cnj.jus.br/atos/detalhar/2236"
PANEL = "https://www.cnj.jus.br/transparencia-cnj/remuneracao-dos-magistrados/"
DOSSIER = "d5f5c5ce246bc8c424baee63c43f23c2e4f15f33f2124357ab9fcdb7bf73ddc7"
CLAIMS = "c8a0719ccf356220cce418e106b420e399e797ad9b0ae4f1dceb9b7661844d97"
CLAIM_IDS = ("C1","C2","C3","C7")
CAPTION_CONTRACT = "cnj-pilot-context-v1"


def is_cnj(item):
    return str(item.get("id","")).startswith("cnj:")


def identity(item):
    return (
        item.get("id")==ID and item.get("topic_id")==TOPIC
        and item.get("publication_mode")=="carousel_pilot"
        and item.get("format")=="carousel"
        and item.get("source_url")==item.get("public_url")==NORM
        and item.get("source_name")=="Conselho Nacional de Justiça"
        and item.get("title")==TITLE and item.get("summary")==SUMMARY
        and item.get("stage")==STAGE and item.get("stage_date")==DATE
        and bool(re.fullmatch(r"[0-9a-f]{14}",str(item.get("version","")))))


def checked_file(path, expected):
    path=Path(path)
    if path.is_symlink() or not path.resolve(strict=True).is_relative_to(Path("data/carousel-pilot").resolve()):
        raise ValueError("cnj_source_path")
    if not path.is_file() or path.stat().st_size>128_000:
        raise ValueError("cnj_source_size")
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError("cnj_source_hash")
    return json.loads(raw)


def catalog(item):
    if not identity(item):
        raise ValueError("cnj_source_identity")
    packet=item["pilot_evidence"]
    dossier=checked_file(packet["dossier_path"],DOSSIER)
    rows=checked_file(packet["claims_path"],CLAIMS)
    if dossier["topic_id"]!=TOPIC or tuple(sorted(rows))!=CLAIM_IDS or any(rows[k]!=dossier["claims"][k] for k in CLAIM_IDS):
        raise ValueError("cnj_claim_set")
    return {k:{"excerpt":row["text"], "kind":row["state"],
               **({"url":row["url"],"section":row["citation"]} if "url" in row else {"based_on":row["based_on"]})}
            for k,row in rows.items()}


def valid(item):
    try:
        return bool(catalog(item))
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return False


class Text(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.parts=[]
        self.hidden=0
        self.feed(html)
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"): self.hidden+=1
    def handle_endtag(self,tag):
        if tag in ("script","style") and self.hidden: self.hidden-=1
    def handle_data(self,data):
        if not self.hidden: self.parts.append(data)


def normalized(s):
    return " ".join(re.findall(r"\w+",s.casefold()))


def verify(item, fetcher=None):
    if not valid(item):
        return False
    if fetcher is None:
        import requests
        def fetcher(url):
            with requests.get(url,timeout=(5,15),allow_redirects=False,stream=True,
                              headers={"User-Agent":"FatoVia-Audit/1.0","Accept":"text/html"}) as response:
                if response.status_code!=200 or "text/html" not in response.headers.get("Content-Type","").lower():
                    raise ValueError("cnj_official_source_unavailable")
                chunks=bytearray()
                for chunk in response.iter_content(65536):
                    chunks.extend(chunk)
                    if len(chunks)>4_000_000:
                        raise ValueError("cnj_response_too_large")
                return chunks.decode("utf-8")
    anchors={
        NORM:(SUMMARY, "Os valores registrados no contracheque único constituirão a fonte exclusiva",
              "verbas remuneratórias", "indenizatórias"),
        CONSOLIDATED:("vedada a divulgação de informações parciais ou fragmentadas que não correspondam ao total efetivamente pago",),
        PANEL:("página de remuneração dos magistrados no site do respectivo tribunal",),
    }
    try:
        for url,phrases in anchors.items():
            page=normalized(" ".join(Text(fetcher(url)).parts))
            if any(normalized(p) not in page for p in phrases):
                return False
            if url==NORM and (not re.search(r"\bvigente\b",page) or re.search(r"\b(?:revogada|não vigente)\b",page)):
                return False
        return True
    except Exception:
        return False
