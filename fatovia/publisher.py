"""Publicador seguro para Instagram. Nunca publica sem ativação explícita.

Uso: python -m fatovia.publisher status|prepare|stage|publish_staged|reconcile
A confirmação da transação Git ocorre NO WORKFLOW, antes do primeiro POST da Meta.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import requests
from .evidence import sealed, verify_live
from .editorial_audit import approved, verify_hosted
from .pilot import allowed as pilot_allowed, window_slot
from .reel_publish_permit import ENV as ONE_OFF_ENV, matches as one_off_match
from . import multiformat as mf
from . import carousel_publish_window as cw

from .engine import TZ, MIN_PUBLICATION_GAP_HOURS, daily_limit, load, now_local, preferred_hours, save, validate_candidate

STATE_PATH = Path("data/state.json")
PAGE_ROOT = "https://thayanneoliveira.github.io/Fatovia"
TARGET_USERNAME = "fato.via"
API_HOSTS = {"graph.instagram.com", "graph.facebook.com"}
SENSITIVE_SUBJECT = re.compile(
    r"\b(?:corrupção|corrupcao|fraude eleitoral|denúncia|denuncia|acusação|acusacao|"
    r"investigação criminal|investigacao criminal|crime eleitoral)\b", re.I
)


class PublicationError(Exception):
    """Falha segura: não se deve repetir um POST automaticamente."""
    def __init__(self, message, code="publication_guard"):
        super().__init__(message)
        self.code = code


def config():
    host = (os.getenv("META_API_HOST") or "graph.instagram.com").strip().lower()
    version = (os.getenv("META_GRAPH_VERSION") or "v25.0").strip()
    if host not in API_HOSTS or not re.fullmatch(r"v\d+\.\d+", version):
        raise PublicationError("Host ou versão da API Meta não permitidos")
    return {
        "enabled": os.getenv("IG_PUBLISH_ENABLED", "").lower() == "true",
        "token": os.getenv("META_ACCESS_TOKEN", "").strip(),
        "ig_id": os.getenv("META_IG_USER_ID", "").strip(),
        "base": f"https://{host}/{version}",
    }


def qualified(item, now):
    if item.get("status") != "ready" or validate_candidate(item) or not sealed(item, now):
        return False
    try:
        published_stage = datetime.fromisoformat(item["stage_date"]).date()
        if published_stage > now.date():
            return False
    except (KeyError, ValueError):
        return False
    caption = item.get("caption", "")
    if not (50 <= len(caption) <= 2200) or "ID editorial:" not in caption:
        return False
    if SENSITIVE_SUBJECT.search(item.get("summary", "") + " " + caption):
        return False
    try:
        return len(public_urls(item)) == 7
    except PublicationError:
        return False


def public_urls(item):
    cards = item.get("cards", [])
    if not isinstance(cards, list) or len(cards) != 7:
        raise PublicationError("O carrossel precisa conter 7 cards")
    result = []
    for card in cards:
        if not isinstance(card, str):
            raise PublicationError("Caminho de card inválido")
        if not re.fullmatch(r"docs/media/[A-Za-z0-9_./-]+\.jpg", card):
            raise PublicationError("Caminho de JPEG fora do diretório público")
        components = Path(card).parts
        if ".." in components or len(components) < 5:
            raise PublicationError("Caminho de JPEG não permitido")
        result.append(PAGE_ROOT + "/" + quote(card.removeprefix("docs/"), safe="/"))
    if len(set(result)) != len(result):
        raise PublicationError("Cards duplicados")
    return result


def marker(item):
    base=f'ID editorial: {item["id"]}/{item["version"]}'
    from .premium_carousel import REVISION as PREMIUM
    revision=item.get("template_revision")
    from .carousel_guided import REVISION as GUIDED
    return base+"/"+revision if revision in ("didactic-v4",PREMIUM,GUIDED) else base


def choose_due(state, now, approval_check=None, pilot_window=False):
    if now.date().isoformat() in state.get("blackout_dates", []):
        return None
    if pilot_window:
        if window_slot(now) is None:
            return None
    else:
        if not (8 <= now.hour <= 22) or now.hour not in preferred_hours(state):
            return None
        if now.minute > 45:
            return None
    today = []
    for p in state.get("published", []):
        try:
            stamp = datetime.fromisoformat(p["published_at"].replace("Z", "+00:00")).astimezone(TZ)
            if stamp.date() == now.date():
                today.append(stamp)
        except (KeyError, ValueError):
            continue
    if len(today) >= min(4, daily_limit(state)):
        return None
    if any((window_slot(stamp) == window_slot(now)) if pilot_window else (stamp.hour == now.hour) for stamp in today):
        return None
    if today and now - max(today) < timedelta(hours=MIN_PUBLICATION_GAP_HOURS):
        return None
    already = {(p.get("id"), p.get("version")) for p in state.get("published", [])}
    candidates = [
        p for p in state.get("pending", [])
        if p.get("publication_mode") != "carousel_pilot" and qualified(p, now) and (p.get("id"), p.get("version")) not in already
        and (approval_check is None or approval_check(p, now))
    ]
    request=state.get("replacement_request") or {}
    if request.get("status") in ("awaiting_deletion","deletion_verified"):
        candidates=[p for p in candidates if (p.get("id"),p.get("version"))!=(request.get("id"),request.get("version")) or (request.get("status")=="deletion_verified" and window_slot(now)==9)]
    candidates.sort(key=lambda x: (0 if request.get("status")=="deletion_verified" and (x.get("id"),x.get("version"))==(request.get("id"),request.get("version")) else 1, -x.get("editorial_score", 0), -x.get("explore_signal_count",0), -x.get("discovery_source_count",0), x["id"]))
    return candidates[0] if candidates else None


def isolate_rejected(state, now, report):
    """Remove exact rejected revisions from active selection; retain audit evidence."""
    if state.get("publishing") or report.get("policy")!="documentary-template-v4-didactic":
        return []
    removed=[]
    for item in list(state.get("pending", [])):
        rows=[r for r in report.get("reviews", []) if (r.get("id"),r.get("version"))==(item.get("id"),item.get("version"))]
        if len(rows)!=1 or rows[0].get("decision")!="rejected" or not rows[0].get("issues"):
            continue
        row=rows[0]
        try:
            checked=datetime.fromisoformat(row["checked_at"])
            if not 0 <= (now-checked).total_seconds() <= 86400:
                continue
        except (ValueError,TypeError,KeyError):
            continue
        if (state.get("replacement_request") or {}).get("id")==item.get("id"):
            continue
        state["pending"].remove(item)
        state.setdefault("rejected_candidates",[]).append({"item":item,"audit":row,"isolated_at":now.isoformat()})
        removed.append(item["id"])
    return removed


def hold_transaction(state,item,now,kind,phase,error=None):
    tx=state["publishing"]
    record={"transaction":dict(tx),"item":dict(item),"kind":kind,"phase":phase,"held_at":now.isoformat(),"resolution":None}
    if error is not None:
        record["error_type"]=type(error).__name__
        if isinstance(error,PublicationError):record["error_code"]=error.code
        if isinstance(error,requests.HTTPError) and error.response is not None:
            record["http_status"]=error.response.status_code
            try:
                e=error.response.json().get("error",{})
                for k in ("code","error_subcode"):
                    if type(e.get(k)) is int:record["meta_"+k]=e[k]
            except (ValueError,TypeError,AttributeError):pass
    state.setdefault("publication_holds",[]).append(record)
    state["publishing"]=None
    save(STATE_PATH,state)
    return {"action":"isolated","id":item["id"],"kind":kind,"phase":phase}

def observed_time(found,now):
    try:
        t=datetime.fromisoformat(found["timestamp"].replace("Z","+00:00")).astimezone(TZ)
        if t<=now:return t
    except (KeyError,ValueError,TypeError,AttributeError):pass
    # Conservatively count an undated recovered publication at reconciliation time.
    return now

def reconcile_holds(state,now,cfg,client=None,*,window_id=None):
    holds=[h for h in state.get("publication_holds",[]) if h["kind"]=="uncertain"
           and h.get("resolution") is None
           and (window_id is None or h["transaction"].get("carousel_window_id")==window_id)]
    if not holds:return []
    client=client or MetaClient(cfg)
    client.account()
    recovered=[]
    for h in holds:
        found=client.existing(h["item"])
        if found:
            state["publishing"]=dict(h["transaction"])
            h["resolution"]="published_verified"
            h["resolved_at"]=now.isoformat()
            h["media_id"]=str(found["id"])
            finalize(state,h["item"],str(found["id"]),found.get("permalink"),observed_time(found,now))
            recovered.append(str(found["id"]))
    return recovered

def resume_checkpoint(state, now):
    """Only protocol v2's first durable checkpoint proves no final POST was possible."""
    tx=state["publishing"]
    if tx.get("protocol")!=2 or tx.get("status")!="checkpointed" or any(
        k in tx for k in ("resumed_at","container_id","staged_at","failure_phase")
    ) or not mf.mode(now):
        return None
    try:
        started=datetime.fromisoformat(tx["started_at"])
        if started.tzinfo is None:return None
        started=started.astimezone(TZ)
        item=media_item(state)
    except (KeyError,TypeError,ValueError,PublicationError):
        return None
    local=now.astimezone(TZ)
    kind=mf.kind(item)
    target=os.getenv("FATOVIA_EXACT_REEL_TARGET","")
    if target and (kind!="reel" or item["id"]!=target):return None
    if not (started<=local and started.date()==local.date() and started.hour==local.hour
            and mf.slot(started)==kind==mf.slot(local)):
        return None
    if mf.blocked_item(state,item,now) or not mf.allowed(state,item,now) or not (
        mf.reel_qualified(item) if kind=="reel" else qualified(item,now) and approved(item,now)
    ):
        return None
    tx["resumed_at"]=now.isoformat()
    save(STATE_PATH,state)
    return {"action":"prepared","id":item["id"],"version":item["version"],"format":kind,"resumed":True}


