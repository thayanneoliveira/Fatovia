"""Comandos: python -m fatovia scan | report | demo (publicação externa DESLIGADA)."""
import argparse
import json
from pathlib import Path

from .engine import choose, load, now_local, rollup_report, save, scan_camara, from_camara, fresh_stage, validate_candidate
from .evidence import seal, sealed, verify_live
from .premium_carousel import REVISION as PREMIUM
import copy
from datetime import datetime, timedelta
from .render import render, TEMPLATE_REVISION
from .analytics import pull_metrics

STATE = Path("data/state.json")
REPORT = Path("data/last_report.json")


def main():
    parser = argparse.ArgumentParser(description="FatoVia: radar documental seguro")
    parser.add_argument("command", choices=("scan", "report", "demo", "metrics"))
    command = parser.parse_args().command
    state = load(STATE)
    now = now_local()
    if command == "metrics":
        result = pull_metrics(state)
        save(STATE, state)
        print(json.dumps(result, ensure_ascii=False))
        return
    if command == "report":
        print(json.dumps(rollup_report(state, now, 0, 0), indent=2, ensure_ascii=False))
        return
    if command == "demo":
        record = {
            "id": 9999999, "siglaTipo": "TESTE", "numero": 1, "ano": 2026,
            "ementa": "Este conteúdo é um exemplo fictício, criado somente para testar a diagramação do FatoVia. "
                      "Não representa proposta legislativa, lei ou decisão política verdadeira."
        }
        item = from_camara(record, {
            "descricaoTramitacao": "Etapa fictícia usada exclusivamente no teste.",
            "dataHora": "2026-10-25",
        })
        item["topics"] = ["tecnologia"]
        render(item, "demo/cards")
        print(json.dumps({"cards": 7, "status": "DEMO", "publication": "DISABLED"}))
        return

    errors = []
    diagnostics = {}
    from .carousel_guided import enabled, REVISION as GUIDED, select, read, DRAFTS, REVIEWS, assessment, source, sha, attempted
    guided=enabled(load("data/multiformat_experiment.json"))
    # Do not remove a candidate matching an unresolved publication transaction.
    tx = state.get("publishing") or {}
    old_pending = state.get("pending", [])
    state["pending"] = [p for p in old_pending if
        (p.get("id"),p.get("version")) == (tx.get("id"),tx.get("version"))
        or (not validate_candidate(p) and fresh_stage(p,now) and sealed(p,now))]
    diagnostics["expired_or_unsealed_removed"] = len(old_pending)-len(state["pending"])
    # Move old pending to an unpublished backlog; do not overwrite a transaction or publication history.
    if guided:
        backlog=state.setdefault("carousel_guided_backlog",[])
        def remember(p):
            if not any((x["id"],x["version"])==(p["id"],p["version"]) for x in backlog):
                row=copy.deepcopy(p);row["guided_queued_at"]=now.isoformat();backlog.append(row)
        for p in list(state["pending"]):
            if (p["id"],p["version"])!=(tx.get("id"),tx.get("version")) and p.get("template_revision")!=GUIDED:
                remember(p);state["pending"].remove(p)
        published={(p["id"],p["version"]) for p in state.get("published",[])}
        backlog[:]=[p for p in backlog if (p["id"],p["version"]) not in published and not validate_candidate(p) and fresh_stage(p,now)]
        from .carousel_author import JOBS
        jobs=load(JOBS)["jobs"] if JOBS.is_file() else []
        drafts=read(DRAFTS,"drafts");reviews=read(REVIEWS,"reviews")
        archive=state.setdefault("carousel_guided_archive",[])
        from .carousel_guided import media_assessment
        from .editorial_audit import inspect_files
        for p in list(state["pending"]):
            if (p["id"],p["version"])==(tx.get("id"),tx.get("version")) or p.get("template_revision")!=GUIDED:continue
            try:
                semantic=assessment(p,p["guided_carousel"],now,reviews)
                visual=media_assessment(p,inspect_files(p),now)
                age=now-datetime.fromisoformat(p.get("guided_rendered_at",now.isoformat()))
                if semantic in ("semantic_rejected","invalid_independent_review") or visual in ("visual_rejected","invalid_independent_visual_review") or (age>timedelta(hours=72) and (semantic!="semantic_approved" or visual!="visual_approved")):
                    archive.append({"item":p,"reason":semantic+"/"+visual,"archived_at":now.isoformat()});state["pending"].remove(p)
            except Exception as exc:
                archive.append({"item":p,"reason":"invalid_pending_"+type(exc).__name__,"archived_at":now.isoformat()});state["pending"].remove(p)
        from .editorial_source_scope import sufficient_for_author
        for p in list(backlog):
            if not sufficient_for_author(p):
                archive.append({"item":p,"reason":"reference_only_source_requires_context","archived_at":now.isoformat()});backlog.remove(p);continue
            matching=[d for d in drafts if d.get("source_sha256")==sha(source(p))]
            try:
                verdict=assessment(p,matching[-1],now,reviews) if matching else "no_manuscript"
                age=now-datetime.fromisoformat(p.get("guided_queued_at",now.isoformat()))
                if (attempted(p,jobs)>=2 and verdict in ("semantic_rejected","no_manuscript","invalid_independent_review")) or (age>timedelta(hours=72) and verdict!="semantic_approved"):
                    archive.append({"item":p,"reason":verdict,"archived_at":now.isoformat()});backlog.remove(p)
            except (ValueError,KeyError,TypeError):
                archive.append({"item":p,"reason":"invalid_draft","archived_at":now.isoformat()});backlog.remove(p)
        for p in list(backlog):
            if len(state["pending"])>=8:break
            try:
                draft=select(p,now)
                if not draft or not verify_live(p):continue
                item=copy.deepcopy(p);item["guided_carousel"]=draft
                render(item);seal(item,now);item["status"]="ready";item["guided_rendered_at"]=now.isoformat()
                state["pending"].append(item);backlog.remove(p)
            except Exception as exc:
                errors.append("Guided migration "+p["id"]+": "+type(exc).__name__)
                archive.append({"item":p,"reason":"render_or_source_error_"+type(exc).__name__,"archived_at":now.isoformat()});backlog.remove(p)
    from .brand import approved_logo
    logo_sha=load("data/multiformat_experiment.json")["approved_logo"]["sha256"] if approved_logo() is not None else None
    for index,item in enumerate(state["pending"]):
        if (item.get("id"),item.get("version")) == (tx.get("id"),tx.get("version")):
            continue
        if item.get("template_revision") != (GUIDED if guided else PREMIUM) or (logo_sha and item.get("brand_sha256")!=logo_sha):
            try:
                if not verify_live(item):
                    errors.append(f"Fonte mudou ou indisponível: {item['id']}")
                    continue
                revised=copy.deepcopy(item)
                render(revised,premium=True)
                seal(revised,now)
                revised["status"]="ready"
                state["pending"][index]=revised
            except Exception as exc:
                errors.append(f'Falha na migracao {item["id"]}: {type(exc).__name__}')
    selection_state = dict(state)
    try:
        discovery = load("data/discovery_report.json")
        observed = datetime.fromisoformat(discovery["generated_at"])
        if now-timedelta(hours=48)<=observed<=now:
            selection_state["discovery_topic_groups"] = discovery.get("topic_groups",[])
    except (OSError, ValueError, KeyError,TypeError):
        pass
    try:
        candidates = scan_camara(now, diagnostics=diagnostics)
    except Exception as exc:
        candidates = []
        errors.append(f"Radar indisponível ({type(exc).__name__})")
    from .civic import collect as collect_civic
    civic_candidates,civic_errors=collect_civic(now)
    diagnostics["civic_sources"]=civic_errors
    candidates.extend(civic_candidates)
    # Limite de armazenamento e de produção: não acumular imagens sem controle.
    slots = max(0, 8 - len(state.get("pending", [])))
    if guided:
        selection_state["pending"]=selection_state.get("pending",[])+backlog+[x["item"] for x in archive]
        diagnostics["guided_backlog"]=len(backlog)
        diagnostics["guided_archived"]=len(archive)
        slots=max(0,8-len(state.get("pending",[]))-len(backlog))
    # Reserve at most one open slot for a new official-data story, without displacing active media.
    from .engine import eligible
    # A monthly/quarterly observation is not a stale legislative procedure.
    civic_chosen=[]
    if slots:
        for candidate in civic_candidates:
            if not eligible(candidate,selection_state,now) or not fresh_stage(candidate,now):
                continue
            if any(p["id"]==candidate["id"] for p in state["pending"]):
                continue
            candidate.update(editorial_score=80,explore_signal_count=0,discovery_source_count=0)
            civic_chosen.append(candidate)
            break
    selection_state["pending"]=selection_state.get("pending",[])+civic_chosen
    remaining=max(0,min(4,slots)-len(civic_chosen))
    chosen=civic_chosen+(choose([x for x in candidates if not x["id"].startswith("civic:")],selection_state,now,maximum=remaining) if remaining else [])
    staged = 0
    for item in chosen:
        try:
            if guided:
                remember(item)
                continue
            render(item,premium=True)
            seal(item, now)
            item["status"] = "ready"
            state.setdefault("pending", []).append(item)
            staged += 1
        except Exception as exc:
            errors.append(f'Falha no card {item["id"]}: {type(exc).__name__}')
    report = rollup_report(state, now, len(candidates), staged)
    report["errors"] = errors
    report["scan_diagnostics"] = diagnostics
    report["selected"] = [{"id":x["id"],"score":x["editorial_score"],"discover_sources":x.get("discovery_source_count",0),"explore":x.get("explore_signal_count",0)} for x in chosen]
    # Apenas imagens prontas, geradas dentro de docs/media. Nenhuma credencial no catálogo público.
    catalog = []
    for item in state.get("pending", [])[:8]:
        cards = item.get("cards", [])
        if item.get("status") != "ready" or item.get("template_revision") != (GUIDED if guided else PREMIUM) or len(cards) != 7:
            continue
        paths = [Path(path) for path in cards]
        try:
            urls = [str(path.relative_to("docs")).replace("\\", "/") for path in paths]
            if not all(url.startswith("media/") and ".." not in url for url in urls):
                continue
        except ValueError:
            continue
        catalog.append({"title": item.get("title", "Documento"), "cards": urls})
    save(Path("docs/manifest.json"), {
        "schema": 1,
        "items": catalog,
        "note": "Preparacao editorial: a presenca de um JPEG nao representa publicacao no Instagram."
    })
    save(STATE, state)
    save(REPORT, report)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
