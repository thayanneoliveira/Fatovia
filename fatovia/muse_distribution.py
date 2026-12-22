"""Rank already eligible Muse formats by comparable Meta cohorts, never gate them."""
from datetime import datetime, timedelta
from statistics import median

from .engine import TZ

REVISION = "muse-distribution-v1"
FORMATS = {"REELS": "reel", "VIDEO": "reel", "CAROUSEL_ALBUM": "carousel"}
MIN_REACH = 20
MIN_BUCKET = 5
MIN_BASELINE = 8
MIN_ABSOLUTE_GAIN = .015
MIN_RELATIVE_GAIN = .25


def _time(value):
    if not isinstance(value, str):
        raise ValueError("invalid timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("missing timezone")
    return parsed


def strategy(state, now, formats):
    """Select only a priority, not a posting window or a new quota."""
    local = now.astimezone(TZ)
    start = local.hour // 4 * 4
    formats = set(formats) & {"reel", "carousel"}
    result = {"revision": REVISION, "basis": "deterministic_default",
              "local_hour_bucket": start, "cohort_hours": 24,
              "max_history_days": 60, "estimated_lifts": {}, "quota_changed": False}
    if len(formats) < 2:
        result["reason"] = "no_competing_formats"
        return result
    published = {p["media_id"]: p for p in state.get("published", [])
                 if isinstance(p, dict) and isinstance(p.get("media_id"), str)}
    samples = {}
    cohorts = state.get("metric_cohorts")
    for row in cohorts if isinstance(cohorts, list) else []:
        if not isinstance(row, dict):
            continue
        try:
            mid = row["media_id"]
            fmt = FORMATS[row["media_type"]]
            p = published[mid]
            if p.get("format", "carousel") != fmt or row.get("target_hours") != 24:
                continue
            stamp, observed = _time(row["published_at"]), _time(row["observed_at"])
            if abs((_time(p["published_at"]) - stamp).total_seconds()) > 300:
                continue
            age = (observed - stamp).total_seconds() / 3600
            if not local - timedelta(days=60) <= stamp < observed <= now or not 22 <= age <= 30:
                continue
            reach, saves, shares = (row[key] for key in ("reach", "saved", "shares"))
            if any(type(v) is not int or v < 0 for v in (reach, saves, shares)) or reach < MIN_REACH:
                continue
            if saves + shares > 2 * reach:
                continue
            key = abs(age - 24), observed.isoformat(), reach, saves, shares
            point = fmt, stamp.astimezone(TZ).hour // 4 * 4, (saves + shares) / reach
            if mid not in samples or key < samples[mid][0]:
                samples[mid] = key, point
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            continue
    wins = []
    for fmt in sorted(formats):
        bucket = [rate for _, (f, hour, rate) in samples.values() if f == fmt and hour == start]
        baseline = [rate for _, (f, hour, rate) in samples.values() if f == fmt and hour != start]
        evidence = {"bucket_samples": len(bucket), "other_samples": len(baseline)}
        if len(bucket) >= MIN_BUCKET and len(baseline) >= MIN_BASELINE:
            here, elsewhere = median(bucket), median(baseline)
            gain = here - elsewhere
            qualifying = gain >= MIN_ABSOLUTE_GAIN and gain >= MIN_RELATIVE_GAIN * elsewhere
            evidence.update(bucket_median=round(here, 4), baseline_median=round(elsewhere, 4),
                            absolute_gain=round(gain, 4), clears_threshold=qualifying)
            if qualifying:
                wins.append((gain, fmt))
        result["estimated_lifts"][fmt] = evidence
    comparable = all("clears_threshold" in e for e in result["estimated_lifts"].values())
    if comparable and len(wins) == 1:
        result.update(basis="meta_comparable_cohorts", preferred_format=wins[0][1],
                      reason="one_format_clears_meaningful_gain_threshold")
    else:
        result["reason"] = "no_unique_meaningful_gain" if comparable else "insufficient_comparable_cohorts"
    return result