def carousel_window_eligible(state, window, item, now):
    if not cw.matches(window,item,now) or not mf.mode(now):
        return False
    if now.date().isoformat() in state.get("blackout_dates", []):
        return False
    if (state.get("replacement_request") or {}).get("status") in ("awaiting_deletion","deletion_verified"):
        return False
    try:
        logo=mf.load_policy()["approved_logo"]
        if cw.file_hash(item["pilot_evidence"]["brand_path"],"assets")!=logo["sha256"]:
            return False
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        return False
    return qualified(item,now) and approved(item,now) and mf.allowed(state,item,now)


def prepare_carousel_window(state, now, cfg, window_id):
    window=state.get(cw.STATE) or {}
    tx=state.get("publishing")
    if tx:
        if tx.get("carousel_window_id")!=window_id:
            return {"action":"idle","reason":"another_transaction_open"}
        # Once a definitive checkpoint exists, a later invocation is read-only.
        if tx["status"]!="checkpointed" or not cw.live(window,now) or tx.get("resumed_at"):
            return {"action":"reconcile","reason":"pilot_read_only_recovery"}
        item=media_item(state)
        if (window.get("window_id")!=window_id or tx.get("manifest_sha256")!=window.get("manifest_sha256")
                or not carousel_window_eligible(state,window,item,now)):
            return {"action":"reconcile","reason":"pilot_manifest_or_eligibility_changed"}
        tx["resumed_at"]=now.isoformat()
        save(STATE_PATH,state)
        return {"action":"prepared","id":item["id"],"version":item["version"],"resumed":True}
    if any(h["transaction"].get("carousel_window_id")==window_id and h["kind"]=="uncertain"
           and not h.get("resolution") for h in state.get("publication_holds",[])):
        ids=reconcile_holds(state,now,cfg,window_id=window_id)
        return {"action":"recovered_held","media_ids":ids} if ids else {"action":"idle","reason":"pilot_send_uncertain"}
    if window.get("window_id")!=window_id or not cw.live(window,now):
        return {"action":"idle","reason":"pilot_window_missing_closed_or_expired"}
    candidates=[p for p in state.get("pending",[]) if (p.get("id"),p.get("version"))==(window.get("id"),window.get("version"))]
    if len(candidates)!=1:
        return {"action":"idle","reason":"pilot_exact_carousel_missing_or_ambiguous"}
    item=candidates[0]
    if not cw.matches(window,item,now):
        return {"action":"idle","reason":"pilot_manifest_or_review_mismatch"}
    if not carousel_window_eligible(state,window,item,now):
        return {"action":"idle","reason":"pilot_exact_carousel_ineligible"}
    state["publishing"]={"id":item["id"],"version":item["version"],"format":"carousel",
                         "status":"checkpointed","protocol":2,"started_at":now.isoformat(),
                         "carousel_window_id":window_id,"manifest_sha256":window["manifest_sha256"]}
    save(STATE_PATH,state)
    return {"action":"prepared","id":item["id"],"version":item["version"],"format":"carousel"}


