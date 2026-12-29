"""Event-driven, private production recovery. Never writes reviews or publishes."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .muse_prepare import issue_for, prepare, parser_placeholder
from .muse_proof_index import checked_record, digest
from .muse_package import issue, manifest
from .muse_visual_plan import validate
from .muse_pilot import scene_path
from .narration import MODEL, STYLE, VOICE, payload, validate_wav

TZ = ZoneInfo("America/Sao_Paulo")
PRODUCTION = "muse-production.yml"
REEL = "muse-reel.yml"
MAIL = "muse-mail.yml"
PLAN_PENDING = "plano_visual_pendente_produtor"
VOICE_STYLE = STYLE + " Read verbatim at 158 words per minute in Brazilian Portuguese."


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def has_special_lineage(root, row):
    """A pinned or reworked Reel must not disable the sibling's recovery."""
    root=Path(root)
    for folder in ("data/muse_reel_requirements","production/politizei/delivery","production/politizei/rework"):
        path=root/folder/(str(row["day"])+".json")
        if not path.exists():continue
        try:
            marker=json.loads(path.read_bytes())
            if folder=="data/muse_reel_requirements":
                if row["slug"] in marker:return True
            elif marker.get("slug")==row["slug"] or marker.get("original")==digest(row):
                return True
            elif not marker.get("slug") and not marker.get("original"):
                return True # ambiguous old marker: preserve safely
        except (ValueError,OSError,TypeError,AttributeError):return True
    return False


def prepare_current(root, day):
    """Use Muse's structured input and recover only an exact literal visual plan."""
    root = Path(root)
    src = root / "intake/politizei" / (str(day) + ".md")
    if not src.is_file():
        return {"status": "missing_intake"}
    result = prepare(root, day)
    if result["status"] != "preserved_existing_issue":
        return result
    out = root / "production/politizei/issues" / (str(day) + ".json")
    packet = json.loads(out.read_bytes())
    reels = [r for r in packet["pieces"] if r["format"] == "reel"]
    missing = [r for r in reels if (PLAN_PENDING in r["problems"] or not valid_scene(root,r)) and not has_special_lineage(root,r)]
    if not missing:return result
    row = missing[0]
    plan_path=scene_path(root,day,row["slug"],len(reels)>1)
    # Do not recompile a pinned or explicitly reworked media lineage.
    try:
        fresh = issue_for(src.read_bytes(), day, root, recompile_reel_slug=row["slug"])
        if not fresh or fresh["source_sha256"] != packet["source_sha256"]:
            return result
        plan = fresh.get("generated_scene_plans",{}).get(row["slug"],fresh.get("generated_scene_plan"))
        candidate, = [r for r in fresh["pieces"] if r["slug"] == row["slug"]]
        if plan is None:
            return result
        cleared = dict(row, problems=[p for p in row["problems"] if p != PLAN_PENDING])
        # Every other field and editorial/documentary problem must be unchanged.
        if candidate != cleared or checked_record(root, cleared):
            return result
        validate(plan, row["script"])
    except (ValueError, OSError, KeyError, TypeError):
        return result
    dump(plan_path, plan)
    packet["pieces"] = [cleared if r is row else r for r in packet["pieces"]]
    dump(out, packet)
    return {"status": "prepared", "source_sha256": packet["source_sha256"],
            "ready": [row["slug"]] if not cleared["problems"] else [],
            "blocked": {row["slug"]: cleared["problems"]} if cleared["problems"] else {}}


def valid_scene(root, row):
    try:
        multi = scene_path(root,row["day"],row["slug"],True)
        path = multi if multi.parent.is_dir() else scene_path(root,row["day"],row["slug"])
        plan = json.loads(path.read_bytes())
        if plan.get("renderer") == "hybrid-2d":
            validate(plan, row["script"])
            return True
        return (plan.get("renderer") == "edition-3d"
                and plan["script_sha256"] == hashlib.sha256(row["script"].encode()).hexdigest()
                and Path(root, "production/politizei", "scene_" + row["day"].replace("-", "_") + ".py").is_file())
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def pending(packet, root="."):
    return [r for r in packet["pieces"] if not r["problems"]
            and r["publish_allowed"] is False and not checked_record(root, r)
            and (r["format"] != "reel" or valid_scene(root, r))]


def exact_media(row, folder):
    """An existing exact artifact can wait for the independent auditor."""
    try:
        f = Path(folder) / row["slug"]
        files = [f / "reel.mp4"] if row["format"] == "reel" else sorted(f.glob("*.jpg"))
        expected = manifest(row, files)
        return (f / "manifest.json").read_bytes() == (
            json.dumps(expected, ensure_ascii=False, indent=2) + "\n").encode()
    except (OSError, ValueError, KeyError, TypeError):
        return False


