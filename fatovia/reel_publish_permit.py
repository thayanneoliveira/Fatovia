"""One owner-pushed permit grants only an exact Reel a temporary slot exception."""
import json
import os
import re
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Sao_Paulo")

ENV = "FATOVIA_ONE_OFF_REEL"
REPO = "thayanneoliveira/Fatovia"
OWNER = "thayanneoliveira"

def permit(raw, now):
    try:
        row = json.loads(raw)
        if not isinstance(row, dict) or set(row) != {"id", "version", "video_sha256", "not_before", "expires_at"}:
            return None
        for key, pattern in {"id": r"reel:[a-z0-9_-]+", "version": r"[a-f0-9]{14}", "video_sha256": r"[a-f0-9]{64}"}.items():
            if not re.fullmatch(pattern, row[key]):
                return None
        start, end = (datetime.fromisoformat(row[k]) for k in ("not_before", "expires_at"))
        if start.utcoffset() is None or end.utcoffset() is None:
            return None
        if not (start <= now < end and end - start <= timedelta(minutes=25)
                and start.astimezone(TZ).date() == end.astimezone(TZ).date() == now.astimezone(TZ).date()):
            return None
        return row
    except (TypeError, ValueError, KeyError, OverflowError):
        return None

def matches(item, now):
    row = permit(os.getenv(ENV, ""), now)
    return row is not None and item.get("format") == "reel" and all(
        item.get(key) == row[key] for key in ("id", "version", "video_sha256"))

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

def from_push(event, now, env):
    """Authenticate a single never-before-used daily permit added alone to main."""
    if not (
        env.get("GITHUB_REPOSITORY", "").casefold() == REPO.casefold()
        and env.get("GITHUB_EVENT_NAME") == "push"
        and env.get("GITHUB_ACTOR") == OWNER
        and env.get("GITHUB_RUN_ATTEMPT") == "1"
        and env.get("GITHUB_REF") == event.get("ref") == "refs/heads/main"
        and event.get("forced") is False and event.get("created") is False
        and event.get("deleted") is False
    ):
        return None
    before, after = event.get("before"), event.get("after")
    if not all(isinstance(x, str) and re.fullmatch(r"[0-9a-f]{40}", x) for x in (before, after)):
        return None
    if after != env.get("GITHUB_SHA") or git("rev-list", "--parents", "-n", "1", after) != f"{after} {before}":
        return None
    path = f"data/reel_publish_permits/{now.astimezone(TZ).date().isoformat()}.json"
    retry_paths = [path.removesuffix(".json") + suffix for suffix in ("-retry.json", "-retry-2.json")]
    changed = git("diff", "--name-status", "--no-renames", before, after)
    if changed == f"A\t{path}":
        if git("log", "-1", "--format=%H", before, "--", path):
            return None
    elif changed in {f"A\t{candidate}" for candidate in retry_paths}:
        retry = changed.split("\t", 1)[1]
        # An exact retry can only point to the existing permit, never renew it.
        if git("log", "-1", "--format=%H", before, "--", retry):
            return None
        original = git("log", "-1", "--format=%H", before, "--", path)
        if not re.fullmatch(r"[0-9a-f]{40}", original):
            return None
        parents = git("rev-list", "--parents", "-n", "1", original).split()
        if len(parents) != 2 or parents[0] != original:
            return None
        if (git("diff", "--name-status", "--no-renames", parents[1], original) != f"A\t{path}"
                or git("log", "-1", "--format=%H", parents[1], "--", path)):
            return None
        if not git("ls-tree", after, "--", retry).startswith("100644 blob "):
            return None
        if git("show", f"{after}:{retry}") != original:
            return None
        if retry == retry_paths[1] and git("show", f"{before}:{retry_paths[0]}") != original:
            return None
    else:
        return None
    if not git("ls-tree", after, "--", path).startswith("100644 blob "):
        return None
    raw = git("show", f"{after}:{path}")
    return permit(raw, now) if len(raw) <= 2048 else None

def same_publication_inputs(event_commit):
    """Accept only benign branch advances while the owner’s push waits for a runner."""
    tracked = ("fatovia", "production/politizei", "intake/politizei", "data/muse_reviews",
               "data/muse_ready", "data/muse_reel_requirements", "data/reel_publish_permits",
               "data/multiformat_experiment.json", "data/state.json", "data/pilot_policy.json",
               "data/pilot_incident_closure_20261121.json", "docs/media", "assets", ".github/workflows",
               "requirements.txt")
    try:
        return (subprocess.run(["git", "merge-base", "--is-ancestor", event_commit, "HEAD"],
                               check=False).returncode == 0
                and not git("diff", "--name-only", event_commit, "HEAD", "--", *tracked))
    except (OSError, subprocess.SubprocessError):
        return False

if __name__ == "__main__":
    row = from_push(json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text()),
                    datetime.now(TZ), os.environ)
    if row and same_publication_inputs(os.environ["GITHUB_SHA"]):
        with Path(os.environ["GITHUB_ENV"]).open("a", encoding="utf-8") as f:
            f.write(ENV + "=" + json.dumps(row, separators=(",", ":")) + "\n")
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as f:
            f.write("authorized=true\n")