def assert_carousel_window(state, item, now):
    tx=state["publishing"]
    window=state.get(cw.STATE) or {}
    if (not tx.get("carousel_window_id") or tx["carousel_window_id"]!=window.get("window_id")
            or tx["carousel_window_id"]!=os.getenv(cw.ENV)
            or tx.get("manifest_sha256")!=window.get("manifest_sha256")
            or not carousel_window_eligible(state,window,item,now)):
        raise PublicationError("Janela, manifesto ou parecer do carrossel divergente","carousel_window_exact_gate")


def prepare(state, now, cfg):
    if not cfg["enabled"]:
        return {"action": "disabled", "reason": "IG_PUBLISH_ENABLED não está true"}
    if not cfg["token"] or not cfg["ig_id"].isdigit():
        return {"action": "missing_credentials", "reason": "Configuração Meta incompleta"}
    carousel_window_id=os.getenv(cw.ENV,"")
    if carousel_window_id:
        if os.getenv(ONE_OFF_ENV):
            return {"action":"idle","reason":"conflicting_exact_authorizations"}
        return prepare_carousel_window(state,now,cfg,carousel_window_id)
    if (state.get("publishing") or {}).get("carousel_window_id"):
        return {"action":"reconcile","reason":"pilot_read_only_recovery"}
    if cw.live(state.get(cw.STATE) or {},now):
        return {"action":"idle","reason":"carousel_pilot_window_reserved"}
    one_off = bool(os.getenv(ONE_OFF_ENV))
    if one_off and (not mf.mode(now) or state.get("publishing")):
        return {"action": "idle", "reason": "Autorizacao avulsa nao elegivel ou transacao ja aberta"}
    if state.get("publishing"):
        return resume_checkpoint(state,now) or {"action": "reconcile", "reason": "Publicação anterior requer conciliação"}
    if mf.mode(now):
        recovered=[] if one_off else reconcile_holds(state,now,cfg)
        if recovered:return {"action":"recovered_held","media_ids":recovered}
        if (state.get("replacement_request") or {}).get("status") in ("awaiting_deletion","deletion_verified"):
            return {"action":"idle","reason":"Substituicao anterior requer conciliacao"}
        try:
            isolated=[] if one_off else isolate_rejected(state,now,load("data/editorial_audit.json"))
        except (OSError,ValueError,TypeError,KeyError,AttributeError):
            isolated=[]
        if isolated:save(STATE_PATH,state)
        candidates=[p for p in state.get("pending",[])+state.get("reel_pending",[]) if p.get("publication_mode") != "carousel_pilot" and not mf.blocked_item(state,p,now) and mf.allowed(state,p,now) and (mf.reel_qualified(p) if mf.kind(p)=="reel" else qualified(p,now) and approved(p,now))]
        target=os.getenv("FATOVIA_EXACT_REEL_TARGET","")
        if target:
            candidates=[p for p in candidates if p["id"]==target and mf.kind(p)=="reel"]
        if one_off:
            candidates=[p for p in candidates if one_off_match(p,now)]
            if len(candidates) != 1:
                return {"action":"idle","reason":"Nenhum Reel avulso exato e elegivel"}
        # Prefer fully reviewed guided content without changing slot or format quotas.
        from .carousel_guided import REVISION as GUIDED
        candidates.sort(key=lambda p:(0 if p.get("template_revision")==GUIDED else 1,-p.get("editorial_score",0),p["id"]))
        if not candidates:return {"action":"idle","reason":"Nenhuma midia multiformato com marca, evidencia, revisao e cota validadas","isolated":isolated}
        item=candidates[0]
        state["publishing"]={"id":item["id"],"version":item["version"],"format":mf.kind(item),"started_at":now.isoformat(),"status":"checkpointed","protocol":2}
        save(STATE_PATH,state)
        return {"action":"prepared","id":item["id"],"version":item["version"],"format":mf.kind(item)}
    request=state.get("replacement_request") or {}
    replacement_key=(request.get("id"),request.get("version"))
    # Explicit owner-authorized one-time replacement; only after full Meta history confirms old media absent.
    if request.get("status")=="awaiting_deletion" and window_slot(now)==9:
        replacement=next((p for p in state.get("pending",[]) if (p["id"],p["version"])==replacement_key),None)
        if replacement and approved(replacement,now) and replacement.get("template_revision")=="didactic-v4":
            client=MetaClient(cfg)
            client.account()
            history=client.recent()
            old_marker=f'ID editorial: {request["id"]}/{request["version"]}'
            if not any(str(m.get("id"))==str(request["old_media_id"]) or old_marker in (m.get("caption") or "").splitlines() for m in history):
                old=[p for p in state.get("published",[]) if str(p.get("media_id"))==str(request["old_media_id"]) and (p.get("id"),p.get("version"))==replacement_key]
                if len(old)!=1:
                    raise PublicationError("Registro original de substituição divergente","replacement_record_invalid")
                state["published"]=[p for p in state["published"] if p is not old[0]]
                state.setdefault("withdrawn_publications",[]).append({**old[0],"withdrawn_verified_at":now.isoformat(),"reason":"owner_requested_replacement"})
                request["status"]="deletion_verified"
                save(STATE_PATH,state)
    item = choose_due(state, now, approval_check=lambda p,t: approved(p,t) and pilot_allowed(state,p,t), pilot_window=True)
    if not item:
        return {"action": "idle", "reason": "Nenhuma pauta verificada e elegível neste horário"}
    state["publishing"] = {
        "id": item["id"],
        "version": item["version"],
        "started_at": now.isoformat(),
        "status": "checkpointed",
        "protocol": 2,
    }
    save(STATE_PATH, state)
    return {"action": "prepared", "id": item["id"], "version": item["version"]}