def exact_voice(row, folder):
    try:
        req = payload(row["script"], VOICE_STYLE)
        key = digest(req)
        path = Path(folder) / (key + ".wav")
        raw = path.read_bytes()
        seal = json.loads(path.with_suffix(".json").read_bytes())
        return (seal["request_sha256"] == key and seal["voice"] == VOICE
                and seal["model"] == MODEL
                and seal["sha256"] == hashlib.sha256(raw).hexdigest()
                and bool(validate_wav(raw)))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        return False


def gh(*args):
    return subprocess.check_output(["gh", *args], timeout=120, text=True)


def api(path):
    return json.loads(gh("api", path))


def daily_runs(repo, day, flows):
    # Scoped to the current São Paulo day (UTC boundary), never a previous edition.
    start = datetime.combine(day, datetime.min.time(), TZ).astimezone(ZoneInfo("UTC"))
    stamp = start.strftime("%Y-%m-%dT%H:%M:%SZ")
    from urllib.parse import urlencode
    result = {}
    for flow in flows:
        params = urlencode({"branch": "main", "created": ">=" + stamp, "per_page": 100})
        obj = api(f"repos/{repo}/actions/workflows/{flow}/runs?{params}")
        if obj["total_count"] > len(obj["workflow_runs"]):
            raise RuntimeError("daily run listing incomplete")
        result[flow] = [r for r in obj["workflow_runs"]
                        if r["head_branch"] == "main"
                        and (r.get("head_repository") or {}).get("full_name", "").casefold() == repo.casefold()]
    return result


def busy(runs):
    return any(r["status"] != "completed" for values in runs.values() for r in values)


def artifacts(repo, run):
    obj = api(f"repos/{repo}/actions/runs/{run}/artifacts?per_page=100")
    if obj["total_count"] > len(obj["artifacts"]):
        raise RuntimeError("artifact listing incomplete")
    return {a["name"] for a in obj["artifacts"] if not a["expired"]}


def recover_artifacts(repo, rows, runs, directory):
    """Inspect private artifacts only when an exact proof record is missing."""
    remaining = {r["slug"]: r for r in rows}
    voices = {}
    multi = sum(r["format"]=="reel" for r in rows)>1
    for flow, art, fmt in ((REEL, "exact-reel", "reel"),
                            (PRODUCTION, "exact-carousels", "carousel")):
        for run in runs[flow]:
            wanted = [r for r in remaining.values() if r["format"] == fmt]
            reels = [r for r in remaining.values() if r["format"]=="reel" and not voices.get(r["slug"],(None,False))[1]]
            if not wanted and not (flow == PRODUCTION and reels):
                break
            names = artifacts(repo, run["id"])
            if art in names and wanted:
                dst = Path(directory) / str(run["id"]) / art
                gh("run", "download", str(run["id"]), "-R", repo, "-n", art, "-D", str(dst))
                for row in wanted:
                    if exact_media(row, dst):
                        remaining.pop(row["slug"], None)
            if flow == PRODUCTION and reels and "private-audio" in names:
                dst = Path(directory) / str(run["id"]) / "private-audio"
                gh("run", "download", str(run["id"]), "-R", repo, "-n", "private-audio", "-D", str(dst))
                for reel in reels:
                    if exact_voice(reel, dst):
                        has_timing = "private-timing" in names
                        if reel["slug"] not in voices or has_timing:
                            voices[reel["slug"]] = (run["id"], has_timing)
    return list(remaining.values()), voices if multi else next(iter(voices.values()),None)


def choose(rows, voice, day, source, runs, root="."):
    """At most one dispatch. Bounded per exact row and stage, not per edition."""
    root = Path(root)
    for row in rows:
        if row["format"] == "reel":
            if has_special_lineage(root,row):
                continue
            selected_voice = voice.get(row["slug"]) if isinstance(voice,dict) else voice
            if selected_voice and selected_voice[1]:
                flow, inputs = REEL, {"proof": str(selected_voice[0]), "issue_day": str(day),
                                     "source_sha256": source}
            else:
                flow, inputs = PRODUCTION, {"issue_day": str(day), "source_sha256": source,
                                            "voice_only": "true"}
                if selected_voice:
                    inputs["voice_run"] = str(selected_voice[0])
            inputs["reel_slug"] = row["slug"]
        else:
            flow, inputs = PRODUCTION, {"issue_day": str(day), "source_sha256": source,
                                        "only_slug": row["slug"]}
        key = str(day) + "-" + row["slug"] + "-" + digest(row)[:16]
        title = "Recuperar " + key
        if sum(r.get("display_title") == title for r in runs[flow]) >= 2:
            continue
        return flow, {**inputs, "recovery_key": key}
    return None


def current_day():
    return datetime.now(TZ).date()


