"""Independent, read-only Reel research radar. Never creates a publishable manuscript."""
import argparse
import re
from pathlib import Path
from .engine import load, save, now_local, scan_camara, validate_candidate

REVISION = "reel-research-v1"

def source_ids(row):
    values = [row.get("id"), row.get("source_id")]
    urls = [row.get("public_url"), row.get("source_url"), *row.get("source_urls", [])]
    for url in urls:
        if isinstance(url, str):
            m = re.fullmatch(r"https://(?:www\.camara\.leg\.br/propostas-legislativas|dadosabertos\.camara\.leg\.br/api/v2/proposicoes)/(\d+)/?", url)
            if m:
                values.append("camara:" + m.group(1))
    result = set()
    for value in values:
        if isinstance(value, str):
            result.add(value)
            m = re.fullmatch(r"reel:(?:editorial-)?camara-(\d+)", value)
            if m:
                result.add("camara:" + m.group(1))
    return result

def discover(state, policy, now, scan=scan_camara):
    excluded = set(policy.get("owner_per_content_authorization", {}).get("excluded_ids", []))
    used = set()
    for key in ("published", "reel_pending", "withdrawn_publications"):
        for row in state.get(key, []):
            used.update(source_ids(row))
    for ident in excluded:
        used.update(source_ids({"id": ident}))
    diagnostics = {}
    items = scan(now, diagnostics=diagnostics)
    ranked, rejected, seen = [], [], set()
    for item in items:
        ident = item.get("id")
        if not isinstance(ident, str) or ident in seen:
            continue
        seen.add(ident)
        if source_ids(item) & used or validate_candidate(item):
            rejected.append({"id": ident, "reason": "used_excluded_or_invalid"})
            continue
        # Transparent discovery heuristics, not audience predictions or editorial approval.
        summary = item["summary"]
        words = len(summary.split())
        score = min(words, 80) + 10 * min(len(item["topics"]), 3)
        ranked.append({"id": ident, "document": item, "research_score": score,
                       "status": "requires_original_manuscript_and_factual_review",
                       "publish_allowed": False})
    ranked.sort(key=lambda row: (-row["research_score"], row["id"]))
    return {"revision": REVISION, "checked_at": now.isoformat(),
            "status": "research_candidates_available" if ranked else "no_eligible_research_candidates",
            "publish_allowed": False, "diagnostics": diagnostics,
            "candidates": ranked, "rejected": rejected}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    now = now_local()
    from .adaptive_contract import policy_check
    policy_check(load("data/multiformat_experiment.json"))
    try:
        report = discover(load("data/state.json"), load("data/multiformat_experiment.json"), now)
    except Exception as exc:
        report = {"revision": REVISION, "checked_at": now.isoformat(),
                  "status": "research_failed", "error_type": type(exc).__name__,
                  "publish_allowed": False, "candidates": []}
    save(args.out / "research.json", report)
    print(report["status"])

if __name__ == "__main__":
    main()