def media_item(state):
    tx = state.get("publishing")
    if not tx:
        raise PublicationError("Nenhuma transação em aberto")
    matching = [x for x in state.get("pending", []) + state.get("reel_pending", []) if
                x.get("id") == tx.get("id") and x.get("version") == tx.get("version")]
    if len(matching) != 1:
        raise PublicationError("Registro editorial ausente ou ambíguo")
    return matching[0]


class MetaClient:
    def __init__(self, cfg, session=None):
        self.cfg = cfg
        self.session = session or requests.Session()

    def request(self, method, endpoint, *, params=None, data=None):
        # Dados são enviados via Authorization, nunca no query string ou nos logs.
        response = self.session.request(
            method, f'{self.cfg["base"]}/{endpoint.lstrip("/")}',
            headers={"Authorization": f'Bearer {self.cfg["token"]}', "Accept": "application/json"},
            params=params,
            data=data,
            timeout=25, allow_redirects=False,
        )
        response.raise_for_status()
        if response.status_code != 200:
            raise PublicationError("Resposta HTTP inesperada da Meta", "meta_http_unexpected")
        try:
            payload = response.json()
        except ValueError:
            raise PublicationError("Resposta da Meta não é JSON válido", "meta_invalid_json") from None
        if not isinstance(payload, dict) or payload.get("error"):
            raise PublicationError("Resposta inesperada da Meta")
        return payload

    def account(self):
        # Instagram Login returns an app-scoped id distinct from the professional user_id.
        # Never fall back to username alone or interchange these identifiers.
        instagram_login = self.cfg["base"].startswith("https://graph.instagram.com/")
        if instagram_login:
            profile = self.request("GET", "me", params={"fields": "user_id,username"})
            identity = profile.get("user_id")
        else:
            profile = self.request("GET", self.cfg["ig_id"], params={"fields": "id,username"})
            identity = profile.get("id")
        if str(identity) != self.cfg["ig_id"] or str(profile.get("username", "")).casefold() != TARGET_USERNAME:
            raise PublicationError("Identidade Meta incompatível com a conta autorizada", "meta_identity_mismatch")
        return profile

    def recent(self):
        result = self.request(
            "GET", f'{self.cfg["ig_id"]}/media',
            params={"fields": "id,caption,permalink,timestamp", "limit": 100},
        )
        rows = result.get("data")
        if not isinstance(rows, list) or any(not isinstance(m, dict) for m in rows):
            raise PublicationError("Histórico Meta indisponível", "meta_history_invalid")
        # Fail closed if the available history cannot establish absence.
        if result.get("paging", {}).get("next"):
            raise PublicationError("Histórico Meta paginado, ausência não demonstrada", "meta_history_incomplete")
        return rows

    def existing(self, item):
        key = marker(item)
        matches = [m for m in self.recent() if key in (m.get("caption") or "").splitlines() and m.get("id")]
        if len(matches) > 1:
            raise PublicationError("Marcador editorial duplicado na Meta", "meta_duplicate_marker")
        return matches[0] if matches else None

    def create(self, data):
        payload = self.request("POST", f'{self.cfg["ig_id"]}/media', data=data)
        if not payload.get("id"):
            raise PublicationError("Meta não retornou ID do contêiner")
        return str(payload["id"])

    def ready(self, container, attempts=6, sleep_fn=time.sleep):
        for i in range(attempts):
            status = self.request("GET", container, params={"fields": "status_code"}).get("status_code")
            if status == "FINISHED":
                return
            if status in {"ERROR", "EXPIRED", "PUBLISHED"}:
                raise PublicationError("Contêiner Meta não está disponível para publicação")
            if status != "IN_PROGRESS":
                raise PublicationError("Estado do contêiner desconhecido")
            if i + 1 < attempts:
                sleep_fn(25)
        raise PublicationError("Contêiner não ficou pronto; requer conciliação")

    def publish(self, container):
        result = self.request("POST", f'{self.cfg["ig_id"]}/media_publish',
                              data={"creation_id": container})
        if not result.get("id"):
            raise PublicationError("Resposta de publicação sem media_id")
        return str(result["id"])

    def permalink(self, mid):
        result = self.request("GET", mid, params={"fields": "id,permalink"})
        return result.get("permalink") if str(result.get("id")) == str(mid) else None


