"""Bounded first-party legislative evidence for the carousel author."""
from hashlib import sha256
from io import BytesIO
import json
import re
from urllib.parse import urlsplit, parse_qs

import requests

DOMAIN = "www.camara.leg.br"
API_ROOT = "https://dadosabertos.camara.leg.br/api/v2/proposicoes/"
MAX_PDF = 3_000_000
MAX_TEXT = 15_000
MAX_PAGES = 28
CHUNK_SIZE = 700
REVISION = "camara-operative-text-v1"
ART = re.compile(r"(?im)^[ \t]*Art(?:igo)?\.[ \t]*\d+")
END = re.compile(r"(?im)^\s*J\s*U\s*S\s*T\s*I\s*F\s*I\s*C\s*A(?:\s*[ÇC]\s*[ÃA]\s*O|\s*T\s*I\s*V\s*A)\s*$")


class SourceUnavailable(ValueError):
    pass


def digest(row):
    return sha256(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def verified_pdf_url(url):
    p = urlsplit(url)
    q = parse_qs(p.query, strict_parsing=True)
    if (p.scheme != "https" or p.netloc != DOMAIN or p.fragment
        or p.path.lower() != "/proposicoesweb/prop_mostrarintegra"
        or set(q) != {"codteor"} or len(q["codteor"])!=1 or not re.fullmatch(r"\d{3,12}",q["codteor"][0])):
        raise SourceUnavailable("unsupported_official_pdf_url")
    return url


def get_bytes(session, url, limit):
    with session.get(url,stream=True,timeout=(6,12),allow_redirects=False) as response:
        if response.status_code!=200:
            raise SourceUnavailable("official_document_unavailable")
        result=bytearray()
        for block in response.iter_content(16384):
            result.extend(block)
            if len(result)>limit:
                raise SourceUnavailable("official_document_exceeds_budget")
        return bytes(result)


def excerpts(text):
    start = ART.search(text)
    if not start:
        raise SourceUnavailable("operative_articles_not_extractable")
    text=text[start.start():]
    end=END.search(text)
    if end:
        text=text[:end.start()]
    # Remove only the Câmara digital signature/footer, not article headings.
    text=re.sub(r"(?im)^\s*\*CD\d+\*\s*$|^\s*(?:Assinado eletronicamente|Para verificar a assinatura).*?$","",text)
    words=text.split()
    if not words or sum(map(len,words))+len(words)-1>MAX_TEXT:
        raise SourceUnavailable("operative_articles_exceed_budget")
    chunks=[]; current=[]
    for word in words:
        if len(word)>CHUNK_SIZE:
            raise SourceUnavailable("operative_articles_unreadable")
        if current and len(" ".join(current))+len(word)+1>CHUNK_SIZE:
            chunks.append(" ".join(current))
            current=current[-5:]  # keep phrases at boundaries together
            while current and len(" ".join(current))+len(word)+1>CHUNK_SIZE:
                current.pop(0)
        current.append(word)
    if current:
        chunks.append(" ".join(current))
    return chunks


def extract(pdf):
    from pypdf import PdfReader
    if not pdf.startswith(b"%PDF-"):
        raise SourceUnavailable("official_document_is_not_pdf")
    from pypdf.errors import PyPdfError
    try:
        reader=PdfReader(BytesIO(pdf),strict=False)
        if reader.is_encrypted or len(reader.pages)>MAX_PAGES:
            raise SourceUnavailable("official_document_exceeds_budget")
        pages=[page.extract_text(extraction_mode="layout") for page in reader.pages]
        if any(not text.strip() for text in pages):
            raise SourceUnavailable("official_document_requires_ocr")
        return "\n".join(pages)
    except PyPdfError as exc:
        raise SourceUnavailable("official_document_unreadable") from exc



def official_context(item, session=requests, reader=extract):
    match=re.fullmatch(r"camara:(\d{1,12})",item["id"])
    if match is None:
        raise SourceUnavailable("unsupported_document_identity")
    ident=int(match[1]); root=API_ROOT+str(ident)
    if item["source_url"]!=root:
        raise SourceUnavailable("official_document_identity_mismatch")
    try:
        live=json.loads(get_bytes(session,root,250_000))["dados"]
        if type(live["id"]) is not int or live["id"]!=ident or live["ementa"].split()!=item["summary"].split():
            raise SourceUnavailable("official_document_identity_mismatch")
        url=verified_pdf_url(live["urlInteiroTeor"])
        pdf=get_bytes(session,url,MAX_PDF)
        context={"revision":REVISION,"id":item["id"],"version":item["version"],"url":url,
                 "pdf_sha256":sha256(pdf).hexdigest(),"excerpts":excerpts(reader(pdf))}
        return {**context,"sha256":digest(context)}
    except SourceUnavailable:
        raise
    except (ValueError, KeyError, TypeError, AttributeError, requests.RequestException, OSError) as exc:
        raise SourceUnavailable("official_document_unreadable") from exc


def evidence(item, packet):
    packet=dict(packet)
    sha=packet.pop("sha256",None)
    rows=packet.get("excerpts")
    if (set(packet)!={"revision","id","version","url","pdf_sha256","excerpts"}
        or packet["revision"]!=REVISION or packet["id"]!=item["id"] or packet["version"]!=item["version"]
        or not item["id"].startswith("camara:") or not re.fullmatch(r"[0-9a-f]{64}",str(packet["pdf_sha256"]))
        or not isinstance(rows,list) or not 1<=len(rows)<=55
        or any(not isinstance(x,str) or len(x)>CHUNK_SIZE or len(x.strip())<8 or "\n" in x for x in rows)
        or digest(packet)!=sha):
        raise SourceUnavailable("invalid_official_document_binding")
    url=verified_pdf_url(packet["url"])
    return {f"D{i}":{"excerpt":text,"url":url,"kind":"official_operative_excerpt"} for i,text in enumerate(rows,1)}
