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
    from .carousel_guided import enabled, REVISION as GUIDED, select, media_assessment, read, DRAFTS, REVIEWS
    from .carousel_replenishment import JOBS, publication_locks, retire_exhausted, eligible_discoveries
    guided=enabled(load("data/multiformat_experiment.json"))
    # Do not remove a candidate matching an unresolved publication transaction.
    held = publication_locks(state)
    old_pending = state.get("pending", [])
    state["pending"] = [p for p in old_pending if
        (p.get("id"),p.get("version")) in held
        or (not validate_candidate(p) and fresh_stage(p,now) and sealed(p,now))]
    diagnostics["expired_or_unsealed_removed"] = len(old_pending)-len(state["pending"])
    # Independently reviewed private bytes replace a legacy pending item atomically.
    # Legacy records are discovery seeds only under guided policy, not publishable fallbacks.
    if guided:
        from tempfile import TemporaryDirectory
        from hashlib import sha256
        from .editorial_source_scope import sufficient_for_author
        migrated=0
        for index,item in enumerate(state["pending"]):
            if (item["id"],item["version"]) in held or item.get("template_revision")==GUIDED or not sufficient_for_author(item):continue
            try:
                draft=select(item,now)
                if draft is None or not verify_live(item):continue
                revised=copy.deepcopy(item);revised["guided_carousel"]=draft
                with TemporaryDirectory() as temp:
                    preview=render(copy.deepcopy(revised),temp)
                    hashes=[sha256(Path(p).read_bytes()).hexdigest() for p in preview["cards"]]
                if media_assessment(revised,hashes,now)!="visual_approved":continue
                render(revised);seal(revised,now);revised.update(status="ready",guided_rendered_at=now.isoformat())
                if [sha256(Path(p).read_bytes()).hexdigest() for p in revised["cards"]]!=hashes:raise ValueError("guided bytes changed")
                state["pending"][index]=revised;migrated+=1
            except Exception as exc:errors.append("Guided migration "+item["id"]+": "+type(exc).__name__)
        diagnostics["guided_migrated"]=migrated
        jobs=load(JOBS)["jobs"] if Path(JOBS).is_file() else []
        diagnostics["carousel_retired"]=retire_exhausted(state,jobs,read(DRAFTS,"drafts"),read(REVIEWS,"reviews"),now)
    from .brand import approved_logo
    logo_sha=load("data/multiformat_experiment.json")["approved_logo"]["sha256"] if approved_logo() is not None else None
    for index,item in enumerate(state["pending"]):
        if (item.get("id"),item.get("version")) in held:
            continue
        if item.get("template_revision")==GUIDED:continue
        if item.get("template_revision") != PREMIUM or (logo_sha and item.get("brand_sha256")!=logo_sha):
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
    found = len(candidates)
    if guided:
        candidates, diagnostics["carousel_discovery_exclusions"]=eligible_discoveries(candidates,state,jobs)
        civic_candidates=[x for x in candidates if x["id"].startswith("civic:")]
    # Limite de armazenamento e de produção: não acumular imagens sem controle.
    slots = max(0, 8 - len(state.get("pending", [])))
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
            render(item,premium=True)
            seal(item, now)
            item["status"] = "ready"
            state.setdefault("pending", []).append(item)
            staged += 1
        except Exception as exc:
            errors.append(f'Falha no card {item["id"]}: {type(exc).__name__}')
    report = rollup_report(state, now, found, staged)
    report["errors"] = errors
    report["scan_diagnostics"] = diagnostics
    report["selected"] = [{"id":x["id"],"score":x["editorial_score"],"discover_sources":x.get("discovery_source_count",0),"explore":x.get("explore_signal_count",0)} for x in chosen]
    # Apenas imagens prontas, geradas dentro de docs/media. Nenhuma credencial no catálogo público.
    catalog = []
    for item in state.get("pending", [])[:8]:
        cards = item.get("cards", [])
        if item.get("status") != "ready" or item.get("template_revision") not in ((PREMIUM,GUIDED) if guided else (PREMIUM,)) or len(cards) != 7:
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