def verify_media(urls, http=None):
    session = http or requests.Session()
    for url in urls:
        if not url.startswith(PAGE_ROOT + "/media/"):
            raise PublicationError("URL fora da hospedagem permitida")
        head = session.head(url, timeout=15, allow_redirects=False)
        if head.status_code != 200:
            raise PublicationError("Imagem pública indisponível")
        if "image/jpeg" not in head.headers.get("content-type", "").lower():
            raise PublicationError("Formato da imagem pública não é JPEG")
        size = int(head.headers.get("content-length", "0") or 0)
        if size > 8_000_000:
            raise PublicationError("JPEG acima do limite do Instagram")
        response = session.get(url, timeout=20, headers={"Range": "bytes=0-2"},
                               stream=True, allow_redirects=False)
        try:
            if response.status_code not in (200, 206):
                raise PublicationError("Não foi possível ler JPEG público")
            prefix = next(response.iter_content(3), b"")
            if not prefix.startswith(b"\xff\xd8\xff"):
                raise PublicationError("Conteúdo não parece um JPEG válido")
        finally:
            response.close()


def finalize(state, item, mid, permalink, now):
    tx = state.get("publishing")
    if not tx or tx.get("id") != item["id"] or tx.get("version") != item["version"]:
        raise PublicationError("Transação mudou antes de finalizar")
    if not any(p.get("media_id") == mid for p in state.get("published", [])):
        state.setdefault("published", []).append({
            "id": item["id"], "version": item["version"], "media_id": mid,
            "permalink": permalink or "",
            "published_at": now.isoformat(), "format": mf.kind(item), "title": item.get("title", ""),
            "topics": item.get("topics", []),
            "summary_hash": item.get("summary_hash", ""),
            "summary": item.get("summary", ""), "evidence_sha256": item.get("evidence", {}).get("content_sha256", ""),
        })
    state["pending"] = [x for x in state.get("pending", [])
                        if not (x.get("id") == item["id"] and x.get("version") == item["version"])]
    if tx.get("carousel_window_id"):
        window=state.get(cw.STATE) or {}
        if window.get("window_id")==tx["carousel_window_id"]:
            window.update(status="consumed",media_id=mid,permalink=permalink or "")
    if mf.kind(item)=="reel":
        state["reel_pending"]=[x for x in state.get("reel_pending",[]) if (x.get("id"),x.get("version"))!=(item["id"],item["version"])]
    state["publishing"] = None
    request=state.get("replacement_request") or {}
    if (item.get("id"),item.get("version"))==(request.get("id"),request.get("version")) and request.get("status")=="deletion_verified":
        request.update(status="replaced",new_media_id=mid)
    save(STATE_PATH, state)


