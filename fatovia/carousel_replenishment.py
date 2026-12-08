"""Free Radar slots without reopening spent sources or displacing reviewable media."""
from .carousel_guided import REVISION, assessment, attempted, sha, source

JOBS = "data/carousel_author_jobs.json"
ARCHIVE = "carousel_retired_sources"


def identity(item):
    return item.get("id"), item.get("version")


def publication_locks(state):
    """Exact references for the queue; held story IDs also block new discovery."""
    active = [state.get("publishing") or {}]
    active.extend(h.get("transaction", {}) for h in state.get("publication_holds", [])
                  if h.get("resolution") is None)
    return {identity(x) for x in active if x.get("id")}


def retire_exhausted(state, jobs, drafts, reviews, now):
    """Move only legacy rows with no pending or usable manuscript out of the cap."""
    protected = publication_locks(state)
    waiting = state.get("pending", [])
    kept, retired = [], []
    for item in waiting:
        binding = identity(item)
        if (item.get("template_revision") == REVISION or item.get("guided_carousel") is not None
                or binding in protected or attempted(item, jobs) < 2):
            kept.append(item)
            continue
        fingerprint = sha(source(item))
        matching = [d for d in drafts if identity(d) == binding and d.get("source_sha256") == fingerprint]
        # Invalid/ambiguous evidence is not permission to erase a source from review.
        try:
            if any(assessment(item, d, now, reviews) != "semantic_rejected" for d in matching):
                kept.append(item)
                continue
        except (TypeError, KeyError, ValueError, AttributeError):
            kept.append(item)
            continue
        entry = {"item": item, "source_sha256": fingerprint, "reason": "source_attempt_limit",
                 "retired_at": now.isoformat()}
        retired.append(entry)
    state["pending"] = kept
    if retired:
        archive = state.setdefault(ARCHIVE, [])
        known = {e["source_sha256"] for e in archive}
        for entry in retired:
            if entry["source_sha256"] not in known:
                archive.append(entry)
                known.add(entry["source_sha256"])
    return [{"id": e["item"]["id"], "version": e["item"]["version"], "reason": e["reason"]} for e in retired]


def eligible_discoveries(candidates, state, jobs):
    """A genuinely new version can compete; exhausted versions and held stories cannot."""
    locked_ids = {ident for ident, _ in publication_locks(state)}
    permitted, skipped = [], []
    for item in candidates:
        reason = ("publication_lock" if item["id"] in locked_ids else
                  "source_attempt_limit" if attempted(item, jobs) >= 2 else None)
        if reason:
            skipped.append({"id": item["id"], "version": item["version"], "reason": reason})
        else:
            permitted.append(item)
    return permitted, skipped