def dispatch(repo, day, newly_prepared=False):
    if day != current_day():
        return {"status": "edition_day_changed"}
    packet = issue(str(day))
    rows = pending(packet)
    blocked = {r["slug"]: r["problems"] or ["plano_visual_pendente_produtor"]
               for r in packet["pieces"] if r["problems"] or
               (r["format"] == "reel" and not valid_scene(".", r))}
    if not rows:
        return {"status": "producer_or_muse_attention" if blocked else "no_render_pending",
                "blocked": blocked}
    runs = daily_runs(repo, day, (MAIL, PRODUCTION, REEL))
    if busy(runs):
        return {"status": "production_in_progress"}
    # Avoid racing newly completed jobs and soon-to-be-indexed artifacts. The
    # event handler and the daylight checkpoint will recover the next stage.
    now = datetime.now(ZoneInfo("UTC"))
    if not newly_prepared and os.environ.get("GITHUB_EVENT_NAME") != "workflow_run" and any(
        now - datetime.fromisoformat(r["updated_at"].replace("Z", "+00:00")) < timedelta(seconds=60)
        for values in runs.values() for r in values if r.get("updated_at")):
        return {"status": "recent_production_event"}
    with tempfile.TemporaryDirectory() as tmp:
        missing, voice = recover_artifacts(repo, rows, runs, tmp)
    if not missing:
        return {"status": "exact_artifacts_preserved", "blocked": blocked}
    if newly_prepared and len(missing) == len(rows) and not voice and all(
            r["problems"] or r["format"] != "reel" or valid_scene(".", r)
            for r in packet["pieces"]):
        # The normal full batch is appropriate for a fresh structured edition.
        # A pinned/delivery/rework Reel must stay on its existing lineage.
        special = any(Path(p, str(day) + ".json").exists() for p in
                      ("data/muse_reel_requirements", "production/politizei/delivery",
                       "production/politizei/rework"))
        target = None if special else (
            PRODUCTION, {"issue_day": str(day), "source_sha256": packet["source_sha256"]})
    else:
        target = None
    target = target or choose(missing, voice, day, packet["source_sha256"], runs)
    if not target:
        return {"status": "repair_needs_producer_or_retry_budget",
                "slugs": [r["slug"] for r in missing]}
    # Recheck branch and active runs before dispatch; no mutation of proof or review.
    head = gh("api", f"repos/{repo}/git/ref/heads/main", "--jq", ".object.sha").strip()
    subprocess.run(["git", "fetch", "origin", "main"], check=True, timeout=60)
    local = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    # An unrelated radar commit is harmless; a changed production input is not.
    paths = ["intake/politizei", "production/politizei", "data/muse_proofs",
             "data/muse_reviews", "data/muse_reel_requirements", "data/muse_learning_pilot.json", "fatovia"]
    if local != head and subprocess.run(["git", "diff", "--quiet", local, head, "--", *paths]).returncode != 0:
        return {"status": "dependencies_changed"}
    if day != current_day() or busy(daily_runs(repo, day, (MAIL, PRODUCTION, REEL))):
        return {"status": "production_in_progress_or_day_changed"}
    flow, inputs = target
    args = [a for k, v in inputs.items() for a in ("-f", f"{k}={v}")]
    gh("workflow", "run", flow, "-R", repo, "--ref", "main", *args)
    return {"status": "dispatched", "workflow": flow, "inputs": inputs, "blocked": blocked}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["prepare", "dispatch"])
    ap.add_argument("day", type=date.fromisoformat)
    ap.add_argument("--newly-prepared", action="store_true")
    args = ap.parse_args()
    if args.day != current_day():
        print(json.dumps({"status": "edition_day_changed"})); return
    if args.phase == "prepare":
        # Don't compete with the authenticated receiver or a running renderer.
        repo = os.environ["GITHUB_REPOSITORY"]
        src = Path("intake/politizei", str(args.day) + ".md")
        out = Path("production/politizei/issues", str(args.day) + ".json")
        if not src.is_file():
            print(json.dumps({"status": "missing_intake"})); return
        if out.is_file():
            packet = json.loads(out.read_bytes())
            if (packet["source_sha256"] == hashlib.sha256(src.read_bytes()).hexdigest()
                and not any(parser_placeholder(i,r,packet["source_sha256"])
                            for i,r in enumerate(packet["pieces"],1))
                and all(r["format"] != "reel" or (PLAN_PENDING not in r["problems"]
                         and valid_scene(".", r)) for r in packet["pieces"])):
                print(json.dumps({"status": "preserved_existing_issue"})); return
        if busy(daily_runs(repo, args.day, (MAIL, PRODUCTION, REEL))):
            print(json.dumps({"status": "production_in_progress"})); return
        result = prepare_current(".", args.day)
    else:
        result = dispatch(os.environ["GITHUB_REPOSITORY"], args.day, args.newly_prepared)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