def stage_delivery(state, now, cfg, client=None, http=None, source_check=verify_live):
    if not cfg["enabled"] or not cfg["token"] or not cfg["ig_id"].isdigit():
        raise PublicationError("Envio desabilitado ou sem credenciais")
    item = media_item(state)
    tx = state["publishing"]
    if os.getenv(ONE_OFF_ENV) and not one_off_match(item,now):
        raise PublicationError("Autorizacao avulsa ausente, vencida ou divergente")
    if tx.get("carousel_window_id") or item.get("publication_mode")=="carousel_pilot":
        assert_carousel_window(state,item,now)
        if not cw.run_key(os.environ):
            raise PublicationError("Execução GitHub não identificada","carousel_window_run_missing")
    if tx["status"] != "checkpointed" or tx.get("protocol")!=2:
        raise PublicationError("Transação não permite novo POST; apenas conciliação")
    if now.date().isoformat() in state.get("blackout_dates", []):
        raise PublicationError("Bloqueio editorial da data")
    is_reel=mf.kind(item)=="reel"
    if not (mf.reel_qualified(item) if is_reel else qualified(item,now)):
        raise PublicationError("O conteúdo deixou de atender à verificação editorial")
    client = client or MetaClient(cfg)
    client.account()
    request=state.get("replacement_request") or {}
    if (item.get("id"),item.get("version"))==(request.get("id"),request.get("version")):
        if request.get("status")!="deletion_verified":
            raise PublicationError("Exclusão não verificada","replacement_not_verified")
        old_marker=f'ID editorial: {request["id"]}/{request["version"]}'
        if any(str(m.get("id"))==str(request["old_media_id"]) or old_marker in (m.get("caption") or "").splitlines() for m in client.recent()):
            raise PublicationError("Publicação antiga ainda visível","replacement_old_visible")
    found = client.existing(item)
    if found:
        finalize(state, item, str(found["id"]), found.get("permalink"), observed_time(found,now))
        return {"action": "recovered", "media_id": str(found["id"])}
    if mf.mode(now):
        if not mf.allowed(state,item,now):
            raise PublicationError("Cota, marca ou aprovacoes multiformato invalidas","multiformat_gate")
    elif is_reel or not pilot_allowed(state,item,now):
        raise PublicationError("Limite, prazo ou conteúdo do piloto fora da autorização")
    if is_reel:
        if not mf.verify_reel_hosted(item,now,state,http=http):
            raise PublicationError("MP4 publico nao corresponde ao arquivo aprovado","reel_hosting")
    else:
        if not approved(item, now) or not verify_hosted(item, now):
            raise PublicationError("Parecer independente ausente, vencido ou bytes publicados divergentes")
        if not source_check(item):
            raise PublicationError("Fonte oficial mudou ou não respondeu; envio bloqueado")
        urls = public_urls(item)
        verify_media(urls, http=http)
    phase="create_reel" if is_reel else "create_children"
    try:
        if is_reel:
            parent=client.create({"media_type":"REELS","video_url":mf.reel_url(item),"caption":item["caption"],"share_to_feed":"true"})
        else:
            children=[client.create({"image_url":url,"is_carousel_item":"true"}) for url in urls]
            phase="wait_children"
            for child in children:client.ready(child)
            phase="create_parent"
            parent=client.create({"media_type":"CAROUSEL","children":",".join(children),"caption":item["caption"]})
        phase="wait_parent"
        client.ready(parent)
        tx.update(status="publish_pending",container_id=parent,staged_at=now.isoformat())
        if tx.get("carousel_window_id"):
            tx["staging_run"]=cw.run_key(os.environ)
        save(STATE_PATH,state)
        return {"action":"staged","id":item["id"],"container_id":parent}
    except (PublicationError,requests.RequestException) as exc:
        # This process contains no media_publish call. A container is not a post.
        # Keep account-level auth failures fail-closed rather than rotating the queue.
        if isinstance(exc,requests.HTTPError) and exc.response is not None and exc.response.status_code in (401,403):
            raise
        return hold_transaction(state,item,now,"prepublish",phase,exc)

def publish_staged(state,now,cfg,client=None,*,clock=None):
    """Called once by the workflow, ONLY after durable Git publish_pending checkpoint."""
    if not cfg["enabled"] or not cfg["token"] or not cfg["ig_id"].isdigit():
        raise PublicationError("Envio desabilitado ou sem credenciais")
    item=media_item(state)
    tx=state["publishing"]
    parent=tx.get("container_id")
    carousel_pilot=bool(tx.get("carousel_window_id") or item.get("publication_mode")=="carousel_pilot")
    if carousel_pilot:
        assert_carousel_window(state,item,now)
        if not tx.get("staging_run") or tx["staging_run"]!=cw.run_key(os.environ):
            raise PublicationError("Retomada de envio permite somente conciliação","carousel_window_run_changed")
    if os.getenv(ONE_OFF_ENV) and not one_off_match(item,now):
        raise PublicationError("Autorizacao avulsa ausente, vencida ou divergente")
    if tx.get("protocol")!=2 or tx.get("status")!="publish_pending" or not isinstance(parent,str) or not parent:
        raise PublicationError("Checkpoint de envio definitivo ausente","missing_publish_checkpoint")
    client=client or MetaClient(cfg)
    client.account()
    found=client.existing(item)
    if found:
        finalize(state,item,str(found["id"]),found.get("permalink"),observed_time(found,now))
        return {"action":"recovered","media_id":str(found["id"])}
    if now.date().isoformat() in state.get("blackout_dates",[]) or (mf.mode(now) and not mf.allowed(state,item,now)) or (not mf.mode(now) and not pilot_allowed(state,item,now)):
        return hold_transaction(state,item,now,"prepublish","final_gate")
    # A second readiness check avoids the common 9007 processing race.
    try:client.ready(parent)
    except (PublicationError,requests.RequestException) as exc:
        if isinstance(exc,requests.HTTPError) and exc.response is not None and exc.response.status_code in (401,403):raise
        return hold_transaction(state,item,now,"prepublish","recheck_parent",exc)
    if carousel_pilot and not verify_hosted(item,clock() if clock else now):
        return hold_transaction(state,item,now,"prepublish","carousel_window_hosted_changed")
    checked_at=clock() if clock else now
    if carousel_pilot:
        try:
            assert_carousel_window(state,item,checked_at)
        except PublicationError as exc:
            return hold_transaction(state,item,checked_at,"prepublish","carousel_window_final_gate",exc)
    if os.getenv(ONE_OFF_ENV) and not one_off_match(item,checked_at if clock else datetime.now(TZ)):
        return hold_transaction(state,item,checked_at,"prepublish","one_off_expired")
    if clock and (checked_at.astimezone(TZ).date()!=now.astimezone(TZ).date()
                  or checked_at.astimezone(TZ).hour!=now.astimezone(TZ).hour
                  or (mf.mode(now) and not mf.quota(state,checked_at,mf.kind(item),item))
                  or (not mf.mode(now) and not pilot_allowed(state,item,checked_at))):
        return hold_transaction(state,item,checked_at,"prepublish","window_elapsed_after_ready")
    tx["status"]="uncertain"
    save(STATE_PATH,state)
    try:
        mid=client.publish(parent)
        try:permalink=client.permalink(mid)
        except (PublicationError,requests.RequestException):permalink=None
        finalize(state,item,mid,permalink,checked_at)
        return {"action":"published","media_id":mid,"permalink":permalink}
    except (PublicationError,requests.RequestException) as exc:
        # Never repeat a final POST. Keep its exact container and item for read-only reconciliation.
        tx["failure_phase"]="media_publish"
        save(STATE_PATH,state)
        raise

def deliver(state,now,cfg,client=None,http=None,source_check=verify_live):
    """Compatibility helper for local mock tests only; live CLI uses two Git checkpoints."""
    if client is None:raise PublicationError("Use workflow with durable checkpoints")
    result=stage_delivery(state,now,cfg,client,http,source_check)
    return publish_staged(state,now,cfg,client) if result["action"]=="staged" else result


def reconcile(state, now, cfg, client=None):
    if not cfg["enabled"] or not cfg["token"] or not cfg["ig_id"].isdigit():
        return {"action": "blocked", "reason": "Credenciais ausentes para conciliação"}
    item = media_item(state)
    client = client or MetaClient(cfg)
    client.account()
    found = client.existing(item)
    if found:
        finalize(state, item, str(found["id"]), found.get("permalink"), observed_time(found,now))
        return {"action": "recovered", "media_id": str(found["id"])}
    tx=state["publishing"]
    # A v2 checkpointed transaction cannot have executed media_publish: the
    # workflow persists publish_pending first. Legacy checkpoints prove nothing.
    kind="prepublish" if tx.get("protocol")==2 and tx.get("status")=="checkpointed" else "uncertain"
    window=state.get(cw.STATE) or {}
    if tx.get("carousel_window_id") and window.get("window_id")==tx["carousel_window_id"] and kind=="uncertain":
        window["status"]="uncertain"
    return hold_transaction(state,item,now,kind,"reconcile_no_marker")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in {"status", "prepare", "stage", "publish_staged", "reconcile", "probe"}:
        raise SystemExit("Uso: python -m fatovia.publisher status|prepare|stage|publish_staged|reconcile|probe")
    cmd = sys.argv[1]
    state = load(STATE_PATH)
    cfg = config()
    now = now_local()
    try:
        if cmd == "status":
            result = {
                "action": "status", "enabled": cfg["enabled"],
                "credentials_present": bool(cfg["token"] and cfg["ig_id"]),
                "pending": len(state.get("pending", [])),
                "transaction_open": bool(state.get("publishing")),
                "allowed_hours": preferred_hours(state),
                "limit": 5 if mf.mode(now) else daily_limit(state),
                "format_caps": mf.CAPS if mf.mode(now) else {"carousel":2,"reel":0},
                "multiformat_slots": mf.SLOTS if mf.mode(now) else None,
                "pilot_recovery_windows_brt": ["09:00–11:00 (exclusive)", "17:00–19:00 (exclusive)"],
            }
        elif cmd == "probe":
            verify_media([PAGE_ROOT + "/media/healthcheck.jpg"])
            result = {"action": "hosting_verified", "status": "JPEG_PUBLIC_OK"}
        elif cmd == "prepare":
            result = prepare(state, now, cfg)
        elif cmd == "stage":
            result = stage_delivery(state, now, cfg)
        elif cmd == "publish_staged":
            result = publish_staged(state, now, cfg, clock=now_local)
        else:
            result = reconcile(state, now, cfg)
        print(json.dumps(result, ensure_ascii=False))
    except (PublicationError, requests.RequestException) as exc:
        result = {"action": "blocked", "reason": type(exc).__name__, "phase": (state.get("publishing") or {}).get("failure_phase",cmd)}
        if isinstance(exc, PublicationError):
            result["code"] = exc.code
        if isinstance(exc, requests.HTTPError) and exc.response is not None:
            result["http_status"] = exc.response.status_code
            try:
                api_error = exc.response.json().get("error", {})
                for field in ("code", "error_subcode"):
                    if type(api_error.get(field)) is int:
                        result["meta_"+field] = api_error[field]
            except (ValueError, TypeError, AttributeError):
                pass
        print(json.dumps(result, ensure_ascii=False))
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
